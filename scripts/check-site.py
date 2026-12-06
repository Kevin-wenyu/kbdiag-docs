#!/usr/bin/env python3
"""Build and validate bilingual sources, canonical cards and local output links."""
import argparse
import json
import posixpath
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

# PLAN's explicit list is 17 (2+4+1+4+2+4), despite its original "16" heading.
COMMANDS = frozenset('status check session lock txn progress sql space object vacuum freeze wal checkpoint repl slots cluster server'.split())
LEGACY = {
    'session': ('sessions', 'waits'), 'lock': ('locks',), 'sql': ('top',),
    'object': ('obj', 'table', 'top-objects', 'seq'), 'vacuum': ('maint',),
    'wal': ('archive',), 'repl': ('ha',),
    'server': ('inst', 'params', 'license'),
}
CORE = {route: () for route in (
    '', 'docs/', 'docs/about/', 'docs/features/', 'docs/get-started/',
    'docs/get-started/reading-results/', 'docs/scenarios/',
    'docs/scenarios/slow-sql/', 'docs/scenarios/lock-waits/', 'docs/reference/',
    'docs/command-matrix/',
    *(f'docs/reference/{command}/' for command in sorted(COMMANDS)),
)}
MANIFEST_PATH = Path(__file__).resolve().parent.parent / 'cli-manifest.json'


PLACEHOLDER_NAMES = (
    'pid', 'table', 'int64', 'signed-int64', 'name', 't', 'file', 'gid',
    'db', 'host', 'port', 'user', 'sec', 'n', 'queryid', 'negative',
    'root_pid', 'blocker_pid', 'id',
)
PLACEHOLDER_RE = re.compile(
    r'<(?:' + '|'.join(re.escape(x) for x in PLACEHOLDER_NAMES) + r')>',
    re.IGNORECASE,
)
# Exclude 'table' from HTML tag ban because Markdown tables render as HTML <table>.
HTML_PLACEHOLDER_TAGS = frozenset(PLACEHOLDER_NAMES) - {'table'}


def strip_markdown_code(text):
    """Remove frontmatter, fenced code blocks, and inline code spans."""
    if text.startswith('---\n'):
        parts = text.split('\n---\n', 1)
        if len(parts) == 2:
            text = parts[1]
    text = re.sub(r'```[\s\S]*?```', '', text)
    text = re.sub(r'``[\s\S]*?``', '', text)
    return re.sub(r'`[^`\n]+`', '', text)


def validate_manifest(manifest_path):
    errors = []
    if not manifest_path.is_file():
        return [f'Missing pinned CLI manifest: {manifest_path.name}']
    try:
        entries = json.loads(manifest_path.read_text())
    except (OSError, ValueError) as exc:
        return [f'Invalid CLI manifest {manifest_path.name}: {exc}']
    visible_top = set()
    for entry in entries:
        if entry.get('hidden'):
            continue
        parts = entry.get('path', '').split()
        if len(parts) == 2 and parts[0] == 'kbdiag':
            visible_top.add(parts[1])
    if visible_top != COMMANDS:
        errors.append(
            f'Manifest command drift: missing={sorted(COMMANDS - visible_top)}, extra={sorted(visible_top - COMMANDS)}'
        )
    return errors


def validate_sources(content, manifest_path=MANIFEST_PATH):
    """Require exact reference membership, manifest parity, translation parity, linkTitle, safe placeholders and valid relrefs."""
    errors = validate_manifest(manifest_path) if manifest_path is not None else []
    pages = {p.relative_to(content).as_posix(): p.read_text() for p in content.rglob('*.md')}
    english = {p for p in pages if not re.search(r'\.[a-z]{2}(?:-[a-z]+)?\.md$', p)}
    chinese = {p[:-6] + '.md' for p in pages if p.endswith('.zh.md')}
    for path in sorted(english - chinese):
        errors.append(f'Missing ZH translation: {path}')
    for path in sorted(chinese - english):
        errors.append(f'Missing EN translation: {path}')
    for suffix in ('.md', '.zh.md'):
        cards = {p.relative_to(content/'docs/reference').as_posix()[:-len(suffix)] for p in (content/'docs/reference').rglob('*.md')
                 if p.name.endswith(suffix) and (suffix != '.md' or not p.name.endswith('.zh.md'))}
        expected = COMMANDS | {'_index'}
        if cards != expected:
            errors.append(f'Canonical reference set {suffix}: missing={sorted(expected-cards)}, extra={sorted(cards-expected)}')
        for command in sorted(COMMANDS):
            path = f'docs/reference/{command}{suffix}'
            text = pages.get(path, '')
            frontmatter = text.split('---', 2)[1] if text.startswith('---\n') else ''
            if not re.search(rf'(?m)^linkTitle:\s*["\']?{re.escape(command)}["\']?\s*$', frontmatter):
                errors.append(f'{path}: missing or mismatched linkTitle {command}')
            for old in LEGACY.get(command, ()):
                if f'/docs/reference/{old}/' not in frontmatter:
                    errors.append(f'{path}: missing legacy alias {old}')

    for path, text in sorted(pages.items()):
        for placeholder in PLACEHOLDER_RE.findall(strip_markdown_code(text)):
            errors.append(f'{path}: unescaped placeholder {placeholder} outside backticks')
        is_zh = path.endswith('.zh.md')
        for ref in re.findall(r'\{\{[<%]\s*relref\s+["\']([^"\']+)["\']\s*[>%]\}\}', text):
            target = ref.split('#', 1)[0]
            if not target:
                continue
            if target.startswith('/'):
                route = target.lstrip('/')
            else:
                route = posixpath.normpath((Path(path).parent / target).as_posix())
            route = route.rstrip('/')
            # Hugo resolves extensionless page routes and section _index pages.
            route = re.sub(r'(?:\.zh)?\.md$', '', route)
            base_route = route.removesuffix('/_index')
            variants = {route + '.md', base_route + '/_index.md'}
            if is_zh:
                variants = {v[:-3]+'.zh.md' for v in variants}
            if not variants.intersection(pages):
                errors.append(f'{path}: broken relref {ref}')
    return errors, len(english), len(chinese)

class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids, self.links, self.indexes, self.text, self.bad_tags = set(), [], [], [], set()
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        if tag in HTML_PLACEHOLDER_TAGS:
            self.bad_tags.add(tag)
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        if tag in ('a', 'link') and 'href' in attrs:
            self.links.append(attrs['href'])
        if tag in ('script', 'img') and 'src' in attrs:
            self.links.append(attrs['src'])
        if attrs.get('data-td-index-src'):
            self.indexes.append(attrs['data-td-index-src'])
            self.links.append(attrs['data-td-index-src'])

    def handle_data(self, text):
        self.text.append(text)


def validate(root, base, required=None):
    root = root.resolve()
    base = base.rstrip('/') + '/'
    origin = urlsplit(base)
    pages = {p: Page(p.read_text()) for p in root.rglob('*.html')}
    errors, checks = [], 0
    if not pages:
        errors.append('No HTML files: run Hugo first')

    def local_target(source, link):
        target = urlsplit(urljoin(source, link))
        if target.scheme not in ('http', 'https') or target.netloc.lower() != origin.netloc.lower():
            return None, None
        if not target.path.startswith(origin.path):
            errors.append(f'{link}: outside baseURL {origin.path}')
            return None, None
        path = (root / unquote(target.path[len(origin.path):])).resolve()
        if not path.is_relative_to(root):
            errors.append(f'{link}: escapes output directory')
            return None, None
        if path.is_dir():
            path /= 'index.html'
        return path, unquote(target.fragment)

    indexes = set()
    for path, page in pages.items():
        rel = path.relative_to(root).as_posix()
        for tag in sorted(page.bad_tags):
            errors.append(f'{rel}: unescaped placeholder tag <{tag}> rendered in HTML')
        source = base + (rel[:-10] if rel.endswith('index.html') else rel)
        for link in page.links:
            target, anchor = local_target(source, link)
            if target is None:
                continue
            checks += 1
            if not target.is_file():
                errors.append(f'{rel}: missing target {link}')
            elif anchor and target in pages and anchor not in pages[target].ids:
                errors.append(f'{rel}: missing anchor {link}')
        for link in page.indexes:
            target, _ = local_target(source, link)
            if target:
                indexes.add(target)

    required = CORE if required is None else required
    for prefix in ('', 'zh/'):
        for route, tokens in required.items():
            path = root / prefix / route / 'index.html'
            if path not in pages:
                errors.append(f'Missing required page: {prefix}{route}')
                continue
            text = ''.join(pages[path].text)
            for token in tokens:
                if token not in text:
                    errors.append(f'{prefix}{route}: missing evidence marker {token!r}')
        # Aliases must render to real destinations in both languages.
        if required:
            for command, aliases in LEGACY.items():
                destination = f'{prefix}docs/reference/{command}/'
                for alias in aliases:
                    alias_path = root / prefix / 'docs/reference' / alias / 'index.html'
                    if alias_path not in pages:
                        errors.append(f'Missing legacy redirect: {prefix}{alias}')
                    elif destination not in alias_path.read_text():
                        errors.append(f'Wrong legacy redirect: {prefix}{alias} -> {destination}')
            expected_routes = COMMANDS | {alias for aliases in LEGACY.values() for alias in aliases}
            reference = root / prefix / 'docs/reference'
            routes = {p.parent.relative_to(reference).as_posix()
                      for p in reference.glob('*/index.html')}
            for unexpected in sorted(routes - expected_routes):
                errors.append(f'Unexpected reference output: {prefix}{unexpected}')
    if required and not indexes:
        errors.append('No search indexes referenced by rendered HTML')
    for index in indexes:
        try:
            data = json.loads(index.read_text())
        except (OSError, ValueError) as exc:
            errors.append(f'Invalid search index {index.name}: {exc}')
            continue
        # OINK indexes are arrays of records with a ref URL.
        records = data if isinstance(data, list) else data.values() if isinstance(data, dict) else []
        for record in records:
            if not isinstance(record, dict):
                continue
            link = record.get('ref') or record.get('uri') or record.get('permalink')
            if link:
                path, _ = local_target(base, link)
                if path is not None and not path.is_file():
                    errors.append(f'Search index {index.name}: missing {link}')
    return errors, len(pages), checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('public'))
    parser.add_argument('--content', type=Path, default=Path('content'))
    parser.add_argument('--base-url', default='https://kevin-wenyu.github.io/kbdiag-docs/')
    parser.add_argument('--skip-build', action='store_true', help='Validate an already clean-built site (e.g. CI)')
    args = parser.parse_args()
    errors, en_count, zh_count = validate_sources(args.content)
    if not args.skip_build:
        try:
            build = subprocess.run(['hugo', '--minify', '--cleanDestinationDir', '--panicOnWarning',
                                    '--destination', str(args.root), '--baseURL', args.base_url], check=False)
        except OSError as exc:
            print(f'Hugo build failed: {exc}')
            return 1
        if build.returncode:
            print(f'Hugo build failed: exit {build.returncode}')
            return 1
    output_errors, pages, checks = validate(args.root, args.base_url)
    errors.extend(output_errors)
    for error in errors:
        print(error)
    print(f'EN {en_count} / ZH {zh_count} source pages; {len(COMMANDS)} canonical cards per language')
    print(f'{pages} HTML pages; {checks} link checks; {len(errors)} failures')
    return bool(errors)

if __name__ == '__main__':
    raise SystemExit(main())
