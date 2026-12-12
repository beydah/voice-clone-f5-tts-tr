"""Offline structural checks for a standalone HTML/SVG diagram."""
import argparse
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import re

class Diagram(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.svgs, self.remote = [], [], []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a: self.ids.append(a['id'])
        if tag == 'svg': self.svgs.append(a)
        for key in ('href', 'src', 'action', 'xlink:href'):
            if re.match(r'^(?:https?:)?//', a.get(key, ''), re.I): self.remote.append(a[key])

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('file', type=Path)
    p.add_argument('--json', action='store_true')
    a = p.parse_args()
    source = a.file.read_text(encoding='utf-8')
    d = Diagram(); d.feed(source)
    issues = []
    if not d.svgs: issues.append('no SVG found')
    if any(n > 1 for n in Counter(d.ids).values()): issues.append('duplicate IDs')
    for svg in d.svgs:
        refs = svg.get('aria-labelledby', '').split()
        if svg.get('role') != 'img' or len(refs) < 2 or not all(x in d.ids for x in refs): issues.append('SVG needs accessible title and description references')
        if 'viewbox' not in svg: issues.append('SVG needs viewBox')
    if d.remote or re.search(r'@import|url\(\s*["\']?(?:https?:)?//', source, re.I): issues.append('remote dependency')
    result = {'status': 'fail' if issues else 'pass', 'issues': issues, 'svg_count': len(d.svgs), 'visual_check': 'not performed'}
    print(json.dumps(result) if a.json else str(result))
    raise SystemExit(1 if issues else 0)

if __name__ == '__main__': main()
