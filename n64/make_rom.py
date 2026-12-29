"""Build SuperDCBros64.z64 — a real bare-metal 2 MB Nintendo 64 ROM.

Uses Homebrew LLVM (clang --target=mips-unknown-none-elf, llvm-objcopy) and
lld (ld.lld) to compile ipl3.S, crt0.S, and game.c into big-endian MIPS III
code, packages the .z64 ROM with valid 64-byte header, and computes exact
CIC-6102 CRC1 & CRC2 checksums.
"""

from __future__ import annotations

import struct
import subprocess
from pathlib import Path

N64_DIR = Path(__file__).resolve().parent
BUILD_DIR = N64_DIR / "build"
OUT_ROM = N64_DIR / "SuperDCBros64.z64"

CLANG = "/opt/homebrew/opt/llvm/bin/clang"
OBJCOPY = "/opt/homebrew/opt/llvm/bin/llvm-objcopy"
LLD = "/opt/homebrew/opt/lld/bin/ld.lld"

ROM_SIZE = 2 * 1024 * 1024  # 2 MB power-of-two .z64
COMMON_FLAGS = [
    "--target=mips-unknown-none-elf",
    "-EB",
    "-mabi=32",
    "-march=mips3",
    "-msoft-float",
    "-mno-abicalls",
    "-fno-pic",
    "-G", "0",
    "-fno-builtin",
    "-ffreestanding",
]


def run(cmd: list[str]) -> None:
    print(" ", " ".join(cmd))
    subprocess.run(cmd, check=True)


def rotl32(val: int, shift: int) -> int:
    shift &= 31
    if shift == 0:
        return val & 0xFFFFFFFF
    return ((val << shift) | (val >> (32 - shift))) & 0xFFFFFFFF


def calc_cic6102_crc(rom: bytes) -> tuple[int, int]:
    """Compute standard N64 CIC-6102 CRC1 & CRC2 over 0x1000..0x101000."""
    seed = 0xF8CA4DDC
    t1 = t2 = t3 = t4 = t5 = t6 = seed
    for off in range(0x1000, 0x101000, 4):
        d = struct.unpack_from(">I", rom, off)[0]
        if ((t6 + d) & 0xFFFFFFFF) < t6:
            t4 = (t4 + 1) & 0xFFFFFFFF
        t6 = (t6 + d) & 0xFFFFFFFF
        t3 ^= d
        r = rotl32(d, d & 0x1F)
        t5 = (t5 + r) & 0xFFFFFFFF
        if t2 > d:
            t2 ^= r
        else:
            t2 ^= t6 ^ d
        t1 = (t1 + (t5 ^ d)) & 0xFFFFFFFF
    crc1 = (t6 ^ t4 ^ t3) & 0xFFFFFFFF
    crc2 = (t5 ^ t2 ^ t1) & 0xFFFFFFFF
    return crc1, crc2


def build() -> Path:
    BUILD_DIR.mkdir(parents=True, exist_ok=True)

    print("=== 1. Assemble IPL3 bootloader ===")
    ipl3_o = BUILD_DIR / "ipl3.o"
    ipl3_elf = BUILD_DIR / "ipl3.elf"
    ipl3_bin = BUILD_DIR / "ipl3.bin"
    run([CLANG, *COMMON_FLAGS, "-c", str(N64_DIR / "ipl3.S"), "-o", str(ipl3_o)])
    run([LLD, "-flavor", "gnu", "-m", "elf32btsmip", "-n", "-Ttext=0xA4000040", "-e", "ipl3_entry",
         str(ipl3_o), "-o", str(ipl3_elf)])
    run([OBJCOPY, "-O", "binary", "-j", ".text", str(ipl3_elf), str(ipl3_bin)])
    ipl3 = ipl3_bin.read_bytes()
    assert 64 < len(ipl3) <= 4032, f"Unexpected IPL3 size ({len(ipl3)} bytes)"
    ipl3_padded = ipl3.ljust(4032, b"\x00")
    print(f"  IPL3 size: {len(ipl3)} / 4032 bytes")

    print("=== 2. Compile crt0.S + game.c ===")
    crt0_o = BUILD_DIR / "crt0.o"
    game_o = BUILD_DIR / "game.o"
    game_elf = BUILD_DIR / "game.elf"
    game_bin = BUILD_DIR / "game.bin"
    run([CLANG, *COMMON_FLAGS, "-c", str(N64_DIR / "crt0.S"), "-o", str(crt0_o)])
    run([CLANG, *COMMON_FLAGS, "-O2", "-Wall", "-Wextra", "-Wno-unused-function",
         "-c", str(N64_DIR / "game.c"), "-o", str(game_o)])
    run([LLD, "-flavor", "gnu", "-m", "elf32btsmip", "-T", str(N64_DIR / "n64.ld"),
         str(crt0_o), str(game_o), "-o", str(game_elf)])
    run([OBJCOPY, "-O", "binary", str(game_elf), str(game_bin)])
    payload = game_bin.read_bytes()
    assert len(payload) < 0x100000, f"Payload exceeds 1 MB PI DMA window ({len(payload)} bytes)"
    print(f"  Game payload size: {len(payload)} bytes ({len(payload)/1024:.1f} KB)")

    print("=== 3. Assemble .z64 ROM & CIC-6102 Checksum ===")
    rom = bytearray(ROM_SIZE)
    # Standard big-endian .z64 header (64 bytes)
    rom[0x00:0x04] = bytes([0x80, 0x37, 0x12, 0x40])  # Magic + PI timing
    struct.pack_into(">I", rom, 0x04, 0x0000000F)     # Clock rate override
    struct.pack_into(">I", rom, 0x08, 0x80000400)     # Boot entry point (_start)
    struct.pack_into(">I", rom, 0x0C, 0x00001444)     # Release / libultra marker
    title = b"SUPER DC BROS 64".ljust(20, b" ")
    rom[0x20:0x34] = title
    rom[0x3B] = ord("N")                              # Cartridge ID
    rom[0x3C] = ord("S")
    rom[0x3D] = ord("D")
    rom[0x3E] = ord("E")                              # Country: North America (NTSC)
    rom[0x3F] = 0x00                                  # Revision 1.0

    # Copy IPL3 (0x0040..0x0FFF) and Game payload (0x1000..)
    rom[0x0040:0x1000] = ipl3_padded
    rom[0x1000:0x1000 + len(payload)] = payload

    crc1, crc2 = calc_cic6102_crc(rom)
    struct.pack_into(">II", rom, 0x10, crc1, crc2)

    OUT_ROM.write_bytes(rom)
    print(f"  Wrote {OUT_ROM} ({len(rom)} bytes / {len(rom)//1024} KB)")
    print(f"  CRC1=${crc1:08X}  CRC2=${crc2:08X}")
    return OUT_ROM


if __name__ == "__main__":
    build()
