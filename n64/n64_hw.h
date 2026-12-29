/* Bare-metal N64 hardware drivers (VI, SI/PIF Joypad, AI Audio)
 * and crisp 2.5D RGBA5551 software rasterizer (320x240).
 */
#ifndef N64_HW_H
#define N64_HW_H

typedef unsigned char      u8;
typedef signed char        s8;
typedef unsigned short     u16;
typedef signed short       s16;
typedef unsigned int       u32;
typedef signed int         s32;

/* Tiny bare-metal memory helpers (avoids libgcc/libc deps) */
static inline void *n64_memset(void *dst, int c, u32 n) {
    u8 *p = (u8 *)dst;
    while (n--) *p++ = (u8)c;
    return dst;
}
static inline void *n64_memcpy(void *dst, const void *src, u32 n) {
    u8 *d = (u8 *)dst;
    const u8 *s = (const u8 *)src;
    while (n--) *d++ = *s++;
    return dst;
}
void *memset(void *dst, int c, u32 n) { return n64_memset(dst, c, n); }
void *memcpy(void *dst, const void *src, u32 n) { return n64_memcpy(dst, src, n); }

extern void dcache_wb_inval_range(u32 addr, u32 len);
extern void dcache_inval_range(u32 addr, u32 len);

/* Screen & Framebuffer layout (double-buffered 320x240 RGBA5551) */
#define FB_W 320
#define FB_H 240
#define FB_BYTES (FB_W * FB_H * 2)
#define FB0_VIRT 0x80200000u
#define FB1_VIRT 0x80240000u
#define FB0_PHYS 0x00200000u
#define FB1_PHYS 0x00240000u

static int fb_idx = 0;
static u16 *fb = (u16 *)FB0_VIRT;

/* Hardware Registers */
#define REG32(addr) (*(volatile u32 *)(addr))

/* Video Interface (VI) */
#define VI_CTRL     REG32(0xA4400000u)
#define VI_ORIGIN   REG32(0xA4400004u)
#define VI_WIDTH    REG32(0xA4400008u)
#define VI_V_INTR   REG32(0xA440000Cu)
#define VI_CURRENT  REG32(0xA4400010u)
#define VI_BURST    REG32(0xA4400014u)
#define VI_V_SYNC   REG32(0xA4400018u)
#define VI_H_SYNC   REG32(0xA440001Cu)
#define VI_LEAP     REG32(0xA4400020u)
#define VI_H_START  REG32(0xA4400024u)
#define VI_V_START  REG32(0xA4400028u)
#define VI_V_BURST  REG32(0xA440002Cu)
#define VI_X_SCALE  REG32(0xA4400030u)
#define VI_Y_SCALE  REG32(0xA4400034u)

/* Serial Interface (SI / PIF) */
#define SI_DRAM_ADDR      REG32(0xA4800000u)
#define SI_PIF_ADDR_RD64B REG32(0xA4800004u)
#define SI_PIF_ADDR_WR64B REG32(0xA4800010u)
#define SI_STATUS         REG32(0xA4800018u)
#define PIF_TX_BUF        ((volatile u32 *)0xA01F0000u)
#define PIF_RX_BUF        ((volatile u32 *)0xA01F0040u)
#define PIF_TX_PHYS       0x001F0000u
#define PIF_RX_PHYS       0x001F0040u

/* Audio Interface (AI) */
#define AI_DRAM_ADDR REG32(0xA4500000u)
#define AI_LEN       REG32(0xA4500004u)
#define AI_CONTROL   REG32(0xA4500008u)
#define AI_STATUS    REG32(0xA450000Cu)
#define AI_DACRATE   REG32(0xA4500010u)
#define AI_BITRATE   REG32(0xA4500014u)
#define AI_BUF_SIZE  1024  /* ~23ms stereo @ 22050Hz (256 stereo samples) */
#define AI_BUF0      ((volatile s16 *)0xA0280000u)
#define AI_BUF0_PHYS 0x00280000u

/* N64 Controller button bitmasks */
#define BTN_A       0x8000u
#define BTN_B       0x4000u
#define BTN_Z       0x2000u
#define BTN_START   0x1000u
#define BTN_DUP     0x0800u
#define BTN_DDOWN   0x0400u
#define BTN_DLEFT   0x0200u
#define BTN_DRIGHT  0x0100u
#define BTN_L       0x0020u
#define BTN_R       0x0010u
#define BTN_CUP     0x0008u
#define BTN_CDOWN   0x0004u
#define BTN_CLEFT   0x0002u
#define BTN_CRIGHT  0x0001u

typedef struct {
    u16 cur;
    u16 prev;
    u16 down;   /* rising edge */
    s8  sx;
    s8  sy;
    int connected;
} N64Pad;

static N64Pad pad;

static void vi_init(void) {
    /* NTSC 320x240 16-bit RGBA5551, crisp resampling disabled */
    VI_CTRL    = 0x00000302u;
    VI_ORIGIN  = FB0_PHYS;
    VI_WIDTH   = FB_W;
    VI_V_INTR  = 0x00000200u; /* Valid VBlank line (512 < 525) so VI interrupt fires! */
    VI_CURRENT = 0;
    VI_BURST   = 0x03E52239u;
    VI_V_SYNC  = 0x0000020Du;
    VI_H_SYNC  = 0x00000C15u;
    VI_LEAP    = 0x0C150C15u;
    VI_H_START = 0x006C02ECu;
    VI_V_START = 0x002501FFu;
    VI_V_BURST = 0x000E0204u;
    VI_X_SCALE = 0x00000200u;
    VI_Y_SCALE = 0x00000400u;

    /* Clear both framebuffers */
    u32 *p0 = (u32 *)FB0_VIRT;
    u32 *p1 = (u32 *)FB1_VIRT;
    for (u32 i = 0; i < FB_BYTES / 4; i++) { p0[i] = 0x00010001u; p1[i] = 0x00010001u; }
    dcache_wb_inval_range(FB0_VIRT, FB_BYTES);
    dcache_wb_inval_range(FB1_VIRT, FB_BYTES);
    fb_idx = 1;
    fb = (u16 *)FB1_VIRT;
}

static void vi_wait_vblank(void) {
    /* Wait until scanline enters VBlank (with safety cap so emulator never deadlocks) */
    for (volatile u32 guard = 0; guard < 200000u; guard++) {
        if ((VI_CURRENT & 0x3FEu) >= 480u) break;
    }
    VI_CURRENT = 0; /* Acknowledge VI interrupt! */
}

static void vi_swap(void) {
    u32 virt = fb_idx ? FB1_VIRT : FB0_VIRT;
    u32 phys = fb_idx ? FB1_PHYS : FB0_PHYS;
    dcache_wb_inval_range(virt, FB_BYTES);
    vi_wait_vblank();
    VI_ORIGIN = phys;
    fb_idx ^= 1;
    fb = (u16 *)(fb_idx ? FB1_VIRT : FB0_VIRT);
}

static inline void si_wait(void) {
    while (SI_STATUS & 0x03u) { }
}

static void joy_poll(void) {
    pad.prev = pad.cur;
    si_wait();
    for (int i = 0; i < 16; i++) PIF_TX_BUF[i] = 0;
    PIF_TX_BUF[0]  = 0xFF010401u;  /* Read controller 1 status/input */
    PIF_TX_BUF[1]  = 0xFFFFFFFFu;
    PIF_TX_BUF[2]  = 0xFE000000u;  /* End */
    PIF_TX_BUF[15] = 0x00000001u;  /* Execute */
    SI_DRAM_ADDR = PIF_TX_PHYS;
    SI_PIF_ADDR_WR64B = 0x1FC007C0u;
    si_wait();
    SI_DRAM_ADDR = PIF_RX_PHYS;
    SI_PIF_ADDR_RD64B = 0x1FC007C0u;
    si_wait();
    u32 err = (PIF_RX_BUF[0] >> 8) & 0xC0u;
    if (err == 0) {
        u32 w = PIF_RX_BUF[1];
        pad.cur = (u16)((w >> 16) & 0xFFFFu);
        pad.sx  = (s8)((w >> 8) & 0xFFu);
        pad.sy  = (s8)(w & 0xFFu);
        pad.connected = 1;
    } else {
        pad.cur = 0; pad.sx = 0; pad.sy = 0; pad.connected = 0;
    }
    pad.down = (u16)(pad.cur & (u16)(~pad.prev));
}

/* ============================================================================
 * Non-blocking Retro N64 SFX Synthesizer (22050 Hz stereo)
 * ============================================================================ */
enum {
    SFX_NONE = 0, SFX_JUMP, SFX_COIN, SFX_BRICK, SFX_FLOWER, SFX_LASER,
    SFX_BATARANG, SFX_LASSO, SFX_FLASH, SFX_RING, SFX_STOMP, SFX_SMASH,
    SFX_PLANE, SFX_FLATTEN, SFX_CLEAR, SFX_HURT, SFX_SPIN
};

typedef struct {
    int type;
    u32 phase;
    u32 freq;      /* fixed phase step */
    s32 sweep;
    s32 len;       /* remaining samples */
    s32 max_len;
    u32 rng;
} SfxState;

static SfxState sfx;

static void ai_init(void) {
    AI_CONTROL = 1;
    AI_DACRATE = 2207u; /* ~22050 Hz NTSC */
    AI_BITRATE = 15u;
    sfx.type = SFX_NONE;
    sfx.len = 0;
    sfx.rng = 0x13579BDFu;
}

static void play_sfx(int id) {
    sfx.type = id;
    sfx.phase = 0;
    switch (id) {
        case SFX_JUMP:     sfx.freq = 36; sfx.sweep =  3; sfx.len = 2600; break;
        case SFX_COIN:     sfx.freq = 105; sfx.sweep = 0; sfx.len = 3200; break;
        case SFX_BRICK:    sfx.freq = 24; sfx.sweep = -1; sfx.len = 1800; break;
        case SFX_FLOWER:   sfx.freq = 55; sfx.sweep =  2; sfx.len = 5200; break;
        case SFX_LASER:    sfx.freq = 140; sfx.sweep = -3; sfx.len = 2400; break;
        case SFX_BATARANG: sfx.freq = 75; sfx.sweep =  1; sfx.len = 2600; break;
        case SFX_LASSO:    sfx.freq = 92; sfx.sweep = -2; sfx.len = 3000; break;
        case SFX_FLASH:    sfx.freq = 180; sfx.sweep = -5; sfx.len = 2200; break;
        case SFX_RING:     sfx.freq = 118; sfx.sweep =  1; sfx.len = 2800; break;
        case SFX_STOMP:    sfx.freq = 48; sfx.sweep = -2; sfx.len = 1900; break;
        case SFX_SMASH:    sfx.freq = 18; sfx.sweep = -1; sfx.len = 9000; break;
        case SFX_PLANE:    sfx.freq = 26; sfx.sweep =  0; sfx.len = 6000; break;
        case SFX_FLATTEN:  sfx.freq = 64; sfx.sweep = -2; sfx.len = 3600; break;
        case SFX_CLEAR:    sfx.freq = 70; sfx.sweep =  1; sfx.len = 9500; break;
        case SFX_HURT:     sfx.freq = 30; sfx.sweep = -1; sfx.len = 3800; break;
        case SFX_SPIN:     sfx.freq = 80; sfx.sweep =  2; sfx.len = 4800; break;
        default: sfx.len = 0; break;
    }
    sfx.max_len = sfx.len ? sfx.len : 1;
}

static void ai_tick(void) {
    /* Non-blocking push when AI DMA queue is open */
    if (AI_STATUS & 0x80000000u) return;
    if (sfx.len <= 0) return;

    for (int i = 0; i < 256; i++) {
        s16 v = 0;
        if (sfx.len > 0) {
            u32 f = sfx.freq;
            if (sfx.type == SFX_COIN && sfx.len < 2200) f = 148;
            if (sfx.type == SFX_CLEAR) {
                int p = sfx.max_len - sfx.len;
                f = (p < 2200) ? 70 : (p < 4400) ? 88 : (p < 6600) ? 105 : 140;
            }
            sfx.phase = (sfx.phase + f) & 0xFFF;
            s32 amp = (sfx.len * 4600) / sfx.max_len;
            if (sfx.type == SFX_SMASH || sfx.type == SFX_BRICK) {
                sfx.rng = sfx.rng * 1664525u + 1013904223u;
                v = (s16)(((s32)(sfx.rng >> 16) - 32768) * amp / 32768);
            } else {
                v = (sfx.phase < 2048) ? (s16)amp : (s16)(-amp);
            }
            if ((i & 31) == 0 && sfx.sweep != 0) {
                s32 nf = (s32)sfx.freq + sfx.sweep;
                if (nf < 8) nf = 8;
                sfx.freq = (u32)nf;
            }
            sfx.len--;
        }
        AI_BUF0[i * 2]     = v;
        AI_BUF0[i * 2 + 1] = v;
    }
    AI_DRAM_ADDR = AI_BUF0_PHYS;
    AI_LEN = AI_BUF_SIZE;
}

/* ============================================================================
 * 2.5D RGBA5551 Software Rasterizer (320x240)
 * ============================================================================ */
#define RGB(r, g, b) ((u16)(((((u32)(r)) >> 3) << 11) | ((((u32)(g)) >> 3) << 6) | ((((u32)(b)) >> 3) << 1) | 1u))

static inline u16 blend50(u16 dst, u16 src) {
    return (u16)((((dst & 0xF7BEu) >> 1) + ((src & 0xF7BEu) >> 1)) | 1u);
}

static inline void put_px(int x, int y, u16 c) {
    if ((u32)x < FB_W && (u32)y < FB_H) fb[y * FB_W + x] = c;
}

static void fill_rect(int x, int y, int w, int h, u16 c) {
    int x0 = x < 0 ? 0 : x;
    int y0 = y < 0 ? 0 : y;
    int x1 = x + w; if (x1 > FB_W) x1 = FB_W;
    int y1 = y + h; if (y1 > FB_H) y1 = FB_H;
    if (x0 >= x1 || y0 >= y1) return;
    u32 pair = ((u32)c << 16) | c;
    for (int py = y0; py < y1; py++) {
        u16 *row = fb + py * FB_W + x0;
        int len = x1 - x0;
        if (((u32)row & 3u) && len > 0) { *row++ = c; len--; }
        u32 *row32 = (u32 *)row;
        while (len >= 2) { *row32++ = pair; len -= 2; }
        if (len) *((u16 *)row32) = c;
    }
}

static void blend_rect(int x, int y, int w, int h, u16 c) {
    int x0 = x < 0 ? 0 : x;
    int y0 = y < 0 ? 0 : y;
    int x1 = x + w; if (x1 > FB_W) x1 = FB_W;
    int y1 = y + h; if (y1 > FB_H) y1 = FB_H;
    for (int py = y0; py < y1; py++) {
        u16 *row = fb + py * FB_W;
        for (int px = x0; px < x1; px++) row[px] = blend50(row[px], c);
    }
}

static void fill_grad_v(int y0, int y1, u8 r0, u8 g0, u8 b0, u8 r1, u8 g1, u8 b1) {
    if (y0 < 0) y0 = 0;
    if (y1 > FB_H) y1 = FB_H;
    int span = y1 - y0;
    if (span <= 0) return;
    for (int y = y0; y < y1; y++) {
        int t = y - y0;
        u8 r = (u8)(r0 + ((s32)(r1 - r0) * t) / span);
        u8 g = (u8)(g0 + ((s32)(g1 - g0) * t) / span);
        u8 b = (u8)(b0 + ((s32)(b1 - b0) * t) / span);
        u16 c = RGB(r, g, b);
        u32 pair = ((u32)c << 16) | c;
        u32 *row32 = (u32 *)(fb + y * FB_W);
        for (int x = 0; x < FB_W / 2; x++) row32[x] = pair;
    }
}

static void draw_line(int x0, int y0, int x1, int y1, u16 c) {
    int dx = x1 - x0; if (dx < 0) dx = -dx;
    int dy = y1 - y0; if (dy < 0) dy = -dy;
    int sx = x0 < x1 ? 1 : -1;
    int sy = y0 < y1 ? 1 : -1;
    int err = dx - dy;
    for (int guard = 0; guard < 512; guard++) {
        put_px(x0, y0, c);
        if (x0 == x1 && y0 == y1) break;
        int e2 = err << 1;
        if (e2 > -dy) { err -= dy; x0 += sx; }
        if (e2 <  dx) { err += dx; y0 += sy; }
    }
}

static void draw_circle(int cx, int cy, int r, u16 c) {
    if (r <= 0) return;
    int r2 = r * r;
    for (int dy = -r; dy <= r; dy++) {
        int py = cy + dy;
        if ((u32)py >= FB_H) continue;
        for (int dx = -r; dx <= r; dx++) {
            if (dx * dx + dy * dy <= r2) put_px(cx + dx, py, c);
        }
    }
}

static void draw_ring(int cx, int cy, int r, int thick, u16 c) {
    int ro2 = r * r;
    int ri = r - thick; if (ri < 0) ri = 0;
    int ri2 = ri * ri;
    for (int dy = -r; dy <= r; dy++) {
        int py = cy + dy;
        if ((u32)py >= FB_H) continue;
        for (int dx = -r; dx <= r; dx++) {
            int d2 = dx * dx + dy * dy;
            if (d2 <= ro2 && d2 >= ri2) put_px(cx + dx, py, c);
        }
    }
}

static void draw_bevel_3d(int x, int y, int w, int h, u16 top, u16 mid, u16 side, u16 edge) {
    /* 2.5D extruded side depth + crisp bevel */
    fill_rect(x + 2, y - 2, w, 2, top);
    fill_rect(x + w, y - 2, 2, h, side);
    fill_rect(x, y, w, h, mid);
    fill_rect(x, y, w, 1, top);
    fill_rect(x, y, 1, h, top);
    fill_rect(x, y + h - 1, w, 1, edge);
    fill_rect(x + w - 1, y, 1, h, edge);
}

/* Crisp 5x7 uppercase/ASCII bitmap font */
static const u8 FONT5X7[64][7] = {
    {0,0,0,0,0,0,0}, /* 0x20 space */
    {4,4,4,4,4,0,4}, /* ! */
    {10,10,0,0,0,0,0}, /* " */
    {10,31,10,31,10,0,0}, /* # */
    {4,15,20,14,5,30,4}, /* $ */
    {25,25,2,4,8,19,19}, /* % */
    {12,18,20,8,21,18,13}, /* & */
    {4,4,8,0,0,0,0}, /* ' */
    {2,4,8,8,8,4,2}, /* ( */
    {8,4,2,2,2,4,8}, /* ) */
    {0,4,21,14,21,4,0}, /* * */
    {0,4,4,31,4,4,0}, /* + */
    {0,0,0,0,4,4,8}, /* , */
    {0,0,0,31,0,0,0}, /* - */
    {0,0,0,0,0,4,4}, /* . */
    {1,2,2,4,8,8,16}, /* / */
    {14,19,21,21,25,17,14}, /* 0 */
    {4,12,4,4,4,4,14}, /* 1 */
    {14,17,1,6,8,16,31}, /* 2 */
    {30,1,1,14,1,1,30}, /* 3 */
    {2,6,10,18,31,2,2}, /* 4 */
    {31,16,16,30,1,1,30}, /* 5 */
    {14,16,16,30,17,17,14}, /* 6 */
    {31,1,2,4,8,8,8}, /* 7 */
    {14,17,17,14,17,17,14}, /* 8 */
    {14,17,17,15,1,1,14}, /* 9 */
    {0,4,4,0,4,4,0}, /* : */
    {0,4,4,0,4,4,8}, /* ; */
    {2,4,8,16,8,4,2}, /* < */
    {0,0,31,0,31,0,0}, /* = */
    {8,4,2,1,2,4,8}, /* > */
    {14,17,1,6,4,0,4}, /* ? */
    {14,17,21,23,16,16,14}, /* @ */
    {14,17,17,31,17,17,17}, /* A */
    {30,17,17,30,17,17,30}, /* B */
    {15,16,16,16,16,16,15}, /* C */
    {30,17,17,17,17,17,30}, /* D */
    {31,16,16,30,16,16,31}, /* E */
    {31,16,16,30,16,16,16}, /* F */
    {15,16,16,23,17,17,14}, /* G */
    {17,17,17,31,17,17,17}, /* H */
    {14,4,4,4,4,4,14}, /* I */
    {7,2,2,2,18,18,12}, /* J */
    {17,18,20,24,20,18,17}, /* K */
    {16,16,16,16,16,16,31}, /* L */
    {17,27,21,21,17,17,17}, /* M */
    {17,25,21,19,17,17,17}, /* N */
    {14,17,17,17,17,17,14}, /* O */
    {30,17,17,30,16,16,16}, /* P */
    {14,17,17,17,21,18,13}, /* Q */
    {30,17,17,30,20,18,17}, /* R */
    {15,16,16,14,1,1,30}, /* S */
    {31,4,4,4,4,4,4}, /* T */
    {17,17,17,17,17,17,14}, /* U */
    {17,17,17,17,17,10,4}, /* V */
    {17,17,17,21,21,27,17}, /* W */
    {17,17,10,4,10,17,17}, /* X */
    {17,17,10,4,4,4,4}, /* Y */
    {31,1,2,4,8,16,31}, /* Z */
    {14,8,8,8,8,8,14}, /* [ */
    {16,8,8,4,2,2,1}, /* \ */
    {14,2,2,2,2,2,14}, /* ] */
    {4,10,17,0,0,0,0}, /* ^ */
    {0,0,0,0,0,0,31}, /* _ */
};

static void draw_text(int x, int y, const char *s, u16 c, int scale) {
    int cx = x;
    while (*s) {
        char ch = *s++;
        if (ch >= 'a' && ch <= 'z') ch = (char)(ch - 32);
        if (ch >= 0x20 && ch <= 0x5F) {
            const u8 *g = FONT5X7[ch - 0x20];
            for (int r = 0; r < 7; r++) {
                u8 bits = g[r];
                for (int col = 0; col < 5; col++) {
                    if (bits & (16 >> col)) {
                        fill_rect(cx + col * scale + 1, y + r * scale + 1, scale, scale, RGB(12, 12, 20));
                        fill_rect(cx + col * scale, y + r * scale, scale, scale, c);
                    }
                }
            }
        }
        cx += 6 * scale;
    }
}

static int text_width(const char *s, int scale) {
    int n = 0;
    while (*s++) n++;
    return n * 6 * scale;
}

static void draw_int(int x, int y, int val, int digits, u16 c, int scale) {
    char buf[12];
    if (val < 0) val = 0;
    for (int i = digits - 1; i >= 0; i--) {
        buf[i] = (char)('0' + (val % 10));
        val /= 10;
    }
    buf[digits] = 0;
    draw_text(x, y, buf, c, scale);
}

#endif
