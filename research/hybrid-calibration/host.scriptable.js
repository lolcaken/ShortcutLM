// Run as a standalone Scriptable script and select probes.html from Files.
const paths = await DocumentPicker.openFile();
if (!paths.length) throw new Error("Choose the calibration HTML file.");
const html = FileManager.local().readString(paths[0]);
if (!html || !html.includes("ShortcutLM calibration")) throw new Error("Wrong HTML file.");
const view = new WebView();
view.shouldAllowRequest = request => /^(about:|data:|blob:|file:)/.test(request.url);
await view.loadHTML(html);
await view.present();
Script.complete();
