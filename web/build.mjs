/* SPDX-License-Identifier: MIT */
import {build} from "esbuild";
import {spawn} from "node:child_process";
import {cp, mkdir, readFile, writeFile} from "node:fs/promises";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {publishSources} from "./kernel-sources.mjs";

const web = path.dirname(fileURLToPath(import.meta.url));
const root = path.dirname(web);
const [destination, ...args] = process.argv.slice(2);
if (!destination || destination.startsWith("--")) {
  console.error("Usage: npm --prefix web run build -- SITE_DIR [--revision SHA]");
  process.exit(2);
}
const site = path.resolve(destination);
const input = path.join(root, "output");
const modules = path.join(web, "node_modules");

function run(command, argv, stdio = "inherit") {
  return new Promise((resolve, reject) => {
    const child = spawn(command, argv, {cwd: root, stdio});
    child.on("error", reject);
    child.on("exit", (status, signal) => {
      if (status === 0) resolve();
      else reject(new Error(`${argv[0]} failed (${signal || status}).`));
    });
  });
}

await mkdir(path.join(site, "assets"), {recursive: true});
await mkdir(path.join(site, "kernel"), {recursive: true});
await mkdir(path.join(site, "third-party"), {recursive: true});
const library = path.join(site, "assets/lids");
await mkdir(library, {recursive: true});
const configs = JSON.parse(await readFile(path.join(input, "configurations.json"), "utf8"));
const lids = [...new Set(Object.values(configs).map(item => item.parts[1]))];
const basePrints = [...new Set(Object.values(configs).flatMap(item =>
  [item.print_files[0], item.print_files[2]].filter(Boolean)))];
await mkdir(path.join(site, "assets/prints"), {recursive: true});

async function buildLibrary() {
  // Use one fresh CAD heap per lid family and limit peak memory during the build.
  for (let i = 0; i < lids.length; i += 3) {
    await Promise.all(lids.slice(i, i + 3).map(lid => run(process.execPath,
      [path.join(web, "build-lids.mjs"), input, library, lid], ["ignore", "ignore", "inherit"])));
  }
}

await Promise.all([
  buildLibrary(),
  run(path.join(root, "scripts/run_cq.sh"), [
    "scripts/build_studio.py", "--input-dir", input, "--output", path.join(site, "index.html"), ...args,
  ]),
  build({entryPoints: [path.join(web, "studio.mjs")], outfile: path.join(site, "studio.js"),
    bundle: true, minify: true, format: "esm", target: "es2022", legalComments: "inline"}),
  build({entryPoints: [path.join(web, "case-worker.mjs")], outfile: path.join(site, "case-worker.js"),
    bundle: true, minify: true, format: "esm", target: "es2022",
    external: ["./kernel/*"], legalComments: "inline"}),
  cp(path.join(web, "studio.css"), path.join(site, "studio.css")),
  cp(path.join(web, "fonts/Archivo-Bold.ttf"), path.join(site, "assets/Archivo-Bold.ttf")),
  cp(path.join(web, "fonts/Archivo-OFL.txt"), path.join(site, "third-party/Archivo-OFL.txt")),
  cp(path.join(input, "step/parts"), path.join(site, "assets/parts"), {recursive: true}),
  ...basePrints.map(name => cp(path.join(input, "3mf", name), path.join(site, "assets/prints", name))),
  ...["MODEL-LICENSE.md", "original-license.txt"].map(name => cp(path.join(input, name), path.join(site, "assets", name))),
  ...["replicad_single.js", "replicad_single.wasm"].map(name =>
    cp(path.join(modules, "replicad-opencascadejs/dist", name), path.join(site, "kernel", name))),
]);
const licenses = {
  "replicad": "LICENSE",
  "replicad-opencascadejs": "LICENSE",
  "three": "LICENSE",
  "fflate": "LICENSE",
  "flatbush": "LICENSE",
  "opentype.js": "LICENSE",
};
await Promise.all(Object.entries(licenses).map(async ([pkg, name]) => {
  const source = path.join(modules, pkg, name);
  await cp(source, path.join(site, "third-party", `${pkg}.txt`));
}));
await publishSources(path.join(site, "third-party"));
const notes = await readFile(path.join(web, "third-party.html"), "utf8");
await writeFile(path.join(site, "third-party/index.html"), notes);
