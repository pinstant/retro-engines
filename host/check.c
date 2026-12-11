/* SPDX-License-Identifier: MIT */
#include "emulator.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#ifdef __linux__
#include <signal.h>
#include <execinfo.h>
#include <unistd.h>
static void crash_trace(int signo){void *frames[40];int n=backtrace(frames,40);backtrace_symbols_fd(frames,n,2);_exit(128+signo);}
#endif
static Engine e;
static int failures,checks;
#define CHECK(x) do{checks++;if(!(x)){fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x);failures++;}}while(0)
static uint32_t video(void){return em_hash(e.pixels,(size_t)e.video_width*e.video_height*4);}
int main(int argc,char **argv){
    setvbuf(stdout,NULL,_IONBF,0);
#ifdef __linux__
    signal(SIGSEGV,crash_trace);signal(SIGABRT,crash_trace);
#endif
    if(argc<3){fprintf(stderr,"usage: check SYSTEM ROM [output.ppm]\n");return 2;}
    FILE *f=fopen(argv[2],"rb");if(!f)return 2;fseek(f,0,SEEK_END);size_t n=ftell(f);rewind(f);
    void *rom=malloc(n);if(!rom||fread(rom,1,n,f)!=n)return 2;fclose(f);
    CHECK(!em_open(&e,rom,16,atoi(argv[1])));
    puts("Opening ROM...");CHECK(em_open(&e,rom,n,atoi(argv[1])));free(rom);if(!e.core)return 1;
    puts("Running 900 frames...");
    CHECK(e.video_width&&e.video_width<=EM_WIDTH&&e.video_height&&e.video_height<=EM_HEIGHT);
    uint64_t samples=0;unsigned peak=0;clock_t start=clock();
    const int frames=900;
    for(int frame=0;frame<frames;frame++){
        if(frame==480)em_button(&e,0,7,1);if(frame==482)em_button(&e,0,7,0);
        if(frame==500)em_button(&e,0,4,1);if(frame==502)em_button(&e,0,4,0);
        em_frame(&e);samples+=e.audio_frames;
        for(unsigned i=0;i<e.audio_frames*2;i++){int s=e.audio[i];if(s<0)s=-s;if((unsigned)s>peak)peak=s;}
    }
    printf("%ux%u: %d frames, %llu PCM, peak %u, avg %.3f ms/frame\n",e.video_width,e.video_height,frames,(unsigned long long)samples,peak,1000.0*(clock()-start)/CLOCKS_PER_SEC/frames);
    uint64_t expected=(uint64_t)frames*48000*e.rate_den/e.rate_num;
    CHECK(samples>expected*95/100&&samples<expected*105/100);CHECK(video()!=0);
    if(strstr(argv[2],"probe"))CHECK(peak>100);
    size_t size=0;void *state=em_state(&e,&size);
#if EM_MANUAL_STATES
    CHECK(state&&size>1000&&size<9*1024*1024);
    if(!state){em_close(&e);return 1;}
    uint32_t vh[45],ah[45];unsigned count[45];
    for(int i=0;i<45;i++){
        em_button(&e,0,3,i<20);em_frame(&e);vh[i]=video();count[i]=e.audio_frames;ah[i]=em_hash(e.audio,e.audio_frames*4);
    }
    CHECK(em_restore(&e,state,size));
    size_t round_size=0;unsigned char *round=em_state(&e,&round_size);
    CHECK(round&&round_size==size&&memcmp(round,state,size)==0);free(round);
    for(int i=0;i<45;i++){
        em_button(&e,0,3,i<20);em_frame(&e);
        CHECK(video()==vh[i]);CHECK(e.audio_frames==count[i]);CHECK(em_hash(e.audio,e.audio_frames*4)==ah[i]);
    }
    CHECK(!em_restore(&e,state,size-1));((unsigned char*)state)[size-1]^=1;CHECK(!em_restore(&e,state,size));((unsigned char*)state)[size-1]^=1;
    uint32_t hash=e.rom_hash;e.rom_hash^=1;CHECK(!em_restore(&e,state,size));e.rom_hash=hash;
#else
    CHECK(!state&&size==0);CHECK(!em_restore(&e,"bad",3));
    puts("Manual states deliberately unavailable for this core version.");
#endif
    size_t ram_size=0;void *ram=em_sram(&e,&ram_size);
    if(ram&&ram_size){
        void *copy=malloc(ram_size);memcpy(copy,ram,ram_size);((unsigned char*)copy)[0]^=0x5a;
        CHECK(em_load_sram(&e,copy,ram_size));ram=em_sram(&e,&ram_size);CHECK(memcmp(ram,copy,ram_size)==0);
        em_reset(&e);ram=em_sram(&e,&ram_size);CHECK(memcmp(ram,copy,ram_size)==0);free(copy);
    }
    CHECK(!em_load_sram(&e,"bad",3));
    if(argc>3){f=fopen(argv[3],"wb");fprintf(f,"P6\n%u %u\n255\n",e.video_width,e.video_height);
        for(unsigned i=0;i<e.video_width*e.video_height;i++){uint32_t p=e.pixels[i];fputc(p>>16,f);fputc(p>>8,f);fputc(p,f);}fclose(f);}
    printf("State %zu bytes; %d checks, %d failures\n",size,checks,failures);free(state);em_close(&e);return failures?1:0;
}
