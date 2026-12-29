# Super DC Bros. — SNES ROM Edition (`SuperDCBros.sfc`)

A genuine, bootable **256 KB Super Nintendo Entertainment System (SNES) LoROM** port of **Super DC Bros.** built with authentic downgraded **16-bit SNES graphics** (`256×224`, Mode 1 planar 4bpp/2bpp tiles, 15-bit BGR555 palettes, `16×16` & `8×8` OAM sprites, BG2 parallax Metropolis skyline, and BG3 priority HUD).

## Playing `SuperDCBros.sfc`
Load [`SuperDCBros.sfc`](SuperDCBros.sfc) directly in any SNES emulator or flashcart:
- **Desktop:** Snes9x, bsnes, Mesen, OpenEmu (macOS), RetroArch (`bsnes` / `snes9x` core)
- **Real Hardware:** FXPAK Pro / SD2SNES / Super EverDrive

## SNES Controller Mapping
| Button | Title Screen | In-Game |
| --- | --- | --- |
| **D-Pad ← / →** | Choose hero | Move left / right |
| **B** or **A** | — | Jump (Superman: hold mid-air to fly!) |
| **Y** or **X** | — | Signature power (and hold `Y` for run boost) |
| **L / R / Select** | — | Swap hero live (`1`–`5`) |
| **Start** | Begin World 1-1 | Pause / Resume |

## Playable Heroes
1. **Superman** — Kryptonite-green Heat Vision + timed mid-air Flight (`FL` meter, strict 4-second recharge cooldown when depleted)
2. **Batman** — Double Jump + Batarang boomerang
3. **Wonder Woman** — Golden Lasso of Truth whip
4. **The Flash** — Faster run speed + Lightning Bolt
5. **Green Lantern** — Emerald Ring Blast

## Worlds
- **W1-1:** Metropolis Overworld (warp pipes, `?` blocks, Flower `2×` superpower, stairs, flagpole & castle)
- **W1-2:** Midnight Underground Cavern
- **W1-4:** Darkseid's Volcanic Lava Fortress (boss bridge, `16×32` Darkseid firing Omega Beams, Golden Axe)

## Hardware Specifications
- **Format:** SNES LoROM (SlowROM, `$20`), 256 KB (`262144` bytes), NTSC North America (`$01`)
- **Video Mode:** Mode 1 (`$09`), `256×224` resolution
  - **BG1 (4bpp):** Scrolling `128×14` metatile world with dynamic column streaming
  - **BG2 (4bpp):** Half-speed parallax clouds, hills & Metropolis skyline
  - **BG3 (2bpp):** Overscan-safe HUD (`row 1–2`) & title/status overlays
  - **OBJ (4bpp):** `16×16` hero/enemy/item sprites + `8×8` projectile sprites (16-tile-wide VRAM sheet)
- **Audio:** APU left cleanly idle so the ROM never hangs waiting on SPC700 handshake in strict emulators (bsnes / Mesen).

## Build & Verify from Source
Zero external assembler required (pure Python 3.12 + Pillow for PNG frame previews):

```bash
python3 snes/build_rom.py    # Assembles snes/SuperDCBros.sfc (256 KB LoROM)
python3 snes/verify_rom.py   # Validates header/checksum, runs 65816+PPU sim & renders previews
```
