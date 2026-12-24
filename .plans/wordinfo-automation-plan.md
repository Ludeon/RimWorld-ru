# План: механизм пополнения словарей `Case.txt` / `Plural.txt`

> **Статус: актуализировано под текущую архитектуру `tools/` (ветка `wordinfo-cases-rework-by-ai`).**
> Этапы 0 и 1 уже выполнены вручную. Остальные этапы переписаны под фактическую структуру кода.

## Context

Сейчас переводчики вручную решают, нужна ли сущности (метке дефа или Keyed-строке) запись в
`WordInfo/Case.txt` (6 падежей) и `WordInfo/Plural.txt` (ед.; мн.), и вручную склоняют её.
CI-проверка `tools/check_wordinfo.py` уже умеет вычислять «обязательные» сущности по единой
таблице правил `tools/wordinfo_rules.py`. Нужен механизм для трёх сценариев из
`wordinfo-automation-task.md`:
1. по строке файла локализации определить, нужна ли запись в словарях, и добавить её со склонениями;
2. массово привести словарь в соответствие с требованиями (недостающее добавить, лишнее показать в отчёте);
3. дать ИИ сторонней студии тот же механизм в машиночитаемом виде.

Решения, принятые с пользователем: ядро — Python CLI в `tools/`, запуск из VS Code через
task + горячую клавишу (без Continue); склонение — гибрид pymorphy3 + локальная LLM,
модель выбираем замером; сценарий 2 — сначала чистка правил (сделана), потом дописывание с
ревью через `git diff`, лишнее не удаляется автоматически; для студии — `--json`, `--forms`
и документ в `docs/agents/`.

## Факты о механике, на которые опираемся (проверено в `.Decompiled`)

- `Verse/LanguageWordInfo.cs:109-123`: файл `WordInfo/<Имя>.txt` из всех папок языка. Строка
  делится по `;`, ключ — `output[0].ToLower()`, при повторе побеждает первый (порядок DLC важен).
- `Verse/LanguageWorker_Russian.cs:57`: поиск по префиксу из целых слов. Ключ `шлем` закрывает
  `шлем из психофольги`, хвост приклеивается без изменений. Значит, «нужна ли запись» = «есть ли
  уже ключ, совпадающий с префиксом». В `wordinfo_lib.py` это повторено (`get_lookup_candidates`).
- `LanguageWorker_Russian.cs:30`: при `count` форма мн. ч. из `Plural.txt` тоже ищется в `Case`
  (родительный падеж). Добавление в Plural ⇒ нужна ещё строка Case для формы мн. ч.
- Формат файлов: UTF-8 **с BOM**, CRLF, группы `// <ТипДефа>|Keyed`. Группа может
  повторяться (`// ThingDef` трижды в `Core/WordInfo/Case.txt`), внутри групп есть пустые строки.

## Архитектура (текущая)

```
tools/helpers.py           ← DLC_DIR_NAMES (с Odyssey), get_xml_file_paths, цвета терминала
tools/wordinfo_rules.py    ← единая таблица EntityRule + флаги Form (CASE/PLURAL/PLURAL_CASE/COUNTED)
tools/wordinfo_lib.py      ← модель Line/Need/WordInfoDB/NeedsDB + detect_issues, locate_entity, requirements_for
tools/check_wordinfo.py    ← тонкая обёртка над wordinfo_lib (CI-вывод не менялся)
tools/wordinfo_inflect.py  ← склонение: бэкенды pymorphy3 / ollama / manual   (НЕ СДЕЛАНО)
tools/wordinfo.py          ← CLI: status | add | sync (+ --json, --forms, --dry-run)  (НЕ СДЕЛАНО)
tools/wordinfo_eval.py     ← замер качества склонятелей на существующих словарях  (НЕ СДЕЛАНО)
tools/requirements.txt     ← зависимости (pymorphy3 и пр.)                     (НЕ СДЕЛАНО)
.vscode/tasks.json         ← задачи VS Code для сценариев 1 и 2               (НЕ СДЕЛАНО)
docs/agents/wordinfo.md    ← документ для агентов (сценарий 3) + строка в AGENTS.md  (НЕ СДЕЛАНО)
```

### Что уже есть в `wordinfo_rules.py`

Единая таблица `ENTITY_RULES: list[EntityRule]`. Каждое правило — блок (папка `DefInjected/<Тип>`
или `KEYED_BLOCK`), регэксп тега и набор требуемых форм через флаги:

- `Form.CASE` — значение само склоняется (строка в `Case.txt`);
- `Form.PLURAL` — значение ставится во мн. ч. (строка в `Plural.txt`);
- `Form.PLURAL_CASE` — форма мн. ч. затем склоняется (строка в `Case.txt` для мн. ч.);
  включает `PLURAL`;
- `Form.COUNTED` — `Pluralize(value, count)`: `CASE | PLURAL_CASE`.

У тега может быть несколько правил — формы объединяются (`get_entity_forms`).
`MAIN_LABEL = ^\w+\.label$` — общий регэксп «главной метки» дефа.

### Что уже есть в `wordinfo_lib.py`

Типы: `Table` (Case/Plural), `Line`, `Need`, `Issue` + `Severity`, `Requirement` +
`RequirementKind`, `LocatedEntity`, `Status`. Хранилища: `WordInfoDB` (все строки словарей,
поиск по префиксу, `do_lookup` формы с хвостом), `NeedsDB` (все потребности без дублей,
индексы). Публичное API:

- `detect_issues(wordinfo_db, needs_db, dlc, table)` — CI-проверка одной таблицы одного DLC;
- `locate_entity(path, line)` — по файлу и строке вернуть `LocatedEntity(dlc, block, tag, value)`;
- `requirements_for(dlc, block, tag, value)` — какие коллекции требуют сущность и чем она уже покрыта.

`get_dlc_and_block`, `find_element_at_line`, `TopLevelLineRanges` (expat для номеров строк) —
реализованы. `wordinfo_ignore.txt` пока **не** учитывается (нет ни файла, ни логики).

## Этапы

### Этап 0. Чистка правил «обязательности» — ✅ ВЫПОЛНЕН

Ход, принятые решения и соглашения по записям — в `wordinfo-automation-plan-stage0.md`.
Итог зафиксирован в `wordinfo_rules.py`: паттерны сведены в единую таблицу, лишние удалены
(`Remove reportedly unused patterns`, `Remove TerrainDef`), добавлены недостающие
(`HediffDef.labelNoun`, `chargeNoun`, `tools.*.label`, множители `FertilityLower|TemperatureLower|…`).
Правила остались только регэкспами по тегу, без иерархии `.Data` и без списка исключений.

### Этап 1. Библиотека `wordinfo_lib.py` + `wordinfo_rules.py` — ✅ ВЫПОЛНЕН

Модель и правила вынесены из `check_wordinfo.py`. `check_wordinfo.py` стал тонкой обёрткой
(импортирует `Table`, `Issue`, `Severity`, `detect_issues`, `WordInfoDB`, `NeedsDB`, `dlc_path`).
Реализовано сверх плана: `locate_entity`, `requirements_for`, `get_dlc_and_block`,
`find_element_at_line`/`TopLevelLineRanges` — то, что планом относилось к этапу 2.
CI-вывод по замыслу не менялся; байтовое сравнение до/после не делали (см. «Проверка»).

### Этап 2. `wordinfo.py status` — отчёт (сценарии 1 и 3)

Ядро (`requirements_for`, `locate_entity`) уже есть. Осталось:
- CLI `tools/wordinfo.py` с подкомандой `status <file> <line>` и `status --dlc … --group … --tag … --value "…"`.
- Вывод — таблица из постановки, плюс строка для формы мн. ч. в `Case`:
  ```
  collection          required group   actual group(s)    status
  Case.txt            ThingDef         Keyed, ThingDef    OK
  Plural.txt          ThingDef         None               NEEDS ACTION
  Case.txt (мн. ч.)   ThingDef         None               NEEDS ACTION
  ```
- `--json` — тот же результат структурой. Учесть `wordinfo_ignore.txt` (завести файл и логику).

### Этап 3. Склонение `wordinfo_inflect.py`

- Интерфейс: `inflect_case(phrase) -> 6 форм`, `pluralize(phrase) -> мн.ч.`. Бэкенды:
  - **pymorphy3** (новая зависимость; появится `tools/requirements.txt`). Обычно справляется
    с одним словом и «прил. + сущ.»: прилагательные согласуются по роду, числу и падежу главного
    существительного, предложные хвосты («из психофольги») не меняются, дефисные слова
    («пояс-щит») склоняются по частям. Если разбор неоднозначен — эскалирует к LLM.
  - **ollama** (локальная LLM по HTTP `localhost:11434`): промпт с few-shot. Примеры берём из
    уже существующих строк словаря, похожих по последнему или главному слову. Ответ строго JSON, temperature 0.
  - **manual**: формы передаются через `--forms "им; род; дат; вин; тв; пр"` (для студии и ручных правок).
- Валидация любого результата: 6 непустых форм, им. п. равен исходному значению; каждое слово
  форм pymorphy распознаёт как словоформу. Иначе запись помечается `// TODO проверить` (не молча).
- Конфиг модели — в `tools/wordinfo.local.json` (в `.gitignore`) или в переменных окружения.
  Ключи API в репозиторий не кладём.

### Этап 4. Выбор модели — `wordinfo_eval.py`

- Эталон — существующие `Case.txt`/`Plural.txt` всех DLC. Метрика — точное совпадение по каждой
  форме и по строке целиком, отдельно для одного слова и словосочетаний.
- Кандидаты под RTX 3070 (8 ГБ VRAM) + 32 ГБ RAM, Q4_K_M:
  - базовая линия — только pymorphy3;
  - `qwen3:8b`;
  - Vikhr-YandexGPT-5-Lite-8B-it (GGUF, дообучена на русском);
  - YandexGPT-5-Lite-8B-instruct;
  - Gemma 3 12B (частичный offload в RAM, медленнее);
  - для сравнения облачный Gemini Flash.
  Перед замером сверить точные имена и доступность моделей в Ollama и на HF.
- По итогам зафиксировать в документации модель по умолчанию и порог, при котором pymorphy
  уступает место LLM.

### Этап 5. Запись в словари — `wordinfo.py add`

- `add <file> <line>` (или явные `--dlc/--group/--value`): `status` → склонение → вставка во все
  коллекции со статусом NEEDS ACTION.
- Правила вставки: файл — словарь DLC, к которому относится сущность (если файла нет, создаём).
  Место — конец последнего блока `// <Группа>` (если блока нет, создаём в конце). Сохраняем
  CRLF и **UTF-8 с BOM** (файлы словарей теперь с BOM). Если ключ уже есть (без учёта регистра),
  ничего не дописываем. Для Plural заодно дописываем Case для формы мн. ч.
- `--dry-run` печатает, что было бы вставлено. По умолчанию пишет в файл, ревью — через `git diff`.

### Этап 6. Массовая синхронизация — `wordinfo.py sync <Case.txt|Plural.txt>`

- Для открытого словаря: недостающее (ERROR «Required … has no actual matches») — пакетом
  через склонятель и вставку из этапа 5. Лишнее и записи «не в той DLC» не удаляем, а выводим
  отчётом (с `--json`).
- Прогресс и итог: «добавлено N, требует проверки M, лишних K». Ревью через `git diff`.

### Этап 7. Интеграция с VS Code (сценарии 1 и 2)

- `.vscode/tasks.json`: задачи «WordInfo: добавить сущность из строки» (`${file}`, `${lineNumber}`)
  и «WordInfo: синхронизировать словарь» (`${file}`).
- Горячие клавиши в workspace задать нельзя. В документации дать готовый фрагмент для
  пользовательского `keybindings.json` (`workbench.action.tasks.runTask` + имя задачи).
  Контекстного меню при этом подходе не будет, это осознанный компромисс.

### Этап 8. Сценарий 3 — для ИИ студии

- `docs/agents/wordinfo.md`: когда сущности нужна запись, формат файлов, порядок падежей,
  префиксный матчинг, команды `status`/`add`/`sync` с `--json` и `--forms` (агент студии
  склоняет сам и передаёт формы, наша LLM ему не нужна), обязательный прогон `script/test.ps1`.
- Строка в таблице документов `AGENTS.md`. Опционально — prompt в `.continue/prompts/` по образцу `resolve-placeholder.md`.

## Порядок PR

1. ~~Этап 0 + рефакторинг из этапа 1~~ — уже сделано вручную (проверить CI и закоммитить при необходимости).
2. Этап 2 (`status`, `--json`, `wordinfo_ignore.txt`).
3. Этапы 3–4 (склонятель + замер, выбор модели).
4. Этапы 5–7 (`add`, `sync`, `tasks.json`).
5. Этап 8 (документация для агентов).

## Проверка

- Рефакторинг: вывод `python tools/check_wordinfo.py` до и после совпадает (diff файлов вывода).
- `status`: на нескольких известных строках (`Core/DefInjected/ThingDef/...` с готовой записью,
  без записи, покрытой префиксом, Keyed `Animal`) результат совпадает с ожидаемым.
- `add --dry-run`, затем `add` на новой сущности; `git diff` показывает правильную группу,
  CRLF и BOM; повторный запуск ничего не меняет (идемпотентность).
- `sync` на `Odyssey/WordInfo/Plural.txt` (маленький словарь): число ERROR в `check_wordinfo.py` падает до нуля по добавленным.
- `wordinfo_eval.py` печатает таблицу точности по моделям.
- `script/test.ps1` проходит целиком.
