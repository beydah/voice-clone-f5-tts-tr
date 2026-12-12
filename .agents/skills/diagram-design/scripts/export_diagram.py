"""Export one selected accessible diagram to standalone SVG or authored block registry.

Offline, read-only without --out. Never overwrites sources or existing output.
"""
from __future__ import annotations
import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

sys.dont_write_bytecode = True
from self_check import parsed_document, check_css_references


def selected(root, value, output=False):
    path = Path(value)
    path = path if path.is_absolute() else root / path
    if any(p.is_symlink() or (hasattr(p, 'is_junction') and p.is_junction()) for p in (path, *path.parents)):
        raise ValueError('Directory links are not followed')
    path = path.resolve()
    if not path.is_relative_to(root):
        raise ValueError('Selected path must stay within --root')
    if any(p.lower() in {'secrets', 'finance', 'health', 'journals', '.git'} or p.startswith('.env') for p in path.relative_to(root).parts):
        raise ValueError('Private area is outside diagram export scope')
    if not output and not path.is_file():
        raise ValueError('Source file is missing')
    return path


class Registry(HTMLParser):
    def __init__(self):
        super().__init__()
        self.blocks = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if 'data-block-id' in values:
            if not values.get('data-block-name'):
                raise ValueError('A registry block lacks its authored name')
            keys = ('id', 'parent', 'name', 'input', 'output', 'constraint', 'assumption', 'impl')
            self.blocks.append({k: values['data-block-' + k] for k in keys if 'data-block-' + k in values})


def extract(text):
    matches = re.findall(r'<svg\b.*?</svg\s*>', text, re.I | re.S)
    if len(matches) != 1:
        raise ValueError('Select a file containing exactly one diagram SVG, rather than the gallery')
    svg = matches[0]
    if not re.search(r'\bviewBox\s*=', svg):
        raise ValueError('SVG requires an authored viewBox')
    if not re.search(r'\bxmlns\s*=', svg.split('>', 1)[0]):
        svg = svg.replace('<svg', '<svg xmlns="http://www.w3.org/2000/svg"', 1)
    if re.search(r'<(?:script|foreignObject|iframe|object)\b|\bon\w+\s*=|(?:href|src)\s*=\s*[\"\'](?:https?:|//|javascript:)|@import', svg, re.I):
        raise ValueError('Export source contains executable or external content')
    svg = re.sub(r'(fill|stroke)="rgba\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d*\.?\d+)\s*\)"', lambda m: f'{m[1]}="#{int(m[2]):02x}{int(m[3]):02x}{int(m[4]):02x}" {m[1]}-opacity="{m[5]}"', svg)
    svg = re.sub(r'(fill|stroke)="transparent"', r'\1="none"', svg)
    # XML validation catches malformed attributes without resolving external entities.
    tree = ET.fromstring(svg)
    for element in tree.iter():
        for key, value in element.attrib.items():
            local = key.rsplit('}', 1)[-1].lower()
            if local in {'href', 'src'} and value.strip() and not value.strip().startswith('#'):
                raise ValueError('Export references must be local #fragments; external files and data URLs are not embedded automatically')
    errors = []
    check_css_references(parsed_document(svg), errors)
    if errors:
        raise ValueError('; '.join(errors))
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + svg + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path.cwd())
    parser.add_argument('--source')
    parser.add_argument('--out')
    parser.add_argument('--registry', action='store_true')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    root = args.root.absolute()
    result = {'status': 'warn', 'root': str(root), 'network_performed': False, 'issues': []}
    try:
        if any(p.is_symlink() or (hasattr(p, 'is_junction') and p.is_junction()) for p in (root, *root.parents)) or not root.is_dir():
            raise ValueError('Root is missing or contains a directory link')
        root = root.resolve()
        result['root'] = str(root)
        if not args.source:
            result['issues'] = ['Select --source; --out saves explicitly']
        else:
            path = selected(root, args.source)
            text = path.read_text(encoding='utf-8-sig')
            if args.registry:
                registry = Registry()
                registry.feed(text)
                if not registry.blocks:
                    raise ValueError('No authored data-block-id metadata found')
                payload = json.dumps({'source': path.name, 'blocks': registry.blocks}, ensure_ascii=False, indent=2) + '\n'
            else:
                payload = extract(text)
            result.update(status='pass', bytes=len(payload.encode('utf-8')))
            if args.out:
                out = selected(root, args.out, output=True)
                if out.exists():
                    raise ValueError('Output already exists; choose a new path')
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(payload, encoding='utf-8', newline='\n')
                result['output'] = str(out)
    except (OSError, ValueError, ET.ParseError) as error:
        result.update(status='fail', issues=[str(error)])
    print(json.dumps(result) if args.json else f"{result['status']}: " + '; '.join(result['issues']))
    return {'pass': 0, 'warn': 1, 'fail': 2}[result['status']]


if __name__ == '__main__':
    raise SystemExit(main())
