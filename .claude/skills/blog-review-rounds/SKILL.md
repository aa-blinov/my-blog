---
name: blog-review-rounds
description: |
  Run repeated simulated-reader UX review rounds for blinov.monster that turn observations into gated
  fixes: serve the built dist/ stand, capture 20 fixed desktop and mobile frames with real timings,
  collect six independent persona verdicts on one 0-10 rubric, triage by frequency, fix 2-4 real
  defects, gate with the repo checks, update CHANGELOG.md, and report score deltas before asking to
  push. Load when the user asks for «ещё раунд», «прогони ревью блога», «итеративное улучшение
  блога», «проверь сайт глазами читателей», «UX-раунд», "another round", or persona-based UX review
  of blinov.monster.
license: MIT
metadata:
  version: "1.0.0"
  adapted-from: "aa-blinov/product-review-rounds@1.0.2"
  display-name: "Blog Review Rounds"
  short-description: "Simulated-reader UX review loops for blinov.monster that end in gated fixes"
---

# Blog Review Rounds

A review that ends in a document changes nothing. A review round ends in a gated build and a delta
report: six independent simulated readers inspect the same 20 frames across rounds, the rubric stays
fixed, and each round fixes the highest-frequency real defects without breaking `PRODUCT.md` or
`DESIGN.md`.

Adapted from `aa-blinov/product-review-rounds` (`v1.0.2`) for `my-blog` (`blinov.monster`).

## The loop

```
0. Stand  →  1. Round  →  2. Triage  →  3. Fix a batch  →  4. Gate  →  5. Release  →  6. Report  →  1.
```

One loop is one round. A round without a gated fix is a survey; a fix without a re-review is a guess.

### 0. Stand — the evidence must be the built site

Capture directly from the built static output in `dist/` with no stubbed articles, no mock stores,
and zero external network dependencies:

```bash
npm run review:stand -- --out reports/review-rounds/round-01
```

- **Fixed 20-frame manifest** (`references/stand-spec.md`): 11 desktop frames (`1440×900`, `ru-RU`,
  default light theme «Тёплая бумага»), 8 mobile touch frames (`390×844`, `device_scale_factor=2`,
  light theme), plus 1 mobile dark-theme check (`20-home-dark-mobile.png`, «Тёплый вечер»).
- **No external network**: `scripts/review-stand.py` serves `dist/` from `127.0.0.1:0` via stdlib
  `http.server`, uses `/usr/bin/google-chrome` with `chromium_sandbox=True` and
  `service_workers="block"`, and blocks + logs every cross-origin request in `metrics.json`.
- **Real timings and DOM telemetry**: `metrics.json` and Russian `stand-summary.md` record load
  timings (`domContentLoadedMs`, `loadMs`, `fcpMs`), transfer bytes, `/search/` index & lemma fetch
  and query filter times, horizontal overflow, broken images, and mobile `<44px` tap targets.
- **Known stand artifact**: the optional `workers/views/` aggregate view counter is absent on a local
  static stand. Mention it in the brief so personas do not misread missing view counts as a defect.
- **Keep frames out of git**: write rounds under `reports/review-rounds/round-NN/` (`/reports/` is
  gitignored) so Round N and Round N+1 remain directly comparable without polluting the repository.

### 1. Round — six independent readers, one rubric, no code

Create one read-only subagent type (`EnableWriteTools: false`) and launch six independent personas
in parallel using the briefs in `references/personas.md`: `anna-reader`, `irina-longread`,
`dmitry-developer`, `liza-designer`, `sergey-skeptic`, and `maxim-cto`.

Reuse the **exact same six `conversationId`s** across rounds via `send_message` so every persona
remembers its previous verdict and reports real improvements and regressions.

- **Same rubric every round**: integers `0–10` across `understandable, beautiful, phone, fast, trust,
  stay`. Anchors live in `references/personas.md`. `stay` is the headline metric.
- **Speed uses real numbers**: personas judge `fast` from `stand-summary.md` timings and visible
  layout/content cues, never from guesswork alone.
- **Evidence per claim**: every complaint must cite an exact frame filename (for example
  `13-home-footer-mobile.png`) or a `stand-summary.md` metric line.
- **Read-only discipline**: personas read frames and `stand-summary.md` only. They do not edit code,
  run shell commands, or open live URLs.
- **Exactly three complaints per persona**, ranked by pain, one sentence each.
- **Explicit regression check** from Round 2 onward: ask what improved and what got worse against
  the previous round.

### 2. Triage — frequency, then evidence

List all 18 complaints (6 personas × 3) and sort every single one into exactly one bucket:

| Bucket | Test | Action |
| --- | --- | --- |
| Real defect | Names a control, screen, or metric; reproduced in frames or `metrics.json` | Fix now if `≥3` personas (or repeat across rounds); if fewer than 2 items hit `≥3`, pick the strongest `2`-persona real defects |
| Evidence failure | «Не видно», «нет этого элемента» when it exists off-frame or failed to capture | Fix `scripts/review-stand.py` or add context; never argue with the reader |
| Stand artifact | Local missing `workers/views/`, blocked external origin, or static local host | Document in report; do not code around it |
| Taste | Single persona preference contradicting another or visual taste without defect | Record; do not act in this round |
| Product rule | Contradicts a pinned rule in `PRODUCT.md` or `DESIGN.md` | Do not override silently; ask the owner first |

Do not try to fix all 18 items in one pass. A small batch keeps the next round readable.

### 3. Fix a batch

- Pick **2 to 4 highest-frequency real defects** that a single round can carry cleanly.
- For each fix, record: reader complaint → concrete change → rule checked in `PRODUCT.md` / `DESIGN.md`.
- **Never edit published article Markdown** under `src/content/blog/` inside a UI review batch: doing
  so breaks `drafts/articles/<slug>/flow.json` and `brief.json` content hashes.
- If a fix intentionally adjusts a documented UI rule, update `PRODUCT.md`, `DESIGN.md`, and
  `.impeccable/design-full.md` in the same change.
- Update `CHANGELOG.md` under `## [Unreleased]` using *what was wrong → what it is now*.

### 4. Gate — run the real repository checks

Every fix batch runs the full verification chain before Round N+1 is captured:

```bash
npm run check:review-skill && \
npm run test:flow && \
npm run check:flow && \
npm run check && \
npm run build && \
npm run check:links && \
python3 scripts/test_build_books.py --dist dist
```

Then re-shoot the exact same 20 frames on the newly built `dist/`:

```bash
npm run review:stand -- --out reports/review-rounds/round-02
```

### 5. Release

Confirm `git status --short` contains only intended edits and leaves untracked drafts untouched.
**Never commit or push automatically**: pushing `master` deploys to GitHub Pages. Present the round
report, build/base commit hash, modified files, and rollback command, then ask the user whether to
commit and push or run another round.

### 6. Report

Write the round report in Russian to `reports/review-rounds/round-NN/report.md` and present a
concise one-screen summary in chat using `references/report-template.md`:

- Per-persona scores table (`average` rounded to 1 decimal with Russian comma + `previous`)
- `«Stay»` progression line (`R1 → R2 → ...`)
- Measured speed delta from `metrics.json`
- Fixed this round (complaint → change → rule checked)
- **Regressions** on their own line (every persona or scale drop, even if averages rose)
- Discarded / corrected items and stand artifacts not verifiable by personas
- Mandatory **«Что этот метод не умеет»** honesty note on the first report
- Top 3 queued complaints for the next round, by frequency
- Gates executed, base commit / dirty state, and rollback command

## Rules that keep rounds honest

- **Scores belong to the product, not to the round.** Same 20 frames, same rubric, same `ru-RU`
  locale, same default light theme (plus the single dark frame). Changing any mid-series resets history.
- **The reviewer is not the judge of its own work.** Round N fixes are scored by Round N+1 readers.
- **Regressions always get their own line**, even when averages improve.
- **Never report a round you cannot rebuild**: record frame path, base commit hash, and exact gates.
- **Stop at 2–4 fixes per round.**

## What this cannot do

Repeat this in the first report of a series so nobody over-reads the numbers:

- **A persona reads screens, not full workflows.** Twenty frames catch layout, clarity, spacing,
  and copy issues, not multi-step edge cases or error recovery after a bad input.
- **A persona cannot physically feel speed.** `fast` is anchored to `stand-summary.md` timings and
  visual cues, not real mobile CPU/network latency on 3G.
- **Simulated readers agree with their own briefs.** Six personas rank priorities by frequency; they
  do not represent a statistical sample of real blinov.monster visitors.
- **Scores are ordinal.** `7,8` vs `8,0` is noise; multi-round movement across the same series is the
  signal. Never compare numbers across different products.
- **Rounds polish what exists.** They do not invent missing product features nobody asked for.

## Support files

- `references/personas.md` — the six blog-specific role briefs, 0–10 rubric anchors, and prompt templates.
- `references/stand-spec.md` — the fixed 20-frame manifest, viewport settings, telemetry schema, and stand artifacts.
- `references/report-template.md` — Russian report skeleton and filled example for `blinov.monster`.
- `scripts/validate.mjs` — zero-dependency check run via `npm run check:review-skill`.
- `scripts/review-stand.py` (in repo root) — Playwright clean-stand capture harness run via `npm run review:stand`.
