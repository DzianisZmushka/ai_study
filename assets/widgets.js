// Interactive figures. Probabilities were measured on qwen3.5:2b, see lesson E1.4.
const h = (html) => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstChild; };
const CATS = [["Б", 0.1219], ["М", 0.0994], ["Бар", 0.0922], ["П", 0.0636], ["К", 0.0503], ["Т", 0.0454]];

export function reshape(probs, T, topP) {
  const powered = probs.map((p) => (T === 0 ? (p === Math.max(...probs) ? 1 : 0) : (p / Math.max(...probs)) ** (1 / T)));
  const sum = powered.reduce((a, b) => a + b);
  const q = powered.map((p) => p / sum);
  let acc = 0;
  const kept = q.map((p) => { const keep = acc < topP - 1e-9; acc += p; return keep && p > 0; });
  const total = q.reduce((a, p, i) => a + (kept[i] ? p : 0), 0);
  return q.map((p, i) => ({ p: kept[i] ? p / total : 0, kept: kept[i] }));
}

export function sampler() {
  const el = h(`<div class="ex"><header><h3>Покрути сам</h3></header>
    <p>Шесть вариантов первого токена в ответ на «Придумай имя для кота». Для простоты считаем, что других вариантов нет.</p>
    <label>Temperature: <b data-t></b><input type="range" min="0" max="2" step="0.1" value="1" data-ti></label>
    <label>Top-p: <b data-p></b><input type="range" min="0.1" max="1" step="0.05" value="1" data-pi></label>
    <div class="bars"></div><div class="row"><button type="button">Выбрать 20 раз</button><span data-out aria-live="polite"></span></div></div>`);
  const $ = (s) => el.querySelector(s);
  let current;
  const draw = () => {
    const T = +$("[data-ti]").value, P = +$("[data-pi]").value;
    $("[data-t]").textContent = T.toFixed(1); $("[data-p]").textContent = P.toFixed(2);
    current = reshape(CATS.map((c) => c[1]), T, P);
    $(".bars").innerHTML = current.map((c, i) =>
      `<span><code>${CATS[i][0]}</code></span><div class="b" style="width:${c.p * 100}%"></div><span>${c.kept ? (c.p * 100).toFixed(0) + "%" : "отброшен"}</span>`).join("");
    $("[data-out]").textContent = "";
  };
  el.addEventListener("input", draw);
  $("button").onclick = () => {
    const pick = () => { let r = Math.random(); for (const [i, c] of current.entries()) if (c.kept && (r -= c.p) <= 0) return CATS[i][0]; return CATS[0][0]; };
    $("[data-out]").textContent = Array.from({ length: 20 }, pick).join(" · ");
  };
  draw();
  return el;
}
export default { sampler };
