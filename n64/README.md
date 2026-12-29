# Super DC Bros. 64 — Bare-Metal Nintendo 64 Edition (`SuperDCBros64.z64`)

A real, bootable **2 MB Nintendo 64 (`.z64`) ROM** written in bare-metal **C99 + MIPS III R4300i assembly**, featuring a `320×240` RGBA5551 2.5D software rasterizer, non-blocking AI audio SFX, **all 4 worlds + secret warp pipe bonus rooms**, **all 5 Justice League heroes**, their full **superpowers**, and **Reel Parody Mode**!

## Playable Heroes & Superpowers
Swap live anytime with **L / R / Z / C-Left / C-Right**!
1. **Superman** — **360° Free Flight** (`3.5s` / `7.0s` w/ Flower `2×` + strict **`4.0s` recharge cooldown** HUD bar) + **Kryptonite-green Heat Vision** (`B`). While Superman is active, **all firebars & Darkseid Omega Beams turn Kryptonite-green**!
   - *Reel Mode:* Flying bulldozes bricks & stairs + dramatic **Castle Smash** with camera shake, flying debris & smoking ruins!
2. **Batman** — **Double Jump** + returning **Batarang** boomerang (`B`).
   - *Reel Mode:* **Batplane Pit Rescue** swoops in on a grappling rope if Batman falls into a pit!
3. **Wonder Woman** — High Leap + **Golden Lasso of Truth** whip (`B`, breaks bricks, landing shockwave, **lassos the top of the flagpole**!).
   - *Reel Mode:* Lassoing an enemy spins them toward Wonder Woman, reveals a **private secret** in a comic speech bubble (starting with `"I LIKE MUSHROOM PIZZA!"`), and knocks them out dizzy with orbiting stars!
4. **The Flash** — Fastest base speed + **Lightning Speed Dash** (`B`) with golden afterimage trails and lightning bolts.
5. **Green Lantern** — **Emerald Ring Blast** (`B`) + **Mid-Air Emerald Construct Bridge** (`B` while airborne or `↓ + B`).
   - *Reel Mode:* **Flattens warp pipes** + **Castle Tractor Beam** pulls the flagpole & castle toward him!

## Worlds
- **1-1:** Metropolis Overworld + secret underground coin vault (`Pipe 4`)
- **1-2:** Midnight Underground Cavern + secret coin vault (`Pipe 2`)
- **1-3:** Golden-Hour Sunset Sky-Bridges with **moving horizontal & vertical lifts**
- **1-4:** Volcanic Lava Fortress with **rotating Firebars**, **Darkseid** boss bridge & **Golden Axe** bridge collapse

## N64 Controls
| Button | Title Screen | In-Game |
| --- | --- | --- |
| **Analog Stick / D-Pad ← / →** | Choose hero | Move (`↓` to duck / enter warp pipes) |
| **Analog Stick / D-Pad ↑ / ↓** | Choose world (`1-1`–`1-4`) | Steer Superman flight up/down |
| **A** | Start game | Jump (hold mid-air for Superman flight!) |
| **B** | — | Signature superpower |
| **L / R / Z / C-Left / C-Right** | — | Swap hero live |
| **C-Up** | Toggle `REEL` Mode | Toggle `REEL` Mode live |
| **Start** | Begin game | Pause / Resume |

## Build from Source
Requires Homebrew `llvm` and `lld` (MIPS III big-endian target):

```bash
brew install llvm lld
python3 n64/make_rom.py    # Builds n64/SuperDCBros64.z64 (2 MB, CIC-6102 CRC)
```
