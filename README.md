# Super DC Bros.

A responsive HD HTML5 Canvas platformer putting the Justice League into a classic *Super Mario Bros.* adventure across **Worlds 1-1, 1-2, 1-3, and 1-4** — complete with **Reel Parody Mode**, secret warp pipe coin vaults, **Flower 2× Superpowers**, full **Bluetooth controller** support, and mobile touch controls.

## Playable Heroes (swap anytime with `1`–`5`, `Tab`, `SWAP`, or `LB`/`RB`)
- **Superman (`1`)** — Cape Glide / Free 360° Flight + Heat Vision (bulldozes bricks, stairs & smashes the castle in Reel Mode)
- **Batman (`2`)** — Double Jump + Batarang boomerang (Batplane pit rescue & flagpole vault in Reel Mode)
- **Wonder Woman (`3`)** — High Leap + Lasso of Truth whip (extended brick-breaking lasso & landing shockwave in Reel Mode)
- **The Flash (`4`)** — Super Speed + Lightning Dash (hyper-speed trails & stair zoom in Reel Mode)
- **Green Lantern (`5`)** — Emerald Ring Blast + mid-air Construct Bridge (squashes warp pipes flat & pulls the castle in Reel Mode)

## Controls
- **Move / Duck / Warp Pipe:** `←` `→` `↓` (or touch D-pad / controller stick & D-pad)
- **Jump:** `A` / `Space` / `↑` / `Z` (or on-screen `A` / controller `A`)
- **Run & Special Power:** `B` / `Shift` / `X` / `C` (or on-screen `B` / controller `B`, `X`, `RT`)
- **Pause & Settings:** `II` button, `P` / `Esc`, or controller `Start`
- **Flower Power-Up:** Doubles every hero's superpower (`2×` fire rate, reach, width, speed & boss damage!)

## Worlds
- **1-1:** Classic Metropolis Overworld + secret underground coin room (`Pipe 4`)
- **1-2:** Midnight Underground Gauntlet + secret coin vault (`Pipe 2`)
- **1-3:** Golden-Hour Sunset Sky-Bridges with moving lifts
- **1-4:** Volcanic Lava Fortress with rotating firebars, **Darkseid** boss bridge & golden axe

Zero build step — open `index.html` directly or serve statically with any web server.

## SNES ROM Edition (16-Bit Downgrade)
A bootable **256 KB SNES LoROM** version with authentic downgraded `256×224` Mode 1 4bpp/2bpp pixel art, 15-bit BGR555 palettes, all 5 Justice League heroes, and Worlds `1-1`, `1-2`, and `1-4` (including Darkseid!) is available in [`snes/SuperDCBros.sfc`](snes/SuperDCBros.sfc).

See [`snes/README.md`](snes/README.md) for emulator setup (Snes9x, bsnes, Mesen, OpenEmu, RetroArch, FXPAK Pro), controller bindings, and build/verification commands (`python3 snes/build_rom.py`, `python3 snes/verify_rom.py`).
