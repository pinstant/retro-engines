"""Inspect actual archives: source, notices, media and unchanged author ROMs."""
from pathlib import Path
import argparse,hashlib,io,json,subprocess,tarfile,zipfile
try:
    import zstandard
except ImportError:
    zstandard=None
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--screenshots',action='store_true');args=parser.parse_args()
paths=sorted((ROOT/'engines').glob('*/pin.json'))+sorted((ROOT/'games').glob('*/pin.json'))
for path in paths:
    project=json.loads(path.read_text(encoding='utf-8'));manifest=project['manifest'];folder=path.parent
    archive=folder/'dist'/(manifest['id']+'-'+str(manifest['version'])+'.tar.zst')
    # Match the SDK's supported environments: Python zstandard OR the zstd CLI.
    raw=zstandard.ZstdDecompressor().decompress(archive.read_bytes(),max_output_size=512*1024*1024) if zstandard else subprocess.check_output(['zstd','-d','-c',str(archive)])
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:') as tar:
        members={m.name:tar.extractfile(m).read() for m in tar if m.isfile()}
    packed=json.loads(members['manifest.json'])
    assert packed['id']==manifest['id'] and packed['version']==manifest['version']
    names=[Path(p).name.lower() for p in project['build'].get('licenses',[])]
    assert len(names)==len(set(names)),(manifest['id'],'colliding licence filenames')
    for p in project['build'].get('licenses',[]):
        assert members['licenses/'+Path(p).name]==(folder/p).read_bytes(),(manifest['id'],p)
    for kind,rel in manifest['media'].items():
        assert members[rel]==(folder/rel).read_bytes(),(manifest['id'],kind)
    if manifest['type']=='engine':
        assert 'game.elf' in members
        with zipfile.ZipFile(io.BytesIO(members['source/engine-source.zip'])) as src:
            for rel in ['src/main.c','SDK-PIN.json','pinstant-sdk/include/pinstant/pin_abi.h']:
                assert src.read(rel)==(ROOT/rel).read_bytes(),(manifest['id'],'stale source',rel)
            for rel in project['build']['sources']:
                p=(folder/rel).resolve().relative_to(ROOT).as_posix()
                assert src.read(p)==(ROOT/p).read_bytes(),(manifest['id'],'source mismatch',p)
    else:
        content=manifest['content'][0];data=members[content]
        provenance=json.loads((folder/'PROVENANCE.json').read_text(encoding='utf-8'))
        assert hashlib.sha256(data).hexdigest()==provenance['rom_sha256'],manifest['id']
        assert data==(folder/content).read_bytes()
    if args.screenshots:
        shots=sorted((folder/'store/screenshots').glob('*.png'))
        assert 3<=len(shots)<=10,(manifest['id'],'needs 3–10 real screenshots')
        for shot in shots:
            with Image.open(shot) as im:assert im.size==(1920,1080),(manifest['id'],shot)
    print(manifest['id'],'archive/source/notice/media verified'+(' with screenshots' if args.screenshots else ''))
