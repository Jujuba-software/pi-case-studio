/* SPDX-License-Identifier: MIT */
import { strToU8, zipSync } from "fflate";

const grid = 100_000;
const modelType = '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>';
const modelRelationships = '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>';

const xml = value => String(value).replace(/[&<>"']/g, c => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;",
})[c]);

/** Weld only within one material solid. The registration between volumes is retained. */
export function weld(mesh, name) {
  const points = [], map = new Map(), remap = [];
  for (let i = 0; i < mesh.points.length; i += 3) {
    const point = [0, 1, 2].map(j => Math.round(mesh.points[i + j] * grid));
    const key = point.join(",");
    if (!map.has(key)) {
      map.set(key, points.length);
      points.push(point);
    }
    remap.push(map.get(key));
  }
  const faces = [], edges = new Map();
  for (let i = 0; i < mesh.faces.length; i += 3) {
    const triangle = [0, 1, 2].map(j => remap[mesh.faces[i + j]]);
    const [a, b, c] = triangle.map(j => points[j]);
    const [ux, uy, uz] = b.map((n, j) => n - a[j]);
    const [vx, vy, vz] = c.map((n, j) => n - a[j]);
    if (!(uy * vz - uz * vy || uz * vx - ux * vz || ux * vy - uy * vx)) continue;
    faces.push(triangle);
    for (let j = 0; j < 3; j++) {
      const p = triangle[j], q = triangle[(j + 1) % 3];
      const key = `${Math.min(p, q)}:${Math.max(p, q)}`;
      const values = edges.get(key) ?? [0, 0];
      values[p < q ? 0 : 1]++;
      edges.set(key, values);
    }
  }
  if (!faces.length || [...edges.values()].some(([a, b]) => a !== 1 || b !== 1)) {
    throw new Error(`${name} could not be meshed as a closed printable solid.`);
  }
  return {points, faces};
}

/** Encode one registered, optionally multi-material print object. */
export function printPart(name, volumes, flip) {
  const colors = ["#4D5158", "#68BDDE"];
  const multi = volumes.some(({material}) => material === 1);
  const minima = [Infinity, Infinity, Infinity];
  const meshes = volumes.map(({mesh, material, name: label}) => {
    const {points, faces} = weld(mesh, label);
    for (const point of points) {
      if (flip) { point[1] *= -1; point[2] *= -1; }
      point.forEach((v, i) => { minima[i] = Math.min(minima[i], v); });
    }
    return {points, faces, material, label};
  });
  let vertexOffset = 0, firstFace = 0;
  const vertices = [], triangles = [], records = [];
  // A PrusaSlicer volume range can contain multiple disconnected solids, as with LED windows.
  for (const material of multi ? [0, 1] : [0]) {
    const group = meshes.filter(mesh => mesh.material === material);
    for (const {points, faces} of group) {
      for (const point of points) {
        const [x, y, z] = point.map((v, i) => ((v - minima[i]) / grid).toFixed(5));
        vertices.push(`<vertex x="${x}" y="${y}" z="${z}"/>`);
      }
      for (const face of faces) {
        const [v1, v2, v3] = face.map(i => i + vertexOffset);
        triangles.push(`<triangle v1="${v1}" v2="${v2}" v3="${v3}"${multi ? ` pid="1" p1="${material}"` : ""}/>`);
      }
      vertexOffset += points.length;
    }
    if (group.length) records.push(`<volume firstid="${firstFace}" lastid="${triangles.length - 1}"><metadata type="volume" key="name" value="${xml(group[0].label)}"/><metadata type="volume" key="volume_type" value="ModelPart"/><metadata type="volume" key="extruder" value="${material + 1}"/></volume>`);
    firstFace = triangles.length;
  }
  const supplies = multi ? `<basematerials id="1">${colors.map((color, index) => `<base name="${index ? "Inlay" : "Enclosure"}" displaycolor="${color}"/>`).join("")}</basematerials>` : "";
  const model = `<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"${multi ? ' xmlns:slic3rpe="http://schemas.slic3r.org/3mf/2017/06"' : ""}>${multi ? '<metadata name="slic3rpe:Version3mf">1</metadata>' : ""}<metadata name="Title">${xml(name)}</metadata><metadata name="Designer">Derived from jeepers01, Thingiverse 6489077</metadata><metadata name="LicenseTerms">CC BY-NC-SA</metadata><resources>${supplies}<object id="2" type="model" name="${xml(name)}"${multi ? ' pid="1" pindex="0"' : ""}><mesh><vertices>${vertices.join("")}</vertices><triangles>${triangles.join("")}</triangles></mesh></object></resources><build><item objectid="2"/></build></model>`;
  const entries = {
    "[Content_Types].xml": strToU8(modelType),
    "_rels/.rels": strToU8(modelRelationships),
    "3D/3dmodel.model": strToU8(model),
  };
  if (multi) entries["Metadata/Slic3r_PE_model.config"] =
    strToU8(`<config><object id="2" instances_count="1"><metadata type="object" key="name" value="${xml(name)}"/>${records.join("")}</object></config>`);
  return zipSync(entries);
}
