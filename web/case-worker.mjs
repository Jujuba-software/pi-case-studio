/* SPDX-License-Identifier: MIT */
import createKernel from "./kernel/replicad_single.js";
import {strToU8, zipSync} from "fflate";
import {
  displayMesh, editRoof, ensureSolid, exportCaseSTEP, extendHeight, importSTEP,
  LOW_ROOF, PCB_TOP, setOC,
} from "./geometry.mjs";
import {printPart} from "./print.mjs";
import {decodeMesh, extendMeshHeight} from "./mesh-height.mjs";
import {copyGroup, lidParts, previewPart} from "./lid-library.mjs";

const files = new Map();
let kernel;
let model;

function ready() {
  kernel ??= createKernel({locateFile: name => new URL(`./kernel/${name}`, import.meta.url).href})
    .then(oc => { setOC(oc); return oc; });
  return kernel;
}

function getFile(path) {
  if (!files.has(path)) {
    files.set(path, fetch(new URL(path, import.meta.url)).then(response => {
      if (!response.ok) throw new Error(`Could not load ${path.split("/").at(-1)}.`);
      return response.blob();
    }).catch(error => { files.delete(path); throw error; }));
  }
  return files.get(path);
}

async function loadPart(name) {
  if (!/^[a-z0-9+_-]+$/i.test(name)) throw new Error("Unknown part name.");
  return importSTEP(await getFile(`./assets/parts/${name}.step`));
}

function boundsVolume(shape) {
  const b = shape.boundingBox;
  try { return b.width * b.height * b.depth; }
  finally { b.delete(); }
}

async function loadBase(stock) {
  const [base, , floor] = stock.printParts;
  const [body, serviceFloor] = await Promise.all([
    loadPart(stock.mmuBase || base), floor ? loadPart(floor) : null,
  ]);
  return {base: body.solids.sort((a, b) => boundsVolume(b) - boundsVolume(a)), floor: serviceFloor};
}

async function build(oc, config, stock, seed, seedShell) {
  const cut = config.height !== null;
  const top = cut ? PCB_TOP + config.height : null;
  if (cut && (!Number.isFinite(top) || config.height < 0 || config.height > 65)) {
    throw new Error("Enter a HAT height from 0 to 65 mm above the Pi PCB.");
  }
  if (cut && stock.hatTop > top + 0.01) {
    throw new Error("That height is below the selected HAT. Choose a bare-board preset for a different HAT.");
  }
  const roof = cut ? Math.max(LOW_ROOF, top + 2) : stock.roof;
  const raised = cut && Math.abs(roof - stock.roof) > 0.005;
  const resize = raised ? seed : stock;
  const [, lidName] = resize.printParts;
  const rise = roof - resize.roof;
  const [{base, floor}, originalLid] = await Promise.all([loadBase(resize), loadPart(lidName)]);
  const [originalShell, ...windows] = base;
  // Separate above the shell grille and below the lid's snap tabs.
  const shell = raised ? extendHeight(originalShell, 26, rise) : originalShell;
  const tallLid = raised ? extendHeight(originalLid, 27.05, rise) : originalLid;
  const {lid, logo} = editRoof(tallLid, roof, {
    gpio: config.gpio, pattern: config.pattern, grilleVectors: config.grille, logoVectors: config.logo,
    raspberryRotation: config.raspberryRotation,
  });

  if (raised) ensureSolid(oc, shell, "The shell");
  ensureSolid(oc, lid, "The lid");
  if (logo.length) logo.forEach(solid => ensureSolid(oc, solid, "The logo inlay"));

  const groups = [
    copyGroup([shell], "shell", "Shell", "#4D5960"),
    copyGroup(windows, "led", "LED windows", "#58C2D7", 1),
    lidParts(lid, logo),
    copyGroup(floor ? [floor] : [], "floor", "Service floor", "#8A9DA5"),
  ];
  const solids = groups.flat();
  const preview = solids.filter(part =>
    ((part.role === "shell" || part.role === "led") && raised) ||
    part.role === "lid" || part.role === "logo")
    .map(part => previewPart(part, displayMesh(part.shape)));

  return {
    solids, preview, roof, raised, stock, seedShell, rise,
    height: roof + 2.5 - (stock.hub === "mega4" ? -9.5 : 0),
  };
}

async function zipWithNotices(entries) {
  for (const name of ["MODEL-LICENSE.md", "original-license.txt"]) {
    entries[name] = strToU8(await (await getFile(`./assets/${name}`)).text());
  }
  return zipSync(entries, {level: 3});
}

async function libraryPrintPack(stock, lid, lidName) {
  const entries = {[lidName]: lid};
  for (const name of [stock.printFiles.base, stock.printFiles.floor].filter(Boolean)) {
    entries[name] = new Uint8Array(await (await getFile(`./assets/prints/${name}`)).arrayBuffer());
  }
  return zipWithNotices(entries);
}

async function libraryStep(stock, step) {
  const [{base: [shell, ...windows], floor}, imported] = await Promise.all([
    loadBase(stock), importSTEP(new Blob([step])),
  ]);
  const [lid, ...logo] = imported.solids.sort((a, b) => boundsVolume(b) - boundsVolume(a));
  return exportCaseSTEP(await ready(), [
    ...copyGroup([shell], "shell", "Shell", "#4D5960"),
    ...copyGroup(windows, "led", "LED windows", "#58C2D7", 1),
    ...lidParts(lid, logo),
    ...copyGroup(floor ? [floor] : [], "floor", "Service floor", "#8A9DA5"),
  ]);
}

async function printPack(current, filename) {
  const {stock, solids, raised} = current;
  const groups = [
    ["base", ["shell", "led"], false, raised],
    ["lid", ["lid", "logo"], true, true],
    ["floor", ["floor"], false, false],
  ];
  const entries = {};
  for (const [name, roles, flip, changed] of groups) {
    const matching = solids.filter(part => roles.includes(part.role));
    if (!matching.length) continue;
    const stockFile = stock.printFiles[name];
    if (!changed && stockFile) {
      entries[stockFile] = new Uint8Array(await (await getFile(`./assets/prints/${stockFile}`)).arrayBuffer());
    } else {
      const label = `${filename}-${name}`;
      const shellMesh = name === "base" && raised
        ? extendMeshHeight(decodeMesh(current.seedShell), 26, current.rise)
        : null;
      entries[`${label}.3mf`] = printPart(label, matching.map(part => ({
        name: part.name, material: part.material,
        mesh: part.role === "shell" && shellMesh ? shellMesh : displayMesh(part.shape),
      })), flip);
    }
  }
  return zipWithNotices(entries);
}

self.onmessage = async ({data}) => {
  try {
    if (data.action === "build") {
      const oc = await ready();
      const next = await build(oc, data.config, data.preset, data.seed, data.seedShell);
      if (model) for (const part of model.solids) part.shape.delete();
      model = next;
      const preview = next.preview;
      next.preview = [];
      self.postMessage({id: data.id, preview, height: next.height, roof: next.roof},
        preview.flatMap(part => [part.mesh.points.buffer, part.mesh.faces.buffer]));
    } else if (data.action === "library-3mf") {
      const output = await libraryPrintPack(data.preset, data.lid, data.lidName);
      self.postMessage({id: data.id, output}, [output.buffer]);
    } else if (data.action === "library-step") {
      await ready();
      self.postMessage({id: data.id, output: await libraryStep(data.preset, data.step)});
    } else if (model && data.action === "3mf") {
      const output = await printPack(model, data.filename);
      self.postMessage({id: data.id, output}, [output.buffer]);
    } else if (model && data.action === "step") {
      self.postMessage({id: data.id, output: exportCaseSTEP(await ready(), model.solids)});
    } else {
      throw new Error("Update the current model before downloading.");
    }
  } catch (error) {
    self.postMessage({id: data.id, error: error instanceof Error ? error.message : "The CAD kernel could not complete this shape."});
  }
};
