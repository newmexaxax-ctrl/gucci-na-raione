import { Box3, Object3D, PerspectiveCamera, Vector3 } from 'three';

export function prepareModel(model: Object3D) {
  const floors: Object3D[] = [];
  model.traverse(object => {
    if (/(?:^|[\s|_])ground$/i.test(object.name)) floors.push(object);
  });
  floors.forEach(object => object.removeFromParent());
  const bounds = new Box3().setFromObject(model);
  if (bounds.isEmpty()) throw new Error('В модели нет геометрии');
  const center = bounds.getCenter(new Vector3());
  model.position.sub(new Vector3(center.x, bounds.min.y, center.z));
  model.updateMatrixWorld(true);
  return new Box3().setFromObject(model);
}

export function frameModel(camera: PerspectiveCamera, bounds: Box3, aspect: number) {
  const target = bounds.getCenter(new Vector3());
  const radius = bounds.getSize(new Vector3()).length() / 2;
  const vertical = camera.fov * Math.PI / 360;
  const horizontal = Math.atan(Math.tan(vertical) * aspect);
  const distance = radius / Math.sin(Math.min(vertical, horizontal)) * 1.16;
  camera.aspect = aspect;
  camera.near = radius / 100;
  camera.far = distance + radius * 100;
  camera.position.copy(target).addScaledVector(new Vector3(0, 0.55, 2.8).normalize(), distance);
  camera.lookAt(target);
  camera.updateProjectionMatrix();
  return target;
}
