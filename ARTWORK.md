# Artwork standard

All releases in this repository follow the established Pinstant emulator and
homebrew presentation. Artwork is a release requirement, alongside runtime tests.

## Sources

Use the actual console wordmark, with proportions and lettering preserved.
`artwork/systems/<format>/original.*` retains the source. Each `source.json`
records provenance, credits, the source's stated copyright status and SHA-256.
The Lynx mark is an asset the project owner supplied. Other marks come
from the individually attributed Wikimedia Commons file pages recorded there.
Console names and marks identify compatibility; they do not indicate endorsement.

For each game, inspect the author's website, release archive and source tree for
cover illustrations and title artwork. Retain originals and their licences in
`games/<slug>/artwork/`. An available screenshot is not automatically cover art.
Use ImageGen for missing illustrations or title treatments only after recording
that search. Retain the exact prompt, generated master and any reference assets.
Keep generated game imagery faithful to the actual game. Composite console marks
from the retained originals rather than asking ImageGen to reproduce them.

## Fixed system layouts

The shared renderer defines one cover/card/icon/hero family per system. Future
games reuse that family's positions, palette, badge treatment and credit areas.

| Format | Box inspiration | Palette and fixed treatment |
| --- | --- | --- |
| gba | Original Game Boy Advance silver boxes | Silver vertical spine, purple accents, original rotated system wordmark |
| pce | Japanese PC Engine HuCard packaging | Warm white, red top rule, original red system badge |
| lynx | Atari Lynx black and gold boxes | Black surround, gold top badge and lower credit rules |
| sg1000 | Early Sega SG-1000 packaging | White surround, red header and thin geometric rules |
| ngpc | Neo Geo Pocket Color packaging | White surround, blue edge, original multicolour logo |
| swf | Period Macromedia software packaging | Off-white top/bottom bands, charcoal art field, red rules, original Flash Player mark |

These are Pinstant homebrew layouts inspired by period packaging. Do not add
unearned manufacturer seals, age ratings, invented review quotes or claims that a
homebrew release is an official commercial product.

## Deliverables and checks

- Cover: 600 × 900, RGB PNG.
- Card: 1280 × 720, RGB PNG.
- Icon: 512 × 512, RGB PNG; retain a readable title at thumbnail size.
- Hero: 1920 × 620, RGB PNG; leave the left side clear for store text.
- Logo: tightly trimmed transparent RGBA PNG, at most 1280 × 400.
- Engine and provided-system logo files use the same original wordmark.
- Package all applicable artwork/font credits and licences.

Run `python tools/homebrew_art.py` to render configured games, and
`python tools/check_art.py` to validate manifest media and retained mark hashes.
Review the rendered covers/cards together before release. No placeholder art may
be submitted as final release artwork. System registry header images are a
separate store-admin update; package media alone does not prove they changed.

## Native games

Native games use the fixed Pinstant header/side-bar family in [NATIVE-ARTWORK.md](NATIVE-ARTWORK.md). Engine-run games keep the system layouts above.

## Flash / SWF games

The fixed SWF family is documented in [docs/swf-artwork/README.md](docs/swf-artwork/README.md). Use `tools/swf_art.py` and the retained mark; do not substitute a typed Flash label or the engine runtime logo.
