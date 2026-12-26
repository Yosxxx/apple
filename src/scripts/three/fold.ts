// The fold of the iPhone Duo: narrow strips between its two halves, which are stiff in the model.
// They bend with the fold, so the screen is one piece and no light of the page shines through.
import { BufferAttribute, BufferGeometry, Mesh, Vector3, type Object3D } from 'three';

/** the edge of a half next to the fold: its lower and its upper end, and where they are in the picture */
interface Edge {
  ends: [Vector3, Vector3];
  uv: [number, number][];
}

/** the points of a part that lie nearest to the fold, on the side you look at (-z when the phone lies open) */
function edgeOf(part: Mesh, direction: 1 | -1): Edge {
  part.updateMatrix();
  const { position, normal, uv } = part.geometry.attributes;
  const points = Array.from({ length: position.count }, (_, i) => ({
    faces: normal.getZ(i),
    at: new Vector3().fromBufferAttribute(position, i).applyMatrix4(part.matrix),
    uv: (uv ? [uv.getX(i), uv.getY(i)] : [0, 0]) as [number, number],
  }));
  const x = direction * Math.max(...points.map(({ at }) => direction * at.x));
  const edge = points.filter(({ at }) => Math.abs(at.x - x) < 0.00002);
  const front = Math.min(...edge.map(({ at }) => at.z));
  const line = edge.filter(({ at }) => at.z - front < 0.00002);
  const low = Math.min(...line.map(({ at }) => at.y));
  const high = Math.max(...line.map(({ at }) => at.y));
  // a corner has a point for each side that meets there: take the one of the side you look at, or the picture is wrong
  const ends = [low, high].map(
    (y) => line.filter(({ at }) => Math.abs(at.y - y) < 0.00002).sort((a, b) => a.faces - b.faces)[0],
  );
  return { ends: [ends[0].at, ends[1].at], uv: ends.map((end) => end.uv) };
}

/** closes the fold of this phone. Call the result after every turn of the cover */
export function closeFold(phone: Object3D) {
  const cover = phone.getObjectByName('cover')!;
  const strips = ['frame', 'inner_glass', 'display'].map((name) => {
    const part = phone.getObjectByName(`${name}_body`) as Mesh;
    const left = edgeOf(part, 1);
    const right = edgeOf(phone.getObjectByName(`${name}_cover`) as Mesh, -1);

    const geometry = new BufferGeometry();
    const position = new BufferAttribute(new Float32Array(12), 3);
    geometry.setAttribute('position', position);
    geometry.setAttribute('normal', new BufferAttribute(new Float32Array([0, 0, -1, 0, 0, -1, 0, 0, -1, 0, 0, -1]), 3));
    geometry.setAttribute('uv', new BufferAttribute(new Float32Array([...left.uv, ...right.uv].flat()), 2));
    geometry.setIndex([0, 1, 2, 2, 1, 3, 2, 1, 0, 3, 1, 2]); // both sides
    const strip = new Mesh(geometry, part.material);
    strip.name = `fold_${name}`;
    strip.frustumCulled = false; // it is never the same size
    phone.add(strip);
    return { strip, position, left, right };
  });

  const point = new Vector3();
  return () => {
    cover.updateMatrix();
    for (const { strip, position, left, right } of strips) {
      left.ends.forEach(({ x, y, z }, i) => position.setXYZ(i, x, y, z));
      right.ends.forEach((end, i) => {
        const { x, y, z } = point.copy(end).applyMatrix4(cover.matrix);
        position.setXYZ(2 + i, x, y, z);
      });
      position.needsUpdate = true;
      // flat, the halves already touch
      strip.visible = cover.rotation.y > 0.02;
    }
  };
}
