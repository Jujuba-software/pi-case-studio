/* SPDX-License-Identifier: MIT */
import { SVGLoader } from "three/addons/loaders/SVGLoader.js";

const elements = new Set(["svg", "g", "path", "circle", "ellipse", "rect", "polygon", "polyline", "line"]);
const metadata = new Set(["metadata", "title", "desc"]);

export const LOGO_FIELD = [66, 5.5, 90.5, 57.5];
export const LOGO_MARGIN = 1.1;

export function artworkBounds(shapes) {
  const bounds = [Infinity, Infinity, -Infinity, -Infinity];
  for (const {outer} of shapes) {
    for (const [x, y] of outer) {
      bounds[0] = Math.min(bounds[0], x);
      bounds[1] = Math.min(bounds[1], y);
      bounds[2] = Math.max(bounds[2], x);
      bounds[3] = Math.max(bounds[3], y);
    }
  }
  return bounds;
}

export function artworkFit([xmin, ymin, xmax, ymax], [x0, y0, x1, y1], margin) {
  if (xmax <= xmin || ymax <= ymin) throw new Error("The artwork needs a filled area.");
  return {
    from: [(xmin + xmax) / 2, (ymin + ymax) / 2],
    to: [(x0 + x1) / 2, (y0 + y1) / 2],
    scale: Math.min((x1 - x0 - 2 * margin) / (xmax - xmin), (y1 - y0 - 2 * margin) / (ymax - ymin)),
  };
}

export function stripSVGDoctype(text) {
  // Discard the standard external declaration before the browser parses the XML.
  const cleaned = text.replace(/<!DOCTYPE\s+svg\s+PUBLIC\s+(["'])-\/\/W3C\/\/DTD SVG 1\.[01]\/\/EN\1\s+(["'])https?:\/\/www\.w3\.org\/TR\/[\w./-]+\.dtd\2\s*>/, "");
  if (/<!DOCTYPE|<!ENTITY/i.test(cleaned)) {
    throw new Error("Export the SVG without custom document types or entities.");
  }
  return cleaned;
}

/** Parse artwork as data. Never add the uploaded document to the page. */
export function readArtwork(text, field, margin = 1.4, rotation = 0) {
  if (text.length > 160_000) throw new Error("Use an SVG under 160 KB.");
  const doc = new DOMParser().parseFromString(stripSVGDoctype(text), "image/svg+xml");
  if (doc.querySelector("parsererror") || doc.documentElement.localName !== "svg") {
    throw new Error("Choose a valid SVG file.");
  }
  for (const node of [...doc.querySelectorAll("*")]) {
    if (metadata.has(node.localName)) {
      node.remove();
      continue;
    }
    if (!node.isConnected) continue;
    if (!elements.has(node.localName) || node.namespaceURI !== "http://www.w3.org/2000/svg") {
      throw new Error("Export the artwork as filled outlines. Text, images and clipping masks need conversion to paths.");
    }
    for (const attribute of [...node.attributes]) {
      if (/^on/i.test(attribute.name) || /href$|src$/i.test(attribute.name) ||
          /url\s*\(/i.test(attribute.value)) {
        throw new Error("Use an SVG without links, scripts or external resources.");
      }
    }
  }
  const {paths} = new SVGLoader().parse(new XMLSerializer().serializeToString(doc));
  const shapes = paths.filter(path => {
    const style = path.userData.style;
    return style.fill !== "none" && style.fillOpacity !== 0 && style.display !== "none" &&
      style.visibility !== "hidden";
  }).flatMap(path => SVGLoader.createShapes(path));
  if (!shapes.length || shapes.length > 64) throw new Error("Use between 1 and 64 filled shapes in the SVG.");
  const radians = rotation * Math.PI / 180;
  const cos = Math.cos(radians), sin = Math.sin(radians);
  // Convert SVG's downward Y to the top view of the lid before rotating.
  const points = curve => curve.getPoints(12).map(({x, y}) => [x * cos + y * sin, x * sin - y * cos]);
  const raw = shapes.map(shape => ({outer: points(shape), holes: shape.holes.map(points)}));
  const all = raw.flatMap(({outer, holes}) => [outer, ...holes]).flat();
  if (all.length > 3200 || all.some(point => !point.every(Number.isFinite))) {
    throw new Error("Simplify the SVG to fewer than 3,200 outline points.");
  }
  const {from, to, scale} = artworkFit(artworkBounds(raw), field, margin);
  const mapped = contour => normalizeContour(contour.map(([x, y]) => [
    to[0] + (x - from[0]) * scale,
    to[1] + (y - from[1]) * scale,
  ]));
  return raw.map(({outer, holes}) => ({outer: mapped(outer), holes: holes.map(mapped)}));
}

function normalizeContour(contour) {
  // Keep outline vertices apart by at least the CAD precision after scaling.
  const points = [];
  for (const pair of contour) {
    const point = pair.map(value => Math.round(value * 10000) / 10000);
    if (point.toString() !== points.at(-1)?.toString()) points.push(point);
  }
  if (points[0]?.toString() === points.at(-1)?.toString()) points.pop();
  if (points.length < 3) throw new Error("An SVG outline is too small after scaling.");
  return points;
}
