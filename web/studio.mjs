/* SPDX-License-Identifier: MIT */
import {strFromU8, unzipSync} from "fflate";
import {decodeMesh} from "./mesh-height.mjs";
import {standardLidKey} from "./lid-library.mjs";
import {readArtwork, LOGO_FIELD, LOGO_MARGIN} from "./svg.mjs";
import {loadLogoFont, textArtwork} from "./logo-text.mjs";

const byId = id => document.getElementById(id);
const metadata = document.getElementById("mesh-data");
const {variants: presets, meshes} = window.caseStudioData ?? JSON.parse(metadata.textContent);
const cases = new Map(presets.map(preset => [preset.id, preset]));
const chooser = byId("variant");
const sbc = byId("sbc");
const hat = byId("hat");
const mega4 = byId("mega4");
const form = byId("case-form");
const status = byId("build-status");
const height = byId("hat-height");
const gpio = byId("gpio-slot");
const pattern = byId("grille-pattern");
const grilleFile = byId("grille-svg");
const logoMode = byId("logo-mode");
const logoRotation = byId("logo-rotation");
const logoText = byId("logo-text");
const logoFile = byId("logo-svg");
const updateButton = byId("apply-case");
const downloadButtons = [...document.querySelectorAll("[data-download]")];

byId("studio-preset").append(byId("preset-control"));
chooser.disabled = false;
if (!chooser.options.length) {
  for (const item of presets) chooser.add(new Option(item.label, item.id));
}

const boardLabels = {"pi3b-plus":"Raspberry Pi 3B+", pi4b:"Raspberry Pi 4B", pi5:"Raspberry Pi 5"};
const hatLabels = {none:"None", p33:"P33 PoE / NVMe", waveshare:"Waveshare PoE HAT", geeekpi:"GeeekPi PoE HAT"};
const availableBoards = new Set(presets.map(preset => preset.board));
for (const [key, label] of Object.entries(boardLabels)) {
  if (availableBoards.has(key)) sbc.add(new Option(label, key));
}

function selectPreset(preferredHat) {
  const candidates = presets.filter(preset => preset.board === sbc.value &&
    preset.hub === (mega4.checked ? "mega4" : "none"));
  const availableHats = new Set(candidates.map(preset => preset.hat));
  const compatibleHat = availableHats.has(preferredHat) ? preferredHat : "none";
  hat.replaceChildren(...Object.entries(hatLabels).filter(([key]) => availableHats.has(key))
    .map(([key, label]) => new Option(label, key)));
  hat.value = compatibleHat;
  return candidates.find(preset => preset.hat === hat.value);
}

function workerClient() {
  const worker = new Worker(new URL("./case-worker.js", import.meta.url), {type: "module"});
  let next = 0;
  const pending = new Map();
  worker.addEventListener("message", ({data}) => {
    const job = pending.get(data.id);
    if (!job) return;
    pending.delete(data.id);
    if (data.error) job.reject(new Error(data.error));
    else job.resolve(data);
  });
  worker.addEventListener("error", () => close("The CAD engine stopped. Try updating the model again."));
  function close(message = "Model update cancelled.") {
    worker.terminate();
    for (const job of pending.values()) job.reject(new Error(message));
    pending.clear();
  }
  return {
    call(action, payload) {
      const id = ++next;
      return new Promise((resolve, reject) => {
        pending.set(id, {resolve, reject});
        worker.postMessage({id, action, ...payload});
      });
    },
    close,
  };
}

function message(text, error = false) {
  status.textContent = text;
  status.toggleAttribute("data-error", error);
}

const files = new WeakMap();
let nextFile = 0;
function fileKey(file) {
  if (!file) return null;
  if (!files.has(file)) files.set(file, ++nextFile);
  return files.get(file);
}

function selection() {
  const preset = selectPreset(hat.value);
  const settings = {
    height: height.validity.badInput ? "invalid" : height.value,
    gpio: gpio.checked,
    pattern: pattern.value,
    logoMode: logoMode.value,
    rotation: logoMode.value === "none" ? 0 : Number(logoRotation.value),
  };
  const grille = settings.pattern === "svg" ? grilleFile.files[0] : undefined;
  const logo = settings.logoMode === "svg" ? logoFile.files[0] : undefined;
  const text = settings.logoMode === "text" ? logoText.value.trim() : "";
  return {
    preset, settings, grille, logo, text,
    library: standardLidKey(preset.printParts[1], settings),
    key: JSON.stringify([preset.id, settings, text, fileKey(grille), fileKey(logo)]),
  };
}

async function artwork(file, bounds, margin, rotation) {
  if (file.size > 160_000) throw new Error("Use an SVG under 160 KB.");
  return readArtwork(await file.text(), bounds, margin, rotation);
}

async function customPayload(chosen) {
  const {preset, settings, grille, logo, text} = chosen;
  const seed = presets.find(item => item.board === preset.board && item.hub === preset.hub && item.hat === "none");
  const {height, gpio, pattern, logoMode, rotation} = settings;
  const config = {
    height: height === "" ? null : Number(height),
    gpio, pattern,
    grille: grille ? await artwork(grille, [8,5,64,51.2], 2) : [],
    raspberryRotation: logoMode === "raspberry" ? rotation : null,
    logo: logo ? await artwork(logo, LOGO_FIELD, LOGO_MARGIN, rotation) : [],
  };
  if (logoMode === "text") {
    config.logo = readArtwork(textArtwork(await loadLogoFont(), text), LOGO_FIELD, LOGO_MARGIN, rotation);
  }
  const seedShell = meshes[seed.parts.find(part => part.role === "shell").mesh];
  return {preset, seed, seedShell, config};
}

function filename(preset, custom) {
  const board = {"pi5":"pi5b","pi4b":"pi4b","pi3b-plus":"pi3b+"}[preset.board];
  const hat = {p33:"p33", waveshare:"waveshare", geeekpi:"geekpi"}[preset.hat];
  return [board, hat, preset.hub === "mega4" ? "mega4" : "", custom ? "custom" : ""].filter(Boolean).join("-");
}

function missingInput(chosen) {
  const {settings, grille, logo, text} = chosen;
  if (settings.pattern === "svg" && !grille) return "Choose a grille SVG to update the model.";
  if (settings.logoMode === "svg" && !logo) return "Choose a logo SVG to update the model.";
  if (settings.logoMode === "text" && !text) return "Enter logo text to update the model.";
  return "";
}

let selected, displayed, active, exporting;
const matches = () => displayed?.key === selected?.key && !!displayed;

function syncButtons() {
  const synced = matches();
  updateButton.disabled = !!(synced || selected.library || active || missingInput(selected));
  for (const button of downloadButtons) button.disabled = !synced || !!exporting;
}

function showModel(chosen, preview, modelHeight, extras) {
  displayed?.worker?.close();
  displayed = {...chosen, ...extras};
  chooser.value = chosen.preset.id;
  chooser.dispatchEvent(new Event("change"));
  document.dispatchEvent(new CustomEvent("case-preview", {detail: preview}));
  byId("studio-dimensions").textContent = `${modelHeight.toFixed(1)} mm case height`;
  message("Model up to date. Downloads are ready.");
}

async function loadStandard(chosen) {
  const controller = new AbortController();
  const task = {cancel: () => controller.abort()};
  active = task;
  message("Loading the standard model… Downloads will be available when it matches.");
  syncButtons();
  try {
    const response = await fetch(new URL(`./assets/lids/${chosen.library}.zip`, import.meta.url), {
      signal: controller.signal,
    });
    if (!response.ok) throw new Error("Could not load this standard model.");
    const asset = unzipSync(new Uint8Array(await response.arrayBuffer()));
    if (active !== task) return;
    const preview = JSON.parse(strFromU8(asset["preview.json"])).map(({mesh, ...part}) => ({
      ...part, mesh: {...mesh, ...decodeMesh(mesh)},
    }));
    const {roof, hub} = chosen.preset;
    showModel(chosen, preview, roof + 2.5 + (hub === "mega4" ? 9.5 : 0), {asset});
  } catch (error) {
    if (active === task) message(`${error.message} Downloads are disabled until the model matches.`, true);
  } finally {
    if (active === task) {
      active = null;
      syncButtons();
    }
  }
}

async function updateModel() {
  if (updateButton.disabled || !form.reportValidity()) return;
  const chosen = selected;
  const worker = workerClient();
  const task = {cancel: worker.close};
  active = task;
  message("Updating the model… Downloads will be available when it matches.");
  syncButtons();
  try {
    const payload = await customPayload(chosen);
    if (active !== task) return;
    const {preview, height} = await worker.call("build", payload);
    if (active === task) showModel(chosen, preview, height, {worker});
  } catch (error) {
    if (active === task) message(`${error.message} Downloads are disabled until the model matches.`, true);
  } finally {
    if (displayed?.worker !== worker) worker.close();
    if (active === task) {
      active = null;
      syncButtons();
    }
  }
}

async function download(format) {
  if (!matches() || exporting) return;
  const model = displayed;
  const worker = model.worker ?? workerClient();
  exporting = model;
  const stillMatches = () => displayed === model && matches();
  syncButtons();
  message(`Preparing ${format.toUpperCase()}…`);
  try {
    const zip = format === "3mf";
    const standard = !!model.asset;
    const stem = filename(model.preset, !standard);
    const defaults = model.settings.gpio && model.settings.pattern === "original" &&
      model.settings.logoMode === "raspberry" && model.settings.rotation === 0;
    const {output} = standard ? await worker.call(`library-${format}`, {
      preset: model.preset,
      ...(zip ? {lid: model.asset["lid.3mf"],
        lidName: (defaults && model.preset.printFiles.lid) || `${model.library}.3mf`}
        : {step: model.asset["lid.step"]}),
    }) : await worker.call(format, {filename: stem});
    if (!stillMatches()) return;
    const url = URL.createObjectURL(new Blob([output], {type: zip ? "application/zip" : "model/step"}));
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `${stem}${zip ? "-print.zip" : ".step"}`;
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    message(`${format.toUpperCase()} download ready.`);
  } catch (error) {
    if (stillMatches()) message(error.message, true);
  } finally {
    if (!model.worker) worker.close();
    exporting = null;
    syncButtons();
  }
}

function changed() {
  const next = selection();
  if (next.key === selected?.key && (active || matches() || !next.library)) return;
  selected = next;
  active?.cancel();
  active = null;
  byId("grille-file-control").hidden = pattern.value !== "svg";
  byId("logo-text-control").hidden = logoMode.value !== "text";
  byId("logo-svg-control").hidden = logoMode.value !== "svg";
  byId("logo-rotation-control").hidden = logoMode.value === "none";
  byId("logo-note").hidden = logoMode.value === "none";
  if (matches()) message("Model up to date. Downloads are ready.");
  else if (selected.library) loadStandard(selected);
  else message(missingInput(selected) || "Settings have changed. Select Update model to enable downloads.");
  syncButtons();
}

form.addEventListener("submit", event => { event.preventDefault(); updateModel(); });
form.addEventListener("input", changed);
form.addEventListener("change", changed);
for (const button of downloadButtons) button.addEventListener("click", () => download(button.dataset.download));
const initial = cases.get(chooser.value);
sbc.value = initial.board;
mega4.checked = initial.hub === "mega4";
selectPreset(initial.hat);
changed();
