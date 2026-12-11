/* SPDX-License-Identifier: MIT */
#ifndef PIN_RETRO_EMULATOR_H
#define PIN_RETRO_EMULATOR_H
#include <stdint.h>
#include <stddef.h>
#define EM_WIDTH 512
#define EM_HEIGHT 256
#define EM_AUDIO_FRAMES 4096
#ifndef EM_MANUAL_STATES
#define EM_MANUAL_STATES 1
#endif
enum { EM_GBA, EM_PCE, EM_LYNX, EM_SG1000, EM_NGPC };
typedef struct Engine {
    void *core;
    uint32_t rom_hash;
    uint32_t pixels[EM_WIDTH*EM_HEIGHT];
    int16_t audio[EM_AUDIO_FRAMES*2];
    unsigned audio_frames, video_width, video_height;
    unsigned rate_num, rate_den, aspect_w, aspect_h;
    int system, pal;
    uint64_t frames, pcm_frames;
} Engine;
uint32_t em_hash(const void*,size_t);
int em_open(Engine*,const void*,size_t,int);
void em_close(Engine*);
void em_frame(Engine*);
void em_button(Engine*,int,int,int);
void em_reset(Engine*);
void *em_state(Engine*,size_t*);
int em_restore(Engine*,const void*,size_t);
void *em_sram(Engine*,size_t*);
int em_load_sram(Engine*,const void*,size_t);
#endif
