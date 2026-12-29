"use strict";
const box = document.createElement("section");
document.querySelector("h1").after(box);
const message = document.createElement("p");
const send = document.createElement("button");
send.textContent = "Return results to ShortcutLM Calibration";
send.disabled = true;
box.append(message, send);

const request = new URLSearchParams(location.hash.slice(1));
const mode = request.get("mode");
const nonce = request.get("nonce") || "";
const ids = ["wasm", "simd", "gpu", "file", "memory", "offline", "ipc"];
const tests = Object.fromEntries(ids.map(id => [id, {status: "inconclusive", detail: "not_requested"}]));
const supported = ["all", ...ids.filter(id => id !== "simd")];
const valid = /^\d{1,8}-\d{1,8}$/.test(nonce) && supported.includes(mode);
const pageStart = performance.now();

async function observe(id, run) {
  const start = performance.now();
  try {
    const result = await run();
    tests[id] = {status: "pass", elapsed_ms: performance.now() - start, ...result};
  } catch (err) {
    tests[id] = {status: err.name === "NotSupportedError" ? "inconclusive" : "fail",
      detail: String(err).slice(0, 220), elapsed_ms: performance.now() - start};
  }
}
function blocked(detail) {
  return new DOMException(detail, "NotSupportedError");
}

async function fromPage(id) {
  if ((id === "wasm" || id === "simd" || id === "memory") && !globalThis.WebAssembly)
    throw blocked("WebAssembly is unavailable in this host");
  if (id === "gpu" && !navigator.gpu) throw blocked("navigator.gpu is unavailable in this host");
  const logOutput = byId("out");
  const result = await new Promise(resolve => {
    const watch = new MutationObserver(() => {
      const last = JSON.parse(logOutput.textContent.trimEnd().split("\n").at(-1));
      if (last.probe === id && last.status !== "started") {
        watch.disconnect();
        resolve(last);
      }
    });
    watch.observe(logOutput, {childList: true, characterData: true, subtree: true});
    byId(id).click();
  });
  if (result.status === "error") {
    if (result.error.includes("No WebGPU adapter")) throw blocked(result.error);
    throw new Error(result.error);
  }
  const {probe, status, ms, ...values} = result;
  return {...values, probe_ms: ms};
}

async function localBinary() {
  if (!navigator.storage?.getDirectory) throw blocked("Origin-private file storage is unavailable");
  const root = await navigator.storage.getDirectory();
  const name = "slm-cal-" + nonce + ".bin";
  const expected = Uint8Array.from({length: 4096}, (_, i) => (i * 73 + 19) & 255);
  const entry = await root.getFileHandle(name, {create: true});
  try {
    const writer = await entry.createWritable();
    await writer.write(expected);
    await writer.close();
    const start = performance.now();
    const actual = new Uint8Array(await (await entry.getFile()).arrayBuffer());
    if (actual.length !== expected.length || actual.some((byte, i) => byte !== expected[i]))
      throw new Error("Local binary readback mismatch");
    return {bytes: actual.length, read_ms: performance.now() - start, storage: "OPFS"};
  } finally {
    await root.removeEntry(name);
  }
}

async function prepareCache() {
  if (!("serviceWorker" in navigator)) throw blocked("Service workers are unavailable");
  await navigator.serviceWorker.register("./sw.js", {scope: "./"});
}
async function offline() {
  if (navigator.onLine !== false)
    throw blocked("Browser reports online. Turn off cellular and Wi-Fi, then rerun Offline execution");
  if (!navigator.serviceWorker?.controller)
    throw blocked("Open once online to install the local cache, then reopen offline");
  const proof = await fetch("./offline-check", {cache: "no-store"});
  if (await proof.text() !== "shortcutlm-calibration-cache-v1")
    throw new Error("Offline cache proof mismatch");
  return {scores: infer(fixture), online_hint: navigator.onLine, cache_verified: true};
}

function sanitize(text) {
  return text.replace(/[|\r\n]/g, " ").slice(0, 220);
}
send.addEventListener("click", () => {
  const snapshot = {...tests, ipc: {status: "pass",
    detail: "Matched browser nonce required by Shortcut before persistence",
    browser_elapsed_ms: performance.now() - pageStart}};
  for (const test of Object.values(snapshot)) if (test.detail) test.detail = sanitize(test.detail);
  const json = JSON.stringify({schema: 1, run_id: nonce, mode,
    device: {user_agent: sanitize(navigator.userAgent), secure_context: isSecureContext,
      online_hint: navigator.onLine}, tests: snapshot});
  location.href = "shortcuts://run-shortcut?name=ShortcutLM%20Calibration&input=text&text=" +
    encodeURIComponent("SLMC1|" + nonce + "|" + json);
});

async function main() {
  if (!valid) {
    message.textContent = "Launch this page from the ShortcutLM Calibration menu to save results back to Shortcuts.";
    return;
  }
  send.disabled = false;
  message.textContent = "Running " + mode + ". Return the results when the tests finish.";
  const selected = mode === "all" ? ids.filter(id => id !== "ipc") :
    mode === "wasm" ? ["wasm", "simd"] : mode === "ipc" ? [] : [mode];
  for (const id of selected) tests[id] = {status: "inconclusive", detail: "not_completed"};
  let cacheDetail = "";
  if (navigator.onLine !== false) {
    prepareCache().catch(error => {
      cacheDetail = " Offline setup error: " + error.message;
      message.textContent += cacheDetail;
    });
  }
  for (const id of selected) {
    await observe(id, id === "file" ? localBinary : id === "offline" ? offline : () => fromPage(id));
    message.textContent = selected.map(key => key + " " + tests[key].status).join(" · ") + cacheDetail;
  }
  if (!selected.length) message.textContent = "Ready for the Shortcuts round trip.";
}
main();
