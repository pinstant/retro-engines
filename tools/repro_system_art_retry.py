"""Fault-inject an image-read failure into the unmodified SDK system-art function."""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sdk = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else root / 'pinstant-sdk'
source = (sdk / 'runtime/libpinshell/shell_core.c').read_text()
start = source.index('struct pin_image pin_shell_system_art(')
end = source.index('\nint pin_shell_app_tags', start)
function = source[start:end]
prefix = r'''
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#define PINSYS_SYS_ART 4
#define PSA_ROOT_CARD 0
struct pin_image { uint32_t *pixels; int w,h; };
typedef struct {
 struct { struct { char media[4][160]; } system; } f;
 uint32_t *art[4]; int art_w[4],art_h[4]; unsigned char art_tried[4];
} sys_t;
static sys_t syss[1]; static int n_syss=1, reads;
static void systems_ensure(void) {}
static void *psa_read(int root,const char *path,size_t *len) {
 (void)root; (void)path; reads++;
 if(reads==1) return 0;
 *len=1; return malloc(1);
}
static uint32_t *ps_decode_image(const void *raw,size_t len,int *w,int *h) {
 (void)raw; (void)len; *w=*h=1; return calloc(1,4);
}
'''
main = r'''
int main(void) {
 snprintf(syss[0].f.system.media[2],160,"pinstant/games/engine/media/logo.png");
 struct pin_image first=pin_shell_system_art(0,2);
 struct pin_image second=pin_shell_system_art(0,2);
 printf("first pixels=%d; second pixels=%d; file-read attempts=%d\n",
        first.pixels!=0,second.pixels!=0,reads);
 if(!second.pixels && reads==1) {
  puts("REPRODUCED: one transient read failure permanently hides the system logo until cache rebuild");
 } else {
  puts("Failure latch not reproduced; inspect retry policy and the supplied SDK revision.");
 }
 free(second.pixels);
 return 0;
}
'''
out = root / 'build/system-art-retry'
out.mkdir(parents=True, exist_ok=True)
c = out / 'repro.c'
c.write_text(prefix + function + main)
exe = out / ('repro.exe' if sys.platform == 'win32' else 'repro')
subprocess.run(['clang', '-D_CRT_SECURE_NO_WARNINGS', str(c), '-o', str(exe)], check=True)
subprocess.run([str(exe)], check=True)
