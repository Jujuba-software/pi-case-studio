/* SPDX-License-Identifier: MIT */

export function decodeMesh(mesh) {
  const bytes = value => Uint8Array.from(atob(value), c => c.charCodeAt(0)).buffer;
  return {
    points: new Float32Array(bytes(mesh.points)),
    faces: new Uint32Array(bytes(mesh.faces)),
  };
}

/** Extend the certified stock mesh through the same constant wall band as the STEP. */
export function extendMeshHeight(mesh, seam, rise) {
  const points = Array.from(mesh.points), faces = [], cuts = new Map();
  const below = Array.from({length: points.length / 3}, (_, i) => points[3 * i + 2] < seam);
  for (let i = 0; i < below.length; i++) {
    const z = points[3 * i + 2];
    if (Math.abs(z - seam) < 0.00001) throw new Error("The stock mesh has a vertex on the height seam.");
    if (!below[i]) points[3 * i + 2] += rise;
  }
  function cutEdge(a, b) {
    const key = below[a] ? `${a}:${b}` : `${b}:${a}`;
    if (!cuts.has(key)) {
      const t = (seam - mesh.points[3 * a + 2]) / (mesh.points[3 * b + 2] - mesh.points[3 * a + 2]);
      const x = mesh.points[3 * a] * (1 - t) + mesh.points[3 * b] * t;
      const y = mesh.points[3 * a + 1] * (1 - t) + mesh.points[3 * b + 1] * t;
      const index = points.length / 3;
      points.push(x, y, seam, x, y, seam + rise);
      cuts.set(key, index);
    }
    return cuts.get(key);
  }
  for (let i = 0; i < mesh.faces.length; i += 3) {
    const bottom = [], top = [];
    let enter, leave;
    for (let j = 0; j < 3; j++) {
      const a = mesh.faces[i + j], b = mesh.faces[i + (j + 1) % 3];
      (below[a] ? bottom : top).push(a);
      if (below[a] === below[b]) continue;
      const cut = cutEdge(a, b);
      bottom.push(cut);
      top.push(cut + 1);
      if (below[a]) leave = cut;
      else enter = cut;
    }
    for (const polygon of [bottom, top]) {
      for (let j = 1; j + 1 < polygon.length; j++) {
        faces.push(polygon[0], polygon[j], polygon[j + 1]);
      }
    }
    // The lower polygon closes from leave to enter. Wind the band oppositely.
    if (enter !== undefined) faces.push(enter, leave, leave + 1, enter, leave + 1, enter + 1);
  }
  return {points, faces};
}
