"""Build a selected pinned core and adapter, then verify supplied homebrew fixtures."""
from pathlib import Path
import argparse,concurrent.futures,hashlib,json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT)
parser=argparse.ArgumentParser();parser.add_argument('system');parser.add_argument('rom',nargs='*');parser.add_argument('--harness',default='host/check.c');args=parser.parse_args()
slug=args.system;config=json.loads((ROOT/'config'/f'{slug}-build.json').read_text())
out=ROOT/'build'/('host-'+slug);out.mkdir(parents=True,exist_ok=True)
flags=['-O2','-g','-fno-omit-frame-pointer','-fwrapv','-fno-strict-aliasing','-DBUILD_STATIC','-DSTATIC_LINKING','-Wno-deprecated-declarations']
sanitize=['-fsanitize=address','-g','-fno-omit-frame-pointer'] if os.environ.get('RETRO_SANITIZE') else []
flags+=sanitize
flags+=['-I'+str(ROOT/p) for p in config['include']]
flags+=['-D'+s for s in config['defines']]
if sys.platform.startswith('linux'):flags+=['-D_GNU_SOURCE']
headers=[p for d in config['include'] for p in (ROOT/d).rglob('*.h')]
latest=max(p.stat().st_mtime for p in headers)
def compile_one(source):
 obj=out/(source.replace('/','_')+'.o');stamp=obj.with_suffix('.sha256')
 signature=hashlib.sha256((' '.join(flags)).encode()+Path(source).read_bytes()).hexdigest()
 if not obj.exists() or not stamp.exists() or stamp.read_text()!=signature or obj.stat().st_mtime<latest:
  cpp=source.endswith('.cpp');compiler='clang++' if cpp else 'clang'
  extra=['-std=c++11','-fno-exceptions','-fno-rtti'] if cpp else ['-std=gnu11']
  p=subprocess.run([compiler,*flags,*extra,'-c',source,'-o',str(obj)],capture_output=True,text=True)
  if p.returncode:raise RuntimeError(source+'\n'+p.stdout+p.stderr)
  stamp.write_text(signature)
 return obj
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 objects=list(pool.map(compile_one,config['sources']+[args.harness]))
exe=out/(Path(args.harness).stem+('.exe' if sys.platform=='win32' else ''))
compiler='clang++' if any(p.endswith('.cpp') for p in config['sources']) else 'clang'
subprocess.run([compiler,*sanitize,*map(str,objects),'-fuse-ld=lld','-o',str(exe),*(['-lm','-rdynamic'] if sys.platform.startswith('linux') else [])],check=True)
for rom in args.rom:
 subprocess.run([str(exe),str(config['system']),rom,str(out/(Path(rom).stem+'.ppm'))],check=True)
print(slug,'host build and supplied fixture checks passed')
