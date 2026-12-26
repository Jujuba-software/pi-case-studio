/* SPDX-License-Identifier: MIT */
import {
  addHolesInFace, basicFaceExtrusion, importSTEP, makeBox, makeCompound,
  makeCylinder, makePolygon, measureVolume, setOC, Vector,
} from "replicad";
import {artworkBounds, artworkFit, LOGO_FIELD, LOGO_MARGIN} from "./svg.mjs";

export { importSTEP, setOC };

export const LOW_ROOF = 30.1;
export const PCB_TOP = 10.1;
export const ROOF_THICKNESS = 2.5;
const VENT_FIELD = [8, 5, 64, 51.2];
const STOCK_LOGO_FIELD = [71.5, 24.9, 89.0, 39.0];
const GPIO_FIELD = [8.8, 52.0, 63.2, 58.4];

const booleanOptions = {simplify: false};

function boxIn([x0, y0, x1, y1], z0, z1, padding = 0) {
  return makeBox([x0 - padding, y0 - padding, z0], [x1 + padding, y1 + padding, z1]);
}

/** Grow a wall section while retaining the stock port and rim geometry. */
export function extendHeight(shape, seam, rise) {
  if (rise < 0.005) return shape;
  const bottom = shape.cutPlane("XY", seam, "negative");
  const top = shape.cutPlane("XY", seam, "positive");
  if (!bottom || !top) throw new Error("Could not separate the case at the height datum.");
  const caps = bottom.faces.filter(face =>
    face.geomType === "PLANE" && Math.abs(face.center.z - seam) < 0.00001 && face.normalAt().z > 0.99);
  if (caps.length !== 1) throw new Error("The case wall section is not continuous.");
  const extension = basicFaceExtrusion(caps[0], new Vector([0, 0, rise]));
  return bottom.fuse(extension, booleanOptions).fuse(top.translateZ(rise), booleanOptions);
}

function outlineFace(points, holes, bottom) {
  function faceFor(outline) {
    const area = outline.reduce((sum, [x, y], i) => {
      const [u, v] = outline[(i + 1) % outline.length];
      return sum + x * v - y * u;
    }, 0);
    if (Math.abs(area) < 0.000001) throw new Error("An SVG outline has no usable area.");
    const ccw = area < 0 ? outline.slice().reverse() : outline;
    return makePolygon(ccw.map(([x, y]) => [x, y, bottom]));
  }
  let face = faceFor(points);
  if (holes.length) face = addHolesInFace(face, holes.map(contour => faceFor(contour).outerWire()));
  return face;
}

function polygon(points, holes, bottom, depth) {
  return basicFaceExtrusion(outlineFace(points, holes, bottom), new Vector([0, 0, depth]));
}

function regularPolygon(x, y, radius, sides) {
  return Array.from({length: sides}, (_, i) => {
    const angle = i * 2 * Math.PI / sides;
    return [x + radius * Math.cos(angle), y + radius * Math.sin(angle)];
  });
}

function capsule(x, y, width, length, z, depth) {
  const radius = width / 2, span = length / 2 - radius;
  const middle = makeBox([x - span, y - radius, z], [x + span, y + radius, z + depth]);
  return middle.fuse(makeCylinder(radius, depth, [x - span, y, z]))
    .fuse(makeCylinder(radius, depth, [x + span, y, z]));
}

function grille(pattern, vectors, z, depth) {
  const cutters = [];
  switch (pattern) {
    case "round":
      for (let row = 0; row < 6; row++) {
        for (let col = 0; col < 8; col++) {
          cutters.push(makeCylinder(2.05, depth, [13.5 + col * 6.4, 10 + row * 7, z]));
        }
      }
      break;
    case "slots":
      for (let row = 0; row < 7; row++) {
        for (let col = 0; col < 3; col++) {
          cutters.push(capsule(17 + col * 18.7, 9 + row * 6.4, 3, 13, z, depth));
        }
      }
      break;
    case "hex":
      for (let row = 0; row < 6; row++) {
        for (let col = 0; col < 7; col++) {
          cutters.push(polygon(regularPolygon(13 + col * 7 + (row % 2) * 3.5, 10 + row * 7, 2.65, 6),
            [], z, depth));
        }
      }
      break;
    case "svg":
      return vectors.map(({outer, holes}) => polygon(outer, holes, z, depth));
    case "solid":
      break;
    default:
      throw new Error("Unknown grille pattern.");
  }
  return cutters;
}

function raspberryFace(lid, top, floor, rotation) {
  // The recessed stock logo has a planar bottom inside this rectangle.
  const [left, near, right, far] = STOCK_LOGO_FIELD;
  const original = lid.faces.find(face => {
    if (face.geomType !== "PLANE" || Math.abs(face.center.z - (top - 0.5)) > 0.001) return false;
    const bounds = face.boundingBox;
    const [[x0, y0], [x1, y1]] = bounds.bounds;
    bounds.delete();
    return x0 > left && x1 < right && y0 > near && y1 < far;
  });
  if (!original) throw new Error("The stock Raspberry Pi logo is missing from this lid.");
  const face = original.rotate(rotation, [0, 0, top - 0.5], [0, 0, 1]);
  const bounds = face.boundingBox;
  const [[x0, y0], [x1, y1]] = bounds.bounds;
  bounds.delete();
  const {from, to, scale} = artworkFit([x0,y0,x1,y1], LOGO_FIELD, LOGO_MARGIN);
  const z = top - 0.5;
  return face.scale(scale, [...from, z]).translate([to[0] - from[0], to[1] - from[1], floor - z]);
}

/** Custom contours arrive in the grille-free strip above the I/O ports. */
export function editRoof(lid, roof, config) {
  return editLogo(editGrille(lid, roof, config), roof, config);
}

export function editLogo(lid, roof, {logoVectors = [], raspberryRotation = null}) {
  const top = roof + ROOF_THICKNESS;
  const floor = top - 0.65;
  const logoFaces = raspberryRotation === null ? [] : [raspberryFace(lid, top, floor, raspberryRotation)];
  if (logoVectors.length) {
    const [x0,y0,x1,y1] = artworkBounds(logoVectors);
    const [left,near,right,far] = LOGO_FIELD;
    if (x0 < left || y0 < near || x1 > right || y1 > far) {
      throw new Error("The logo must fit in the solid strip above the ports.");
    }
    logoFaces.push(...logoVectors.map(({outer, holes}) => outlineFace(outer, holes, floor)));
  }
  lid = lid.fuse(boxIn(STOCK_LOGO_FIELD, top - 0.9, top), booleanOptions);
  if (!logoFaces.length) return {lid, logo: []};
  // Filled SVG outlines can overlap. Fuse them before exporting material volumes.
  function extrude(depth) {
    const [first, ...rest] = logoFaces.map(face => basicFaceExtrusion(face, new Vector([0, 0, depth])));
    return rest.length ? rest.reduce((art, piece) => art.fuse(piece), first).solids : [first];
  }
  return {lid: lid.cut(makeCompound(extrude(0.75)), booleanOptions), logo: extrude(0.65)};
}

export function editGrille(lid, roof, {gpio, pattern, grilleVectors = []}) {
  const top = roof + ROOF_THICKNESS;
  if (!gpio) lid = lid.fuse(boxIn(GPIO_FIELD, roof, top), booleanOptions);
  if (pattern !== "original") {
    // Replace the original grille and its projecting underside ribs.
    lid = lid.cut(boxIn(VENT_FIELD, roof - 3.15, top + 0.2), booleanOptions)
      .fuse(boxIn(VENT_FIELD, roof, top, 0.08), booleanOptions);
    const holes = grille(pattern, grilleVectors, roof - 0.1, ROOF_THICKNESS + 0.2);
    if (holes.length) lid = lid.cut(makeCompound(holes), booleanOptions);
  }
  return lid;
}

export function ensureSolid(oc, shape, label) {
  const check = new oc.BRepCheck_Analyzer(shape.wrapped, true, false, false);
  try {
    if (shape.solids.length !== 1 || !check.IsValid() || !(measureVolume(shape) > 0)) {
      throw new Error(`${label} must be one solid. Check for disconnected or overlapping SVG shapes.`);
    }
  } finally {
    check.delete();
  }
}

export function exportCaseSTEP(oc, parts) {
  const owned = [];
  const own = item => { owned.push(item); return item; };
  const labelText = name => own(new oc.TCollection_ExtendedString(name, true));
  const filename = "/case-studio.step";
  try {
    const doc = own(new oc.TDocStd_Document(labelText("XmlOcaf")));
    const main = own(doc.Main());
    const tool = own(oc.XCAFDoc_DocumentTool.ShapeTool(main));
    const colors = own(oc.XCAFDoc_DocumentTool.ColorTool(main));
    const root = own(tool.NewShape());
    own(oc.TDataStd_Name.Set(root, labelText("Raspberry Pi case")));
    const placement = own(new oc.TopLoc_Location());
    for (const {shape, color, name} of parts) {
      const part = own(tool.NewShape());
      tool.SetShape(part, shape.wrapped);
      own(oc.TDataStd_Name.Set(part, labelText(name)));
      const rgb = color.slice(1).match(/../g).map(hex => parseInt(hex, 16) / 255);
      const rgba = own(new oc.Quantity_ColorRGBA(...rgb, 1));
      colors.SetColor(part, rgba, oc.XCAFDoc_ColorType.XCAFDoc_ColorSurf);
      const occurrence = own(tool.AddComponent(root, part, placement));
      own(oc.TDataStd_Name.Set(occurrence, labelText(name)));
    }
    tool.UpdateAssemblies();
    const writer = own(new oc.STEPCAFControl_Writer());
    oc.Interface_Static.SetCVal("write.step.unit", "MM");
    oc.Interface_Static.SetIVal("write.step.assembly", 2);
    oc.Interface_Static.SetIVal("write.surfacecurve.mode", 0);
    if (!writer.Perform(doc, filename, own(new oc.Message_ProgressRange()))) {
      throw new Error("Could not write the STEP assembly.");
    }
    const step = new TextDecoder().decode(oc.FS.readFile(filename));
    oc.FS.unlink(filename);
    return step.replace(/FILE_DESCRIPTION\s*\(.*?\);/s,
      "FILE_DESCRIPTION(('CaseStudio adaptation of jeepers01, Thingiverse 6489077; CC BY-NC-SA'),'2;1');");
  } finally {
    for (const item of owned.reverse()) item.delete();
  }
}

export function displayMesh(shape) {
  const {vertices, triangles} = shape.mesh({tolerance: 0.035, angularTolerance: 0.14});
  if (!triangles.length) throw new Error("The CAD kernel returned an empty mesh.");
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < vertices.length; i++) {
    const axis = i % 3;
    min[axis] = Math.min(min[axis], vertices[i]);
    max[axis] = Math.max(max[axis], vertices[i]);
  }
  return {points: Float32Array.from(vertices), faces: Uint32Array.from(triangles), min, max};
}
