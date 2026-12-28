# Article production flow

Every new article moves through one explicit state machine. The source of truth is
`drafts/articles/<slug>/flow.json`; the article, its claim map and reader report are
linked from that file. The flow is deliberately human-gated: automation checks
artifacts and consistency, while the author decides whether the text is worth
publishing.

## States

| State | Meaning | Required artifacts |
| --- | --- | --- |
| `idea` | Raw material has been captured | `input.md`, `brief.json` |
| `research` | Sources and claims are being collected | `input.md`, `brief.json` |
| `draft` | The article exists as a draft | `draft: true` article |
| `review` | Humanizer, factual review and external links passed | Current `brief.json` revisions |
| `reader` | Reader v2 packets have been generated | `.manifest.json` in `reader/` |
| `ready` | Reader report exists, cover SVG is valid and the author approved the text | `report.json`, `quality: diagnostic`, `public/covers/<section>/<slug>.svg` (or legacy `.webp`) |
| `published` | The article was finalized and the site build passed | `draft: false`, valid cover, passing publish gate |
| `archived` | The idea or article is no longer active | Flow history explains why |

Transitions are guarded. `draft -> ready`, `review -> published` and similar
shortcuts are rejected. Publication is a separate command and never runs
`git push` automatically.

## Commands

Run from the repository root:

```bash
# Capture raw material and create the claim-map skeleton.
npm run flow -- init <slug> --section <section> [--source <file>]

# Show one flow or the whole queue.
npm run flow -- status [slug]

# Move to the next state after doing the work described by the skill.
npm run flow -- advance <slug> research
npm run flow -- advance <slug> draft --title "Заголовок"
npm run flow -- advance <slug> review

# Generate full-text Reader v2 packets.
npm run flow -- reader <slug> --model <model>

# After the reader report and explicit author approval.
npm run flow -- advance <slug> ready

# Finalize draft:false, run the publish gate, astro check, build and link check.
npm run flow -- publish <slug>

# Finalize multiple ready articles in one shared astro check, build and link check.
npm run flow -- publish-batch <slug1> <slug2> ...

# Record aggregate post-publication data.
npm run flow -- feedback <slug> --views 100 --depth-25 80 --depth-50 60 \
  --depth-75 40 --depth-100 20 --notes "..."
```

`publish` restores the article and `brief.json` if any build check fails. Commit
and push remain explicit manual steps.

## CI contract

`npm run test:flow` runs the state-machine, publish-gate and Reader v2 tests.
`npm run check:flow` validates every `flow.json`, including local source snapshots.
CI runs `validate-all --no-snapshots`: source snapshots are intentionally ignored
by Git, so CI checks their metadata and hashes without requiring the local files.
CI also runs `check-new` against the pull-request base or previous push: a newly
added article without a flow, a flow that has not reached `ready`, or a missing
or invalid editorial cover under `public/covers/<section>/<slug>.{svg,webp}`
fails the check. Finally, CI verifies the generated offline books via
`python3 scripts/test_build_books.py --dist dist`.

Reader packets are local artifacts and are ignored by Git. The manifest, answers,
report, feedback and flow history stay with the article so the decision can be
audited later.

## Relationship to the writing skill

`write-my-article` owns the creative and factual workflow. `article_flow.py` owns
state, artifact presence and publication mechanics. The skill must not bypass the
flow: a new article starts with `flow init`, and publication ends with
`flow publish` followed by an explicit Git commit and push.
