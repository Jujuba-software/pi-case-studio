import assert from "node:assert/strict";
import {test} from "node:test";
import {strFromU8, unzipSync} from "fflate";
import getKernel from "replicad-opencascadejs";
import {makeBox, measureVolume} from "replicad";
import {printPart, weld} from "./print.mjs";
import {displayMesh, editRoof, ensureSolid, exportCaseSTEP, extendHeight, setOC} from "./geometry.mjs";
import {extendMeshHeight} from "./mesh-height.mjs";
import {standardLidKey} from "./lid-library.mjs";

function tetra(z) {
  return {
    points: new Float32Array([0,0,z, 1,0,z, 0,1,z, 0,0,z+1]),
    faces: new Uint32Array([0,2,1, 0,1,3, 0,3,2, 1,2,3]),
  };
}

test("3MF keeps the flipped inlay registered in one print object", () => {
  const parts = [
    {mesh: tetra(10), material: 0, name: "Lid"},
    {mesh: tetra(9), material: 1, name: "Logo"},
  ];
  const files = unzipSync(printPart("Lid", parts, true));
  const model = strFromU8(files["3D/3dmodel.model"]);
  const slicer = strFromU8(files["Metadata/Slic3r_PE_model.config"]);
  assert.equal(model.match(/<item /g).length, 1);
  assert.match(model, /<vertex x="0.00000" y="1.00000" z="1.00000"/);
  assert.match(model, /<vertex x="0.00000" y="1.00000" z="2.00000"/);
  assert.match(slicer, /firstid="4" lastid="7"/);
  assert.match(slicer, /key="extruder" value="2"/);
});

test("refuses an open mesh rather than downloading a broken print part", () => {
  const mesh = tetra(0);
  mesh.faces = mesh.faces.slice(0, -3);
  assert.throws(() => weld(mesh, "Logo"), /closed printable solid/);
});

test("custom inputs cannot select an already generated lid", () => {
  const standard = {height: "", pattern: "original", gpio: true, logoMode: "raspberry", rotation: 0};
  const first = standardLidKey("lid-open", standard);
  assert.ok(first);
  assert.notEqual(standardLidKey("lid-open", {...standard, rotation: 90}), first);
  assert.notEqual(standardLidKey("lid-open", {...standard, gpio: false}), first);
  for (const custom of [{height: "20"}, {pattern: "svg"}, {logoMode: "svg"}, {logoMode: "text"}]) {
    assert.equal(standardLidKey("lid-open", {...standard, ...custom}), null);
  }
});

const kernel = getKernel().then(oc => { setOC(oc); return oc; });

test("STEP contains a named assembly with distinct case solids", async () => {
  const oc = await kernel;
  const step = exportCaseSTEP(oc, [
    {shape: makeBox([0, 0, 0], [9, 5, 10]), name: "Shell", color: "#445566"},
    {shape: makeBox([0, 0, 10], [9, 5, 12]), name: "Lid", color: "#778899"},
  ]);
  assert.match(step, /PRODUCT\('Raspberry Pi case'/);
  assert.match(step, /PRODUCT\('Shell'/);
  assert.match(step, /PRODUCT\('Lid'/);
  assert.equal(step.match(/NEXT_ASSEMBLY_USAGE_OCCURRENCE\(/g).length, 2);
  assert.match(step, /NEXT_ASSEMBLY_USAGE_OCCURRENCE\('[^']*','Shell'/);
  assert.match(step, /NEXT_ASSEMBLY_USAGE_OCCURRENCE\('[^']*','Lid'/);
});

test("raising the native wall retains its floor datum", async () => {
  const oc = await kernel;
  const raised = extendHeight(makeBox([0, 0, 0], [9, 5, 10]), 7, 8);
  ensureSolid(oc, raised, "fixture wall");
  const [bottom, top] = raised.boundingBox.bounds;
  assert.ok(Math.abs(bottom[2]) < 0.001 && Math.abs(top[2] - 18) < 0.001);
  assert.ok(Math.abs(measureVolume(raised) - 9 * 5 * 18) < 0.001);
});

test("the print height seam keeps its triangles closed and matches the STEP volume", async () => {
  await kernel;
  const wall = makeBox([0, 0, -2], [9, 5, 10]).cut(makeBox([1, 1, -3], [8, 4, 11]));
  const raised = extendMeshHeight(displayMesh(wall), 7, 8);
  const {points, faces} = weld(raised, "Raised shell");
  const volume = faces.reduce((sum, [i, j, k]) => {
    const [a, b, c] = [points[i], points[j], points[k]];
    return sum + a.reduce((dot, n, axis) =>
      dot + n * (b[(axis + 1) % 3] * c[(axis + 2) % 3] - b[(axis + 2) % 3] * c[(axis + 1) % 3]), 0);
  }, 0) / 6e15;
  assert.equal(Math.min(...points.map(point => point[2])), -200000);
  assert.ok(Math.abs(volume - measureVolume(extendHeight(wall, 7, 8))) < 0.001);
});

test("the native logo inlay keeps an enclosed SVG counter", async () => {
  const oc = await kernel;
  const stock = makeBox([0,0,30.1],[94,63,32.6]);
  const {lid, logo} = editRoof(stock, 30.1, {
    gpio: true, pattern: "original", logoVectors: [{
      outer: [[74,29],[85,29],[85,35],[74,35]],
      holes: [[[76,30],[83,30],[83,34],[76,34]]],
    }],
  });
  ensureSolid(oc, lid, "fixture lid");
  ensureSolid(oc, logo[0], "fixture logo");
  assert.ok(Math.abs(measureVolume(logo[0]) - (11 * 6 - 7 * 4) * 0.65) < 0.001);
  assert.ok(Math.abs(measureVolume(lid) + measureVolume(logo[0]) - measureVolume(stock)) < 0.001);
});

test("logo modes leave the grille and GPIO slot unchanged", async () => {
  const oc = await kernel;
  const vent = makeBox([34,12,30],[40,23,33]);
  const slot = makeBox([9,52.25,30],[63,58.25,33]);
  const stockPocket = makeBox([74,28,32.1],[84,35,33]);
  const blank = makeBox([0,0,30.1],[94,63,32.6]).cut(vent).cut(slot);
  const stock = blank.cut(stockPocket);
  const opts = {gpio: true, pattern: "original"};
  const clean = editRoof(stock, 30.1, opts);
  assert.equal(clean.logo.length, 0);
  assert.ok(Math.abs(measureVolume(clean.lid) - measureVolume(blank)) < 0.001);
  const artwork = [{outer: [[70,21],[88,21],[88,27],[70,27]], holes: []}];
  const custom = editRoof(stock, 30.1, {...opts, logoVectors: artwork});
  const raspberry = editRoof(stock, 30.1, {...opts, raspberryRotation: 90});
  for (const {lid, logo} of [clean, custom, raspberry]) {
    ensureSolid(oc, lid, "lid");
    assert.ok(measureVolume(lid.intersect(vent)) < 0.001);
    assert.ok(measureVolume(lid.intersect(slot)) < 0.001);
    for (const shape of logo) {
      ensureSolid(oc, shape, "logo");
      assert.ok(shape.boundingBox.bounds[0][0] > 66);
      assert.ok(measureVolume(lid.intersect(shape)) < 0.001);
    }
  }
  const {width, height} = raspberry.logo[0].boundingBox;
  assert.ok(Math.abs(width / height - 7 / 10) < 0.001);
  assert.throws(() => editRoof(stock, 30.1, {
    ...opts, logoVectors: [{outer: [[5,21],[89,21],[89,27],[5,27]], holes: []}],
  }), /solid strip/);
});

test("overlapping filled SVG outlines export as one inlay", async () => {
  const oc = await kernel;
  const stock = makeBox([0,0,30.1],[94,63,32.6]);
  const {lid, logo} = editRoof(stock, 30.1, {
    gpio: true, pattern: "original", logoVectors: [
      {outer: [[70,22],[80,22],[80,32],[70,32]], holes: []},
      {outer: [[72,24],[75,24],[75,28],[72,28]], holes: []},
      {outer: [[77,27],[85,27],[85,35],[77,35]], holes: []},
    ],
  });
  assert.equal(logo.length, 1);
  ensureSolid(oc, logo[0], "union of the filled outlines");
  assert.ok(Math.abs(measureVolume(logo[0]) - (100 + 64 - 15) * 0.65) < 0.001);
  assert.ok(Math.abs(measureVolume(lid) + measureVolume(logo[0]) - measureVolume(stock)) < 0.001);
});
