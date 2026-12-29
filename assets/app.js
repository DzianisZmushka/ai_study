import { marked } from "../vendor/marked.esm.js";
import hljs from "../vendor/highlight.js";
import powershell from "../vendor/languages/powershell.min.js";
import { parseLesson, parseOptions, fill } from "./lesson-format.js";
import * as store from "./store.js";
import * as sync from "./sync.js";
import { runPython } from "./runner.js";
import widgets from "./widgets.js";

hljs.registerLanguage("powershell", powershell);
const main = document.getElementById("main");
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const el = (html) => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstElementChild; };
const toast = (text) => {
  const t = document.getElementById("toast");
  t.textContent = text; t.classList.add("on");
  clearTimeout(toast.timer); toast.timer = setTimeout(() => t.classList.remove("on"), 3500);
};
async function copy(text) {
  try { await navigator.clipboard.writeText(text); }
  catch {
    const area = el("<textarea></textarea>"); area.value = text; document.body.append(area);
    area.select(); document.execCommand("copy"); area.remove();
  }
  toast("Скопировано");
}

const get = async (path, type = "json") => {
  const res = await fetch(path, { cache: "no-cache" });
  if (!res.ok) throw new Error(`${path}: ${res.status}`);
  return res[type]();
};
const [course, index, stack] = await Promise.all(["course", "index", "stack"].map((n) => get(`content/${n}.json`)))
  .catch((e) => { main.innerHTML = `<p class="note bad">Данные курса не загрузились: ${esc(e.message)}. Открой сайт через веб-сервер, а не как файл.</p>`; throw e; });
const modules = course.tracks.flatMap((t) => t.modules);
for (const l of modules.flatMap((m) => m.lessons)) l.title = l.title.replaceAll("`", "");
for (const x of Object.values(index)) x.title = x.title.replaceAll("`", "");
const lessons = new Map(modules.flatMap((m) => m.lessons.map((l) => [l.id, { ...l, module: m }])));
const done = (id) => store.isOk("lessons", id);
const missing = (l) => l.deps.filter((d) => !done(d));

function md(text) {
  const box = document.createElement("div");
  box.innerHTML = marked.parse(text);
  for (const code of box.querySelectorAll("pre code")) {
    const lang = code.className.replace("language-", "");
    if (hljs.getLanguage(lang)) code.innerHTML = hljs.highlight(code.textContent, { language: lang }).value;
    const wrap = el('<div class="codebox"></div>');
    code.parentElement.replaceWith(wrap); wrap.append(code.parentElement);
    code.parentElement.tabIndex = 0;
    if (lang && lang !== "text") {
      const btn = el('<button type="button">Копировать</button>');
      btn.onclick = () => copy(code.textContent.trimEnd()); wrap.append(btn);
    }
  }
  for (const table of box.querySelectorAll("table")) { const w = el('<div class="table"></div>'); table.replaceWith(w); w.append(table); }
  for (const a of box.querySelectorAll('a[href^="http"]')) { a.target = "_blank"; a.rel = "noopener"; }
  return box;
}
const minutes = (l) => `${l.minutes} мин` + (l.background ? ` + ~${l.background} мин фоном` : "");

/* ---------- map ---------- */
function lessonRow(l) {
  const wait = missing(l);
  const status = done(l.id) ? '<span class="st done">пройден</span>'
    : !l.ready ? '<span class="st">ещё не написан</span>' : `<span class="st">${minutes(l)}</span>`;
  const deps = l.deps.length && !done(l.id)
    ? `<span class="deps">${wait.length ? "сначала" : "опирается на"}: ${l.deps.map((d) => `<a href="#/lesson/${d}"${done(d) ? ' class="ok"' : ""} title="${esc(lessons.get(d).title)}">${d}</a>`).join(", ")}</span>` : "";
  const title = l.ready ? `<a href="#/lesson/${l.id}">${esc(l.title)}</a>` : `<span class="muted">${esc(l.title)}</span>`;
  return `<li><span class="code">${l.id}</span><span>${title}${deps}</span>${status}</li>`;
}
const started = (l) => Object.keys(store.progress.ex).some((k) => k.startsWith(l.id + "/")) || Object.keys(store.progress.parts).some((k) => k.startsWith(l.id + "/"));
const dot = (l) => `<i class="dot ${done(l.id) ? "done" : started(l) ? "started" : l.ready ? "ready" : ""}"></i>`;
function moduleRow(m, open) {
  const n = m.lessons.filter((l) => done(l.id)).length;
  if (!m.lessons.length) return "";
  return `<details class="module" ${open ? "open" : ""} data-id="${m.id}"><summary><span class="mid">${m.id}</span>
    <span><span class="mod-title">${esc(m.title)}</span> <span class="muted small">${n} из ${m.lessons.length}</span></span>
    <span class="dots" aria-hidden="true">${m.lessons.map(dot).join("")}</span></summary><ol class="lessons">${m.lessons.map(lessonRow).join("")}</ol></details>`;
}
const opened = new Set();
function viewMap() {
  main.className = "wide";
  const all = [...lessons.values()];
  const next = all.find((l) => l.ready && !done(l.id) && !missing(l).length);
  const count = all.filter((l) => done(l.id)).length;
  main.innerHTML = `<h1>Карта курса</h1><p class="muted">Пройдено ${count} из ${all.length}. Урок можно открыть и раньше срока: зависимости подсказывают порядок, но не запрещают.</p>
    ${next ? `<div class="next"><div>${count ? "Дальше" : "Начни отсюда"}<b>${next.id}. ${esc(next.title)}</b><span class="muted">${minutes(next)}</span></div><a class="btn primary" href="#/lesson/${next.id}">Открыть урок</a></div>`
      : `<div class="next"><div><b>Все готовые уроки пройдены</b>Напиши Claude Code: «Сделай модуль …»</div></div>`}
    <p class="legend" aria-hidden="true"><span><i class="dot"></i>не написан</span><span><i class="dot ready"></i>готов</span><span><i class="dot started"></i>начат</span><span><i class="dot done"></i>пройден</span></p>
    ${course.tracks.map((t) => {
      const ls = t.modules.flatMap((m) => m.lessons);
      return `<section class="track"><header><h2>${esc(t.title)}</h2><span class="muted">${ls.filter((l) => done(l.id)).length} из ${ls.length}</span></header>
        ${t.modules.map((m) => moduleRow(m, opened.has(m.id) || (next && next.module.id === m.id))).join("")}</section>`;
    }).join("")}`;
  main.querySelectorAll("details").forEach((d) => d.addEventListener("toggle", () => d.open ? opened.add(d.dataset.id) : opened.delete(d.dataset.id)));
}
function viewModules(title, intro, list) {
  main.className = "wide";
  main.innerHTML = `<h1>${title}</h1><p class="muted">${intro}</p>` + list.map((m) =>
    `<section class="track"><header><h2>${m.id}. ${esc(m.title)}</h2><span class="muted">${m.lessons.filter((l) => done(l.id)).length} из ${m.lessons.length}</span></header>
     ${m.description ? `<p>${esc(m.description)}</p>` : ""}<ol class="lessons" style="padding-left:0">${m.lessons.map(lessonRow).join("")}</ol></section>`).join("");
}

/* ---------- lesson ---------- */
function reviewText(lesson, ex, answer) {
  return `Проверь моё решение учебного задания. Отвечай на русском.

Порядок: 1) по каждому критерию напиши «выполнен» или «не выполнен» и почему; 2) назови самую серьёзную ошибку; 3) задай один вопрос, который проверит, что я понял, а не угадал. Не переписывай решение за меня.

# Урок
${lesson.id}. ${lesson.title}

# Задание: ${ex.args.title}
${ex.text}
${ex.starter ? `\nСтартовый код:\n\`\`\`python\n${ex.starter}\n\`\`\`\n` : ""}
# Критерии
${ex.criteria || "- решение делает то, что просит задание\n- объяснение опирается на устройство модели, а не на догадку\n- нет ошибок на граничных случаях"}

# Моё решение
${answer || "(вставь сюда своё решение)"}
`;
}
const KIND = { choice: "выбор ответа", num: "число", py: "код в браузере", open: "развёрнутый ответ", lab: "локально" };

async function exercise(lesson, ex) {
  const key = `${lesson.id}/${ex.args.id}`;
  const box = el(`<section class="ex" id="ex-${ex.args.id}"><header><h3>${esc(ex.args.title)}</h3><span class="kind"></span></header></section>`);
  const paint = () => {
    const ok = store.isOk("ex", key);
    box.classList.toggle("ok", ok);
    box.querySelector(".kind").textContent = ok ? "решено" : KIND[ex.args.type];
  };
  const solve = () => { if (!store.isOk("ex", key)) store.mark("ex", key, { ok: 1 }); paint(); };
  box.append(md(ex.text)); paint();
  const row = el('<div class="row"></div>'), result = el('<div aria-live="polite"></div>');
  const button = (text, fn, cls = "") => { const b = el(`<button type="button" class="${cls}">${text}</button>`); b.onclick = () => fn(b); row.append(b); return b; };
  const why = () => ex.why ? el('<div class="note"></div>').appendChild(md(ex.why)).parentElement : "";

  if (ex.args.type === "choice") {
    const options = parseOptions(ex.options), multi = options.filter((o) => o.right).length > 1;
    const list = options.map((o, i) => {
      const item = el(`<label class="opt"><input type="${multi ? "checkbox" : "radio"}" name="${key}" value="${i}"><span></span></label>`);
      item.lastElementChild.append(...md(o.text).childNodes); box.append(item); return item;
    });
    if (multi) box.querySelector(".opt").before(el('<p class="muted small">Верных ответов несколько.</p>'));
    button("Проверить", () => {
      const picked = list.map((x) => x.firstElementChild.checked);
      if (!picked.includes(true)) return toast("Выбери ответ");
      const ok = options.every((o, i) => o.right === picked[i]);
      list.forEach((x, i) => {
        x.classList.remove("right", "wrong"); x.querySelector(".exp")?.remove();
        // Explain only what was picked until the answer is right, so a retry still makes sense.
        if (picked[i] || ok) {
          if (picked[i]) x.classList.add(options[i].right ? "right" : "wrong");
          const e = el('<span class="exp"></span>'); e.append(...md(options[i].why).childNodes); x.lastElementChild.append(e);
        }
      });
      result.replaceChildren(el(ok ? '<p class="note good">Верно.</p>' : `<p class="note bad">${multi ? "Не совсем: есть лишний или пропущенный ответ." : "Нет. Прочитай пояснение и попробуй ещё раз."}</p>`));
      if (ok) { solve(); if (ex.why) result.append(why()); }
    }, "primary");
    box.append(row, result);
  }

  if (ex.args.type === "num") {
    const input = el(`<input type="text" inputmode="decimal" aria-label="Ответ" style="max-width:180px">`);
    row.append(input); if (ex.args.unit) row.append(el(`<span>${esc(ex.args.unit)}</span>`));
    const [target, tol] = [Number(ex.args.value), Number(ex.args.tol ?? 0)];
    const check = () => {
      const v = Number(input.value.replace(/[\s\u00a0]/g, "").replace(",", "."));
      if (!input.value.trim() || Number.isNaN(v)) return toast("Введи число");
      const ok = Math.abs(v - target) <= tol + 1e-9;
      result.replaceChildren(el(ok ? '<p class="note good">Верно.</p>' : `<p class="note bad">Нет: ${v > target ? "нужно меньше" : "нужно больше"}.</p>`));
      if (ok) { solve(); result.append(why()); }
    };
    button("Проверить", check, "primary");
    input.onkeydown = (e) => { if (e.key === "Enter") check(); };
    button("Показать разбор", () => result.replaceChildren(why()));
    box.append(row, result);
  }

  if (ex.args.type === "py") {
    const host = el("<div></div>"); box.append(host, row, result);
    const { createEditor } = await import("../vendor/editor.js");
    const editor = createEditor(host, store.answers[key] ?? ex.starter, (v) => store.setAnswer(key, v));
    button("Запустить и проверить", async (b) => {
      b.disabled = true;
      try {
        const r = await runPython(editor.get(), ex.tests, (s) => { b.textContent = s; });
        const ok = !r.error && r.results.length > 0 && r.results.every((x) => x.ok);
        result.innerHTML = (r.error ? `<p class="note bad">${esc(r.error)}</p>` : "")
          + (r.results.length ? `<ul class="res">${r.results.map((x) => `<li class="${x.ok ? "pass" : "fail"}">${x.ok ? "Прошёл" : "Не прошёл"}: ${esc(x.name)}${x.message ? "\n" + esc(x.message) : ""}</li>`).join("")}</ul>` : "")
          + (r.out ? `<div class="out" tabindex="0">${esc(r.out)}</div>` : "");
        if (ok) { solve(); result.append(why()); }
      } catch (e) { result.innerHTML = `<p class="note bad">Python не запустился: ${esc(e.message)}</p>`; }
      b.disabled = false; b.textContent = "Запустить и проверить";
    }, "primary");
    button("Начать заново", () => { if (confirm("Стереть твой код и вернуть исходный?")) { editor.set(ex.starter); result.replaceChildren(); } });
    button("Показать решение", () => { if (store.isOk("ex", key) || confirm("Показать решение? Полезнее сначала попробовать.")) result.replaceChildren(md("```python\n" + ex.solution + "\n```"), why()); });
    button("Скопировать для ревью", () => copy(reviewText(lesson, ex, "```python\n" + editor.get() + "\n```")));
  }

  if (ex.args.type === "open" || ex.args.type === "lab") {
    if (ex.args.type === "lab") {
      const path = lesson.id.replace(".", "/");
      box.append(md(`Папка: \`labs/${path}\`. Команда из папки \`labs\`:\n\n\`\`\`powershell\nuv run pytest ${path}\n\`\`\``));
    }
    const area = el(`<textarea aria-label="Твой ответ" placeholder="${ex.args.type === "lab" ? "Заметки или решение для ревью" : "Твой ответ"}"></textarea>`);
    area.value = store.answers[key] ?? ""; area.oninput = () => store.setAnswer(key, area.value);
    box.append(area, row, result);
    const reveal = async () => {
      result.replaceChildren();
      if (ex.criteria) {
        result.append(el("<h4>Проверь себя</h4>"));
        ex.criteria.split(/\n(?=- )/).forEach((c) => { const x = el('<label class="check"><input type="checkbox"><span></span></label>'); x.lastElementChild.append(...md(c.slice(2)).childNodes); result.append(x); });
      }
      if (ex.solution) result.append(el("<h4>Эталон</h4>"), md(ex.solution));
      if (ex.args.type === "lab") {
        try { result.append(el("<h4>Эталонный код</h4>"), md("```python\n" + await get(`labs/${lesson.id.replace(".", "/")}/solution.py`, "text") + "\n```")); }
        catch { result.append(el('<p class="note bad">Файл решения не загрузился.</p>')); }
      }
      if (ex.why) result.append(why());
    };
    if (ex.args.type === "lab") {
      button("Тесты прошли", () => { solve(); toast("Отмечено"); }, "primary");
      button("Показать разбор и решение", () => { if (store.isOk("ex", key) || confirm("Показать решение? Полезнее сначала попробовать.")) reveal(); });
    } else button("Сравнить с эталоном", () => {
      if (area.value.trim().length < 40) return toast("Сначала напиши свой ответ, хотя бы пару предложений");
      reveal(); solve();
    }, "primary");
    button("Скопировать для ревью", () => copy(reviewText(lesson, ex, area.value)));
  }
  return box;
}

let renderId = 0;
async function viewLesson(id) {
  const mine = ++renderId, lesson = lessons.get(id);
  main.className = "";
  if (!lesson) { main.innerHTML = '<h1>Такого урока нет</h1><p><a href="#/">К карте</a></p>'; return; }
  if (!lesson.ready) {
    main.innerHTML = `<h1>${id}. ${esc(lesson.title)}</h1><p>Урок ещё не написан. Чтобы его получить, напиши Claude Code: «Сделай модуль ${lesson.module.id}».</p><p><a href="#/">К карте</a></p>`; return;
  }
  const segments = parseLesson(fill(await get(`content/lessons/${id}.md`, "text"), stack));
  const page = document.createElement("article");
  const wait = missing(lesson);
  page.append(el(`<h1>${esc(lesson.title)}</h1>`), el(`<div class="meta"><span class="mid">${id}</span><span>${minutes(lesson)}</span><a href="#/">Карта курса</a></div>`));
  if (wait.length && !done(id)) page.append(el(`<p class="note warn">Урок опирается на непройденное: ${wait.map((d) => `<a href="#/lesson/${d}">${d}. ${esc(lessons.get(d).title)}</a>`).join(", ")}.</p>`));
  const parts = segments.filter((s) => s.kind === "part").length;
  let n = 0;
  const partEnd = () => {
    if (!n) return;
    const k = `${id}/${n}`, x = el(`<label class="check"><input type="checkbox"><span>Часть ${n} пройдена, можно прерваться</span></label>`);
    x.firstElementChild.checked = store.isOk("parts", k);
    x.firstElementChild.onchange = (e) => store.mark("parts", k, { ok: e.target.checked ? 1 : 0 });
    page.append(x);
  };
  for (const s of segments) {
    if (s.kind === "md") page.append(md(s.text));
    else if (s.kind === "part") { if (n) partEnd(); n++; page.append(el(`<div class="part" id="part-${n}"><b>Часть ${n} из ${parts}.</b> ${esc(s.value)}</div>`)); }
    else if (s.kind === "own") {
      const x = el('<div class="split"><div><h4>Это понимать самому</h4></div><div><h4>Это делегировать</h4></div></div>');
      x.children[0].append(md(s.self)); x.children[1].append(md(s.delegate)); page.append(x);
    }
    else if (s.kind === "note") { const x = el('<div class="note"></div>'); x.append(...md(s.text).childNodes); page.append(x); }
    else if (s.kind === "widget") page.append(widgets[s.value]());
    else if (s.kind === "cheat") { const x = el('<div class="cheat"></div>'); x.append(...md(s.text).childNodes); page.append(x); }
    else if (s.kind === "cards") { for (const c of index[id].cards) { const x = el(`<details class="qa"><summary></summary></details>`); x.firstElementChild.innerHTML = marked.parseInline(fill(c.q, stack)); x.append(md(fill(c.a, stack))); page.append(x); } }
    else if (s.kind === "ex") page.append(await exercise(lesson, s));
  }
  partEnd();
  const all = [...lessons.values()], next = all[all.findIndex((l) => l.id === id) + 1];
  const total = segments.filter((s) => s.kind === "ex");
  const end = el(`<div class="finish"><p></p><div class="row"><button type="button" class="primary"></button>${next?.ready ? `<a class="btn" href="#/lesson/${next.id}">Следующий: ${next.id}</a>` : ""}<a class="btn" href="#/">К карте</a></div></div>`);
  const paint = () => {
    const ok = total.filter((s) => store.isOk("ex", `${id}/${s.args.id}`)).length;
    end.firstElementChild.textContent = `Решено упражнений: ${ok} из ${total.length}.` + (done(id) ? " Карточки урока — в очереди повторений." : "");
    end.querySelector("button").textContent = done(id) ? "Снять отметку" : "Урок пройден";
  };
  end.querySelector("button").onclick = () => { store.mark("lessons", id, { ok: done(id) ? 0 : 1 }); paint(); if (done(id)) toast("Готово. Карточки добавлены в повторение"); };
  lessonPaint = paint; paint(); page.append(end);
  if (mine !== renderId) return;
  main.replaceChildren(page);
  const firstOpen = Array.from({ length: n }, (_, i) => i + 1).find((i) => !store.isOk("parts", `${id}/${i}`));
  if (firstOpen > 1 && !done(id)) { const b = el(`<button type="button">Продолжить с части ${firstOpen}</button>`); b.onclick = () => document.getElementById(`part-${firstOpen}`).scrollIntoView(); page.querySelector(".meta").after(b); }
}
let lessonPaint = null;

/* ---------- review ---------- */
function viewReview() {
  main.className = "";
  const queue = store.dueCards(index);
  main.innerHTML = "<h1>Повторение</h1>";
  if (!queue.length) {
    const future = Object.entries(store.progress.cards).filter(([k]) => done(k.split("#")[0])).map(([, c]) => c.due).filter((d) => d > Date.now()).sort((a, b) => a - b)[0];
    main.append(el(`<p>${future ? `Сейчас повторять нечего. Ближайшая карточка: ${new Date(future).toLocaleString("ru", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" })}.` : "Карточки появятся здесь, когда ты отметишь урок пройденным."}</p>`)); return;
  }
  const c = queue[0];
  main.append(el(`<p class="muted">Готовы к повторению: ${queue.length}. Ответь вслух или про себя, потом открой ответ.</p>`));
  const card = el(`<div class="card"><div class="muted small"><a href="#/lesson/${c.lesson}">${c.lesson}. ${esc(index[c.lesson].title)}</a></div><div class="q"></div></div>`);
  card.querySelector(".q").append(md(fill(c.q, stack))); main.append(card);
  const row = el('<div class="row"><button type="button" class="primary">Показать ответ</button></div>'); main.append(row);
  row.firstElementChild.onclick = () => {
    const a = el('<div class="a"></div>'); a.append(md(fill(c.a, stack))); card.append(a);
    row.innerHTML = '<button type="button" data-k="1" class="primary">Знал</button><button type="button" data-k="">Не знал</button>';
    row.onclick = (e) => { if (e.target.dataset.k === undefined) return; store.reviewCard(c.id, !!e.target.dataset.k); viewReview(); main.querySelector(".row button")?.focus(); };
    row.firstElementChild.focus();
  };
}

/* ---------- cheats ---------- */
function viewCheats() {
  main.className = "";
  main.innerHTML = '<h1>Шпаргалки</h1><input type="search" placeholder="Поиск: токены, base_url, temperature…" aria-label="Поиск по шпаргалкам"><div></div>';
  const [input, out] = [main.querySelector("input"), main.lastElementChild];
  const items = Object.entries(index).map(([id, x]) => ({ id, title: x.title, text: fill(x.cheat, stack) }));
  const draw = () => {
    const words = input.value.toLowerCase().split(/\s+/).filter(Boolean);
    const hits = items.filter((x) => words.every((w) => `${x.id} ${x.title} ${x.text}`.toLowerCase().includes(w)));
    out.replaceChildren(...hits.map((x) => { const s = el(`<section><h2><a href="#/lesson/${x.id}">${x.id}. ${esc(x.title)}</a></h2><div class="cheat"></div></section>`); s.lastElementChild.append(...md(x.text).childNodes); return s; }));
    if (!hits.length) out.append(el("<p>Ничего не нашлось. Попробуй одно слово.</p>"));
  };
  input.oninput = draw; draw();
}

/* ---------- settings ---------- */
function viewSettings() {
  main.className = "";
  const c = sync.config();
  main.innerHTML = `<h1>Настройки</h1><h2>Синхронизация через GitHub Gist</h2>
    <p>Без токена прогресс хранится только в этом браузере. С токеном сайт пишет в secret gist отметки об уроках, упражнениях и карточках. Твои решения и заметки туда не попадают. Secret gist не виден в поиске, но откроется любому, у кого есть ссылка.</p>
    <ol><li>Открой <a href="https://github.com/settings/personal-access-tokens/new" target="_blank" rel="noopener">создание fine-grained token</a>.</li><li>Repository access оставь как есть, репозитории не нужны.</li><li>Account permissions → Gists → Read and write. Других прав не давай.</li><li>Скопируй токен сюда.</li></ol>
    <form><p><label>Токен<input type="password" name="token" autocomplete="off" spellcheck="false"></label></p>
    <p><label>ID Gist (заполнится сам; на втором устройстве вставь ID с первого, если сайт его не нашёл)<input name="gist" autocomplete="off" spellcheck="false"></label></p>
    <div class="row"><button class="primary">Сохранить и синхронизировать</button><button type="button" data-off>Отключить и удалить токен</button></div></form><p data-status aria-live="polite"></p>
    <h2>Файл прогресса</h2><p>В файл попадают отметки, твои решения и заметки. Токен не попадает. Импорт дополняет текущий прогресс, а не стирает его.</p>
    <div class="row"><button type="button" data-export>Скачать файл</button><label class="btn">Загрузить файл<input type="file" accept="application/json" hidden></label></div>
    <h2>Данные курса</h2><p>Модели, цены и лимиты проверены ${esc(stack.checked)}. Они лежат в <code>content/stack.json</code>.</p>`;
  const form = main.querySelector("form"), status = main.querySelector("[data-status]");
  form.token.value = c.token; form.gist.value = c.gist;
  const show = () => { status.textContent = sync.state.status; status.className = sync.state.status ? `note ${sync.state.error ? "bad" : "good"}` : ""; form.gist.value = sync.config().gist; };
  show();
  form.onsubmit = async (e) => { e.preventDefault(); if (!form.token.value.trim()) return toast("Вставь токен");
    sync.setConfig({ token: form.token.value.trim(), gist: form.gist.value.trim().split("/").pop() }); status.className = ""; status.textContent = "Синхронизирую…"; await sync.syncNow(); show(); badge(); };
  main.querySelector("[data-off]").onclick = () => { sync.setConfig({ token: "", gist: "" }); Object.assign(sync.state, { status: "", error: false }); viewSettings(); toast("Токен удалён из браузера"); };
  main.querySelector("[data-export]").onclick = () => {
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(store.exportData(), null, 1)], { type: "application/json" }));
    a.download = `ai-trainer-${new Date().toISOString().slice(0, 10)}.json`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  main.querySelector("[type=file]").onchange = async (e) => {
    try { store.importData(JSON.parse(await e.target.files[0].text())); toast("Прогресс загружен"); badge(); }
    catch (err) { toast("Не загрузилось: " + (err instanceof SyntaxError ? "файл повреждён" : err.message)); }
    e.target.value = "";
  };
}

/* ---------- shell ---------- */
function badge() {
  const n = store.dueCards(index).length, b = document.getElementById("due");
  b.hidden = !n; b.textContent = n; b.setAttribute("aria-label", `готово карточек: ${n}`);
}
async function route(first) {
  const [, page = "", arg] = location.hash.split("/");
  lessonPaint = null; if (page !== "lesson") renderId++;
  try {
    if (page === "lesson") await viewLesson(decodeURIComponent(arg ?? ""));
    else if (page === "review") viewReview();
    else if (page === "cheats") viewCheats();
    else if (page === "portfolio") viewModules("Портфолио-проекты", "Шесть проектов, которые показывают работодателю. Каждый работает офлайн и измерен на своём eval-наборе.", modules.filter((m) => m.project));
    else if (page === "interview") viewModules("Интервью", "Каркасы ответов, разборы вопросов и сценарии mock-интервью.", modules.filter((m) => m.id === "I"));
    else if (page === "settings") viewSettings();
    else viewMap();
  } catch (e) { main.innerHTML = `<h1>Страница не загрузилась</h1><p class="note bad">${esc(e.message)}</p><p><a href="#/">К карте</a></p>`; console.error(e); }
  document.querySelectorAll("[data-nav]").forEach((a) => a.dataset.nav === (page && page !== "lesson" ? page : "map") ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  document.title = `${main.querySelector("h1")?.textContent ?? "Тренажёр"} · Тренажёр AI-специалиста`;
  if (first !== true) { scrollTo(0, 0); main.focus({ preventScroll: true }); }
}
document.querySelector(".skip").onclick = (e) => { e.preventDefault(); main.focus(); };
document.getElementById("theme").onclick = () => {
  const dark = getComputedStyle(document.documentElement).colorScheme.includes("dark");
  document.documentElement.dataset.theme = dark ? "light" : "dark"; localStorage.setItem("ai-trainer-theme", dark ? "light" : "dark");
};
store.onChange(() => { badge(); lessonPaint?.(); if (sync.config().token) sync.syncSoon(); });
addEventListener("hashchange", route);
badge();
await route(true);
if (sync.config().token) sync.syncNow().then((ok) => { badge(); if (!ok) toast(sync.state.status); else if (/^#?\/?$/.test(location.hash)) viewMap(); });
