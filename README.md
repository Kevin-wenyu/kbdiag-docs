# kbdiag documentation

Website: https://Kevin-wenyu.github.io/kbdiag-docs/

Tool source: https://github.com/Kevin-wenyu/kbdiag

OINK Starter: https://github.com/pgsty/oink-starter.git @ 137843b25bacd76ddd1f7ce71330bf2e3155b954

Requires Hugo Extended 0.165.0 and Go >= 1.27.0.

Preview: `hugo server`

The English and Chinese site follows the locked canonical command tree in
`../kbdiag/docs/PLAN.md` §2. Its explicit list contains **17** top-level commands
(2 + 4 + 1 + 4 + 2 + 4), including `server`; the original “16” heading was a count error.
There are 27 source pages per language, including 17 five-section command cards.
Legacy reference URLs redirect with Hugo aliases and do not add sidebar cards.
Historical sanitized captures retain their original labels, operation IDs and values;
current recipes use canonical routes. A page rename does not certify new live testing.

Validate before merging or publishing:

```bash
python3 -m unittest discover -s scripts
hugo --minify
python3 scripts/check-site.py
```

The site checker checks source translation parity, the exact reference set,
five-section cards, node-specific matrices, legacy redirects, relrefs, rendered
links/anchors and search-index targets. It performs a clean Hugo build with warnings
treated as failures, so stale generated pages cannot hide a build error.
Use `--skip-build` only immediately after a clean build; Cloudflare builds must also
pass `--base-url "$CF_SITE_URL"` when validating their rendered links.

Workflow review: GitHub Pages runs unit tests and the site checker after its build.
Cloudflare Pages currently builds and deploys without those validation steps; add
the same gate before enabling production deployment. Both workflows normally deploy
from `main`; this documentation update is maintained on `v2` until release review.
