## 变更说明
- 简要描述本文档 PR 的内容与关联的 `kbdiag` 主仓提交。

## 一致性与站点校验清单
- [ ] **主仓同步**：若本变更涉及命令、子命令、参数、默认值、输出格式或退出码，已在 `kbdiag` 主仓运行 `python3 scripts/sync-cli-docs.py --write --docs-repo ../kbdiag-docs`（或 `export_docs.py`）并同步 `cli-manifest.json`。
- [ ] **本地构建与对账**：
  - [ ] `python3 -m unittest discover -s scripts -p 'test_*.py'`
  - [ ] `hugo --cleanDestinationDir --gc --minify --panicOnWarning`
  - [ ] `python3 scripts/check-site.py --skip-build`
- [ ] **发布合入**：若面向用户发布，已将 `v2` 合入 `main` 并推送。
