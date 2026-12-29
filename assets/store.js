// Progress (synced) and answers (never synced) live in separate localStorage keys.
const KEYS = { progress: "ai-trainer-progress", answers: "ai-trainer-answers" };
const GROUPS = ["lessons", "parts", "ex", "cards"];
export const DAY = 864e5;
export const INTERVALS = [1, 3, 7, 16, 35]; // days, Leitner boxes 1..5

const read = (key) => { try { return JSON.parse(localStorage.getItem(key)) ?? {}; } catch { return {}; } };
const normalize = (p) => Object.fromEntries(GROUPS.map((g) => [g, { ...(p?.[g] ?? {}) }]));

export let progress = normalize(read(KEYS.progress));
export let answers = read(KEYS.answers);
const listeners = new Set();
export const onChange = (fn) => listeners.add(fn);

// Another open tab may have saved something since this one was loaded.
addEventListener("storage", (e) => {
  if (e.key === KEYS.progress) { progress = merge(progress, read(KEYS.progress)); listeners.forEach((fn) => fn()); }
  if (e.key === KEYS.answers) answers = { ...answers, ...read(KEYS.answers) };
});
function save(notify = true) {
  progress = merge(progress, read(KEYS.progress));
  localStorage.setItem(KEYS.progress, JSON.stringify(progress));
  if (notify) listeners.forEach((fn) => fn());
}
export function mark(group, id, value) {
  progress[group][id] = { ...value, t: Date.now() };
  save();
}
export const isOk = (group, id) => !!progress[group][id]?.ok;
export function setAnswer(id, value) {
  answers = { ...read(KEYS.answers), [id]: value };
  localStorage.setItem(KEYS.answers, JSON.stringify(answers));
}

const isPlain = (o) => o && typeof o === "object" && !Array.isArray(o);
/** Newest record wins, record by record. */
export function merge(a, b) {
  const out = normalize(a);
  for (const g of GROUPS) {
    if (!isPlain(b?.[g])) continue;
    for (const [id, rec] of Object.entries(b[g]))
      if (isPlain(rec) && Number.isFinite(rec.t) && !(out[g][id]?.t >= rec.t)) out[g][id] = rec;
  }
  return out;
}
export function absorb(other) {
  progress = merge(progress, other);
  save(false);
}

export function reviewCard(id, knew, now = Date.now()) {
  const box = knew ? Math.min((progress.cards[id]?.box ?? 0) + 1, INTERVALS.length) : 0;
  // A forgotten card returns in 10 minutes and starts again from box 1.
  mark("cards", id, { box, due: now + (box ? INTERVALS[box - 1] * DAY : 6e5) });
}
export function dueCards(index, now = Date.now()) {
  const out = [];
  for (const [lesson, data] of Object.entries(index)) {
    if (!isOk("lessons", lesson)) continue;
    data.cards.forEach((card, i) => {
      const id = `${lesson}#${i + 1}`;
      const due = progress.cards[id]?.due ?? 0;
      if (due <= now) out.push({ id, lesson, due, ...card });
    });
  }
  return out.sort((a, b) => a.due - b.due);
}

export const exportData = () => ({ app: "ai-trainer", version: 1, progress, answers });
export function importData(data) {
  if (data?.app !== "ai-trainer" || !isPlain(data.progress)) throw new Error("Это не файл прогресса тренажёра");
  progress = merge(progress, data.progress);
  answers = { ...answers, ...read(KEYS.answers) };
  if (isPlain(data.answers))
    for (const [k, v] of Object.entries(data.answers)) if (typeof v === "string" && !answers[k]) answers[k] = v;
  localStorage.setItem(KEYS.answers, JSON.stringify(answers));
  save();
}
