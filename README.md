# PGSTY Extensions

English and Chinese documentation for acdat, pgs3 and pg_opencc (SQL name `opencc`) at <https://ext.pgsty.com/>.

| Directory | Contents |
| --- | --- |
| `content/docs/` | Task guides and SQL references |
| `content/spec/` | Chinese engineering specifications at `/zh/spec/`, with links to tagged sources |
| `content/release/` | One bilingual note per version |
| `content/blog/` | Site announcements |
| `content/download*.md` | Generated Pigsty RPM and DEB matrices |
| `data/home/` | Bilingual OINK landing pages |
| `archetypes/` | Extension and release templates |

Use Hugo Extended 0.168.0 or newer and the Go version in `go.mod`.

```bash
make dev
make build
make check
make sync-download
```

`make sync-download` reads `~/build/pgext.cloud/content/e`. Override `PGEXT_SITE_DIR` to select another catalog checkout. `make check` verifies the pinned module, builds the site and checks internal files and fragments.

Documentation is licensed under [CC BY 4.0](LICENSE). Extension source and bundled dependencies carry their own licenses.
