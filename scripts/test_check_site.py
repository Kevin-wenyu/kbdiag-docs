import importlib.util
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
spec = importlib.util.spec_from_file_location('check_site', Path(__file__).with_name('check-site.py'))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class ValidationTests(unittest.TestCase):
    def check(self, html, files=None, required=None):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'index.html').write_text(html)
            for name, text in (files or {}).items():
                path=root/name; path.parent.mkdir(parents=True,exist_ok=True); path.write_text(text)
            return module.validate(root,'https://example.com/site/',{} if required is None else required)[0]

    def test_valid_anchor(self):
        self.assertEqual(self.check('<a href="#ok">link</a><h1 id="ok">Hi</h1>'), [])

    def test_missing_file(self):
        self.assertTrue(any('missing target' in e for e in self.check('<a href="absent/">link</a>')))

    def test_missing_anchor(self):
        self.assertTrue(any('missing anchor' in e for e in self.check('<a href="#absent">link</a>')))

    def test_outside_base(self):
        self.assertTrue(any('outside baseURL' in e for e in self.check('<a href="/docs/">link</a>')))

    def test_missing_translation(self):
        errors=self.check('hello',{'docs/index.html':'hello'}, {'docs/':()})
        self.assertIn('Missing required page: zh/docs/',errors)

    def test_evidence_marker(self):
        errors=self.check('hello',{'docs/index.html':'hello','zh/docs/index.html':'hello'}, {'docs/':('LSN',)})
        self.assertTrue(any('missing evidence marker' in e for e in errors))

    def test_missing_search_target(self):
        errors=self.check('<div data-td-index-src="search.json"></div>',{'search.json':'[{"ref":"https://example.com/site/absent/"}]'})
        self.assertTrue(any('Search index' in e for e in errors))

    def test_external_links_are_not_local_failures(self):
        self.assertEqual(self.check('<a href="https://elsewhere.example/absent/">external</a>'), [])

    def test_encoded_fragment(self):
        self.assertEqual(self.check('<a href="#%E4%B8%AD%E6%96%87">jump</a><h2 id="中文">title</h2>'), [])

    def test_root_without_html_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            errors, _, _ = module.validate(Path(directory), 'https://example.com/site/', {})
            self.assertIn('No HTML files: run Hugo first', errors)

    def test_placeholder_tag_in_html_rejected_while_table_allowed(self):
        self.assertEqual(self.check('<table><tr><td>ok</td></tr></table>'), [])
        errors = self.check('<p>run kbdiag session <pid></p>')
        self.assertTrue(any('<pid>' in e for e in errors))


class SourceTests(unittest.TestCase):
    def fixture(self, root):
        for zh in (False, True):
            suffix = '.zh.md' if zh else '.md'
            for command in sorted(module.COMMANDS):
                path = root/'docs/reference'/(command+suffix)
                path.parent.mkdir(parents=True, exist_ok=True)
                aliases = [f'/docs/reference/{old}/' for old in module.LEGACY.get(command, ())]
                text = '---\ntitle: '+command+'\nlinkTitle: '+json.dumps(command)+'\naliases: '+json.dumps(aliases)+'\n---\n\nUsage example.\n'
                path.write_text(text)
            (root/'docs/reference'/('_index'+suffix)).write_text('---\ntitle: Reference\n---\n')

    def inspect(self, mutate=None):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            if mutate:
                mutate(root)
            return module.validate_sources(root)

    def test_explicit_locked_tree_is_eighteen(self):
        self.assertEqual(len(module.COMMANDS), 18)
        self.assertIn('profile', module.COMMANDS)
        self.assertIn('server', module.COMMANDS)
        self.assertEqual(self.inspect(), ([], 19, 19))

    def test_missing_translation_anywhere(self):
        def mutate(root):
            (root/'extra.md').write_text('Untranslated page')
        self.assertIn('Missing ZH translation: extra.md', self.inspect(mutate)[0])

    def test_chinese_only_page(self):
        self.assertIn('Missing EN translation: orphan.md', self.inspect(lambda root: (root/'orphan.zh.md').write_text('孤页'))[0])

    def test_extra_legacy_card_rejected_even_if_bilingual(self):
        def mutate(root):
            for suffix in ('.md', '.zh.md'):
                (root/'docs/reference'/('locks'+suffix)).write_text('Legacy duplicate')
        self.assertTrue(any('extra=' in e and 'locks' in e for e in self.inspect(mutate)[0]))

    def test_missing_canonical_pair(self):
        def mutate(root):
            for suffix in ('.md', '.zh.md'):
                (root/'docs/reference'/('server'+suffix)).unlink()
        self.assertTrue(any('missing=' in e and 'server' in e for e in self.inspect(mutate)[0]))

    def test_duplicate_card_in_subdirectory(self):
        def mutate(root):
            nested = root/'docs/reference/nested'
            nested.mkdir()
            (nested/'lock.md').write_text('Duplicate canonical basename')
            (nested/'lock.zh.md').write_text('重复页')
        self.assertTrue(any('nested/lock' in e for e in self.inspect(mutate)[0]))

    def test_missing_alias(self):
        def mutate(root):
            path = root/'docs/reference/object.zh.md'
            path.write_text(path.read_text().replace('/docs/reference/table/', '/wrong/'))
        self.assertTrue(any('missing legacy alias table' in e for e in self.inspect(mutate)[0]))

    def test_relref_to_removed_page_rejected_even_with_alias(self):
        def mutate(root):
            with (root/'docs/reference/lock.md').open('a') as f:
                f.write('\n[old]({{< relref "/docs/reference/locks" >}})')
        self.assertTrue(any('broken relref' in e for e in self.inspect(mutate)[0]))

    def test_relref_page_section_and_fragment(self):
        def mutate(root):
            with (root/'docs/reference/lock.md').open('a') as f:
                f.write('\n[x]({{< relref "/docs/reference/txn#scope" >}})')
                f.write('\n[x]({{< relref "/docs/reference" >}})')
                f.write('\n[x]({{< relref "session" >}})')
                f.write('\n[x]({{< relref "../reference/session" >}})')
        self.assertEqual(self.inspect(mutate)[0], [])

    def test_content_requires_no_historical_commit_marker(self):
        # The fixture has no evidence commit hash or fixed PID; source validation is structural.
        self.assertEqual(self.inspect()[0], [])

    def test_missing_or_wrong_link_title_rejected(self):
        def mutate(root):
            path = root/'docs/reference/status.zh.md'
            path.write_text(path.read_text().replace('linkTitle: "status"', 'linkTitle: "status：错误"'))
        self.assertTrue(any('linkTitle status' in e for e in self.inspect(mutate)[0]))

    def test_unescaped_placeholder_rejected_outside_backticks(self):
        def ok_mutate(root):
            with (root/'docs/reference/session.md').open('a') as f:
                f.write('\nUse `session <pid>` or `` `lock --table <table>` ``.\n```bash\nkbdiag session <pid>\n```\n')
        self.assertEqual(self.inspect(ok_mutate)[0], [])

        def bad_mutate(root):
            with (root/'docs/reference/session.md').open('a') as f:
                f.write('\nRun session <pid> or --table <table> directly.\n')
        errors = self.inspect(bad_mutate)[0]
        self.assertTrue(any('<pid>' in e for e in errors))
        self.assertTrue(any('<table>' in e for e in errors))

    def test_manifest_drift_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            mpath = Path(directory) / 'cli-manifest.json'
            mpath.write_text(json.dumps([{'path': 'kbdiag status', 'hidden': False}]))
            errors = module.validate_manifest(mpath)
            self.assertTrue(any('Manifest command drift' in e for e in errors))


class BuildTests(unittest.TestCase):
    def test_default_validation_requires_successful_clean_hugo_build(self):
        with patch.object(module, 'validate_sources', return_value=([], 27, 27)), \
             patch.object(module.subprocess, 'run') as run, \
             patch.object(module, 'validate', return_value=([], 101, 5403)), \
             patch('sys.argv', ['check-site.py']), contextlib.redirect_stdout(io.StringIO()):
            run.return_value.returncode = 0
            self.assertFalse(module.main())
            command = run.call_args.args[0]
            self.assertIn('--minify', command)
            self.assertIn('--cleanDestinationDir', command)
            self.assertIn('--panicOnWarning', command)

    def test_build_failure_rejects_stale_public_output(self):
        with patch.object(module, 'validate_sources', return_value=([], 27, 27)), \
             patch.object(module.subprocess, 'run') as run, \
             patch.object(module, 'validate') as validate, \
             patch('sys.argv', ['check-site.py']), contextlib.redirect_stdout(io.StringIO()):
            run.return_value.returncode = 1
            self.assertTrue(module.main())
            validate.assert_not_called()

if __name__=='__main__':
    unittest.main()
