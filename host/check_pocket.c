/* SPDX-License-Identifier: MIT
 * End-to-end play-through of the compiled NGPC ROM through the actual core.
 * Runtime symbols come from the linker map, not assumptions about C layout.
 */
#include "emulator.h"
#include "libretro.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static Engine e;static unsigned failures,checks,peak;
#define CHECK(x) do{checks++;if(!(x)){fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);failures++;}}while(0)
static unsigned symbol(const char *key){
 FILE *f=fopen("games/ngpc-pocket-match/build/ngpcraft/main.map","r");if(!f)exit(2);
 char line[256],name[128];unsigned address;
 while(fgets(line,sizeof(line),f))if(sscanf(line," %127s 0x%x",name,&address)==2&&!strcmp(name,key)){fclose(f);return address-0x4000;}
 fclose(f);exit(2);
}
static void run(unsigned n){while(n--){em_frame(&e);for(unsigned i=0;i<e.audio_frames*2;i++){int v=e.audio[i];if(v<0)v=-v;if((unsigned)v>peak)peak=v;}}}
static void tap(int button){em_button(&e,0,button,1);run(2);em_button(&e,0,button,0);run(2);}
static unsigned char *ram;
static unsigned select_at;
static void select_card(unsigned target){
 unsigned guard=0;
 while(ram[select_at]!=target&&guard++<12){unsigned at=ram[select_at];
  if(at/4<target/4)tap(1);else if(at/4>target/4)tap(0);else if(at%4<target%4)tap(3);else tap(2);
 }
 CHECK(ram[select_at]==target);
}
int main(int argc,char **argv){
 if(argc<3)return 2;FILE *f=fopen(argv[2],"rb");if(!f)return 2;fseek(f,0,SEEK_END);size_t size=ftell(f);rewind(f);void *rom=malloc(size);if(fread(rom,1,size,f)!=size)return 2;fclose(f);
 CHECK(em_open(&e,rom,size,EM_NGPC));free(rom);if(!e.core)return 1;run(120);
 ram=retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM);CHECK(ram!=NULL);if(!ram)return 1;
 unsigned cards=symbol("_cards"),pairs=symbol("_pairs"),first=symbol("_first"),second=symbol("_second"),matched=symbol("_matched");select_at=symbol("_selected");
 unsigned pos[8][2],counts[8]={0};
 for(unsigned i=0;i<16;i++){unsigned v=ram[cards+i];CHECK(v<8);if(v>=8)return 1;CHECK(counts[v]<2);if(counts[v]<2)pos[v][counts[v]++]=i;}
 for(unsigned i=0;i<8;i++)CHECK(counts[i]==2);
 unsigned wrong=1;while(wrong<16&&ram[cards+wrong]==ram[cards])wrong++;
 select_card(0);tap(4);select_card(wrong);tap(4);CHECK(ram[first]!=255&&ram[second]!=255);run(50);CHECK(ram[first]==255&&ram[second]==255);
 for(unsigned v=0;v<8;v++){select_card(pos[v][0]);tap(4);select_card(pos[v][1]);tap(4);CHECK(ram[pairs]==v+1);}
 for(unsigned i=0;i<16;i++)CHECK(ram[matched+i]==1);
 CHECK(peak>100);CHECK(ram[pairs]==8);
 if(argc>3){f=fopen(argv[3],"wb");fprintf(f,"P6\n%u %u\n255\n",e.video_width,e.video_height);for(unsigned i=0;i<e.video_width*e.video_height;i++){uint32_t p=e.pixels[i];fputc(p>>16,f);fputc(p>>8,f);fputc(p,f);}fclose(f);}
 tap(5);CHECK(ram[pairs]==0);CHECK(ram[first]==255);for(unsigned i=0;i<16;i++)CHECK(ram[matched+i]==0);
 printf("Pocket Match: complete game, mismatch timer, reset and sound; %u checks, %u failures, PCM peak %u\n",checks,failures,peak);
 em_close(&e);return failures?1:0;
}
