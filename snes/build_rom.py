"""Build SuperDCBros.sfc — Upgraded 256 KB LoROM SNES ROM with ALL Superpowers.

Includes:
- All 5 Justice League heroes with full original superpowers & Reel Parody gags:
  * Superman: 360° Free Flight (timer + strict 4s recharge cooldown), Kryptonite-green
    Heat Vision (also turns Darkseid's Omega Beams green!), flying brick/stair bulldoze,
    and dramatic multi-stage Castle Smash with rubble & screen shake!
  * Batman: Double Jump, returning Batarang boomerang, and Batplane pit rescue!
  * Wonder Woman: High Leap, Golden Lasso of Truth whip (breaks bricks, lassos top
    of flagpole, spins enemies revealing secret confessions + dizzy stars faint!),
    and landing shockwave!
  * The Flash: Fastest speed + Lightning Speed Dash with afterimage trails & bolts!
  * Green Lantern: Emerald Ring Blast (flattens warp pipes flat!), Mid-Air Emerald
    Construct Bridge platform, and Castle Tractor Beam!
- 5 scrollable 128x14 worlds: W1-1, W1-2, W1-3 (Sunset + moving lifts), W1-4 (Darkseid
  Lava Fortress + Golden Axe), and Secret Underground Coin Vault (duck on warp pipe!).
- Title Screen hero picker (Left/Right) + world picker (Up/Down).
"""

from __future__ import annotations

from pathlib import Path
from asm65816 import Assembler65816
from assets import build_all_assets

OUT_DIR = Path(__file__).resolve().parent
OUT_ROM = OUT_DIR / "SuperDCBros.sfc"


def make_asm_source() -> str:
    return r"""
; ============================================================================
; Super DC Bros. — SNES LoROM v2 (256 KB, Mode 1, 256x224, Full Superpowers)
; ============================================================================

; --- Hardware Registers ---
INIDISP     = $2100
OBJSEL      = $2101
OAMADDL     = $2102
OAMADDH     = $2103
OAMDATA     = $2104
BGMODE      = $2105
BG1SC       = $2107
BG2SC       = $2108
BG3SC       = $2109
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
VMDATAL     = $2118
CGADD       = $2121
CGDATA      = $2122
TM          = $212C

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
A1B0        = $4304
DAS0L       = $4305

; --- Joypad Bitmasks ---
JH_B        = $80
JH_Y        = $40
JH_SEL      = $20
JH_START    = $10
JH_UP       = $08
JH_DOWN     = $04
JH_LEFT     = $02
JH_RIGHT    = $01

JL_A        = $80
JL_X        = $40
JL_L        = $20
JL_R        = $10

; --- Game Modes ---
MODE_TITLE    = 0
MODE_PLAY     = 1
MODE_PAUSE    = 2
MODE_CLEAR    = 3
MODE_WIN      = 4
MODE_OVER     = 5
MODE_BATPLANE = 6
MODE_SMASH    = 7

LEVEL_W     = 128
LEVEL_H     = 14
CAM_MAX_X   = 1792

; --- Direct Page ($00-$7F) ---
FRAME_CNT   = $00
NMI_READY   = $01
GAME_MODE   = $02
WORLD_IDX   = $03           ; 0=1-1, 1=1-2, 2=1-3, 3=1-4, 4=bonus vault
HERO_ID     = $04           ; 0..4
FLOWER_PWR  = $05           ; 0 or 1 (2x superpower!)
LIVES       = $06
COINS_BCD   = $07
SCORE_B0    = $08
SCORE_B1    = $09
SCORE_B2    = $0A
TITLE_WORLD = $0B           ; 0..3 selected on title screen
RET_WORLD   = $0C           ; return world from secret coin vault
RET_X_LO    = $0D
RET_X_HI    = $0E

JOY_CUR_L   = $10
JOY_CUR_H   = $11
JOY_PREV_L  = $12
JOY_PREV_H  = $13
JOY_NEW_L   = $14
JOY_NEW_H   = $15

PX_LO       = $20
PX_HI       = $21
PX_SUB      = $22
PY_LO       = $23
PY_SUB      = $24
PVX_LO      = $25
PVX_HI      = $26
PVY_LO      = $27
PVY_HI      = $28
PFACING     = $29           ; 0=right, 1=left
PON_GROUND  = $2A
PINVULN     = $2B
PDOUBLE_JMP = $2C
PFIRE_CD    = $2D
PFLIGHT_FL  = $2E           ; Superman flight fuel (0..180 or 255 w/ Flower)
PFLIGHT_CD  = $2F           ; Superman strict 4s cooldown (0..240)
PANIM       = $30
PDUCKING    = $31

CAM_X_LO    = $32
CAM_X_HI    = $33
LAST_SCOL   = $34
COL_DIRTY   = $35
COL_VRAM_L  = $36
COL_VRAM_H  = $37

PATCH_CNT   = $38           ; queued metatile patches (0..16)
HUD_DIRTY   = $3C
MSG_DIRTY   = $3D
STATE_TMR   = $3E
OAM_IDX     = $3F
SKY_DIRTY   = $40
SKY_LO      = $41
SKY_HI      = $42
SHAKE_TMR   = $43

; Superpower state
DASH_TMR    = $44           ; Flash Lightning Speed Dash timer
LASSO_TMR   = $45           ; Wonder Woman Lasso active frames
LASSO_X_LO  = $46           ; 16-bit lasso tip X
LASSO_X_HI  = $47
LASSO_Y     = $48
SHOCK_TMR   = $49           ; Wonder Woman landing shockwave timer
SECRET_IDX  = $4A           ; Next confession index (0..3)
SECRET_TMR  = $4B           ; Banner duration for secret confession

; Green Lantern Mid-Air Construct Bridge (32x16 emerald platform)
GL_BR_ACT   = $4C
GL_BR_X_LO  = $4D
GL_BR_X_HI  = $4E
GL_BR_Y     = $4F
GL_BR_TMR   = $50

; Scratch temps ($52-$6F)
T0          = $52
T1          = $53
T2          = $54
T3          = $55
T4          = $56
T5          = $57
TW0         = $58
TW1         = $5A
TW2         = $5C
TW3         = $5E
TPTR        = $60
TPTR_B      = $62

; Extra superpower vars ($64-$7F)
BP_X_LO     = $64           ; Batplane X (16-bit)
BP_X_HI     = $65
BP_Y        = $66
BP_TGT_LO   = $67
BP_TGT_HI   = $68
SMASH_STG   = $69           ; Castle smash stage (0=fly, 1=explode)
TRAIL_X_LO  = $6A           ; Flash trail X
TRAIL_X_HI  = $6B
TRAIL_Y     = $6C
T6          = $6D
T7          = $6E
MSG_CLR_FL  = $6F           ; auto-clear secret confession banner when timer ends

; --- WRAM Buffers ---
OAM_BUF     = $0200         ; 512 bytes main + 32 bytes high ($0200-$041F)
OAM_HI_BUF  = $0400
HUD_BUF     = $0500         ; 128 bytes (BG3 rows 1-2)
MSG_BUF     = $0580         ; 512 bytes (BG3 rows 6-13)
COL_L_BUF   = $0800         ; 56 bytes
COL_R_BUF   = $0840         ; 56 bytes
PATCH_Q     = $0880         ; 16 entries x 4 bytes: addr_lo, addr_hi, mt_id, pad ($0880-$08BF)

; Entities
ENEMIES     = $0900         ; 8 slots x 16 bytes ($0900-$097F)
;   +0 active, +1 type (1=goomba, 2=koopa, 3=darkseid), +2..3 x, +4 y,
;   +5 dir (0=left,1=right), +6 hp, +7 anim, +8 state (0=walk,1=lasso_spin,2=dizzy_faint),
;   +9 fire_tmr/state_tmr
PROJS       = $0980         ; 4 slots x 16 bytes ($0980-$09BF)
;   +0 active, +1 tile, +2..3 x, +4 y, +5 dir (0=right,1=left),
;   +6 timer, +7 pal, +8 speed, +9 friendly, +10 kind (0=laser,1=batarang,3=bolt,4=ring,5=omega),
;   +11 returning (Batarang)
LIFTS       = $09C0         ; 2 moving sky lifts (World 1-3) x 8 bytes ($09C0-$09CF)
;   +0 active, +1..2 x, +3 y, +4 min_y/x, +5 max_y/x, +6 vx, +7 vy

LEVEL_RAM   = $7E2000       ; 128x14 = 1792 bytes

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

ResetHandler:
    SEI
    CLC
    XCE
    REP #$38
    LDA #$0000
    TCD
    LDX #$1FFF
    TXS

    SEP #$20
    .a8
    .i16
    LDA #$00
    PHA
    PLB

    LDA #$80
    STA INIDISP
    STZ NMITIMEN
    STZ HDMAEN
    STZ MDMAEN

    LDX #$2101
.clr_ppu:
    STZ a:$0000,X
    INX
    CPX #$2134
    BNE .clr_ppu

    ; Align two-write scroll latches!
    STZ BG1HOFS
    STZ BG1VOFS
    STZ BG2HOFS
    STZ BG2VOFS
    STZ BG3HOFS
    STZ BG3VOFS

    LDX #$0000
.clr_wram:
    STZ a:$0000,X
    INX
    CPX #$1F00
    BNE .clr_wram

    LDA #$09
    STA BGMODE
    LDA #$02
    STA OBJSEL
    LDA #$61
    STA BG1SC
    LDA #$69
    STA BG2SC
    LDA #$70
    STA BG3SC
    LDA #$00
    STA BG12NBA
    LDA #$02
    STA BG34NBA
    LDA #$17
    STA TM

    ; Zero VRAM (64 KB)
    LDA #$80
    STA VMAIN
    LDX #$0000
    STX VMADDL
    STZ T0
    LDA #$09
    STA DMAP0
    LDA #$18
    STA BBAD0
    LDX #T0
    STX A1T0L
    STZ A1B0
    LDX #$0000
    STX DAS0L
    LDA #$01
    STA MDMAEN

    ; Upload BG CHR, BG3 Font, BG2 Parallax Map (Bank 1)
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

    ; Upload CGRAM Palettes (512 bytes)
    STZ CGADD
    LDA #$00
    STA DMAP0
    LDA #$22
    STA BBAD0
    LDX #CgramData
    STX A1T0L
    LDA #^CgramData
    STA A1B0
    LDX #512
    STX DAS0L
    LDA #$01
    STA MDMAEN

    LDA #3
    STA LIVES
    LDA #180
    STA PFLIGHT_FL
    STZ HERO_ID
    STZ WORLD_IDX
    STZ TITLE_WORLD
    JSR EnterTitle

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

    LDA RDNMI
    LDA #$81
    STA NMITIMEN
    LDA #$0F
    STA INIDISP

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
    BNE .chk_bp
    JSR UpdateClear
    JMP .done_frame
.chk_bp:
    CMP #MODE_BATPLANE
    BNE .chk_sm
    JSR UpdateBatplane
    JMP .done_frame
.chk_sm:
    CMP #MODE_SMASH
    BNE .chk_end
    JSR UpdateCastleSmash
    JMP .done_frame
.chk_end:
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

    LDA RDNMI

    ; 1. OAM DMA (544 bytes)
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

    ; 2. Sky backdrop update
    LDA SKY_DIRTY
    BEQ .no_sky
    STZ CGADD
    LDA SKY_LO
    STA CGDATA
    LDA SKY_HI
    STA CGDATA
    STZ SKY_DIRTY
.no_sky:

    ; 3. BG1 vertical column stream (+32 word VRAM increment)
    LDA COL_DIRTY
    BEQ .no_col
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
    LDA #$80
    STA VMAIN
    STZ COL_DIRTY
.no_col:

    ; 4. Drain Multi-Tile BG1 Patch Queue (up to 12 metatiles/frame!)
    LDA PATCH_CNT
    BEQ .no_patch
    LDA #$80
    STA VMAIN
    LDY #0                  ; byte offset into PATCH_Q
.pq_lp:
    LDA PATCH_Q+2,Y         ; metatile id
    REP #$20
    .a16
    AND #$00FF
    ASL A
    ASL A
    ASL A
    TAX
    LDA PATCH_Q+0,Y         ; VRAM TL word addr
    STA VMADDL
    LDA l:MetatileData,X
    STA VMDATAL
    LDA l:MetatileData+2,X
    STA VMDATAL
    LDA PATCH_Q+0,Y
    CLC
    ADC #32
    STA VMADDL
    LDA l:MetatileData+4,X
    STA VMDATAL
    LDA l:MetatileData+6,X
    STA VMDATAL
    SEP #$20
    .a8
    INY
    INY
    INY
    INY
    DEC PATCH_CNT
    BNE .pq_lp
.no_patch:

    ; 5. BG3 HUD DMA (screen rows 1-2 = VRAM $7020)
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

    ; 6. BG3 Message DMA (screen rows 6-13 = VRAM $70C0)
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

    ; 7. Scroll Registers (with optional screen shake!)
    LDA SHAKE_TMR
    BEQ .no_shk
    LDA FRAME_CNT
    AND #$02
    BEQ .shk_m
    LDA CAM_X_LO
    CLC
    ADC #3
    STA BG1HOFS
    LDA CAM_X_HI
    ADC #0
    STA BG1HOFS
    BRA .shk_done
.shk_m:
    LDA CAM_X_LO
    SEC
    SBC #3
    STA BG1HOFS
    LDA CAM_X_HI
    SBC #0
    STA BG1HOFS
    BRA .shk_done
.no_shk:
    LDA CAM_X_LO
    STA BG1HOFS
    LDA CAM_X_HI
    STA BG1HOFS
.shk_done:
    LDA #$FF
    STA BG1VOFS
    LDA #$03
    STA BG1VOFS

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

    STZ BG3HOFS
    STZ BG3HOFS
    LDA #$FF
    STA BG3VOFS
    LDA #$03
    STA BG3VOFS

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
; HUD & TEXT HELPERS
; ============================================================================
ClearHudBuf:
    .a8
    .i16
    LDX #0
.loop:
    STZ HUD_BUF,X
    INX
    LDA #$20
    STA HUD_BUF,X
    INX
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

WriteMsgStr:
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
    STA MSG_BUF,X
    INX
    LDA T1
    STA MSG_BUF,X
    INX
    INY
    BRA .loop
.done:
    RTS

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

RefreshHud:
    JSR ClearHudBuf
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
    STZ T0
    LDX #2
    JSR WriteHudStr

    ; Coin icon + 2 BCD digits
    LDA #64
    STA HUD_BUF+24
    LDA #$20
    STA HUD_BUF+25
    LDA COINS_BCD
    LSR A
    LSR A
    LSR A
    LSR A
    CLC
    ADC #$10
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

    ; Flower 2X icon
    LDA FLOWER_PWR
    BEQ .no_flw
    LDA #70
    STA HUD_BUF+32
    LDA #$24
    STA HUD_BUF+33
.no_flw:

    ; World label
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

    ; Heart + Lives
    LDA #65
    STA HUD_BUF+52
    LDA #$24
    STA HUD_BUF+53
    LDA LIVES
    CLC
    ADC #$10
    STA HUD_BUF+54
    LDA #$20
    STA HUD_BUF+55

    ; Score (6 BCD digits)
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

    ; Row 1: Superman Flight Bar or Hero Power tag!
    LDA HERO_ID
    BNE .no_fl
    LDA #$26
    STA HUD_BUF+88
    LDA #$28
    STA HUD_BUF+89
    LDA #$2C
    STA HUD_BUF+90
    LDA #$28
    STA HUD_BUF+91
    LDA PFLIGHT_CD
    BEQ .draw_fuel
    LDX #StrWait
    STX TW0
    LDA #1
    STA T0
    LDX #92
    JSR WriteHudStr
    BRA .no_fl
.draw_fuel:
    LDA PFLIGHT_FL
    STA T2
    LDX #92
    LDY #4
.bar_lp:
    LDA T2
    CMP #45
    BCC .chk_h
    SEC
    SBC #45
    STA T2
    LDA #68
    BRA .put_b
.chk_h:
    CMP #20
    BCC .put_e
    STZ T2
    LDA #67
    BRA .put_b
.put_e:
    STZ T2
    LDA #66
.put_b:
    STA HUD_BUF,X
    INX
    LDA #$28
    STA HUD_BUF,X
    INX
    DEY
    BNE .bar_lp
.no_fl:
    LDA #1
    STA HUD_DIRTY
    RTS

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
; TITLE SCREEN (Hero L/R + World Up/Down!)
; ============================================================================
EnterTitle:
    LDA #MODE_TITLE
    STA GAME_MODE
    STZ CAM_X_LO
    STZ CAM_X_HI
    STZ SHAKE_TMR
    STZ PATCH_CNT
    LDA l:WorldSkies
    STA SKY_LO
    LDA l:WorldSkies+1
    STA SKY_HI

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

    LDX #StrTitle
    STX TW0
    STZ T0
    LDX #18
    JSR WriteMsgStr

    LDX #StrSubTitle
    STX TW0
    LDA #2
    STA T0
    LDX #140
    JSR WriteMsgStr

    LDX #StrStart
    STX TW0
    LDA #1
    STA T0
    LDX #404
    JSR WriteMsgStr

    JSR UpdateTitleLabels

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

UpdateTitleLabels:
    ; Row 4 of MSG_BUF (256..319): Hero Name + World!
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
    STZ T0
    LDX #268                ; row 4, col 6
    JSR WriteMsgStr

    LDA TITLE_WORLD
    ASL A
    REP #$20
    .a16
    AND #$00FF
    TAX
    LDA WorldNamePtrs,X
    STA TW0
    SEP #$20
    .a8
    LDA #2
    STA T0
    LDX #294                ; row 4, col 19
    JSR WriteMsgStr

    LDA #1
    STA MSG_DIRTY
    RTS

UpdateTitle:
    LDA FRAME_CNT
    AND #$01
    BNE .no_scr
    REP #$20
    .a16
    INC CAM_X_LO
    LDA CAM_X_LO
    AND #$03FF
    STA CAM_X_LO
    SEP #$20
    .a8
.no_scr:
    LDA JOY_NEW_H
    AND #JH_RIGHT
    BEQ .cl
    LDA HERO_ID
    INC A
    CMP #5
    BCC .sr
    LDA #0
.sr:
    STA HERO_ID
    JSR UpdateTitleLabels
.cl:
    LDA JOY_NEW_H
    AND #JH_LEFT
    BEQ .cu
    LDA HERO_ID
    BNE .dl
    LDA #5
.dl:
    DEC A
    STA HERO_ID
    JSR UpdateTitleLabels
.cu:
    LDA JOY_NEW_H
    AND #JH_UP
    BEQ .cd
    LDA TITLE_WORLD
    INC A
    AND #$03
    STA TITLE_WORLD
    JSR UpdateTitleLabels
.cd:
    LDA JOY_NEW_H
    AND #JH_DOWN
    BEQ .cs
    LDA TITLE_WORLD
    DEC A
    AND #$03
    STA TITLE_WORLD
    JSR UpdateTitleLabels
.cs:
    LDA JOY_NEW_H
    AND #JH_START
    BEQ .done
    LDA TITLE_WORLD
    STA WORLD_IDX
    STZ FLOWER_PWR
    STZ COINS_BCD
    STZ SCORE_B0
    STZ SCORE_B1
    STZ SCORE_B2
    LDA #3
    STA LIVES
    LDA #48
    STA T5                  ; spawn X = 48
    LDA #176                ; spawn Y = 176
    STA T6
    STZ T4                  ; spawn X hi
    JSR LoadWorld
.done:
    RTS

; ============================================================================
; LEVEL LOADING (T5=spawn_x_lo, T4=spawn_x_hi, T6=spawn_y)
; ============================================================================
LoadWorld:
    LDA #$80
    STA INIDISP
    STZ NMITIMEN
    STZ PATCH_CNT
    STZ SHAKE_TMR
    STZ DASH_TMR
    STZ LASSO_TMR
    STZ SHOCK_TMR
    STZ GL_BR_ACT
    STZ SECRET_TMR
    STZ MSG_CLR_FL

    JSR ClearMsgBuf

    LDA WORLD_IDX
    CMP #1
    BEQ .w2
    CMP #2
    BEQ .w3
    CMP #3
    BEQ .w4
    CMP #4
    BNE .not_wb
    JMP .wb
.not_wb:
    ; W1-1
    LDX #World1Grid
    STX TPTR
    LDA #^World1Grid
    STA TPTR_B
    LDX #World1Enemies
    STX TW0
    LDA #^World1Enemies
    STA T3
    LDA l:WorldSkies+0
    STA SKY_LO
    LDA l:WorldSkies+1
    STA SKY_HI
    JMP .copy
.w2:
    LDX #World2Grid
    STX TPTR
    LDA #^World2Grid
    STA TPTR_B
    LDX #World2Enemies
    STX TW0
    LDA #^World2Enemies
    STA T3
    LDA l:WorldSkies+2
    STA SKY_LO
    LDA l:WorldSkies+3
    STA SKY_HI
    JMP .copy
.w3:
    LDX #World3Grid
    STX TPTR
    LDA #^World3Grid
    STA TPTR_B
    LDX #World3Enemies
    STX TW0
    LDA #^World3Enemies
    STA T3
    LDA l:WorldSkies+4
    STA SKY_LO
    LDA l:WorldSkies+5
    STA SKY_HI
    JMP .copy
.w4:
    LDX #World4Grid
    STX TPTR
    LDA #^World4Grid
    STA TPTR_B
    LDX #World4Enemies
    STX TW0
    LDA #^World4Enemies
    STA T3
    LDA l:WorldSkies+6
    STA SKY_LO
    LDA l:WorldSkies+7
    STA SKY_HI
    JMP .copy
.wb:
    LDX #WorldBGrid
    STX TPTR
    LDA #^WorldBGrid
    STA TPTR_B
    LDX #WorldBEnemies
    STX TW0
    LDA #^WorldBEnemies
    STA T3
    LDA l:WorldSkies+8
    STA SKY_LO
    LDA l:WorldSkies+9
    STA SKY_HI

.copy:
    LDX #0
.cg_lp:
    LDA [TPTR]
    STA l:LEVEL_RAM,X
    REP #$20
    .a16
    INC TPTR
    SEP #$20
    .a8
    INX
    CPX #1792
    BNE .cg_lp

    STZ CGADD
    LDA SKY_LO
    STA CGDATA
    LDA SKY_HI
    STA CGDATA
    STZ SKY_DIRTY

    ; Init moving lifts for World 1-3 (index 2)
    LDX #0
.cl_lf:
    STZ LIFTS,X
    INX
    CPX #16
    BNE .cl_lf
    LDA WORLD_IDX
    CMP #2
    BNE .no_lifts
    ; Lift 0: vertical lift at x = 44*16 = $02C0, y=144..80..176
    LDA #1
    STA LIFTS+0
    LDA #$C0
    STA LIFTS+1
    LDA #$02
    STA LIFTS+2
    LDA #144
    STA LIFTS+3
    LDA #80
    STA LIFTS+4
    LDA #176
    STA LIFTS+5
    STZ LIFTS+6
    LDA #1
    STA LIFTS+7
    ; Lift 1: vertical lift at x = 75*16 = $04B0
    LDA #1
    STA LIFTS+8
    LDA #$B0
    STA LIFTS+9
    LDA #$04
    STA LIFTS+10
    LDA #144
    STA LIFTS+11
    LDA #80
    STA LIFTS+12
    LDA #176
    STA LIFTS+13
    STZ LIFTS+14
    LDA #$FF
    STA LIFTS+15
.no_lifts:

    ; Clear enemies & projectiles
    LDX #0
.cl_en:
    STZ ENEMIES,X
    INX
    CPX #128
    BNE .cl_en
    LDX #0
.cl_pr:
    STZ PROJS,X
    INX
    CPX #64
    BNE .cl_pr

    ; Spawn enemies from Bank 3
    LDA TW0
    STA TPTR
    LDA TW0+1
    STA TPTR+1
    LDA T3
    STA TPTR_B
    LDX #0
    LDY #0
.ld_en:
    PHY
    LDY #3
    LDA [TPTR],Y
    BEQ .sk_en
    STA ENEMIES+1,X
    LDA #1
    STA ENEMIES+0,X
    LDY #0
    LDA [TPTR],Y
    STA ENEMIES+2,X
    LDY #1
    LDA [TPTR],Y
    STA ENEMIES+3,X
    LDY #2
    LDA [TPTR],Y
    STA ENEMIES+4,X
    STZ ENEMIES+5,X
    LDA ENEMIES+1,X
    CMP #3
    BNE .nhp
    LDA #5
    BRA .shp
.nhp:
    LDA #1
.shp:
    STA ENEMIES+6,X
    STZ ENEMIES+7,X
    STZ ENEMIES+8,X
    LDA #90
    STA ENEMIES+9,X
.sk_en:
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

    ; Reset Player at spawn point
    LDA T5
    STA PX_LO
    LDA T4
    STA PX_HI
    STZ PX_SUB
    LDA T6
    STA PY_LO
    STZ PY_SUB
    STZ PVX_LO
    STZ PVX_HI
    STZ PVY_LO
    STZ PVY_HI
    STZ PFACING
    LDA #1
    STA PON_GROUND
    STA PDOUBLE_JMP
    STZ PINVULN
    STZ PFIRE_CD
    LDA #180
    STA PFLIGHT_FL
    STZ PFLIGHT_CD
    STZ PANIM
    STZ PDUCKING

    ; Camera starts near spawn_x
    REP #$20
    .a16
    LDA PX_LO
    SEC
    SBC #96
    BPL .cm_ok
    LDA #0
.cm_ok:
    CMP #CAM_MAX_X
    BCC .cm_st
    LDA #CAM_MAX_X
.cm_st:
    STA CAM_X_LO
    LSR A
    LSR A
    LSR A
    LSR A
    SEP #$20
    .a8
    STA LAST_SCOL
    STA T7                  ; start streaming from LAST_SCOL

    ; Draw 32 metatile columns into BG1 VRAM
    LDA #0
    STA T5
.ic_lp:
    LDA T7
    CLC
    ADC T5
    CMP #LEVEL_W
    BCS .ic_skip
    JSR BuildColumnBuf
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
.ic_skip:
    INC T5
    LDA T5
    CMP #32
    BNE .ic_lp

    LDA #$80
    STA VMAIN
    STZ COL_DIRTY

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

    JSR RefreshHud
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
; Level Map Helpers
; ----------------------------------------------------------------------------
BuildColumnBuf:
    STA T0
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
    STZ T1
    LDY #0
.row_lp:
    LDA T1
    REP #$20
    .a16
    AND #$00FF
    XBA
    LSR A
    STA TW0
    LDA T0
    AND #$00FF
    ORA TW0
    TAX
    LDA l:LEVEL_RAM,X
    AND #$00FF
    ASL A
    ASL A
    ASL A
    TAX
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

; ReadMetatile: TW0 = pixel X, T0 = pixel Y -> A=id, T2=col, T3=row
ReadMetatile:
    REP #$20
    .a16
    LDA TW0
    CMP #2048
    BCC .xok
    SEP #$20
    .a8
    LDA #0
    RTS
.xok:
    LSR A
    LSR A
    LSR A
    LSR A
    SEP #$20
    .a8
    STA T2
    LDA T0
    LSR A
    LSR A
    LSR A
    LSR A
    CMP #LEVEL_H
    BCC .yok
    LDA #0
    RTS
.yok:
    STA T3
    REP #$20
    .a16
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
    LDA l:LEVEL_RAM,X
    RTS

IsSolidTile:
    CMP #0
    BEQ .pass
    CMP #12
    BEQ .pass
    CMP #13
    BEQ .pass
    CMP #14
    BEQ .pass
    CMP #15
    BEQ .pass
    CMP #16
    BEQ .pass
    CMP #17
    BEQ .pass
    CMP #22
    BEQ .pass
    CMP #23
    BEQ .pass
    CMP #24
    BEQ .pass
    CMP #25                 ; Flattened pipe (passable!)
    BEQ .pass
    CMP #27                 ; Castle rubble (passable!)
    BEQ .pass
    SEC
    RTS
.pass:
    CLC
    RTS

; QueueMetatilePatch: T2=col, T3=row, A=new_mt (appends to PATCH_Q!)
QueueMetatilePatch:
    STA T6
    ; Write to live WRAM grid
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
    LDA T6
    STA l:LEVEL_RAM,X

    ; Queue slot check (< 16)
    LDA PATCH_CNT
    CMP #16
    BCS .full
    ; Compute VRAM TL word addr
    LDA T2
    AND #$10
    BEQ .pnt0
    LDX #$6400
    BRA .pntok
.pnt0:
    LDX #$6000
.pntok:
    STX TW2
    LDA T3
    REP #$20
    .a16
    AND #$00FF
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A
    CLC
    ADC TW2
    STA TW2
    LDA T2
    AND #$000F
    ASL A
    CLC
    ADC TW2
    STA TW2
    SEP #$20
    .a8

    LDA PATCH_CNT
    ASL A
    ASL A
    REP #$20
    .a16
    AND #$00FF
    TAX
    LDA TW2
    STA PATCH_Q+0,X
    SEP #$20
    .a8
    LDA T6
    STA PATCH_Q+2,X
    STZ PATCH_Q+3,X
    INC PATCH_CNT
.full:
    RTS

; ============================================================================
; GAMEPLAY UPDATE
; ============================================================================
UpdatePlay:
    LDA JOY_NEW_H
    AND #JH_START
    BEQ .np
    LDA #MODE_PAUSE
    STA GAME_MODE
    JSR ClearMsgBuf
    LDX #StrPaused
    STX TW0
    STZ T0
    LDX #218
    JSR WriteMsgStr
    LDA #1
    STA MSG_DIRTY
    RTS
.np:
    ; Live Hero Swap (L / R / Select)
    LDA JOY_NEW_L
    AND #JL_R
    BNE .sw_n
    LDA JOY_NEW_H
    AND #JH_SEL
    BNE .sw_n
    LDA JOY_NEW_L
    AND #JL_L
    BEQ .ns
    LDA HERO_ID
    BNE .dh
    LDA #5
.dh:
    DEC A
    STA HERO_ID
    JSR RefreshHud
    BRA .ns
.sw_n:
    LDA HERO_ID
    INC A
    CMP #5
    BCC .sh
    LDA #0
.sh:
    STA HERO_ID
    JSR RefreshHud
.ns:
    ; Timers
    LDA PINVULN
    BEQ .t1
    DEC PINVULN
.t1:
    LDA PFIRE_CD
    BEQ .t2
    DEC PFIRE_CD
.t2:
    LDA SHAKE_TMR
    BEQ .t3
    DEC SHAKE_TMR
.t3:
    LDA LASSO_TMR
    BEQ .t4
    DEC LASSO_TMR
.t4:
    LDA SHOCK_TMR
    BEQ .t5
    DEC SHOCK_TMR
.t5:
    LDA GL_BR_ACT
    BEQ .t6
    DEC GL_BR_TMR
    BNE .t6
    STZ GL_BR_ACT
.t6:
    ; Auto-clear Wonder Woman secret confession banner
    LDA SECRET_TMR
    BEQ .t7
    DEC SECRET_TMR
    BNE .t7
    JSR ClearMsgBuf
    LDA #1
    STA MSG_DIRTY
.t7:

    ; Superman strict 4s recharge cooldown
    LDA PFLIGHT_CD
    BEQ .chk_ref
    DEC PFLIGHT_CD
    BNE .cd_h
    LDA #180
    STA PFLIGHT_FL
.cd_h:
    LDA FRAME_CNT
    AND #$0F
    BNE .af_t
    LDA HERO_ID
    BNE .af_t
    JSR RefreshHud
    BRA .af_t
.chk_ref:
    LDA PON_GROUND
    BEQ .af_t
    LDA PFLIGHT_FL
    CMP #180
    BCS .af_t
    CLC
    ADC #2
    CMP #180
    BCC .stf
    LDA #180
.stf:
    STA PFLIGHT_FL
    LDA FRAME_CNT
    AND #$07
    BNE .af_t
    LDA HERO_ID
    BNE .af_t
    JSR RefreshHud
.af_t:

    ; Duck & Secret Warp Pipe check!
    STZ PDUCKING
    LDA PON_GROUND
    BEQ .no_duck
    LDA JOY_CUR_H
    AND #JH_DOWN
    BEQ .no_duck
    LDA #1
    STA PDUCKING
    JSR CheckWarpPipes
    LDA GAME_MODE
    CMP #MODE_PLAY
    BEQ .no_duck
    RTS
.no_duck:

    ; Flash Lightning Speed Dash active?
    LDA DASH_TMR
    BEQ .norm_mv
    DEC DASH_TMR
    LDA PX_LO
    STA TRAIL_X_LO
    LDA PX_HI
    STA TRAIL_X_HI
    LDA PY_LO
    STA TRAIL_Y
    LDA PFACING
    BNE .dsh_l
    REP #$20
    .a16
    LDA #$0480
    STA PVX_LO
    SEP #$20
    .a8
    JMP .mv_done
.dsh_l:
    REP #$20
    .a16
    LDA #$FB80
    STA PVX_LO
    SEP #$20
    .a8
    JMP .mv_done

.norm_mv:
    ; Horizontal speed: Flash=$0260, others=$0180 (+ $0080 holding Y)
    REP #$20
    .a16
    LDA HERO_ID
    AND #$00FF
    CMP #3
    BNE .sn
    LDA #$0260
    BRA .sy
.sn:
    LDA #$0180
.sy:
    STA TW2
    SEP #$20
    .a8
    LDA JOY_CUR_H
    AND #JH_Y
    BEQ .nsb
    REP #$20
    .a16
    LDA TW2
    CLC
    ADC #$0080
    STA TW2
    SEP #$20
    .a8
.nsb:
    LDA PDUCKING
    BNE .mstop
    LDA JOY_CUR_H
    AND #JH_RIGHT
    BEQ .cml
    STZ PFACING
    REP #$20
    .a16
    LDA TW2
    STA PVX_LO
    SEP #$20
    .a8
    INC PANIM
    BRA .mv_done
.cml:
    LDA JOY_CUR_H
    AND #JH_LEFT
    BEQ .mstop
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
.mstop:
    STZ PVX_LO
    STZ PVX_HI
.mv_done:

    ; --- Jump (B or A) — Wonder Woman leaps higher! ---
    LDA JOY_NEW_H
    AND #JH_B
    BNE .wjmp
    LDA JOY_NEW_L
    AND #JL_A
    BEQ .njmp
.wjmp:
    LDA PON_GROUND
    BEQ .cdjmp
    LDA HERO_ID
    CMP #2                  ; Wonder Woman Amazonian High Leap!
    BNE .nj_val
    REP #$20
    .a16
    LDA #$FA20              ; -$05E0!
    STA PVY_LO
    SEP #$20
    .a8
    BRA .do_jclr
.nj_val:
    REP #$20
    .a16
    LDA #$FAA0              ; -$0560
    STA PVY_LO
    SEP #$20
    .a8
.do_jclr:
    STZ PON_GROUND
    BRA .njmp
.cdjmp:
    ; Batman double jump!
    LDA HERO_ID
    CMP #1
    BNE .njmp
    LDA PDOUBLE_JMP
    BEQ .njmp
    STZ PDOUBLE_JMP
    REP #$20
    .a16
    LDA #$FB00
    STA PVY_LO
    SEP #$20
    .a8
.njmp:

    ; --- Superman 360° Free Flight (Up/Down steer + strict 4s cooldown!) ---
    LDA HERO_ID
    BNE .nfly
    LDA PON_GROUND
    BNE .nfly
    LDA PFLIGHT_CD
    BNE .nfly
    LDA PFLIGHT_FL
    BEQ .nfly
    LDA JOY_CUR_H
    AND #JH_B
    BNE .dfly
    LDA JOY_CUR_L
    AND #JL_A
    BEQ .nfly
.dfly:
    LDA PVY_HI
    BMI .cfh
    BRA .efly
.cfh:
    CMP #$FE
    BCC .nfly
.efly:
    ; Steer 360: Up=climb fast, Down=dive, neutral=hover/glide
    LDA JOY_CUR_H
    AND #JH_UP
    BNE .fup
    LDA JOY_CUR_H
    AND #JH_DOWN
    BNE .fdn
    REP #$20
    .a16
    LDA #$FED0              ; hover -$0130
    STA PVY_LO
    SEP #$20
    .a8
    BRA .fdrn
.fup:
    REP #$20
    .a16
    LDA #$FE20              ; climb -$01E0
    STA PVY_LO
    SEP #$20
    .a8
    BRA .fdrn
.fdn:
    REP #$20
    .a16
    LDA #$0120              ; dive +$0120
    STA PVY_LO
    SEP #$20
    .a8
.fdrn:
    ; Drain fuel (2x longer with Flower power!)
    LDA FLOWER_PWR
    BEQ .fdec
    LDA FRAME_CNT
    AND #$01
    BNE .fhud
.fdec:
    DEC PFLIGHT_FL
    BNE .fhud
    LDA #240                ; Strict 4.0s recharge cooldown!
    STA PFLIGHT_CD
    JSR RefreshHud
    BRA .nfly
.fhud:
    LDA FRAME_CNT
    AND #$07
    BNE .nfly
    JSR RefreshHud
.nfly:

    ; Variable jump cut
    LDA JOY_CUR_H
    AND #JH_B
    BNE .grav
    LDA JOY_CUR_L
    AND #JL_A
    BNE .grav
    REP #$20
    .a16
    LDA PVY_LO
    BPL .gs
    CMP #$FE80
    BCS .gs
    LDA #$FE80
    STA PVY_LO
.gs:
    SEP #$20
    .a8

.grav:
    REP #$20
    .a16
    LDA PVY_LO
    CLC
    ADC #$0030
    BMI .gok
    CMP #$0480
    BCC .gok
    LDA #$0480
.gok:
    STA PVY_LO
    SEP #$20
    .a8

    ; --- Move X + Wall Collision (Superman bulldozes Bricks & Stairs while flying!) ---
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
    BPL .dxp
    REP #$20
    .a16
    ORA #$FF00
    BRA .dxa
.dxp:
    REP #$20
    .a16
    AND #$00FF
.dxa:
    CLC
    ADC PX_LO
    BMI .clx0
    CMP #2024
    BCC .xst
    LDA #2024
    BRA .xst
.clx0:
    LDA #0
.xst:
    STA PX_LO
    SEP #$20
    .a8

    LDA PY_LO
    CLC
    ADC #8
    STA T0
    LDA PFACING
    BNE .cwl
    REP #$20
    .a16
    LDA PX_LO
    CLC
    ADC #13
    STA TW0
    SEP #$20
    .a8
    JSR ReadMetatile
    JSR CheckBulldozeOrSolid
    BCC .xcd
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
    BRA .xcd
.cwl:
    REP #$20
    .a16
    LDA PX_LO
    CLC
    ADC #2
    STA TW0
    SEP #$20
    .a8
    JSR ReadMetatile
    JSR CheckBulldozeOrSolid
    BCC .xcd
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
.xcd:

    ; --- Update Moving Sky Lifts (World 1-3) ---
    JSR UpdateLifts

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

    CMP #220
    BCC .yok
    ; Batman Reel Mode: Batplane pit rescue!!
    LDA HERO_ID
    CMP #1
    BNE .pit_die
    JSR StartBatplaneRescue
    RTS
.pit_die:
    JSR LoseLife
    RTS
.yok:

    LDA PVY_HI
    BPL .cflr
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
    BCC .nc
    JSR BumpBlock
    LDA T3
    INC A
    ASL A
    ASL A
    ASL A
    ASL A
    STA PY_LO
    STZ PVY_LO
    STZ PVY_HI
.nc:
    STZ PON_GROUND
    JMP .ycd

.cflr:
    ; Solid tile feet check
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

    ; Green Lantern Mid-Air Emerald Construct Bridge check!
    LDA GL_BR_ACT
    BEQ .no_gl_land
    LDA PY_LO
    CLC
    ADC #16
    CMP GL_BR_Y
    BCC .no_gl_land
    SEC
    SBC #8
    CMP GL_BR_Y
    BCS .no_gl_land
    REP #$20
    .a16
    LDA PX_LO
    CLC
    ADC #12
    CMP GL_BR_X_LO
    SEP #$20
    .a8
    BCC .no_gl_land
    REP #$20
    .a16
    LDA GL_BR_X_LO
    CLC
    ADC #32
    CMP PX_LO
    SEP #$20
    .a8
    BCC .no_gl_land
    LDA GL_BR_Y
    SEC
    SBC #16
    STA PY_LO
    STZ PY_SUB
    STZ PVY_LO
    STZ PVY_HI
    LDA #1
    STA PON_GROUND
    STA PDOUBLE_JMP
    BRA .ycd
.no_gl_land:
    STZ PON_GROUND
    BRA .ycd

.landed:
    ; Wonder Woman landing shockwave on big fall!
    LDA PON_GROUND
    BNE .l_snap
    LDA HERO_ID
    CMP #2
    BNE .l_snap
    LDA PVY_HI
    CMP #3
    BCC .l_snap
    LDA #14
    STA SHOCK_TMR
    LDA #6
    STA SHAKE_TMR
.l_snap:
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
.ycd:

    ; --- Triggers: Coin / Flagpole / Axe / Lava ---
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
    CMP #17
    BNE .cf
    LDA #0
    JSR QueueMetatilePatch
    JSR CollectCoin
    BRA .atrig
.cf:
    CMP #12
    BEQ .dc
    CMP #13
    BEQ .dc
    CMP #24
    BEQ .dc
    CMP #22
    BNE .atrig
    JSR LoseLife
    RTS
.dc:
    JSR StartStageClear
    RTS
.atrig:

    ; --- Signature Superpower (Y or X button) ---
    LDA JOY_NEW_H
    AND #JH_Y
    BNE .dfire
    LDA JOY_NEW_L
    AND #JL_X
    BEQ .nfire
.dfire:
    JSR FireHeroPower
.nfire:

    ; --- Camera & Column Streaming ---
    REP #$20
    .a16
    LDA PX_LO
    SEC
    SBC #104
    BMI .cmd
    CMP CAM_X_LO
    BCC .cmd
    CMP #CAM_MAX_X
    BCC .cmst
    LDA #CAM_MAX_X
.cmst:
    STA CAM_X_LO
.cmd:
    LDA CAM_X_LO
    LSR A
    LSR A
    LSR A
    LSR A
    SEP #$20
    .a8
    CMP LAST_SCOL
    BEQ .nstr
    BCC .nstr
    STA LAST_SCOL
    CLC
    ADC #17
    CMP #LEVEL_W
    BCS .nstr
    JSR BuildColumnBuf
    LDA #1
    STA COL_DIRTY
.nstr:

    JSR UpdateProjectiles
    JSR UpdateEnemies
    RTS

; Helper: Superman flying bulldozes Brick (3) & Stair (7)!
CheckBulldozeOrSolid:
    STA T6
    JSR IsSolidTile
    BCS .is_s
    CLC
    RTS
.is_s:
    LDA HERO_ID
    BNE .solid_ret
    LDA PON_GROUND
    BNE .solid_ret
    LDA T6
    CMP #3
    BEQ .doze
    CMP #7
    BNE .solid_ret
.doze:
    LDA #0
    JSR QueueMetatilePatch
    LDA #5
    STA SHAKE_TMR
    LDA #$50
    JSR AddScoreB0
    JSR RefreshHud
    CLC
    RTS
.solid_ret:
    SEC
    RTS

; Check entering Secret Bonus Vault via Ducking on Pipe 4 (1-1), Pipe 2 (1-2), or Exit (vault)
CheckWarpPipes:
    LDA WORLD_IDX
    BNE .chk_w2
    ; W1-1 Pipe 4 at x=45..46 (720..752)
    REP #$20
    .a16
    LDA PX_LO
    CMP #712
    SEP #$20
    .a8
    BCS .w1_hi
    RTS
.w1_hi:
    REP #$20
    .a16
    LDA PX_LO
    CMP #756
    SEP #$20
    .a8
    BCC .w1_go
    RTS
.w1_go:
    LDA #0
    STA RET_WORLD
    LDA #$10                ; return x = 49*16 = $0310
    STA RET_X_LO
    LDA #$03
    STA RET_X_HI
    LDA #4
    STA WORLD_IDX
    LDA #48
    STA T5
    STZ T4
    LDA #96
    STA T6
    JSR LoadWorld
    RTS
.chk_w2:
    CMP #1
    BNE .chk_wb
    ; W1-2 Pipe 2 at x=71..72 (1136..1168)
    REP #$20
    .a16
    LDA PX_LO
    CMP #1128
    SEP #$20
    .a8
    BCC .done
    REP #$20
    .a16
    LDA PX_LO
    CMP #1172
    SEP #$20
    .a8
    BCS .done
    LDA #1
    STA RET_WORLD
    LDA #$B0                ; return x = 75*16 = $04B0
    STA RET_X_LO
    LDA #$04
    STA RET_X_HI
    LDA #4
    STA WORLD_IDX
    LDA #48
    STA T5
    STZ T4
    LDA #96
    STA T6
    JSR LoadWorld
    RTS
.chk_wb:
    CMP #4
    BNE .done
    ; Return pipe at x=17..18 (272..304)
    REP #$20
    .a16
    LDA PX_LO
    CMP #264
    SEP #$20
    .a8
    BCC .done
    REP #$20
    .a16
    LDA PX_LO
    CMP #308
    SEP #$20
    .a8
    BCS .done
    LDA RET_WORLD
    STA WORLD_IDX
    LDA RET_X_LO
    STA T5
    LDA RET_X_HI
    STA T4
    LDA #144
    STA T6
    JSR LoadWorld
.done:
    RTS

UpdateLifts:
    LDA WORLD_IDX
    CMP #2
    BEQ .run
    RTS
.run:
    LDX #0
.lp:
    LDA LIFTS+0,X
    BEQ .nxt
    LDA FRAME_CNT
    AND #$01
    BNE .chk_ride
    LDA LIFTS+3,X
    CLC
    ADC LIFTS+7,X
    STA LIFTS+3,X
    CMP LIFTS+4,X
    BCC .flip
    CMP LIFTS+5,X
    BCS .flip
    BRA .chk_ride
.flip:
    LDA #0
    SEC
    SBC LIFTS+7,X
    STA LIFTS+7,X
.chk_ride:
    ; Stand on moving 32px lift?
    LDA PVY_HI
    BMI .nxt
    LDA PY_LO
    CLC
    ADC #16
    CMP LIFTS+3,X
    BCC .nxt
    SEC
    SBC #8
    CMP LIFTS+3,X
    BCS .nxt
    REP #$20
    .a16
    LDA PX_LO
    CLC
    ADC #12
    CMP LIFTS+1,X
    SEP #$20
    .a8
    BCC .nxt
    REP #$20
    .a16
    LDA LIFTS+1,X
    CLC
    ADC #32
    CMP PX_LO
    SEP #$20
    .a8
    BCC .nxt
    LDA LIFTS+3,X
    SEC
    SBC #16
    STA PY_LO
    STZ PY_SUB
    STZ PVY_LO
    STZ PVY_HI
    LDA #1
    STA PON_GROUND
    STA PDOUBLE_JMP
.nxt:
    TXA
    CLC
    ADC #8
    TAX
    CPX #16
    BNE .lp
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
    CMP #4
    BNE .cf
    LDA #6
    JSR QueueMetatilePatch
    JSR CollectCoin
    RTS
.cf:
    CMP #5
    BNE .cb
    LDA #6
    JSR QueueMetatilePatch
    LDA #1
    STA FLOWER_PWR
    LDA #$02
    JSR AddScoreB1
    JSR RefreshHud
    RTS
.cb:
    CMP #3
    BEQ .brk
    CMP #19
    BNE .done
.brk:
    LDA #0
    JSR QueueMetatilePatch
    LDA #$25
    JSR AddScoreB0
    JSR RefreshHud
.done:
    RTS

; ============================================================================
; HERO SIGNATURE SUPERPOWERS (Y / X)
; ============================================================================
FireHeroPower:
    LDA PFIRE_CD
    BEQ .ok
    RTS
.ok:
    LDA HERO_ID
    CMP #2
    BNE .chk_flash
    JMP DoWonderLasso
.chk_flash:
    CMP #3
    BNE .chk_gl
    ; The Flash: Lightning Speed Dash + Bolt!
    LDA FLOWER_PWR
    BEQ .fd_n
    LDA #28
    BRA .fd_s
.fd_n:
    LDA #18
.fd_s:
    STA DASH_TMR
    JMP SpawnHeroProjectile
.chk_gl:
    CMP #4
    BNE .proj_only
    ; Green Lantern: Tractor Beam clear near flagpole OR Mid-Air Construct Bridge!
    LDA WORLD_IDX
    CMP #3                  ; No flagpole in 1-4
    BEQ .gl_br
    CMP #4
    BEQ .gl_br
    REP #$20
    .a16
    LDA PX_LO
    CMP #1280               ; near end (tile 80+)
    SEP #$20
    .a8
    BCC .gl_br
    JSR StartTractorClear
    RTS
.gl_br:
    ; If airborne OR holding Down: conjure glowing Emerald Construct Bridge!
    LDA PON_GROUND
    BEQ .mk_br
    LDA JOY_CUR_H
    AND #JH_DOWN
    BEQ .proj_only
.mk_br:
    LDA #1
    STA GL_BR_ACT
    REP #$20
    .a16
    LDA PX_LO
    SEC
    SBC #8
    BPL .bxok
    LDA #0
.bxok:
    STA GL_BR_X_LO
    SEP #$20
    .a8
    LDA PY_LO
    CLC
    ADC #17
    STA GL_BR_Y
    LDA FLOWER_PWR
    BEQ .bt_n
    LDA #255
    BRA .bt_s
.bt_n:
    LDA #180
.bt_s:
    STA GL_BR_TMR
.proj_only:
    JMP SpawnHeroProjectile

DoWonderLasso:
    LDA #16
    STA LASSO_TMR
    LDA #22
    STA PFIRE_CD
    LDA PY_LO
    CLC
    ADC #6
    STA LASSO_Y
    ; Tip X = PX + (facing ? -reach : +reach)
    LDA FLOWER_PWR
    BEQ .lr_n
    LDA #80
    BRA .lr_c
.lr_n:
    LDA #56
.lr_c:
    STA T4
    LDA PFACING
    BNE .ll
    REP #$20
    .a16
    LDA T4
    AND #$00FF
    CLC
    ADC PX_LO
    ADC #8
    STA LASSO_X_LO
    SEP #$20
    .a8
    BRA .lchk
.ll:
    REP #$20
    .a16
    LDA T4
    AND #$00FF
    STA TW2
    LDA PX_LO
    CLC
    ADC #8
    SEC
    SBC TW2
    BCS .llok
    LDA #0
.llok:
    STA LASSO_X_LO
    SEP #$20
    .a8
.lchk:
    ; Check Lasso grabbing Flagpole top (WORLD 0,1,2 -> tile x ~95..97)!
    LDA WORLD_IDX
    CMP #3
    BCS .l_en
    REP #$20
    .a16
    LDA LASSO_X_LO
    CMP #1500
    SEP #$20
    .a8
    BCC .l_en
    JSR StartLassoFlagClear
    RTS
.l_en:
    ; Check lassoing enemies -> SPIN + SECRET CONFESSION + DIZZY FAINT!
    LDX #0
.le_lp:
    LDA ENEMIES+0,X
    BEQ .le_nx
    LDA ENEMIES+8,X
    BNE .le_nx
    ; Check enemy X between PX and LASSO_X (within 24px Y)
    LDA ENEMIES+4,X
    SEC
    SBC PY_LO
    BPL .ldy
    EOR #$FF
    INC A
.ldy:
    CMP #24
    BCS .le_nx
    REP #$20
    .a16
    LDA ENEMIES+2,X
    SEC
    SBC PX_LO
    BPL .ldx
    EOR #$FFFF
    INC A
.ldx:
    CMP #84
    SEP #$20
    .a8
    BCS .le_nx
    ; LASSOED! Darkseid takes damage; regular enemy spins & confesses secret!
    LDA ENEMIES+1,X
    CMP #3
    BEQ .hit_ds
    LDA #1
    STA ENEMIES+8,X         ; state = 1 (spinning toward Wonder Woman!)
    LDA #95
    STA ENEMIES+9,X         ; confession duration
    PHX
    JSR ShowEnemySecret
    PLX
    RTS
.hit_ds:
    DEC ENEMIES+6,X
    BNE .le_nx
    STZ ENEMIES+0,X
    PHX
    LDA #$05
    JSR AddScoreB1
    JSR RefreshHud
    PLX
    RTS
.le_nx:
    REP #$20
    .a16
    TXA
    CLC
    ADC #16
    TAX
    SEP #$20
    .a8
    CPX #128
    BNE .le_lp
    RTS

ShowEnemySecret:
    JSR ClearMsgBuf
    LDA SECRET_IDX
    INC A
    AND #$03
    STA SECRET_IDX
    ASL A
    REP #$20
    .a16
    AND #$00FF
    TAX
    LDA SecretPtrs,X
    STA TW0
    SEP #$20
    .a8
    LDA #0
    STA T0
    LDX #12                 ; top row of MSG_BUF (row 6), col 6
    JSR WriteMsgStr
    LDA #1
    STA MSG_DIRTY
    LDA #95
    STA SECRET_TMR
    RTS

SpawnHeroProjectile:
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
    STA PROJS+0,X
    STA PROJS+9,X           ; friendly
    LDA HERO_ID
    STA PROJS+10,X          ; kind (0=laser,1=batarang,3=bolt,4=ring)
    STZ PROJS+11,X          ; returning = 0
    CLC
    ADC #$80
    STA PROJS+1,X
    LDA HERO_ID
    STA PROJS+7,X           ; pal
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
    LDA #44
    STA PROJS+6,X
    LDA FLOWER_PWR
    BEQ .np
    LDA #6
    STA PROJS+8,X
    LDA #64
    STA PROJS+6,X
    LDA #10
    STA PFIRE_CD
    RTS
.np:
    LDA #4
    STA PROJS+8,X
    LDA #20
    STA PFIRE_CD
    RTS

UpdateProjectiles:
    LDX #0
.loop:
    LDA PROJS+0,X
    BNE .act
    JMP .next
.act:
    DEC PROJS+6,X
    BNE .mv
    STZ PROJS+0,X
    JMP .next
.mv:
    ; Batarang boomerang reversal at mid-flight!
    LDA PROJS+10,X
    CMP #1
    BNE .no_boom
    LDA PROJS+11,X
    BNE .no_boom
    LDA PROJS+6,X
    CMP #22
    BCS .no_boom
    LDA #1
    STA PROJS+11,X
    LDA PROJS+5,X
    EOR #1
    STA PROJS+5,X
.no_boom:
    LDA PROJS+5,X
    BNE .mvl
    REP #$20
    .a16
    LDA PROJS+8,X
    AND #$00FF
    CLC
    ADC PROJS+2,X
    STA PROJS+2,X
    SEP #$20
    .a8
    BRA .chk_pipe
.mvl:
    REP #$20
    .a16
    LDA PROJS+8,X
    AND #$00FF
    STA TW2
    LDA PROJS+2,X
    SEC
    SBC TW2
    BCS .slok
    LDA #0
.slok:
    STA PROJS+2,X
    SEP #$20
    .a8
.chk_pipe:
    ; Green Lantern Ring Blast flattens warp pipes flat (tile 25)!
    LDA PROJS+10,X
    CMP #4
    BNE .chk_hit
    LDA PROJS+4,X
    STA T0
    REP #$20
    .a16
    LDA PROJS+2,X
    STA TW0
    SEP #$20
    .a8
    PHX
    JSR ReadMetatile
    CMP #8
    BEQ .do_flat
    CMP #9
    BEQ .do_flat
    CMP #10
    BEQ .do_flat
    CMP #11
    BEQ .do_flat
    PLX
    BRA .chk_hit
.do_flat:
    ; Squash entire pipe column T2 into air above row 11, flat pancake at row 11!
    LDA #7
    STA T3
.fl_lp:
    LDA T3
    CMP #11
    BEQ .fl_bot
    LDA #0
    BRA .fl_q
.fl_bot:
    LDA #25
.fl_q:
    JSR QueueMetatilePatch
    INC T3
    LDA T3
    CMP #12
    BNE .fl_lp
    PLX
    STZ PROJS+0,X
    LDA #6
    STA SHAKE_TMR
    JMP .next

.chk_hit:
    LDA PROJS+9,X
    BEQ .hit_pl
    PHX
    LDY #0
.en_lp:
    LDA ENEMIES+0,Y
    BEQ .en_nx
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
    BCS .en_nx
    LDA PROJS+4,X
    SEC
    SBC ENEMIES+4,Y
    BPL .dyp
    EOR #$FF
    INC A
.dyp:
    CMP #18
    BCS .en_nx
    STZ PROJS+0,X
    LDA ENEMIES+6,Y
    DEC A
    STA ENEMIES+6,Y
    BNE .hb
    LDA #0
    STA ENEMIES+0,Y
    LDA #$01
    JSR AddScoreB1
    JSR RefreshHud
.hb:
    PLX
    JMP .next
.en_nx:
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
.hit_pl:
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
    ; Wonder Woman Lasso Spin State (1) -> Dizzy Faint (2) -> KO!
    LDA ENEMIES+8,X
    CMP #1
    BNE .chk_st2
    ; Spin toward Wonder Woman!
    LDA FRAME_CNT
    AND #$01
    BNE .st1_t
    REP #$20
    .a16
    LDA ENEMIES+2,X
    CMP PX_LO
    BCC .sp_r
    DEC ENEMIES+2,X
    BRA .st1_s
.sp_r:
    INC ENEMIES+2,X
.st1_s:
    SEP #$20
    .a8
.st1_t:
    DEC ENEMIES+9,X
    BNE .jnext
    LDA #2
    STA ENEMIES+8,X
    LDA #45
    STA ENEMIES+9,X
.jnext:
    JMP .next
.chk_st2:
    CMP #2
    BNE .walk
    DEC ENEMIES+9,X
    BNE .jnext
    STZ ENEMIES+0,X
    PHX
    LDA #$02
    JSR AddScoreB1
    JSR RefreshHud
    PLX
    JMP .next

.walk:
    LDA FRAME_CNT
    AND #$01
    BNE .chk_om
    LDA ENEMIES+5,X
    BNE .mr
    REP #$20
    .a16
    DEC ENEMIES+2,X
    SEP #$20
    .a8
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
    BCC .chk_om
    LDA #1
    STA ENEMIES+5,X
    BRA .chk_om
.mr:
    REP #$20
    .a16
    INC ENEMIES+2,X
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
    BCC .chk_om
    STZ ENEMIES+5,X
.chk_om:
    LDA ENEMIES+1,X
    CMP #3
    BNE .cp
    DEC ENEMIES+9,X
    BNE .cp
    LDA #110
    STA ENEMIES+9,X
    PHX
    JSR SpawnOmegaBeam
    PLX
.cp:
    ; Flash Dash auto-smashes enemies!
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
    LDA DASH_TMR
    BNE .stomp_ko
    LDA PVY_HI
    BMI .hurt
    LDA PY_LO
    CMP ENEMIES+4,X
    BCS .hurt
    REP #$20
    .a16
    LDA #$FC80
    STA PVY_LO
    SEP #$20
    .a8
.stomp_ko:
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
    STA PROJS+9,Y
    LDA #5
    STA PROJS+10,Y
    ; Kryptonite-green if Superman is active!
    LDA HERO_ID
    BNE .red_om
    LDA #$80
    STA PROJS+1,Y
    LDA #0
    STA PROJS+7,Y
    BRA .om_pos
.red_om:
    LDA #$85
    STA PROJS+1,Y
    LDA #7
    STA PROJS+7,Y
.om_pos:
    LDA ENEMIES+2,X
    STA PROJS+2,Y
    LDA ENEMIES+3,X
    STA PROJS+3,Y
    LDA ENEMIES+4,X
    CLC
    ADC #4
    STA PROJS+4,Y
    LDA #1
    STA PROJS+5,Y
    LDA #90
    STA PROJS+6,Y
    LDA #3
    STA PROJS+8,Y
    RTS

; ============================================================================
; SPECIAL MODES: Batplane Rescue, Castle Smash, Lasso Grab, Tractor Clear
; ============================================================================
StartBatplaneRescue:
    LDA #MODE_BATPLANE
    STA GAME_MODE
    LDA #90
    STA STATE_TMR
    LDA #44
    STA BP_Y
    REP #$20
    .a16
    LDA CAM_X_LO
    STA BP_X_LO
    CLC
    ADC #88
    STA BP_TGT_LO
    SEP #$20
    .a8
    JSR ClearMsgBuf
    LDX #StrBatplane
    STX TW0
    STZ T0
    LDX #18
    JSR WriteMsgStr
    LDA #1
    STA MSG_DIRTY
    RTS

UpdateBatplane:
    REP #$20
    .a16
    LDA BP_X_LO
    CLC
    ADC #2
    STA BP_X_LO
    CLC
    ADC #4
    STA PX_LO
    SEP #$20
    .a8
    LDA BP_Y
    CLC
    ADC #38
    STA PY_LO
    DEC STATE_TMR
    BNE .done
    ; Drop Batman safely back onto solid level!
    STZ PVY_LO
    STZ PVY_HI
    LDA #60
    STA PINVULN
    JSR ClearMsgBuf
    LDA #1
    STA MSG_DIRTY
    LDA #MODE_PLAY
    STA GAME_MODE
.done:
    RTS

StartCastleSmash:
    LDA #MODE_SMASH
    STA GAME_MODE
    STZ SMASH_STG
    LDA #105
    STA STATE_TMR
    JSR ClearMsgBuf
    LDX #StrSmash
    STX TW0
    LDA #1
    STA T0
    LDX #140
    JSR WriteMsgStr
    LDA #1
    STA MSG_DIRTY
    RTS

UpdateCastleSmash:
    LDA SMASH_STG
    BNE .post
    REP #$20
    .a16
    LDA PX_LO
    CLC
    ADC #3
    STA PX_LO
    SEP #$20
    .a8
    DEC STATE_TMR
    LDA STATE_TMR
    CMP #68
    BNE .done
    ; IMPACT! Smash castle masonry tiles to rubble (27)!
    LDA #1
    STA SMASH_STG
    LDA #32
    STA SHAKE_TMR
    LDA #102
    STA T2
    LDA #9
    STA T3
.r_lp:
    LDA #27
    JSR QueueMetatilePatch
    INC T2
    LDA T2
    CMP #107
    BNE .r_lp
    RTS
.post:
    DEC STATE_TMR
    BNE .done
    JSR NextWorldOrVictory
.done:
    RTS

StartLassoFlagClear:
    LDA #MODE_CLEAR
    STA GAME_MODE
    LDA #90
    STA STATE_TMR
    LDA #$08
    JSR AddScoreB1
    JSR RefreshHud
    JSR ClearMsgBuf
    LDX #StrLassoGrab
    STX TW0
    STZ T0
    LDX #212
    JSR WriteMsgStr
    LDA #1
    STA MSG_DIRTY
    RTS

StartTractorClear:
    LDA #MODE_CLEAR
    STA GAME_MODE
    LDA #90
    STA STATE_TMR
    LDA #$05
    JSR AddScoreB1
    JSR RefreshHud
    JSR ClearMsgBuf
    LDX #StrTractor
    STX TW0
    LDA #2
    STA T0
    LDX #210
    JSR WriteMsgStr
    LDA #1
    STA MSG_DIRTY
    RTS

DamagePlayer:
    LDA PINVULN
    BEQ .ch
    RTS
.ch:
    LDA FLOWER_PWR
    BEQ .ls
    STZ FLOWER_PWR
    LDA #60
    STA PINVULN
    JSR RefreshHud
    RTS
.ls:
    JSR LoseLife
    RTS

LoseLife:
    DEC LIVES
    BEQ .go
    LDA #48
    STA T5
    STZ T4
    LDA #176
    STA T6
    JSR LoadWorld
    RTS
.go:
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
    ; Superman smashes straight through the castle!
    LDA HERO_ID
    BNE .norm_clr
    LDA WORLD_IDX
    CMP #3
    BCS .norm_clr
    JSR StartCastleSmash
    RTS
.norm_clr:
    LDA #MODE_CLEAR
    STA GAME_MODE
    LDA #90
    STA STATE_TMR
    LDA #$05
    JSR AddScoreB1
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

NextWorldOrVictory:
    INC WORLD_IDX
    LDA WORLD_IDX
    CMP #4
    BCC .nw
    LDA #MODE_WIN
    STA GAME_MODE
    LDA #200
    STA STATE_TMR
    JSR ClearMsgBuf
    LDX #StrVictory
    STX TW0
    STZ T0
    LDX #206
    JSR WriteMsgStr
    LDA #1
    STA MSG_DIRTY
    RTS
.nw:
    LDA #48
    STA T5
    STZ T4
    LDA #176
    STA T6
    JSR LoadWorld
    RTS

UpdatePause:
    LDA JOY_NEW_H
    AND #JH_START
    BEQ .d
    JSR ClearMsgBuf
    LDA #1
    STA MSG_DIRTY
    LDA #MODE_PLAY
    STA GAME_MODE
.d:
    RTS

UpdateClear:
    DEC STATE_TMR
    BNE .d
    JSR NextWorldOrVictory
.d:
    RTS

UpdateEndScreen:
    LDA JOY_NEW_H
    AND #JH_START
    BEQ .w
    JSR EnterTitle
    RTS
.w:
    DEC STATE_TMR
    BNE .d
    JSR EnterTitle
.d:
    RTS

; ============================================================================
; OAM SPRITE BUILDER
; ============================================================================
BuildOam:
    LDX #0
.cm:
    STZ OAM_BUF,X
    LDA #$E0
    STA OAM_BUF+1,X
    STZ OAM_BUF+2,X
    STZ OAM_BUF+3,X
    INX
    INX
    INX
    INX
    CPX #512
    BNE .cm
    LDX #0
.ch:
    STZ OAM_HI_BUF,X
    INX
    CPX #32
    BNE .ch
    STZ OAM_IDX

    LDA GAME_MODE
    CMP #MODE_TITLE
    BNE .play_oam

    ; Title Screen: 5 heroes + cursor
    STZ T7
.t_lp:
    LDA T7
    TAX
    LDA TitleHeroX,X
    STA T0
    LDA T7
    CMP HERO_ID
    BNE .nb
    LDA FRAME_CNT
    AND #$10
    BEQ .bu
    LDA #138
    BRA .sty
.bu:
    LDA #134
    BRA .sty
.nb:
    LDA #140
.sty:
    STA T1
    LDA T7
    TAX
    LDA HeroBaseTile,X
    STA T2
    LDA T7
    ASL A
    ORA #$20
    STA T3
    LDA #1
    STA T4
    JSR EmitOam

    LDA T7
    CMP HERO_ID
    BNE .tn
    LDA FRAME_CNT
    LSR A
    LSR A
    AND #$03
    CLC
    ADC #114
    STA T1
    LDA #$2E
    STA T2
    LDA #$2C
    STA T3
    LDA #1
    STA T4
    JSR EmitOam
.tn:
    INC T7
    LDA T7
    CMP #5
    BNE .t_lp
    RTS

.play_oam:
    ; 1. Flash afterimage trail
    LDA DASH_TMR
    BEQ .no_tr
    REP #$20
    .a16
    LDA TRAIL_X_LO
    SEC
    SBC CAM_X_LO
    CMP #256
    SEP #$20
    .a8
    BCS .no_tr
    STA T0
    LDA TRAIL_Y
    STA T1
    LDA #$2A                ; Flash jump/dash pose
    STA T2
    LDA #$26                ; Pal 3 (Flash gold/red)
    STA T3
    LDA #1
    STA T4
    JSR EmitOam
.no_tr:

    ; 2. Green Lantern Emerald Construct Bridge (32x16 = 2 sprites!)
    LDA GL_BR_ACT
    BEQ .no_glbr
    REP #$20
    .a16
    LDA GL_BR_X_LO
    SEC
    SBC CAM_X_LO
    CMP #256
    SEP #$20
    .a8
    BCS .no_glbr
    STA T0
    LDA GL_BR_Y
    STA T1
    LDA #$64
    STA T2
    LDA #$28                ; Pal 4 (emerald!)
    STA T3
    LDA #1
    STA T4
    JSR EmitOam
    LDA T0
    CLC
    ADC #16
    STA T0
    JSR EmitOam
.no_glbr:

    ; 3. World 1-3 Moving Sky Lifts (32x16 = 2 sprites each)
    LDA WORLD_IDX
    CMP #2
    BNE .no_lf_d
    LDX #0
.lf_dlp:
    LDA LIFTS+0,X
    BEQ .lf_dnx
    REP #$20
    .a16
    LDA LIFTS+1,X
    SEC
    SBC CAM_X_LO
    CMP #256
    SEP #$20
    .a8
    BCS .lf_dnx
    STA T0
    LDA LIFTS+3,X
    STA T1
    LDA #$66
    STA T2
    LDA #$2C                ; Pal 6 gold
    STA T3
    LDA #1
    STA T4
    PHX
    JSR EmitOam
    LDA T0
    CLC
    ADC #16
    STA T0
    JSR EmitOam
    PLX
.lf_dnx:
    TXA
    CLC
    ADC #8
    TAX
    CPX #16
    BNE .lf_dlp
.no_lf_d:

    ; 4. Wonder Woman Golden Lasso segments (4 chained 8x8 sprites!)
    LDA LASSO_TMR
    BEQ .no_las
    REP #$20
    .a16
    LDA PX_LO
    SEC
    SBC CAM_X_LO
    CMP #256
    SEP #$20
    .a8
    BCS .no_las
    STA T0
    LDA PY_LO
    CLC
    ADC #4
    STA T1
    LDA #$82
    STA T2
    LDA #$24                ; Pal 2 gold lasso
    STA T3
    STZ T4                  ; 8x8
    LDY #4
.las_lp:
    LDA PFACING
    BNE .las_l
    LDA T0
    CLC
    ADC #10
    STA T0
    BRA .las_e
.las_l:
    LDA T0
    SEC
    SBC #10
    STA T0
.las_e:
    PHY
    JSR EmitOam
    PLY
    DEY
    BNE .las_lp
.no_las:

    ; 5. Batplane Rescue sprite + grappling rope!
    LDA GAME_MODE
    CMP #MODE_BATPLANE
    BNE .no_bp
    REP #$20
    .a16
    LDA BP_X_LO
    SEC
    SBC CAM_X_LO
    CMP #256
    SEP #$20
    .a8
    BCS .no_bp
    STA T0
    LDA BP_Y
    STA T1
    LDA #$62                ; Batplane
    STA T2
    LDA #$22                ; Pal 1 (Batman)
    STA T3
    LDA #1
    STA T4
    JSR EmitOam
    ; Rope segments underneath
    LDA T0
    CLC
    ADC #4
    STA T0
    LDA #$88
    STA T2
    STZ T4
    LDY #3
.rp_lp:
    LDA T1
    CLC
    ADC #10
    STA T1
    PHY
    JSR EmitOam
    PLY
    DEY
    BNE .rp_lp
.no_bp:

    ; 6. Castle Smash flying debris!
    LDA GAME_MODE
    CMP #MODE_SMASH
    BNE .no_deb
    LDA SMASH_STG
    BEQ .no_deb
    LDA #120
    STA T0
    LDA FRAME_CNT
    ASL A
    AND #$3F
    CLC
    ADC #96
    STA T1
    LDA #$68
    STA T2
    LDA #$2E
    STA T3
    LDA #1
    STA T4
    JSR EmitOam
    LDA #176
    STA T0
    LDA #124
    STA T1
    JSR EmitOam
.no_deb:

    ; 7. Player Hero Sprite
    LDA PINVULN
    AND #$04
    BNE .sk_pl
    REP #$20
    .a16
    LDA PX_LO
    SEC
    SBC CAM_X_LO
    SEP #$20
    .a8
    STA T0
    LDA PY_LO
    STA T1
    LDA HERO_ID
    TAX
    LDA HeroBaseTile,X
    STA T2
    LDA PON_GROUND
    BNE .cr
    LDA T2
    CLC
    ADC #4
    STA T2
    BRA .pok
.cr:
    LDA PVX_LO
    ORA PVX_HI
    BEQ .pok
    LDA PANIM
    AND #$08
    BEQ .pok
    LDA T2
    CLC
    ADC #2
    STA T2
.pok:
    LDA HERO_ID
    ASL A
    ORA #$20
    STA T3
    LDA PFACING
    BEQ .nhf
    LDA T3
    ORA #$40
    STA T3
.nhf:
    LDA #1
    STA T4
    JSR EmitOam
.sk_pl:

    ; 8. Wonder Woman landing shockwave sparks
    LDA SHOCK_TMR
    BEQ .no_shk_s
    REP #$20
    .a16
    LDA PX_LO
    SEC
    SBC CAM_X_LO
    SEP #$20
    .a8
    SEC
    SBC #12
    STA T0
    LDA PY_LO
    CLC
    ADC #10
    STA T1
    LDA #$89
    STA T2
    LDA #$24
    STA T3
    STZ T4
    JSR EmitOam
    LDA T0
    CLC
    ADC #32
    STA T0
    JSR EmitOam
.no_shk_s:

    ; 9. Projectiles (8x8)
    LDX #0
.p_lp:
    LDA PROJS+0,X
    BEQ .p_nx
    REP #$20
    .a16
    LDA PROJS+2,X
    SEC
    SBC CAM_X_LO
    CMP #256
    SEP #$20
    .a8
    BCS .p_nx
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
    BEQ .pnf
    LDA T3
    ORA #$40
    STA T3
.pnf:
    STZ T4
    PHX
    JSR EmitOam
    PLX
.p_nx:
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

    ; 10. Enemies + Dizzy Stars ($87)!
    LDX #0
.e_lp:
    LDA ENEMIES+0,X
    BNE .e_go
    JMP .e_nx
.e_go:
    REP #$20
    .a16
    LDA ENEMIES+2,X
    SEC
    SBC CAM_X_LO
    CMP #256
    SEP #$20
    .a8
    BCC .e_vis
    JMP .e_nx
.e_vis:
    STA T0
    LDA ENEMIES+4,X
    STA T1
    LDA ENEMIES+1,X
    CMP #3
    BEQ .ds_d
    CMP #2
    BEQ .kp_d
    LDA ENEMIES+7,X
    AND #$08
    BEQ .g0
    LDA #$48
    BRA .ee
.g0:
    LDA #$46
    BRA .ee
.kp_d:
    LDA ENEMIES+7,X
    AND #$08
    BEQ .k0
    LDA #$4C
    BRA .ee
.k0:
    LDA #$4A
.ee:
    STA T2
    LDA #$2A
    STA T3
    ; Spin flip when lassoed!
    LDA ENEMIES+8,X
    CMP #1
    BNE .no_sp_f
    LDA FRAME_CNT
    AND #$04
    BEQ .no_sp_f
    LDA T3
    ORA #$40
    STA T3
.no_sp_f:
    LDA #1
    STA T4
    PHX
    JSR EmitOam
    PLX
    ; Orbiting dizzy star above state 1 or 2 enemy!
    LDA ENEMIES+8,X
    BEQ .e_nx
    LDA T1
    SEC
    SBC #8
    STA T1
    LDA FRAME_CNT
    AND #$07
    CLC
    ADC T0
    STA T0
    LDA #$87
    STA T2
    LDA #$2C
    STA T3
    STZ T4
    PHX
    JSR EmitOam
    PLX
    BRA .e_nx
.ds_d:
    LDA #$4E
    STA T2
    LDA #$2E
    STA T3
    LDA #1
    STA T4
    PHX
    JSR EmitOam
    LDA T1
    CLC
    ADC #16
    STA T1
    LDA #$60
    STA T2
    JSR EmitOam
    PLX
.e_nx:
    REP #$20
    .a16
    TXA
    CLC
    ADC #16
    TAX
    SEP #$20
    .a8
    CPX #128
    BCS .edone
    JMP .e_lp
.edone:
    RTS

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
    LDA T4
    BEQ .nsz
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
    BRA .ob
.b0:
    LDA #$02
    BRA .ob
.b1:
    LDA #$08
    BRA .ob
.b2:
    LDA #$20
.ob:
    ORA OAM_HI_BUF,X
    STA OAM_HI_BUF,X
.nsz:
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
    .word StrW11, StrW12, StrW13, StrW14, StrWB
StrW11:         .byte "W1-1", 0
StrW12:         .byte "W1-2", 0
StrW13:         .byte "W1-3", 0
StrW14:         .byte "W1-4", 0
StrWB:          .byte "VAULT", 0

SecretPtrs:
    .word StrSec0, StrSec1, StrSec2, StrSec3
StrSec0:        .byte "I LIKE MUSHROOM PIZZA!", 0
StrSec1:        .byte "I FEAR SUPERMANS CAPE!", 0
StrSec2:        .byte "I SECRETLY LOVE CATS!", 0
StrSec3:        .byte "I SKIPPED LEG DAY!", 0

StrTitle:       .byte "SUPER DC BROS.", 0
StrSubTitle:    .byte "16-BIT SNES EDITION", 0
StrStart:       .byte "PRESS START", 0
StrWait:        .byte "WAIT", 0
StrPaused:      .byte "PAUSED", 0
StrClear:       .byte "STAGE CLEAR!", 0
StrSmash:       .byte "CASTLE SMASH!", 0
StrBatplane:    .byte "BATPLANE RESCUE!", 0
StrLassoGrab:   .byte "LASSO GRAB!", 0
StrTractor:     .byte "TRACTOR CLEAR!", 0
StrVictory:     .byte "JUSTICE PREVAILS!", 0
StrGameOver:    .byte "GAME OVER", 0

; ============================================================================
; BANK 1 — BG CHR, BG3 FONT, CGRAM, METATILES, BG2 PARALLAX MAP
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
; BANK 2 — OBJ 4BPP SPRITE SHEET
; ============================================================================
.bank 2
.org $8000
ObjChrData:
    .incblob "obj_chr"

; ============================================================================
; BANK 3 — ALL 5 SCROLLABLE WORLDS (1-1, 1-2, 1-3, 1-4, VAULT)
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
World4Grid:
    .incblob "world4_grid"
World4Enemies:
    .incblob "world4_en"
WorldBGrid:
    .incblob "worldb_grid"
WorldBEnemies:
    .incblob "worldb_en"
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
        rom_size_code=0x08,
        country_code=0x01,
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_ROM.write_bytes(rom)

    print(f"Built {OUT_ROM} ({len(rom)} bytes / {len(rom)//1024} KB)")
    print(f"  ResetHandler = ${asm.symbols['ResetHandler']:04X}")
    print(f"  NmiHandler   = ${asm.symbols['NmiHandler']:04X}")
    print(f"  BG CHR       = {len(assets['bg_chr'])} bytes ({len(assets['bg_chr'])//32} 4bpp tiles)")
    print(f"  OBJ CHR      = {len(assets['obj_chr'])} bytes ({len(assets['obj_chr'])//32} 4bpp tiles)")
    print(f"  Metatiles    = {len(assets['metatiles'])//8} (16x16)")
    return OUT_ROM


if __name__ == "__main__":
    build_rom()
