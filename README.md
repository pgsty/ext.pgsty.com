# PGSTY Extensions

English and Chinese documentation for acdat, pgs3 and pg_opencc (SQL name `opencc`) at <https://ext.pgsty.com/>.

| Directory | Contents |
| --- | --- |
| `content/docs/` | Task guides and SQL references |
| `content/spec/` | Chinese engineering specifications at `/zh/spec/`, with development contracts and design history in the draft build |
| `content/release/` | One bilingual note per version |
| `content/blog/` | Site announcements |
| `content/download*.md` | Generated Pigsty RPM and DEB matrices |
| `data/home/` | Bilingual OINK landing pages |
| `archetypes/` | Extension and release templates |

Use Hugo Extended 0.168.0 or newer and the Go version in `go.mod`.

Run `make dev` to browse the source manuals for the four SQL extensions in development. Open `/docs/<extension>/` for English or `/zh/docs/<extension>/` for Chinese.

| Extension | English | 中文 |
| --- | --- | --- |
| `pg_agg` 0.6.0 | [Exact aggregates and array statistics](content/docs/pg_agg/_index.md) | [精确聚合与数组统计](content/docs/pg_agg/_index.zh.md) |
| `pg_compression` 0.1.0 | [Compressed frames and dictionaries](content/docs/pg_compression/_index.md) | [压缩帧与字典](content/docs/pg_compression/_index.zh.md) |
| `pg_codec` 0.1.0 | [Reversible text representations](content/docs/pg_codec/_index.md) | [可逆文本编码](content/docs/pg_codec/_index.zh.md) |
| `pg_hash` 0.1.0 | [Fingerprints, checksums and routing](content/docs/pg_hash/_index.md) | [指纹、校验和与分桶](content/docs/pg_hash/_index.zh.md) |

Current contracts are indexed in [the Chinese spec directory](content/spec/_index.zh.md). The four [independent review prompts](prompts/README.md) identify the applicable source, tests and required evidence. Closed design alternatives live in [the design archive](content/spec/archive/_index.zh.md). Original acceptance inputs can be retrieved from commit `323beee`.

```bash
make dev
make build
make check
make sync-download
```

`make sync-download` reads `~/build/pgext.cloud/content/e`. Override `PGEXT_SITE_DIR` to select another catalog checkout. `make check` verifies the pinned module, builds the site and checks internal files and fragments.

Documentation is licensed under [CC BY 4.0](LICENSE). Extension source and bundled dependencies carry their own licenses.
