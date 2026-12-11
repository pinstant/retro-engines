"""Validate every existing package's media plus console source integrity."""
from pathlib import Path
import hashlib
import json
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SIZES = {'icon': (512,512), 'card': (1280,720), 'cover': (600,900), 'hero': (1920,620)}


def check_media(folder, media):
    for kind, rel in media.items():
        if kind not in SIZES and kind != 'logo':
            continue
        im = Image.open(folder / rel)
        im.load()
        assert im.format == 'PNG', (folder, kind)
        if kind == 'logo':
            assert im.mode == 'RGBA' and im.width <= 1280 and im.height <= 400, (folder, kind)
            assert im.getchannel('A').getbbox() == (0,0,im.width,im.height), (folder, 'trim logo')
        else:
            assert im.mode == 'RGB' and im.size == SIZES[kind], (folder, kind)


def main():
    for source in sorted((ROOT / 'artwork/systems').glob('*/source.json')):
        record = json.loads(source.read_text(encoding='utf-8'))
        for name, expected in record['sha256'].items():
            assert hashlib.sha256((source.parent/name).read_bytes()).hexdigest() == expected, source
        print(source.parent.name, 'source hashes match')
        if record.get('role') == 'game-packaging':
            # Platform identity retained for game templates; no engine release
            # is implied by a packaging-only artwork update.
            continue
        system = source.parent.name
        folder = ROOT / 'engines' / system
        media = {kind: 'media/'+kind+'.png' for kind in [*SIZES, 'logo']}
        check_media(folder, media)
        original = Image.open(source.parent/'original.png').convert('RGBA')
        original = original.crop(original.getchannel('A').getbbox())
        original.thumbnail((1280,400), Image.Resampling.LANCZOS)
        original = original.crop(original.getchannel('A').getbbox())
        packaged = Image.open(folder/'media/logo.png')
        assert original.size == packaged.size and original.tobytes() == packaged.tobytes(), (system, 'original mark differs')
        assert (folder/'media/logo.png').read_bytes() == (folder/'media/systems'/system/'logo.png').read_bytes()
        print(system, 'engine artwork and original mark validated')
    paths = sorted((ROOT/'engines').glob('*/pin.json')) + sorted((ROOT/'games').glob('*/pin.json'))
    for path in paths:
        manifest = json.loads(path.read_text(encoding='utf-8'))['manifest']
        check_media(path.parent, manifest['media'])
        for provided in manifest.get('provides', []):
            if 'system' in provided:
                media = provided['system']['media']
                check_media(path.parent, media)
                assert (path.parent/media['logo']).read_bytes() == (path.parent/manifest['media']['logo']).read_bytes()
        print(manifest['id'], 'media validated')


if __name__ == '__main__':
    main()
