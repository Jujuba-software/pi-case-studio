/* SPDX-License-Identifier: MIT */
import {readFile, writeFile} from "node:fs/promises";
import path from "node:path";
import getKernel from "replicad-opencascadejs";
import {strToU8, zipSync} from "fflate";
import {
  displayMesh, editGrille, editLogo, ensureSolid, exportCaseSTEP, importSTEP, ROOF_THICKNESS, setOC,
} from "./geometry.mjs";
import {lidParts, previewPart, standardLidKey, STANDARD_GRILLES, STANDARD_LOGOS} from "./lid-library.mjs";
import {printPart} from "./print.mjs";

const [input, destination, stem] = process.argv.slice(2);
const oc = await getKernel();
setOC(oc);
const stock = await importSTEP(new Blob([await readFile(path.join(input, "step/parts", `${stem}.step`))]));
const roof = Math.round((stock.boundingBox.bounds[1][2] - ROOF_THICKNESS) * 1000) / 1000;
const encode = data => Buffer.from(data.buffer, data.byteOffset, data.byteLength).toString("base64");
for (const pattern of STANDARD_GRILLES) {
  for (const gpio of [true, false]) {
    const grilled = editGrille(stock, roof, {gpio, pattern});
    for (const rotation of STANDARD_LOGOS) {
      const key = standardLidKey(stem, {
        height: "", pattern, gpio, logoMode: rotation === null ? "none" : "raspberry", rotation,
      });
      try {
        const {lid, logo} = editLogo(grilled, roof, {raspberryRotation: rotation});
        const parts = lidParts(lid, logo);
        const rendered = parts.map(part => {
          ensureSolid(oc, part.shape, part.name);
          return previewPart(part, displayMesh(part.shape));
        });
        const preview = rendered.map(({mesh, ...part}) => ({
          ...part, mesh: {...mesh, points: encode(mesh.points), faces: encode(mesh.faces)},
        }));
        await writeFile(path.join(destination, `${key}.zip`), zipSync({
          "preview.json": strToU8(JSON.stringify(preview)),
          "lid.3mf": printPart(stem, rendered, true),
          "lid.step": strToU8(exportCaseSTEP(oc, parts)),
        }, {level: 3}));
        for (const {shape} of parts) shape.delete();
      } catch (error) {
        throw new Error(`Could not pre-generate ${key}: ${error.message}`, {cause: error});
      }
    }
    if (grilled !== stock) grilled.delete();
  }
  console.error(`Generated ${stem}: ${pattern} grille`);
}
stock.delete();
