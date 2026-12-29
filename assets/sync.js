// Progress sync through a secret gist. The token never leaves localStorage except to api.github.com.
import { progress, absorb, merge } from "./store.js";

const FILE = "ai-trainer-progress.json";
const TOKEN = "ai-trainer-token", GIST = "ai-trainer-gist";
export const state = { status: "", error: false };
export const config = () => ({ token: localStorage.getItem(TOKEN) ?? "", gist: localStorage.getItem(GIST) ?? "" });
export function setConfig({ token, gist }) {
  for (const [key, value] of [[TOKEN, token], [GIST, gist]])
    value ? localStorage.setItem(key, value) : localStorage.removeItem(key);
}

async function api(path, options = {}) {
  const res = await fetch("https://api.github.com" + path, {
    ...options, cache: "no-store",
    headers: { Authorization: `Bearer ${config().token}`, Accept: "application/vnd.github+json" },
  });
  if (res.ok) return res.json();
  const why = { 401: "токен неверный или истёк", 403: "у токена нет права Gists: write", 404: "Gist не найден или у токена нет права Gists: write" };
  throw new Error(why[res.status] ?? `GitHub ответил ${res.status}`);
}
const body = (data) => JSON.stringify({
  description: "AI trainer progress", files: { [FILE]: { content: JSON.stringify(data) } },
});

async function run() {
  let { gist } = config();
  if (!gist) gist = (await api("/gists?per_page=100")).find((g) => g.files?.[FILE])?.id ?? "";
  if (!gist) {
    const created = await api("/gists", { method: "POST", body: JSON.stringify({ ...JSON.parse(body(progress)), public: false }) });
    setConfig({ ...config(), gist: created.id });
    return;
  }
  const file = (await api(`/gists/${encodeURIComponent(gist)}`)).files?.[FILE];
  let remote = {};
  if (file) {
    const text = file.truncated ? await (await fetch(file.raw_url)).text() : file.content;
    try { remote = JSON.parse(text); } catch { throw new Error("файл прогресса в Gist повреждён, запись остановлена"); }
  }
  absorb(remote);
  setConfig({ ...config(), gist });
  if (JSON.stringify(merge(remote, progress)) !== JSON.stringify(merge(remote, {})))
    await api(`/gists/${encodeURIComponent(gist)}`, { method: "PATCH", body: body(progress) });
}

let queue = Promise.resolve();
export function syncNow() {
  if (!config().token) return Promise.resolve(false);
  queue = queue.then(async () => {
    try {
      await run();
      Object.assign(state, { status: "Синхронизировано в " + new Date().toLocaleTimeString("ru"), error: false });
    } catch (e) {
      Object.assign(state, { status: "Не синхронизировано: " + (e instanceof TypeError ? "нет связи с GitHub" : e.message), error: true });
    }
    return !state.error;
  });
  return queue;
}
let timer;
export function syncSoon() { clearTimeout(timer); timer = setTimeout(syncNow, 3000); }
