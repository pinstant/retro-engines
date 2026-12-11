"""Exercise the actual native controller function with four independent SDK slots."""
from pathlib import Path
import re, subprocess, sys

root = Path(__file__).resolve().parents[1]
source = (root / 'src/main.c').read_text()
body = source[source.index('static void controls(void)'):source.index('static void upload_video(void)')]
names = sorted(set(re.findall(r'PIN_(?:KEY|PAD)_[A-Z0-9_]+', body)) - {'PIN_PAD_SLOTS'})
prefix = '''#include <assert.h>
#include <stdio.h>
#include <string.h>
#define PIN_PAD_SLOTS 4
enum { %s };
static int emu, keys[256], pads[4][256], axes[4][256], guest[2][12];
static int pin_key_down(int k){return keys[k];}
static int pin_pad_down(int p,int b){return pads[p][b];}
static int pin_pad_axis(int p,int a){return axes[p][a];}
static void em_button(int *e,int p,int b,int v){(void)e;guest[p][b]=v;}
''' % ','.join(names)
tests = '''
static void clear(void){memset(keys,0,sizeof keys);memset(pads,0,sizeof pads);memset(axes,0,sizeof axes);}
int main(void){
 for(int p=0;p<4;p++){
  clear();pads[p][PIN_PAD_X]=1;controls();assert(guest[0][4]);assert(!guest[1][4]);
  clear();pads[p][PIN_PAD_A]=1;controls();assert(guest[0][5]);assert(!guest[1][5]);
  clear();axes[p][PIN_PAD_AXIS_LX]=20000;controls();assert(guest[0][3]);assert(!guest[0][2]);
  clear();axes[p][PIN_PAD_AXIS_LY]=-20000;controls();assert(guest[0][0]);assert(!guest[0][1]);
 }
 clear();keys[PIN_KEY_ENTER]=1;controls();assert(guest[0][7]);
 clear();pads[3][PIN_PAD_LEFT]=1;keys[PIN_KEY_RIGHT]=1;controls();assert(!guest[0][2]&&!guest[0][3]);
 clear();controls();for(int p=0;p<2;p++)for(int b=0;b<12;b++)assert(!guest[p][b]);
 puts("Controller routing: all four slots, keyboard, axes, conflicts and release passed");
}
'''
out = root / 'build/controls-check'
out.mkdir(parents=True, exist_ok=True)
c = out / 'check.c'
c.write_text(prefix + body + tests)
exe = out / ('check.exe' if sys.platform == 'win32' else 'check')
subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', str(c), '-o', str(exe)], check=True)
subprocess.run([str(exe)], check=True)
