# PGSTY Extensions

## 1. Mission

Maintain the bilingual first-party extension documentation at https://ext.pgsty.com/. The SQL names acdat, pgs3 and opencc determine the URL. The last project lives in pgsty/pg_opencc. The Vchord and Mooncake series have independent sites. This site uses Hugo Extended 0.168.0 or newer, Go 1.27.4 and OINK v1.8.0.

## 2. Hard Rules

1. **Pure OINK**:
   - Rely on the pinned `github.com/pgsty/oink` (see `go.mod`) layouts, shortcodes, and `data/home/en.yaml` sections. Do not copy or fork OINK templates into `layouts/` unless strictly necessary.
   - Always run Hugo with `GOWORK=off HUGO_MODULE_WORKSPACE=off`.
   - Never enable `--panicOnWarning` or `HUGO_PANICONWARNING`.

2. **Clean Git Tree**:
   - Never commit `public/`, `resources/`, `.hugo_build.lock`, `.venv-check/`, or temporary build directories.
   - Keep raw scrape/import artifacts in `~/tmp/ext-site/`, never inside the repository.

3. **Markdown & Component Conventions**:
   - **Callouts**: Use OINK GitHub-style blockquotes (`> [!NOTE]`, `> [!TIP]`, `> [!IMPORTANT]`, `> [!WARNING]`, `> [!CAUTION]`, `> [!DETAILS] Title`), never VitePress `:::` fences.
   - **Math**: Goldmark passthrough is configured with `inline: [['\(', '\)']]` and `block: [['$$', '$$'], ['\[', '\]']]` so currency values (`$1`, `$250`) are never swallowed as math. Pages using math must set `math: true` in front matter.
   - **Headings**: Never put shortcodes (`{{< badge ... >}}`) inside Markdown headings.
   - **Provenance**: Pages adapted from upstream must carry `upstream_source` (or inherit it via `cascade`) and `upstream_link`.

4. **Verification Gate**:
   - Every change must pass `make check`:
     ```bash
     make check
     ```
   - `make check` runs `go mod verify`, `hugo build --minify --cleanDestinationDir --printPathWarnings --printI18nWarnings`, and `python3 bin/check_internal_links.py /tmp/ext-check-public` (requiring 0 missing internal targets and 0 missing HTML fragments).

---

## 3. Writing the Docs

The docs have two readers: a person deciding whether this project is worth trusting, and an agent carrying out a task. Serve both by saying why before how, and by making every instruction executable as written.

1. **Page shape**:
   - Open with what the feature is, the problem it solves, and when to use it (or something else), in at most three sentences. Put that opening in `description`; OINK renders it below the title and includes it in the Markdown export. Begin the body with the next section.
   - Then: the mechanism, only as far as the reader needs it to make decisions → a minimal working example → decisions and tuning → limits → reference.
   - Each product explains its query path once. Tuning sections build on that explanation instead of listing knobs.

2. **What belongs in the docs**:
   - Describe the current release. Fixed bugs, version history, SQLSTATE codes, WAL and page internals, and toolchain versions belong in release notes. Name a version only where it changes what the reader does ("parallel builds need PostgreSQL 17+").
   - Keep source-version manuals and contracts for the four development extensions in draft pages. Publish release guides from tagged sources.
   - Apply the deletion test to every sentence: if it were gone, what would the reader do wrong? Delete sentences without an answer. Keep every condition and limit a real workload hits, stated once in a "Limits" or "Result order" section rather than in callouts throughout.
   - Approximation (recall, near-tie order, short results under selective filters, approximate sphere bounds) is explained once per product, with the SQL remedy, and linked from elsewhere.
   - Give decisions, not catalogues: the default, when to change it, and a tuning loop that ends by persisting the result.
   - Every number has a source: benchmark figures name the dataset and hardware and link to the run.
   - Legacy APIs live on one legacy or migration page, never beside the current workflow.

3. **Reference**:
   - Each setting, option, and function is defined in exactly one place, as a `{.fields meta="type default"}` table whose description says what the value trades off. Guides link to that entry.
   - When restructuring, keep anchors that other pages or the code repositories link to (add `<a id="...">` aliases) and keep old page URLs in `aliases`.

4. **Style**:
   - Plain, specific sentences. No marketing adjectives ("seamless", "powerful", "drastically"), no bold Title-Case lead-ins on every bullet, no `since vX` badges unless the reader needs the version.
   - Examples run in order and work on the documented release. Quote error messages verbatim so they can be searched.
   - Chinese pages are written as Chinese technical prose, not sentence-by-sentence translation. Paired pages share heading IDs, order, `weight`, and `aliases`.
   - Prefer native OINK forms: `{.steps}` for procedures, `{.fields}` for parameters. Use callouts only for something that loses data or breaks a deployment.
   - `content/docs/acdat/getting-started.md` and `content/docs/pgs3/getting-started.md` are the reference pages for tone and structure.


5. Verify user-facing claims against released tags, installation and upgrade SQL, sources and tests. Distinguish tested PostgreSQL majors from Pigsty package availability. Execute examples on a disposable cluster. Link Chinese guides to `/zh/spec/`. English guides and release notes cite the original tagged evidence. For source-only tags use a link to the tag tree. OINK release cards require a published GitHub Release.

## Engineering documents

Publish engineering specifications in Chinese under `/zh/spec/` using `.zh.md` files. Translate each released source in full, preserving sections, stable heading IDs, measurements, code and the distinction between design targets and measured results. Keep `source_link` and the applicable release. Link user-facing definitions to `/zh/docs/`. Update the engineering documents with each release that changes a design or its acceptance evidence.

Use `content/spec/extension-design.zh.md` for the common contract and `content/spec/<extension>/` for its maintained implementation contract. Each repository records actual versions, platforms and outcomes in its own `ACCEPTANCE.md`. Draft product menus belong in page front matter so Hugo omits them from production. Closed proposals live under `content/spec/archive/` with their original wording, dates and anchors. Use `prompts/review/` for current review tasks and `prompts/archive/` for completed assignments. For draft changes also build with `-D` and run the same internal-link checker on the draft output.

## Adding an extension

1. Run `GOWORK=off HUGO_MODULE_WORKSPACE=off hugo new content --kind extension docs/<slug>` and complete both languages.
2. Add bilingual `content/release/<slug>/_index` pages and the first release note.
3. Add both languages' menu entries and command-palette shortcuts to `hugo.yaml`. Give each extension a descriptive `icon`, `sidebar_root_for: self` and the same weight in both languages. Use weights 10, 20, 30 and up. Give every guide and subsection an icon.
4. Update the hero note, extension cards and capabilities in both `data/home` files.
5. Add the extension to the docs index in each language.
6. Add the SQL name to `EXTENSIONS` in `bin/sync_download.py`. Run `make sync-download`.
7. When engineering sources exist, add Chinese pages in `content/spec/<slug>/`, link them from `/zh/spec/` and add the corresponding Chinese menu entry.
8. Move the extension's docs to the site. Link the concise repository README to its guides and release notes.
9. Run `make check`.

Reserve `/e/`, `/ext/`, `/list/`, `/categories/`, `/os/`, `/repo/`, `/repos/`, `/pig/`, `/licenses/` and `/languages/`, including their `/zh/` counterparts, for catalog redirects.
