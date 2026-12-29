// Use as a saved script or paste into Scriptable's Run Inline Script action.
const started = Date.now();
let response;
try {
  const raw = args.shortcutParameter;
  const input = typeof raw === "string" ? JSON.parse(raw) : raw;
  if (!input || input.v !== 1 || typeof input.nonce !== "string" ||
      input.nonce.length > 128 || typeof input.payload !== "string" ||
      input.payload.length > 4096) throw new Error("Invalid calibration input");
  response = {v: 1, ok: true, nonce: input.nonce, payload: input.payload};
} catch (_) {
  response = {v: 1, ok: false, error: "invalid_input"};
}
response.script_ms = Date.now() - started;
Script.setShortcutOutput(JSON.stringify(response));
Script.complete();
