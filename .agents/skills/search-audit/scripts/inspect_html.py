"""Summarize a supplied local HTML file for search review; no network or writes."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.headings, self.meta, self.links, self.schemas = [], [], {}, [], []
        self.images, self.missing_alt = 0, 0
        self.current = None
        self.schema = None
        self.svg_depth = 0
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'svg': self.svg_depth += 1
        if tag in ('title', 'h1', 'h2', 'h3') and not self.svg_depth: self.current = [tag, []]
        if tag == 'meta': self.meta[a.get('name', a.get('property', 'unknown'))] = a.get('content', '')
        if tag == 'link' and 'canonical' in a.get('rel', '').split(): self.links.append({'canonical': a.get('href', '')})
        if tag == 'a' and a.get('href'): self.links.append({'href': a['href']})
        if tag == 'img':
            self.images += 1
            self.missing_alt += 'alt' not in a
        if tag == 'script' and a.get('type') == 'application/ld+json': self.schema = []
    def handle_data(self, data):
        if self.current: self.current[1].append(data)
        if self.schema is not None: self.schema.append(data)
    def handle_endtag(self, tag):
        if tag == 'svg': self.svg_depth = max(0, self.svg_depth - 1)
        if self.current and self.current[0] == tag:
            text = ' '.join(''.join(self.current[1]).split())
            if tag == 'title': self.title.append(text)
            else: self.headings.append({'level': tag, 'text': text})
            self.current = None
        if tag == 'script' and self.schema is not None:
            try:
                value = json.loads(''.join(self.schema)); self.schemas.append({'valid_json': True, 'type': type(value).__name__})
            except ValueError: self.schemas.append({'valid_json': False})
            self.schema = None

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('file', type=Path)
    p.add_argument('--json', action='store_true')
    a = p.parse_args()
    d = Page(); d.feed(a.file.read_text(encoding='utf-8'))
    result = {'status': 'pass', 'source': str(a.file), 'title': d.title, 'meta': d.meta, 'headings': d.headings, 'images': d.images, 'images_without_alt_attribute': d.missing_alt, 'links': d.links, 'json_ld': d.schemas, 'limits': ['source markup only', 'no crawl, network, ranking or schema-eligibility validation']}
    print(json.dumps(result, ensure_ascii=False) if a.json else str(result))

if __name__ == '__main__': main()
