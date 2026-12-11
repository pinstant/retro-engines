"""Build the exact GBA adapter/core for the host and run supplied ROM fixtures."""
from pathlib import Path
import concurrent.futures
import hashlib
import json
import os
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
out=ROOT/'build/host-gba';out.mkdir(parents=True,exist_ok=True)
config=json.loads((ROOT/'config/gba-build.json').read_text())
flags=['-DBUILD_STATIC','-O2','-flto=thin','-fwrapv','-Wno-unused-function','-Wno-unused-variable']
flags += ['-I'+str(ROOT/p) for p in config['include']]
flags += ['-D'+d for d in config['defines'] if d!='PINSTANT_NATIVE' and not d.startswith('EM_SYSTEM=')]
if sys.platform!='win32':flags += ['-DHAVE_LOCALTIME_R']
if sys.platform.startswith('linux'):
    flags += ['-D_GNU_SOURCE','-DHAVE_LOCALE','-DHAVE_USELOCALE','-DHAVE_STRTOF_L']
sources=config['sources']+['host/check.c']
def compile_one(source):
    obj=out/(source.replace('/','_')+'.o')
    signature=hashlib.sha256((' '.join(flags)+Path(source).read_text()).encode()).hexdigest()
    stamp=obj.with_suffix('.sha256')
    # Hash headers too so core/adapter changes never reuse stale objects.
    latest=max(p.stat().st_mtime for d in config['include'] for p in (ROOT/d).rglob('*.h'))
    if not obj.exists() or not stamp.exists() or stamp.read_text()!=signature or obj.stat().st_mtime<latest:
        p=subprocess.run(['clang',*flags,'-c',source,'-o',str(obj)],capture_output=True,text=True)
        if p.returncode:raise RuntimeError(source+'\n'+p.stdout+p.stderr)
        stamp.write_text(signature)
    return obj
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(compile_one,sources))
exe=out/('check.exe' if sys.platform=='win32' else 'check')
subprocess.run(['clang','-flto=thin','-fuse-ld=lld',*map(str,objects),'-o',str(exe),*(['-lm'] if sys.platform!='win32' else ['-lshlwapi'])],check=True)
for arg in sys.argv[1:]:
    subprocess.run([str(exe),'0',arg,str(out/(Path(arg).stem+'.ppm'))],check=True)
print('GBA host build and supplied fixture checks passed.')
