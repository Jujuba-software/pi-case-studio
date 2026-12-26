import assert from "node:assert/strict";
import {test} from "node:test";
import {stripSVGDoctype} from "./svg.mjs";

const artwork = '<svg xmlns="http://www.w3.org/2000/svg"><circle r="3"/></svg>';
const declaration = '<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.0//EN"\r\n\t"http://www.w3.org/TR/2001/REC-SVG-20010904/DTD/svg10.dtd"';

test("accepts Wikimedia-style SVG declarations without passing a DTD to the parser", () => {
  const xml = '<?xml version="1.0" encoding="UTF-8"?>\r\n';
  assert.equal(stripSVGDoctype(`${xml}${declaration}>\r\n${artwork}`), `${xml}\r\n${artwork}`);
});

test("rejects document type subsets even when they start with the standard public ID", () => {
  assert.throws(() => stripSVGDoctype(`${declaration} [ ]>${artwork}`), /custom document types/);
});
