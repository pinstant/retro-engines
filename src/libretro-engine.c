/* SPDX-License-Identifier: MIT
 * Statically linked libretro host. No loader, browser, JIT or OS backend.
 */
#include "emulator.h"
#include "libretro.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <stdarg.h>
#ifndef EM_SYSTEM
#define EM_SYSTEM EM_SG1000
#endif
struct Option { const char *key; char value[192]; };
struct Context {
    void *rom;size_t rom_size;
    void *battery;
    struct retro_game_info_ext info;
    unsigned format,rotation,source_rate,phase;
    int16_t previous[2];uint16_t buttons[2];
    struct Option options[128];unsigned option_count;
};
static Engine *active;
static void log_core(enum retro_log_level level,const char *fmt,...){
    if(level<RETRO_LOG_WARN
#ifndef PINSTANT_NATIVE
       && !getenv("PINSTANT_CORE_VERBOSE")
#endif
    )return;va_list ap;va_start(ap,fmt);vfprintf(stderr,fmt,ap);va_end(ap);
}
static void option_add(const char *key,const char *value){
    struct Context *c=active->core;if(!key||!value||c->option_count==128)return;
    struct Option *o=&c->options[c->option_count++];o->key=key;
    unsigned n=0;while(value[n]&&value[n]!='|'&&n+1<sizeof(o->value)){o->value[n]=value[n];n++;}o->value[n]=0;
}
static void timing(const struct retro_system_av_info *av){
    if(!active||!active->core)return;struct Context *c=active->core;
    if(av->timing.fps>20&&av->timing.fps<130){active->rate_num=(unsigned)(av->timing.fps*1000000+.5);active->rate_den=1000000;}
    if(av->timing.sample_rate>=8000&&av->timing.sample_rate<=192000)c->source_rate=(unsigned)(av->timing.sample_rate+.5);
}
static bool environment(unsigned command,void *data){
    struct Context *c=active?active->core:NULL;
    switch(command){
    case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT:
        if(*(enum retro_pixel_format*)data>RETRO_PIXEL_FORMAT_RGB565)return false;
        if(c)c->format=*(enum retro_pixel_format*)data;return true;
    case RETRO_ENVIRONMENT_GET_CAN_DUPE:*(bool*)data=true;return true;
    case RETRO_ENVIRONMENT_GET_LOG_INTERFACE:((struct retro_log_callback*)data)->log=log_core;return true;
    case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION:*(unsigned*)data=0;return true;
    case RETRO_ENVIRONMENT_GET_LANGUAGE:*(unsigned*)data=RETRO_LANGUAGE_ENGLISH;return true;
    case RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE:*(bool*)data=false;return true;
    case RETRO_ENVIRONMENT_SET_VARIABLES:{
        if(!c)return false;c->option_count=0;const struct retro_variable *v=data;
        for(;v->key;v++){const char *p=v->value?strchr(v->value,';'):NULL;if(p){p++;while(*p==' ')p++;option_add(v->key,p);}}
        return true;
    }
    case RETRO_ENVIRONMENT_GET_VARIABLE:{
        if(!c)return false;struct retro_variable *v=data;
        for(unsigned i=0;i<c->option_count;i++)if(!strcmp(v->key,c->options[i].key)){v->value=c->options[i].value;return true;}
        v->value=NULL;return false;
    }
    case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
#ifdef PINSTANT_NATIVE
        *(const char**)data="save:";
#else
        *(const char**)data=getenv("PINSTANT_SAVE_DIRECTORY");
        if(!*(const char**)data)*(const char**)data="build/host-saves";
#endif
        return true;
    case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:*(const char**)data=NULL;return false;
    case RETRO_ENVIRONMENT_GET_GAME_INFO_EXT:if(!c)return false;*(const struct retro_game_info_ext**)data=&c->info;return true;
    case RETRO_ENVIRONMENT_SET_ROTATION:if(c)c->rotation=*(unsigned*)data&3;return true;
    case RETRO_ENVIRONMENT_SET_SYSTEM_AV_INFO:timing(data);return true;
    case RETRO_ENVIRONMENT_SET_GEOMETRY:return true;
    case RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS:
    case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO:
    case RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME:
    case RETRO_ENVIRONMENT_SET_PERFORMANCE_LEVEL:
    case RETRO_ENVIRONMENT_SET_MESSAGE:
    case RETRO_ENVIRONMENT_SET_MEMORY_MAPS:return true;
    default:return false;
    }
}
static void video(const void *pixels,unsigned width,unsigned height,size_t pitch){
    if(!active||!pixels||!width||!height||width>EM_WIDTH||height>EM_HEIGHT)return;
    struct Context *c=active->core;unsigned rw=(c->rotation&1)?height:width,rh=(c->rotation&1)?width:height;
    if(rw>EM_WIDTH||rh>EM_HEIGHT)return;
    for(unsigned y=0;y<height;y++)for(unsigned x=0;x<width;x++){
        const unsigned char *row=(const unsigned char*)pixels+y*pitch;uint32_t rgb;
        if(c->format==RETRO_PIXEL_FORMAT_XRGB8888){memcpy(&rgb,row+x*4,4);rgb|=0xff000000u;}
        else{
            uint16_t p;memcpy(&p,row+x*2,2);unsigned r,g,b;
            if(c->format==RETRO_PIXEL_FORMAT_RGB565){r=(p>>11)&31;g=(p>>5)&63;b=p&31;g=g*255/63;}
            else{r=(p>>10)&31;g=(p>>5)&31;b=p&31;g=g*255/31;}
            rgb=0xff000000u|((r*255/31)<<16)|(g<<8)|(b*255/31);
        }
        unsigned dx=x,dy=y;
        if(c->rotation==1){dx=y;dy=width-1-x;}
        if(c->rotation==2){dx=width-1-x;dy=height-1-y;}
        if(c->rotation==3){dx=height-1-y;dy=x;}
        active->pixels[dy*rw+dx]=rgb;
    }
    active->video_width=rw;active->video_height=rh;
    if(active->system==EM_LYNX||active->system==EM_NGPC){active->aspect_w=rw;active->aspect_h=rh;}
}
static void emit(int16_t left,int16_t right){
    if(active->audio_frames>=EM_AUDIO_FRAMES)return;
    unsigned n=active->audio_frames++*2;active->audio[n]=left;active->audio[n+1]=right;
}
static size_t audio_batch(const int16_t *data,size_t frames){
    if(!active||!data)return 0;struct Context *c=active->core;
    for(size_t i=0;i<frames;i++){
        int l=data[i*2],r=data[i*2+1];
        if(c->source_rate==48000)emit(l,r);
        else{
            while(c->phase<48000){
                int32_t left=c->previous[0]+(int32_t)((int64_t)(l-c->previous[0])*c->phase/48000);
                int32_t right=c->previous[1]+(int32_t)((int64_t)(r-c->previous[1])*c->phase/48000);
                emit(left,right);c->phase+=c->source_rate;
            }
            c->phase-=48000;
        }
        c->previous[0]=l;c->previous[1]=r;
    }
    return frames;
}
static void audio_sample(int16_t l,int16_t r){int16_t a[2]={l,r};audio_batch(a,1);}
static void poll(void){}
static int16_t input(unsigned port,unsigned device,unsigned index,unsigned id){
    (void)index;if(!active||port>=2||device!=RETRO_DEVICE_JOYPAD||id>15)return 0;
    return (((struct Context*)active->core)->buttons[port]>>id)&1;
}
int em_open(Engine *e,const void *rom,size_t n,int system){
    size_t limit=system==EM_PCE?4u*1024*1024:system==EM_NGPC?4u*1024*1024:1024u*1024;
    if(!e||!rom||n<64||n>limit||system!=EM_SYSTEM||active)return 0;
    memset(e,0,sizeof(*e));struct Context *c=calloc(1,sizeof(*c));if(!c)return 0;
    c->rom=malloc(n);if(!c->rom){free(c);return 0;}memcpy(c->rom,rom,n);c->rom_size=n;c->source_rate=48000;
    e->core=c;e->system=system;e->rom_hash=em_hash(rom,n);e->rate_num=60;e->rate_den=1;e->aspect_w=4;e->aspect_h=3;
    active=e;c->info.data=c->rom;c->info.size=n;c->info.persistent_data=true;c->info.name="cartridge";
    c->info.full_path=system==EM_LYNX?"cartridge.lnx":system==EM_NGPC?"cartridge.ngc":system==EM_SG1000?"cartridge.sg":"cartridge.pce";
    c->info.ext=system==EM_LYNX?"lnx":system==EM_NGPC?"ngc":system==EM_SG1000?"sg":"pce";
    retro_set_environment(environment);retro_set_video_refresh(video);retro_set_audio_sample(audio_sample);retro_set_audio_sample_batch(audio_batch);
    retro_set_input_poll(poll);retro_set_input_state(input);retro_init();
    struct retro_game_info info={c->info.full_path,c->rom,n,NULL};
    if(!retro_load_game(&info)){retro_deinit();free(c->rom);free(c);e->core=NULL;active=NULL;return 0;}
    struct retro_system_av_info av;memset(&av,0,sizeof(av));retro_get_system_av_info(&av);timing(&av);
    e->video_width=av.geometry.base_width;e->video_height=av.geometry.base_height;
    if(!e->video_width||!e->video_height||e->video_width>EM_WIDTH||e->video_height>EM_HEIGHT){em_close(e);return 0;}
    retro_set_controller_port_device(0,RETRO_DEVICE_JOYPAD);retro_set_controller_port_device(1,RETRO_DEVICE_JOYPAD);
    return 1;
}
void em_close(Engine *e){if(!e||!e->core)return;struct Context *c=e->core;retro_unload_game();retro_deinit();free(c->battery);free(c->rom);free(c);e->core=NULL;active=NULL;}
void em_frame(Engine *e){e->audio_frames=0;retro_run();e->frames++;e->pcm_frames+=e->audio_frames;}
void em_reset(Engine *e){struct Context *c=e->core;retro_reset();c->phase=0;c->previous[0]=c->previous[1]=0;memset(c->buttons,0,sizeof(c->buttons));}
void em_button(Engine *e,int player,int button,int down){
    static const int bits[]={RETRO_DEVICE_ID_JOYPAD_UP,RETRO_DEVICE_ID_JOYPAD_DOWN,RETRO_DEVICE_ID_JOYPAD_LEFT,RETRO_DEVICE_ID_JOYPAD_RIGHT,
        RETRO_DEVICE_ID_JOYPAD_B,RETRO_DEVICE_ID_JOYPAD_A,RETRO_DEVICE_ID_JOYPAD_X,RETRO_DEVICE_ID_JOYPAD_START,
        RETRO_DEVICE_ID_JOYPAD_L,RETRO_DEVICE_ID_JOYPAD_Y,RETRO_DEVICE_ID_JOYPAD_R,RETRO_DEVICE_ID_JOYPAD_SELECT};
    if(player<0||player>1||button<0||button>=12)return;struct Context *c=e->core;unsigned mask=1u<<bits[button];
    if(down)c->buttons[player]|=mask;else c->buttons[player]&=~mask;
}
#if EM_SYSTEM == 2
extern void *pinstant_handy_eeprom(size_t *size);
#elif EM_SYSTEM == 4
extern unsigned char *make_flash_commit(int32_t *length);
extern int pinstant_ngp_restore_flash(const void *data,size_t size);
#endif
void *em_sram(Engine *e,size_t *n){
#if EM_SYSTEM == 2
    (void)e;return pinstant_handy_eeprom(n);
#elif EM_SYSTEM == 4
    struct Context *c=e->core;free(c->battery);int32_t length=0;c->battery=make_flash_commit(&length);*n=length>0?(size_t)length:0;return c->battery;
#else
    (void)e;*n=retro_get_memory_size(RETRO_MEMORY_SAVE_RAM);return retro_get_memory_data(RETRO_MEMORY_SAVE_RAM);
#endif
}
int em_load_sram(Engine *e,const void *p,size_t n){
#if EM_SYSTEM == 4
    (void)e;return pinstant_ngp_restore_flash(p,n);
#else
    size_t size=0;void *ram=em_sram(e,&size);if(!p||!ram||!n||size!=n)return 0;memcpy(ram,p,n);return 1;
#endif
}
struct Snapshot {
    uint32_t magic,version,rom,system,size,checksum,phase,width,height;
    int16_t previous[2];uint16_t buttons[2];
    uint64_t frames,pcm;
    uint32_t pixels[EM_WIDTH*EM_HEIGHT];
};
static uint32_t state_hash(const void *p,size_t n){
    uint32_t h=2166136261u;const uint8_t *b=p;
    for(size_t i=0;i<n;i++)h=(h^((i>=offsetof(struct Snapshot,checksum)&&i<offsetof(struct Snapshot,checksum)+4)?0:b[i]))*16777619u;
    return h;
}
void *em_state(Engine *e,size_t *n){
#if !EM_MANUAL_STATES
    (void)e;*n=0;return NULL;
#endif
    struct Context *c=e->core;size_t size=retro_serialize_size();if(!size||size>8u*1024*1024)return NULL;
    *n=sizeof(struct Snapshot)+size;struct Snapshot *s=calloc(1,*n);if(!s)return NULL;
    s->magic=0x52545350;s->version=1;s->rom=e->rom_hash;s->system=e->system;s->size=size;
    s->phase=c->phase;s->previous[0]=c->previous[0];s->previous[1]=c->previous[1];memcpy(s->buttons,c->buttons,sizeof(s->buttons));
    s->frames=e->frames;s->pcm=e->pcm_frames;s->width=e->video_width;s->height=e->video_height;
    memcpy(s->pixels,e->pixels,(size_t)s->width*s->height*4);
    if(!retro_serialize(s+1,size)){free(s);return NULL;}s->checksum=state_hash(s,*n);return s;
}
int em_restore(Engine *e,const void *p,size_t n){
#if !EM_MANUAL_STATES
    (void)e;(void)p;(void)n;return 0;
#endif
    if(!e||!e->core||!p||n<sizeof(struct Snapshot))return 0;const struct Snapshot *s=p;
    if(s->magic!=0x52545350||s->version!=1||s->rom!=e->rom_hash||s->system!=(unsigned)e->system||s->size!=retro_serialize_size()||s->size>8u*1024*1024||n!=sizeof(*s)+s->size||s->phase>192000||!s->width||!s->height||s->width>EM_WIDTH||s->height>EM_HEIGHT)return 0;
    if(s->checksum!=state_hash(p,n)||!retro_unserialize(s+1,s->size))return 0;
    struct Context *c=e->core;c->phase=s->phase;memcpy(c->previous,s->previous,sizeof(c->previous));memcpy(c->buttons,s->buttons,sizeof(c->buttons));
    e->frames=s->frames;e->pcm_frames=s->pcm;e->audio_frames=0;e->video_width=s->width;e->video_height=s->height;
    memcpy(e->pixels,s->pixels,(size_t)s->width*s->height*4);return 1;
}
