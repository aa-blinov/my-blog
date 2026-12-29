# Article production flow

Every new article moves through one explicit state machine. The source of truth is
`drafts/articles/<slug>/flow.json`; the article, its evidence pack, claim map,
review pack and reader report are linked from that file. The flow is deliberately
human-gated: automation checks artifacts and consistency, while the author decides
whether the text is worth publishing.

## States

| State | Meaning | Required artifacts |
| --- | --- | --- |
| `idea` | Raw material has been captured | `input.md`, `brief.json` |
| `research` | Sources downloaded and `evidence-pack.json` validated | `input.md`, `brief.json`, `evidence-pack.json` / `.md` |
| `draft` | Clean-context draft exists (`[Q#]` compiled via `compile-brief`) | `draft: true` article |
| `review` | Humanizer, independent factual review and external links passed | Current `revision` + `content_revision` in `brief.json` |
| `reader` | Reader v2 packets have been generated (`lean` 4-agent default or `full` 12) | `.manifest.json` in `reader/` |
| `ready` | Reader report exists, cover SVG is valid and quality is explicitly approved | `report.json`, `quality: diagnostic`, `approved_by: author`, valid cover |
| `published` | The article was finalized and the site build passed | `draft: false`, valid cover, passing publish gate |
| `archived` | The idea or article is no longer active | Flow history explains why |

Transitions are guarded. `draft -> ready`, `review -> published` and similar
shortcuts are rejected. Publication is a separate command and never runs
`git push` automatically.

## Commands (v3 decoupled pipeline)

Run from the repository root:

```bash
# Capture raw material and create the claim-map skeleton.
npm run flow -- init <slug> --section <section> [--source <file>]
npm run flow -- status [slug]

# Research stage: build zero-token OA shortlist via paper-search-mcp CLI, then verify quotes.
npm run flow -- discover <slug> --query "<en query>" [--sources ...] [--max-results 5] [--sort citations]
npm run flow -- evidence <slug>

# Writer stage: compile inline [Q#] tags into [N] chips, claims, beats, numbers & hashes.
npm run flow -- compile-brief <slug>

# Check chips, voice rules, mobile format and humanizer-ru; optionally record pass/score.
npm run flow -- voice-check <slug> [--no-humanizer] [--record]

# Review stage: build ±500-char source windows, verify, then approve review explicitly.
npm run flow -- review-pack <slug> [--window 500]
npm run flow -- approve-review <slug> [--reviewer blog-reviewer]

# Recompute SHA-256 revision/content_revision (resets review/humanizer/quality if prose changed).
npm run flow -- rehash <slug>

# Transitions.
npm run flow -- advance <slug> research
npm run flow -- advance <slug> draft --title "Заголовок"
npm run flow -- advance <slug> review

# Generate full-text Reader v2 packets (default --mode lean: 3 Pass A + 1 critic Pass B).
npm run flow -- reader <slug> [--mode lean|full] [--personas p1,p2] [--model <model>]

# Blind pairwise A/B and B/A comparison against a git revision or an uncommitted backup file.
npm run flow -- compare <slug> (--old-file <path> | --rev <rev>) [--mode lean|full] [--model <model>]

# Copy diagnostic Reader v2 scores (approved_by stays null until explicit approve).
npm run flow -- apply-quality <slug> [--approve]
npm run flow -- approve <slug> [--by author]
npm run flow -- advance <slug> ready

# Finalize draft:false, run the publish gate, astro check, build and link check.
npm run flow -- publish <slug>
npm run flow -- publish-batch <slug1> <slug2> ...

# Record aggregate post-publication data.
npm run flow -- feedback <slug> --views 100 --depth-25 80 --depth-50 60 \
  --depth-75 40 --depth-100 20 --notes "..."
```

`publish` restores the article and `brief.json` if any build check fails. Commit
and push remain explicit manual steps.

## Integrity and CI contract

- `content_revision` hashes the article after stripping only volatile frontmatter
  keys (`quality_status`, `quality_read`, `quality_share`, `quality_checked_at`,
  `draft`). Legacy `brief.json` files without `content_revision` remain valid.
- Editing prose after review/humanizer/quality resets those checks to `pending`
  on the next `rehash` until re-checked and re-approved.
- `npm run test:flow` runs the state-machine, publish-gate, evidence-pack,
  integrity and Reader v2 tests.
- `npm run check:flow` validates every `flow.json`, including local source snapshots.
- CI runs `validate-all --no-snapshots` and `check-new`, verifies editorial covers
  under `public/covers/<section>/<slug>.{svg,webp}`, and checks offline books via
  `python3 scripts/test_build_books.py --dist dist`.
