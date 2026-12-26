/* SPDX-License-Identifier: MIT */
import {parse} from "opentype.js/dist/opentype.mjs";

function pathData(commands) {
  // OpenType.js 2.0 can emit NaN while rounding coordinates close to an integer.
  return commands.map(({type, x1, y1, x2, y2, x, y}) => {
    const numbers = [x1, y1, x2, y2, x, y].filter(value => value !== undefined);
    if (!numbers.every(Number.isFinite)) throw new Error("The logo font returned an invalid outline.");
    return type + numbers.map(value => value.toFixed(3)).join(" ");
  }).join(" ");
}

export function textArtwork(font, text) {
  const value = text.trim().normalize("NFC");
  if (!value || value.length > 32) throw new Error("Enter 1 to 32 characters for the logo.");
  let x = 0;
  const paths = [];
  for (const character of value) {
    const glyph = font.charToGlyph(character);
    if (!glyph.index) throw new Error("The logo font does not include every character in this text.");
    const path = pathData(glyph.getPath(x, 0, 100).commands);
    if (path) paths.push(`<path d="${path}"/>`);
    x += glyph.advanceWidth / font.unitsPerEm * 100 + 1.5;
  }
  return `<svg xmlns="http://www.w3.org/2000/svg">${paths.join("")}</svg>`;
}

let font;
export async function loadLogoFont() {
  font ??= fetch(new URL("./assets/Archivo-Bold.ttf", import.meta.url)).then(async response => {
    if (!response.ok) throw new Error("Could not load the logo font.");
    return parse(await response.arrayBuffer());
  }).catch(error => { font = null; throw error; });
  return font;
}
