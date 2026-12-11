"""Explicit, offline source manifests for the four statically linked cores."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
def files(prefix, names): return [prefix+'/'+p for p in names.split()]
common=['src/libretro-engine.c','src/retro-files.c','src/state.c']
configs={
 'sg1000':dict(system=3,core='smsplus',
   sources=files('vendor/smsplus/source','loadrom.c memz80.c pio.c render.c sms.c system.c tms.c vdp.c cpu_cores/z80/z80.c sound/fmintf.c sound/sound.c sound/ym2413.c sound/crabemu_sn76489/sn76489.c ports/libretro/smsplus_libretro.c ports/libretro/libretro-common/streams/memory_stream.c'),
   include=files('vendor/smsplus','source source/ports/libretro source/ports/libretro/libretro-common/include source/sound source/sound/crabemu_sn76489 source/sound_output source/cpu_cores/z80'),
   defines=['USE_Z80','NOZIP_SUPPORT','__LIBRETRO__','INLINE=inline','LSB_FIRST','ALIGN_DWORD','NOYUV','PINSTANT_SG1000']),
 'pce':dict(system=1,core='pce',
   sources=files('vendor/pce','libretro.c mednafen/general.c mednafen/cdstream.c mednafen/mempatcher.c mednafen/okiadpcm.c mednafen/file.c mednafen/settings.c mednafen/state.c mednafen/mednafen-endian.c mednafen/sound/Blip_Buffer.c mednafen/hw_misc/arcade_card/arcade_card.c')+files('vendor/pce/mednafen/pce_fast','pcecd_drive.c pcecd.c psg.c huc6280.c input.c vdc.c')+files('vendor/pce/mednafen/cdrom','CDAccess.c CDAccess_Image.c CDAccess_CCD.c audioreader.c cdromif.c CDUtility.c lec.c galois.c l-ec.c edc_crc32.c recover-raw.c'),
   include=files('vendor/pce','. mednafen mednafen/include mednafen/hw_sound mednafen/hw_cpu mednafen/hw_misc libretro-common/include'),
   defines=['NEED_CD','WANT_PCE_FAST_EMU','MEDNAFEN_VERSION_NUMERIC=931','STDC_HEADERS','__STDC_LIMIT_MACROS','__LIBRETRO__','_LOW_ACCURACY_','INLINE=inline','WANT_32BPP']),
 'lynx':dict(system=2,core='handy',
   sources=files('vendor/handy','lynx/lynxdec.cpp lynx/cart.cpp lynx/memmap.cpp lynx/mikie.cpp lynx/ram.cpp lynx/rom.cpp lynx/susie.cpp lynx/system.cpp lynx/eeprom.cpp libretro/libretro.cpp blip/Blip_Buffer.cpp blip/Stereo_Buffer.cpp'),
   include=files('vendor/handy','. lynx libretro libretro-common/include'),
   defines=['FRONTEND_SUPPORTS_XRGB8888','WANT_CRC32']),
 'ngpc':dict(system=4,core='neopop',
   sources=files('vendor/neopop/mednafen/ngp','sound.cpp T6W28_Apu.cpp biosHLE.c bios.c flash.c dma.c gfx.c interrupt.c mem.c rom.c system.c TLCS-900h/TLCS900h_interpret.c TLCS-900h/TLCS900h_interpret_dst.c TLCS-900h/TLCS900h_interpret_reg.c TLCS-900h/TLCS900h_interpret_single.c TLCS-900h/TLCS900h_interpret_src.c TLCS-900h/TLCS900h_registers.c rtc.c Z80_interface.c')+files('vendor/neopop','mednafen/hw_cpu/z80-fuse/z80_ops.c mednafen/hw_cpu/z80-fuse/z80.c mednafen/sound/Blip_Buffer.cpp mednafen/sound/Stereo_Buffer.cpp mednafen/mempatcher.cpp mednafen/state.c mednafen/settings.c libretro.c'),
   include=files('vendor/neopop','. mednafen mednafen/include mednafen/intl mednafen/hw_sound mednafen/hw_cpu mednafen/hw_misc libretro-common/include'),
   defines=['WANT_32BPP','__LIBRETRO__','STDC_HEADERS','__STDC_LIMIT_MACROS','INLINE=inline','MEDNAFEN_VERSION_NUMERIC=931']),
}
info={
 'sg1000':('SG-1000','Sega',1983,3,['sg'],'GPL-2.0-only',['vendor/smsplus/docs/license']),
 'pce':('PC Engine','NEC',1987,4,['pce'],'GPL-2.0-or-later',['vendor/pce/COPYING']),
 'lynx':('Atari Lynx','Atari',1989,4,['lnx','lyx'],'GPL-2.0-or-later',['vendor/handy/lynx/license.txt','vendor/pce/COPYING']),
 'ngpc':('Neo Geo Pocket Color','SNK',1999,6,['ngc','ngp','npc'],'GPL-2.0-or-later',['vendor/neopop/COPYING']),
}
for slug,c in configs.items():
 if slug=='pce':
  c['sources'] += sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/'vendor/pce/mednafen/tremor').glob('*.c'))
  c['defines'] += ['NEED_TREMOR']
 if slug!='sg1000':
  prefix='vendor/'+c['core']+'/libretro-common'
  c['sources'] += files(prefix,'compat/compat_strl.c compat/compat_posix_string.c')
  if slug=='pce':c['sources'] += [prefix+'/encodings/encoding_crc32.c']
 c['sources']=[p for p in common if not (slug=='sg1000' and p=='src/retro-files.c')]+c['sources'];c['include']+=['src'];c['defines']+=['EM_SYSTEM='+str(c['system']),'EM_MANUAL_STATES='+('1' if slug=='sg1000' else '0')]
 for source in c['sources']:
  assert (ROOT/source).is_file(),source
 (ROOT/'config'/f'{slug}-build.json').write_text(json.dumps(c,indent=2)+'\n')
 name,maker,year,generation,exts,licence,licenses=info[slug]
 licenses=list(licenses)
 if slug in ['pce','lynx','ngpc']:licenses+=['licenses/LGPL-2.1.txt']
 if slug=='pce':licenses+=['licenses/Tremor-BSD.txt']
 if slug=='sg1000':licenses+=['licenses/SMSPlus-Z80-BSD-3-Clause.txt']
 folder=ROOT/'engines'/slug;folder.mkdir(exist_ok=True)
 media={k:'media/'+k+'.png' for k in ['icon','hero','logo','card','cover']}
 system_media={k:f'media/systems/{slug}/{k}.png' for k in ['icon','hero','logo','card']}
 identity='org.pinstant.engine.'+slug
 state_controls='F5 saves a state, F8 restores it; ' if slug=='sg1000' else 'Manual save states are unavailable in this version; use Pinstant suspend/resume. '
 manifest=dict(id=identity,title=name+' Engine',version=1,version_name='0.1.0-preview',creator=dict(id='madninja',name='mad ninja'),category='Engines',age_rating=dict(system='PEGI',value=3),description=f'Native {name} cartridge engine for Pinstant. Keyboard and USB controller support. '+state_controls+'F6 resets.',license=licence,links=[dict(type='source',url=f'https://pinstant.ezmuze.co.uk/files/packages/{identity}/{identity}-1.tar.zst',label='Complete corresponding source in the engine package')],media=media,type='engine',provides=[dict(format=slug,name=name,kind='system',extensions=['.'+e for e in exts],format_api=1,system=dict(name=name,maker=maker,year=year,generation=generation,description=f'{name} cartridge games, emulated locally on Pinstant.',media=system_media))])
 build=dict(sources=['../../'+p for p in c['sources']+['src/main.c']],include=['../../'+p for p in c['include']],defines=c['defines']+['PINSTANT_NATIVE'],cflags=['-O3','-fwrapv','-fno-strict-aliasing'],libs=[],stack_size=2097152,data=[],licenses=['../../'+p for p in ['licenses/Pinstant-MIT.txt','licenses/ARTWORK.txt','artwork/fonts/OFL.txt']+licenses])
 build['data']=[{'from':'../../source/engine-source.zip','to':'source/engine-source.zip'},{'from':'../../THIRD_PARTY.md','to':'source/THIRD_PARTY.md'}]
 for p in build['licenses']:assert (folder/p).is_file(),p
 (folder/'pin.json').write_text(json.dumps(dict(sdk_min='1.0.0-rc12',manifest=manifest,build=build),indent=2)+'\n')
 print(slug,len(c['sources']),'source units configured')
