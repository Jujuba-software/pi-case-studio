import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {test} from "node:test";
import {parse} from "opentype.js/dist/opentype.mjs";
import {textArtwork} from "./logo-text.mjs";

test("the bundled logo font produces valid path coordinates for RPI-05", () => {
  const {buffer} = Uint8Array.from(readFileSync(new URL("./fonts/Archivo-Bold.ttf", import.meta.url)));
  const svg = textArtwork(parse(buffer), "RPI-05");
  const paths = [...svg.matchAll(/<path d="([^"]+)"/g)].map(([, path]) => path);
  assert.equal(paths.length, 6);
  for (const path of paths) {
    assert.match(path, /^M-?[0-9]/);
    assert.doesNotMatch(path, /NaN|Infinity/);
  }
});
