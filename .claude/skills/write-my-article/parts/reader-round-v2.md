# Читательский раунд v2 (lean 4 агента по умолчанию)

Это диагностика текста одной моделью. Она не измеряет аудиторию, не предсказывает дочитывание и не заменяет живых читателей. Человеческая калибровка ещё не проведена, поэтому балл не является publish threshold.

## Режимы: `lean` (по умолчанию) и `full`

- **`lean` (4 агента)**:
  - **Pass A** — 3 линзы (`novice`, `dev`, `sharer`): дают диагностические `read`/`share` 0–10, `would_finish`, причину и точный фрагмент (без `would_share`, потому что оно дублировало `share`). Корреляция со старой 6-линзовой оценкой `r = 0.92`.
  - **Pass B** — 1 объединённая линза (`critic`): заполняет чеклист из 8 пунктов и называет **не больше 5 самых важных конкретных дефектов** (вшито правило границы литературы).
- **`full` (12 агентов)**: прежние 6 линз (`novice`, `phone`, `skeptic`, `dev`, `editor`, `sharer`) в раздельных Pass A и Pass B. Включается флагом `--mode full`.

## Запуск

```bash
npm run flow -- reader <slug> --model <модель>               # lean (4 агента)
npm run flow -- reader <slug> --mode full --model <модель>   # full (12 агентов)
```

Сборка отчёта:

```bash
python3 .claude/skills/write-my-article/scripts/reader_round.py critics-v2-report drafts/articles/<slug>/reader
```

- **`checklist_flags` считает только явные `no`**, никогда `unsure` (`no >= 1` в `lean`, `no >= 3` в `full`). Не запускай правки только из-за `unsure`.
- Точечный `--personas` помечает отчёт `mixed_revisions: true` (ответы остальных линз могли остаться с прошлой редакции); для сопоставимости после правки предпочитай свежий `lean`-запуск или слепое `compare`.

## Ограниченная правка (один проход) и слепое `compare`

Переписывай только если есть настоящий `high`-дефект ИЛИ `share < 5.5` / `read < 6.5` (шум одной модели по `share` достигает 0.44 в среднем и 1.16 в пике, поэтому не гоняйся за мелкими колебаниями):

1. Сохрани копию первой редакции (`r1-backup.md`, `r1-brief.json`).
2. Правя текст, держи рост объёма **не выше +10%**: на каждое новое пояснение или пример вырезай один лишний абзац/фразу.
3. После правки прогони `compile-brief` (если менялись теги) или `rehash`, `voice-check --record`, затем **независимое повторное ревью** (`approve-review --reviewer <имя>`).
4. Собери слепое A/B и B/A сравнение прямо по файлу черновика:

```bash
npm run flow -- compare <slug> --old-file drafts/articles/<slug>/r1-backup.md --mode lean --model <модель>
python3 .claude/skills/write-my-article/scripts/reader_round.py compare-report drafts/articles/<slug>/compare
```

**Правило отката**: оставляй R2 только если `consistent_new > consistent_old`. Иначе честно откатывайся к R1 (`r1-backup.md`, `r1-brief.json`).

## Запись оценки и явное одобрение

До человеческой калибровки используется статус `diagnostic`. Перенос баллов и одобрение разделены:

```bash
npm run flow -- apply-quality <slug>   # пишет quality_*, ставит approved_by: null
npm run flow -- approve <slug>         # явно ставит approved_by: author
```

Без `approved_by: author` (или флага `--approve` по явной команде автора) `publish_gate.py` блокирует переход в `ready` и публикацию.
