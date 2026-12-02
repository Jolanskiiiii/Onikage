# Audio licenses and attribution

All audio lives under `onikage/art/audio/`. `manifest.json` lists every bundled
file with its source pack, original filename, license, size, and SHA-256. Files
are copied byte-for-byte; nothing was re-encoded, trimmed, or renamed in a way
that changes content.

## 1. Music - Free Japanese Fantasy Music Pack

- **Pack:** `Japanese Music Pack.zip` ("Free Japanese Fantasy Music Pack", 7 tracks)
- **Author:** Momiziba / MOMIZizm MUSiC
- **Source page:** <https://momiziba.itch.io/free-japanese-music-pack> (terms read on 2026-11-30)
- **Bundled files:** everything under `music/`

The pack ships no license file of its own. The terms published on the source
page are, verbatim:

> **LICENSE:**
> Commercial use allowed. Credit notaiton required.
> _**\*If credit notation is not available, please make a donation of 3$ or more.**_
>
> Please credit as follows, and include a link if possible:
>
> Free Music : MOMIZizm MUSiC
> <https://music.storyinvention.com/en/>

ONIKAGE satisfies the credit requirement in two places: the in-game
**EXTRAS > CREDITS** panel ("Music: Free Music : MOMIZizm MUSiC",
"music.storyinvention.com/en/") and this document. Keep that credit if you
redistribute the game. Only the eight tracks the game plays are bundled; the
duplicate MP3/OGG variants from the archive were left out.

## 2. Ambience and mask sound - J-Horror Night Sounds (FREE SAMPLE) v1.0.2

- **Pack:** `JHorror_Night_Sounds_FREE_v1.0.2.zip`
- **Author:** yosa lab - <https://yosa-lab.itch.io>
- **Bundled files:** `ambience/spirit_realm/railroad_crossing_distant_loop.wav`,
  `ambience/village/shishi_odoshi.wav`, `masks/mask_equip_wind_chime.wav`
- **Original license document:** `licenses/JHorror_Night_Sounds_FREE_README.txt` (unmodified copy)

License summary (the README is authoritative): usable in free and commercial
games; modification allowed; credit welcome but not required; **do not resell
or redistribute the sounds themselves** alone, as a sound pack, or modified
into a sound pack. Including them inside the released game is explicitly fine.
Credit is given in the EXTRAS panel regardless.

The free sample contains one loop and two one-shots; the full pack (9 loops,
25 effects) is a separate product and is not bundled.

## 3. Sound effects - Kenney RPG Audio

- **Bundled files:** `ui/`, `footsteps/`, `combat/`, `enemies/`
- **License:** CC0 1.0 Universal (public domain dedication)
- **Original license document:** `licenses/Kenney_RPG_Audio_LICENSE.txt` (unmodified copy, previously `onikage/assets/audio/LICENSE.txt`)

## What is deliberately not bundled

The request asked for per-region ambience, enemy/boss voices, and five
mask-specific sounds. Neither free pack contains such recordings, so none were
invented or synthesised under those names. Regions without a real ambience file
play music only. All five masks share the single real wind-chime clip for
equip, switch, and acquisition.
