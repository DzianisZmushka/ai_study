// Parser of the lesson format. See CONTENT_GUIDE.md, section "Формат файла урока".
export function fill(text, stack) {
  return text.replace(/\{\{([\w.]+)\}\}/g, (_, path) => {
    const value = path.split(".").reduce((o, k) => o?.[k], stack);
    if (value === undefined) throw new Error(`В stack.json нет ${path}`);
    return value;
  });
}

function parseArgs(s) {
  const out = {};
  for (const m of s.matchAll(/(\w+)=(?:"([^"]*)"|(\S+))/g)) out[m[1]] = m[2] ?? m[3];
  return out;
}

function sections(body) {
  const out = { text: "" };
  let key = "text";
  for (const line of body.split("\n")) {
    const m = line.match(/^--- (\w+)$/);
    if (m) { key = m[1]; out[key] = ""; } else out[key] += line + "\n";
  }
  for (const k in out) out[k] = out[k].replace(/^\n+|\s+$/g, "");
  return out;
}

export function parseLesson(md) {
  const segments = [];
  let text = [], block = null;
  const flush = () => { if (text.join("").trim()) segments.push({ kind: "md", text: text.join("\n") }); text = []; };
  for (const line of md.split("\n")) {
    if (block) {
      if (line === ":::") {
        segments.push({ kind: block.kind, args: parseArgs(block.args), ...sections(block.body.join("\n")) });
        block = null;
      } else block.body.push(line);
      continue;
    }
    const m = line.match(/^:::(\w+) ?(.*)$/);
    if (!m) { text.push(line); continue; }
    flush();
    if (m[1] === "part" || m[1] === "widget") segments.push({ kind: m[1], value: m[2] });
    else block = { kind: m[1], args: m[2], body: [] };
  }
  if (block) throw new Error(`Блок ${block.kind} не закрыт`);
  flush();
  return segments;
}

export const parseOptions = (s) => s.split(/\n(?=- \[)/).map((raw) => {
  const m = raw.match(/^- \[(x| )\] ([\s\S]+?) :: ([\s\S]+)$/);
  if (!m) throw new Error("Неверный вариант: " + raw);
  return { right: m[1] === "x", text: m[2], why: m[3] };
});
