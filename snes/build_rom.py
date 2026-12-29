"""Build SuperDCBros.sfc — a playable 256 KB LoROM SNES ROM of Super DC Bros.

Zero external tools required: uses asm65816.py + assets.py to assemble
65816 machine code, authentic downgraded 16-bit SNES 4bpp/2bpp graphics,
BGR555 palettes, Mode 1 BG2 parallax, BG3 HUD, OAM sprites, and 3 scrollable
worlds (1-1 Metropolis, 1-2 Underground, 1-4 Darkseid's Lava Fortress).
"""

from __future__ import annotations

import os
from pathlib import Path
from asm65816 import Assembler65816
from assets import build_all_assets

OUT_DIR = Path(__file__).resolve().parent
OUT_ROM = OUT_DIR / "SuperDCBros.sfc"


def make_asm_source() -> str:
    return r"""
; ============================================================================
; Super DC Bros. — SNES LoROM (256 KB, Mode 1, 256x224)
; ============================================================================

; --- Hardware Registers ---
INIDISP     = $2100
OBJSEL      = $2101
OAMADDL     = $2102
OAMADDH     = $2103
OAMDATA     = $2104
BGMODE      = $2105
MOSAIC      = $2106
BG1SC       = $2107
BG2SC       = $2108
BG3SC       = $2109
BG4SC       = $210A
BG12NBA     = $210B
BG34NBA     = $210C
BG1HOFS     = $210D
BG1VOFS     = $210E
BG2HOFS     = $210F
BG2VOFS     = $2110
BG3HOFS     = $2111
BG3VOFS     = $2112
VMAIN       = $2115
VMADDL      = $2116
VMADDH      = $2117
VMDATAL     = $2118
VMDATAH     = $2119
CGADD       = $2121
CGDATA      = $2122
TM          = $212C
TS          = $212D
SETINI      = $2133

NMITIMEN    = $4200
MDMAEN      = $420B
HDMAEN      = $420C
RDNMI       = $4210
HVBJOY      = $4212
JOY1L       = $4218
JOY1H       = $4219

DMAP0       = $4300
BBAD0       = $4301
A1T0L       = $4302
A1T0H       = $4303
A1B0        = $4304
DAS0L       = $4305
DAS0H       = $4306

; --- Joypad Bitmasks ---
; JOY_H ($4219): B Y Sel Sta Up Dn L R
JH_B        = $80
JH_Y        = $40
JH_SEL      = $20
JH_START    = $10
JH_UP       = $08
JH_DOWN     = $04
JH_LEFT     = $02
JH_RIGHT    = $01
; JOY_L ($4218): A X L R 0 0 0 0
JL_A        = $80
JL_X        = $40
JL_L        = $20
JL_R        = $10

; --- Game Constants ---
MODE_TITLE  = 0
MODE_PLAY   = 1
MODE_PAUSE  = 2
MODE_CLEAR  = 3
MODE_WIN    = 4
MODE_OVER   = 5

LEVEL_W     = 128
LEVEL_H     = 14
CAM_MAX_X   = 1792          ; 128*16 - 256

; --- Direct Page ($00-$7F) ---
FRAME_CNT   = $00           ; 1 byte
NMI_READY   = $01           ; 1 byte
GAME_MODE   = $02           ; 1 byte
WORLD_IDX   = $03           ; 1 byte (0=1-1, 1=1-2, 2=1-4)
HERO_ID     = $04           ; 1 byte (0..4)
FLOWER_PWR  = $05           ; 1 byte (0 or 1)
LIVES       = $06           ; 1 byte
COINS_BCD   = $07           ; 1 byte (BCD 00..99)
SCORE_B0    = $08           ; 1 byte (lowest 2 BCD digits)
SCORE_B1    = $09           ; 1 byte
SCORE_B2    = $0A           ; 1 byte (highest 2 BCD digits)

JOY_CUR_L   = $10
JOY_CUR_H   = $11
JOY_PREV_L  = $12
JOY_PREV_H  = $13
JOY_NEW_L   = $14
JOY_NEW_H   = $15

PX_LO       = $20           ; 16-bit world X in pixels
PX_HI       = $21
PX_SUB      = $22           ; fractional X (0..255)
PY_LO       = $23           ; world Y in pixels (0..223)
PY_SUB      = $24           ; fractional Y (0..255)
PVX_LO      = $25           ; signed 16-bit X vel (1/256 px/frame)
PVX_HI      = $26
PVY_LO      = $27           ; signed 16-bit Y vel (1/256 px/frame)
PVY_HI      = $28
PFACING     = $29           ; 0=right, 1=left
PON_GROUND  = $2A           ; 0/1
PINVULN     = $2B           ; invulnerability frames
PDOUBLE_JMP = $2C           ; Batman double-jump charge
PFIRE_CD    = $2D           ; projectile cooldown frames
PFLIGHT_FL  = $2E           ; Superman flight fuel (0..180)
PFLIGHT_CD  = $2F           ; Superman 4s cooldown (0..240)
PANIM       = $30           ; walk anim counter

CAM_X_LO    = $32           ; 16-bit camera X
CAM_X_HI    = $33
LAST_SCOL   = $34           ; last streamed metatile col
COL_DIRTY   = $35           ; 1 = stream column buffer in NMI
COL_VRAM_L  = $36           ; VRAM word addr for left 8px column
COL_VRAM_H  = $37

PATCH_FLAG  = $38           ; 1 = patch 1 metatile in BG1 during NMI
PATCH_ADR_L = $39
PATCH_ADR_H = $3A
PATCH_MT    = $3B           ; metatile id to write

HUD_DIRTY   = $3C           ; 1 = DMA top HUD rows
MSG_DIRTY   = $3D           ; 1 = DMA full center BG3 message block
STATE_TMR   = $3E           ; countdown timer for clear/over
OAM_IDX     = $3F           ; next OAM slot (0..127)
SKY_DIRTY   = $40           ; 1 = update CGRAM[0] backdrop color
SKY_LO      = $41
SKY_HI      = $42

; Scratch temps ($50-$6F)
T0          = $50
T1          = $51
T2          = $52
T3          = $53
T4          = $54
T5          = $55
T6          = $56
T7          = $57
TW0         = $58           ; 16-bit temp
TW1         = $5A
TW2         = $5C
TW3         = $5E
TPTR        = $60           ; 24-bit pointer
TPTR_B      = $62

; --- WRAM Buffers ($0200-$1FFF) ---
OAM_BUF     = $0200         ; 512 bytes main + 32 bytes high = 544 bytes ($0200-$041F)
OAM_HI_BUF  = $0400         ; 32 bytes
HUD_BUF     = $0500         ; 128 bytes (rows 0-1 of BG3)
MSG_BUF     = $0580         ; 512 bytes (8 rows x 32 cols x 2 bytes, rows 6..13 of BG3) -> $0580-$077F?
; Keep memory map non-overlapping!
COL_L_BUF   = $0800         ; 56 bytes (28 words, left 8px of metatile col)
COL_R_BUF   = $0840         ; 56 bytes (28 words, right 8px of metatile col)

; Entities ($0900-$09FF)
ENEMIES     = $0900         ; 8 slots x 16 bytes = $0900-$097F
;   +0: active (0/1)   +1: type (1=goomba, 2=koopa, 3=darkseid)
;   +2: x_lo           +3: x_hi
;   +4: y_px           +5: dir (0=left, 1=right)
;   +6: hp             +7: anim
;   +8: state          +9: fire_tmr (Darkseid Omega beam)

PROJS       = $0980         ; 4 slots x 16 bytes = $0980-$09BF
;   +0: active (0/1)   +1: tile_id ($80..$85)
;   +2: x_lo           +3: x_hi
;   +4: y_px           +5: dir (0=right, 1=left)
;   +6: timer          +7: pal (0..7)
;   +8: speed          +9: friendly (1=hero, 0=enemy)

; Active Level Metatile Grid in WRAM bank $7E ($7E:2000-$26FF = 1792 bytes)
LEVEL_RAM   = $7E2000

; VRAM Word Map
VRAM_BG_CHR = $0000
VRAM_BG3CHR = $2000
VRAM_OBJCHR = $4000
VRAM_BG1MAP = $6000
VRAM_BG2MAP = $6800
VRAM_BG3MAP = $7000

; ============================================================================
; BANK 0 — CODE & VECTORS
; ============================================================================
.bank 0
.org $8000

EmptyHandler:
    RTI

; ----------------------------------------------------------------------------
; Cold Boot Reset Handler
; ----------------------------------------------------------------------------
ResetHandler:
    SEI                     ; Disable IRQs
    CLC
    XCE                     ; Enter 65816 native mode
    REP #$38                ; 16-bit A/X/Y, clear decimal mode
    LDA #$0000
    TCD                     ; Direct page = $0000
    LDX #$1FFF
    TXS                     ; Stack = $1FFF

    SEP #$20                ; Default invariant: A=8, X/Y=16
    .a8
    .i16
    LDA #$00
    PHA
    PLB                     ; Data bank = $00

    ; Forced blank & disable interrupts/HDMA
    LDA #$80
    STA INIDISP
    STZ NMITIMEN
    STZ HDMAEN
    STZ MDMAEN

    ; Clear PPU registers $2101-$2133
    LDX #$2101
.clr_ppu:
    STZ a:$0000,X
    INX
    CPX #$2134
    BNE .clr_ppu

    ; Re-align two-write scroll latches after single-write clear
    STZ BG1HOFS
    STZ BG1VOFS
    STZ BG2HOFS
    STZ BG2VOFS
    STZ BG3HOFS
    STZ BG3VOFS

    ; Clear WRAM $0000-$1EFF
    LDX #$0000
.clr_wram:
    STZ a:$0000,X
    INX
    CPX #$1F00
    BNE .clr_wram

    ; Configure Mode 1 (BG3 priority bit set = $09)
    LDA #$09
    STA BGMODE
    LDA #$02                ; 8x8 / 16x16 sprites, base VRAM $4000
    STA OBJSEL
    LDA #$61                ; BG1 map $6000, 64x32
    STA BG1SC
    LDA #$69                ; BG2 map $6800, 64x32
    STA BG2SC
    LDA #$70                ; BG3 map $7000, 32x32
    STA BG3SC
    LDA #$00                ; BG1/BG2 CHR $0000
    STA BG12NBA
    LDA #$02                ; BG3 CHR $2000
    STA BG34NBA
    LDA #$17                ; Enable BG1 + BG2 + BG3 + OBJ
    STA TM

    ; Upload VRAM zero fill (64 KB) using fixed-source DMA
    LDA #$80
    STA VMAIN
    LDX #$0000
    STX VMADDL
    STZ T0                  ; Zero byte source at $000050
    LDA #$09                ; Fixed source, word transfer ($2118/$2119)
    STA DMAP0
    LDA #$18
    STA BBAD0
    LDX #T0
    STX A1T0L
    STZ A1B0
    LDX #$0000              ; 65536 bytes
    STX DAS0L
    LDA #$01
    STA MDMAEN

    ; Upload BG1/BG2 4bpp CHR (Bank 1)
    LDX #VRAM_BG_CHR
    STX VMADDL
    LDA #$01
    STA DMAP0
    LDA #$18
    STA BBAD0
    LDX #BgChrData
    STX A1T0L
    LDA #^BgChrData
    STA A1B0
    LDX #BG_CHR_SIZE
    STX DAS0L
    LDA #$01
    STA MDMAEN

    ; Upload BG3 2bpp HUD Font CHR (Bank 1)
    LDX #VRAM_BG3CHR
    STX VMADDL
    LDX #Bg3FontData
    STX A1T0L
    LDA #^Bg3FontData
    STA A1B0
    LDX #BG3_FONT_SIZE
    STX DAS0L
    LDA #$01
    STA MDMAEN

    ; Upload BG2 Parallax Tilemap (Bank 1)
    LDX #VRAM_BG2MAP
    STX VMADDL
    LDX #Bg2MapData
    STX A1T0L
    LDA #^Bg2MapData
    STA A1B0
    LDX #BG2_TM_SIZE
    STX DAS0L
    LDA #$01
    STA MDMAEN

    ; Upload OBJ 4bpp Sprite Sheet (Bank 2)
    LDX #VRAM_OBJCHR
    STX VMADDL
    LDX #ObjChrData
    STX A1T0L
    LDA #^ObjChrData
    STA A1B0
    LDX #OBJ_CHR_SIZE
    STX DAS0L
    LDA #$01
    STA MDMAEN

    ; Upload CGRAM Palettes (512 bytes, Bank 1)
    STZ CGADD
    LDA #$00
    STA DMAP0
    LDA #$22                ; CGDATA
    STA BBAD0
    LDX #CgramData
    STX A1T0L
    LDA #^CgramData
    STA A1B0
    LDX #512
    STX DAS0L
    LDA #$01
    STA MDMAEN

    ; Initial game state -> Title Screen
    LDA #3
    STA LIVES
    LDA #180
    STA PFLIGHT_FL
    STZ HERO_ID
    STZ WORLD_IDX
    JSR EnterTitle

    ; Align vertical scroll (-1)
    LDA #$FF
    STA BG1VOFS
    LDA #$03
    STA BG1VOFS
    LDA #$FF
    STA BG2VOFS
    LDA #$03
    STA BG2VOFS
    LDA #$FF
    STA BG3VOFS
    LDA #$03
    STA BG3VOFS

    ; Clear pending NMI, enable NMI + Auto Joypad, release forced blank
    LDA RDNMI
    LDA #$81
    STA NMITIMEN
    LDA #$0F
    STA INIDISP

; ----------------------------------------------------------------------------
; Main Loop (60 FPS synced to NMI)
; ----------------------------------------------------------------------------
MainLoop:
.wait_nmi:
    LDA NMI_READY
    BEQ .wait_nmi
    STZ NMI_READY
    INC FRAME_CNT

    LDA GAME_MODE
    CMP #MODE_TITLE
    BNE .chk_play
    JSR UpdateTitle
    JMP .done_frame
.chk_play:
    CMP #MODE_PLAY
    BNE .chk_pause
    JSR UpdatePlay
    JMP .done_frame
.chk_pause:
    CMP #MODE_PAUSE
    BNE .chk_clear
    JSR UpdatePause
    JMP .done_frame
.chk_clear:
    CMP #MODE_CLEAR
    BNE .chk_win
    JSR UpdateClear
    JMP .done_frame
.chk_win:
    JSR UpdateEndScreen
.done_frame:
    JSR BuildOam
    JMP MainLoop

; ----------------------------------------------------------------------------
; VBlank NMI Handler
; ----------------------------------------------------------------------------
NmiHandler:
    REP #$30
    .a16
    .i16
    PHA
    PHX
    PHY
    PHB
    SEP #$20
    .a8
    LDA #$00
    PHA
    PLB

    ; Acknowledge NMI
    LDA RDNMI

    ; 1. DMA OAM shadow buffer (544 bytes) -> $2104
    STZ OAMADDL
    STZ OAMADDH
    STZ DMAP0
    LDA #$04
    STA BBAD0
    LDX #OAM_BUF
    STX A1T0L
    STZ A1B0
    LDX #544
    STX DAS0L
    LDA #$01
    STA MDMAEN

    ; 2. Optional Sky backdrop color update
    LDA SKY_DIRTY
    BEQ .no_sky
    STZ CGADD
    LDA SKY_LO
    STA CGDATA
    LDA SKY_HI
    STA CGDATA
    STZ SKY_DIRTY
.no_sky:

    ; 3. Optional BG1 vertical column stream (+32 word VRAM increment)
    LDA COL_DIRTY
    BEQ .no_col
    LDA #$81
    STA VMAIN
    ; Left 8px column
    LDX COL_VRAM_L
    STX VMADDL
    LDA #$01
    STA DMAP0
    LDA #$18
    STA BBAD0
    LDX #COL_L_BUF
    STX A1T0L
    STZ A1B0
    LDX #56
    STX DAS0L
    LDA #$01
    STA MDMAEN
    ; Right 8px column (left + 1)
    LDX COL_VRAM_L
    INX
    STX VMADDL
    LDX #COL_R_BUF
    STX A1T0L
    STZ A1B0
    LDX #56
    STX DAS0L
    LDA #$01
    STA MDMAEN
    LDA #$80                ; Restore +1 word increment!
    STA VMAIN
    STZ COL_DIRTY
.no_col:

    ; 4. Optional single metatile patch in BG1
    LDA PATCH_FLAG
    BEQ .no_patch
    LDA #$80
    STA VMAIN
    LDA PATCH_MT
    REP #$20
    .a16
    AND #$00FF
    ASL A
    ASL A
    ASL A                   ; metatile_id * 8 bytes
    TAX
    ; Top row (TL, TR)
    LDA PATCH_ADR_L
    STA VMADDL
    LDA l:MetatileData,X
    STA VMDATAL
    LDA l:MetatileData+2,X
    STA VMDATAL
    ; Bottom row (BL, BR)
    LDA PATCH_ADR_L
    CLC
    ADC #32
    STA VMADDL
    LDA l:MetatileData+4,X
    STA VMDATAL
    LDA l:MetatileData+6,X
    STA VMDATAL
    SEP #$20
    .a8
    STZ PATCH_FLAG
.no_patch:

    ; 5. Optional BG3 HUD DMA (top 2 rows = 128 bytes -> VRAM $7020 = screen row 1, overscan-safe!)
    LDA HUD_DIRTY
    BEQ .no_hud
    LDA #$80
    STA VMAIN
    LDX #VRAM_BG3MAP+32
    STX VMADDL
    LDA #$01
    STA DMAP0
    LDA #$18
    STA BBAD0
    LDX #HUD_BUF
    STX A1T0L
    STZ A1B0
    LDX #128
    STX DAS0L
    LDA #$01
    STA MDMAEN
    STZ HUD_DIRTY
.no_hud:

    ; 6. Optional BG3 Center Message DMA (8 rows = 512 bytes -> VRAM $7000 + 6*32 = $70C0)
    LDA MSG_DIRTY
    BEQ .no_msg
    LDA #$80
    STA VMAIN
    LDX #$70C0
    STX VMADDL
    LDA #$01
    STA DMAP0
    LDA #$18
    STA BBAD0
    LDX #MSG_BUF
    STX A1T0L
    STZ A1B0
    LDX #512
    STX DAS0L
    LDA #$01
    STA MDMAEN
    STZ MSG_DIRTY
.no_msg:

    ; 7. Update Scroll Registers
    LDA CAM_X_LO
    STA BG1HOFS
    LDA CAM_X_HI
    STA BG1HOFS
    LDA #$FF
    STA BG1VOFS
    LDA #$03
    STA BG1VOFS

    ; BG2 parallax at half speed
    REP #$20
    .a16
    LDA CAM_X_LO
    LSR A
    SEP #$20
    .a8
    STA BG2HOFS
    XBA
    STA BG2HOFS
    LDA #$FF
    STA BG2VOFS
    LDA #$03
    STA BG2VOFS

    ; BG3 HUD fixed
    STZ BG3HOFS
    STZ BG3HOFS
    LDA #$FF
    STA BG3VOFS
    LDA #$03
    STA BG3VOFS

    ; 8. Read Auto-Joypad
.joy_wait:
    LDA HVBJOY
    AND #$01
    BNE .joy_wait

    LDA JOY_CUR_L
    STA JOY_PREV_L
    LDA JOY_CUR_H
    STA JOY_PREV_H
    LDA JOY1L
    STA JOY_CUR_L
    LDA JOY1H
    STA JOY_CUR_H
    LDA JOY_PREV_L
    EOR #$FF
    AND JOY_CUR_L
    STA JOY_NEW_L
    LDA JOY_PREV_H
    EOR #$FF
    AND JOY_CUR_H
    STA JOY_NEW_H

    LDA #$01
    STA NMI_READY

    REP #$30
    .a16
    .i16
    PLB
    PLY
    PLX
    PLA
    RTI

; ============================================================================
; SCREEN / STATE HELPERS
; ============================================================================

ClearHudBuf:
    .a8
    .i16
    LDX #0
    LDA #0
.loop:
    STA HUD_BUF,X
    INX
    LDA #$20                ; BG3 priority (bit 5 of hi byte = $2000!)
    STA HUD_BUF,X
    INX
    LDA #0
    CPX #128
    BNE .loop
    RTS

ClearMsgBuf:
    LDX #0
.loop:
    STZ MSG_BUF,X
    INX
    LDA #$20
    STA MSG_BUF,X
    INX
    CPX #512
    BNE .loop
    RTS

; Write null-terminated ASCII string at (Bank0 addr TW0) into MSG_BUF byte offset X
; Palette in T0 (0..3 -> shifted left 2 in high byte, OR $20 priority)
WriteMsgStr:
    LDA T0
    ASL A
    ASL A
    ORA #$20
    STA T1                  ; high byte attribute
    LDY #0
.loop:
    LDA (TW0),Y
    BEQ .done
    SEC
    SBC #$20
    STA MSG_BUF,X
    INX
    LDA T1
    STA MSG_BUF,X
    INX
    INY
    BRA .loop
.done:
    RTS

; Write null-terminated ASCII string (TW0) into HUD_BUF byte offset X, pal T0
WriteHudStr:
    LDA T0
    ASL A
    ASL A
    ORA #$20
    STA T1
    LDY #0
.loop:
    LDA (TW0),Y
    BEQ .done
    SEC
    SBC #$20
    STA HUD_BUF,X
    INX
    LDA T1
    STA HUD_BUF,X
    INX
    INY
    BRA .loop
.done:
    RTS

; Build top 2-row BG3 HUD in HUD_BUF and flag HUD_DIRTY
RefreshHud:
    JSR ClearHudBuf
    ; Hero name at (row 0, col 1 -> byte offset 2)
    LDA HERO_ID
    ASL A
    REP #$20
    .a16
    AND #$00FF
    TAX
    LDA HeroNamePtrs,X
    STA TW0
    SEP #$20
    .a8
    LDA #0
    STA T0
    LDX #2
    JSR WriteHudStr

    ; Coin icon + 2 BCD digits at row 0, col 12 (offset 24)
    LDA #64                 ; coin icon tile
    STA HUD_BUF+24
    LDA #$20
    STA HUD_BUF+25
    LDA COINS_BCD
    LSR A
    LSR A
    LSR A
    LSR A
    CLC
    ADC #$10                ; '0' = $30 - $20 = $10
    STA HUD_BUF+26
    LDA #$20
    STA HUD_BUF+27
    LDA COINS_BCD
    AND #$0F
    CLC
    ADC #$10
    STA HUD_BUF+28
    LDA #$20
    STA HUD_BUF+29

    ; Flower icon at row 0, col 16 (offset 32) if active
    LDA FLOWER_PWR
    BEQ .no_flw_ic
    LDA #70                 ; flower icon
    STA HUD_BUF+32
    LDA #$24                ; Pal 1 (red/gold) + prio
    STA HUD_BUF+33
.no_flw_ic:

    ; World label at row 0, col 19 (offset 38)
    LDA WORLD_IDX
    ASL A
    REP #$20
    .a16
    AND #$00FF
    TAX
    LDA WorldNamePtrs,X
    STA TW0
    SEP #$20
    .a8
    STZ T0
    LDX #38
    JSR WriteHudStr

    ; Heart icon + Lives at row 0, col 26 (offset 52)
    LDA #65                 ; heart icon
    STA HUD_BUF+52
    LDA #$24                ; Pal 1 red
    STA HUD_BUF+53
    LDA LIVES
    CLC
    ADC #$10
    STA HUD_BUF+54
    LDA #$20
    STA HUD_BUF+55

    ; Row 1: 6-digit BCD Score at row 1, col 1 (offset 64+2=66)
    LDA SCORE_B2
    LSR A
    LSR A
    LSR A
    LSR A
    CLC
    ADC #$10
    STA HUD_BUF+66
    LDA #$20
    STA HUD_BUF+67
    LDA SCORE_B2
    AND #$0F
    CLC
    ADC #$10
    STA HUD_BUF+68
    LDA #$20
    STA HUD_BUF+69
    LDA SCORE_B1
    LSR A
    LSR A
    LSR A
    LSR A
    CLC
    ADC #$10
    STA HUD_BUF+70
    LDA #$20
    STA HUD_BUF+71
    LDA SCORE_B1
    AND #$0F
    CLC
    ADC #$10
    STA HUD_BUF+72
    LDA #$20
    STA HUD_BUF+73
    LDA SCORE_B0
    LSR A
    LSR A
    LSR A
    LSR A
    CLC
    ADC #$10
    STA HUD_BUF+74
    LDA #$20
    STA HUD_BUF+75
    LDA SCORE_B0
    AND #$0F
    CLC
    ADC #$10
    STA HUD_BUF+76
    LDA #$20
    STA HUD_BUF+77

    ; Row 1: Superman Flight Bar at col 12 (offset 88) when HERO_ID == 0
    LDA HERO_ID
    BNE .no_flight_hud
    LDA #$26                ; 'F'
    STA HUD_BUF+88
    LDA #$28                ; Pal 2 green/cyan
    STA HUD_BUF+89
    LDA #$2C                ; 'L'
    STA HUD_BUF+90
    LDA #$28
    STA HUD_BUF+91
    LDA PFLIGHT_CD
    BEQ .draw_fuel
    ; Recharging: draw "WAIT" in red!
    LDX #92
    STX TW2
    LDX #StrWait
    STX TW0
    LDA #1
    STA T0
    LDX #92
    JSR WriteHudStr
    BRA .no_flight_hud
.draw_fuel:
    ; 4 bar segments (45 pts each -> 0..180)
    LDA PFLIGHT_FL
    STA T2
    LDX #92
    LDY #4
.bar_lp:
    LDA T2
    CMP #45
    BCC .chk_half
    SEC
    SBC #45
    STA T2
    LDA #68                 ; full block
    BRA .put_bar
.chk_half:
    CMP #20
    BCC .put_emp
    STZ T2
    LDA #67                 ; half block
    BRA .put_bar
.put_emp:
    STZ T2
    LDA #66                 ; empty block
.put_bar:
    STA HUD_BUF,X
    INX
    LDA #$28                ; Pal 2 green/cyan
    STA HUD_BUF,X
    INX
    DEY
    BNE .bar_lp
.no_flight_hud:
    LDA #1
    STA HUD_DIRTY
    RTS

; ----------------------------------------------------------------------------
; Add BCD points: A = points added to SCORE_B0 (tens/hundreds in BCD)
; ----------------------------------------------------------------------------
AddScoreB0:
    SED
    CLC
    ADC SCORE_B0
    STA SCORE_B0
    LDA SCORE_B1
    ADC #0
    STA SCORE_B1
    LDA SCORE_B2
    ADC #0
    STA SCORE_B2
    CLD
    RTS

AddScoreB1:
    SED
    CLC
    ADC SCORE_B1
    STA SCORE_B1
    LDA SCORE_B2
    ADC #0
    STA SCORE_B2
    CLD
    RTS

; ============================================================================
; TITLE SCREEN
; ============================================================================
EnterTitle:
    LDA #MODE_TITLE
    STA GAME_MODE
    STZ CAM_X_LO
    STZ CAM_X_HI
    ; Set sky blue backdrop
    LDA l:WorldSkies
    STA SKY_LO
    LDA l:WorldSkies+1
    STA SKY_HI
    LDA #1
    STA SKY_DIRTY

    ; Clear BG1 tilemap to transparent air via forced/direct or loop on VRAM
    ; (When called from Reset, VRAM is already 0; if called after game over, clear in forced blank!)
    LDA #$80
    STA INIDISP
    STA VMAIN
    LDX #VRAM_BG1MAP
    STX VMADDL
    STZ T0
    LDA #$09
    STA DMAP0
    LDA #$18
    STA BBAD0
    LDX #T0
    STX A1T0L
    STZ A1B0
    LDX #4096
    STX DAS0L
    LDA #$01
    STA MDMAEN

    JSR ClearHudBuf
    JSR ClearMsgBuf

    ; Center Title text inside MSG_BUF (rows 6..13 of BG3)
    ; Row 0 of MSG_BUF (= screen row 6, byte off 0): "SUPER DC BROS." (col 9 -> off 18)
    LDX #StrTitle
    STX TW0
    LDA #0
    STA T0
    LDX #18
    JSR WriteMsgStr

    ; Row 2 (= screen row 8, byte off 128): "16-BIT SNES EDITION" (col 6 -> off 140)
    LDX #StrSubTitle
    STX TW0
    LDA #2                  ; green/cyan
    STA T0
    LDX #140
    JSR WriteMsgStr

    ; Row 6 (= screen row 12, byte off 384): "PRESS START" (col 10 -> off 404)
    LDX #StrStart
    STX TW0
    LDA #1                  ; red/gold
    STA T0
    LDX #404
    JSR WriteMsgStr

    JSR UpdateTitleHeroLabel

    ; Push HUD & MSG immediately while blanked
    LDX #VRAM_BG3MAP+32
    STX VMADDL
    LDA #$01
    STA DMAP0
    LDA #$18
    STA BBAD0
    LDX #HUD_BUF
    STX A1T0L
    STZ A1B0
    LDX #128
    STX DAS0L
    LDA #$01
    STA MDMAEN

    LDX #$70C0
    STX VMADDL
    LDX #MSG_BUF
    STX A1T0L
    STZ A1B0
    LDX #512
    STX DAS0L
    LDA #$01
    STA MDMAEN

    ; Push sky color directly
    STZ CGADD
    LDA SKY_LO
    STA CGDATA
    LDA SKY_HI
    STA CGDATA
    STZ SKY_DIRTY
    STZ HUD_DIRTY
    STZ MSG_DIRTY
    LDA #$0F
    STA INIDISP
    RTS

UpdateTitleHeroLabel:
    ; Clear row 4 of MSG_BUF (byte offset 256..319)
    LDX #256
.cl:
    STZ MSG_BUF,X
    INX
    LDA #$20
    STA MSG_BUF,X
    INX
    CPX #320
    BNE .cl
    LDA HERO_ID
    ASL A
    REP #$20
    .a16
    AND #$00FF
    TAX
    LDA HeroNamePtrs,X
    STA TW0
    SEP #$20
    .a8
    LDA #0
    STA T0
    LDX #278                ; row 4, col 11
    JSR WriteMsgStr
    LDA #1
    STA MSG_DIRTY
    RTS

UpdateTitle:
    ; Scroll BG2 skyline slowly for dynamic live title screen!
    LDA FRAME_CNT
    AND #$01
    BNE .no_scroll
    REP #$20
    .a16
    INC CAM_X_LO
    LDA CAM_X_LO
    AND #$03FF
    STA CAM_X_LO
    SEP #$20
    .a8
.no_scroll:
    LDA JOY_NEW_H
    AND #JH_RIGHT
    BEQ .chk_left
    LDA HERO_ID
    INC A
    CMP #5
    BCC .set_hr
    LDA #0
.set_hr:
    STA HERO_ID
    JSR UpdateTitleHeroLabel
.chk_left:
    LDA JOY_NEW_H
    AND #JH_LEFT
    BEQ .chk_start
    LDA HERO_ID
    BNE .dec_hl
    LDA #5
.dec_hl:
    DEC A
    STA HERO_ID
    JSR UpdateTitleHeroLabel
.chk_start:
    LDA JOY_NEW_H
    AND #JH_START
    BEQ .done
    ; Start New Game at World 1-1!
    STZ WORLD_IDX
    STZ FLOWER_PWR
    STZ COINS_BCD
    STZ SCORE_B0
    STZ SCORE_B1
    STZ SCORE_B2
    LDA #3
    STA LIVES
    JSR LoadWorld
.done:
    RTS

; ============================================================================
; LEVEL LOADING
; ============================================================================
LoadWorld:
    LDA #$80
    STA INIDISP
    STZ NMITIMEN

    ; Clear BG1 message overlay
    JSR ClearMsgBuf

    ; Pick world source pointers (Bank 3)
    LDA WORLD_IDX
    CMP #1
    BEQ .w2
    CMP #2
    BEQ .w3
    ; World 0 (1-1)
    LDX #World1Grid
    STX TPTR
    LDA #^World1Grid
    STA TPTR_B
    LDX #World1Enemies
    STX TW0
    LDA #^World1Enemies
    STA T4
    LDA l:WorldSkies
    STA SKY_LO
    LDA l:WorldSkies+1
    STA SKY_HI
    BRA .copy_grid
.w2:
    LDX #World2Grid
    STX TPTR
    LDA #^World2Grid
    STA TPTR_B
    LDX #World2Enemies
    STX TW0
    LDA #^World2Enemies
    STA T4
    LDA l:WorldSkies+2
    STA SKY_LO
    LDA l:WorldSkies+3
    STA SKY_HI
    BRA .copy_grid
.w3:
    LDX #World3Grid
    STX TPTR
    LDA #^World3Grid
    STA TPTR_B
    LDX #World3Enemies
    STX TW0
    LDA #^World3Enemies
    STA T4
    LDA l:WorldSkies+4
    STA SKY_LO
    LDA l:WorldSkies+5
    STA SKY_HI

.copy_grid:
    ; Copy 1792 bytes (128x14) from Bank 3 -> WRAM $7E:2000
    LDX #0
.cg_loop:
    LDA [TPTR]
    STA l:LEVEL_RAM,X
    REP #$20
    .a16
    INC TPTR
    SEP #$20
    .a8
    INX
    CPX #1792
    BNE .cg_loop

    ; Update sky color immediately
    STZ CGADD
    LDA SKY_LO
    STA CGDATA
    LDA SKY_HI
    STA CGDATA
    STZ SKY_DIRTY

    ; Clear entities & load 8 enemies
    LDX #0
.clr_en:
    STZ ENEMIES,X
    INX
    CPX #128
    BNE .clr_en
    LDX #0
.clr_pr:
    STZ PROJS,X
    INX
    CPX #64
    BNE .clr_pr

    ; Enemy spawn pointer -> TPTR
    LDA TW0
    STA TPTR
    LDA TW0+1
    STA TPTR+1
    LDA T4
    STA TPTR_B
    LDX #0                  ; enemy struct offset (0, 16, 32...)
    LDY #0                  ; loop 0..7
.ld_en:
    PHY
    ; Read x_lo, x_hi, y_px, type
    LDY #3
    LDA [TPTR],Y
    BEQ .skip_en
    STA ENEMIES+1,X         ; type
    LDA #1
    STA ENEMIES+0,X         ; active
    LDY #0
    LDA [TPTR],Y
    STA ENEMIES+2,X         ; x_lo
    LDY #1
    LDA [TPTR],Y
    STA ENEMIES+3,X         ; x_hi
    LDY #2
    LDA [TPTR],Y
    STA ENEMIES+4,X         ; y_px
    STZ ENEMIES+5,X         ; dir = left
    LDA ENEMIES+1,X
    CMP #3                  ; Darkseid boss?
    BNE .norm_hp
    LDA #5                  ; 5 HP!
    BRA .set_hp
.norm_hp:
    LDA #1
.set_hp:
    STA ENEMIES+6,X         ; hp
    STZ ENEMIES+7,X
    STZ ENEMIES+8,X
    LDA #90
    STA ENEMIES+9,X         ; Darkseid Omega timer
.skip_en:
    PLY
    REP #$20
    .a16
    LDA TPTR
    CLC
    ADC #4
    STA TPTR
    TXA
    CLC
    ADC #16
    TAX
    SEP #$20
    .a8
    INY
    CPY #8
    BNE .ld_en

    ; Draw initial 32 metatile columns into BG1 VRAM (cols 0..31)
    STZ T7                  ; column counter 0..31
.init_cols:
    LDA T7
    JSR BuildColumnBuf
    ; Upload column directly to VRAM
    LDA #$81
    STA VMAIN
    LDX COL_VRAM_L
    STX VMADDL
    LDA #$01
    STA DMAP0
    LDA #$18
    STA BBAD0
    LDX #COL_L_BUF
    STX A1T0L
    STZ A1B0
    LDX #56
    STX DAS0L
    LDA #$01
    STA MDMAEN
    LDX COL_VRAM_L
    INX
    STX VMADDL
    LDX #COL_R_BUF
    STX A1T0L
    STZ A1B0
    LDX #56
    STX DAS0L
    LDA #$01
    STA MDMAEN
    INC T7
    LDA T7
    CMP #32
    BNE .init_cols

    LDA #$80
    STA VMAIN
    STZ COL_DIRTY

    ; Upload empty MSG_BUF to clear title text
    LDX #$70C0
    STX VMADDL
    LDA #$01
    STA DMAP0
    LDA #$18
    STA BBAD0
    LDX #MSG_BUF
    STX A1T0L
    STZ A1B0
    LDX #512
    STX DAS0L
    LDA #$01
    STA MDMAEN
    STZ MSG_DIRTY

    ; Reset Player
    LDA #48
    STA PX_LO
    STZ PX_HI
    STZ PX_SUB
    LDA #176                ; Standing on ground row 12 (12*16 - 16 = 176)
    STA PY_LO
    STZ PY_SUB
    STZ PVX_LO
    STZ PVX_HI
    STZ PVY_LO
    STZ PVY_HI
    STZ PFACING
    LDA #1
    STA PON_GROUND
    STZ PINVULN
    LDA #1
    STA PDOUBLE_JMP
    STZ PFIRE_CD
    LDA #180
    STA PFLIGHT_FL
    STZ PFLIGHT_CD
    STZ PANIM

    STZ CAM_X_LO
    STZ CAM_X_HI
    STZ LAST_SCOL
    STZ PATCH_FLAG

    JSR RefreshHud
    ; Push HUD directly during blank
    LDX #VRAM_BG3MAP+32
    STX VMADDL
    LDX #HUD_BUF
    STX A1T0L
    STZ A1B0
    LDX #128
    STX DAS0L
    LDA #$01
    STA MDMAEN
    STZ HUD_DIRTY

    LDA #MODE_PLAY
    STA GAME_MODE

    LDA RDNMI
    LDA #$81
    STA NMITIMEN
    LDA #$0F
    STA INIDISP
    RTS

; ----------------------------------------------------------------------------
; BuildColumnBuf: A = metatile col (0..127)
; Writes 28 tilemap words to COL_L_BUF and COL_R_BUF, sets COL_VRAM_L/H
; ----------------------------------------------------------------------------
BuildColumnBuf:
    STA T0                  ; col (0..127)
    ; Compute VRAM base: ((col >> 4) & 1) * $0400 + (col & 15) * 2 + $6000
    AND #$10
    BEQ .nt0
    LDX #$6400
    BRA .nt_ok
.nt0:
    LDX #$6000
.nt_ok:
    STX COL_VRAM_L
    LDA T0
    AND #$0F
    ASL A
    REP #$20
    .a16
    AND #$00FF
    CLC
    ADC COL_VRAM_L
    STA COL_VRAM_L
    SEP #$20
    .a8

    ; Loop rows 0..13
    STZ T1                  ; row index
    LDY #0                  ; output byte index (0,4,8..52)
.row_lp:
    ; Grid index = (row << 7) | col
    LDA T1
    REP #$20
    .a16
    AND #$00FF
    XBA
    LSR A                   ; row * 128
    STA TW0
    LDA T0
    AND #$00FF
    ORA TW0
    TAX
    LDA l:LEVEL_RAM,X
    AND #$00FF
    ASL A
    ASL A
    ASL A                   ; metatile_id * 8
    TAX
    ; TL -> COL_L[y], TR -> COL_R[y], BL -> COL_L[y+2], BR -> COL_R[y+2]
    LDA l:MetatileData,X
    STA COL_L_BUF,Y
    LDA l:MetatileData+2,X
    STA COL_R_BUF,Y
    LDA l:MetatileData+4,X
    STA COL_L_BUF+2,Y
    LDA l:MetatileData+6,X
    STA COL_R_BUF+2,Y
    SEP #$20
    .a8
    INY
    INY
    INY
    INY
    INC T1
    LDA T1
    CMP #LEVEL_H
    BNE .row_lp
    RTS

; ----------------------------------------------------------------------------
; ReadMetatile: TW0 = pixel X (16-bit), T0 = pixel Y (8-bit)
; Returns A = metatile id at (X>>4, Y>>4), T2 = col, T3 = row
; ----------------------------------------------------------------------------
ReadMetatile:
    ; col = TW0 >> 4
    REP #$20
    .a16
    LDA TW0
    CMP #2048
    BCC .x_ok
    SEP #$20
    .a8
    LDA #0
    RTS
.x_ok:
    LSR A
    LSR A
    LSR A
    LSR A
    SEP #$20
    .a8
    STA T2                  ; col (0..127)
    LDA T0
    LSR A
    LSR A
    LSR A
    LSR A
    CMP #LEVEL_H
    BCC .y_ok
    LDA #0
    RTS
.y_ok:
    STA T3                  ; row (0..13)
    REP #$20
    .a16
    AND #$00FF
    XBA
    LSR A                   ; row * 128
    STA TW1
    LDA T2
    AND #$00FF
    ORA TW1
    TAX
    SEP #$20
    .a8
    LDA l:LEVEL_RAM,X
    RTS

; IsSolidTile: A = metatile id -> Carry set if solid, clear if passable
IsSolidTile:
    CMP #0
    BEQ .pass
    CMP #12                 ; flagpole shaft
    BEQ .pass
    CMP #13                 ; flagpole top
    BEQ .pass
    CMP #14                 ; castle decorative wall
    BEQ .pass
    CMP #15                 ; castle door
    BEQ .pass
    CMP #16                 ; castle top
    BEQ .pass
    CMP #17                 ; floating coin
    BEQ .pass
    CMP #22                 ; lava top
    BEQ .pass
    CMP #23                 ; lava fill
    BEQ .pass
    CMP #24                 ; golden axe
    BEQ .pass
    SEC
    RTS
.pass:
    CLC
    RTS

; QueueMetatilePatch: T2 = col, T3 = row, A = new metatile id
QueueMetatilePatch:
    STA PATCH_MT
    ; Update WRAM grid first
    REP #$20
    .a16
    LDA T3
    AND #$00FF
    XBA
    LSR A
    STA TW1
    LDA T2
    AND #$00FF
    ORA TW1
    TAX
    SEP #$20
    .a8
    LDA PATCH_MT
    STA l:LEVEL_RAM,X

    ; Compute BG1 VRAM TL word address
    LDA T2
    AND #$10
    BEQ .p_nt0
    LDX #$6400
    BRA .p_nt_ok
.p_nt0:
    LDX #$6000
.p_nt_ok:
    STX PATCH_ADR_L
    ; + row * 64 + (col & 15) * 2
    LDA T3
    REP #$20
    .a16
    AND #$00FF
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A                   ; row * 64
    CLC
    ADC PATCH_ADR_L
    STA PATCH_ADR_L
    LDA T2
    AND #$000F
    ASL A
    CLC
    ADC PATCH_ADR_L
    STA PATCH_ADR_L
    SEP #$20
    .a8
    LDA #1
    STA PATCH_FLAG
    RTS

; ============================================================================
; GAMEPLAY UPDATE
; ============================================================================
UpdatePlay:
    ; Start = Pause
    LDA JOY_NEW_H
    AND #JH_START
    BEQ .no_pause
    LDA #MODE_PAUSE
    STA GAME_MODE
    JSR ClearMsgBuf
    LDX #StrPaused
    STX TW0
    LDA #0
    STA T0
    LDX #218                ; row 3, col 13
    JSR WriteMsgStr
    LDA #1
    STA MSG_DIRTY
    RTS
.no_pause:

    ; L / R / Select = Live Hero Swap!
    LDA JOY_NEW_L
    AND #JL_R
    BNE .swap_next
    LDA JOY_NEW_H
    AND #JH_SEL
    BNE .swap_next
    LDA JOY_NEW_L
    AND #JL_L
    BEQ .no_swap
    LDA HERO_ID
    BNE .dec_h
    LDA #5
.dec_h:
    DEC A
    STA HERO_ID
    JSR RefreshHud
    BRA .no_swap
.swap_next:
    LDA HERO_ID
    INC A
    CMP #5
    BCC .set_h
    LDA #0
.set_h:
    STA HERO_ID
    JSR RefreshHud
.no_swap:

    ; Timers
    LDA PINVULN
    BEQ .no_inv
    DEC PINVULN
.no_inv:
    LDA PFIRE_CD
    BEQ .no_fcd
    DEC PFIRE_CD
.no_fcd:

    ; Superman strict 4-second flight recharge cooldown
    LDA PFLIGHT_CD
    BEQ .chk_refill
    DEC PFLIGHT_CD
    BNE .cd_hud
    LDA #180                ; Fully recharged after 4 seconds!
    STA PFLIGHT_FL
.cd_hud:
    LDA FRAME_CNT
    AND #$0F
    BNE .no_cd_hud
    LDA HERO_ID
    BNE .no_cd_hud
    JSR RefreshHud
.no_cd_hud:
    BRA .after_flight_tmr
.chk_refill:
    LDA PON_GROUND
    BEQ .after_flight_tmr
    LDA PFLIGHT_FL
    CMP #180
    BCS .after_flight_tmr
    CLC
    ADC #2
    CMP #180
    BCC .st_fl
    LDA #180
.st_fl:
    STA PFLIGHT_FL
    LDA FRAME_CNT
    AND #$07
    BNE .after_flight_tmr
    LDA HERO_ID
    BNE .after_flight_tmr
    JSR RefreshHud
.after_flight_tmr:

    ; --- Horizontal Input ---
    ; Base speed: Flash=$0240, others=$0180; hold Y = +$0080 boost
    REP #$20
    .a16
    LDA HERO_ID
    AND #$00FF
    CMP #3
    BNE .spd_norm
    LDA #$0240
    BRA .spd_y
.spd_norm:
    LDA #$0180
.spd_y:
    STA TW2                 ; speed magnitude
    SEP #$20
    .a8
    LDA JOY_CUR_H
    AND #JH_Y
    BEQ .no_spd_boost
    REP #$20
    .a16
    LDA TW2
    CLC
    ADC #$0080
    STA TW2
    SEP #$20
    .a8
.no_spd_boost:

    LDA JOY_CUR_H
    AND #JH_RIGHT
    BEQ .chk_mv_left
    STZ PFACING
    REP #$20
    .a16
    LDA TW2
    STA PVX_LO
    SEP #$20
    .a8
    INC PANIM
    BRA .mv_done
.chk_mv_left:
    LDA JOY_CUR_H
    AND #JH_LEFT
    BEQ .mv_stop
    LDA #1
    STA PFACING
    REP #$20
    .a16
    LDA #$0000
    SEC
    SBC TW2
    STA PVX_LO
    SEP #$20
    .a8
    INC PANIM
    BRA .mv_done
.mv_stop:
    STZ PVX_LO
    STZ PVX_HI
.mv_done:

    ; --- Jump Input (B or A) ---
    LDA JOY_NEW_H
    AND #JH_B
    BNE .want_jmp
    LDA JOY_NEW_L
    AND #JL_A
    BEQ .no_jmp_press
.want_jmp:
    LDA PON_GROUND
    BEQ .chk_djmp
    ; Variable-arc super jump: -$0560 clears 4-tile pipes cleanly!
    REP #$20
    .a16
    LDA #$FAA0              ; -$0560
    STA PVY_LO
    SEP #$20
    .a8
    STZ PON_GROUND
    BRA .no_jmp_press
.chk_djmp:
    ; Batman double jump!
    LDA HERO_ID
    CMP #1
    BNE .no_jmp_press
    LDA PDOUBLE_JMP
    BEQ .no_jmp_press
    STZ PDOUBLE_JMP
    REP #$20
    .a16
    LDA #$FB00              ; -$0500
    STA PVY_LO
    SEP #$20
    .a8
.no_jmp_press:

    ; --- Superman Mid-Air Flight (Timer + 4s Cooldown) ---
    LDA HERO_ID
    BNE .no_fly
    LDA PON_GROUND
    BNE .no_fly
    LDA PFLIGHT_CD
    BNE .no_fly
    LDA PFLIGHT_FL
    BEQ .no_fly
    LDA JOY_CUR_H
    AND #JH_B
    BNE .do_fly
    LDA JOY_CUR_L
    AND #JL_A
    BEQ .no_fly
.do_fly:
    ; Only override once past peak or holding upward
    LDA PVY_HI
    BMI .chk_fly_hold
    BRA .engage_fly
.chk_fly_hold:
    CMP #$FE
    BCC .no_fly
.engage_fly:
    REP #$20
    .a16
    LDA #$FED0              ; gentle upward hover -$0130
    STA PVY_LO
    SEP #$20
    .a8
    DEC PFLIGHT_FL
    BNE .fly_hud
    ; Fuel depleted! Lock out for 4 full seconds (240 frames)
    LDA #240
    STA PFLIGHT_CD
    JSR RefreshHud
    BRA .no_fly
.fly_hud:
    LDA FRAME_CNT
    AND #$07
    BNE .no_fly
    JSR RefreshHud
.no_fly:

    ; Variable jump cut on release
    LDA JOY_CUR_H
    AND #JH_B
    BNE .grav
    LDA JOY_CUR_L
    AND #JL_A
    BNE .grav
    REP #$20
    .a16
    LDA PVY_LO
    BPL .grav_sep
    CMP #$FE80              ; faster than -$0180?
    BCS .grav_sep
    LDA #$FE80
    STA PVY_LO
.grav_sep:
    SEP #$20
    .a8

.grav:
    ; Gravity +$0030
    REP #$20
    .a16
    LDA PVY_LO
    CLC
    ADC #$0030
    BMI .g_ok
    CMP #$0480              ; terminal fall speed
    BCC .g_ok
    LDA #$0480
.g_ok:
    STA PVY_LO
    SEP #$20
    .a8

    ; --- Move X + Solid Wall Collision ---
    REP #$20
    .a16
    LDA PX_SUB
    AND #$00FF
    CLC
    ADC PVX_LO
    SEP #$20
    .a8
    STA PX_SUB
    XBA
    ; Signed extend AL (integer delta) into 16-bit A, then add to PX_LO/HI
    BPL .dx_pos
    REP #$20
    .a16
    ORA #$FF00
    BRA .dx_add
.dx_pos:
    REP #$20
    .a16
    AND #$00FF
.dx_add:
    CLC
    ADC PX_LO
    BMI .clamp_x0
    CMP #2024
    BCC .x_st
    LDA #2024
    BRA .x_st
.clamp_x0:
    LDA #0
.x_st:
    STA PX_LO
    SEP #$20
    .a8

    ; Wall check (leading edge at mid height PY+8)
    LDA PY_LO
    CLC
    ADC #8
    STA T0
    LDA PFACING
    BNE .chk_wl
    ; Right edge: PX+13
    REP #$20
    .a16
    LDA PX_LO
    CLC
    ADC #13
    STA TW0
    SEP #$20
    .a8
    JSR ReadMetatile
    JSR IsSolidTile
    BCC .x_col_done
    ; Snap left of wall: col*16 - 14
    LDA T2
    REP #$20
    .a16
    AND #$00FF
    ASL A
    ASL A
    ASL A
    ASL A
    SEC
    SBC #14
    STA PX_LO
    SEP #$20
    .a8
    BRA .x_col_done
.chk_wl:
    ; Left edge: PX+2
    REP #$20
    .a16
    LDA PX_LO
    CLC
    ADC #2
    STA TW0
    SEP #$20
    .a8
    JSR ReadMetatile
    JSR IsSolidTile
    BCC .x_col_done
    LDA T2
    INC A
    REP #$20
    .a16
    AND #$00FF
    ASL A
    ASL A
    ASL A
    ASL A
    SEC
    SBC #2
    STA PX_LO
    SEP #$20
    .a8
.x_col_done:

    ; --- Move Y + Floor / Ceiling Collision ---
    REP #$20
    .a16
    LDA PY_SUB
    AND #$00FF
    CLC
    ADC PVY_LO
    SEP #$20
    .a8
    STA PY_SUB
    XBA
    CLC
    ADC PY_LO
    STA PY_LO

    ; Fell in pit? (wrapped past 220 or < 16 while falling)
    CMP #220
    BCC .y_ok
    JSR LoseLife
    RTS
.y_ok:

    ; Check ceiling when ascending (PVY_HI negative)
    LDA PVY_HI
    BPL .chk_floor
    LDA PY_LO
    CLC
    ADC #2
    STA T0
    REP #$20
    .a16
    LDA PX_LO
    CLC
    ADC #8
    STA TW0
    SEP #$20
    .a8
    JSR ReadMetatile
    JSR IsSolidTile
    BCC .no_ceil
    JSR BumpBlock
    ; Bounce down below block
    LDA T3
    INC A
    ASL A
    ASL A
    ASL A
    ASL A
    STA PY_LO
    STZ PVY_LO
    STZ PVY_HI
.no_ceil:
    STZ PON_GROUND
    JMP .y_col_done

.chk_floor:
    ; Check left foot (PX+4, PY+16) and right foot (PX+11, PY+16)
    LDA PY_LO
    CLC
    ADC #16
    STA T0
    REP #$20
    .a16
    LDA PX_LO
    CLC
    ADC #4
    STA TW0
    SEP #$20
    .a8
    JSR ReadMetatile
    JSR IsSolidTile
    BCS .landed
    REP #$20
    .a16
    LDA PX_LO
    CLC
    ADC #11
    STA TW0
    SEP #$20
    .a8
    JSR ReadMetatile
    JSR IsSolidTile
    BCS .landed
    STZ PON_GROUND
    BRA .y_col_done
.landed:
    LDA T3
    DEC A
    ASL A
    ASL A
    ASL A
    ASL A
    STA PY_LO
    STZ PY_SUB
    STZ PVY_LO
    STZ PVY_HI
    LDA #1
    STA PON_GROUND
    STA PDOUBLE_JMP
.y_col_done:

    ; --- Collect Coin / Flagpole / Lava / Axe ---
    LDA PY_LO
    CLC
    ADC #8
    STA T0
    REP #$20
    .a16
    LDA PX_LO
    CLC
    ADC #8
    STA TW0
    SEP #$20
    .a8
    JSR ReadMetatile
    CMP #17                 ; Floating Coin!
    BNE .chk_flag
    LDA #0
    JSR QueueMetatilePatch
    JSR CollectCoin
    BRA .after_trig
.chk_flag:
    CMP #12                 ; Flagpole shaft
    BEQ .do_clear
    CMP #13                 ; Flagpole top
    BEQ .do_clear
    CMP #24                 ; Golden Axe (World 1-4!)
    BEQ .do_clear
    CMP #22                 ; Lava!
    BNE .after_trig
    JSR LoseLife
    RTS
.do_clear:
    JSR StartStageClear
    RTS
.after_trig:

    ; --- Hero Special Power (Y or X button) ---
    LDA JOY_NEW_H
    AND #JH_Y
    BNE .do_fire
    LDA JOY_NEW_L
    AND #JL_X
    BEQ .no_fire
.do_fire:
    JSR FireHeroPower
.no_fire:

    ; --- Update Camera & Stream New Columns ---
    REP #$20
    .a16
    LDA PX_LO
    SEC
    SBC #104
    BMI .cam_done
    CMP CAM_X_LO
    BCC .cam_done
    CMP #CAM_MAX_X
    BCC .cam_st
    LDA #CAM_MAX_X
.cam_st:
    STA CAM_X_LO
.cam_done:
    SEP #$20
    .a8

    ; Check if camera crossed into a new metatile column
    REP #$20
    .a16
    LDA CAM_X_LO
    LSR A
    LSR A
    LSR A
    LSR A
    SEP #$20
    .a8
    CMP LAST_SCOL
    BEQ .no_stream
    BCC .no_stream
    STA LAST_SCOL
    CLC
    ADC #17
    CMP #LEVEL_W
    BCS .no_stream
    JSR BuildColumnBuf
    LDA #1
    STA COL_DIRTY
.no_stream:

    ; --- Update Projectiles & Enemies ---
    JSR UpdateProjectiles
    JSR UpdateEnemies
    RTS

CollectCoin:
    SED
    LDA COINS_BCD
    CLC
    ADC #1
    STA COINS_BCD
    CLD
    LDA #$50
    JSR AddScoreB0
    JSR RefreshHud
    RTS

BumpBlock:
    ; A = hit metatile id, T2 = col, T3 = row
    CMP #4                  ; ? Coin Block
    BNE .chk_flw
    LDA #6                  ; Used block
    JSR QueueMetatilePatch
    JSR CollectCoin
    RTS
.chk_flw:
    CMP #5                  ; ? Flower Block (2x Superpower!)
    BNE .chk_brk
    LDA #6
    JSR QueueMetatilePatch
    LDA #1
    STA FLOWER_PWR
    LDA #$02
    JSR AddScoreB1          ; +200 points!
    JSR RefreshHud
    RTS
.chk_brk:
    CMP #3                  ; Brick Block
    BEQ .break
    CMP #19                 ; Underground Brick
    BNE .done
.break:
    LDA #0
    JSR QueueMetatilePatch
    LDA #$25
    JSR AddScoreB0
    JSR RefreshHud
.done:
    RTS

; ----------------------------------------------------------------------------
; FireHeroPower: Spawns hero signature projectile in first free PROJS slot
; ----------------------------------------------------------------------------
FireHeroPower:
    LDA PFIRE_CD
    BEQ .cd_ok
    RTS
.cd_ok:
    ; Find free slot
    LDX #0
.find:
    LDA PROJS+0,X
    BEQ .got
    REP #$20
    .a16
    TXA
    CLC
    ADC #16
    TAX
    SEP #$20
    .a8
    CPX #64
    BNE .find
    RTS
.got:
    LDA #1
    STA PROJS+0,X           ; active
    STA PROJS+9,X           ; friendly = 1
    LDA HERO_ID
    CLC
    ADC #$80                ; $80=SM green laser, $81=Batarang, $82=Lasso, $83=Bolt, $84=Ring
    STA PROJS+1,X
    LDA HERO_ID
    STA PROJS+7,X           ; OBJ pal = HERO_ID (0..4)
    LDA PX_LO
    STA PROJS+2,X
    LDA PX_HI
    STA PROJS+3,X
    LDA PY_LO
    CLC
    ADC #4
    STA PROJS+4,X
    LDA PFACING
    STA PROJS+5,X
    LDA #42
    STA PROJS+6,X           ; lifetime frames
    ; Flower 2x Superpower!
    LDA FLOWER_PWR
    BEQ .norm_pwr
    LDA #6                  ; 2x faster!
    STA PROJS+8,X
    LDA #64                 ; longer reach!
    STA PROJS+6,X
    LDA #10                 ; 2x rapid fire!
    STA PFIRE_CD
    RTS
.norm_pwr:
    LDA #4
    STA PROJS+8,X
    LDA #20
    STA PFIRE_CD
    RTS

UpdateProjectiles:
    LDX #0
.loop:
    LDA PROJS+0,X
    BNE .active
    JMP .next
.active:
    DEC PROJS+6,X
    BNE .move
    STZ PROJS+0,X
    JMP .next
.move:
    LDA PROJS+5,X           ; 0=right, 1=left
    BNE .mv_l
    REP #$20
    .a16
    LDA PROJS+8,X
    AND #$00FF
    CLC
    ADC PROJS+2,X
    STA PROJS+2,X
    SEP #$20
    .a8
    BRA .chk_hit
.mv_l:
    REP #$20
    .a16
    LDA PROJS+8,X
    AND #$00FF
    STA TW2
    LDA PROJS+2,X
    SEC
    SBC TW2
    BCS .sl_ok
    LDA #0
.sl_ok:
    STA PROJS+2,X
    SEP #$20
    .a8
.chk_hit:
    ; If friendly, check hit against all active enemies
    LDA PROJS+9,X
    BEQ .chk_hit_player
    PHX
    LDY #0                  ; enemy offset
.en_lp:
    LDA ENEMIES+0,Y
    BEQ .en_next
    ; |proj_x - en_x| < 14 and |proj_y - en_y| < 16
    REP #$20
    .a16
    LDA PROJS+2,X
    SEC
    SBC ENEMIES+2,Y
    BPL .dxp
    EOR #$FFFF
    INC A
.dxp:
    CMP #14
    SEP #$20
    .a8
    BCS .en_next
    LDA PROJS+4,X
    SEC
    SBC ENEMIES+4,Y
    BPL .dyp
    EOR #$FF
    INC A
.dyp:
    CMP #18
    BCS .en_next
    ; HIT!
    STZ PROJS+0,X
    LDA ENEMIES+6,Y
    DEC A
    STA ENEMIES+6,Y
    BNE .hit_boss
    LDA #0
    STA ENEMIES+0,Y
    LDA #$01
    JSR AddScoreB1          ; +100 pts!
    JSR RefreshHud
.hit_boss:
    PLX
    JMP .next
.en_next:
    REP #$20
    .a16
    TYA
    CLC
    ADC #16
    TAY
    SEP #$20
    .a8
    CPY #128
    BNE .en_lp
    PLX
    BRA .next
.chk_hit_player:
    ; Enemy Omega beam vs player
    REP #$20
    .a16
    LDA PROJS+2,X
    SEC
    SBC PX_LO
    BPL .pdx
    EOR #$FFFF
    INC A
.pdx:
    CMP #12
    SEP #$20
    .a8
    BCS .next
    LDA PROJS+4,X
    SEC
    SBC PY_LO
    BPL .pdy
    EOR #$FF
    INC A
.pdy:
    CMP #14
    BCS .next
    STZ PROJS+0,X
    PHX
    JSR DamagePlayer
    PLX
    RTS
.next:
    REP #$20
    .a16
    TXA
    CLC
    ADC #16
    TAX
    SEP #$20
    .a8
    CPX #64
    BEQ .done
    JMP .loop
.done:
    RTS

UpdateEnemies:
    LDX #0
.loop:
    LDA ENEMIES+0,X
    BNE .act
    JMP .next
.act:
    INC ENEMIES+7,X
    ; Patrol movement every 2 frames
    LDA FRAME_CNT
    AND #$01
    BNE .chk_omega
    LDA ENEMIES+5,X         ; 0=left, 1=right
    BNE .move_r
    REP #$20
    .a16
    LDA ENEMIES+2,X
    DEC A
    STA ENEMIES+2,X
    SEP #$20
    .a8
    ; Check wall/edge left
    LDA ENEMIES+4,X
    CLC
    ADC #8
    STA T0
    REP #$20
    .a16
    LDA ENEMIES+2,X
    STA TW0
    SEP #$20
    .a8
    PHX
    JSR ReadMetatile
    PLX
    JSR IsSolidTile
    BCC .chk_omega
    LDA #1
    STA ENEMIES+5,X
    BRA .chk_omega
.move_r:
    REP #$20
    .a16
    LDA ENEMIES+2,X
    INC A
    STA ENEMIES+2,X
    SEP #$20
    .a8
    LDA ENEMIES+4,X
    CLC
    ADC #8
    STA T0
    REP #$20
    .a16
    LDA ENEMIES+2,X
    CLC
    ADC #15
    STA TW0
    SEP #$20
    .a8
    PHX
    JSR ReadMetatile
    PLX
    JSR IsSolidTile
    BCC .chk_omega
    STZ ENEMIES+5,X
.chk_omega:
    ; Darkseid fires red Omega Beam periodically!
    LDA ENEMIES+1,X
    CMP #3
    BNE .chk_pcol
    DEC ENEMIES+9,X
    BNE .chk_pcol
    LDA #110
    STA ENEMIES+9,X
    PHX
    JSR SpawnOmegaBeam
    PLX
.chk_pcol:
    ; Check collision with Player
    REP #$20
    .a16
    LDA ENEMIES+2,X
    SEC
    SBC PX_LO
    BPL .edx
    EOR #$FFFF
    INC A
.edx:
    CMP #13
    SEP #$20
    .a8
    BCS .next
    LDA ENEMIES+4,X
    SEC
    SBC PY_LO
    BPL .edy
    EOR #$FF
    INC A
.edy:
    CMP #14
    BCS .next
    ; Stomp check: player falling & above enemy center!
    LDA PVY_HI
    BMI .hurt
    LDA PY_LO
    CMP ENEMIES+4,X
    BCS .hurt
    ; Stomped! Bounce player & hurt enemy
    REP #$20
    .a16
    LDA #$FC80
    STA PVY_LO
    SEP #$20
    .a8
    DEC ENEMIES+6,X
    BNE .next
    STZ ENEMIES+0,X
    PHX
    LDA #$01
    JSR AddScoreB1
    JSR RefreshHud
    PLX
    BRA .next
.hurt:
    JSR DamagePlayer
    RTS
.next:
    REP #$20
    .a16
    TXA
    CLC
    ADC #16
    TAX
    SEP #$20
    .a8
    CPX #128
    BCS .done
    JMP .loop
.done:
    RTS

; X = Darkseid enemy slot
SpawnOmegaBeam:
    LDY #0
.find:
    LDA PROJS+0,Y
    BEQ .got
    REP #$20
    .a16
    TYA
    CLC
    ADC #16
    TAY
    SEP #$20
    .a8
    CPY #64
    BNE .find
    RTS
.got:
    LDA #1
    STA PROJS+0,Y
    LDA #0
    STA PROJS+9,Y           ; enemy projectile
    LDA #$85                ; Omega Beam tile
    STA PROJS+1,Y
    LDA #7                  ; Pal 7 (Darkseid red/orange)
    STA PROJS+7,Y
    LDA ENEMIES+2,X
    STA PROJS+2,Y
    LDA ENEMIES+3,X
    STA PROJS+3,Y
    LDA ENEMIES+4,X
    CLC
    ADC #4
    STA PROJS+4,Y
    LDA #1                  ; fire left toward hero
    STA PROJS+5,Y
    LDA #90
    STA PROJS+6,Y
    LDA #3
    STA PROJS+8,Y
    RTS

DamagePlayer:
    LDA PINVULN
    BEQ .can_hit
    RTS
.can_hit:
    LDA FLOWER_PWR
    BEQ .lose
    STZ FLOWER_PWR
    LDA #60
    STA PINVULN
    JSR RefreshHud
    RTS
.lose:
    JSR LoseLife
    RTS

LoseLife:
    DEC LIVES
    BEQ .game_over
    JSR LoadWorld
    RTS
.game_over:
    LDA #MODE_OVER
    STA GAME_MODE
    LDA #120
    STA STATE_TMR
    JSR ClearMsgBuf
    LDX #StrGameOver
    STX TW0
    LDA #1
    STA T0
    LDX #214
    JSR WriteMsgStr
    LDA #1
    STA MSG_DIRTY
    JSR RefreshHud
    RTS

StartStageClear:
    LDA #MODE_CLEAR
    STA GAME_MODE
    LDA #100
    STA STATE_TMR
    LDA #$05
    JSR AddScoreB1          ; +500 stage clear bonus!
    JSR RefreshHud
    JSR ClearMsgBuf
    LDX #StrClear
    STX TW0
    LDA #2
    STA T0
    LDX #212
    JSR WriteMsgStr
    LDA #1
    STA MSG_DIRTY
    RTS

UpdatePause:
    LDA JOY_NEW_H
    AND #JH_START
    BEQ .done
    JSR ClearMsgBuf
    LDA #1
    STA MSG_DIRTY
    LDA #MODE_PLAY
    STA GAME_MODE
.done:
    RTS

UpdateClear:
    DEC STATE_TMR
    BNE .done
    INC WORLD_IDX
    LDA WORLD_IDX
    CMP #3
    BCC .next_w
    ; Victory! Beat Darkseid!
    LDA #MODE_WIN
    STA GAME_MODE
    LDA #200
    STA STATE_TMR
    JSR ClearMsgBuf
    LDX #StrVictory
    STX TW0
    LDA #0
    STA T0
    LDX #206
    JSR WriteMsgStr
    LDA #1
    STA MSG_DIRTY
    RTS
.next_w:
    JSR LoadWorld
.done:
    RTS

UpdateEndScreen:
    LDA JOY_NEW_H
    AND #JH_START
    BEQ .wait
    JSR EnterTitle
    RTS
.wait:
    DEC STATE_TMR
    BNE .done
    JSR EnterTitle
.done:
    RTS

; ============================================================================
; OAM SPRITE BUILDER
; ============================================================================
BuildOam:
    ; Hide all 128 sprites off-screen (Y = $E0) and zero high table
    LDX #0
.clr_m:
    STZ OAM_BUF,X           ; X
    LDA #$E0
    STA OAM_BUF+1,X         ; Y = off-screen
    STZ OAM_BUF+2,X
    STZ OAM_BUF+3,X
    INX
    INX
    INX
    INX
    CPX #512
    BNE .clr_m
    LDX #0
.clr_h:
    STZ OAM_HI_BUF,X
    INX
    CPX #32
    BNE .clr_h

    STZ OAM_IDX
    LDA GAME_MODE
    CMP #MODE_TITLE
    BNE .play_oam

    ; --- Title Screen: draw all 5 Justice League heroes + bouncing cursor ---
    STZ T7                  ; hero i = 0..4
.t_lp:
    ; screen X = 48 + i*36
    LDA T7
    TAX
    LDA TitleHeroX,X
    STA T0                  ; sx
    ; Bounce selected hero slightly!
    LDA T7
    CMP HERO_ID
    BNE .no_bounce
    LDA FRAME_CNT
    AND #$10
    BEQ .b_up
    LDA #138
    BRA .set_ty
.b_up:
    LDA #134
    BRA .set_ty
.no_bounce:
    LDA #140
.set_ty:
    STA T1                  ; sy
    ; tile = HeroBaseTile[i] (idle frame)
    LDA T7
    TAX
    LDA HeroBaseTile,X
    STA T2
    LDA T7                  ; pal = i
    ASL A                   ; attr = (pal<<1) | ($20 prio 2)
    ORA #$20
    STA T3
    LDA #1                  ; 16x16 large
    STA T4
    JSR EmitOam

    ; Draw bouncing gold arrow above selected hero
    LDA T7
    CMP HERO_ID
    BNE .t_next
    LDA FRAME_CNT
    LSR A
    LSR A
    AND #$03
    CLC
    ADC #114
    STA T1
    LDA #$2E                ; Cursor chevron tile
    STA T2
    LDA #$2C                ; Pal 6 (gold) + prio 2
    STA T3
    LDA #1
    STA T4
    JSR EmitOam
.t_next:
    INC T7
    LDA T7
    CMP #5
    BNE .t_lp
    RTS

.play_oam:
    ; 1. Player Sprite (blink during invulnerability)
    LDA PINVULN
    AND #$04
    BNE .skip_player
    REP #$20
    .a16
    LDA PX_LO
    SEC
    SBC CAM_X_LO
    SEP #$20
    .a8
    STA T0                  ; sx
    LDA PY_LO
    STA T1                  ; sy
    ; Pick tile pose: Idle (+0), Run (+2), Jump/Fly (+4)
    LDA HERO_ID
    TAX
    LDA HeroBaseTile,X
    STA T2
    LDA PON_GROUND
    BNE .chk_run
    LDA T2
    CLC
    ADC #4                  ; jump/fly pose
    STA T2
    BRA .pose_ok
.chk_run:
    LDA PVX_LO
    ORA PVX_HI
    BEQ .pose_ok
    LDA PANIM
    AND #$08
    BEQ .pose_ok
    LDA T2
    CLC
    ADC #2                  ; run stride pose
    STA T2
.pose_ok:
    LDA HERO_ID
    ASL A                   ; palette (0..4) << 1
    ORA #$20                ; priority 2 (above BG1 & BG2, under BG3!)
    STA T3
    LDA PFACING
    BEQ .no_hflip
    LDA T3
    ORA #$40                ; H-flip bit!
    STA T3
.no_hflip:
    LDA #1                  ; 16x16 large
    STA T4
    JSR EmitOam
.skip_player:

    ; 2. Active Projectiles (8x8 small)
    LDX #0
.p_lp:
    LDA PROJS+0,X
    BEQ .p_next
    REP #$20
    .a16
    LDA PROJS+2,X
    SEC
    SBC CAM_X_LO
    CMP #256
    SEP #$20
    .a8
    BCS .p_next
    STA T0
    LDA PROJS+4,X
    STA T1
    LDA PROJS+1,X
    STA T2
    LDA PROJS+7,X
    ASL A
    ORA #$20
    STA T3
    LDA PROJS+5,X
    BEQ .p_nofl
    LDA T3
    ORA #$40
    STA T3
.p_nofl:
    STZ T4                  ; 8x8 small!
    PHX
    JSR EmitOam
    PLX
.p_next:
    REP #$20
    .a16
    TXA
    CLC
    ADC #16
    TAX
    SEP #$20
    .a8
    CPX #64
    BNE .p_lp

    ; 3. Active Enemies (16x16; Darkseid is stacked 16x32!)
    LDX #0
.e_lp:
    LDA ENEMIES+0,X
    BEQ .e_next
    REP #$20
    .a16
    LDA ENEMIES+2,X
    SEC
    SBC CAM_X_LO
    CMP #256
    SEP #$20
    .a8
    BCS .e_next
    STA T0
    LDA ENEMIES+4,X
    STA T1
    LDA ENEMIES+1,X
    CMP #3                  ; Darkseid Boss?
    BEQ .draw_darkseid
    CMP #2                  ; Lex-Bot Koopa?
    BEQ .draw_koopa
    ; Goomba ($46 / $48)
    LDA ENEMIES+7,X
    AND #$08
    BEQ .g0
    LDA #$48
    BRA .e_emit
.g0:
    LDA #$46
    BRA .e_emit
.draw_koopa:
    LDA ENEMIES+7,X
    AND #$08
    BEQ .k0
    LDA #$4C
    BRA .e_emit
.k0:
    LDA #$4A
.e_emit:
    STA T2
    LDA #$2A                ; Pal 5 (5<<1 = $0A) | prio 2 ($20)
    STA T3
    LDA #1
    STA T4
    PHX
    JSR EmitOam
    PLX
    BRA .e_next
.draw_darkseid:
    ; Upper 16x16 ($4E, pal 7 -> $2E)
    LDA #$4E
    STA T2
    LDA #$2E
    STA T3
    LDA #1
    STA T4
    PHX
    JSR EmitOam
    ; Lower 16x16 ($60, Y+16)
    LDA T1
    CLC
    ADC #16
    STA T1
    LDA #$60
    STA T2
    JSR EmitOam
    PLX
.e_next:
    REP #$20
    .a16
    TXA
    CLC
    ADC #16
    TAX
    SEP #$20
    .a8
    CPX #128
    BEQ .e_done
    JMP .e_lp
.e_done:
    RTS

; EmitOam: T0=sx, T1=sy, T2=tile, T3=attr, T4=size(0=8x8, 1=16x16)
EmitOam:
    LDA OAM_IDX
    CMP #127
    BCS .full
    REP #$20
    .a16
    AND #$00FF
    ASL A
    ASL A
    TAX
    SEP #$20
    .a8
    LDA T0
    STA OAM_BUF+0,X
    LDA T1
    STA OAM_BUF+1,X
    LDA T2
    STA OAM_BUF+2,X
    LDA T3
    STA OAM_BUF+3,X
    ; Set size bit in OAM_HI_BUF (2 bits per sprite: bit 0=X_msb, bit 1=size)
    LDA T4
    BEQ .no_sz
    LDA OAM_IDX
    LSR A
    LSR A
    REP #$20
    .a16
    AND #$00FF
    TAX
    SEP #$20
    .a8
    LDA OAM_IDX
    AND #$03
    BEQ .b0
    CMP #1
    BEQ .b1
    CMP #2
    BEQ .b2
    LDA #$80
    BRA .orb
.b0:
    LDA #$02
    BRA .orb
.b1:
    LDA #$08
    BRA .orb
.b2:
    LDA #$20
.orb:
    ORA OAM_HI_BUF,X
    STA OAM_HI_BUF,X
.no_sz:
    INC OAM_IDX
.full:
    RTS

; ============================================================================
; STRINGS & TABLES (Bank 0)
; ============================================================================
HeroBaseTile:
    .byte $00, $06, $20, $26, $40
TitleHeroX:
    .byte 48, 84, 120, 156, 192

HeroNamePtrs:
    .word StrSM, StrBM, StrWW, StrFL, StrGL
StrSM:          .byte "SUPERMAN", 0
StrBM:          .byte "BATMAN", 0
StrWW:          .byte "WONDERWMN", 0
StrFL:          .byte "THE FLASH", 0
StrGL:          .byte "G.LANTERN", 0

WorldNamePtrs:
    .word StrW11, StrW12, StrW14
StrW11:         .byte "W1-1", 0
StrW12:         .byte "W1-2", 0
StrW14:         .byte "W1-4", 0

StrTitle:       .byte "SUPER DC BROS.", 0
StrSubTitle:    .byte "16-BIT SNES EDITION", 0
StrStart:       .byte "PRESS START", 0
StrWait:        .byte "WAIT", 0
StrPaused:      .byte "PAUSED", 0
StrClear:       .byte "STAGE CLEAR!", 0
StrVictory:     .byte "JUSTICE PREVAILS!", 0
StrGameOver:    .byte "GAME OVER", 0

; ============================================================================
; BANK 1 — BG 4BPP CHR, BG3 2BPP FONT, CGRAM, METATILES, BG2 PARALLAX MAP
; ============================================================================
.bank 1
.org $8000
BgChrData:
    .incblob "bg_chr"
Bg3FontData:
    .incblob "bg3_font"
CgramData:
    .incblob "cgram"
MetatileData:
    .incblob "metatiles"
Bg2MapData:
    .incblob "bg2_tm"

; ============================================================================
; BANK 2 — OBJ 4BPP SPRITE SHEET (16-tile-wide grid)
; ============================================================================
.bank 2
.org $8000
ObjChrData:
    .incblob "obj_chr"

; ============================================================================
; BANK 3 — SCROLLABLE LEVEL GRIDS (128x14) & ENEMY SPAWNS
; ============================================================================
.bank 3
.org $8000
World1Grid:
    .incblob "world1_grid"
World1Enemies:
    .incblob "world1_en"
World2Grid:
    .incblob "world2_grid"
World2Enemies:
    .incblob "world2_en"
World3Grid:
    .incblob "world3_grid"
World3Enemies:
    .incblob "world3_en"
WorldSkies:
    .incblob "world_skies"
"""


def build_rom() -> Path:
    assets = build_all_assets()
    asm = Assembler65816(num_banks=8)

    for name, data in assets.items():
        asm.add_blob(name, data)

    asm.define("BG_CHR_SIZE", len(assets["bg_chr"]))
    asm.define("BG3_FONT_SIZE", len(assets["bg3_font"]))
    asm.define("BG2_TM_SIZE", len(assets["bg2_tm"]))
    asm.define("OBJ_CHR_SIZE", len(assets["obj_chr"]))

    source = make_asm_source()
    asm.assemble(source)
    rom = asm.finalize_lorom(
        title="SUPER DC BROS",
        reset_label="ResetHandler",
        nmi_label="NmiHandler",
        empty_label="EmptyHandler",
        rom_size_code=0x08,  # 256 KB
        country_code=0x01,   # NTSC North America
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_ROM.write_bytes(rom)

    print(f"Built {OUT_ROM} ({len(rom)} bytes / {len(rom)//1024} KB)")
    print(f"  ResetHandler = ${asm.symbols['ResetHandler']:04X}")
    print(f"  NmiHandler   = ${asm.symbols['NmiHandler']:04X}")
    print(f"  BG CHR       = {len(assets['bg_chr'])} bytes ({len(assets['bg_chr'])//32} 4bpp tiles)")
    print(f"  BG3 Font     = {len(assets['bg3_font'])} bytes ({len(assets['bg3_font'])//16} 2bpp tiles)")
    print(f"  OBJ CHR      = {len(assets['obj_chr'])} bytes ({len(assets['obj_chr'])//32} 4bpp tiles)")
    print(f"  CGRAM        = {len(assets['cgram'])} bytes")
    print(f"  Metatiles    = {len(assets['metatiles'])//8} (16x16)")
    return OUT_ROM


if __name__ == "__main__":
    build_rom()
