# Super DC Bros. — SNES ROM Edition (`SuperDCBros.sfc`)

A genuine, bootable **256 KB Super Nintendo Entertainment System (SNES) LoROM** port of **Super DC Bros.** featuring authentic downgraded **16-bit SNES graphics** (`256×224`, Mode 1 planar 4bpp/2bpp tiles, 15-bit BGR555 palettes, `16×16` & `8×8` OAM sprites, BG2 parallax Metropolis skyline, and overscan-safe BG3 HUD) — now packed with **all 5 heroes' full original superpowers**, **Reel Parody Mode gags**, **Worlds `1-1`–`1-4`**, and **Secret Warp Pipe Coin Vaults**!

## Playing `SuperDCBros.sfc`
Load [`SuperDCBros.sfc`](SuperDCBros.sfc) directly in **Snes9x**, **bsnes**, **Mesen**, **OpenEmu**, **RetroArch**, or real SNES hardware (**FXPAK Pro / SD2SNES**).

## SNES Controller Mapping
| Button | Title Screen | In-Game |
| --- | --- | --- |
| **D-Pad ← / →** | Choose hero | Move (`↓` to duck / enter warp pipes) |
| **D-Pad ↑ / ↓** | Choose world (`W1-1`–`W1-4`) | Steer Superman flight up / down |
| **B** or **A** | — | Jump (hold mid-air for Superman flight!) |
| **Y** or **X** | — | Hero Superpower (and hold `Y` for run boost) |
| **L / R / Select** | — | Swap hero live (`1`–`5`) |
| **Start** | Begin selected world | Pause / Resume |

## Playable Heroes & Full Superpowers
1. **Superman** — **360° Free Flight** (`Up`/`Down` steer, flight timer + strict **4-second `WAIT` recharge cooldown** HUD bar, `2×` longer w/ Flower), **Kryptonite-green Heat Vision** (`Y`/`X`, also turns **Darkseid's Omega Beams green**!), **flying Brick/Stair bulldozing**, and dramatic **Castle Smash** with screen shake & flying rubble!
2. **Batman** — **Double Jump**, returning **Batarang** boomerang (`Y`/`X`, reverses mid-flight and hits enemies both ways), and **Batplane Pit Rescue** grappling rope!
3. **Wonder Woman** — High Amazonian Leap, **Landing Shockwave**, and **Golden Lasso of Truth** whip (4 chained segments, breaks bricks, **lassos the top of the flagpole** for `"LASSO GRAB!"`, and **spins enemies toward her revealing private secret confessions** like `"I LIKE MUSHROOM PIZZA!"` followed by dizzy stars knockout!).
4. **The Flash** — Fastest base run speed + **Lightning Speed Dash** (`Y`/`X`) with golden afterimage trail, Lightning Bolt, and enemy smash-through!
5. **Green Lantern** — **Emerald Ring Blast** (`Y`/`X`, **flattens warp pipes flat** into emerald pancakes!), **Mid-Air Emerald Construct Bridge** (`Y`/`X` airborne or `↓+Y/X` solid glowing platform!), and **Castle Tractor Beam** clear near the end of a stage!

## Worlds
- **W1-1:** Metropolis Overworld + secret underground coin vault (duck on Pipe 4)
- **W1-2:** Midnight Underground Cavern + secret coin vault (duck on Pipe 2)
- **W1-3:** Golden-Hour Sunset Sky-Bridges with **moving vertical sky lifts**
- **W1-4:** Darkseid's Volcanic Lava Fortress (`16×32` Darkseid firing Omega Beams & Golden Axe)
- **VAULT:** Secret underground coin vault with Flower `2×` power-up & return warp pipe

## Build & Verify from Source
Zero external assembler required (pure Python 3.12 + Pillow):

```bash
python3 snes/build_rom.py    # Assembles snes/SuperDCBros.sfc (256 KB LoROM)
python3 snes/verify_rom.py   # Validates header/checksum, runs 65816+PPU sim & renders previews
```
