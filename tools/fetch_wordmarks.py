"""Retain sourced console marks and their provenance; never redraw their lettering."""
from pathlib import Path
import hashlib
import html
import json
import os
import re
import shutil
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
MARKS = {
    'gba': ('Game_Boy_Advance_logo.svg', 'Nintendo; vector conversion Nuno Nogueira'),
    'pce': ('PC_engine_logo_red.svg', 'NEC'),
    'sg1000': ('SG-1000_Logo.svg', 'Sega; vector Abani79'),
    'ngpc': ('Neo_Geo_Pocket_Color_logo.svg', 'SNK; vector Namcokid47'),
}


def download(url):
    req = urllib.request.Request(url, headers={
        'User-Agent': 'PinstantArtwork/1.0 (noncommercial console catalogue; source attribution retained)'
    })
    for attempt in range(4):
        try:
            return urllib.request.urlopen(req, timeout=45).read()
        except urllib.error.HTTPError as error:
            if error.code != 429 or attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))


def main():
    for system, (filename, author) in MARKS.items():
        folder = ROOT / 'artwork' / 'systems' / system
        folder.mkdir(parents=True, exist_ok=True)
        if (folder / 'source.json').is_file():
            print(system, 'retained source already available')
            continue
        page = 'https://commons.wikimedia.org/wiki/File:' + filename
        body = download(page).decode('utf-8')
        original = html.unescape(re.search(r'class="fullImageLink"[^>]*>\s*<a href="([^"]+)"', body)[1])
        # Keep the original vector and Commons' 1280px raster, rather than
        # depending on an external SVG renderer for normal offline builds.
        thumbnails = re.findall(r'href="([^"]+1280px-[^"]+)"', body)
        raster = next(html.unescape(u) for u in thumbnails if '.png' in u)
        (folder / 'original.svg').write_bytes(download(original))
        (folder / 'original.png').write_bytes(download(raster))
        (folder / 'source-page.html').write_text(body, encoding='utf-8')
        record = {'source': page, 'original_url': original, 'raster_url': raster,
                  'credit': author, 'copyright_status_as_listed': 'PD-textlogo',
                  'purpose': 'Identify the emulated system; no manufacturer endorsement implied',
                  'retrieved': '2026-12-07', 'sha256': {}}
        for name in ['original.svg', 'original.png', 'source-page.html']:
            record['sha256'][name] = hashlib.sha256((folder / name).read_bytes()).hexdigest()
        (folder / 'source.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
        print(system, 'original wordmark retained')
    folder = ROOT / 'artwork/systems/lynx'
    folder.mkdir(parents=True, exist_ok=True)
    # The supplied Lynx wordmark: set LYNX_WORDMARK to its path (default: the retained copy).
    source = Path(os.environ.get('LYNX_WORDMARK') or folder / 'original.png')
    if source.resolve() != (folder / 'original.png').resolve():
        shutil.copyfile(source, folder / 'original.png')
    record = {'source': 'lynx.png (supplied by the project owner)', 'credit': 'Atari; wordmark supplied by the project owner',
              'purpose': 'Identify the emulated system; no manufacturer endorsement implied',
              'retrieved': '2026-12-07',
              'sha256': {'original.png': hashlib.sha256(source.read_bytes()).hexdigest()}}
    (folder / 'source.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    print('lynx user-supplied wordmark retained')


if __name__ == '__main__':
    main()
