from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import sys


class FixtureHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.assets = []
        self.ids = []
        self.has_doctype = False

    def handle_decl(self, decl):
        self.has_doctype = decl.lower() == 'doctype html'

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        if tag == 'script':
            self.assets.append(attrs.get('src'))
        if tag == 'link' and attrs.get('rel') == 'stylesheet':
            self.assets.append(attrs.get('href'))


def build():
    root = Path('site')
    wanted = {'index.html', 'app.js', 'style.css'}
    items = list(root.iterdir())
    assert {p.name for p in items} == wanted, 'unexpected or missing fixture files'
    assert all(p.is_file() and not p.is_symlink() and p.stat().st_size > 0 for p in items), 'empty or unsafe fixture file'
    html = FixtureHTML()
    html.feed((root / 'index.html').read_text())
    html.close()
    assert html.has_doctype and html.ids.count('result') == 1, 'fixture contract missing'
    assert sorted(html.assets, key=str) == ['app.js', 'style.css'], 'fixture references unexpected assets'
    print('Fixture build validated')


def secrets():
    patterns = {
        'synthetic canary': rb'HRMGR_' rb'FAKE_SECRET_[A-Z0-9]{16,}',
        'private key marker': rb'-----BEGIN (?:[A-Z0-9]+ )?PRIVATE KEY-----',
        'GitHub token pattern': rb'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{60,})\b',
        'Supabase secret key pattern': rb'\bsb_secret_[A-Za-z0-9_-]{20,}\b',
    }
    tracked = subprocess.check_output(['git', 'ls-files', '-z']).split(b'\0')
    if not any(tracked):
        raise ValueError('No tracked files to scan')
    hits = {}
    for name in filter(None, tracked):
        path = Path(name.decode())
        if not path.is_file() or path.is_symlink() or path.stat().st_size > 2_000_000:
            raise ValueError('Unscannable tracked entry')
        data = path.read_bytes()
        for label, rule in patterns.items():
            if re.search(rule, data):
                hits[label] = hits.get(label, 0) + 1
    if hits:
        for label, count in sorted(hits.items()):
            print(f'{label}: {count} tracked file(s)', file=sys.stderr)
        raise SystemExit(1)
    print('Fixture secret-pattern check passed; no matched values printed')


if __name__ == '__main__':
    allowed = {'build': build, 'secrets': secrets}
    if len(sys.argv) != 2 or sys.argv[1] not in allowed:
        raise SystemExit('Specify build or secrets')
    try:
        allowed[sys.argv[1]]()
    except (AssertionError, OSError, ValueError, subprocess.CalledProcessError):
        raise SystemExit('Fixture verification failed')
