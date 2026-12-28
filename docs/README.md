# Documentation

The documents in this folder, and where the content of the site lives.

| Document | What it covers |
| --- | --- |
| [architecture.md](architecture.md) | The collections, catch-all route, search, covers, book pipeline, and boundaries. |
| [article-flow.md](article-flow.md) | The article production state machine, `publish` / `publish-batch`, and CI contract. |
| [visual-identity.md](visual-identity.md) | The editorial SVG/WebP cover specification, exact palette, prompt template, and tooling. |
| [content-plan.md](content-plan.md) | Темы статей и коротких заметок на шесть недель. |
| [screenshots/README.md](screenshots/README.md) | There are no screenshots in this repository. |
| [../README.md](../README.md) | The front door: what the site is, how it works, and how to build it. |
| [../AGENTS.md](../AGENTS.md) | The commands, the layout of the tree, and the traps. |
| [../PRODUCT.md](../PRODUCT.md) | The product truth: the readers, the constraints and the principles. |
| [../DESIGN.md](../DESIGN.md) | The design system: the colours, the type scale, the layout and the components. |
| [../astro.config.mts](../astro.config.mts) | The static output, the sitemap filter, and the 77 redirects. |
| [../src/config.ts](../src/config.ts) | The metadata of the site and the headings of the sections. |
| [../.claude/skills/](../.claude/skills/) | The two skills that write an article and a note in the voice of the author. |

## Where the content lives

The articles of the site are not documents of this repository. They are the
product, and they live in `src/content/`, in three collections with a schema
each.

| Collection | What it holds |
| --- | --- |
| `src/content/blog/` | 589 published articles (including 70 myth debunks) across 5 active top-level sections: `ai` (85), `dev` (30), `life` (10), `projects` (15), and `science` (449). Three additional folders (`ideas`, `knowledge`, `mgmt`) hold only their `about-*.md` intro files. |
| `src/content/pages/` | The home page (`main.md`) and the about page (`about-me.md`). |
| `src/content/notes/` | The short notes, one file per note, named after the UTC minute (2 drafts present, 0 published). |

Sixteen files in `blog/` are named `about-<folder>.md`. They carry the intro
text and Russian title of their folder rather than an article; empty folders
that hold only their intro file get no page and stay out of the sitemap and
feeds.

Eight folders are published series, because at least one published file in them
carries `part`:

| Series folder | Published parts |
| --- | --- |
| `ai/ai-for-the-unprepared/` | 5 |
| `ai/llm-for-business/` | 35 (`seriesKind: course`) |
| `dev/agent/` | 9 |
| `science/body-and-environment/` | 9 |
| `science/culture/thailand/` | 10 |
| `science/human-body/joint-hypermobility/` | 11 |
| `science/mental-health/antidepressants/` | 8 |
| `science/mental-health/self-diagnosis/` | 13 |

Editorial covers live in `public/covers/` (`535` SVG + `62` legacy WebP =
`597` total covers covering all `589` published articles and `8` series).

The articles and interface are in Russian, and the documents of the repository
are in English.

## Reading order

New here: [../README.md](../README.md), then
[architecture.md](architecture.md) for how the pages, search, covers, and books
are built.

Writing an article: [article-flow.md](article-flow.md) and the skill in
[../.claude/skills/write-my-article/SKILL.md](../.claude/skills/write-my-article/SKILL.md),
then [visual-identity.md](visual-identity.md) for the cover and the sources
rule in [../AGENTS.md](../AGENTS.md).

Changing the interface: [../DESIGN.md](../DESIGN.md) first (with full details
in [../.impeccable/design-full.md](../.impeccable/design-full.md)), because it
holds the rules that the stylesheet and the components are held to.
