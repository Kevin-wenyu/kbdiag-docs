import unittest

import pr_gate


VALID_BODY = """
## 验收标准
- `check-site.py --skip-build` 0 failures

## 用户批准
"确认" (2026-12-06 22:19)

## 影响清单
- [x] 配置与站点元数据（`hugo.yaml` / CI / 脚本）

## 验证证据
`Ran 36 tests OK`

## NOT RUN 项
None

## 风险与回滚
`git revert`
"""


class DocsPRGateTests(unittest.TestCase):
    def test_valid_docs_pr_passes(self):
        errs, warns = pr_gate.evaluate_pr("docs(ci): add pr task card gate", VALID_BODY, [])
        self.assertEqual(errs, [])
        self.assertEqual(warns, [])

    def test_missing_section_rejected(self):
        bad = VALID_BODY.replace("## 验证证据\n`Ran 36 tests OK`", "## 验证证据\nTBD")
        errs, _ = pr_gate.evaluate_pr("docs(ci): test", bad, [])
        self.assertTrue(any("验证证据" in e for e in errs))

    def test_merge_v2_to_main_title_allowed(self):
        errs, _ = pr_gate.evaluate_pr("Merge branch 'v2' into main", VALID_BODY, [])
        self.assertEqual(errs, [])


if __name__ == "__main__":
    unittest.main()
