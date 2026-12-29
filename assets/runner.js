const LIMIT = 10000;
let worker, ready, seq = 0;

function start() {
  worker = new Worker(new URL("py-worker.js", import.meta.url), { type: "module" });
  ready = new Promise((resolve, reject) => {
    worker.addEventListener("message", ({ data }) => {
      if (data.ready) resolve();
      if (data.fatal) reject(new Error(data.fatal));
    });
    worker.onerror = (e) => reject(new Error(e.message || "Python не загрузился"));
  });
  ready.catch(stop);
}
function stop() { worker?.terminate(); worker = null; }

let queue = Promise.resolve();
export function runPython(code, tests, onStatus) {
  const job = queue.then(async () => {
    if (!worker) { onStatus("Загружаю Python…"); start(); }
    await ready;
    onStatus("Выполняю…");
    const id = ++seq, w = worker;
    return new Promise((resolve) => {
      const timer = setTimeout(() => {
        stop();
        resolve({ out: "", results: [], error: "Код работал дольше 10 секунд и остановлен. Проверь, нет ли бесконечного цикла." });
      }, LIMIT);
      w.addEventListener("message", function listen({ data }) {
        if (data.id !== id) return;
        clearTimeout(timer); w.removeEventListener("message", listen); resolve(data.result);
      });
      w.postMessage({ id, code, tests });
    });
  });
  queue = job.catch(() => {});
  return job;
}
