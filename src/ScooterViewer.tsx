import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { frameModel, prepareModel } from './scooterScene';

const smooth01 = (x: number) => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t); };

// One Points draw call for exhaust puffs; per-particle size/alpha in attributes.
// Wheels are rolled by ground distance (see mkWheel below); smoke rate follows the speed profile.
type Smoke = { points: THREE.Points; mat: THREE.ShaderMaterial; update: (dt: number, rate: number, origin: THREE.Vector3) => void; dispose: () => void };

function createSmoke(): Smoke {
  const N = 42;
  const pos = new Float32Array(N * 3).fill(-50);
  const vel = new Float32Array(N * 3);
  const size = new Float32Array(N);
  const alpha = new Float32Array(N);
  const life = new Float32Array(N);
  const max = new Float32Array(N).fill(1);
  let head = 0;
  let acc = 0;
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage));
  geo.setAttribute('aSize', new THREE.BufferAttribute(size, 1).setUsage(THREE.DynamicDrawUsage));
  geo.setAttribute('aAlpha', new THREE.BufferAttribute(alpha, 1).setUsage(THREE.DynamicDrawUsage));
  const mat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: { uScale: { value: 600 } },
    vertexShader: 'attribute float aSize; attribute float aAlpha; varying float vA; uniform float uScale; void main(){ vA=aAlpha; vec4 mv=modelViewMatrix*vec4(position,1.0); gl_PointSize=aSize*uScale/max(0.1,-mv.z); gl_Position=projectionMatrix*mv; }',
    fragmentShader: 'varying float vA; void main(){ float d=length(gl_PointCoord-0.5)*2.0; float a=smoothstep(1.0,0.15,d)*vA; if(a<0.01) discard; gl_FragColor=vec4(vec3(0.82,0.84,0.86),a); }',
  });
  const points = new THREE.Points(geo, mat);
  points.frustumCulled = false;
  const update = (dt: number, rate: number, origin: THREE.Vector3) => {
    if (rate > 0) {
      acc += dt * rate;
      while (acc >= 1) {
        acc--;
        const i = head;
        head = (head + 1) % N;
        life[i] = max[i] = 0.7 + Math.random() * 0.5;
        pos[i * 3] = origin.x + (Math.random() - 0.5) * 0.06;
        pos[i * 3 + 1] = origin.y + (Math.random() - 0.5) * 0.06;
        pos[i * 3 + 2] = origin.z + (Math.random() - 0.5) * 0.06;
        vel[i * 3] = -(0.35 + 0.45 * Math.min(1, rate / 30) + Math.random() * 0.15);
        vel[i * 3 + 1] = 0.3 + Math.random() * 0.25;
        vel[i * 3 + 2] = (Math.random() - 0.5) * 0.15;
      }
    }
    for (let i = 0; i < N; i++) {
      if (life[i] <= 0) { alpha[i] = 0; continue; }
      life[i] -= dt;
      if (life[i] <= 0) { alpha[i] = 0; pos[i * 3 + 1] = -50; continue; }
      vel[i * 3 + 1] += dt * 0.25;
      const drag = 1 - 0.6 * dt;
      vel[i * 3] *= drag; vel[i * 3 + 2] *= drag;
      pos[i * 3] += vel[i * 3] * dt;
      pos[i * 3 + 1] += vel[i * 3 + 1] * dt;
      pos[i * 3 + 2] += vel[i * 3 + 2] * dt;
      const t = 1 - life[i] / max[i];
      alpha[i] = Math.sin(t * Math.PI) * 0.65;
      size[i] = 0.08 + t * 0.42;
    }
    geo.attributes.position.needsUpdate = true;
    geo.attributes.aSize.needsUpdate = true;
    geo.attributes.aAlpha.needsUpdate = true;
  };
  return { points, mat, update, dispose: () => { geo.dispose(); mat.dispose(); } };
}

export default function ScooterViewer() {
  const host = useRef<HTMLDivElement>(null);
  const resetView = useRef<() => void>(() => {});
  const [status, setStatus] = useState('Загрузка мопеда…');

  useEffect(() => {
    const container = host.current!;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    } catch {
      setStatus('Не удалось включить 3D. Проверьте поддержку WebGL в браузере.');
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, innerWidth < 720 ? 1.5 : 2));
    renderer.setClearColor(0x000000, 0);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.domElement.setAttribute('aria-label', 'Suzuki Lets II — после остановки вращайте перетаскиванием, приближайте колесом или щипком');
    renderer.domElement.tabIndex = 0;
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(36, 1, 0.01, 100);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.enableRotate = false;
    controls.enablePan = false;
    // No zoom: the wheel/pinch must scroll the page to the sections below the portal.
    controls.enableZoom = false;
    renderer.domElement.style.touchAction = 'pan-y';
    controls.maxPolarAngle = Math.PI / 2 - 0.035;
    controls.listenToKeyEvents(renderer.domElement);
    const preference = matchMedia('(prefers-reduced-motion: reduce)');
    controls.enableRotate = preference.matches;
    // Page scroll stays locked until the scooter finishes its ride (see arrived below).
    // Event blocking, not overflow:hidden: that would break the portal's position:sticky pin.
    let scrollLocked = false;
    let lockY = 0;
    const blockScroll = (event: Event) => event.preventDefault();
    const blockKeys = (event: Event) => { if (event instanceof KeyboardEvent && ['ArrowDown', 'ArrowUp', 'PageDown', 'PageUp', 'Home', 'End', ' '].includes(event.key)) event.preventDefault(); };
    const restoreScroll = () => { if (scrollLocked && scrollY !== lockY) scrollTo(0, lockY); };
    // A fast fling can overshoot the portal before this mounts; clamp back to the portal end (pin fully in view).
    const clampLockY = () => {
      const portal = container.closest('.portal');
      const portalEnd = portal ? scrollY + portal.getBoundingClientRect().top + portal.clientHeight - innerHeight : scrollY;
      lockY = Math.min(scrollY, Math.max(0, portalEnd));
      if (scrollY !== lockY) scrollTo(0, lockY);
    };
    const setScrollLock = (locked: boolean) => {
      scrollLocked = locked;
      if (locked) {
        clampLockY();
        addEventListener('wheel', blockScroll, { passive: false });
        addEventListener('touchmove', blockScroll, { passive: false });
        addEventListener('keydown', blockKeys);
        addEventListener('scroll', restoreScroll, { passive: true });
        addEventListener('resize', clampLockY);
      } else {
        removeEventListener('wheel', blockScroll);
        removeEventListener('touchmove', blockScroll);
        removeEventListener('keydown', blockKeys);
        removeEventListener('scroll', restoreScroll);
        removeEventListener('resize', clampLockY);
      }
    };
    if (!preference.matches) setScrollLock(true);

    const pmrem = new THREE.PMREMGenerator(renderer);
    const room = new RoomEnvironment();
    const environment = pmrem.fromScene(room, 0.04);
    scene.environment = environment.texture;
    scene.environmentIntensity = 0.65;
    room.dispose();
    pmrem.dispose();
    scene.add(new THREE.HemisphereLight(0xd9e8ff, 0x5b5146, 1.5));
    const key = new THREE.DirectionalLight(0xffe8cd, 3);
    key.position.set(-3, 6, 4);
    key.castShadow = true;
    key.shadow.mapSize.set(1024, 1024);
    key.shadow.bias = -0.0003;
    scene.add(key);
    const fill = new THREE.DirectionalLight(0xc2d6ff, 1.5);
    fill.position.set(3, 3, -4);
    scene.add(fill);

    let bounds: THREE.Box3 | null = null;
    let disposed = false;
    // Drive rig: yawed 180° so the front faces screen-right; enters from the left 1s after the reveal,
    // drives side-on to the centre, lifts into a wheelie while braking, then can be rotated.
    // pitch pivots on the rear wheel contact patch, so the wheelie never sinks or hops.
    const rig = new THREE.Group();
    scene.add(rig);
    const pitch = new THREE.Group();
    rig.add(pitch);
    const yaw = new THREE.Group();
    yaw.rotation.y = Math.PI;
    pitch.add(yaw);
    const exit = new THREE.Vector3();
    const exhaust = new THREE.Vector3();
    const born = performance.now() / 1000;
    let modelReady = false;
    let arrived = false;
    let travel = 0;
    let rearX = 0;
    let sizeX = 0;
    let parkX = 0;
    const WHEELIE = 0.62;
    const TRIP = 2.8;
    let driveElapsed = 0;
    let prevX = 0;
    const wheels: THREE.Group[] = [];
    let smoke: Smoke | null = null;
    const smokeScale = () => {
      if (smoke) smoke.mat.uniforms.uScale.value = renderer.domElement.height / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov * 0.5)));
    };
    const geometries = new Set<THREE.BufferGeometry>();
    const materials = new Set<THREE.Material>();
    const textures = new Set<THREE.Texture>();
    const releaseModel = () => {
      geometries.forEach(geometry => geometry.dispose());
      materials.forEach(material => material.dispose());
      textures.forEach(texture => texture.dispose());
    };
    const reset = () => {
      if (!bounds) return;
      controls.reset();
      controls.target.copy(frameModel(camera, bounds, container.clientWidth / container.clientHeight));
      const radius = bounds.getSize(new THREE.Vector3()).length() / 2;
      controls.minDistance = radius * 0.6;
      controls.maxDistance = camera.position.distanceTo(controls.target) * 4;
      // Park at the right edge: front wheel (pitched up) just inside the visible half-width.
      const aspect = container.clientWidth / container.clientHeight;
      const halfW = camera.position.distanceTo(controls.target) * Math.tan(THREE.MathUtils.degToRad(camera.fov * 0.5)) * aspect;
      parkX = Math.max(radius * 0.4, halfW * 0.94 + rearX - sizeX * 0.78 * Math.cos(WHEELIE));
      controls.enableRotate = arrived || preference.matches;
      controls.update(0);
      controls.saveState();
    };
    resetView.current = reset;
    const resize = () => {
      renderer.setSize(container.clientWidth, container.clientHeight);
      smokeScale();
      reset();
    };
    const observer = new ResizeObserver(resize);
    observer.observe(container);
    resize();

    new GLTFLoader().load(`${import.meta.env.BASE_URL}assets/42i_Lets_II.glb`, gltf => {
      const model = gltf.scene;
      model.traverse(object => {
        if (!(object instanceof THREE.Mesh)) return;
        geometries.add(object.geometry);
        for (const material of Array.isArray(object.material) ? object.material : [object.material]) {
          materials.add(material);
          for (const value of Object.values(material)) if (value instanceof THREE.Texture) textures.add(value);
        }
        object.castShadow = true;
        object.receiveShadow = true;
      });
      if (disposed) { releaseModel(); return; }
      try {
        bounds = prepareModel(model);
        yaw.add(model);
        // Wheel parts are separate meshes baked at the model origin; reparent the rotating ones
        // (tire/rim/spokes/hub, not fork/fender/brake drum) onto axle pivots so they can roll.
        scene.updateMatrixWorld(true);
        const axleOf = (hub: string) => model.worldToLocal(new THREE.Box3().setFromObject(model.getObjectByName(hub)!).getCenter(new THREE.Vector3()));
        const mkWheel = (hub: string, test: (name: string) => boolean) => {
          const pivot = new THREE.Group();
          pivot.position.copy(axleOf(hub));
          model.add(pivot);
          scene.updateMatrixWorld(true);
          const parts: THREE.Object3D[] = [];
          model.traverse(object => { if (object instanceof THREE.Mesh && test(object.name)) parts.push(object); });
          parts.forEach(part => pivot.attach(part));
          wheels.push(pivot);
        };
        mkWheel('Front_|_cast_hub', n => n.startsWith('Front_tire') || n.startsWith('Front_axle_nut') || (n.startsWith('Front_|_') && !n.includes('fender')));
        mkWheel('Rear_|_cast_hub', n => n.startsWith('Rear_tire') || n.startsWith('Rear_axle_nut') || (n.startsWith('Rear_|_') && !n.includes('drum')));
        const size = bounds.getSize(new THREE.Vector3());
        const radius = size.length() / 2;
        const ground = new THREE.Mesh(new THREE.PlaneGeometry(radius * 20, radius * 20), new THREE.ShadowMaterial({ opacity: 0.28 }));
        ground.rotation.x = -Math.PI / 2;
        ground.position.y = -0.005;
        ground.receiveShadow = true;
        rig.add(ground);
        geometries.add(ground.geometry);
        materials.add(ground.material);
        travel = radius * 4;
        sizeX = size.x;
        rearX = size.x * 0.32;
        pitch.position.x = -rearX;
        yaw.position.x = rearX;
        driveElapsed = Math.min(1, performance.now() / 1000 - born);
        modelReady = true;
        rig.position.x = preference.matches ? 0 : -travel;
        prevX = rig.position.x;
        exhaust.set(size.x * 0.34, size.y * 0.16, size.z * 0.3);
        smoke = createSmoke();
        scene.add(smoke.points);
        smokeScale();
        Object.assign(key.shadow.camera, { left: -travel * 1.15, right: travel * 1.15, top: travel * 1.15, bottom: -travel * 1.15, near: 0.1, far: 20 });
        key.shadow.camera.updateProjectionMatrix();
        reset();
        setStatus('');
      } catch {
        setStatus('Не удалось открыть модель мопеда. Обновите страницу.');
        setScrollLock(false);
      }
    }, undefined, () => {
      if (!disposed) { setStatus('Не удалось загрузить мопед. Обновите страницу.'); setScrollLock(false); }
    });
    let previous = performance.now();
    renderer.setAnimationLoop(now => {
      const delta = Math.min((now - previous) / 1000, 0.05);
      previous = now;
      if (preference.matches) rig.position.set(parkX, 0, 0);
      else if (modelReady) {
        driveElapsed += delta;
        const raw = Math.min(1, Math.max(0, (driveElapsed - 1) / TRIP));
        rig.position.x = -travel + (travel + parkX) * smooth01(raw);
        pitch.rotation.z = smooth01((raw - 0.2) / 0.55) * WHEELIE;
        if (raw >= 1 && !arrived) { arrived = true; controls.enableRotate = true; setScrollLock(false); }
        const spin = (rig.position.x - prevX) / 0.23;
        prevX = rig.position.x;
        wheels.forEach(wheel => { wheel.rotation.z += spin; });
        const a = pitch.rotation.z;
        const lx = rearX - exhaust.x;
        exit.set(
          rig.position.x - rearX + lx * Math.cos(a) - exhaust.y * Math.sin(a),
          lx * Math.sin(a) + exhaust.y * Math.cos(a),
          -exhaust.z,
        );
        smoke?.update(delta, raw > 0 && raw < 1 ? 30 * (6 * raw * (1 - raw) / 1.5) : 0, exit);
      }
      controls.update(delta);
      renderer.render(scene, camera);
    });

    return () => {
      disposed = true;
      resetView.current = () => {};
      observer.disconnect();
      if (scrollLocked) setScrollLock(false);
      smoke?.dispose();
      controls.dispose();
      renderer.setAnimationLoop(null);
      releaseModel();
      environment.dispose();
      key.shadow.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, []);

  return (
    <div className="scooter-viewer" role="group" aria-label="Мопед во дворе">
      <div className="scooter-viewer__scene" ref={host} aria-busy={!!status} />
      {status && <p className="scooter-viewer__status" role="status">{status}</p>}
      <button type="button" className="scooter-viewer__reset" onClick={() => resetView.current()}>Сброс вида</button>
    </div>
  );
}
