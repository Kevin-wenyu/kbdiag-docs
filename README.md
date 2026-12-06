# kbdiag documentation

Website: https://Kevin-wenyu.github.io/kbdiag-docs/

Tool source: https://github.com/Kevin-wenyu/kbdiag

OINK Starter: https://github.com/pgsty/oink-starter.git @ 137843b25bacd76ddd1f7ce71330bf2e3155b954

Requires Hugo Extended 0.165.0 and Go >= 1.27.0.

Preview: `hugo server`

The English and Chinese documentation covers all **18** top-level `kbdiag` commands (grouped across 7 help sections matching `kbdiag --help`), with 30 source pages per language including 18 five-section reference cards, the auto-generated CLI flag reference, and the synced MECE command matrix. Legacy command URLs redirect via Hugo `aliases` without duplicating sidebar entries.

Validate before merging or publishing:

```bash
python3 -m unittest discover -s scripts
hugo --cleanDestinationDir --gc --minify --panicOnWarning
python3 scripts/check-site.py --skip-build
```

`scripts/check-site.py` validates:
- Pinned `cli-manifest.json` parity against all 18 canonical commands and 7 help groups
- Bilingual EN/ZH translation parity (`30` source pages per language)
- Exact 18 canonical reference cards with matching short `linkTitle` metadata and legacy `aliases`
- Reconciliation across `data/home/{en,zh}.yaml`, `content/docs/reference/_index.{md,zh.md}`, `content/docs/features/_index.{md,zh.md}`, `content/docs/cli-reference.{md,zh.md}`, and `README.md`
- Required `docs/command-matrix/` and `docs/cli-reference/` routes and MECE coverage
- Escaped command placeholders (no bare `<pid>`, `<table>`, `<int64>`, etc. outside code/backticks or in rendered HTML)
- Valid Hugo `relref` links, rendered HTML links/anchors, legacy redirect pages, and search-index targets

Both GitHub Pages (`.github/workflows/github-pages.yaml`) and Cloudflare Pages (`.github/workflows/cloudflare-pages.yaml`) run unit tests and `scripts/check-site.py --skip-build` after the clean Hugo build on `main`. The documentation branch is maintained on `v2` and merged into `main` for publishing.
