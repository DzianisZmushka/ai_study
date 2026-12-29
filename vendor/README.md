# Сторонние библиотеки

Лежат в репозитории, чтобы сайт работал без CDN. Источник — npm.

| Файл | Пакет | Версия |
|---|---|---|
| `pyodide/` | pyodide | 314.0.8 |
| `marked.esm.js` | marked | 18.4.5 |
| `highlight.js`, `languages/` | @highlightjs/cdn-assets | 11.13.0 |
| `editor.js` | codemirror 6.0.2 + @codemirror/lang-python, собран из `editor.src.js`: `esbuild editor.src.js --bundle --minify --format=esm` | — |
| `fonts/golos-*` | @fontsource-variable/golos-text | 6.0.0 |
| `fonts/jetbrains-*` | @fontsource-variable/jetbrains-mono | 6.0.1 |
