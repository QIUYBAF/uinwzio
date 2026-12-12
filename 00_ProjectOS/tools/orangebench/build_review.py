"""Build a private, local, serverless screening page. Python 3.10+ stdlib only.
All paths in the JSON manifest are relative to the output HTML file.
"""
import argparse
import json
import math
import os
import re
from pathlib import Path
from urllib.parse import quote


def render(manifest: Path, target: Path) -> None:
    template = Path(__file__).with_name('review.html')
    if (target.suffix.lower() != '.html' or target.resolve() in
            {manifest.resolve(), template.resolve()}):
        raise ValueError('Choose a separate output HTML path')
    c = json.loads(manifest.read_text(encoding='utf-8-sig'))
    for key in ('title', 'series', 'edition', 'reviewKey', 'resolution', 'preview'):
        if not isinstance(c.get(key), str) or not c[key].strip():
            raise ValueError(f'Missing {key}')
    if not re.fullmatch(r'[a-zA-Z0-9_.-]{1,80}', c['reviewKey']):
        raise ValueError('Use a short filename-safe reviewKey')
    for name in ('fps', 'frames'):
        if type(c.get(name)) is not int or c[name] < 1:
            raise ValueError(f'{name} must be a positive integer')
    chapters = c['chapters']
    if not chapters or chapters[0][0] != 0:
        raise ValueError('Start the first chapter at 0')
    prev = -1
    for seconds, title, subtitle in chapters:
        if (not math.isfinite(seconds) or seconds <= prev or
                seconds * c['fps'] >= c['frames'] or
                abs(seconds*c['fps'] - round(seconds*c['fps'])) > 0.0001):
            raise ValueError('Chapter positions must increase on the frame grid')
        if not isinstance(title, str) or not isinstance(subtitle, str):
            raise TypeError('Chapter labels must be plain text')
        prev = seconds

    def media(rel: str, allowed: set[str]) -> str:
        if (not rel or '\\' in rel or ':' in rel or rel.startswith('/') or
                any(ord(x) < 32 for x in rel) or Path(rel).suffix.lower() not in allowed):
            raise ValueError('Use a local relative media path with forward slashes')
        path = (target.parent / rel).resolve(strict=True)
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f'Missing media {rel}')
        return quote(rel, safe='/._-')

    video = {'.mp4', '.m4v', '.webm', '.mov'}
    c['preview'] = media(c['preview'], video)
    if c.get('subtitle'):
        c['subtitle'] = media(c['subtitle'], {'.srt', '.vtt'})
    if c.get('poster'):
        c['poster'] = media(c['poster'], {'.jpg', '.jpeg', '.png', '.webp'})
    c['high'] = [[name, media(rel, video)] for name, rel in c.get('high', [])]
    docs = {'.md', '.txt', '.pdf', '.csv', '.tsv', '.jpg', '.png', '.json'}
    c['links'] = [[name, media(rel, docs)] for name, rel in c.get('links', [])]
    markup = template.read_text(encoding='utf8')
    token = '@@SCREENING_CONFIG@@'
    if markup.count(token) != 1:
        raise ValueError('Unexpected template version')
    data = json.dumps(c, allow_nan=False, ensure_ascii=False).replace('<', r'\u003c')
    temp = target.with_suffix('.building.html')
    if temp.resolve() in {manifest.resolve(), template.resolve()}:
        raise ValueError('Choose another output name')
    with temp.open('x', encoding='utf8') as f:
        f.write(markup.replace(token, data))
    os.replace(temp, target)
    print(f'{len(chapters)} chapters at {c["fps"]} fps. Local output {target.name}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('output', type=Path)
    ns = parser.parse_args()
    render(ns.manifest, ns.output)
