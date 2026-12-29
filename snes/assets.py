"""Authentic 16-bit SNES 4bpp/2bpp graphics, BGR555 palettes & level compiler.

Produces downgraded retro 16-bit SNES assets for Super DC Bros.:
- Mode 1 BG3-safe CGRAM palettes (512 bytes):
  * BG palettes 0-3 (4 colors each, CGRAM $00-$0F) for BG3 2bpp HUD/text
  * BG palettes 2-7 (16 colors each, CGRAM $20-$7F) for BG1/BG2 4bpp tiles
  * OBJ palettes 0-7 (16 colors each, CGRAM $80-$FF) for heroes/enemies/FX
- BG1/BG2 4bpp CHR tileset + 16x16 metatiles + 64x32 parallax tilemap
- BG3 2bpp 8x8 ASCII HUD font + icons + flight meter tiles
- OBJ 4bpp sprite sheet packed onto a 16-tile-wide grid (required for SNES 16x16)
- 3 scrollable 128x14 worlds (1-1 Overworld, 1-2 Underground, 1-4 Darkseid Castle)
"""

from __future__ import annotations

import struct
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Color & Planar Tile Encoders
# ---------------------------------------------------------------------------

def rgb_to_bgr555(r: int, g: int, b: int) -> int:
    return ((b >> 3) << 10) | ((g >> 3) << 5) | (r >> 3)


def encode_2bpp_tile(rows: List[List[int]]) -> bytes:
    """Encode an 8x8 array (values 0..3) to SNES 2bpp planar (16 bytes)."""
    out = bytearray(16)
    for y in range(8):
        p0 = 0
        p1 = 0
        for x in range(8):
            v = rows[y][x] & 0x03
            bit = 7 - x
            if v & 1:
                p0 |= 1 << bit
            if v & 2:
                p1 |= 1 << bit
        out[y * 2] = p0
        out[y * 2 + 1] = p1
    return bytes(out)


def encode_4bpp_tile(rows: List[List[int]]) -> bytes:
    """Encode an 8x8 array (values 0..15) to SNES 4bpp planar (32 bytes)."""
    out = bytearray(32)
    for y in range(8):
        p0 = p1 = p2 = p3 = 0
        for x in range(8):
            v = rows[y][x] & 0x0F
            bit = 7 - x
            if v & 1:
                p0 |= 1 << bit
            if v & 2:
                p1 |= 1 << bit
            if v & 4:
                p2 |= 1 << bit
            if v & 8:
                p3 |= 1 << bit
        out[y * 2] = p0
        out[y * 2 + 1] = p1
        out[16 + y * 2] = p2
        out[16 + y * 2 + 1] = p3
    return bytes(out)


def parse_art(lines: List[str], cmap: Dict[str, int], w: int, h: int) -> List[List[int]]:
    assert len(lines) == h, f"Expected {h} rows, got {len(lines)}"
    grid = []
    for row in lines:
        assert len(row) == w, f"Expected width {w}, got {len(row)}: {row!r}"
        grid.append([cmap[ch] for ch in row])
    return grid


def split_16x16(grid: List[List[int]]) -> Tuple[List[List[int]], List[List[int]], List[List[int]], List[List[int]]]:
    tl = [r[0:8] for r in grid[0:8]]
    tr = [r[8:16] for r in grid[0:8]]
    bl = [r[0:8] for r in grid[8:16]]
    br = [r[8:16] for r in grid[8:16]]
    return tl, tr, bl, br


# ---------------------------------------------------------------------------
# Palettes (CGRAM 512 bytes)
# ---------------------------------------------------------------------------

def build_cgram() -> bytes:
    cgram = [0] * 256

    def set_pal16(slot: int, colors: List[Tuple[int, int, int]]) -> None:
        base = slot * 16
        for i, (r, g, b) in enumerate(colors[:16]):
            cgram[base + i] = rgb_to_bgr555(r, g, b)

    # --- BG3 2bpp Palettes (CGRAM indices 0..15) ---
    # Pal 0 (0..3): Backdrop sky blue, black shadow, crisp white, gold
    cgram[0] = rgb_to_bgr555(88, 152, 248)   # Backdrop sky (Metropolis Day)
    cgram[1] = rgb_to_bgr555(16, 16, 24)     # Outline/dark
    cgram[2] = rgb_to_bgr555(248, 248, 248)  # Crisp white
    cgram[3] = rgb_to_bgr555(248, 208, 48)   # Hero gold

    # Pal 1 (4..7): Alert / Red
    cgram[4] = 0
    cgram[5] = rgb_to_bgr555(24, 8, 8)
    cgram[6] = rgb_to_bgr555(240, 64, 56)
    cgram[7] = rgb_to_bgr555(248, 224, 96)

    # Pal 2 (8..11): Emerald / Kryptonite green / Cyan
    cgram[8] = 0
    cgram[9] = rgb_to_bgr555(8, 24, 12)
    cgram[10] = rgb_to_bgr555(72, 248, 88)
    cgram[11] = rgb_to_bgr555(120, 232, 248)

    # Pal 3 (12..15): Subtle Blue / Silver
    cgram[12] = 0
    cgram[13] = rgb_to_bgr555(16, 24, 48)
    cgram[14] = rgb_to_bgr555(120, 176, 248)
    cgram[15] = rgb_to_bgr555(200, 208, 224)

    # --- BG1/BG2 4bpp Palettes (strictly palettes 2..7 = CGRAM 32..127) ---
    # BG Pal 2: Overworld grass-capped dirt & brick blocks
    set_pal16(2, [
        (0, 0, 0),          # 0 transparent
        (48, 24, 16),       # 1 dark outline/mortar
        (136, 56, 24),      # 2 dark dirt/brick
        (192, 88, 40),      # 3 mid brick
        (224, 128, 72),     # 4 highlight brick
        (24, 96, 24),       # 5 dark grass
        (48, 168, 40),      # 6 mid grass
        (112, 224, 64),     # 7 bright grass tip
        (160, 88, 48),      # 8 dirt warm
        (96, 48, 24),       # 9 dirt shadow
        (248, 192, 128),    # 10 pebble light
        (64, 32, 16),       # 11 crevice
        (88, 192, 48),      # 12 grass highlight 2
        (176, 72, 32),      # 13 brick rust
        (232, 168, 112),    # 14 top bevel
        (248, 248, 248),    # 15 glint
    ])

    # BG Pal 3: ? blocks, gold coins, stair stone, castle masonry
    set_pal16(3, [
        (0, 0, 0),          # 0 transparent
        (24, 16, 16),       # 1 dark outline
        (168, 96, 16),      # 2 dark gold/amber
        (232, 160, 24),     # 3 mid gold
        (248, 224, 64),     # 4 bright gold
        (248, 248, 184),    # 5 gold shine
        (80, 72, 64),       # 6 dark stone
        (136, 128, 120),    # 7 mid stone
        (192, 184, 176),    # 8 light stone
        (224, 216, 208),    # 9 stone highlight
        (96, 56, 32),       # 10 used block dark
        (144, 104, 64),     # 11 used block mid
        (192, 144, 96),     # 12 used block light
        (24, 16, 32),       # 13 castle door void
        (120, 32, 24),      # 14 accent red
        (248, 248, 248),    # 15 white glint
    ])

    # BG Pal 4: Classic 16-bit shaded green warp pipes & flagpole
    set_pal16(4, [
        (0, 0, 0),          # 0 transparent
        (16, 40, 16),       # 1 dark outline
        (24, 96, 24),       # 2 deep pipe green
        (40, 152, 32),      # 3 mid pipe green
        (88, 208, 48),      # 4 bright pipe green
        (168, 248, 112),    # 5 specular highlight
        (48, 128, 32),      # 6 shade band
        (192, 200, 208),    # 7 flagpole shaft
        (248, 248, 248),    # 8 flagpole shine
        (232, 192, 48),     # 9 flagpole gold ball
        (168, 112, 16),     # 10 ball shade
        (224, 48, 40),      # 11 flag red
        (152, 24, 24),      # 12 flag shade
        (24, 56, 24),       # 13 pipe rim shadow
        (120, 232, 80),     # 14 rim highlight
        (248, 248, 200),    # 15 glint
    ])

    # BG Pal 5: BG2 Parallax Clouds, Rolling Hills & Metropolis Skyline
    set_pal16(5, [
        (0, 0, 0),          # 0 transparent
        (160, 208, 248),    # 1 cloud shadow
        (216, 232, 248),    # 2 cloud mid
        (248, 248, 248),    # 3 cloud top
        (40, 112, 80),      # 4 hill dark
        (64, 152, 96),      # 5 hill mid
        (96, 192, 112),     # 6 hill top
        (56, 80, 128),      # 7 skyscraper dark
        (80, 112, 168),     # 8 skyscraper mid
        (112, 144, 200),    # 9 skyscraper edge
        (248, 224, 120),    # 10 lit window
        (136, 176, 232),    # 11 dim window
        (40, 64, 104),      # 12 skyline outline
        (120, 208, 128),    # 13 hill highlight
        (184, 216, 248),    # 14 haze
        (248, 240, 200),    # 15 sun highlight
    ])

    # BG Pal 6: World 1-2 Underground deep blue/teal stone
    set_pal16(6, [
        (0, 0, 0),          # 0 transparent
        (8, 16, 32),        # 1 outline
        (24, 56, 96),       # 2 dark slate blue
        (48, 96, 144),      # 3 mid slate blue
        (88, 152, 192),     # 4 light slate edge
        (128, 200, 224),    # 5 glint
        (16, 80, 96),       # 6 dark teal
        (32, 136, 144),     # 7 mid teal
        (72, 192, 192),     # 8 bright teal
        (16, 40, 64),       # 9 deep mortar
        (64, 120, 168),     # 10 bevel
        (168, 224, 248),    # 11 rim
        (24, 48, 80),       # 12 shadow
        (96, 168, 208),     # 13 light brick
        (248, 216, 64),     # 14 coin gold
        (248, 248, 248),    # 15 white
    ])

    # BG Pal 7: World 1-4 Volcanic Castle obsidian stone, lava & bridge
    set_pal16(7, [
        (0, 0, 0),          # 0 transparent
        (16, 12, 24),       # 1 void outline
        (48, 40, 64),       # 2 obsidian dark
        (80, 72, 96),       # 3 obsidian mid
        (120, 112, 136),    # 4 obsidian light
        (152, 144, 168),    # 5 stone edge
        (152, 24, 16),      # 6 lava dark red
        (224, 64, 16),      # 7 lava orange
        (248, 152, 24),     # 8 lava bright
        (248, 232, 104),    # 9 lava core yellow
        (120, 72, 32),      # 10 bridge dark
        (176, 112, 48),     # 11 bridge wood
        (224, 168, 80),     # 12 bridge highlight
        (248, 216, 56),     # 13 axe gold
        (248, 248, 208),    # 14 axe glint
        (96, 48, 48),       # 15 ember
    ])

    # --- OBJ 4bpp Sprite Palettes (OBJ 0..7 = CGRAM 128..255) ---
    # OBJ Pal 0: Superman (blue suit, red cape/boots, gold S, Kryptonite green laser!)
    set_pal16(8, [
        (0, 0, 0),          # 0 transparent
        (16, 16, 24),       # 1 outline/hair
        (24, 80, 216),      # 2 suit blue
        (64, 136, 248),     # 3 suit light blue
        (208, 32, 32),      # 4 cape/boot red
        (248, 88, 64),      # 5 cape highlight
        (248, 200, 48),     # 6 shield/belt gold
        (248, 192, 144),    # 7 skin peach
        (216, 144, 104),    # 8 skin shade
        (48, 248, 80),      # 9 Kryptonite-green heat vision core
        (16, 176, 48),      # 10 Kryptonite-green glow
        (168, 248, 168),    # 11 laser white-green glint
        (128, 16, 16),      # 12 deep red shade
        (24, 48, 128),      # 13 deep blue shade
        (248, 248, 248),    # 14 white glint
        (248, 232, 112),    # 15 gold shine
    ])

    # OBJ Pal 1: Batman (slate gray suit, charcoal cowl/cape, gold belt & Batarang)
    set_pal16(9, [
        (0, 0, 0),
        (16, 16, 24),       # 1 outline / deep black
        (48, 56, 72),       # 2 cowl / cape charcoal
        (80, 88, 112),      # 3 cowl highlight
        (128, 136, 152),    # 4 suit gray
        (176, 184, 200),    # 5 suit light gray
        (248, 208, 48),     # 6 utility belt / emblem gold
        (248, 192, 144),    # 7 jaw skin
        (216, 144, 104),    # 8 jaw shade
        (248, 248, 248),    # 9 white bat-eyes
        (168, 128, 24),     # 10 gold shade
        (32, 36, 48),       # 11 dark cape
        (96, 104, 128),     # 12 mid slate
        (248, 240, 128),    # 13 batarang shine
        (64, 64, 80),       # 14 armor
        (216, 224, 240),    # 15 glint
    ])

    # OBJ Pal 2: Wonder Woman (crimson bodice, blue skirt, gold tiara & Lasso!)
    set_pal16(10, [
        (0, 0, 0),
        (16, 16, 24),       # 1 outline / hair
        (40, 32, 48),       # 2 dark hair highlight
        (208, 32, 40),      # 3 crimson bodice/boots
        (248, 80, 72),      # 4 red highlight
        (24, 72, 192),      # 5 star skirt blue
        (64, 120, 240),     # 6 blue highlight
        (248, 208, 48),     # 7 tiara / lasso gold
        (248, 240, 144),    # 8 lasso bright glint
        (248, 192, 144),    # 9 skin peach
        (216, 144, 104),    # 10 skin shade
        (248, 248, 248),    # 11 star white / cuffs
        (128, 16, 24),      # 12 red shade
        (168, 128, 24),     # 13 gold shade
        (16, 40, 120),      # 14 blue shade
        (248, 224, 96),     # 15 glow
    ])

    # OBJ Pal 3: The Flash (scarlet suit, gold ear-wings/boots/lightning)
    set_pal16(11, [
        (0, 0, 0),
        (16, 16, 24),       # 1 outline
        (192, 24, 24),      # 2 scarlet dark
        (240, 48, 40),      # 3 scarlet bright
        (248, 104, 72),     # 4 scarlet highlight
        (248, 208, 32),     # 5 lightning gold
        (248, 248, 120),    # 6 lightning bright
        (248, 192, 144),    # 7 jaw skin
        (216, 144, 104),    # 8 jaw shade
        (248, 248, 248),    # 9 white chest circle/eyes
        (168, 112, 16),     # 10 gold shade
        (128, 16, 16),      # 11 crimson shade
        (248, 160, 48),     # 12 orange spark
        (248, 248, 248),    # 13 glint
        (248, 128, 80),     # 14 trail
        (248, 232, 176),    # 15 glow
    ])

    # OBJ Pal 4: Green Lantern (emerald & black suit, neon-lime ring energy)
    set_pal16(12, [
        (0, 0, 0),
        (16, 16, 24),       # 1 outline
        (24, 32, 40),       # 2 black bodysuit
        (24, 144, 56),      # 3 emerald dark
        (48, 208, 80),      # 4 emerald mid
        (112, 248, 120),    # 5 ring glow bright
        (200, 248, 200),    # 6 ring white-green core
        (248, 192, 144),    # 7 skin peach
        (216, 144, 104),    # 8 skin shade
        (248, 248, 248),    # 9 white gloves/emblem
        (64, 48, 32),       # 10 brown hair
        (16, 88, 32),       # 11 emerald shade
        (104, 72, 48),      # 12 hair highlight
        (48, 64, 80),       # 13 slate highlight
        (72, 248, 168),     # 14 cyan-green spark
        (248, 248, 248),    # 15 white
    ])

    # OBJ Pal 5: Enemies (Parademon-Goomba & Lex-Bot Koopa)
    set_pal16(13, [
        (0, 0, 0),
        (16, 16, 24),       # 1 outline
        (112, 56, 32),      # 2 goomba brown dark
        (168, 96, 48),      # 3 goomba brown mid
        (224, 160, 104),    # 4 goomba tan/stem
        (248, 48, 48),      # 5 glowing red eyes
        (40, 152, 72),      # 6 lex-bot green shell
        (96, 216, 96),      # 7 lex-bot bright green
        (152, 72, 200),     # 8 lex-bot purple chest
        (200, 136, 240),    # 9 lex-bot purple light
        (248, 248, 248),    # 10 white teeth/glint
        (64, 32, 16),       # 11 feet dark
        (248, 208, 48),     # 12 accent gold
        (24, 96, 48),       # 13 green shade
        (168, 176, 192),    # 14 metal gray
        (248, 144, 144),    # 15 eye glow
    ])

    # OBJ Pal 6: Items & Cursor (Flower, Coin, Flag, Arrow)
    set_pal16(14, [
        (0, 0, 0),
        (16, 16, 24),       # 1 outline
        (248, 208, 40),     # 2 gold
        (248, 248, 128),    # 3 gold shine
        (168, 104, 16),     # 4 gold shade
        (240, 56, 40),      # 5 red petal/flag
        (248, 128, 64),     # 6 orange petal
        (40, 176, 56),      # 7 stem green
        (96, 232, 96),      # 8 leaf bright
        (248, 248, 248),    # 9 white center
        (152, 24, 24),      # 10 red shade
        (248, 248, 200),    # 11 sparkle
        (24, 112, 32),      # 12 stem shade
        (232, 152, 24),     # 13 amber
        (248, 248, 248),    # 14 glint
        (192, 40, 32),      # 15 flag mid
    ])

    # OBJ Pal 7: Darkseid Boss & Omega Beam FX
    set_pal16(15, [
        (0, 0, 0),
        (16, 16, 24),       # 1 outline
        (72, 72, 88),       # 2 rock skin dark
        (112, 112, 136),    # 3 rock skin mid
        (152, 152, 176),    # 4 rock skin light
        (32, 40, 96),       # 5 armor tunic dark
        (48, 72, 160),      # 6 armor tunic blue
        (80, 112, 208),     # 7 armor highlight
        (248, 40, 40),      # 8 Omega eye / beam red
        (248, 136, 64),     # 9 Omega orange core
        (248, 232, 128),    # 10 Omega yellow spark
        (168, 24, 24),      # 11 dark red
        (248, 248, 248),    # 12 white flash
        (48, 48, 64),       # 13 deep stone
        (200, 168, 48),     # 14 belt trim
        (192, 192, 216),    # 15 glint
    ])

    return struct.pack("<256H", *cgram)


# ---------------------------------------------------------------------------
# BG3 2bpp 8x8 Font & HUD Icons
# ---------------------------------------------------------------------------

FONT_5X7: Dict[str, List[str]] = {
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "10000", "11110", "00001", "00001", "11110"],
    "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "00100", "00100"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "*": ["00000", "10101", "01110", "11111", "01110", "10101", "00000"],
    ">": ["01000", "00100", "00010", "00001", "00010", "00100", "01000"],
    "<": ["00010", "00100", "01000", "10000", "01000", "00100", "00010"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
}

# Tile indices in BG3 font: direct ASCII mapping for 0x20..0x5F (offset by -0x20!)
# So tile = ord(ch) - 0x20. Special HUD icons at 0x40..0x48 (tiles 64..72):
#   64 = coin icon, 65 = heart/life icon, 66 = flight empty, 67 = flight half, 68 = flight full,
#   69 = solid dark bar backing, 70 = flower icon

def build_bg3_font() -> bytes:
    out = bytearray()
    for code in range(0x20, 0x60):
        ch = chr(code)
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        rows = [[0] * 8 for _ in range(8)]
        # Draw white glyph (color 2) with 1px dark drop shadow (color 1) for readability
        for y in range(7):
            for x in range(5):
                if glyph[y][x] == "1":
                    rows[y][x + 1] = 2
        for y in range(8):
            for x in range(8):
                if rows[y][x] == 0:
                    if (y > 0 and rows[y - 1][x] == 2) or (x > 0 and rows[y][x - 1] == 2) or (y > 0 and x > 0 and rows[y - 1][x - 1] == 2):
                        rows[y][x] = 1
        out.extend(encode_2bpp_tile(rows))

    # Special icons (tiles 64..70)
    coin_icon = [
        [0, 0, 1, 1, 1, 1, 0, 0],
        [0, 1, 3, 3, 3, 2, 1, 0],
        [0, 1, 3, 1, 3, 2, 1, 0],
        [0, 1, 3, 1, 3, 2, 1, 0],
        [0, 1, 3, 3, 3, 2, 1, 0],
        [0, 1, 2, 2, 2, 2, 1, 0],
        [0, 0, 1, 1, 1, 1, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0],
    ]
    heart_icon = [
        [0, 1, 1, 0, 0, 1, 1, 0],
        [1, 2, 3, 1, 1, 2, 2, 1],
        [1, 3, 2, 2, 2, 2, 2, 1],
        [1, 2, 2, 2, 2, 2, 2, 1],
        [0, 1, 2, 2, 2, 2, 1, 0],
        [0, 0, 1, 2, 2, 1, 0, 0],
        [0, 0, 0, 1, 1, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0],
    ]
    bar_empty = [[1] * 8 for _ in range(8)]
    for y in range(2, 6):
        for x in range(1, 7):
            bar_empty[y][x] = 0
    bar_half = [r[:] for r in bar_empty]
    for y in range(2, 6):
        for x in range(1, 4):
            bar_half[y][x] = 3
    bar_full = [r[:] for r in bar_empty]
    for y in range(2, 6):
        for x in range(1, 7):
            bar_full[y][x] = 2
    hud_back = [[1] * 8 for _ in range(8)]
    flower_icon = [
        [0, 0, 1, 3, 3, 1, 0, 0],
        [0, 1, 3, 2, 2, 3, 1, 0],
        [0, 1, 3, 2, 2, 3, 1, 0],
        [0, 0, 1, 3, 3, 1, 0, 0],
        [0, 0, 0, 1, 1, 0, 0, 0],
        [0, 1, 2, 1, 1, 2, 1, 0],
        [0, 0, 1, 1, 1, 1, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0],
    ]
    for icon in (coin_icon, heart_icon, bar_empty, bar_half, bar_full, hud_back, flower_icon):
        out.extend(encode_2bpp_tile(icon))

    return bytes(out)


# ---------------------------------------------------------------------------
# BG1/BG2 4bpp Tileset & Metatiles (16x16 = 4 tilemap words each)
# ---------------------------------------------------------------------------

def _make_solid_tile(color: int) -> List[List[int]]:
    return [[color] * 8 for _ in range(8)]


def _make_brick_tile(c_out: int, c_dark: int, c_mid: int, c_hi: int) -> List[List[int]]:
    art = [
        "HHHHHHHH",
        "HMMMMMMO",
        "HMMMMMDO",
        "OOOOOOOD",
        "MMOHHHHH",
        "MMOHMMMD",
        "MDDOOOOD",
        "DDDDDDDD",
    ]
    return parse_art(art, {"O": c_out, "D": c_dark, "M": c_mid, "H": c_hi}, 8, 8)


def build_bg_chr_and_metatiles() -> Tuple[bytes, bytes, bytes]:
    """Return (bg_chr_bytes, metatile_table_bytes, bg2_tilemap_bytes)."""
    tiles: List[List[List[int]]] = []

    def add_tile(grid: List[List[int]]) -> int:
        idx = len(tiles)
        tiles.append(grid)
        return idx

    # 0: Air (empty transparent)
    t_air = add_tile(_make_solid_tile(0))

    # 1..2: Overworld Grass top (TL, TR) — Pal 2
    t_grass_l = add_tile(parse_art([
        "11111111",
        "7777C777",
        "67666766",
        "56656656",
        "15515515",
        "28898828",
        "988889A8",
        "B9828899",
    ], {"1": 1, "2": 2, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9, "A": 10, "B": 11, "C": 12}, 8, 8))
    t_grass_r = add_tile(parse_art([
        "11111111",
        "77C77777",
        "66766766",
        "65665665",
        "51551551",
        "88288A89",
        "89888988",
        "9889B288",
    ], {"1": 1, "2": 2, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9, "A": 10, "B": 11, "C": 12}, 8, 8))

    # 3..4: Dirt body (top, bot) — Pal 2
    t_dirt_a = add_tile(parse_art([
        "882988A8",
        "89882889",
        "B8889888",
        "28A88829",
        "98882888",
        "889888A8",
        "82888988",
        "988B8829",
    ], {"2": 2, "8": 8, "9": 9, "A": 10, "B": 11}, 8, 8))
    t_dirt_b = add_tile(parse_art([
        "98882889",
        "82A88988",
        "88898828",
        "8988288A",
        "B8889888",
        "28A88829",
        "88988898",
        "9288B882",
    ], {"2": 2, "8": 8, "9": 9, "A": 10, "B": 11}, 8, 8))

    # 5: Classic Brick — Pal 2
    t_brick = add_tile(_make_brick_tile(1, 2, 3, 4))

    # 6..9: ? Block (16x16) — Pal 3
    q_grid = parse_art([
        "1111111111111111",
        "1555555555555541",
        "1544444444444421",
        "1543311111133421",
        "1543144444413421",
        "1543143333413421",
        "1543313331413421",
        "1543333314133421",
        "1543333141333421",
        "1543333131333421",
        "1543333313333421",
        "1543333111333421",
        "1543333141333421",
        "1544444414444421",
        "1422222222222221",
        "1111111111111111",
    ], {"1": 1, "2": 2, "3": 3, "4": 4, "5": 5}, 16, 16)
    q_tl, q_tr, q_bl, q_br = split_16x16(q_grid)
    t_q_tl, t_q_tr, t_q_bl, t_q_br = add_tile(q_tl), add_tile(q_tr), add_tile(q_bl), add_tile(q_br)

    # 10..13: Used Block (16x16) — Pal 3
    u_grid = parse_art([
        "1111111111111111",
        "1CCCCCCCCCCCCCC1",
        "1C1BBBBBBBBBB1A1",
        "1CB1BBBBBBBB1BA1",
        "1CBBBBBBBBBBBBA1",
        "1CBBBBBBBBBBBBA1",
        "1CBBBBBBBBBBBBA1",
        "1CBBBBBBBBBBBBA1",
        "1CBBBBBBBBBBBBA1",
        "1CBBBBBBBBBBBBA1",
        "1CBBBBBBBBBBBBA1",
        "1CBBBBBBBBBBBBA1",
        "1CB1BBBBBBBB1BA1",
        "1C1BBBBBBBBBB1A1",
        "1AAAAAAAAAAAAAA1",
        "1111111111111111",
    ], {"1": 1, "A": 10, "B": 11, "C": 12}, 16, 16)
    u_tl, u_tr, u_bl, u_br = split_16x16(u_grid)
    t_u_tl, t_u_tr, t_u_bl, t_u_br = add_tile(u_tl), add_tile(u_tr), add_tile(u_bl), add_tile(u_br)

    # 14..17: Stair Stone Block (16x16) — Pal 3
    s_grid = parse_art([
        "1111111111111111",
        "1999999999999981",
        "1988888888888761",
        "1987777777777661",
        "1987777777776661",
        "1987777777766661",
        "1987777777666661",
        "1987777776666661",
        "1987777766666661",
        "1987777666666661",
        "1987776666666661",
        "1987766666666661",
        "1987666666666661",
        "1876666666666661",
        "1666666666666661",
        "1111111111111111",
    ], {"1": 1, "6": 6, "7": 7, "8": 8, "9": 9}, 16, 16)
    st_tl, st_tr, st_bl, st_br = split_16x16(s_grid)
    t_st_tl, t_st_tr, t_st_bl, t_st_br = add_tile(st_tl), add_tile(st_tr), add_tile(st_bl), add_tile(st_br)

    # 18..25: Shaded Green Warp Pipe (Left/Right Top + Body) — Pal 4
    pipe_top_l = parse_art([
        "11111111",
        "14554333",
        "14554333",
        "14554333",
        "14554333",
        "13443222",
        "11111111",
        "01645432",
    ], {str(i): i for i in range(10)}, 8, 8)
    pipe_top_r = parse_art([
        "11111111",
        "33322221",
        "33322221",
        "33322221",
        "33322221",
        "222D2221",
        "11111111",
        "2222D100",
    ], {"0": 0, "1": 1, "2": 2, "3": 3, "D": 13}, 8, 8)
    pipe_body_l = parse_art([
        "01345432",
        "01345432",
        "01345432",
        "01345432",
        "01345432",
        "01345432",
        "01345432",
        "01345432",
    ], {"0": 0, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5}, 8, 8)
    pipe_body_r = parse_art([
        "2222D100",
        "2222D100",
        "2222D100",
        "2222D100",
        "2222D100",
        "2222D100",
        "2222D100",
        "2222D100",
    ], {"0": 0, "1": 1, "2": 2, "D": 13}, 8, 8)
    t_pt_l = add_tile(pipe_top_l)
    t_pt_r = add_tile(pipe_top_r)
    t_pb_l = add_tile(pipe_body_l)
    t_pb_r = add_tile(pipe_body_r)

    # 22..23: Flagpole shaft & top orb — Pal 4
    t_pole = add_tile(parse_art([
        "00018710",
        "00018710",
        "00018710",
        "00018710",
        "00018710",
        "00018710",
        "00018710",
        "00018710",
    ], {"0": 0, "1": 1, "7": 7, "8": 8}, 8, 8))
    t_pole_top = add_tile(parse_art([
        "00011100",
        "001F9A10",
        "01F99AA1",
        "01999AA1",
        "001AA100",
        "00018100",
        "00018710",
        "00018710",
    ], {"0": 0, "1": 1, "7": 7, "8": 8, "9": 9, "A": 10, "F": 15}, 8, 8))

    # 24..26: Castle Wall, Arch Door, Battlement — Pal 3
    t_castle_wall = add_tile(_make_brick_tile(1, 6, 7, 8))
    t_castle_arch = add_tile(parse_art([
        "11DDDD11",
        "1DDDDDD1",
        "DDDDDDDD",
        "DDDDDDDD",
        "DDDDDDDD",
        "DDDDDDDD",
        "DDDDDDDD",
        "DDDDDDDD",
    ], {"1": 1, "D": 13}, 8, 8))
    t_castle_door = add_tile(_make_solid_tile(13))
    t_castle_top = add_tile(parse_art([
        "00000000",
        "11100111",
        "19811191",
        "18711181",
        "11111111",
        "18888871",
        "17777761",
        "11111111",
    ], {"0": 0, "1": 1, "6": 6, "7": 7, "8": 8, "9": 9}, 8, 8))

    # 28..31: Floating Coin (16x16 centered) — Pal 3
    coin_grid = parse_art([
        "0000000000000000",
        "0000011111100000",
        "0000154444210000",
        "0001543333421000",
        "0001433113321000",
        "0001433153321000",
        "0001433153321000",
        "0001433153321000",
        "0001433153321000",
        "0001433153321000",
        "0001433153321000",
        "0001433113321000",
        "0001543333421000",
        "0000142222210000",
        "0000011111100000",
        "0000000000000000",
    ], {"0": 0, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5}, 16, 16)
    c_tl, c_tr, c_bl, c_br = split_16x16(coin_grid)
    t_c_tl, t_c_tr, t_c_bl, t_c_br = add_tile(c_tl), add_tile(c_tr), add_tile(c_bl), add_tile(c_br)

    # 32..33: Underground Brick/Ground — Pal 6
    t_ug_ground = add_tile(_make_brick_tile(1, 2, 3, 4))
    t_ug_brick = add_tile(_make_brick_tile(1, 6, 7, 8))

    # 34..37: Castle Obsidian, Bridge, Lava Top, Lava Fill, Golden Axe — Pal 7
    t_obs = add_tile(_make_brick_tile(1, 2, 3, 4))
    t_bridge = add_tile(parse_art([
        "1CCCCCCC",
        "1BBBBBBB",
        "1AAAAAAA",
        "11111111",
        "00100100",
        "00100100",
        "00000000",
        "00000000",
    ], {"0": 0, "1": 1, "A": 10, "B": 11, "C": 12}, 8, 8))
    t_lava_top = add_tile(parse_art([
        "00898000",
        "08999808",
        "89988989",
        "78877888",
        "77777777",
        "67767767",
        "66666666",
        "66676666",
    ], {"0": 0, "6": 6, "7": 7, "8": 8, "9": 9}, 8, 8))
    t_lava_fill = add_tile(parse_art([
        "66776676",
        "67876677",
        "77766766",
        "66667766",
        "67666677",
        "67766787",
        "66676676",
        "66666666",
    ], {"6": 6, "7": 7, "8": 8}, 8, 8))
    axe_grid = parse_art([
        "0000000000000000",
        "0000011110000000",
        "0001DEEEED100000",
        "001DDEEEEDD10000",
        "001DDDDDD1B10000",
        "0001DDDD1CB10000",
        "000011111CB10000",
        "000000001CB10000",
        "000000001CB10000",
        "000000001CB10000",
        "000000001CB10000",
        "000000001CB10000",
        "000000001AA10000",
        "0000000001100000",
        "0000000000000000",
        "0000000000000000",
    ], {"0": 0, "1": 1, "A": 10, "B": 11, "C": 12, "D": 13, "E": 14}, 16, 16)
    ax_tl, ax_tr, ax_bl, ax_br = split_16x16(axe_grid)
    t_ax_tl, t_ax_tr, t_ax_bl, t_ax_br = add_tile(ax_tl), add_tile(ax_tr), add_tile(ax_bl), add_tile(ax_br)

    # --- BG2 Parallax Tiles (Pal 5) ---
    # Cloud (2x2 tiles -> 16x16 puffy cloud, stretched visually in tilemap)
    t_cloud_tl = add_tile(parse_art([
        "00000333",
        "00033333",
        "00333333",
        "03333333",
        "03333333",
        "33333333",
        "23333333",
        "12222222",
    ], {"0": 0, "1": 1, "2": 2, "3": 3}, 8, 8))
    t_cloud_mid = add_tile(parse_art([
        "33333333",
        "33333333",
        "33333333",
        "33333333",
        "33333333",
        "33333333",
        "22222222",
        "11111111",
    ], {"1": 1, "2": 2, "3": 3}, 8, 8))
    t_cloud_tr = add_tile(parse_art([
        "33300000",
        "33333000",
        "33333300",
        "33333330",
        "33333330",
        "33333333",
        "33333332",
        "22222221",
    ], {"0": 0, "1": 1, "2": 2, "3": 3}, 8, 8))

    # Rolling hill tiles (Pal 5)
    t_hill_l = add_tile(parse_art([
        "00000006",
        "00000066",
        "000006D5",
        "00006D55",
        "0006D555",
        "006D5544",
        "06D55445",
        "6D554455",
    ], {"0": 0, "4": 4, "5": 5, "6": 6, "D": 13}, 8, 8))
    t_hill_r = add_tile(parse_art([
        "60000000",
        "66000000",
        "56600000",
        "55660000",
        "45566000",
        "44556600",
        "54455660",
        "55445566",
    ], {"0": 0, "4": 4, "5": 5, "6": 6}, 8, 8))
    t_hill_fill = add_tile(parse_art([
        "55554555",
        "55455555",
        "55555545",
        "45555555",
        "55545555",
        "55555455",
        "54555555",
        "55555554",
    ], {"4": 4, "5": 5}, 8, 8))

    # Metropolis skyscraper silhouette tiles (Pal 5) — seamless left half (mirrored for right half!)
    t_sky_top = add_tile(parse_art([
        "000000C0",
        "000000C8",
        "0000C988",
        "00C98888",
        "0C988888",
        "C8A8A888",
        "C8888888",
        "C8888888",
    ], {"0": 0, "8": 8, "9": 9, "A": 10, "C": 12}, 8, 8))
    t_sky_body = add_tile(parse_art([
        "C8888888",
        "C8A8B8A8",
        "C8888888",
        "C8B8A8B8",
        "C8888888",
        "C8787878",
        "C8888888",
        "C8A888A8",
    ], {"7": 7, "8": 8, "A": 10, "B": 11, "C": 12}, 8, 8))
    t_sky_dark = add_tile(parse_art([
        "C7777777",
        "C7B777B7",
        "C7777777",
        "C777B777",
        "C7777777",
        "C7A777A7",
        "C7777777",
        "C7777777",
    ], {"7": 7, "A": 10, "B": 11, "C": 12}, 8, 8))
    t_sky_roof = add_tile(parse_art([
        "00000000",
        "00000000",
        "C9999999",
        "C7777777",
        "C7B7A7B7",
        "C7777777",
        "C7777777",
        "C7777777",
    ], {"0": 0, "7": 7, "9": 9, "A": 10, "B": 11, "C": 12}, 8, 8))

    # Encode BG CHR
    bg_chr = bytearray()
    for t in tiles:
        bg_chr.extend(encode_4bpp_tile(t))

    # Helper to build SNES tilemap word (BG1/BG2 use palettes 2..7; priority 0)
    def tm(tile_idx: int, pal: int, hflip: int = 0, vflip: int = 0, prio: int = 0) -> int:
        return (tile_idx & 0x3FF) | ((pal & 7) << 10) | (prio << 13) | (hflip << 14) | (vflip << 15)

    # 16x16 Metatile Table (25 metatiles * 4 words = 200 bytes)
    # Index 0..24 matches level data!
    metatiles: List[Tuple[int, int, int, int]] = [
        (tm(t_air, 2), tm(t_air, 2), tm(t_air, 2), tm(t_air, 2)),                        # 0: Air
        (tm(t_grass_l, 2), tm(t_grass_r, 2), tm(t_dirt_a, 2), tm(t_dirt_b, 2)),          # 1: Overworld Grass Ground
        (tm(t_dirt_a, 2), tm(t_dirt_b, 2), tm(t_dirt_b, 2), tm(t_dirt_a, 2)),            # 2: Overworld Dirt
        (tm(t_brick, 2), tm(t_brick, 2), tm(t_brick, 2), tm(t_brick, 2)),                # 3: Brick Block
        (tm(t_q_tl, 3), tm(t_q_tr, 3), tm(t_q_bl, 3), tm(t_q_br, 3)),                    # 4: ? Coin Block
        (tm(t_q_tl, 3), tm(t_q_tr, 3), tm(t_q_bl, 3), tm(t_q_br, 3)),                    # 5: ? Flower Block
        (tm(t_u_tl, 3), tm(t_u_tr, 3), tm(t_u_bl, 3), tm(t_u_br, 3)),                    # 6: Used Block
        (tm(t_st_tl, 3), tm(t_st_tr, 3), tm(t_st_bl, 3), tm(t_st_br, 3)),                # 7: Stair Stone
        (tm(t_pt_l, 4), tm(t_pt_l, 4, hflip=1), tm(t_pb_l, 4), tm(t_pb_l, 4, hflip=1)),  # 8: Pipe Top-L (Wait: use clean L/R!)
        (tm(t_pt_r, 4), tm(t_pt_r, 4), tm(t_pb_r, 4), tm(t_pb_r, 4)),                    # 9: Pipe Top-R
        (tm(t_pb_l, 4), tm(t_pb_l, 4), tm(t_pb_l, 4), tm(t_pb_l, 4)),                    # 10: Pipe Body-L
        (tm(t_pb_r, 4), tm(t_pb_r, 4), tm(t_pb_r, 4), tm(t_pb_r, 4)),                    # 11: Pipe Body-R
        (tm(t_pole, 4), tm(t_air, 4), tm(t_pole, 4), tm(t_air, 4)),                      # 12: Flagpole Shaft
        (tm(t_pole_top, 4), tm(t_air, 4), tm(t_pole, 4), tm(t_air, 4)),                  # 13: Flagpole Top
        (tm(t_castle_wall, 3), tm(t_castle_wall, 3), tm(t_castle_wall, 3), tm(t_castle_wall, 3)),  # 14: Castle Wall
        (tm(t_castle_arch, 3), tm(t_castle_arch, 3), tm(t_castle_door, 3), tm(t_castle_door, 3)),  # 15: Castle Door
        (tm(t_castle_top, 3), tm(t_castle_top, 3), tm(t_castle_wall, 3), tm(t_castle_wall, 3)),    # 16: Castle Battlement
        (tm(t_c_tl, 3), tm(t_c_tr, 3), tm(t_c_bl, 3), tm(t_c_br, 3)),                    # 17: Floating Coin
        (tm(t_ug_ground, 6), tm(t_ug_ground, 6), tm(t_ug_ground, 6), tm(t_ug_ground, 6)),          # 18: Underground Ground
        (tm(t_ug_brick, 6), tm(t_ug_brick, 6), tm(t_ug_brick, 6), tm(t_ug_brick, 6)),              # 19: Underground Brick
        (tm(t_obs, 7), tm(t_obs, 7), tm(t_obs, 7), tm(t_obs, 7)),                        # 20: Castle Obsidian
        (tm(t_bridge, 7), tm(t_bridge, 7), tm(t_air, 7), tm(t_air, 7)),                  # 21: Castle Bridge
        (tm(t_lava_top, 7), tm(t_lava_top, 7), tm(t_lava_fill, 7), tm(t_lava_fill, 7)),  # 22: Lava Top
        (tm(t_lava_fill, 7), tm(t_lava_fill, 7), tm(t_lava_fill, 7), tm(t_lava_fill, 7)),          # 23: Lava Fill
        (tm(t_ax_tl, 7), tm(t_ax_tr, 7), tm(t_ax_bl, 7), tm(t_ax_br, 7)),                # 24: Golden Axe
    ]

    # Fix Pipe Top/Body metatiles so left-half and right-half align seamlessly!
    metatiles[8] = (tm(t_pt_l, 4), tm(t_pt_r, 4), tm(t_pb_l, 4), tm(t_pb_r, 4))  # Whole 16x16 pipe top!
    metatiles[9] = (tm(t_pt_l, 4), tm(t_pt_r, 4), tm(t_pb_l, 4), tm(t_pb_r, 4))  # (alias)
    metatiles[10] = (tm(t_pb_l, 4), tm(t_pb_r, 4), tm(t_pb_l, 4), tm(t_pb_r, 4)) # Whole 16x16 pipe body!
    metatiles[11] = (tm(t_pb_l, 4), tm(t_pb_r, 4), tm(t_pb_l, 4), tm(t_pb_r, 4)) # (alias)
    # Also make classic wide 32px pipe halves clean:
    # Let's keep 16px-wide compact green pipes (single tile wide) + 32px option:
    # Actually 8=Pipe Top Left (wide left cap), 9=Pipe Top Right (wide right cap),
    # 10=Pipe Body Left, 11=Pipe Body Right looks way more authentic to SMB!
    # Wait: t_pt_l is left 8px of top, t_pt_r is right 8px of top. So a 32px-wide pipe is 2 metatiles:
    # Left metatile = (left cap, solid green top) / (left body, solid green body)
    # Right metatile = (solid green top, right cap) / (solid green body, right body)
    t_pt_m = add_tile(parse_art([
        "11111111",
        "44333322",
        "44333322",
        "44333322",
        "44333322",
        "33222222",
        "11111111",
        "44333322",
    ], {"1": 1, "2": 2, "3": 3, "4": 4}, 8, 8))
    t_pb_m = add_tile(parse_art([
        "44333322",
        "44333322",
        "44333322",
        "44333322",
        "44333322",
        "44333322",
        "44333322",
        "44333322",
    ], {"2": 2, "3": 3, "4": 4}, 8, 8))
    metatiles[8] = (tm(t_pt_l, 4), tm(t_pt_m, 4), tm(t_pb_l, 4), tm(t_pb_m, 4))   # Pipe Top-L
    metatiles[9] = (tm(t_pt_m, 4), tm(t_pt_r, 4), tm(t_pb_m, 4), tm(t_pb_r, 4))   # Pipe Top-R
    metatiles[10] = (tm(t_pb_l, 4), tm(t_pb_m, 4), tm(t_pb_l, 4), tm(t_pb_m, 4))  # Pipe Body-L
    metatiles[11] = (tm(t_pb_m, 4), tm(t_pb_r, 4), tm(t_pb_m, 4), tm(t_pb_r, 4))  # Pipe Body-R

    # 25: Flattened Pipe (squashed emerald pancake by Green Lantern!) — Pal 4
    t_pipe_flat = add_tile(parse_art([
        "00000000",
        "00000000",
        "00000000",
        "11111111",
        "55444433",
        "44333322",
        "33222222",
        "11111111",
    ], {"0": 0, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5}, 8, 8))
    metatiles.append((tm(t_air, 4), tm(t_air, 4), tm(t_pipe_flat, 4), tm(t_pipe_flat, 4)))  # 25

    # 26: Sunset Sky Platform (World 1-3 golden-amber bridge block) — Pal 3
    t_sky_plat = add_tile(parse_art([
        "11111111",
        "55444444",
        "44333333",
        "33222222",
        "11111111",
        "00110011",
        "00000000",
        "00000000",
    ], {"0": 0, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5}, 8, 8))
    metatiles.append((tm(t_sky_plat, 3), tm(t_sky_plat, 3), tm(t_air, 3), tm(t_air, 3)))  # 26

    # 27: Smashed Castle Rubble (Superman Castle Smash ruins!) — Pal 3
    t_rubble = add_tile(parse_art([
        "00000000",
        "00161000",
        "01787100",
        "17898710",
        "16787611",
        "16676681",
        "16666761",
        "11111111",
    ], {"0": 0, "1": 1, "6": 6, "7": 7, "8": 8, "9": 9}, 8, 8))
    metatiles.append((tm(t_air, 3), tm(t_rubble, 3), tm(t_rubble, 3), tm(t_rubble, 3)))  # 27

    # Re-encode bg_chr after adding all new tiles
    bg_chr = bytearray()
    for t in tiles:
        bg_chr.extend(encode_4bpp_tile(t))

    mt_bytes = bytearray()
    for tl, tr, bl, br in metatiles:
        mt_bytes.extend(struct.pack("<4H", tl, tr, bl, br))

    # --- Build BG2 64x32 Parallax Tilemap (2 screens = 4096 bytes) ---
    # VRAM layout for 64x32 tilemap: left screen (0..31) at offset 0, right screen (32..63) at offset 2048
    bg2_left = [0] * (32 * 32)
    bg2_right = [0] * (32 * 32)

    def put_bg2(gx: int, gy: int, word: int) -> None:
        if gy < 0 or gy >= 32:
            return
        gx &= 63
        if gx < 32:
            bg2_left[gy * 32 + gx] = word
        else:
            bg2_right[gy * 32 + (gx - 32)] = word

    def draw_cloud(gx: int, gy: int, width: int = 2) -> None:
        put_bg2(gx, gy, tm(t_cloud_tl, 5))
        for i in range(width):
            put_bg2(gx + 1 + i, gy, tm(t_cloud_mid, 5))
        put_bg2(gx + 1 + width, gy, tm(t_cloud_tr, 5))

    def draw_hill(cx: int, base_y: int, height: int) -> None:
        for row in range(height):
            y = base_y - height + 1 + row
            put_bg2(cx - row, y, tm(t_hill_l, 5))
            for fx in range(cx - row + 1, cx + row + 1):
                put_bg2(fx, y, tm(t_hill_fill, 5))
            put_bg2(cx + row + 1, y, tm(t_hill_r, 5))

    def draw_tower(gx: int, base_y: int, height: int, spire: bool = False) -> None:
        if spire:
            put_bg2(gx, base_y - height, tm(t_sky_top, 5))
            put_bg2(gx + 1, base_y - height, tm(t_sky_top, 5, hflip=1))
            for y in range(base_y - height + 1, base_y + 1):
                put_bg2(gx, y, tm(t_sky_body, 5))
                put_bg2(gx + 1, y, tm(t_sky_body, 5, hflip=1))
        else:
            put_bg2(gx, base_y - height, tm(t_sky_roof, 5))
            put_bg2(gx + 1, base_y - height, tm(t_sky_roof, 5, hflip=1))
            for y in range(base_y - height + 1, base_y + 1):
                put_bg2(gx, y, tm(t_sky_dark, 5))
                put_bg2(gx + 1, y, tm(t_sky_dark, 5, hflip=1))

    # Puffy clouds across sky
    for cx, cy, cw in [(3, 4, 2), (12, 3, 3), (22, 5, 2), (34, 4, 3), (45, 3, 2), (55, 5, 3)]:
        draw_cloud(cx, cy, cw)

    # Metropolis skyline silhouette behind rolling hills
    towers = [
        (1, 10, True), (11, 12, True), (23, 11, True), (26, 8, False),
        (35, 13, True), (38, 9, False), (50, 12, True), (61, 9, False),
    ]
    for tx, th, sp in towers:
        draw_tower(tx, 24, th, sp)

    # Rolling green hills at horizon (don't erase skyscraper base behind hill slopes)
    def put_hill_slope(gx: int, gy: int, word: int) -> None:
        if gy < 0 or gy >= 32:
            return
        gx &= 63
        cur = bg2_left[gy * 32 + gx] if gx < 32 else bg2_right[gy * 32 + (gx - 32)]
        if cur == 0:
            put_bg2(gx, gy, word)

    for hx, hh in [(6, 4), (18, 5), (30, 3), (44, 5), (56, 4)]:
        for row in range(hh):
            y = 23 - hh + 1 + row
            put_hill_slope(hx - row, y, tm(t_hill_l, 5))
            for fx in range(hx - row + 1, hx + row + 1):
                put_bg2(fx, y, tm(t_hill_fill, 5))
            put_hill_slope(hx + row + 1, y, tm(t_hill_r, 5))

    # Fill ground under horizon with dark hill green so nothing peeks behind pits
    for gx in range(64):
        for gy in range(24, 32):
            put_bg2(gx, gy, tm(t_hill_fill, 5))

    bg2_tm = struct.pack("<1024H", *bg2_left) + struct.pack("<1024H", *bg2_right)
    return bytes(bg_chr), bytes(mt_bytes), bg2_tm


# ---------------------------------------------------------------------------
# OBJ 4bpp Sprite Sheet (16-tile-wide grid for SNES 16x16 sprites!)
# ---------------------------------------------------------------------------

def build_obj_chr() -> bytes:
    """Pack all 16x16 & 8x8 sprites on a 16-tile-wide (256-tile = 8192 byte) sheet.

    Tile grid layout (row r, col c -> tile id r*16 + c):
      Row 0-1: Superman (Idle=$00, Run=$02, Jump/Fly=$04) | Batman (Idle=$06, Run=$08, Jump=$0A) | Coin ($0C) | Flower ($0E)
      Row 2-3: Wonder Woman ($20, $22, $24) | Flash ($26, $28, $2A) | Flag ($2C) | Cursor ($2E)
      Row 4-5: Green Lantern ($40, $42, $44) | Goomba ($46, $48) | Koopa ($4A, $4C) | Darkseid Top ($4E)
      Row 6-7: Darkseid Bottom ($60) | unused...
      Row 8 (8x8 small sprites):
        $80 = Superman Kryptonite-Green Heat Vision beam
        $81 = Batman Batarang
        $82 = Wonder Woman Lasso of Truth segment
        $83 = Flash Lightning Bolt
        $84 = Green Lantern Emerald Ring Blast
        $85 = Darkseid Omega Beam
        $86 = Impact Spark
    """
    sheet = [None] * 256  # 16x16 grid of 8x8 tiles

    def place_16x16(tile_id: int, lines: List[str], cmap: Dict[str, int]) -> None:
        grid = parse_art(lines, cmap, 16, 16)
        tl, tr, bl, br = split_16x16(grid)
        sheet[tile_id] = tl
        sheet[tile_id + 1] = tr
        sheet[tile_id + 16] = bl
        sheet[tile_id + 17] = br

    def place_8x8(tile_id: int, lines: List[str], cmap: Dict[str, int]) -> None:
        sheet[tile_id] = parse_art(lines, cmap, 8, 8)

    # --- SUPERMAN (Pal 0) ---
    sm_map = {".": 0, "K": 1, "B": 2, "L": 3, "R": 4, "r": 5, "Y": 6, "S": 7, "s": 8, "W": 14, "d": 12, "b": 13}
    place_16x16(0x00, [  # Idle
        ".....KKKKKK.....",
        "....KKKKKKKK....",
        "....KKSSSSKK....",
        "....KKSKKSKK....",
        "....KKSSSSKK....",
        "...KRKYYYYKRK...",
        "..KRKBBYYBBKRK..",
        "..KRKBBLYBBKRK..",
        ".KRRKBBBBBBKRRK.",
        ".KRRKRRRRRRKRRK.",
        ".KdRKYYYYYYKRdK.",
        "..KKKBB..BBKKK..",
        "..KKKBB..BBKKK..",
        "..KKKRR..RRKKK..",
        "..KKRRR..RRRKK..",
        "..KKKKK..KKKKK..",
    ], sm_map)
    place_16x16(0x02, [  # Run
        ".....KKKKKK.....",
        "....KKKKKKKK....",
        "....KKSSSSKK....",
        "....KKSKKSKK....",
        "....KKSSSSKK....",
        "..KRRKYYYYKRK...",
        ".KRRKBBYYBBKSS..",
        "KRRrKBBLYBBKKK..",
        "KddRKBBBBBBKK...",
        "KdRRKRRRRRRK....",
        "..KKKYYYYYYK....",
        "...KKBB..BBKK...",
        "..KKBBK...BBKK..",
        "..KRRKK...KRRK..",
        ".KRRRK.....KRRK.",
        ".KKKKK.....KKKK.",
    ], sm_map)
    place_16x16(0x04, [  # Jump / Fly (billowing cape!)
        ".....KKKKKK.....",
        "....KKKKKKKK....",
        "....KKSSSSKK....",
        "....KK9KK9KK....",  # Glowing green heat-vision ready eyes!
        "....KKSSSSKK....",
        "KRRRRKYYYYKSSK..",
        "KRRrKBBYYBBKKK..",
        "KddRKBBLYBBK....",
        "KRRRKBBBBBBK....",
        ".KKKKRRRRRRKK...",
        "...KKYYYYYYBBKK.",
        "..KKBBBBBBBBBKK.",
        ".KRRK....KRRRRK.",
        ".KRRK.....KRRK..",
        ".KKKK.....KKKK..",
        "................",
    ], {**sm_map, "9": 9})

    # --- BATMAN (Pal 1) ---
    bm_map = {".": 0, "K": 1, "C": 2, "c": 3, "G": 4, "g": 5, "Y": 6, "S": 7, "s": 8, "W": 9, "d": 11}
    place_16x16(0x06, [  # Idle
        "....K......K....",
        "....KK....KK....",
        "....KKKKKKKK....",
        "....KCCWWCCK....",
        "....KCSSSSCK....",
        "...KCKGGGGKCK...",
        "..KCCKGYYGKCCK..",
        "..KCCKGGGGKCCK..",
        ".KdCCKGGGGKCCdK.",
        ".KCCCKYYYYKCCCK.",
        ".KdCCKCCCCKCCdK.",
        "..KKKGG..GGKKK..",
        "..KKKGG..GGKKK..",
        "..KKKCC..CCKKK..",
        "..KKCCC..CCCKK..",
        "..KKKKK..KKKKK..",
    ], bm_map)
    place_16x16(0x08, [  # Run
        "....K......K....",
        "....KK....KK....",
        "....KKKKKKKK....",
        "....KCCWWCCK....",
        "....KCSSSSCK....",
        "..KCCKGGGGKCK...",
        ".KCCcKGYYGKGGK..",
        "KCCdCKGGGGKKKK..",
        "KddCCKGGGGKK....",
        "KdCCCKYYYYK.....",
        "..KKCKCCCCK.....",
        "...KKGG..GGKK...",
        "..KKGGK...GGKK..",
        "..KCCKK...KCCK..",
        ".KCCCK.....KCCK.",
        ".KKKKK.....KKKK.",
    ], bm_map)
    place_16x16(0x0A, [  # Glide/Jump
        "....K......K....",
        "....KK....KK....",
        "....KKKKKKKK....",
        "....KCCWWCCK....",
        "....KCSSSSCK....",
        "KCCCCKGGGGKGGK..",
        "KCCcCKGYYGKKKK..",
        "KddCCKGGGGK.....",
        "KCCCCKGGGGK.....",
        ".KKKKKYYYYKKK...",
        "...KKCCCCCCCCK..",
        "..KKGG...GGGGKK.",
        ".KCCK.....KCCCK.",
        ".KCCK......KCCK.",
        ".KKKK......KKKK.",
        "................",
    ], bm_map)

    # --- WONDER WOMAN (Pal 2) ---
    ww_map = {".": 0, "K": 1, "H": 2, "R": 3, "r": 4, "B": 5, "b": 6, "Y": 7, "y": 8, "S": 9, "s": 10, "W": 11, "d": 12}
    place_16x16(0x20, [  # Idle
        "....KKKKKKKK....",
        "...KKHHKKHHKK...",
        "...KYYYYYYYYK...",
        "...KSSKSSKSSK...",
        "...KSSSSSSSSK...",
        "..KHKSRYYRSKHK..",
        "..KHKRRRRRRKHK..",
        "..KSSKRRRRKSSK..",
        "..KWWKBBBBKWWK..",
        "...KKBWBBWBKK...",
        "...KKBBBBBBKK...",
        "....KSS..SSK....",
        "....KSS..SSK....",
        "...KKRR..RRKK...",
        "...KWRR..RRWK...",
        "...KKKK..KKKK...",
    ], ww_map)
    place_16x16(0x22, [  # Run
        "....KKKKKKKK....",
        "...KKHHKKHHKK...",
        "...KYYYYYYYYK...",
        "...KSSKSSKSSK...",
        "...KSSSSSSSSK...",
        "..KHKSRYYRSKSK..",
        ".KHHHKRRRRRKWWK.",
        "KHHK.KRRRRK.KK..",
        "KKK..KBBBBK.....",
        ".....KBWBBK.....",
        "....KKBBBBKK....",
        "...KSSK..KSSK...",
        "...KSSK...KSSK..",
        "..KWRRK...KRRWK.",
        "..KRRK.....KRRK.",
        "..KKKK.....KKKK.",
    ], ww_map)
    place_16x16(0x24, [  # Jump + Golden Lasso ready
        "....KKKKKKKK....",
        "...KKHHKKHHKK...",
        "...KYYYYYYYYK...",
        "...KSSKSSKSSK...",
        "...KSSSSSSSSK...",
        "..KHKSRYYRSKYyK.",
        ".KHHHKRRRRRKWYK.",
        "KHHK.KRRRRK.KYK.",
        ".KK..KBBBBKKyK..",
        "....KKBWWBBK....",
        "...KSSK..KSSK...",
        "..KSSK....KSSK..",
        "..KWRRK...KRRWK.",
        "..KRRK.....KRRK.",
        "..KKKK.....KKKK.",
        "................",
    ], ww_map)

    # --- THE FLASH (Pal 3) ---
    fl_map = {".": 0, "K": 1, "D": 2, "d": 11, "R": 3, "r": 4, "Y": 5, "y": 6, "S": 7, "W": 9}
    place_16x16(0x26, [  # Idle
        ".....KKKKKK.....",
        "....KRRRRRRK....",
        "...YKRRWWWRKY...",
        "...YKRSSSSRKY...",
        "....KRRYYRRK....",
        "....KRRRRRRK....",
        "...KRKWWYWKRK...",
        "...KRKWYYWKRK...",
        "..KRRKRRRRKRRK..",
        "..KRRKYYYYKRRK..",
        "..KdRKRRRRKRdK..",
        "...KKRR..RRKK...",
        "...KKRR..RRKK...",
        "...KKYY..YYKK...",
        "...KYYY..YYYK...",
        "...KKKK..KKKK...",
    ], fl_map)
    place_16x16(0x28, [  # Super Run
        ".....KKKKKK.....",
        "....KRRRRRRK....",
        "..YYKRRWWWRKY...",
        ".YyYKRSSSSRK....",
        "....KRRYYRRK....",
        "..KKKRRRRRRKRK..",
        ".KRRRKWWYWKRRK..",
        ".KRRrKWYYWKKK...",
        "..KKRKRRRRK.....",
        "....KKYYYYK.....",
        "....KKRRRRKK....",
        "...KRRK..KRRK...",
        "..KYYK....KYYK..",
        ".KYYYK.....KYYK.",
        ".KKKKK.....KKKK.",
        "................",
    ], fl_map)
    place_16x16(0x2A, [  # Dash / Jump
        "....KKKKKK......",
        "...KRRRRRRK.....",
        ".YYYKRRWWWRKY...",
        "YyYYKRSSSSRK....",
        "...KRRYYRRK.....",
        "..KRRRRRRRRKYY..",
        ".KRRRKWWYWKRyYK.",
        ".KKK.KWYYWK.KK..",
        ".....KRRRRK.....",
        "....KKYYYYKK....",
        "...KRRK..KRRK...",
        "..KYYK....KYYK..",
        ".KYYK......KYYK.",
        ".KKKK......KKKK.",
        "................",
        "................",
    ], fl_map)

    # --- GREEN LANTERN (Pal 4) ---
    gl_map = {".": 0, "K": 1, "B": 2, "G": 3, "g": 4, "L": 5, "C": 6, "S": 7, "W": 9, "H": 10, "h": 12}
    place_16x16(0x40, [  # Idle
        ".....KKKKKK.....",
        "....KHHHHHHK....",
        "....KHGGGGHK....",
        "....KGSWWGSK....",
        "....KKSSSSKK....",
        "...KBKGGGGKBK...",
        "..KBBKGWWGKBgK..",
        "..KBBKGGCGKBLCK.",
        "..KWWKBBBBKWWK..",
        "...KKBBBBBBKK...",
        "...KKGGGGGGKK...",
        "...KKBB..BBKK...",
        "...KKBB..BBKK...",
        "...KKGG..GGKK...",
        "...KGGG..GGGK...",
        "...KKKK..KKKK...",
    ], gl_map)
    place_16x16(0x42, [  # Run
        ".....KKKKKK.....",
        "....KHHHHHHK....",
        "....KHGGGGHK....",
        "....KGSWWGSK....",
        "....KKSSSSKK....",
        "..KBBKGGGGKWWK..",
        ".KBBBKGWCGKLCK..",
        ".KWWK.KGGGK.KK..",
        "..KK..KBBBBK....",
        ".....KBBBBBK....",
        "....KKGGGGKK....",
        "...KBBK..KBBK...",
        "..KGGK....KGGK..",
        "..KGGK.....KGGK.",
        "..KKKK.....KKKK.",
        "................",
    ], gl_map)
    place_16x16(0x44, [  # Jump / Blast
        ".....KKKKKK.....",
        "....KHHHHHHK....",
        "....KHGGGGHK....",
        "....KGSWWGSK....",
        "....KKSSSSKK....",
        "..KBBKGGGGKLLK..",
        ".KWWBKGWCGKLCLKK",
        "..KK.KGGCGKLLK..",
        ".....KBBBBKKK...",
        "....KKBBBBK.....",
        "...KGGK..KGGK...",
        "..KGGK....KGGK..",
        "..KGGK.....KGGK.",
        "..KKKK.....KKKK.",
        "................",
        "................",
    ], gl_map)

    # --- ENEMIES (Pal 5) ---
    en_map = {".": 0, "K": 1, "B": 2, "b": 3, "T": 4, "R": 5, "G": 6, "g": 7, "P": 8, "p": 9, "W": 10, "D": 11, "Y": 12}
    place_16x16(0x46, [  # Parademon-Goomba frame 0
        "......KKKK......",
        "....KKBBBBKK....",
        "...KBBbbbbBBK...",
        "..KBBbbbbbbBBK..",
        ".KBKRRKbbKRRKBK.",
        ".KBBKWWbbWWKBBK.",
        "KBBBBBKKKKBBBBBK",
        "KBBBBBBBBBBBBBBK",
        ".KKKTTTTTTTTKKK.",
        "...KTTTTTTTTK...",
        "...KTTTTTTTTK...",
        "..KDDDK..KDDDK..",
        ".KDDDDK..KDDDDK.",
        ".KDDDDK..KDDDDK.",
        ".KKKKKK..KKKKKK.",
        "................",
    ], en_map)
    place_16x16(0x48, [  # Parademon-Goomba frame 1
        "......KKKK......",
        "....KKBBBBKK....",
        "...KBBbbbbBBK...",
        "..KBBbbbbbbBBK..",
        ".KBKRRKbbKRRKBK.",
        ".KBBKWWbbWWKBBK.",
        "KBBBBBKKKKBBBBBK",
        "KBBBBBBBBBBBBBBK",
        ".KKKTTTTTTTTKKK.",
        "...KTTTTTTTTK...",
        "..KDDDKTTKTTK...",
        ".KDDDDK..KDDDK..",
        ".KDDDDK..KDDDDK.",
        ".KKKKKK...KKKKK.",
        "................",
        "................",
    ], en_map)
    place_16x16(0x4A, [  # Lex-Bot Koopa frame 0
        ".....KKKKKK.....",
        "....KGGGGGGK....",
        "...KGgGggGgGK...",
        "...KGRRKKRRGK...",
        "...KGGGGGGGGK...",
        "..KKPPPPPPPPKK..",
        ".KGGKPpYYpPKGGK.",
        ".KGGKPPPPPPKGGK.",
        ".KGGKGGGGGGKGGK.",
        "..KKKGGGGGGKKK..",
        "...KGGK..KGGK...",
        "...KPPK..KPPK...",
        "..KPPPK..KPPPK..",
        "..KKKKK..KKKKK..",
        "................",
        "................",
    ], en_map)
    place_16x16(0x4C, [  # Lex-Bot Koopa frame 1
        ".....KKKKKK.....",
        "....KGGGGGGK....",
        "...KGgGggGgGK...",
        "...KGRRKKRRGK...",
        "...KGGGGGGGGK...",
        "..KKPPPPPPPPKK..",
        ".KGGKPpYYpPKGGK.",
        ".KGGKPPPPPPKGGK.",
        ".KGGKGGGGGGKGGK.",
        "..KKKGGGGGGKKK..",
        "..KGGK....KGGK..",
        "..KPPK.....KPPK.",
        ".KPPPK.....KPPPK",
        ".KKKKK.....KKKKK",
        "................",
        "................",
    ], en_map)

    # --- ITEMS & UI SPRITES (Pal 6) ---
    it_map = {".": 0, "K": 1, "Y": 2, "y": 3, "d": 4, "R": 5, "O": 6, "G": 7, "g": 8, "W": 9, "r": 10}
    place_16x16(0x0C, [  # Spinning Emblem Coin
        "................",
        ".....KKKKKK.....",
        "....KyyYYYYK....",
        "...KyYYddYYdK...",
        "...KYYdKKdYdK...",
        "...KYYdKyKYdK...",
        "...KYYdKyKYdK...",
        "...KYYdKyKYdK...",
        "...KYYdKyKYdK...",
        "...KYYdKyKYdK...",
        "...KYYdKKdYdK...",
        "...KyYYddYYdK...",
        "....KYYYYddK....",
        ".....KKKKKK.....",
        "................",
        "................",
    ], it_map)
    place_16x16(0x0E, [  # Super Flower (2x Superpower!)
        "................",
        "....KKKKKKKK....",
        "...KRRRRRRRRK...",
        "..KROOYYYYOORK..",
        "..KROYWWWWYORK..",
        "..KROYWWWWYORK..",
        "..KROOYYYYOORK..",
        "...KRRRRRRRRK...",
        "....KKKGGKKK....",
        "..KKKKKGGKKKKK..",
        ".KggggKGGKggggK.",
        ".KGGGGKGGKGGGGK.",
        "..KKKKKKKKKKKK..",
        "......KGGK......",
        "......KKKK......",
        "................",
    ], it_map)
    place_16x16(0x2C, [  # Flagpole Red Flag
        "KKKKKKKKKKKKKK..",
        "KRRRRRRRRRRRRK..",
        "KRRrYYYYYYrRRK..",
        "KRRrYWWWWYrRRK..",
        "KRRRRRRRRRRRRK..",
        "KrrrrRRRRrrrrK..",
        "KKKKKKKKKKKKKK..",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], it_map)
    place_16x16(0x2E, [  # Bouncing Hero Cursor Arrow (down-pointing gold chevron)
        "................",
        "................",
        "....KKKKKKKK....",
        "....KyyyyyyK....",
        "....KYYYYYYK....",
        ".KKKKYYYYYYKKKK.",
        ".KyyyyYYYYYYddK.",
        "..KYYYYYYYYddK..",
        "...KYYYYYYddK...",
        "....KYYYYddK....",
        ".....KYYddK.....",
        "......KddK......",
        ".......KK.......",
        "................",
        "................",
        "................",
    ], it_map)

    # --- DARKSEID BOSS (Pal 7, 16x32 stacked pair: top=$4E, bottom=$60) ---
    ds_map = {".": 0, "K": 1, "S": 2, "s": 3, "l": 4, "B": 5, "b": 6, "L": 7, "R": 8, "O": 9, "Y": 10, "W": 12, "G": 14}
    place_16x16(0x4E, [  # Darkseid Top (head & massive shoulders)
        "...KKKKKKKKKK...",
        "..KBBBBBBBBBBK..",
        ".KBBssllllssBBK.",
        ".KBBsSSSSSSsBBK.",
        ".KBKsRRssRRsKBK.",
        ".KBKsROssORsKBK.",
        ".KBBsSSSSSSsBBK.",
        ".KBBsSSKKSSsBBK.",
        "KBBBBBBBBBBBBBBK",
        "KbbbBllllllBbbbK",
        "KbbbBBLbBLBBbbbK",
        "KBBBBBBBBBBBBBBK",
        "KssKKBBBBBBKKssK",
        "KssKKBBBBBBKKssK",
        "KKKKKGGGGGGKKKKK",
        "....KGGGGGGK....",
    ], ds_map)
    place_16x16(0x60, [  # Darkseid Bottom (waist & stomping boots)
        "...KKKKKKKKKK...",
        "...KBBBBBBBBK...",
        "...KbbbBBbbbK...",
        "..KBBBBBBBBBBK..",
        "..KBBBBKKBBBBK..",
        "..KbbbK..KbbbK..",
        "..KbbbK..KbbbK..",
        "..KbbbK..KbbbK..",
        "..KBBBK..KBBBK..",
        ".KBBBBK..KBBBBK.",
        ".KBBBBK..KBBBBK.",
        ".KBBBBK..KBBBBK.",
        ".KBBBBK..KBBBBK.",
        ".KKKKKK..KKKKKK.",
        "................",
        "................",
    ], ds_map)

    # --- 8x8 SMALL PROJECTILE SPRITES (Row 8: $80..$86) ---
    # $80: Superman Kryptonite-Green Heat Vision (Pal 0)
    place_8x8(0x80, [
        "........",
        "........",
        "AAAAAAAA",
        "99999999",
        "BBBBBBBB",
        "99999999",
        "AAAAAAAA",
        "........",
    ], {".": 0, "A": 10, "9": 9, "B": 11})

    # $81: Batman Batarang (Pal 1)
    place_8x8(0x81, [
        "........",
        "K..KK..K",
        "KKKYYKKK",
        "KCCYYCCK",
        "KKK..KKK",
        "K......K",
        "........",
        "........",
    ], {".": 0, "K": 1, "C": 2, "Y": 6})

    # $82: Wonder Woman Golden Lasso of Truth (Pal 2)
    place_8x8(0x82, [
        "........",
        "..YYYY..",
        ".YyKKyY.",
        "YyK..KyY",
        ".YyKKyY.",
        "..YYYY..",
        "........",
        "........",
    ], {".": 0, "K": 1, "Y": 7, "y": 8})

    # $83: Flash Lightning Bolt (Pal 3)
    place_8x8(0x83, [
        "...YYYY.",
        "..YyyY..",
        ".YyyY...",
        "YyyyyyyY",
        "...YyyY.",
        "..YyyY..",
        ".YyyY...",
        "YyyY....",
    ], {".": 0, "Y": 5, "y": 6})

    # $84: Green Lantern Emerald Ring Blast (Pal 4)
    place_8x8(0x84, [
        "..GGGG..",
        ".GgLLgG.",
        "GgLCCLgG",
        "GLCCCCLG",
        "GLCCCCLG",
        "GgLCCLgG",
        ".GgLLgG.",
        "..GGGG..",
    ], {".": 0, "G": 3, "g": 4, "L": 5, "C": 6})

    # $85: Darkseid Omega Beam (Pal 7)
    place_8x8(0x85, [
        "........",
        "RRRRRRRR",
        "ROOOOOOR",
        "RYYYYYYR",
        "ROOOOOOR",
        "RRRRRRRR",
        "........",
        "........",
    ], {".": 0, "R": 8, "O": 9, "Y": 10})

    # $86: Impact Spark (Pal 6)
    place_8x8(0x86, [
        "...W....",
        ".y.Y.y..",
        "..YyY...",
        "WYyWyYW.",
        "..YyY...",
        ".y.Y.y..",
        "...W....",
        "........",
    ], {".": 0, "Y": 2, "y": 3, "W": 9})

    # --- Extra Superpower 16x16 Sprites ($62, $64, $66, $68) ---
    # $62: Batplane (Pal 1)
    place_16x16(0x62, [
        "................",
        "................",
        ".....KKKK.......",
        "....KCCcCK......",
        "...KCCWWcCK.....",
        ".KKKKKKKKKKKKK..",
        "KCCCCCCCCCcCYYK.",
        "KddCCCCCCcCCYYKK",
        ".KKKKKKKKKKKKKK.",
        "....KCK..KCK....",
        ".....KK..KK.....",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], bm_map)

    # $64: Green Lantern Emerald Construct Bridge (Pal 4)
    place_16x16(0x64, [
        "KKKKKKKKKKKKKKKK",
        "KCCCCCCCCCCCCCCK",
        "KLLLLLLLLLLLLLLK",
        "KggggggggggggggK",
        "KGGGGGGGGGGGGGGK",
        "KKKKKKKKKKKKKKKK",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], gl_map)

    # $66: Moving Sky Lift Platform (Pal 6)
    place_16x16(0x66, [
        "KKKKKKKKKKKKKKKK",
        "KyyyyyyyyyyyyyyK",
        "KYYYYYYYYYYYYYYK",
        "KddddddddddddddK",
        "KKKKKKKKKKKKKKKK",
        "..K..K....K..K..",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], it_map)

    # $68: Castle Smash Debris Stone Chunk (Pal 7)
    place_16x16(0x68, [
        "................",
        "....KKKKKKKK....",
        "...KssllllssK...",
        "..KssSSSSSSssK..",
        "..KSSSSSSSSSSK..",
        "..KsSSDDDDSSsK..",
        "..KSSDDDDDDSSK..",
        "...KDDDDDDDDK...",
        "....KKKKKKKK....",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], {**ds_map, "D": 13})

    # --- Extra 8x8 FX Sprites ($87..$89) ---
    # $87: Dizzy Star (Pal 6)
    place_8x8(0x87, [
        "...Y....",
        "...y....",
        ".YyyYW..",
        "YYWWyYY.",
        ".YyyYW..",
        "...y....",
        "...Y....",
        "........",
    ], {".": 0, "Y": 2, "y": 3, "W": 9})

    # $88: Batplane Grappling Rope Segment (Pal 1)
    place_8x8(0x88, [
        "...KG...",
        "...KG...",
        "...KG...",
        "...KG...",
        "...KG...",
        "...KG...",
        "...KG...",
        "...KG...",
    ], {".": 0, "K": 1, "G": 5})

    # $89: Wonder Woman Golden Shockwave Spark (Pal 2)
    place_8x8(0x89, [
        "..yYYy..",
        ".YWWWWY.",
        "yWYYYYWy",
        "YWY..YWY",
        "YWY..YWY",
        "yWYYYYWy",
        ".YWWWWY.",
        "..yYYy..",
    ], {".": 0, "Y": 7, "y": 8, "W": 11})

    # Encode full 256-tile sheet (8192 bytes)
    empty = [[0] * 8 for _ in range(8)]
    out = bytearray()
    for i in range(256):
        out.extend(encode_4bpp_tile(sheet[i] if sheet[i] is not None else empty))
    return bytes(out)


# ---------------------------------------------------------------------------
# 3 Playable Worlds (128x14 metatiles = 1792 bytes each + enemy spawns)
# ---------------------------------------------------------------------------

LEVEL_W = 128
LEVEL_H = 14


def _new_grid() -> List[List[int]]:
    return [[0] * LEVEL_W for _ in range(LEVEL_H)]


def _fill(grid: List[List[int]], x0: int, x1: int, y0: int, y1: int, tile: int) -> None:
    for y in range(max(0, y0), min(LEVEL_H, y1 + 1)):
        for x in range(max(0, x0), min(LEVEL_W, x1 + 1)):
            grid[y][x] = tile


def _pipe(grid: List[List[int]], x: int, height: int, ground_y: int = 12) -> None:
    top_y = ground_y - height
    grid[top_y][x] = 8
    grid[top_y][x + 1] = 9
    for y in range(top_y + 1, ground_y):
        grid[y][x] = 10
        grid[y][x + 1] = 11


def _castle(grid: List[List[int]], x: int, ground_y: int = 12) -> None:
    # 5 wide x 4 tall classic castle
    for cx in range(x, x + 5):
        grid[ground_y - 4][cx] = 16
        for y in range(ground_y - 3, ground_y):
            grid[y][cx] = 14
    grid[ground_y - 2][x + 2] = 15
    grid[ground_y - 1][x + 2] = 15
    # Central tower
    for cx in range(x + 1, x + 4):
        grid[ground_y - 5][cx] = 16


def _pack_grid(grid: List[List[int]]) -> bytes:
    out = bytearray()
    for y in range(LEVEL_H):
        out.extend(grid[y])
    assert len(out) == LEVEL_W * LEVEL_H
    return bytes(out)


def _pack_enemies(spawns: List[Tuple[int, int, int]]) -> bytes:
    """Pack exactly 8 enemy spawn records: (tile_x, tile_y, type).
    type: 0=empty, 1=Goomba, 2=Koopa, 3=Darkseid Boss
    Each record: 4 bytes (x_lo, x_hi, y_px, type) -> 32 bytes per world.
    """
    out = bytearray()
    for i in range(8):
        if i < len(spawns):
            tx, ty, etype = spawns[i]
            px = tx * 16
            py = ty * 16
            out.extend(struct.pack("<HBB", px, py, etype))
        else:
            out.extend(b"\x00\x00\x00\x00")
    return bytes(out)


def build_world_1_1() -> Tuple[bytes, bytes, int]:
    """World 1-1: Classic Metropolis Overworld."""
    g = _new_grid()
    # Ground with 2 classic pits
    _fill(g, 0, 50, 12, 12, 1)
    _fill(g, 0, 50, 13, 13, 2)
    _fill(g, 54, 77, 12, 12, 1)
    _fill(g, 54, 77, 13, 13, 2)
    _fill(g, 81, 127, 12, 12, 1)
    _fill(g, 81, 127, 13, 13, 2)

    # Opening ? blocks & bricks (reachable jump height!)
    g[8][10] = 4
    g[8][14] = 3
    g[8][15] = 5  # ? Flower Block!
    g[8][16] = 3
    g[8][17] = 4
    g[8][18] = 3
    g[4][16] = 4

    # Coins arc above opening jump
    for cx, cy in [(22, 7), (23, 6), (24, 6), (25, 7)]:
        g[cy][cx] = 17

    # 4 warp pipes of increasing heights (all comfortably jumpable)
    _pipe(g, 20, 2)
    _pipe(g, 28, 3)
    _pipe(g, 37, 4)
    _pipe(g, 45, 4)

    # Mid-level platform & coins
    _fill(g, 57, 63, 8, 8, 3)
    g[8][59] = 4
    g[8][60] = 5  # Second flower block
    _fill(g, 58, 62, 6, 6, 17)

    # Second brick cluster
    _fill(g, 68, 72, 8, 8, 3)
    g[5][70] = 4

    # Stair pyramid leading to flagpole
    for step in range(5):
        _fill(g, 86 + step, 90, 11 - step, 11, 7)

    # Flagpole (x = 97)
    _fill(g, 97, 97, 4, 11, 12)
    g[3][97] = 13

    # End Castle (x = 102..106)
    _castle(g, 102, 12)

    enemies = [
        (16, 11, 1),
        (25, 11, 1),
        (34, 11, 2),
        (42, 11, 1),
        (59, 11, 2),
        (69, 11, 1),
        (73, 11, 1),
        (84, 11, 2),
    ]
    sky_color = rgb_to_bgr555(88, 152, 248)  # Bright Metropolis sky
    return _pack_grid(g), _pack_enemies(enemies), sky_color


def build_world_1_2() -> Tuple[bytes, bytes, int]:
    """World 1-2: Midnight Underground Cavern."""
    g = _new_grid()
    # Ceiling & floor with pits
    _fill(g, 0, 127, 2, 2, 19)
    _fill(g, 0, 44, 12, 13, 18)
    _fill(g, 48, 76, 12, 13, 18)
    _fill(g, 80, 127, 12, 13, 18)

    # Coin room shelves
    _fill(g, 10, 15, 8, 8, 19)
    g[8][12] = 5  # Flower block
    _fill(g, 10, 15, 6, 6, 17)

    # Stepping pillars
    _fill(g, 20, 21, 9, 11, 19)
    _fill(g, 25, 26, 8, 11, 19)
    _fill(g, 30, 31, 7, 11, 19)
    _fill(g, 35, 36, 9, 11, 19)

    # Mid vault
    _fill(g, 52, 58, 9, 9, 19)
    g[9][54] = 4
    g[9][55] = 4
    g[9][56] = 4
    _fill(g, 52, 58, 7, 7, 17)

    # Pipe gauntlet
    _pipe(g, 64, 3)
    _pipe(g, 71, 4)

    # Stairs to exit flagpole
    for step in range(4):
        _fill(g, 85 + step, 88, 11 - step, 11, 7)

    _fill(g, 95, 95, 4, 11, 12)
    g[3][95] = 13
    _castle(g, 100, 12)

    enemies = [
        (13, 11, 1),
        (23, 11, 2),
        (33, 11, 1),
        (41, 11, 2),
        (54, 11, 1),
        (61, 11, 2),
        (68, 11, 1),
        (82, 11, 2),
    ]
    sky_color = rgb_to_bgr555(16, 24, 48)  # Deep underground midnight blue
    return _pack_grid(g), _pack_enemies(enemies), sky_color


def build_world_1_4() -> Tuple[bytes, bytes, int]:
    """World 1-4: Darkseid's Volcanic Lava Fortress."""
    g = _new_grid()
    # Obsidian ceiling & stone floor with lava pits
    _fill(g, 0, 127, 2, 2, 20)
    _fill(g, 0, 22, 12, 13, 20)
    _fill(g, 23, 26, 12, 12, 22)
    _fill(g, 23, 26, 13, 13, 23)
    _fill(g, 27, 46, 12, 13, 20)
    _fill(g, 47, 51, 12, 12, 22)
    _fill(g, 47, 51, 13, 13, 23)
    _fill(g, 52, 68, 12, 13, 20)

    # Lava moat beneath Boss Bridge
    _fill(g, 69, 86, 12, 12, 22)
    _fill(g, 69, 86, 13, 13, 23)
    _fill(g, 70, 84, 10, 10, 21)  # Boss Bridge!
    _fill(g, 85, 127, 12, 13, 20)

    # Powerup block before the gauntlet
    g[8][10] = 5  # ? Flower Block
    g[8][11] = 4

    # Raised obsidian ledges over lava
    _fill(g, 29, 36, 9, 9, 20)
    _fill(g, 31, 34, 7, 7, 17)
    _fill(g, 55, 62, 9, 9, 20)
    g[9][58] = 4

    # Golden Axe at the end of Darkseid's bridge!
    g[9][84] = 24

    enemies = [
        (16, 11, 1),
        (33, 8, 2),
        (41, 11, 1),
        (58, 11, 2),
        (65, 11, 1),
        (78, 8, 3),  # DARKSEID BOSS (32px tall!)
        (0, 0, 0),
        (0, 0, 0),
    ]
    sky_color = rgb_to_bgr555(40, 16, 16)  # Volcanic dark ember sky
    return _pack_grid(g), _pack_enemies(enemies), sky_color


def build_world_1_3() -> Tuple[bytes, bytes, int]:
    """World 1-3: Golden-Hour Sunset Sky-Bridges (with moving sky lifts!)."""
    g = _new_grid()
    _fill(g, 0, 14, 12, 13, 1)
    _fill(g, 18, 28, 9, 9, 26)
    _fill(g, 20, 26, 7, 7, 17)
    _fill(g, 33, 42, 7, 7, 26)
    g[7][37] = 5  # ? Flower Block!
    _fill(g, 48, 57, 10, 10, 26)
    _fill(g, 50, 55, 8, 8, 17)
    _fill(g, 64, 72, 8, 8, 26)
    g[5][68] = 4
    _fill(g, 80, 127, 12, 13, 1)

    for step in range(4):
        _fill(g, 86 + step, 89, 11 - step, 11, 7)
    _fill(g, 96, 96, 4, 11, 12)
    g[3][96] = 13
    _castle(g, 101, 12)

    enemies = [
        (22, 8, 1),
        (36, 6, 2),
        (52, 9, 1),
        (67, 7, 2),
        (84, 11, 1),
        (0, 0, 0),
        (0, 0, 0),
        (0, 0, 0),
    ]
    sky_color = rgb_to_bgr555(224, 112, 56)  # Golden-Hour Sunset!
    return _pack_grid(g), _pack_enemies(enemies), sky_color


def build_world_bonus() -> Tuple[bytes, bytes, int]:
    """Secret Underground Coin Vault (entered by Ducking on Warp Pipe!)."""
    g = _new_grid()
    _fill(g, 0, 24, 2, 2, 19)
    _fill(g, 0, 24, 12, 13, 18)
    _fill(g, 0, 0, 3, 11, 19)
    _fill(g, 24, 24, 3, 11, 19)
    # 3 glittering rows of coins + Flower powerup block!
    _fill(g, 4, 14, 6, 6, 17)
    _fill(g, 4, 14, 8, 8, 17)
    _fill(g, 6, 12, 10, 10, 17)
    g[4][9] = 5
    # Return exit warp pipe at x=17..18
    _pipe(g, 17, 2)
    enemies: List[Tuple[int, int, int]] = []
    sky_color = rgb_to_bgr555(16, 24, 48)
    return _pack_grid(g), _pack_enemies(enemies), sky_color


def build_all_assets() -> Dict[str, bytes]:
    cgram = build_cgram()
    bg_chr, metatiles, bg2_tm = build_bg_chr_and_metatiles()
    bg3_font = build_bg3_font()
    obj_chr = build_obj_chr()

    w1_grid, w1_en, w1_sky = build_world_1_1()
    w2_grid, w2_en, w2_sky = build_world_1_2()
    w3_grid, w3_en, w3_sky = build_world_1_3()
    w4_grid, w4_en, w4_sky = build_world_1_4()
    wb_grid, wb_en, wb_sky = build_world_bonus()

    world_skies = struct.pack("<5H", w1_sky, w2_sky, w3_sky, w4_sky, wb_sky)

    return {
        "cgram": cgram,
        "bg_chr": bg_chr,
        "bg3_font": bg3_font,
        "metatiles": metatiles,
        "bg2_tm": bg2_tm,
        "obj_chr": obj_chr,
        "world1_grid": w1_grid,
        "world1_en": w1_en,
        "world2_grid": w2_grid,
        "world2_en": w2_en,
        "world3_grid": w3_grid,
        "world3_en": w3_en,
        "world4_grid": w4_grid,
        "world4_en": w4_en,
        "worldb_grid": wb_grid,
        "worldb_en": wb_en,
        "world_skies": world_skies,
    }
