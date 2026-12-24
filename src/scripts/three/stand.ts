// A product in front of the camera of its still picture.
import { Box3, Mesh, Object3D, PerspectiveCamera, Scene, Vector3 } from 'three';

/** half the width that is shown, and the middle of the picture. In metres, at the target */
export interface Frame {
  half: number;
  middleX: number;
  middleY: number;
}

/** how far the camera sees */
const NEAR = 0.2;
const FAR = 3;

/** many directions, spread evenly over a ball */
const DIRECTIONS = Array.from({ length: 90 }, (_, i) => {
  const y = 1 - (2 * i + 1) / 90;
  const around = i * 2.39996;
  const width = Math.sqrt(1 - y * y);
  return new Vector3(Math.cos(around) * width, y, Math.sin(around) * width);
});

/** the camera stays and the product turns, so the lamps stay where they are, as in the stills */
export class Stand {
  readonly scene = new Scene();
  readonly camera = new PerspectiveCamera();
  /** the pose from the design */
  readonly pivot = new Object3D();
  /** how you turned it by hand, on top of that pose */
  readonly free = new Object3D();
  /** the outermost corners of every group of parts that moves on its own */
  private outline: { group: Object3D; corners: Vector3[] }[] = [];

  /** distance: how far the camera stands from the target. Near gives more perspective */
  constructor(
    product: Object3D,
    readonly distance: number,
    target = new Vector3(),
  ) {
    product.position.sub(target);
    this.pivot.add(product);
    this.free.add(this.pivot);
    this.scene.add(this.free);
    this.camera.position.set(0, 0, distance);
  }

  /** as seen from the side (yaw) and from above (pitch) */
  pose(yaw: number, pitch = 0) {
    this.pivot.rotation.set(pitch, -yaw, 0, 'XYZ');
  }

  /** where the camera sees a point, moved to the distance of the target */
  private seen(point: Vector3) {
    const scale = this.distance / (this.distance - point.z);
    return { x: point.x * scale, y: point.y * scale };
  }

  /** the frame that the product fills, for a picture of this size. It stands in the middle, or on the bottom edge */
  fit(width: number, height: number, stands: 'middle' | 'bottom' = 'middle'): Frame {
    this.scene.updateMatrixWorld(true);
    let left = Infinity;
    let right = -Infinity;
    let bottom = Infinity;
    let top = -Infinity;
    this.scene.traverseVisible((part) => {
      if (!(part instanceof Mesh)) return;
      forEachCorner(part, (corner) => {
        const { x, y } = this.seen(corner.applyMatrix4(part.matrixWorld));
        left = Math.min(left, x);
        right = Math.max(right, x);
        bottom = Math.min(bottom, y);
        top = Math.max(top, y);
      });
    });
    const half = Math.max((right - left) / 2, ((top - bottom) / 2) * (width / height));
    const middleY = stands === 'bottom' ? bottom + (half * height) / width : (top + bottom) / 2;
    return { half, middleX: (left + right) / 2, middleY };
  }

  /** from now on it can be turned freely around its middle, and `aim` steps back far enough to keep all of it in view.
      groups: the parts that move on their own */
  loosen(groups: Object3D[]) {
    this.scene.updateMatrixWorld(true);
    const middle = new Box3().setFromObject(this.pivot).getCenter(new Vector3());
    this.outline = groups.map((group) => ({ group, corners: outermostCorners(group) }));
    this.free.position.copy(middle);
    this.pivot.position.copy(middle).negate();
  }

  /** look exactly as the still of this size does, with some room around it. All in pixels */
  aim(frame: Frame, width: number, height: number, roomX = 0, roomY = 0) {
    const { middleX, middleY } = frame;
    const half = Math.max(frame.half, this.halfNeeded(frame, width, height, roomX, roomY));
    const pixel = (2 * half) / width;
    const halfWidth = half + roomX * pixel;
    const halfHeight = (height / 2 + roomY) * pixel;

    const scale = NEAR / this.distance;
    this.camera.projectionMatrix.makePerspective(
      (middleX - halfWidth) * scale,
      (middleX + halfWidth) * scale,
      (middleY + halfHeight) * scale,
      (middleY - halfHeight) * scale,
      NEAR,
      FAR,
    );
    this.camera.projectionMatrixInverse.copy(this.camera.projectionMatrix).invert();
  }

  /** how wide the frame has to be so that nothing is cut off, however the product is turned */
  private halfNeeded({ middleX, middleY }: Frame, width: number, height: number, roomX: number, roomY: number) {
    if (!this.outline.length) return 0;
    this.scene.updateMatrixWorld();
    const point = new Vector3();
    let reachX = 0;
    let reachY = 0;
    for (const { group, corners } of this.outline) {
      for (const corner of corners) {
        const { x, y } = this.seen(point.copy(corner).applyMatrix4(group.matrixWorld));
        reachX = Math.max(reachX, Math.abs(x - middleX));
        reachY = Math.max(reachY, Math.abs(y - middleY));
      }
    }
    const spare = 1.02;
    const forWidth = (reachX * spare) / (1 + (2 * roomX) / width);
    const forHeight = (reachY * spare * width) / height / (1 + (2 * roomY) / height);
    return Math.max(forWidth, forHeight);
  }
}

function forEachCorner(part: Mesh, visit: (corner: Vector3) => void) {
  const corners = part.geometry.attributes.position;
  const corner = new Vector3();
  for (let i = 0; i < corners.count; i++) visit(corner.fromBufferAttribute(corners, i));
}

/** the farthest corner in many directions. Together they stand for all corners of the group */
function outermostCorners(group: Object3D) {
  const reach = DIRECTIONS.map(() => -Infinity);
  const outermost = DIRECTIONS.map(() => new Vector3());
  const intoGroup = group.matrixWorld.clone().invert();
  group.traverse((part) => {
    if (!(part instanceof Mesh)) return;
    const matrix = intoGroup.clone().multiply(part.matrixWorld);
    forEachCorner(part, (corner) => {
      corner.applyMatrix4(matrix);
      DIRECTIONS.forEach((direction, i) => {
        const distance = corner.dot(direction);
        if (distance <= reach[i]) return;
        reach[i] = distance;
        outermost[i].copy(corner);
      });
    });
  });
  return outermost;
}
