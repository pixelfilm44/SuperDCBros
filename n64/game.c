/* ============================================================================
 * Super DC Bros. 64 — Bare-Metal Nintendo 64 Edition
 * 320x240 RGBA5551 2.5D Renderer · All 4 Worlds + Secret Bonus Vaults
 * All 5 Justice League Heroes · Full Superpowers + Reel Parody Mode
 * ============================================================================ */

#include "n64_hw.h"
#include "levels.h"

/* Hero IDs */
#define H_SUPERMAN 0
#define H_BATMAN   1
#define H_WONDER   2
#define H_FLASH    3
#define H_LANTERN  4

/* Game Modes */
#define M_TITLE      0
#define M_PLAY       1
#define M_PAUSE      2
#define M_CLEAR      3
#define M_CASTLESMASH 4
#define M_VICTORY    5
#define M_GAMEOVER   6
#define M_BATPLANE   7
#define M_LASSOFLAG  8

static const char *HERO_NAMES[5] = {
    "SUPERMAN", "BATMAN", "WONDER WMN", "THE FLASH", "G.LANTERN"
};
static const char *HERO_POWERS[5] = {
    "FLIGHT+HEAT", "2X+BATARANG", "LASSO+LEAP", "SPEED+BOLT", "RING+BRIDGE"
};
static const char *SECRETS[4] = {
    "I LIKE MUSHROOM PIZZA!",
    "I FEAR SUPERMAN'S CAPE!",
    "I SECRETLY LOVE CATS!",
    "I SKIPPED LEG DAY!"
};

/* 32-step integer sin lookup (-127..+127) for firebars & dizzy stars */
static const s8 SIN32[32] = {
      0,  25,  49,  71,  90, 106, 117, 125,
    127, 125, 117, 106,  90,  71,  49,  25,
      0, -25, -49, -71, -90,-106,-117,-125,
   -127,-125,-117,-106, -90, -71, -49, -25
};
static inline s32 sin_t(int a) { return SIN32[a & 31]; }
static inline s32 cos_t(int a) { return SIN32[(a + 8) & 31]; }

/* Active world & entities */
static LevelData lv;
static int world_idx = 0;      /* 0..3 main, 4..5 secret vaults */
static int title_world = 0;    /* 0..3 */
static int hero_id = H_SUPERMAN;
static int reel_mode = 1;      /* ON by default for maximum fun! */
static int mode = M_TITLE;
static u32 frame_cnt = 0;
static int score = 0;
static int coins = 0;
static int lives = 3;
static int flower_pwr = 0;     /* 1 = 2x Superpower! */
static int state_tmr = 0;
static int shake_tmr = 0;
static int cam_x = 0;
static int castle_pull = 0;    /* GL tractor beam offset */
static int castle_smashed = 0;

/* Player (24.8 fixed point) */
typedef struct {
    s32 x, y;          /* fixed point << 8 */
    s32 vx, vy;
    int facing;        /* 1 = right, -1 = left */
    int on_ground;
    int ducking;
    int invuln;
    int double_jmp;
    int fire_cd;
    int flight_fuel;   /* Superman: max 210 (3.5s) or 420 (7s with Flower) */
    int flight_cd;     /* Superman: strict 240 (4.0s) recharge cooldown */
    int dash_tmr;      /* Flash lightning dash */
    int anim;
    int lasso_tmr;     /* WW lasso whip active */
    int lasso_x, lasso_y;
    int lasso_flag;
} Player;
static Player pl;

typedef struct {
    int active;
    u8 type;
    s32 x, y;          /* pixels */
    s32 vx, vy;
    int hp;
    int anim;
    int state;         /* 0=patrol, 1=lasso_spin, 2=dizzy_faint */
    int state_tmr;
    int secret_idx;
    int fire_tmr;      /* Darkseid Omega Beam */
} Enemy;
static Enemy enemies[12];

typedef struct {
    int active;
    u8 kind;           /* 0=laser,1=batarang,2=lasso,3=bolt,4=ring,5=omega,6=gl_flatten */
    s32 x, y;          /* fixed << 8 */
    s32 vx, vy;
    int timer;
    int friendly;
    int returning;
} Proj;
static Proj projs[10];

typedef struct {
    int active;
    s32 x, y;          /* fixed << 8 */
    s32 vx, vy;
    int life;
    u16 color;
    int size;
} Particle;
static Particle parts[48];

typedef struct {
    int active;
    s16 x, y, w;
    int timer;
} GlBridge;
static GlBridge gl_bridges[3];

typedef struct {
    s32 x, y;          /* pixels */
    s16 w;
    s16 min_v, max_v;
    s8 vx, vy;
} Lift;
static Lift lifts[6];

typedef struct {
    s16 x, y;
    u8 count;
    s8 speed;
    int angle;         /* fixed << 4 */
} Firebar;
static Firebar firebars[4];

static int bp_x = 0, bp_y = 0, bp_target_x = 0; /* Batplane rescue */
static int smash_stage = 0;
static int secret_counter = 0;

/* Flash afterimage trail */
static s16 trail_x[6], trail_y[6];
static int trail_head = 0;

/* ============================================================================
 * Helpers & Particle FX
 * ============================================================================ */
static u32 rng_s = 0xCAFEBABEu;
static s32 rand_range(s32 lo, s32 hi) {
    rng_s = rng_s * 1664525u + 1013904223u;
    return lo + (s32)((rng_s >> 16) % (u32)(hi - lo + 1));
}

static void spawn_part(int px, int py, s32 vx, s32 vy, int life, u16 col, int sz) {
    for (int i = 0; i < 48; i++) {
        if (!parts[i].active) {
            parts[i] = (Particle){1, px << 8, py << 8, vx, vy, life, col, sz};
            return;
        }
    }
}

static void burst(int px, int py, int n, u16 col, int sz) {
    for (int i = 0; i < n; i++) {
        spawn_part(px, py, rand_range(-520, 520), rand_range(-620, -120),
                   rand_range(16, 36), col, sz);
    }
}

static inline int get_flight_max(void) {
    return flower_pwr ? 420 : 210; /* 7.0s w/ Flower, 3.5s normal */
}

static void load_world(int w, s16 spawn_x, s16 spawn_y) {
    world_idx = w;
    build_level(w, &lv);
    castle_pull = 0;
    castle_smashed = 0;
    shake_tmr = 0;
    smash_stage = 0;

    n64_memset(enemies, 0, sizeof(enemies));
    for (int i = 0; i < lv.enemy_count && i < 12; i++) {
        enemies[i].active = 1;
        enemies[i].type = lv.enemies[i].type;
        enemies[i].x = lv.enemies[i].x;
        enemies[i].y = lv.enemies[i].y;
        enemies[i].vx = -1;
        enemies[i].hp = (lv.enemies[i].type == EN_DARKSEID) ? 6 : 1;
        enemies[i].fire_tmr = 85;
    }

    n64_memset(lifts, 0, sizeof(lifts));
    for (int i = 0; i < lv.lift_count && i < 6; i++) {
        lifts[i].x = lv.lifts[i].x;
        lifts[i].y = lv.lifts[i].y;
        lifts[i].w = lv.lifts[i].w;
        lifts[i].min_v = lv.lifts[i].min_v;
        lifts[i].max_v = lv.lifts[i].max_v;
        lifts[i].vx = lv.lifts[i].vx;
        lifts[i].vy = lv.lifts[i].vy;
    }

    n64_memset(firebars, 0, sizeof(firebars));
    for (int i = 0; i < lv.firebar_count && i < 4; i++) {
        firebars[i].x = lv.firebars[i].x;
        firebars[i].y = lv.firebars[i].y;
        firebars[i].count = lv.firebars[i].count;
        firebars[i].speed = lv.firebars[i].speed;
        firebars[i].angle = 0;
    }

    n64_memset(projs, 0, sizeof(projs));
    n64_memset(parts, 0, sizeof(parts));
    n64_memset(gl_bridges, 0, sizeof(gl_bridges));

    pl.x = (s32)spawn_x << 8;
    pl.y = (s32)spawn_y << 8;
    pl.vx = 0; pl.vy = 0;
    pl.facing = 1;
    pl.on_ground = 1;
    pl.ducking = 0;
    pl.invuln = 0;
    pl.double_jmp = 1;
    pl.fire_cd = 0;
    pl.flight_fuel = get_flight_max();
    pl.flight_cd = 0;
    pl.dash_tmr = 0;
    pl.lasso_tmr = 0;
    pl.lasso_flag = 0;

    cam_x = spawn_x - 100;
    if (cam_x < 0) cam_x = 0;
    int max_cam = (w >= 4) ? (23 * 16 - FB_W) : (MAP_W * 16 - FB_W);
    if (max_cam < 0) max_cam = 0;
    if (cam_x > max_cam) cam_x = max_cam;

    for (int i = 0; i < 6; i++) { trail_x[i] = spawn_x; trail_y[i] = spawn_y; }
    mode = M_PLAY;
}

/* ============================================================================
 * Tile Helpers & Superpower Actions
 * ============================================================================ */
static u8 tile_at_px(int px, int py) {
    int tx = px >> 4;
    int ty = py >> 4;
    if (tx < 0 || tx >= MAP_W || ty < 0 || ty >= MAP_H) return T_AIR;
    return lv.grid[ty][tx];
}

static void damage_player(void) {
    if (pl.invuln > 0) return;
    if (flower_pwr) {
        flower_pwr = 0;
        pl.invuln = 70;
        play_sfx(SFX_HURT);
        burst((pl.x >> 8) + 8, (pl.y >> 8) + 8, 12, RGB(250, 220, 60), 3);
        return;
    }
    lives--;
    play_sfx(SFX_HURT);
    if (lives <= 0) {
        mode = M_GAMEOVER;
        state_tmr = 160;
    } else {
        load_world(world_idx >= 4 ? world_idx - 4 : world_idx, 48, 12 * 16);
        pl.invuln = 60;
    }
}

static void fire_hero_power(void) {
    if (pl.fire_cd > 0) return;
    int px = (pl.x >> 8) + 8;
    int py = (pl.y >> 8) + 8;
    int cd_scale = flower_pwr ? 1 : 2;

    if (hero_id == H_SUPERMAN) {
        /* Kryptonite-Green Heat Vision! */
        for (int i = 0; i < 10; i++) {
            if (!projs[i].active) {
                projs[i] = (Proj){1, 0, pl.x + (pl.facing > 0 ? 12 << 8 : 0), pl.y + (3 << 8),
                                  pl.facing * (flower_pwr ? 1600 : 1200), 0, flower_pwr ? 55 : 40, 1, 0};
                break;
            }
        }
        pl.fire_cd = 9 * cd_scale;
        play_sfx(SFX_LASER);
    }
    else if (hero_id == H_BATMAN) {
        /* Returning Batarang Boomerang! */
        for (int i = 0; i < 10; i++) {
            if (!projs[i].active) {
                projs[i] = (Proj){1, 1, px << 8, py << 8,
                                  pl.facing * (flower_pwr ? 1150 : 900), 0, flower_pwr ? 60 : 48, 1, 0};
                break;
            }
        }
        pl.fire_cd = 11 * cd_scale;
        play_sfx(SFX_BATARANG);
    }
    else if (hero_id == H_WONDER) {
        /* Golden Lasso of Truth Whip! */
        pl.lasso_tmr = flower_pwr ? 22 : 16;
        pl.lasso_x = px + pl.facing * (flower_pwr ? 86 : 56);
        pl.lasso_y = py;
        pl.fire_cd = 12 * cd_scale;
        play_sfx(SFX_LASSO);

        /* Can Wonder Woman lasso the top of the flagpole?! YES! */
        if (lv.flagpole_x >= 0) {
            int fx = lv.flagpole_x * 16 + 8;
            int fy_top = 4 * 16 + 8;
            int dist_x = fx - px; if (dist_x < 0) dist_x = -dist_x;
            int dist_y = fy_top - py; if (dist_y < 0) dist_y = -dist_y;
            if (dist_x <= (flower_pwr ? 110 : 80) && dist_y <= 64) {
                pl.lasso_flag = 1;
                pl.lasso_x = fx;
                pl.lasso_y = fy_top;
                score += 1000;
                play_sfx(SFX_CLEAR);
                mode = M_LASSOFLAG;
                state_tmr = 75;
                return;
            }
        }

        /* Check Lasso hitting bricks or spinning enemies to reveal secrets! */
        int x0 = pl.facing > 0 ? px : pl.lasso_x;
        int x1 = pl.facing > 0 ? pl.lasso_x : px;
        for (int tx = x0 >> 4; tx <= x1 >> 4; tx++) {
            int ty = py >> 4;
            if (tx >= 0 && tx < MAP_W && ty >= 0 && ty < MAP_H) {
                if (lv.grid[ty][tx] == T_BRICK) {
                    lv.grid[ty][tx] = T_AIR;
                    score += 50;
                    burst(tx * 16 + 8, ty * 16 + 8, 8, RGB(200, 96, 48), 3);
                }
            }
        }
        for (int i = 0; i < 12; i++) {
            if (!enemies[i].active || enemies[i].state != 0) continue;
            int ex = enemies[i].x + 8, ey = enemies[i].y + 8;
            if (ex >= x0 - 10 && ex <= x1 + 10 && ey >= py - 22 && ey <= py + 22) {
                if (enemies[i].type == EN_DARKSEID) {
                    enemies[i].hp -= flower_pwr ? 2 : 1;
                    burst(ex, ey, 10, RGB(250, 220, 60), 3);
                    if (enemies[i].hp <= 0) { enemies[i].active = 0; score += 1000; }
                } else {
                    /* Wonder Woman Lasso of Truth: spin toward WW + confess secret! */
                    enemies[i].state = 1;
                    enemies[i].state_tmr = 120;
                    enemies[i].secret_idx = (secret_counter++) & 3;
                    play_sfx(SFX_SPIN);
                }
            }
        }
    }
    else if (hero_id == H_FLASH) {
        /* Lightning Speed Dash + Bolt! */
        pl.dash_tmr = flower_pwr ? 22 : 14;
        pl.vx = pl.facing * (flower_pwr ? 1550 : 1200);
        for (int i = 0; i < 10; i++) {
            if (!projs[i].active) {
                projs[i] = (Proj){1, 3, px << 8, py << 8, pl.facing * 1500, 0, 28, 1, 0};
                break;
            }
        }
        pl.fire_cd = 10 * cd_scale;
        play_sfx(SFX_FLASH);
        burst(px, py, 8, RGB(255, 224, 48), 2);
    }
    else if (hero_id == H_LANTERN) {
        /* If airborne or holding Down: conjure Mid-Air Emerald Construct Bridge! */
        if (!pl.on_ground || (pad.cur & BTN_DDOWN)) {
            int placed = 0;
            for (int i = 0; i < 3; i++) {
                if (!gl_bridges[i].active) {
                    gl_bridges[i] = (GlBridge){1, (s16)(px - 22), (s16)((pl.y >> 8) + 17), 44,
                                               flower_pwr ? 420 : 240};
                    placed = 1;
                    break;
                }
            }
            if (placed) burst(px, (pl.y >> 8) + 18, 10, RGB(64, 255, 112), 2);
        }
        /* Always fire Emerald Ring Blast (flattens pipes in Reel Mode!) */
        for (int i = 0; i < 10; i++) {
            if (!projs[i].active) {
                projs[i] = (Proj){1, 4, px << 8, py << 8,
                                  pl.facing * (flower_pwr ? 1350 : 1000), 0, flower_pwr ? 60 : 42, 1, 0};
                break;
            }
        }
        pl.fire_cd = 10 * cd_scale;
        play_sfx(SFX_RING);
    }
}

static void bump_block(int tx, int ty) {
    u8 t = lv.grid[ty][tx];
    if (t == T_Q_COIN) {
        lv.grid[ty][tx] = T_USED;
        coins++; score += 100;
        play_sfx(SFX_COIN);
        burst(tx * 16 + 8, ty * 16 - 4, 8, RGB(255, 224, 64), 3);
    } else if (t == T_Q_FLOWER) {
        lv.grid[ty][tx] = T_USED;
        flower_pwr = 1;
        score += 300;
        play_sfx(SFX_FLOWER);
        burst(tx * 16 + 8, ty * 16 - 4, 14, RGB(255, 128, 48), 3);
    } else if (t == T_BRICK || t == T_UG_BRK) {
        lv.grid[ty][tx] = T_AIR;
        score += 50;
        play_sfx(SFX_BRICK);
        burst(tx * 16 + 8, ty * 16 + 8, 10, RGB(196, 88, 40), 3);
    }
}

static void trigger_stage_clear(void) {
    if (reel_mode && hero_id == H_SUPERMAN && lv.castle_x >= 0) {
        mode = M_CASTLESMASH;
        smash_stage = 0;
        state_tmr = 120;
        score += 1000;
        play_sfx(SFX_SMASH);
        return;
    }
    mode = M_CLEAR;
    state_tmr = 110;
    score += 500;
    play_sfx(SFX_CLEAR);
}

/* ============================================================================
 * Update Logic (60 FPS fixed step)
 * ============================================================================ */
static void update_particles(void) {
    for (int i = 0; i < 48; i++) {
        if (!parts[i].active) continue;
        parts[i].vy += 28;
        parts[i].x += parts[i].vx;
        parts[i].y += parts[i].vy;
        parts[i].life--;
        if (parts[i].life <= 0) parts[i].active = 0;
    }
}

static void update_title(void) {
    if ((pad.down & BTN_DRIGHT) || (pad.down & BTN_CRIGHT)) hero_id = (hero_id + 1) % 5;
    if ((pad.down & BTN_DLEFT)  || (pad.down & BTN_CLEFT))  hero_id = (hero_id + 4) % 5;
    if (pad.down & BTN_DUP)    title_world = (title_world + 1) & 3;
    if (pad.down & BTN_DDOWN)  title_world = (title_world + 3) & 3;
    if (pad.down & BTN_CUP)    reel_mode ^= 1;
    if (pad.down & BTN_START || pad.down & BTN_A) {
        score = 0; coins = 0; lives = 3; flower_pwr = 0;
        load_world(title_world, 48, 12 * 16);
    }
}

static void update_play(void) {
    if (pad.down & BTN_START) { mode = M_PAUSE; return; }
    if (pad.down & BTN_CUP) reel_mode ^= 1;
    if ((pad.down & BTN_R) || (pad.down & BTN_CRIGHT)) { hero_id = (hero_id + 1) % 5; play_sfx(SFX_COIN); }
    if ((pad.down & BTN_L) || (pad.down & BTN_CLEFT) || (pad.down & BTN_Z)) { hero_id = (hero_id + 4) % 5; play_sfx(SFX_COIN); }

    if (pl.invuln > 0) pl.invuln--;
    if (pl.fire_cd > 0) pl.fire_cd--;
    if (pl.lasso_tmr > 0) pl.lasso_tmr--;
    if (shake_tmr > 0) shake_tmr--;

    /* Superman strict 4.0s flight recharge cooldown */
    if (pl.flight_cd > 0) {
        pl.flight_cd--;
        if (pl.flight_cd == 0) pl.flight_fuel = get_flight_max();
    } else if (pl.on_ground && pl.flight_fuel < get_flight_max()) {
        pl.flight_fuel += 3;
        if (pl.flight_fuel > get_flight_max()) pl.flight_fuel = get_flight_max();
    }

    /* Green Lantern Reel Mode: Tractor Beam pulls castle/flagpole toward him! */
    if (reel_mode && hero_id == H_LANTERN && lv.castle_x >= 0 && (pad.cur & BTN_B) && (pad.cur & BTN_DRIGHT)) {
        if ((pl.x >> 8) > (lv.flagpole_x - 22) * 16 && castle_pull < 180) {
            castle_pull += 2;
        }
    }

    /* Horizontal movement (Analog Stick + D-Pad) */
    int dir = 0;
    if ((pad.cur & BTN_DRIGHT) || pad.sx > 24) dir = 1;
    else if ((pad.cur & BTN_DLEFT) || pad.sx < -24) dir = -1;

    pl.ducking = (pl.on_ground && ((pad.cur & BTN_DDOWN) || pad.sy < -32));

    /* Check entering Secret Warp Pipe while ducking! */
    if (pl.ducking) {
        int px = (pl.x >> 8) + 8;
        int py = (pl.y >> 8) + 16;
        for (int i = 0; i < lv.warp_count; i++) {
            WarpPipe *wp = &lv.warps[i];
            int wx = wp->tile_x * 16;
            if (px >= wx && px <= wx + 32 && py >= wp->tile_y * 16 - 4 && py <= wp->tile_y * 16 + 24) {
                play_sfx(SFX_FLATTEN);
                load_world(wp->dst_world, wp->dst_x, wp->dst_y);
                return;
            }
        }
    }

    if (pl.dash_tmr > 0) {
        pl.dash_tmr--;
        trail_x[trail_head] = (s16)(pl.x >> 8);
        trail_y[trail_head] = (s16)(pl.y >> 8);
        trail_head = (trail_head + 1) % 6;
    } else if (dir != 0 && !pl.ducking) {
        pl.facing = dir;
        s32 spd = (hero_id == H_FLASH) ? (flower_pwr ? 900 : 720) : 512;
        pl.vx = dir * spd;
        pl.anim++;
    } else {
        pl.vx = 0;
    }

    /* Jump (A button) */
    if (pad.down & BTN_A) {
        if (pl.on_ground) {
            pl.vy = (hero_id == H_WONDER) ? -1680 : -1540; /* Clears 4-tile pipes easily! */
            pl.on_ground = 0;
            play_sfx(SFX_JUMP);
        } else if (hero_id == H_BATMAN && pl.double_jmp > 0) {
            pl.double_jmp--;
            pl.vy = -1420;
            play_sfx(SFX_JUMP);
            burst((pl.x >> 8) + 8, (pl.y >> 8) + 16, 6, RGB(192, 200, 224), 2);
        }
    }

    /* Superman 360-degree Flight with strict 3.5s/7s timer & 4s recharge cooldown! */
    if (hero_id == H_SUPERMAN && !pl.on_ground && pl.flight_cd == 0 && pl.flight_fuel > 0 &&
        (pad.cur & BTN_A) && pl.vy > -320) {
        s32 fly_vy = -260;
        if ((pad.cur & BTN_DUP) || pad.sy > 24) fly_vy = -480;
        else if ((pad.cur & BTN_DDOWN) || pad.sy < -24) fly_vy = 260;
        pl.vy = fly_vy;
        pl.flight_fuel--;
        if (pl.flight_fuel == 0) pl.flight_cd = 240; /* Strict 4.0s lockout! */
    }

    /* Variable jump cut */
    if (!(pad.cur & BTN_A) && pl.vy < -420) pl.vy = -420;

    /* Special power (B button) */
    if (pad.down & BTN_B) fire_hero_power();

    /* Gravity */
    pl.vy += 80;
    if (pl.vy > 1300) pl.vy = 1300;

    /* Move X + solid wall collision (Superman flying bulldozes bricks in Reel Mode!) */
    pl.x += pl.vx;
    if (pl.x < 0) pl.x = 0;
    int max_x = ((world_idx >= 4 ? 23 : MAP_W) - 1) * 16 - 16;
    if ((pl.x >> 8) > max_x) pl.x = max_x << 8;

    int mid_y = (pl.y >> 8) + 8;
    int check_x = pl.facing > 0 ? (pl.x >> 8) + 14 : (pl.x >> 8) + 2;
    u8 side_t = tile_at_px(check_x, mid_y);
    if (is_solid_tile(side_t)) {
        int tx = check_x >> 4, ty = mid_y >> 4;
        if (reel_mode && hero_id == H_SUPERMAN && !pl.on_ground && (side_t == T_BRICK || side_t == T_STAIR)) {
            lv.grid[ty][tx] = T_AIR;
            score += 75;
            shake_tmr = 6;
            play_sfx(SFX_BRICK);
            burst(tx * 16 + 8, ty * 16 + 8, 12, RGB(210, 110, 60), 3);
        } else {
            if (pl.facing > 0) pl.x = (tx * 16 - 15) << 8;
            else pl.x = ((tx + 1) * 16 - 1) << 8;
        }
    }

    /* Update moving lifts (World 1-3) */
    int standing_lift_dx = 0;
    for (int i = 0; i < lv.lift_count; i++) {
        Lift *lf = &lifts[i];
        int ox = lf->x, oy = lf->y;
        lf->x += lf->vx; lf->y += lf->vy;
        if (lf->vx != 0 && (lf->x < lf->min_v || lf->x > lf->max_v)) lf->vx = (s8)-lf->vx;
        if (lf->vy != 0 && (lf->y < lf->min_v || lf->y > lf->max_v)) lf->vy = (s8)-lf->vy;
        /* Carry player if standing on lift */
        int px = (pl.x >> 8) + 8, py = (pl.y >> 8) + 16;
        if (pl.vy >= 0 && px >= ox && px <= ox + lf->w && py >= oy - 4 && py <= oy + 8) {
            pl.y = (lf->y - 16) << 8;
            pl.vy = 0; pl.on_ground = 1; pl.double_jmp = 1;
            standing_lift_dx = lf->x - ox;
        }
    }
    pl.x += standing_lift_dx << 8;

    /* Move Y + ceiling / floor collision */
    pl.y += pl.vy;
    if ((pl.y >> 8) > FB_H - 4) {
        if (reel_mode && hero_id == H_BATMAN) {
            /* Batman Reel Mode: Batplane pit rescue! */
            mode = M_BATPLANE;
            bp_x = cam_x - 50;
            bp_y = 48;
            bp_target_x = (pl.x >> 8) + 48;
            if (bp_target_x < 48) bp_target_x = 48;
            state_tmr = 95;
            play_sfx(SFX_PLANE);
            return;
        }
        damage_player();
        return;
    }

    if (pl.vy < 0) {
        int hx = (pl.x >> 8) + 8, hy = (pl.y >> 8) + 1;
        if (is_solid_tile(tile_at_px(hx, hy))) {
            bump_block(hx >> 4, hy >> 4);
            pl.y = (((hy >> 4) + 1) * 16) << 8;
            pl.vy = 0;
        }
        pl.on_ground = 0;
    } else {
        int fx0 = (pl.x >> 8) + 4, fx1 = (pl.x >> 8) + 12, fy = (pl.y >> 8) + 16;
        int hit = 0;
        if (is_solid_tile(tile_at_px(fx0, fy)) || is_solid_tile(tile_at_px(fx1, fy))) {
            pl.y = (((fy >> 4) - 1) * 16) << 8;
            hit = 1;
        }
        /* Green Lantern temporary emerald construct bridges! */
        for (int i = 0; i < 3; i++) {
            if (!gl_bridges[i].active) continue;
            if (fx1 >= gl_bridges[i].x && fx0 <= gl_bridges[i].x + gl_bridges[i].w &&
                fy >= gl_bridges[i].y && fy <= gl_bridges[i].y + 8) {
                pl.y = (gl_bridges[i].y - 16) << 8;
                hit = 1;
            }
        }
        if (hit) {
            if (!pl.on_ground && reel_mode && hero_id == H_WONDER && pl.vy > 900) {
                shake_tmr = 5;
                burst((pl.x >> 8) + 8, (pl.y >> 8) + 16, 10, RGB(255, 212, 64), 3);
            }
            pl.vy = 0; pl.on_ground = 1; pl.double_jmp = 1;
        } else {
            pl.on_ground = 0;
        }
    }

    /* Update GL bridges lifetime */
    for (int i = 0; i < 3; i++) {
        if (gl_bridges[i].active && --gl_bridges[i].timer <= 0) gl_bridges[i].active = 0;
    }

    /* Triggers: Coins, Flagpole, Golden Axe, Lava */
    int cx = (pl.x >> 8) + 8, cy = (pl.y >> 8) + 8;
    u8 ct = tile_at_px(cx, cy);
    if (ct == T_COIN) {
        lv.grid[cy >> 4][cx >> 4] = T_AIR;
        coins++; score += 50;
        play_sfx(SFX_COIN);
        burst(cx, cy, 6, RGB(255, 224, 64), 2);
    } else if (ct == T_LAVA_TOP || ct == T_LAVA) {
        damage_player();
        return;
    } else if (ct == T_AXE) {
        /* World 1-4: Golden Axe collapses Darkseid's bridge! */
        for (int bx = 70; bx <= 84; bx++) lv.grid[11][bx] = T_AIR;
        for (int i = 0; i < 12; i++) if (enemies[i].type == EN_DARKSEID) enemies[i].active = 0;
        shake_tmr = 25;
        burst(78 * 16, 11 * 16, 20, RGB(255, 160, 40), 4);
        trigger_stage_clear();
        return;
    } else if (lv.flagpole_x >= 0 && cx >= (lv.flagpole_x * 16 - castle_pull) + 4) {
        trigger_stage_clear();
        return;
    }

    /* Update Rotating Firebars (Kryptonite-green when Superman is active!) */
    for (int i = 0; i < lv.firebar_count; i++) {
        firebars[i].angle += firebars[i].speed;
        int ang = firebars[i].angle >> 4;
        for (int b = 1; b <= firebars[i].count; b++) {
            int bx = firebars[i].x + (cos_t(ang) * b * 10) / 127;
            int by = firebars[i].y + (sin_t(ang) * b * 10) / 127;
            int dx = bx - cx; if (dx < 0) dx = -dx;
            int dy = by - cy; if (dy < 0) dy = -dy;
            if (dx < 8 && dy < 8) { damage_player(); return; }
        }
    }

    /* Update Projectiles */
    for (int i = 0; i < 10; i++) {
        Proj *p = &projs[i];
        if (!p->active) continue;
        p->x += p->vx; p->y += p->vy;
        if (p->kind == 1 && p->timer < 24 && !p->returning) {
            p->returning = 1; p->vx = -p->vx; /* Batarang returns! */
        }
        if (--p->timer <= 0) { p->active = 0; continue; }
        int px = p->x >> 8, py = p->y >> 8;

        /* Green Lantern Reel Mode: Ring Blast flattens warp pipes flat! */
        if (reel_mode && p->kind == 4) {
            int tx = px >> 4, ty = py >> 4;
            if (tx >= 0 && tx < MAP_W && ty >= 0 && ty < MAP_H) {
                u8 pt = lv.grid[ty][tx];
                if (pt == T_PIPE_TL || pt == T_PIPE_TR || pt == T_PIPE_BL || pt == T_PIPE_BR) {
                    for (int ry = 5; ry <= 12; ry++) {
                        u8 rt = lv.grid[ry][tx];
                        if (rt == T_PIPE_TL || rt == T_PIPE_TR || rt == T_PIPE_BL || rt == T_PIPE_BR)
                            lv.grid[ry][tx] = (ry == 12) ? T_PIPE_FLAT : T_AIR;
                    }
                    play_sfx(SFX_FLATTEN);
                    burst(tx * 16 + 8, 12 * 16, 12, RGB(64, 255, 112), 3);
                    p->active = 0;
                    continue;
                }
            }
        }

        if (p->friendly) {
            for (int e = 0; e < 12; e++) {
                if (!enemies[e].active) continue;
                int dx = px - (enemies[e].x + 8); if (dx < 0) dx = -dx;
                int dy = py - (enemies[e].y + 8); if (dy < 0) dy = -dy;
                if (dx < 14 && dy < (enemies[e].type == EN_DARKSEID ? 28 : 16)) {
                    p->active = 0;
                    enemies[e].hp -= flower_pwr ? 2 : 1;
                    burst(enemies[e].x + 8, enemies[e].y + 8, 8, RGB(255, 224, 96), 2);
                    if (enemies[e].hp <= 0) {
                        enemies[e].active = 0;
                        score += (enemies[e].type == EN_DARKSEID) ? 1000 : 150;
                        play_sfx(SFX_STOMP);
                    }
                    break;
                }
            }
        } else {
            int dx = px - cx; if (dx < 0) dx = -dx;
            int dy = py - cy; if (dy < 0) dy = -dy;
            if (dx < 10 && dy < 12) { p->active = 0; damage_player(); return; }
        }
    }

    /* Update Enemies */
    for (int i = 0; i < 12; i++) {
        Enemy *e = &enemies[i];
        if (!e->active) continue;
        e->anim++;

        if (e->state == 1) {
            /* Wonder Woman Lasso spin confession -> dizzy faint! */
            int target_x = (pl.x >> 8) + pl.facing * 26;
            e->x += (target_x - e->x) / 6;
            if (--e->state_tmr <= 0) { e->state = 2; e->state_tmr = 55; }
            continue;
        }
        if (e->state == 2) {
            if (--e->state_tmr <= 0) { e->active = 0; score += 200; }
            continue;
        }

        if ((frame_cnt & 1) == 0) {
            e->x += e->vx;
            int wx = e->vx < 0 ? e->x : e->x + 15;
            if (is_solid_tile(tile_at_px(wx, e->y + 8))) e->vx = -e->vx;
        }

        /* Darkseid fires Omega Beam (turns Kryptonite-green when Superman is active!) */
        if (e->type == EN_DARKSEID) {
            if (--e->fire_tmr <= 0) {
                e->fire_tmr = 100;
                for (int k = 0; k < 10; k++) {
                    if (!projs[k].active) {
                        projs[k] = (Proj){1, 5, e->x << 8, (e->y + 8) << 8, -720, 0, 120, 0, 0};
                        break;
                    }
                }
            }
        }

        /* Player vs Enemy collision */
        int dx = (e->x + 8) - cx; if (dx < 0) dx = -dx;
        int dy = (e->y + 8) - cy; if (dy < 0) dy = -dy;
        if (dx < 13 && dy < 15) {
            if (pl.dash_tmr > 0) {
                e->hp -= 2;
                if (e->hp <= 0) { e->active = 0; score += 200; play_sfx(SFX_STOMP); }
                burst(e->x + 8, e->y + 8, 10, RGB(255, 224, 48), 3);
            } else if (pl.vy > 0 && (pl.y >> 8) < e->y) {
                pl.vy = -1050;
                e->hp--;
                play_sfx(SFX_STOMP);
                if (e->hp <= 0) { e->active = 0; score += 100; }
            } else {
                damage_player();
                return;
            }
        }
    }

    /* Smooth camera follow */
    int target_cam = (pl.x >> 8) - 120;
    if (target_cam > cam_x) cam_x = target_cam;
    int max_cam = (world_idx >= 4) ? 0 : (MAP_W * 16 - FB_W);
    if (cam_x < 0) cam_x = 0;
    if (cam_x > max_cam) cam_x = max_cam;

    update_particles();
}

/* ============================================================================
 * 2.5D N64 Rendering
 * ============================================================================ */
static void draw_hero(int sx, int sy, int id, int facing, int frame, int duck, int flying) {
    /* Palette colors per Justice League hero */
    u16 suit = RGB(24, 88, 224), cape = RGB(216, 32, 32), acc = RGB(250, 208, 48), hair = RGB(24, 24, 32);
    if (id == H_BATMAN)  { suit = RGB(96, 108, 128); cape = RGB(36, 40, 56); acc = RGB(248, 208, 48); hair = RGB(24, 28, 40); }
    if (id == H_WONDER)  { suit = RGB(216, 36, 48);  cape = RGB(24, 72, 196); acc = RGB(250, 212, 48); hair = RGB(24, 20, 32); }
    if (id == H_FLASH)   { suit = RGB(232, 40, 36);  cape = RGB(248, 208, 32); acc = RGB(255, 244, 128); hair = RGB(232, 40, 36); }
    if (id == H_LANTERN) { suit = RGB(32, 184, 72);  cape = RGB(24, 28, 36); acc = RGB(120, 255, 136); hair = RGB(72, 48, 32); }

    u16 skin = RGB(248, 196, 152);
    u16 dark = RGB(16, 16, 24);
    int dy = duck ? 4 : 0;
    int bh = duck ? 10 : 12;

    /* Shadow ellipse */
    blend_rect(sx + 1, sy + 15, 14, 3, RGB(12, 12, 20));

    /* Billowing cape for Superman & Batman */
    if (id == H_SUPERMAN || id == H_BATMAN) {
        int wave = (frame & 8) ? 2 : 0;
        if (facing > 0) {
            draw_line(sx + 4, sy + 5 + dy, sx - 4 - (flying ? 4 : 0), sy + 13 + wave, cape);
            fill_rect(sx - 3 - (flying ? 3 : 0), sy + 6 + dy, 6, 8 + wave, cape);
        } else {
            fill_rect(sx + 13, sy + 6 + dy, 6 + (flying ? 3 : 0), 8 + wave, cape);
        }
    }

    /* Legs / stride */
    int stride = ((frame & 8) && !duck) ? 2 : 0;
    fill_rect(sx + 3 - stride, sy + 12, 4, 4, (id == H_WONDER) ? skin : suit);
    fill_rect(sx + 9 + stride, sy + 12, 4, 4, (id == H_WONDER) ? skin : suit);
    fill_rect(sx + 3 - stride, sy + 14, 4, 3, (id == H_SUPERMAN || id == H_WONDER) ? RGB(216, 32, 32) : (id == H_FLASH ? acc : cape));
    fill_rect(sx + 9 + stride, sy + 14, 4, 3, (id == H_SUPERMAN || id == H_WONDER) ? RGB(216, 32, 32) : (id == H_FLASH ? acc : cape));

    /* Torso + iconic emblem */
    fill_rect(sx + 3, sy + 5 + dy, 10, bh - 4, suit);
    fill_rect(sx + 5, sy + 7 + dy, 6, 3, acc);
    if (id == H_WONDER) fill_rect(sx + 3, sy + 10 + dy, 10, 3, cape); /* blue star skirt */
    if (id == H_LANTERN) fill_rect(sx + 6, sy + 7 + dy, 4, 4, RGB(255, 255, 255));

    /* Head + distinctive silhouette */
    fill_rect(sx + 3, sy + dy, 10, 6, dark);
    fill_rect(sx + 4, sy + 2 + dy, 8, 4, skin);
    fill_rect(sx + 3, sy + dy, 10, 2, hair);
    if (id == H_BATMAN) {
        /* Bat-ears! */
        fill_rect(sx + 3, sy - 3 + dy, 2, 4, cape);
        fill_rect(sx + 11, sy - 3 + dy, 2, 4, cape);
        fill_rect(sx + 4, sy + 1 + dy, 8, 3, cape);
        fill_rect(sx + 5, sy + 2 + dy, 2, 1, RGB(255, 255, 255));
        fill_rect(sx + 9, sy + 2 + dy, 2, 1, RGB(255, 255, 255));
    } else if (id == H_WONDER) {
        fill_rect(sx + 3, sy + 1 + dy, 10, 2, acc); /* Gold tiara */
    } else if (id == H_FLASH) {
        fill_rect(sx + 3, sy + dy, 10, 3, suit);
        fill_rect(sx + 1, sy + 1 + dy, 2, 3, acc); /* Lightning ear-wings */
        fill_rect(sx + 13, sy + 1 + dy, 2, 3, acc);
    } else if (id == H_SUPERMAN && (pl.fire_cd > 10 || flying)) {
        /* Glowing Kryptonite-green heat vision eyes! */
        fill_rect(sx + 5, sy + 3 + dy, 2, 1, RGB(72, 255, 88));
        fill_rect(sx + 9, sy + 3 + dy, 2, 1, RGB(72, 255, 88));
    } else if (id == H_LANTERN) {
        fill_rect(sx + 4, sy + 2 + dy, 8, 2, suit); /* Emerald domino mask */
        fill_rect(sx + 5, sy + 2 + dy, 2, 1, RGB(255, 255, 255));
        fill_rect(sx + 9, sy + 2 + dy, 2, 1, RGB(255, 255, 255));
    }

    /* Subtle green aura ring when Lantern or Flower 2X active */
    if (flower_pwr && (frame_cnt & 4)) {
        draw_ring(sx + 8, sy + 8, 11, 1, RGB(255, 232, 80));
    }
}

static void draw_sky_bg(u8 theme, int parallax_x) {
    if (theme == THEME_OVERWORLD) {
        fill_grad_v(0, FB_H, 56, 128, 240, 148, 208, 252);
        /* Puffy clouds */
        for (int i = 0; i < 6; i++) {
            int cx = ((i * 96 - (parallax_x >> 2)) % 576 + 576) % 576 - 60;
            int cy = 42 + (i & 1) * 18;
            draw_circle(cx, cy, 12, RGB(248, 248, 252));
            draw_circle(cx + 14, cy - 4, 15, RGB(248, 248, 252));
            draw_circle(cx + 28, cy, 12, RGB(248, 248, 252));
        }
    } else if (theme == THEME_UNDERGROUND) {
        fill_grad_v(0, FB_H, 12, 18, 42, 24, 40, 72);
    } else if (theme == THEME_SUNSET) {
        fill_grad_v(0, 140, 120, 48, 128, 248, 144, 64);
        fill_grad_v(140, FB_H, 248, 144, 64, 248, 208, 96);
        draw_circle(235, 118, 34, RGB(255, 236, 148));
    } else {
        fill_grad_v(0, FB_H, 24, 10, 18, 72, 22, 16);
    }

    /* Parallax Metropolis Skyline Silhouette */
    if (theme != THEME_UNDERGROUND && theme != THEME_CASTLE) {
        u16 bcol = (theme == THEME_SUNSET) ? RGB(72, 36, 68) : RGB(68, 96, 148);
        u16 wcol = RGB(255, 224, 120);
        for (int i = 0; i < 14; i++) {
            int bx = ((i * 44 - (parallax_x >> 1)) % 616 + 616) % 616 - 44;
            int bh = 44 + ((i * 29) % 52);
            fill_rect(bx, 208 - bh, 30, bh + 32, bcol);
            for (int wy = 208 - bh + 6; wy < 200; wy += 10) {
                for (int wx = bx + 5; wx < bx + 24; wx += 8) {
                    if (((wx + wy + i) & 3) == 0) fill_rect(wx, wy, 3, 4, wcol);
                }
            }
        }
    }
}

static void draw_tile(int sx, int sy, u8 t) {
    switch (t) {
        case T_GROUND:
            fill_rect(sx, sy, 16, 16, RGB(152, 84, 44));
            fill_rect(sx, sy, 16, 5, RGB(48, 176, 48));
            fill_rect(sx, sy, 16, 2, RGB(112, 232, 72));
            fill_rect(sx + 3, sy + 9, 3, 2, RGB(104, 52, 24));
            fill_rect(sx + 10, sy + 12, 3, 2, RGB(104, 52, 24));
            break;
        case T_DIRT:
            fill_rect(sx, sy, 16, 16, RGB(136, 72, 36));
            fill_rect(sx + 4, sy + 4, 3, 2, RGB(96, 48, 24));
            fill_rect(sx + 11, sy + 11, 3, 2, RGB(96, 48, 24));
            break;
        case T_BRICK:
            draw_bevel_3d(sx, sy, 16, 16, RGB(232, 136, 80), RGB(192, 88, 40), RGB(120, 48, 20), RGB(64, 24, 12));
            fill_rect(sx, sy + 7, 16, 2, RGB(64, 24, 12));
            fill_rect(sx + 7, sy, 2, 8, RGB(64, 24, 12));
            break;
        case T_Q_COIN:
        case T_Q_FLOWER: {
            u16 pulse = (frame_cnt & 16) ? RGB(255, 232, 96) : RGB(248, 196, 48);
            draw_bevel_3d(sx, sy, 16, 16, RGB(255, 248, 184), pulse, RGB(168, 96, 16), RGB(72, 36, 8));
            draw_text(sx + 5, sy + 4, "?", RGB(104, 48, 8), 1);
            break;
        }
        case T_USED:
            draw_bevel_3d(sx, sy, 16, 16, RGB(168, 128, 96), RGB(120, 88, 64), RGB(72, 48, 32), RGB(40, 24, 16));
            break;
        case T_STAIR:
            draw_bevel_3d(sx, sy, 16, 16, RGB(216, 212, 204), RGB(152, 144, 136), RGB(88, 80, 72), RGB(48, 40, 36));
            break;
        case T_PIPE_TL: case T_WARP_PIPE:
            fill_rect(sx, sy, 16, 16, RGB(36, 168, 40));
            fill_rect(sx + 2, sy, 4, 16, RGB(144, 248, 112));
            fill_rect(sx, sy, 16, 2, RGB(16, 64, 20));
            fill_rect(sx, sy + 6, 16, 2, RGB(16, 64, 20));
            break;
        case T_PIPE_TR: case T_WARP_PIPE2:
            fill_rect(sx, sy, 16, 16, RGB(28, 128, 32));
            fill_rect(sx + 13, sy, 3, 16, RGB(16, 64, 20));
            fill_rect(sx, sy, 16, 2, RGB(16, 64, 20));
            fill_rect(sx, sy + 6, 16, 2, RGB(16, 64, 20));
            break;
        case T_PIPE_BL:
            fill_rect(sx + 1, sy, 15, 16, RGB(36, 168, 40));
            fill_rect(sx + 3, sy, 4, 16, RGB(144, 248, 112));
            break;
        case T_PIPE_BR:
            fill_rect(sx, sy, 15, 16, RGB(28, 128, 32));
            fill_rect(sx + 12, sy, 3, 16, RGB(16, 64, 20));
            break;
        case T_PIPE_FLAT:
            fill_rect(sx - 2, sy + 11, 20, 5, RGB(48, 224, 64));
            fill_rect(sx - 2, sy + 11, 20, 2, RGB(160, 255, 152));
            break;
        case T_POLE:
            fill_rect(sx + 6 - castle_pull, sy, 4, 16, RGB(216, 224, 232));
            fill_rect(sx + 7 - castle_pull, sy, 1, 16, RGB(255, 255, 255));
            break;
        case T_POLE_TOP:
            fill_rect(sx + 6 - castle_pull, sy + 8, 4, 8, RGB(216, 224, 232));
            draw_circle(sx + 8 - castle_pull, sy + 6, 5, RGB(250, 212, 48));
            fill_rect(sx + 10 - castle_pull, sy + 10, 14, 9, RGB(224, 40, 40));
            break;
        case T_CASTLE:
            if (!castle_smashed) {
                fill_rect(sx - castle_pull, sy, 16, 16, RGB(136, 132, 128));
                fill_rect(sx - castle_pull, sy + 7, 16, 1, RGB(64, 60, 56));
                fill_rect(sx + 7 - castle_pull, sy, 1, 8, RGB(64, 60, 56));
            }
            break;
        case T_BATTL:
            if (!castle_smashed) {
                fill_rect(sx - castle_pull, sy + 6, 16, 10, RGB(160, 156, 152));
                fill_rect(sx + 1 - castle_pull, sy + 1, 5, 6, RGB(180, 176, 172));
                fill_rect(sx + 10 - castle_pull, sy + 1, 5, 6, RGB(180, 176, 172));
            }
            break;
        case T_DOOR:
            if (!castle_smashed) fill_rect(sx - castle_pull, sy, 16, 16, RGB(20, 16, 28));
            break;
        case T_COIN: {
            int cw = (frame_cnt & 16) ? 8 : 5;
            draw_circle(sx + 8, sy + 8, cw > 5 ? 6 : 4, RGB(255, 224, 48));
            fill_rect(sx + 7, sy + 5, 2, 6, RGB(255, 248, 184));
            break;
        }
        case T_UG_GND:
        case T_UG_BRK:
            draw_bevel_3d(sx, sy, 16, 16, RGB(88, 152, 200), RGB(40, 88, 136), RGB(20, 48, 84), RGB(12, 24, 48));
            break;
        case T_OBS:
            draw_bevel_3d(sx, sy, 16, 16, RGB(112, 104, 128), RGB(64, 56, 80), RGB(36, 30, 48), RGB(16, 12, 24));
            break;
        case T_BRIDGE:
            fill_rect(sx, sy, 16, 6, RGB(192, 120, 52));
            fill_rect(sx, sy, 16, 2, RGB(240, 184, 96));
            break;
        case T_LAVA_TOP: {
            int wave = (frame_cnt & 8) ? 1 : 0;
            fill_rect(sx, sy + 4, 16, 12, RGB(224, 64, 16));
            fill_rect(sx, sy + 2 + wave, 16, 4, RGB(255, 192, 48));
            break;
        }
        case T_LAVA:
            fill_rect(sx, sy, 16, 16, RGB(196, 40, 16));
            break;
        case T_AXE:
            fill_rect(sx + 7, sy + 4, 3, 12, RGB(192, 128, 48));
            draw_circle(sx + 6, sy + 6, 5, RGB(255, 224, 48));
            break;
        case T_SKY_PLAT:
            draw_bevel_3d(sx, sy, 16, 8, RGB(255, 208, 128), RGB(216, 136, 56), RGB(136, 72, 24), RGB(64, 28, 12));
            break;
    }
}

static void draw_hud(void) {
    /* Translucent top overlay HUD */
    blend_rect(0, 0, FB_W, 24, RGB(12, 16, 32));
    draw_text(8, 4, HERO_NAMES[hero_id], RGB(255, 232, 96), 1);
    draw_int(8, 14, score, 6, RGB(255, 255, 255), 1);

    draw_circle(114, 11, 4, RGB(255, 224, 48));
    draw_int(121, 8, coins, 2, RGB(255, 255, 255), 1);

    draw_text(152, 4, "W", RGB(180, 200, 240), 1);
    draw_text(160, 4, WORLD_NAMES[world_idx], RGB(255, 255, 255), 1);

    if (flower_pwr) draw_text(152, 14, "2X", RGB(255, 160, 48), 1);
    if (reel_mode)  draw_text(172, 14, "REEL", RGB(96, 255, 128), 1);

    draw_text(274, 4, "HP", RGB(248, 80, 80), 1);
    draw_int(292, 4, lives, 1, RGB(255, 255, 255), 1);

    /* Live Superman Flight / 4-second Cooldown Bar */
    if (hero_id == H_SUPERMAN) {
        int bx = 212, by = 14, bw = 96;
        fill_rect(bx - 1, by - 1, bw + 2, 7, RGB(20, 24, 40));
        if (pl.flight_cd > 0) {
            int fill = ((240 - pl.flight_cd) * bw) / 240;
            fill_rect(bx, by, fill, 5, RGB(248, 72, 64));
            draw_text(bx, by - 10, "RECHG", RGB(255, 128, 120), 1);
        } else {
            int fmax = get_flight_max();
            int fill = (pl.flight_fuel * bw) / fmax;
            fill_rect(bx, by, fill, 5, RGB(72, 248, 96));
            draw_text(bx, by - 10, "FLY", RGB(120, 255, 140), 1);
        }
    }
}

static void render_title(void) {
    draw_sky_bg(THEME_OVERWORLD, (int)frame_cnt);
    /* 2.5D Pedestal */
    draw_bevel_3d(28, 184, 264, 40, RGB(144, 176, 224), RGB(56, 76, 120), RGB(28, 36, 64), RGB(12, 16, 32));
    fill_rect(0, 224, FB_W, 16, RGB(48, 168, 48));

    draw_text((FB_W - text_width("SUPER DC BROS 64", 2)) / 2, 20, "SUPER DC BROS 64", RGB(255, 224, 48), 2);
    draw_text((FB_W - text_width("NINTENDO 64 EDITION", 1)) / 2, 44, "NINTENDO 64 EDITION", RGB(160, 240, 255), 1);

    /* World & Reel selectors */
    draw_text(74, 62, "WORLD:", RGB(255, 255, 255), 1);
    draw_text(116, 62, WORLD_NAMES[title_world], RGB(255, 224, 48), 1);
    draw_text(168, 62, reel_mode ? "REEL:ON" : "REEL:OFF",
              reel_mode ? RGB(96, 255, 128) : RGB(200, 140, 140), 1);

    /* All 5 Heroes standing on pedestal */
    for (int i = 0; i < 5; i++) {
        int hx = 48 + i * 52;
        int hy = (i == hero_id) ? 160 - ((frame_cnt & 16) ? 6 : 2) : 166;
        draw_hero(hx, hy, i, 1, (int)frame_cnt, 0, i == hero_id);
        if (i == hero_id) {
            draw_circle(hx + 8, hy - 14, 4, RGB(255, 224, 48));
        }
    }

    const char *hn = HERO_NAMES[hero_id];
    draw_text((FB_W - text_width(hn, 1)) / 2, 194, hn, RGB(255, 232, 96), 1);
    const char *hp = HERO_POWERS[hero_id];
    draw_text((FB_W - text_width(hp, 1)) / 2, 206, hp, RGB(200, 236, 255), 1);

    if ((frame_cnt & 31) < 22) {
        const char *st = "PRESS START";
        draw_text((FB_W - text_width(st, 1)) / 2, 114, st, RGB(255, 88, 72), 1);
    }
    draw_text(30, 228, "A:JMP B:PWR L/R:SWAP C-UP:REEL", RGB(255, 255, 255), 1);
}

static void render_play(void) {
    int sx_off = cam_x;
    if (shake_tmr > 0) sx_off += rand_range(-4, 4);

    draw_sky_bg(lv.theme, sx_off);

    /* Visible tiles */
    int tx0 = sx_off >> 4; if (tx0 < 0) tx0 = 0;
    int tx1 = tx0 + (FB_W >> 4) + 2; if (tx1 >= MAP_W) tx1 = MAP_W - 1;
    for (int ty = 0; ty < MAP_H; ty++) {
        for (int tx = tx0; tx <= tx1; tx++) {
            u8 t = lv.grid[ty][tx];
            if (t != T_AIR) draw_tile(tx * 16 - sx_off, ty * 16, t);
        }
    }

    /* Ruins when Superman smashes the castle! */
    if (castle_smashed && lv.castle_x >= 0) {
        int rx = lv.castle_x * 16 - sx_off;
        fill_rect(rx, 178, 76, 30, RGB(88, 84, 80));
        fill_rect(rx + 12, 166, 24, 14, RGB(104, 100, 96));
        fill_rect(rx + 46, 172, 20, 10, RGB(96, 92, 88));
        draw_circle(rx + 28, 160 - ((frame_cnt >> 1) & 15), 10, RGB(160, 156, 152));
        draw_circle(rx + 54, 164 - ((frame_cnt >> 1) & 15), 8, RGB(140, 136, 132));
    }

    /* Moving Lifts (1-3) */
    for (int i = 0; i < lv.lift_count; i++) {
        draw_bevel_3d(lifts[i].x - sx_off, lifts[i].y, lifts[i].w, 8,
                      RGB(255, 232, 144), RGB(216, 152, 48), RGB(128, 80, 16), RGB(64, 36, 8));
    }

    /* Green Lantern Mid-Air Construct Bridges */
    for (int i = 0; i < 3; i++) {
        if (!gl_bridges[i].active) continue;
        int bx = gl_bridges[i].x - sx_off, by = gl_bridges[i].y;
        fill_rect(bx, by, gl_bridges[i].w, 6, RGB(48, 248, 104));
        fill_rect(bx, by, gl_bridges[i].w, 2, RGB(192, 255, 208));
    }

    /* Rotating Firebars (Kryptonite-green when Superman is active!) */
    u16 fb_col = (hero_id == H_SUPERMAN) ? RGB(56, 255, 80) : RGB(255, 112, 32);
    u16 fb_core = (hero_id == H_SUPERMAN) ? RGB(200, 255, 200) : RGB(255, 240, 128);
    for (int i = 0; i < lv.firebar_count; i++) {
        int ang = firebars[i].angle >> 4;
        for (int b = 1; b <= firebars[i].count; b++) {
            int bx = firebars[i].x + (cos_t(ang) * b * 10) / 127 - sx_off;
            int by = firebars[i].y + (sin_t(ang) * b * 10) / 127;
            draw_circle(bx, by, 5, fb_col);
            draw_circle(bx, by, 2, fb_core);
        }
    }

    /* Flash speed trails */
    if (pl.dash_tmr > 0) {
        for (int i = 0; i < 6; i++) {
            blend_rect(trail_x[i] - sx_off + 2, trail_y[i] + 2, 12, 14, RGB(255, 224, 48));
        }
    }

    /* Enemies + Wonder Woman Lasso Secret Bubbles! */
    for (int i = 0; i < 12; i++) {
        Enemy *e = &enemies[i];
        if (!e->active) continue;
        int ex = e->x - sx_off, ey = e->y;
        if (ex < -32 || ex > FB_W + 32) continue;

        if (e->type == EN_DARKSEID) {
            fill_rect(ex, ey - 16, 24, 34, RGB(56, 72, 144));
            fill_rect(ex + 2, ey - 14, 20, 14, RGB(120, 120, 144));
            fill_rect(ex + 5, ey - 9, 4, 3, RGB(255, 48, 48)); /* Omega eyes */
            fill_rect(ex + 14, ey - 9, 4, 3, RGB(255, 48, 48));
            fill_rect(ex + 4, ey + 4, 16, 4, RGB(224, 184, 48));
            /* Boss HP bar */
            fill_rect(ex - 2, ey - 24, 28, 4, RGB(32, 16, 16));
            fill_rect(ex - 2, ey - 24, (e->hp * 28) / 6, 4, RGB(248, 56, 56));
        } else if (e->type == EN_KOOPA) {
            fill_rect(ex + 2, ey + 2, 12, 12, RGB(48, 176, 80));
            fill_rect(ex + 4, ey, 8, 6, RGB(152, 72, 200));
            fill_rect(ex + 5, ey + 2, 2, 2, RGB(255, 48, 48));
        } else {
            draw_circle(ex + 8, ey + 6, 7, RGB(144, 72, 36));
            fill_rect(ex + 3, ey + 10, 10, 5, RGB(216, 160, 104));
            fill_rect(ex + 4, ey + 4, 2, 2, RGB(255, 48, 48));
            fill_rect(ex + 10, ey + 4, 2, 2, RGB(255, 48, 48));
        }

        if (e->state == 1) {
            /* Floating comic speech bubble with private secret! */
            const char *msg = SECRETS[e->secret_idx];
            int bw = text_width(msg, 1) + 8;
            int bx = ex + 8 - bw / 2;
            if (bx < 4) bx = 4;
            if (bx + bw > FB_W - 4) bx = FB_W - 4 - bw;
            int by = ey - 22;
            fill_rect(bx - 1, by - 1, bw + 2, 13, RGB(16, 16, 24));
            fill_rect(bx, by, bw, 11, RGB(255, 255, 248));
            draw_text(bx + 4, by + 2, msg, RGB(24, 24, 48), 1);
        } else if (e->state == 2) {
            /* Orbiting dizzy stars! */
            for (int s = 0; s < 3; s++) {
                int sa = (int)(frame_cnt * 2 + s * 11);
                draw_circle(ex + 8 + (cos_t(sa) * 10) / 127, ey - 4 + (sin_t(sa) * 4) / 127, 2, RGB(255, 232, 64));
            }
        }
    }

    /* Wonder Woman Golden Lasso of Truth beam */
    if (pl.lasso_tmr > 0 || pl.lasso_flag) {
        int lx0 = (pl.x >> 8) + 8 - sx_off;
        int ly0 = (pl.y >> 8) + 8;
        int lx1 = pl.lasso_x - sx_off;
        int ly1 = pl.lasso_y;
        draw_line(lx0, ly0, lx1, ly1, RGB(255, 224, 48));
        draw_line(lx0, ly0 + 1, lx1, ly1 + 1, RGB(255, 248, 160));
        draw_ring(lx1, ly1, 5, 2, RGB(255, 224, 48));
    }

    /* Projectiles (ALL enemy lasers turn Kryptonite-green when Superman is active!) */
    for (int i = 0; i < 10; i++) {
        Proj *p = &projs[i];
        if (!p->active) continue;
        int px = (p->x >> 8) - sx_off, py = p->y >> 8;
        if (p->kind == 0 || (p->kind == 5 && hero_id == H_SUPERMAN)) {
            fill_rect(px - 6, py - 2, 16, 4, RGB(48, 255, 88));
            fill_rect(px - 4, py - 1, 12, 2, RGB(216, 255, 216));
        } else if (p->kind == 1) {
            draw_line(px - 5, py - 2, px + 5, py + 2, RGB(250, 212, 48));
            draw_line(px - 5, py + 2, px + 5, py - 2, RGB(64, 72, 96));
        } else if (p->kind == 3) {
            fill_rect(px - 6, py - 2, 12, 4, RGB(255, 236, 64));
        } else if (p->kind == 4) {
            draw_ring(px, py, 6, 2, RGB(72, 255, 112));
        } else {
            fill_rect(px - 6, py - 2, 14, 4, RGB(255, 48, 48));
            fill_rect(px - 4, py - 1, 10, 2, RGB(255, 232, 96));
        }
    }

    /* Player Hero */
    if ((pl.invuln & 4) == 0) {
        draw_hero((pl.x >> 8) - sx_off, pl.y >> 8, hero_id, pl.facing, pl.anim,
                  pl.ducking, !pl.on_ground);
    }

    /* Batplane Rescue swoop! */
    if (mode == M_BATPLANE) {
        int bpx = bp_x - sx_off;
        draw_line(bpx + 18, bp_y + 8, (pl.x >> 8) + 8 - sx_off, (pl.y >> 8), RGB(224, 224, 232));
        fill_rect(bpx, bp_y, 38, 10, RGB(32, 36, 52));
        fill_rect(bpx + 10, bp_y - 4, 16, 6, RGB(72, 88, 120));
        fill_rect(bpx + 34, bp_y + 3, 6, 4, RGB(255, 224, 64));
    }

    /* Particles & debris */
    for (int i = 0; i < 48; i++) {
        if (!parts[i].active) continue;
        fill_rect((parts[i].x >> 8) - sx_off, parts[i].y >> 8,
                  parts[i].size, parts[i].size, parts[i].color);
    }

    draw_hud();

    /* Overlay messages */
    if (mode == M_PAUSE) {
        blend_rect(80, 96, 160, 48, RGB(8, 12, 24));
        draw_text(132, 108, "PAUSED", RGB(255, 232, 96), 2);
        draw_text(106, 128, "START TO RESUME", RGB(255, 255, 255), 1);
    } else if (mode == M_CLEAR || mode == M_CASTLESMASH || mode == M_LASSOFLAG) {
        const char *m = (mode == M_CASTLESMASH) ? "CASTLE SMASH!" :
                        (mode == M_LASSOFLAG) ? "LASSO GRAB!" : "STAGE CLEAR!";
        draw_text((FB_W - text_width(m, 2)) / 2, 86, m, RGB(255, 232, 96), 2);
    } else if (mode == M_VICTORY) {
        blend_rect(24, 74, 272, 86, RGB(12, 20, 48));
        draw_text(52, 88, "JUSTICE PREVAILS!", RGB(255, 232, 96), 2);
        draw_text(74, 118, "DARKSEID DEFEATED!", RGB(120, 255, 144), 1);
        draw_text(98, 138, "PRESS START", RGB(255, 255, 255), 1);
    } else if (mode == M_GAMEOVER) {
        blend_rect(64, 86, 192, 62, RGB(28, 8, 12));
        draw_text(104, 100, "GAME OVER", RGB(255, 88, 72), 2);
        draw_text(112, 128, "PRESS START", RGB(255, 255, 255), 1);
    }
}

/* ============================================================================
 * Main Loop
 * ============================================================================ */
int main(void) {
    vi_init();
    ai_init();

    for (;;) {
        frame_cnt++;
        joy_poll();
        ai_tick();

        if (mode == M_TITLE) {
            update_title();
            render_title();
        } else if (mode == M_PLAY) {
            update_play();
            render_play();
        } else if (mode == M_PAUSE) {
            if (pad.down & BTN_START) mode = M_PLAY;
            render_play();
        } else if (mode == M_BATPLANE) {
            bp_x += 3;
            pl.x = (bp_x + 12) << 8;
            pl.y = (bp_y + 42) << 8;
            if (bp_x >= bp_target_x || --state_tmr <= 0) {
                pl.vy = 0; pl.invuln = 60;
                mode = M_PLAY;
            }
            render_play();
        } else if (mode == M_CASTLESMASH) {
            if (smash_stage == 0) {
                pl.x += 900;
                if ((pl.x >> 8) >= lv.castle_x * 16 + 24) {
                    smash_stage = 1;
                    castle_smashed = 1;
                    shake_tmr = 35;
                    burst(lv.castle_x * 16 + 32, 176, 36, RGB(176, 168, 160), 5);
                    burst(lv.castle_x * 16 + 32, 176, 18, RGB(255, 160, 40), 4);
                    play_sfx(SFX_SMASH);
                }
            }
            if (shake_tmr > 0) shake_tmr--;
            update_particles();
            if (--state_tmr <= 0) {
                if (world_idx >= 3) { mode = M_VICTORY; }
                else load_world(world_idx + 1, 48, 12 * 16);
            }
            render_play();
        } else if (mode == M_CLEAR || mode == M_LASSOFLAG) {
            if (--state_tmr <= 0) {
                if (world_idx >= 3) { mode = M_VICTORY; }
                else load_world(world_idx + 1, 48, 12 * 16);
            }
            render_play();
        } else if (mode == M_VICTORY || mode == M_GAMEOVER) {
            if (pad.down & BTN_START) mode = M_TITLE;
            render_play();
        }

        vi_swap();
    }
    return 0;
}
