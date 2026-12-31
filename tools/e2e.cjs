// Browser check of the whole site. Usage: node tools/e2e.cjs [screenshot dir]
// Needs Playwright with Chromium and Python in PATH.
const { chromium } = require("playwright");
const { spawn } = require("node:child_process");
const fs = require("node:fs"), path = require("node:path"), assert = require("node:assert");
const root = path.join(__dirname, ".."), port = 8765, base = `http://localhost:${port}/`;
const shots = process.argv[2];
const course = JSON.parse(fs.readFileSync(path.join(root, "content/course.json")));
const ready = course.tracks.flatMap((t) => t.modules).flatMap((m) => m.lessons).filter((l) => l.ready).map((l) => l.id);

(async () => {
  const server = spawn(process.platform === "win32" ? "python" : "python3", ["-m", "http.server", port, "-d", root], { stdio: "ignore" });
  const browser = await chromium.launch();
  const errors = [];
  try {
    await new Promise((r) => setTimeout(r, 700));
    const { parseLesson, parseOptions } = await import("file://" + path.join(root, "assets/lesson-format.js").replace(/\\/g, "/"));
    const ctx = await browser.newContext({ viewport: { width: 1180, height: 820 } });
    const open = async (hash, context = ctx) => {
      const page = await context.newPage();
      page.on("pageerror", (e) => errors.push(`${hash}: ${e.message}`));
      page.on("console", (m) => m.type() === "error" && errors.push(`${hash}: ${m.text()}`));
      page.on("dialog", (d) => d.accept());
      await page.goto(base + hash); await page.waitForSelector("main h1"); return page;
    };
    const exData = {};
    for (const id of ready) exData[id] = parseLesson(fs.readFileSync(path.join(root, `content/lessons/${id}.md`), "utf8")).filter((s) => s.kind === "ex");

    // Every lesson: no horizontal overflow at three widths, every exercise can be solved.
    await Promise.all([0, 1, 2].map(async (k) => {
      for (const id of ready.filter((_, i) => i % 3 === k)) {
        const page = await open(`#/lesson/${id}`);
        await page.waitForSelector(".finish");
        for (const width of [390, 820, 1180]) {
          await page.setViewportSize({ width, height: 820 });
          const over = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
          assert(over <= 0, `${id}: ширина ${width}, переполнение ${over}`);
        }
        for (const ex of exData[id]) {
          const box = page.locator(`#ex-${ex.args.id}`);
          if (ex.args.type === "num") { await box.locator("input").fill(ex.args.value.replace(".", ",")); await box.getByText("Проверить", { exact: true }).click(); }
          if (ex.args.type === "choice") {
            const options = parseOptions(ex.options), wrong = options.findIndex((o) => !o.right);
            await box.locator("input").nth(wrong).check(); await box.getByText("Проверить", { exact: true }).click();
            assert(!(await box.getAttribute("class")).includes("ok"), `${id}/${ex.args.id}: неверный ответ принят`);
            for (const [i, o] of options.entries()) if (o.right) await box.locator("input").nth(i).check(); else if (options.filter((x) => x.right).length > 1) await box.locator("input").nth(i).uncheck();
            await box.getByText("Проверить", { exact: true }).click();
          }
          if (ex.args.type === "py") {
            const run = box.getByRole("button", { name: "Запустить и проверить" });
            await run.click(); await box.locator(".res .fail, .note.bad").first().waitFor({ timeout: 60000 });
            await box.locator(".cm-content").evaluate((el, code) => { el.focus(); document.execCommand("selectAll"); document.execCommand("insertText", false, code); }, ex.solution);
            const typed = await page.evaluate((k2) => JSON.parse(localStorage.getItem("ai-trainer-answers"))[k2], `${id}/${ex.args.id}`);
            assert.strictEqual(typed, ex.solution, `${id}: редактор исказил код`);
            await run.click();
          }
          if (ex.args.type === "open") { await box.locator("textarea").fill("Мой развёрнутый ответ для проверки сохранения, достаточно длинный."); await box.getByText("Сравнить с эталоном").click(); }
          if (ex.args.type === "lab") { await box.getByText("Показать разбор и решение").click(); await box.getByText("Эталонный код").waitFor(); assert(await box.locator(".hljs-keyword, pre code span").count()); await box.getByText("Тесты прошли").click(); }
          await page.waitForSelector(`#ex-${ex.args.id}.ok`, { timeout: 60000 });
        }
        await page.getByRole("button", { name: "Урок пройден" }).click();
        await page.close();
      }
    }));
    console.log(`уроки: ${ready.length}, упражнения: ${Object.values(exData).flat().length}`);

    // Progress survives reload, cards reach the queue, Leitner moves them out.
    // Three tabs write at the same moment: a few marks may be lost, which one person cannot cause. Repeat those one by one.
    const page = await open("#/");
    const lost = await page.evaluate((ids) => { const done = JSON.parse(localStorage.getItem("ai-trainer-progress")).lessons; return ids.filter((id) => !done[id]?.ok); }, ready);
    assert(lost.length <= ready.length * 0.03, `не отмечены: ${lost}`);
    for (const id of lost) { const p = await open(`#/lesson/${id}`); await p.getByRole("button", { name: "Урок пройден" }).click(); await p.waitForTimeout(300); await p.close(); }
    assert.deepStrictEqual(await page.evaluate((ids) => { const done = JSON.parse(localStorage.getItem("ai-trainer-progress")).lessons; return ids.filter((id) => !done[id]?.ok); }, ready), []);
    await page.reload(); await page.waitForSelector("main h1");
    assert((await page.textContent("main")).includes(`Пройдено ${ready.length} из`));
    await page.goto(base + "#/review"); await page.waitForSelector(".card");
    const due = Number(await page.textContent("#due"));
    await page.getByText("Показать ответ").click(); await page.getByText("Знал", { exact: true }).click();
    await page.getByText("Показать ответ").click(); await page.getByText("Не знал").click();
    assert.strictEqual(Number(await page.textContent("#due")), due - 2);
    const cards = Object.values(await page.evaluate(() => JSON.parse(localStorage.getItem("ai-trainer-progress")).cards));
    assert.deepStrictEqual(cards.map((c) => c.box).sort(), [0, 1]);
    await page.goto(base + "#/cheats"); await page.getByRole("searchbox").fill("base_url");
    assert.strictEqual(await page.locator(".cheat").count() > 0 && await page.locator(".cheat").count() < ready.length, true);
    for (const h of ["#/portfolio", "#/interview", "#/lesson/нет"]) { await page.goto(base + h); await page.waitForSelector("main h1"); }
    console.log("прогресс, повторения, шпаргалки: ок");

    // Export and import into a clean browser.
    await page.goto(base + "#/settings");
    const [download] = await Promise.all([page.waitForEvent("download"), page.getByText("Скачать файл").click()]);
    const file = await download.path(), exported = fs.readFileSync(file, "utf8");
    const clean = await browser.newContext(), other = await open("#/settings", clean);
    await other.locator("[type=file]").setInputFiles({ name: "p.json", mimeType: "application/json", buffer: Buffer.from(exported) });
    await other.getByText("Прогресс загружен").waitFor(); await other.goto(base + "#/");
    assert((await other.textContent("main")).includes(`Пройдено ${ready.length} из`));
    await clean.close();

    // Gist sync against a fake GitHub: create, then a second device merges.
    let gist = null; const secret = "github_pat_TEST"; const bodies = [];
    const fake = async (c) => c.route("https://api.github.com/**", async (route) => {
      const r = route.request(), cors = { "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*" };
      if (r.method() === "OPTIONS") return route.fulfill({ status: 204, headers: cors });
      const send = (status, json) => route.fulfill({ status, headers: cors, json });
      if (r.headers().authorization !== `Bearer ${secret}`) return send(401, {});
      if (r.postData()) bodies.push(r.postData());
      if (r.method() === "POST") { gist = JSON.parse(r.postData()); assert.strictEqual(gist.public, false); return send(201, { id: "g1", files: gist.files }); }
      if (r.method() === "PATCH") { gist = { ...gist, ...JSON.parse(r.postData()) }; return send(200, { id: "g1" }); }
      if (r.url().includes("/gists?")) return send(200, gist ? [{ id: "g1", files: { "ai-trainer-progress.json": {} } }] : []);
      return send(200, { id: "g1", files: gist.files });
    });
    const connect = async (p, token) => { await p.goto(base + "#/settings"); await p.locator("[name=token]").fill(token); await p.getByText("Сохранить и синхронизировать").click(); await p.locator("[data-status].note").waitFor(); return p.textContent("[data-status]"); };
    await fake(ctx);
    assert((await connect(page, "bad")).includes("токен неверный"));
    errors.splice(0, errors.length, ...errors.filter((e) => !e.includes("401")));
    assert((await connect(page, secret)).includes("Синхронизировано"));
    const second = await browser.newContext(); await fake(second);
    const dev2 = await open("#/", second);
    await dev2.evaluate(() => localStorage.setItem("ai-trainer-progress", JSON.stringify({ lessons: { "E9.1": { ok: 1, t: 1 } } }))); await dev2.reload();
    assert((await connect(dev2, secret)).includes("Синхронизировано"));
    const remote = JSON.parse(gist.files["ai-trainer-progress.json"].content);
    assert(remote.lessons["E9.1"] && remote.lessons["S.1"], "прогресс двух устройств не объединился");
    assert(!bodies.join().includes("развёрнутый ответ") && !bodies.join().includes(secret), "в Gist ушло лишнее");
    assert(!exported.includes(secret));
    await second.close();
    console.log("экспорт, импорт, синхронизация: ок");

    // An endless loop does not hang the page.
    const loop = await open("#/lesson/S.5"); const box = loop.locator("#ex-c");
    await box.locator(".cm-content").evaluate((el) => { el.focus(); document.execCommand("selectAll"); document.execCommand("insertText", false, "while True:\n    pass"); });
    await box.getByRole("button", { name: "Запустить и проверить" }).click();
    await box.getByText("дольше 10 секунд").waitFor({ timeout: 40000 });
    console.log("бесконечный цикл остановлен: ок");

    if (shots) {
      fs.mkdirSync(shots, { recursive: true });
      for (const [name, hash, w, scheme] of [["map", "#/", 1180, "light"], ["map-dark", "#/", 820, "dark"], ["lesson", "#/lesson/E1.4", 820, "light"], ["lesson-dark", "#/lesson/S.2", 820, "dark"], ["phone", "#/lesson/E1.1", 390, "light"], ["settings", "#/settings", 820, "light"], ["review", "#/review", 820, "light"]]) {
        const c = await browser.newContext({ viewport: { width: w, height: 1100 }, colorScheme: scheme });
        const p = await open(hash, c);
        if (name === "review") { await p.evaluate(() => localStorage.setItem("ai-trainer-progress", JSON.stringify({ lessons: { "E1.1": { ok: 1, t: 1 } } }))); await p.reload(); await p.waitForSelector(".card"); await p.getByText("Показать ответ").click(); }
        await p.waitForTimeout(500); await p.screenshot({ path: path.join(shots, name + ".png"), fullPage: name.startsWith("lesson") }); await c.close();
      }
    }
    assert.deepStrictEqual(errors, []);
    console.log("ошибок в консоли нет");
  } finally { await browser.close(); server.kill(); }
})().catch((e) => { console.error(e); process.exit(1); });
