import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { Box3, Mesh, PerspectiveCamera, Vector3 } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { prepareModel, frameModel } from '../src/scooterScene.ts';

test('real scooter excludes the studio floor, keeps its feet and unchanged blue paint, and fits all aspect ratios', async () => {
  const bytes = await readFile(new URL('../public/assets/42i_Lets_II.glb', import.meta.url));
  const gltf = await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), '');
  const model = gltf.scene;
  let paint;
  model.traverse(object => {
    if (object instanceof Mesh && object.material.name.includes('sapphire metallic')) paint = object.material;
  });
  const original = paint.toJSON();
  const bounds = prepareModel(model);
  const size = bounds.getSize(new Vector3());
  assert.ok(size.x > 1 && size.x < 3, `Scooter width must exclude 400m studio floor: ${size.x}`);
  assert.ok(Math.abs(bounds.min.y) < 1e-6);
  assert.ok(Math.abs(bounds.getCenter(new Vector3()).x) < 1e-6);
  assert.ok(Math.abs(bounds.getCenter(new Vector3()).z) < 1e-6);
  assert.equal(model.getObjectByName('STUDIO_|_ground'), undefined);
  let feet = 0;
  model.traverse(object => { if (/ground_pad/.test(object.name)) feet++; });
  assert.equal(feet, 2);
  assert.deepEqual(paint.toJSON(), original);
  for (const aspect of [1365 / 638, 390 / 633, 844 / 225]) {
    const camera = new PerspectiveCamera(36, aspect, 0.01, 100);
    const target = frameModel(camera, bounds, aspect);
    camera.updateMatrixWorld(true);
    for (const x of [bounds.min.x, bounds.max.x])
      for (const y of [bounds.min.y, bounds.max.y])
        for (const z of [bounds.min.z, bounds.max.z]) {
          const projected = new Vector3(x, y, z).project(camera);
          assert.ok(Math.abs(projected.x) < 0.95 && Math.abs(projected.y) < 0.95, JSON.stringify(projected));
        }
    assert.ok(target.distanceTo(new Box3().setFromObject(model).getCenter(new Vector3())) < 1e-6);
  }
});
