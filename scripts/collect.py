#!/usr/bin/env python3
"""The Atlas RSS collector. Standard library only, no AI or article rewriting."""
from __future__ import annotations
import concurrent.futures
import datetime as dt
import email.utils
import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'sources.json'
OUT = ROOT / 'docs' / 'articles.json'
MAX_ARTICLES = 1800
MAX_PER_SOURCE = 30
TIMEOUT_SEC = 9
USER_AGENT = 'TheAtlasReader/1.1 (+https://github.com; RSS/Atom cultural feed reader)'

# Exclude current political news. False positives are possible; articles remain at the origin.
BLOCK = re.compile(r'(?i)\b(?:trump|biden|putin|zelensky|netanyahu|hamas|gaza|ukraine|ucrania|ucraina|ucrania|israel|palestin[ae]|electi(?:on|ons)|élections?|elecciones?|eleccions?|elezioni|présidentielle|presidential election|presidencia|presidenza|prime minister|premier ministre|parliament|parlement|parlamento|parlament|government|gouvernement|gobierno|governo|govern|political scandal|politique politicienne|breaking news|última hora|ultima ora|en direct|live updates|guerra actual|guerre en cours|war in (?:ukraine|gaza))\b')
PROTECT = re.compile(r'(?i)\b(?:history of|historia de|histoire de|storia di|història de|medieval|ancient|antique|archaeology|archéologie|archeologia|archeología|segle|siglo|century|siècle|secolo|historic|historical)\b')

def text_clean(value: str) -> str:
    val = re.sub(r'<[^>]+>', ' ', value or '')
    return re.sub(r'\s+', ' ', html.unescape(val)).strip()

def tag_name(tag: str) -> str:
    return tag.rsplit('}', 1)[-1].lower()

def child_text(entry, *names) -> str:
    for key in names:
        for child in entry:
            if tag_name(child.tag) == key and child.text:
                return child.text.strip()
    return ''

def url_ok(raw: str) -> bool:
    try:
        p = urllib.parse.urlsplit(raw)
        return p.scheme in ('http', 'https') and bool(p.netloc) and len(raw) < 4000
    except ValueError:
        return False

def parse_date(raw: str) -> str:
    if not raw:
        return ''
    try:
        v = email.utils.parsedate_to_datetime(raw)
    except (ValueError, TypeError, IndexError):
        try:
            v = dt.datetime.fromisoformat(raw.replace('Z', '+00:00'))
        except ValueError:
            return ''
    if v.tzinfo is None:
        v = v.replace(tzinfo=dt.timezone.utc)
    return v.astimezone(dt.timezone.utc).isoformat().replace('+00:00', 'Z')

def extract_img(entry, desc: str, origin: str) -> str:
    img = ''
    for x in entry.iter():
        tag = tag_name(x.tag)
        if tag in ('thumbnail', 'content', 'enclosure', 'image'):
            if tag == 'image':
                url = x.get('href') or x.get('url') or child_text(x, 'url')
            else:
                url = x.get('url') or x.get('href') or ''
            kind = x.get('type', '')
            medium = x.get('medium', '')
            if url and (tag in ('thumbnail', 'image') or kind.startswith('image/') or medium == 'image'):
                img = url
                break
    if not img:
        m = re.search(r'<img\b[^>]*\bsrc\s*=\s*["\']([^"\']+)', desc, flags=re.I)
        if m:
            img = html.unescape(m.group(1))
    if img:
        img = urllib.parse.urljoin(origin, img)
    return img if url_ok(img) else ''

def parse_feed(payload: bytes, source: list[str]) -> list[dict]:
    name, lang, topic, feed_url = source
    root = ET.fromstring(payload)
    results = []
    for entry in root.iter():
        if tag_name(entry.tag) not in ('item', 'entry'):
            continue
        title = text_clean(child_text(entry, 'title'))[:240]
        description = child_text(entry, 'description', 'summary', 'encoded', 'content')
        subtitle = text_clean(description)[:460]
        link = child_text(entry, 'link')
        for node in entry:
            if tag_name(node.tag) == 'link' and node.get('href'):
                if node.get('rel', 'alternate') == 'alternate':
                    link = node.get('href')
                    break
        link = urllib.parse.urljoin(feed_url, link)
        if not title or not url_ok(link):
            continue
        if BLOCK.search(title + ' ' + subtitle) and not PROTECT.search(title):
            continue
        published = parse_date(child_text(entry, 'pubdate', 'published', 'updated', 'date'))
        results.append({'title': title, 'url': link, 'description': subtitle,
                        'image': extract_img(entry, description, feed_url),
                        'published': published, 'source': name, 'language': lang,
                        'topic': topic})
        if len(results) >= MAX_PER_SOURCE:
            break
    return results

def load_source(source: list[str]):
    req = urllib.request.Request(source[3], headers={'User-Agent': USER_AGENT, 'Accept': 'application/rss+xml, application/atom+xml, application/xml, text/xml, */*;q=0.5'})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SEC) as resp:
            payload = resp.read(2_500_001)
        if len(payload) > 2_500_000:
            return source[0], [], 'feed too large'
        return source[0], parse_feed(payload, source), ''
    except (urllib.error.URLError, TimeoutError, ET.ParseError, OSError, ValueError) as err:
        return source[0], [], type(err).__name__

def load_old():
    try:
        rows = json.loads(OUT.read_text('utf-8'))
        return [r for r in rows if isinstance(r, dict) and url_ok(str(r.get('url', '')))]
    except (OSError, ValueError, TypeError):
        return []

def main():
    sources = json.loads(SOURCES.read_text('utf-8'))
    old = load_old()
    data = {x['url']: x for x in old}
    okay, failed, new = 0, 0, 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        for name, items, error in pool.map(load_source, sources):
            if error:
                failed += 1
                continue
            okay += 1
            for item in items:
                if item['url'] not in data:
                    new += 1
                data[item['url']] = {**data.get(item['url'], {}), **item}
    records = sorted(data.values(), key=lambda x: (x.get('published') or '', x.get('title') or ''), reverse=True)[:MAX_ARTICLES]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(records, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    info = {'last_run': dt.datetime.now(dt.timezone.utc).isoformat().replace('+00:00','Z'),
            'sources_configured': len(sources), 'sources_readable': okay,
            'sources_failed': failed, 'articles_total': len(records), 'new_found': new}
    (OUT.parent/'status.json').write_text(json.dumps(info, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(info)
    if okay == 0 and not old:
        print('No feeds readable and no previous articles; checking source network connectivity', file=sys.stderr)
        # Do not fail an otherwise-valid deployment: workflow will retry on next run.

if __name__ == '__main__':
    main()
