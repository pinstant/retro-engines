"""Build local-only GBA diagnostic packages; never publishes to a store.

Upstream ROMs stay unchanged. Captures come from the exact existing GBA adapter
via host/check_gba.py; the established GBA box family supplies the layout.
"""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from PIL import Image, ImageDraw
import homebrew_art

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'local-tests/gba'
CACHE = ROOT / 'build/gba-library'


def prepare():
    CACHE.mkdir(parents=True, exist_ok=True)
    entries = json.loads((BASE / 'catalog.json').read_text())
    sources = {}
    for e in entries:
        key = (e['repo'], e['commit'])
        if key not in sources:
            url = 'https://codeload.github.com/' + e['repo'] + '/zip/' + e['commit']
            archive = CACHE / (e['repo'].replace('/', '-') + '.zip')
            if not archive.exists():
                archive.write_bytes(urllib.request.urlopen(url, timeout=60).read())
            z = zipfile.ZipFile(archive)
            z.extractall(CACHE / 'upstream')
            sources[key] = (archive, CACHE / 'upstream' / (e['repo'].split('/')[1] + '-' + e['commit']))
        original_archive, source = sources[key]
        archive = CACHE / (e['repo'].replace('/', '-') + '-source-only.zip')
        if not archive.exists():
            with zipfile.ZipFile(original_archive) as original, zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as trimmed:
                for member in original.infolist():
                    name = Path(member.filename)
                    if name.suffix in ('.gba', '.elf', '.o') or name.stem == 'expected':
                        continue
                    trimmed.writestr(member, original.read(member))
        rom = source / e['path']
        assert hashlib.sha256(rom.read_bytes()).hexdigest() == e['sha256'], e['slug']
        dest = BASE / e['slug']
        for folder in ('content', 'source', 'licenses', 'artwork'):
            (dest / folder).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(rom, dest / 'content/game.gba')
        shutil.copyfile(archive, dest / 'source/upstream-source.zip')
        shutil.copyfile(source / 'LICENSE', dest / 'licenses/upstream.txt')
        capture = CACHE / (e['slug'] + '.ppm')
        if not capture.exists():
            subprocess.run([str(ROOT / 'build/host-gba/check.exe'), '0', str(rom), str(capture)], check=True)
        Image.open(capture).save(dest / 'artwork/diagnostic-frame.png')
        # Diagnostic names are typeset labels, not invented author wordmarks.
        # The console wordmark remains the supplied original GBA artwork.
        mark = Image.new('RGBA', (1100, 180))
        d = ImageDraw.Draw(mark)
        size = 72
        while d.textbbox((0, 0), e['title'], font=homebrew_art.font(size))[2] > 1060:
            size -= 1
        d.text((15, 35), e['title'], font=homebrew_art.font(size), fill='#252139')
        mark.save(dest / 'artwork/diagnostic-label.png')
        spec = dict(system='gba', art='artwork/diagnostic-frame.png', wordmark='artwork/diagnostic-label.png',
                    author=e['author'], label='LOCAL DIAGNOSTIC / NOT A GAME', fill=False)
        (dest / 'artwork/layout.json').write_text(json.dumps(spec, indent=2) + '\n')
        homebrew_art.render(dest, spec)
        provenance = dict(e, source_archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                          source_snapshot_note='Original source files; prebuilt binaries and expected-result screenshots omitted',
                          purpose='Local display/navigation fixture; not for store publication',
                          image_source='Actual ROM framebuffer after 900 frames in existing GBA adapter',
                          label_source='Typeset diagnostic name; not an official wordmark')
        (dest / 'PROVENANCE.json').write_text(json.dumps(provenance, indent=2) + '\n')
        (dest / 'CREDITS.txt').write_text(e['title'] + '\n' + e['author'] + '\n' + e['license'] + '\n' +
            'https://github.com/' + e['repo'] + '/tree/' + e['commit'] + '\nLocal diagnostic fixture; not a complete game.\n')
        manifest = dict(id='org.pinstant.gba.localtest.' + e['slug'], title=e['title'] + ' [Test]',
                        version=1, version_name='local-display-test', creator=dict(id='madninja', name='mad ninja'),
                        category='Diagnostic', age_rating=dict(system='PEGI', value=3), license=e['license'],
                        description='Local GBA hardware diagnostic for library display and navigation testing. Not a complete game. '
                                    'Original author: ' + e['author'] + '. F6 resets; Home opens the system menu.',
                        type='game', requires=dict(format='gba', format_api=1), content=['content/game.gba'],
                        tags=['homebrew', 'diagnostic', 'local-test'],
                        links=[dict(type='source', url='https://github.com/' + e['repo'] + '/tree/' + e['commit'])],
                        media={k:'media/' + k + '.png' for k in ('icon','hero','logo','card','cover')})
        project = dict(sdk_min='1.0.0-rc12', manifest=manifest,
                       build=dict(data=[dict(**{'from':f}, to=f) for f in ('content','source','artwork','PROVENANCE.json','CREDITS.txt')],
                                  licenses=['licenses/upstream.txt','../../../licenses/ARTWORK.txt']))
        (dest / 'pin.json').write_text(json.dumps(project, indent=2) + '\n')
        subprocess.run([sys.executable, str(ROOT / 'pinstant-sdk/tools/pin.py'), 'package', str(dest)], check=True)
    print(f'{len(entries)} distinct local-only packages prepared')


if __name__ == '__main__':
    prepare()
