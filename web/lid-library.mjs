/* SPDX-License-Identifier: MIT */

export const STANDARD_GRILLES = ["original", "round", "slots", "hex", "solid"];
export const STANDARD_LOGOS = [null, 0, 90, 180, 270];

export function standardLidKey(lid, {height, pattern, gpio, logoMode, rotation}) {
  if (height !== "" || !STANDARD_GRILLES.includes(pattern) ||
      (logoMode !== "none" && logoMode !== "raspberry")) return null;
  return `${lid}-${pattern}-${gpio ? "slot" : "closed"}-${logoMode === "none" ? "plain" : `raspberry-${rotation}`}`;
}

export function copyGroup(shapes, role, name, color, material = 0) {
  return shapes.map((shape, index) => ({
    shape, role, name: shapes.length === 1 ? name : `${name} ${index + 1}`, color, material,
  }));
}

export function lidParts(lid, logo) {
  return [
    ...copyGroup([lid], "lid", "Lid", "#7B9EAF"),
    ...copyGroup(logo, "logo", "Logo inlay", "#68BDDE", 1),
  ];
}

export function previewPart({shape, ...part}, mesh) {
  return {...part, color: part.color.slice(1).match(/../g).map(hex => parseInt(hex, 16) / 255), mesh};
}
