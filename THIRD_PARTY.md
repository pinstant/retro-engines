# Sources and licences

Each vendor directory records its repository, exact commit and local changes in
`UPSTREAM.json`. The vendored Pinstant SDK remains unmodified at the version in
`SDK-PIN.json`. Engine packages include the complete source archive and notices.

| Component | Used by | Licence / notice |
| --- | --- | --- |
| mGBA | GBA | MPL-2.0; `vendor/mgba/LICENSE` |
| Beetle PCE Fast | PC Engine | GPL-2.0-or-later; `vendor/pce/COPYING` |
| Handy | Lynx | Zlib core; GPL sound/frontend components; notices retained in source |
| SMSPlus-GX | SG-1000 | GPL-2.0; CrabEmu PSG is GPL-2.0-only, making this combined engine GPL-2.0-only |
| Beetle NeoPop | NGPC | GPL-2.0-or-later; `vendor/neopop/COPYING` |
| libretro-common interfaces/helpers | Four cores | Individual MIT/BSD-style notices retained in the source files |
| NgpCraft toolchain and hello startup template | Pocket Match build | MIT; `vendor/ngpcraft/LICENSE` and game `licenses/Tixul-MIT.txt` |
| Plus Jakarta Sans | Artwork supporting labels | SIL OFL 1.1; `artwork/fonts/OFL.txt` |

RACE was investigated but rejected because its no-BIOS startup includes a RAM
snapshot described as captured after booting a real BIOS. It is excluded from
the source archive and every engine. The NGPC port uses NeoPop's source-based HLE
instead. No proprietary BIOS image is required or packaged by these engines.

Game ROMs have separate provenance and licences in their own directories:

- **2048 Advance:** Basil Termini, CC0-1.0 game/art; libtonc MIT, maxmod ISC,
  devkitARM startup MPL-2.0. Author's ROM and cover remain available upstream.
- **RetroPIPE:** Troy Schrapel / visrealm, MIT; CVBasic runtime BSD-2-Clause.
- **MAPeD Platformer (Prototype):** 0x8BitDev, MIT; original author's playable
  HuC prototype from MAPeD-SPReD v0.75-beta, with original source retained.
- **Grail of the Lava Kingdom:** Annorah Beeson (concept/art), Patrick Beeson
  (programming); author's SourceForge project explicitly selects MIT. Original
  source credits and project URL are retained.
- **Pocket Match:** new MIT game by mad ninja; hardware setup derives from
  Tixul's credited MIT hello template. It contains no proprietary firmware.

Pocket Match uses a small C89 subset of an alpha toolchain. Its release checks
play the complete compiled ROM through the actual NGPC core, including every
pair, a mismatch timeout, reset and sound. Those checks supplement the native Pi
test; a successful compiler exit alone is not treated as a gameplay result.

**Not for release:** µCity Advance remains a private test fixture because its
third-party Mod Archive music's terms do not clearly allow bundling inside a
redistributed game. Snake and NGCollector are also private research fixtures:
available downloads/source do not by themselves establish a licence grant.

New cover illustrations and missing title treatments use the built-in ImageGen
tool. Exact prompts and original masters are retained in each game's `artwork/`.
Existing console marks are sourced as described in `ARTWORK.md` and
`licenses/ARTWORK.txt`; no generated replacement console lettering is used.
