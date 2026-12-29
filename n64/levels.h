/* Super DC Bros. 64 — All 4 Worlds (1-1, 1-2, 1-3, 1-4) + Secret Bonus Rooms */
#ifndef LEVELS_H
#define LEVELS_H

#include "n64_hw.h"

#define MAP_W 128
#define MAP_H 15   /* 15 * 16 = 240 px exact N64 screen height! */

/* Tile IDs */
#define T_AIR        0
#define T_GROUND     1
#define T_DIRT       2
#define T_BRICK      3
#define T_Q_COIN     4
#define T_Q_FLOWER   5
#define T_USED       6
#define T_STAIR      7
#define T_PIPE_TL    8
#define T_PIPE_TR    9
#define T_PIPE_BL    10
#define T_PIPE_BR    11
#define T_PIPE_FLAT  12   /* Flattened by Green Lantern! */
#define T_POLE       13
#define T_POLE_TOP   14
#define T_CASTLE     15
#define T_DOOR       16
#define T_BATTL      17
#define T_COIN       18
#define T_UG_GND     19
#define T_UG_BRK     20
#define T_OBS        21
#define T_BRIDGE     22
#define T_LAVA_TOP   23
#define T_LAVA       24
#define T_AXE        25
#define T_SKY_PLAT   26   /* Sunset 1-3 bridge platform */
#define T_WARP_PIPE  27   /* Duckable pipe top L */
#define T_WARP_PIPE2 28   /* Duckable pipe top R */

/* Themes */
#define THEME_OVERWORLD 0
#define THEME_UNDERGROUND 1
#define THEME_SUNSET 2
#define THEME_CASTLE 3

/* Enemy types */
#define EN_NONE     0
#define EN_GOOMBA   1
#define EN_KOOPA    2
#define EN_CHOMPER  3
#define EN_DARKSEID 4

typedef struct {
    s16 x, y;
    u8 type;
} EnemySpawn;

typedef struct {
    s16 x, y, w;
    s16 min_v, max_v;
    s8 vx, vy;
} LiftSpawn;

typedef struct {
    s16 x, y;
    u8 count;
    s8 speed;
} FirebarSpawn;

typedef struct {
    u8 tile_x, tile_y;
    u8 dst_world;   /* index into world tables (4 = bonus 1-1, 5 = bonus 1-2) */
    s16 dst_x, dst_y;
} WarpPipe;

static const char *WORLD_NAMES[6] = {
    "1-1", "1-2", "1-3", "1-4", "1-1*", "1-2*"
};

static void mfill(u8 grid[MAP_H][MAP_W], int x0, int x1, int y0, int y1, u8 t) {
    if (x0 < 0) x0 = 0; if (x1 >= MAP_W) x1 = MAP_W - 1;
    if (y0 < 0) y0 = 0; if (y1 >= MAP_H) y1 = MAP_H - 1;
    for (int y = y0; y <= y1; y++)
        for (int x = x0; x <= x1; x++)
            grid[y][x] = t;
}

static void mpipe(u8 grid[MAP_H][MAP_W], int x, int h, int gy, int is_warp) {
    int ty = gy - h;
    grid[ty][x]     = is_warp ? T_WARP_PIPE : T_PIPE_TL;
    grid[ty][x + 1] = is_warp ? T_WARP_PIPE2 : T_PIPE_TR;
    for (int y = ty + 1; y < gy; y++) {
        grid[y][x]     = T_PIPE_BL;
        grid[y][x + 1] = T_PIPE_BR;
    }
}

static void mcastle(u8 grid[MAP_H][MAP_W], int x, int gy) {
    for (int cx = x; cx < x + 5; cx++) {
        grid[gy - 4][cx] = T_BATTL;
        for (int y = gy - 3; y < gy; y++) grid[y][cx] = T_CASTLE;
    }
    grid[gy - 2][x + 2] = T_DOOR;
    grid[gy - 1][x + 2] = T_DOOR;
    for (int cx = x + 1; cx < x + 4; cx++) grid[gy - 5][cx] = T_BATTL;
}

typedef struct {
    u8 grid[MAP_H][MAP_W];
    u8 theme;
    EnemySpawn enemies[12];
    int enemy_count;
    LiftSpawn lifts[6];
    int lift_count;
    FirebarSpawn firebars[4];
    int firebar_count;
    WarpPipe warps[2];
    int warp_count;
    int castle_x;
    int flagpole_x;
    int has_axe;
} LevelData;

static void build_level(int world_idx, LevelData *lv) {
    n64_memset(lv, 0, sizeof(*lv));
    lv->castle_x = -1;
    lv->flagpole_x = -1;

    u8 (*g)[MAP_W] = lv->grid;

    if (world_idx == 0) {
        /* WORLD 1-1: Classic Metropolis Overworld + Secret Pipe 4 Vault */
        lv->theme = THEME_OVERWORLD;
        mfill(g, 0, 50, 13, 13, T_GROUND);  mfill(g, 0, 50, 14, 14, T_DIRT);
        mfill(g, 54, 78, 13, 13, T_GROUND); mfill(g, 54, 78, 14, 14, T_DIRT);
        mfill(g, 82, 127, 13, 13, T_GROUND);mfill(g, 82, 127, 14, 14, T_DIRT);

        g[9][10] = T_Q_COIN;
        g[9][14] = T_BRICK; g[9][15] = T_Q_FLOWER; g[9][16] = T_BRICK;
        g[9][17] = T_Q_COIN; g[9][18] = T_BRICK;
        g[5][16] = T_Q_COIN;

        for (int cx = 22; cx <= 25; cx++) g[cx == 23 || cx == 24 ? 7 : 8][cx] = T_COIN;

        mpipe(g, 20, 2, 13, 0);
        mpipe(g, 28, 3, 13, 0);
        mpipe(g, 37, 4, 13, 0);
        mpipe(g, 45, 4, 13, 1); /* Duck into secret coin vault! */

        mfill(g, 58, 64, 9, 9, T_BRICK);
        g[9][60] = T_Q_COIN; g[9][61] = T_Q_FLOWER;
        mfill(g, 59, 63, 7, 7, T_COIN);

        mfill(g, 69, 73, 9, 9, T_BRICK);
        g[6][71] = T_Q_COIN;

        for (int s = 0; s < 5; s++) mfill(g, 86 + s, 90, 12 - s, 12, T_STAIR);

        lv->flagpole_x = 97;
        mfill(g, 97, 97, 5, 12, T_POLE);
        g[4][97] = T_POLE_TOP;

        lv->castle_x = 102;
        mcastle(g, 102, 13);

        lv->warps[0] = (WarpPipe){45, 9, 4, 32, 48};
        lv->warp_count = 1;

        EnemySpawn es[] = {
            {16*16, 12*16, EN_GOOMBA}, {25*16, 12*16, EN_GOOMBA},
            {34*16, 12*16, EN_KOOPA},  {41*16, 12*16, EN_GOOMBA},
            {59*16, 12*16, EN_KOOPA},  {68*16, 12*16, EN_GOOMBA},
            {73*16, 12*16, EN_GOOMBA}, {84*16, 12*16, EN_KOOPA},
        };
        lv->enemy_count = 8;
        n64_memcpy(lv->enemies, es, sizeof(es));
    }
    else if (world_idx == 1) {
        /* WORLD 1-2: Midnight Underground Cavern + Secret Pipe 2 Vault */
        lv->theme = THEME_UNDERGROUND;
        mfill(g, 0, 127, 2, 2, T_UG_BRK);
        mfill(g, 0, 44, 13, 14, T_UG_GND);
        mfill(g, 48, 76, 13, 14, T_UG_GND);
        mfill(g, 80, 127, 13, 14, T_UG_GND);

        mfill(g, 10, 15, 9, 9, T_UG_BRK);
        g[9][12] = T_Q_FLOWER;
        mfill(g, 10, 15, 7, 7, T_COIN);

        mfill(g, 20, 21, 10, 12, T_UG_BRK);
        mfill(g, 25, 26, 9, 12, T_UG_BRK);
        mfill(g, 30, 31, 8, 12, T_UG_BRK);
        mfill(g, 35, 36, 10, 12, T_UG_BRK);

        mfill(g, 52, 58, 10, 10, T_UG_BRK);
        g[10][54] = T_Q_COIN; g[10][55] = T_Q_COIN; g[10][56] = T_Q_COIN;
        mfill(g, 52, 58, 8, 8, T_COIN);

        mpipe(g, 64, 3, 13, 0);
        mpipe(g, 71, 4, 13, 1); /* Duck into 1-2 secret vault! */

        for (int s = 0; s < 4; s++) mfill(g, 85 + s, 88, 12 - s, 12, T_STAIR);
        lv->flagpole_x = 95;
        mfill(g, 95, 95, 5, 12, T_POLE);
        g[4][95] = T_POLE_TOP;
        lv->castle_x = 100;
        mcastle(g, 100, 13);

        lv->warps[0] = (WarpPipe){71, 9, 5, 32, 48};
        lv->warp_count = 1;

        EnemySpawn es[] = {
            {13*16, 12*16, EN_GOOMBA}, {23*16, 12*16, EN_KOOPA},
            {33*16, 12*16, EN_GOOMBA}, {41*16, 12*16, EN_KOOPA},
            {54*16, 12*16, EN_GOOMBA}, {61*16, 12*16, EN_KOOPA},
            {68*16, 12*16, EN_GOOMBA}, {82*16, 12*16, EN_KOOPA},
        };
        lv->enemy_count = 8;
        n64_memcpy(lv->enemies, es, sizeof(es));
    }
    else if (world_idx == 2) {
        /* WORLD 1-3: Golden-Hour Sunset Sky-Bridges + Moving Lifts! */
        lv->theme = THEME_SUNSET;
        mfill(g, 0, 14, 13, 14, T_GROUND);
        mfill(g, 18, 28, 10, 10, T_SKY_PLAT);
        mfill(g, 20, 26, 8, 8, T_COIN);
        mfill(g, 33, 42, 8, 8, T_SKY_PLAT);
        g[8][37] = T_Q_FLOWER;
        mfill(g, 48, 57, 11, 11, T_SKY_PLAT);
        mfill(g, 50, 55, 9, 9, T_COIN);
        mfill(g, 64, 72, 9, 9, T_SKY_PLAT);
        g[6][68] = T_Q_COIN;
        mfill(g, 80, 127, 13, 14, T_GROUND);

        for (int s = 0; s < 4; s++) mfill(g, 86 + s, 89, 12 - s, 12, T_STAIR);
        lv->flagpole_x = 96;
        mfill(g, 96, 96, 5, 12, T_POLE);
        g[4][96] = T_POLE_TOP;
        lv->castle_x = 101;
        mcastle(g, 101, 13);

        LiftSpawn ls[] = {
            {44*16, 10*16, 48, 6*16, 12*16, 0, 1},
            {59*16, 9*16,  48, 58*16, 63*16, 1, 0},
            {75*16, 10*16, 48, 6*16, 12*16, 0, -1},
        };
        lv->lift_count = 3;
        n64_memcpy(lv->lifts, ls, sizeof(ls));

        EnemySpawn es[] = {
            {22*16, 9*16, EN_GOOMBA}, {36*16, 7*16, EN_KOOPA},
            {52*16, 10*16, EN_GOOMBA}, {67*16, 8*16, EN_KOOPA},
            {84*16, 12*16, EN_GOOMBA},
        };
        lv->enemy_count = 5;
        n64_memcpy(lv->enemies, es, sizeof(es));
    }
    else if (world_idx == 3) {
        /* WORLD 1-4: Volcanic Lava Fortress, Rotating Firebars & Darkseid Boss! */
        lv->theme = THEME_CASTLE;
        mfill(g, 0, 127, 2, 2, T_OBS);
        mfill(g, 0, 22, 13, 14, T_OBS);
        mfill(g, 23, 27, 13, 13, T_LAVA_TOP); mfill(g, 23, 27, 14, 14, T_LAVA);
        mfill(g, 28, 46, 13, 14, T_OBS);
        mfill(g, 47, 51, 13, 13, T_LAVA_TOP); mfill(g, 47, 51, 14, 14, T_LAVA);
        mfill(g, 52, 68, 13, 14, T_OBS);
        /* Lava moat + Boss Bridge */
        mfill(g, 69, 86, 13, 13, T_LAVA_TOP); mfill(g, 69, 86, 14, 14, T_LAVA);
        mfill(g, 70, 84, 11, 11, T_BRIDGE);
        mfill(g, 85, 127, 13, 14, T_OBS);

        g[9][10] = T_Q_FLOWER; g[9][11] = T_Q_COIN;
        mfill(g, 31, 38, 9, 9, T_OBS);
        mfill(g, 33, 36, 7, 7, T_COIN);
        mfill(g, 56, 62, 9, 9, T_OBS);
        g[9][59] = T_Q_COIN;

        g[10][84] = T_AXE;
        lv->has_axe = 1;

        /* Rotating Firebars (turn Kryptonite-green when Superman is active!) */
        FirebarSpawn fs[] = {
            {18*16+8, 10*16+8, 5, 3},
            {42*16+8, 10*16+8, 5, -3},
            {60*16+8, 9*16+8,  5, 4},
        };
        lv->firebar_count = 3;
        n64_memcpy(lv->firebars, fs, sizeof(fs));

        EnemySpawn es[] = {
            {15*16, 12*16, EN_GOOMBA}, {34*16, 8*16, EN_KOOPA},
            {44*16, 12*16, EN_GOOMBA}, {58*16, 12*16, EN_KOOPA},
            {65*16, 12*16, EN_GOOMBA},
            {78*16, 9*16,  EN_DARKSEID}, /* Boss! */
        };
        lv->enemy_count = 6;
        n64_memcpy(lv->enemies, es, sizeof(es));
    }
    else {
        /* Secret Bonus Coin Vaults (4 = 1-1 bonus, 5 = 1-2 bonus) */
        lv->theme = THEME_UNDERGROUND;
        mfill(g, 0, 22, 2, 2, T_UG_BRK);
        mfill(g, 0, 22, 13, 14, T_UG_GND);
        mfill(g, 0, 0, 3, 12, T_UG_BRK);
        mfill(g, 22, 22, 3, 12, T_UG_BRK);
        /* Shower of coins! */
        mfill(g, 4, 14, 7, 7, T_COIN);
        mfill(g, 4, 14, 9, 9, T_COIN);
        mfill(g, 6, 12, 11, 11, T_COIN);
        g[5][9] = T_Q_FLOWER;
        /* Return warp pipe */
        mpipe(g, 17, 2, 13, 1);
        int ret_w = (world_idx == 4) ? 0 : 1;
        s16 ret_x = (world_idx == 4) ? 49*16 : 75*16;
        lv->warps[0] = (WarpPipe){17, 11, (u8)ret_w, ret_x, 10*16};
        lv->warp_count = 1;
    }
}

static inline int is_solid_tile(u8 t) {
    return (t == T_GROUND || t == T_DIRT || t == T_BRICK || t == T_Q_COIN ||
            t == T_Q_FLOWER || t == T_USED || t == T_STAIR || t == T_PIPE_TL ||
            t == T_PIPE_TR || t == T_PIPE_BL || t == T_PIPE_BR ||
            t == T_UG_GND || t == T_UG_BRK || t == T_OBS || t == T_BRIDGE ||
            t == T_SKY_PLAT || t == T_WARP_PIPE || t == T_WARP_PIPE2);
}

#endif
