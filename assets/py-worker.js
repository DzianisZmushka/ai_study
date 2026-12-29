import { loadPyodide } from "../vendor/pyodide/pyodide.mjs";
const ready = (async () => {
  const py = await loadPyodide({ indexURL: new URL("../vendor/pyodide/", import.meta.url).href });
  py.runPython(await (await fetch(new URL("pyrunner.py", import.meta.url))).text());
  return py.globals.get("run");
})();
ready.then(() => postMessage({ ready: true }), (e) => postMessage({ fatal: String(e) }));
onmessage = async ({ data }) => {
  const run = await ready;
  postMessage({ id: data.id, result: JSON.parse(run(data.code, data.tests)) });
};
