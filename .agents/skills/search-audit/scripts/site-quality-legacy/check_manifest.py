"""Validate a local review manifest. Does not navigate or make network requests."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('file', type=Path)
    p.add_argument('--json', action='store_true')
    a = p.parse_args()
    data = json.loads(a.file.read_text(encoding='utf-8'))
    errors = []
    pages = data.get('pages', [])
    if not isinstance(pages, list) or not pages: errors.append('pages must be a nonempty list')
    else:
        for page in pages:
            u = urlsplit(page.get('url', '') if isinstance(page, dict) else '')
            if u.scheme not in ('http', 'https', 'file') or u.username or u.password: errors.append('page URL must be http(s)/file without credentials')
            if u.scheme in ('http', 'https') and not u.hostname: errors.append('http(s) page needs a hostname')
    viewports = data.get('viewports', [])
    if not isinstance(viewports, list) or not viewports: errors.append('viewports must be a nonempty list')
    else:
        for v in viewports:
            if not isinstance(v, dict) or any(type(v.get(k)) is not int or v[k] < 200 for k in ('width', 'height')): errors.append('viewport dimensions must be integers >= 200')
    result = {'status': 'fail' if errors else 'pass', 'errors': errors, 'network_performed': False, 'page_count': len(pages) if isinstance(pages, list) else 0}
    print(json.dumps(result) if a.json else str(result))
    raise SystemExit(1 if errors else 0)

if __name__ == '__main__': main()
