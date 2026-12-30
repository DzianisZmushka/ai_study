# Тренажёр AI-специалиста

Курс AI Engineer → Architect → Research: уроки, упражнения с автопроверкой, интервальные повторения. Работает на бесплатных инструментах и локальных моделях.

Программа — [CURRICULUM.md](CURRICULUM.md). Готовые уроки видны на карте сайта.

## Публикация на GitHub Pages

1. Открой Settings → Pages этого репозитория.
2. В разделе Build and deployment, в поле Source выбери **GitHub Actions**.
3. Открой Actions → Check and deploy → Run workflow или сделай push в `main`.
4. Когда оба шага станут зелёными, сайт откроется по адресу https://dzianiszmushka.github.io/ai_study/

Дальше каждый push в `main` публикует сайт сам. Если проверка уроков не прошла, старая версия остаётся на месте.

## Запуск на своём компьютере

```powershell
python -m http.server 8000
```

Открой http://localhost:8000. Интернет не нужен.

## Локальные задания

```powershell
cd labs
uv run pytest S/5
```

Модель и поставщик выбираются в `labs/config.toml`.
