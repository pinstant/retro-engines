# Pinstant retro engines

Native, on-device engine ports for Game Boy Advance, PC Engine, Atari Lynx,
Sega SG-1000 and Neo Geo Pocket Color. Creator: **madninja**.

**Release status: all five corrected engine v2 and five accompanying game v1
builds are uploaded to https://pinstant.ezmuze.co.uk and pending admin approval.**
Native Pi controller verification passed for all five corrected engines.
Superseded engine v1 builds should be rejected; approve engine v2 instead.
See [RELEASE.md](RELEASE.md) for the release record.

All five engines run their bundled games at full guest speed on the Pi, with
working keyboard and gamepad input, pause, reset/quit and suspend/resume. GBA
and SG-1000 passed manual save/load. Engine v2 routes all four controller slots
to player one; local multiplayer is not included. Windows/Linux regression tests
exercise every slot, keyboard, analogue axes, opposing directions and releases.
The native retest verified a remote pad alongside the connected physical DS4.
PCE, Lynx and NGPC omit manual states because upstream serialization does not
preserve all audio state. Pinstant suspend/resume is separate and passed.

Five accompanying games are staged with source/rights records: 2048 Advance,
RetroPIPE, MAPeD Platformer (Prototype), Grail of the Lava Kingdom and the new MIT
Pocket Match. Pocket Match has a complete compiled-ROM play-through test covering
all pairs, mismatch timing, reset and sound on both Windows and Linux. Private
research downloads under ignored `build/` are excluded from packages.

The SDK is pinned in `SDK-PIN.json`; the vendored SDK is unmodified. Core source
pins and local patches are recorded in each `vendor/*/UPSTREAM.json`.
`SDK-REQUEST-RETRO.md` records SDK gaps found during the ports.

## Artwork

Follow [ARTWORK.md](ARTWORK.md). All five engines retain original system
wordmarks, including the supplied Lynx logo. Fixed homebrew box templates are
defined in `tools/homebrew_art.py`. Game illustrations and title treatments use
original source artwork first, then ImageGen when genuinely missing, with source
and generation records retained. Artwork generation is build-time only.

```
python tools/engine_art.py
python tools/homebrew_art.py
python tools/check_art.py
python tools/source.py
python pinstant-sdk/tools/pin.py build engines/gba
```

The engine artwork uses a shared geometric cartridge illustration. Console
wordmarks retain their original lettering and colours. Pinstant's bundled Plus
Jakarta Sans is used for supporting labels; its OFL is in `artwork/fonts/`.

## GBA host verification

Compile `host/gba-probe.S` to an ARM7TDMI binary with Clang/LLD, then:

```
python host/check_gba.py build/gba-probe.gba
```

The fixture contains no Nintendo logo, BIOS or commercial game data. Tests check
video, PCM, input response, complete state replay and corruption rejection, and
save memory where available. Host timings are not Pi performance measurements.

Local package staging is not store publication. Releases require completed
runtime and licence checks, corresponding source, final artwork and the store's
normal release approval.
