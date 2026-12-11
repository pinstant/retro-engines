"""Complete offline engine source, without build output or private fixtures."""
from pathlib import Path
import subprocess
import zipfile
ROOT=Path(__file__).resolve().parents[1]
dest=ROOT/'source/engine-source.zip';dest.parent.mkdir(exist_ok=True)
paths=[]
for directory in ['src','vendor','pinstant-sdk','host','tools','licenses','config','engines','artwork','.forgejo']:
    paths.extend((ROOT/directory).rglob('*'))
# Game packages carry their own source and artwork. They are independent data
# packages, not inputs to compiling the engine, and would duplicate large covers.
paths += [ROOT/n for n in ['README.md','ARTWORK.md','THIRD_PARTY.md','LICENSE','SDK-PIN.json','SDK-REQUEST-RETRO.md','.gitignore','.gitattributes']]
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    count=0
    for p in sorted(set(paths)):
        rel=p.relative_to(ROOT)
        if not p.is_file() or any(s in ['build','dist','bin','.git','__pycache__'] for s in rel.parts):continue
        if p.suffix.lower() in ['.o','.obj','.elf','.exe','.a','.lib','.pyc','.tar.zst']:continue
        # Art for other packages (native games, Flash, Quake) is not engine source.
        if rel.as_posix().startswith(('artwork/games/','artwork/native/','artwork/systems/swf/')):continue
        z.write(p,rel.as_posix());count+=1
    # The commit this bundle was made from ('+dirty': tracked files differed).
    head=subprocess.run(['git','-C',str(ROOT),'rev-parse','HEAD'],capture_output=True,text=True).stdout.strip()
    dirty=subprocess.run(['git','-C',str(ROOT),'status','--porcelain','--untracked-files=no'],capture_output=True,text=True).stdout.strip()
    if head:z.writestr('SOURCE-COMMIT',head+('+dirty' if dirty else '')+'\n')
print(count,'source/asset files;',dest.stat().st_size,'bytes;',dest)
