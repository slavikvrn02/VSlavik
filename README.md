# Наш бюджет

Спільний трекер витрат і доходів для двох людей. Працює як сторінка Claude (artifact) з базою даних:
дані синхронізуються між телефонами в реальному часі, фото чеку розбирає Claude.

- `app/template.html` — код додатка; `app/index.html` — зібрана версія (`python3 tools/build.py`).
- `data/cats.json` — категорії з Money Manager.
- `tools/convert_mmbak.py` — конвертер бекапу Money Manager (`.mmbak`) в історію для імпорту.

Структура бази: `tx/*` (нові записи, по документу на запис), `hist/YYYY-MM` (імпортована історія по місяцях),
`meta/budgets`, `meta/rates`, `meta/owner`, `people/*` (імена й кольори), `reports/*` (місячні висновки Claude).
