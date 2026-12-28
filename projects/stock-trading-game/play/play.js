// Runs the Python game in the page with Pyodide. Everything is loaded from this site.
const canvas = document.getElementById("canvas");
const cover = document.getElementById("cover");
const start = document.getElementById("start");
const status = document.getElementById("status");
const fullscreen = document.getElementById("fullscreen");
const RUNTIME = new URL("runtime/", import.meta.url).href;

async function run() {
  start.hidden = true;
  try {
    status.textContent = t("Loading Python (about 9 MB, only the first time)…");
    const { loadPyodide } = await import(RUNTIME + "pyodide.mjs");
    const [python, pack] = await Promise.all([
      loadPyodide({ indexURL: RUNTIME }),
      fetch(new URL("game.zip?v=1", import.meta.url)).then((reply) => {
        if (!reply.ok) throw new Error(`game.zip: ${reply.status}`);
        return reply.arrayBuffer();
      }),
    ]);
    status.textContent = t("Starting the game…");
    await python.loadPackage(RUNTIME + "pygame_ce-2.5.7-cp314-cp314-pyemscripten_2026_0_wasm32.whl", { checkIntegrity: false });
    python.unpackArchive(pack, "zip", { extractDir: "/game" });
    python.canvas.setCanvas2D(canvas);
    python.runPython("import sys; sys.path.insert(0, '/game')");
    // Sharp on high-resolution screens, without more pixels than the game needs.
    const width = Math.round(Math.min(2310, Math.max(1100, canvas.parentNode.clientWidth * devicePixelRatio)));
    await python.pyimport("web_main").main(width, () => {
      cover.hidden = true;
      fullscreen.hidden = !canvas.parentNode.requestFullscreen;
      canvas.focus({ preventScroll: true });
    });
  } catch (error) {
    console.error(error);
    cover.hidden = false;
    status.textContent = t("The game could not start in this browser. Please try again, or use a recent version of Chrome, Edge, Firefox or Safari.");
    start.textContent = t("Try again");
    start.onclick = () => location.reload();
    start.hidden = false;
  }
}

start.onclick = run;
canvas.addEventListener("pointerdown", () => canvas.focus({ preventScroll: true }));
// Let the mouse wheel scroll the page. The game does not use it.
canvas.parentNode.addEventListener("wheel", (event) => event.stopPropagation(), { capture: true });
canvas.addEventListener("contextmenu", (event) => event.preventDefault());
fullscreen.onclick = async () => {
  await canvas.parentNode.requestFullscreen();
  canvas.focus();
};
