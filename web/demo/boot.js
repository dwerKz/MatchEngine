// Hosted demo only: run the Python engine in the browser and answer the app's requests with it.
(() => {
  const engine = (async () => {
    const pyodide = await loadPyodide();
    const response = await fetch("engine.zip");
    if (!response.ok) throw new Error(`engine.zip: ${response.status}`);
    pyodide.unpackArchive(await response.arrayBuffer(), "zip");
    pyodide.runPython("import importlib; importlib.invalidate_caches()");
    return pyodide.pyimport("web.api");
  })();

  window.localEngine = async (path, body) => {
    const api = await engine;
    // `undefined` (not null) becomes None on the Python side, which marks a GET.
    return JSON.parse(api.handle_json(path, body === undefined ? undefined : JSON.stringify(body)));
  };
})();
