/* SPDX-License-Identifier: MIT */
#include "emulator.h"
#include <mgba/core/core.h>
#include <mgba/core/log.h>
#include <mgba/gba/core.h>
#include <mgba/internal/gba/gba.h>
#include <mgba/internal/gba/savedata.h>
#include <mgba/internal/gba/renderers/video-software.h>
#include <mgba-util/vfs.h>
#include <mgba-util/audio-buffer.h>
#include <mgba-util/audio-resampler.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>

static void core_log(struct mLogger *logger,int category,enum mLogLevel level,const char *format,va_list args) {
    (void)logger;(void)category;
    if(level&(mLOG_FATAL|mLOG_ERROR|mLOG_WARN)){vfprintf(stderr,format,args);fputc('\n',stderr);}
}
static struct mLogger logger={.log=core_log,.filter=NULL};

struct Context {
    struct mCore *m;
    struct mAudioBuffer output;
    struct mAudioResampler resampler;
    uint16_t raster[240*160];
    uint32_t keys;
};
struct Snapshot {
    uint32_t magic, version, rom, system, size, samples, checksum, keys;
    uint64_t frames, pcm;
    double timestamp;
    int32_t cap_left,cap_right;
    struct GBAudioSquareChannel ch1,ch2;
    struct GBAudioWaveChannel ch3;
    struct GBAudioNoiseChannel ch4;
    /* Only the renderer's pointer-free value/cache tail is persisted. */
    uint8_t renderer[sizeof(struct GBAVideoSoftwareRenderer)-offsetof(struct GBAVideoSoftwareRenderer,dispcnt)];
    uint16_t raster[240*160];
    uint32_t wait[4],bus,last_jump,idle_loop,stall_mask;
    int32_t shifter_operand,shifter_carry;
    int32_t idle_step,idle_failures,cached_registers[16];
    uint8_t tainted_registers[16],halt_pending,early_exit;
};
static uint32_t snapshot_hash(const void *p,size_t n) {
    const uint8_t *b=p;uint32_t h=2166136261u;
    for(size_t i=0;i<n;i++) {
        unsigned v=(i>=offsetof(struct Snapshot,checksum)&&i<offsetof(struct Snapshot,checksum)+4)?0:b[i];
        h=(h^v)*16777619u;
    }
    return h;
}

static void picture(Engine *e) {
    struct Context *c=e->core;
    for(unsigned i=0;i<240*160;i++) {
        unsigned v=c->raster[i],r=(v>>11)&31,g=(v>>5)&63,b=v&31;
        e->pixels[i]=0xff000000u|((r*255/31)<<16)|((g*255/63)<<8)|(b*255/31);
    }
}
static void flush_audio(struct Context *c) {
    mAudioBufferClear(c->m->getAudioBuffer(c->m));
    mAudioBufferClear(&c->output);c->resampler.timestamp=0;
}
int em_open(Engine *e,const void *rom,size_t n,int system) {
    if(!e||!rom||n<192||n>32u*1024*1024||system!=EM_GBA)return 0;
    memset(e,0,sizeof(*e));struct Context *c=calloc(1,sizeof(*c));if(!c)return 0;
    mLogSetDefaultLogger(&logger);c->m=GBACoreCreate();
    if(!c->m||!c->m->init(c->m)){free(c);return 0;}
    e->core=c;e->system=system;e->rom_hash=em_hash(rom,n);
    mCoreInitConfig(c->m,NULL);
    c->m->opts.skipBios=true;c->m->opts.useBios=false;c->m->opts.volume=0x100;
    c->m->opts.audioBuffers=2048;c->m->opts.sampleRate=48000;
    mCoreConfigLoadDefaults(&c->m->config,&c->m->opts);
    c->m->loadConfig(c->m,&c->m->config);
    c->m->setVideoBuffer(c->m,c->raster,240);
    c->m->setAudioBufferSize(c->m,4096);
    struct VFile *vf=VFileMemChunk(rom,n);
    if(!vf||!c->m->isROM(vf)||!c->m->loadROM(c->m,vf)) {
        if(vf)vf->close(vf);em_close(e);return 0;
    }
    c->m->reset(c->m);
    mAudioBufferInit(&c->output,EM_AUDIO_FRAMES,2);
    mAudioResamplerInit(&c->resampler,mINTERPOLATOR_SINC);
    mAudioResamplerSetSource(&c->resampler,c->m->getAudioBuffer(c->m),c->m->audioSampleRate(c->m),true);
    mAudioResamplerSetDestination(&c->resampler,&c->output,48000);
    e->video_width=240;e->video_height=160;e->aspect_w=3;e->aspect_h=2;
    e->rate_num=16777216;e->rate_den=280896;
    return 1;
}
void em_close(Engine *e) {
    if(!e||!e->core)return;struct Context *c=e->core;
    mAudioResamplerDeinit(&c->resampler);mAudioBufferDeinit(&c->output);
    mCoreConfigDeinit(&c->m->config);c->m->deinit(c->m);free(c);e->core=NULL;
}
void em_frame(Engine *e) {
    struct Context *c=e->core;c->m->setKeys(c->m,c->keys);c->m->runFrame(c->m);
    mAudioResamplerProcess(&c->resampler);
    e->audio_frames=mAudioBufferRead(&c->output,e->audio,EM_AUDIO_FRAMES);
    picture(e);e->frames++;e->pcm_frames+=e->audio_frames;
}
void em_button(Engine *e,int player,int button,int down) {
    /* Common controls: U D L R, Z=Xbox X, X=Xbox A, C=Xbox B,
       Enter=Start, A=LB, S=Y, D=RB, right Shift=Select. */
    static const int bits[]={6,7,5,4,1,0,-1,3,9,-1,8,2};
    if(player||button<0||button>=12||bits[button]<0)return;
    struct Context *c=e->core;uint32_t mask=1u<<bits[button];
    if(down)c->keys|=mask;else c->keys&=~mask;
}
void em_reset(Engine *e) {
    struct Context *c=e->core;c->m->reset(c->m);flush_audio(c);c->keys=0;
}
void *em_sram(Engine *e,size_t *n) {
    struct Context *c=e->core;struct GBA *g=c->m->board;
    *n=GBASavedataSize(&g->memory.savedata);return g->memory.savedata.data;
}
int em_load_sram(Engine *e,const void *p,size_t n) {
    if(!e||!e->core||!p||!(n==512||n==8192||n==32768||n==65536||n==131072))return 0;
    struct Context *c=e->core;struct GBA *g=c->m->board;
    if(g->memory.savedata.type==GBA_SAVEDATA_AUTODETECT) {
        struct VFile *vf=VFileMemChunk(p,n);if(!vf)return 0;
        if(!c->m->loadSave(c->m,vf)){vf->close(vf);return 0;}return 1;
    }
    return c->m->savedataRestore(c->m,p,n,true);
}
void *em_state(Engine *e,size_t *n) {
    struct Context *c=e->core;struct mAudioBuffer *a=c->m->getAudioBuffer(c->m);
    size_t size=c->m->stateSize(c->m),samples=mAudioBufferAvailable(a);
    if(size>2u*1024*1024||samples>4096||mAudioBufferAvailable(&c->output))return NULL;
    *n=sizeof(struct Snapshot)+size+samples*4;struct Snapshot *s=calloc(1,*n);if(!s)return NULL;
    s->magic=0x52545350;s->version=1;s->rom=e->rom_hash;s->system=e->system;
    s->size=size;s->samples=samples;s->keys=c->keys;s->frames=e->frames;s->pcm=e->pcm_frames;s->timestamp=c->resampler.timestamp;
    struct GBAudio *psg=&((struct GBA*)c->m->board)->audio.psg;
    s->cap_left=psg->capLeft;s->cap_right=psg->capRight;
    s->ch1=psg->ch1;s->ch2=psg->ch2;s->ch3=psg->ch3;s->ch4=psg->ch4;
    memcpy(s->renderer,(uint8_t*)((struct GBA*)c->m->board)->video.renderer+offsetof(struct GBAVideoSoftwareRenderer,dispcnt),sizeof(s->renderer));
    memcpy(s->raster,c->raster,sizeof(s->raster));
    struct GBA *g=c->m->board;struct ARMCore *cpu=c->m->cpu;
    s->wait[0]=cpu->memory.activeSeqCycles32;s->wait[1]=cpu->memory.activeSeqCycles16;
    s->wait[2]=cpu->memory.activeNonseqCycles32;s->wait[3]=cpu->memory.activeNonseqCycles16;
    s->stall_mask=g->video.stallMask;s->bus=g->bus;s->last_jump=g->lastJump;s->idle_loop=g->idleLoop;
    s->shifter_operand=cpu->shifterOperand;s->shifter_carry=cpu->shifterCarryOut;
    s->idle_step=g->idleDetectionStep;s->idle_failures=g->idleDetectionFailures;
    memcpy(s->cached_registers,g->cachedRegisters,sizeof(s->cached_registers));
    memcpy(s->tainted_registers,g->taintedRegisters,sizeof(s->tainted_registers));
    s->halt_pending=g->haltPending;s->early_exit=g->earlyExit;
    uint8_t *data=(uint8_t*)(s+1);
    if(!c->m->saveState(c->m,data)){free(s);return NULL;}
    mAudioBufferDump(a,(int16_t*)(data+size),samples,0);
    s->checksum=snapshot_hash(s,*n);return s;
}
int em_restore(Engine *e,const void *p,size_t n) {
    if(!e||!e->core||!p||n<sizeof(struct Snapshot))return 0;
    struct Snapshot s;memcpy(&s,p,sizeof(s));struct Context *c=e->core;
    if(s.magic!=0x52545350||s.version!=1||s.rom!=e->rom_hash||s.system!=(unsigned)e->system||s.size!=c->m->stateSize(c->m)||s.samples>4096||s.keys>1023||!(s.timestamp>=0&&s.timestamp<4096))return 0;
    if(n!=sizeof(s)+s.size+(size_t)s.samples*4)return 0;
    const uint8_t *data=(const uint8_t*)p+sizeof(s);
    if(s.checksum!=snapshot_hash(p,n)||!c->m->loadState(c->m,data))return 0;
    struct GBAudio *psg=&((struct GBA*)c->m->board)->audio.psg;
    psg->capLeft=s.cap_left;psg->capRight=s.cap_right;
    psg->ch1=s.ch1;psg->ch2=s.ch2;psg->ch3=s.ch3;psg->ch4=s.ch4;
    memcpy((uint8_t*)((struct GBA*)c->m->board)->video.renderer+offsetof(struct GBAVideoSoftwareRenderer,dispcnt),s.renderer,sizeof(s.renderer));
    memcpy(c->raster,s.raster,sizeof(s.raster));picture(e);
    struct GBA *g=c->m->board;struct ARMCore *cpu=c->m->cpu;
    /* loadState interrupts the queue for re-entry from inside a callback.
       Our loads happen between runFrame calls, so publish that queue now. */
    if(!g->timing.root&&g->timing.reroot){g->timing.root=g->timing.reroot;g->timing.reroot=NULL;}
    cpu->memory.activeSeqCycles32=s.wait[0];cpu->memory.activeSeqCycles16=s.wait[1];
    cpu->memory.activeNonseqCycles32=s.wait[2];cpu->memory.activeNonseqCycles16=s.wait[3];
    g->video.stallMask=s.stall_mask;g->bus=s.bus;g->lastJump=s.last_jump;g->idleLoop=s.idle_loop;
    cpu->shifterOperand=s.shifter_operand;cpu->shifterCarryOut=s.shifter_carry;
    g->idleDetectionStep=s.idle_step;g->idleDetectionFailures=s.idle_failures;
    memcpy(g->cachedRegisters,s.cached_registers,sizeof(s.cached_registers));
    memcpy(g->taintedRegisters,s.tainted_registers,sizeof(s.tainted_registers));
    g->haltPending=s.halt_pending;g->earlyExit=s.early_exit;
    flush_audio(c);mAudioBufferWrite(c->m->getAudioBuffer(c->m),(const int16_t*)(data+s.size),s.samples);
    c->resampler.timestamp=s.timestamp;c->keys=s.keys;e->frames=s.frames;e->pcm_frames=s.pcm;e->audio_frames=0;
    return 1;
}
