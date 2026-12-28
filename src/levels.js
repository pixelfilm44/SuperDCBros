window.SuperDC = window.SuperDC || {};

(function () {
  const T = {
    EMPTY: 0,
    GROUND: 1,
    BRICK: 2,
    Q_COIN: 3,
    Q_POWER: 4,
    Q_STAR: 5,
    Q_1UP: 6,
    USED: 7,
    STAIR: 8,
    PIPE_TL: 9,
    PIPE_TR: 10,
    PIPE_BL: 11,
    PIPE_BR: 12,
    INVISIBLE_1UP: 13,
    FLAG_POLE: 14,
    FLAG_TOP: 15,
    CASTLE: 16,
    COIN: 17,
    BRICK_MULTI: 18,
    BRIDGE: 19,
    PILLAR: 20,
    LAVA: 21,
    AXE: 22,
    Q_FLOWER: 23
  };

  const HEIGHT = 15;

  function makeGrid(width) {
    const g = [];
    for (let y = 0; y < HEIGHT; y++) {
      g.push(new Array(width).fill(T.EMPTY));
    }
    return g;
  }

  function fillRect(g, x0, y0, w, h, tile) {
    for (let y = y0; y < y0 + h; y++) {
      if (y < 0 || y >= HEIGHT) continue;
      for (let x = x0; x < x0 + w; x++) {
        if (x < 0 || x >= g[0].length) continue;
        g[y][x] = tile;
      }
    }
  }

  function placePipe(g, x, topY, height) {
    g[topY][x] = T.PIPE_TL;
    g[topY][x + 1] = T.PIPE_TR;
    for (let i = 1; i < height; i++) {
      if (topY + i < HEIGHT) {
        g[topY + i][x] = T.PIPE_BL;
        g[topY + i][x + 1] = T.PIPE_BR;
      }
    }
  }

  function placeFlagpole(g, x) {
    g[3][x] = T.FLAG_TOP;
    for (let y = 4; y <= 11; y++) {
      g[y][x] = T.FLAG_POLE;
    }
    g[12][x] = T.STAIR;
  }

  function placeCastle(g, x) {
    // 5 wide, 5 tall fortress at rows 8..12
    fillRect(g, x, 10, 5, 3, T.CASTLE);
    fillRect(g, x + 1, 8, 3, 2, T.CASTLE);
  }

  // World 1-1: Faithful recreation of classic SMB 1-1
  function buildWorld1_1() {
    const W = 212;
    const g = makeGrid(W);

    // Ground with classic pits (2, 3, and 2 tiles wide)
    fillRect(g, 0, 13, 69, 2, T.GROUND);
    fillRect(g, 71, 13, 15, 2, T.GROUND);
    fillRect(g, 89, 13, 64, 2, T.GROUND);
    fillRect(g, 155, 13, W - 155, 2, T.GROUND);

    // Opening ? and brick cluster
    g[9][16] = T.Q_COIN;

    g[9][20] = T.BRICK;
    g[9][21] = T.Q_POWER;
    g[9][22] = T.BRICK;
    g[9][23] = T.Q_COIN;
    g[9][24] = T.BRICK;
    g[5][22] = T.Q_COIN;

    // Classic 4 pipes (pipe 4 at x=57 warps down to bonus room!)
    placePipe(g, 28, 11, 2);
    placePipe(g, 38, 10, 3);
    placePipe(g, 46, 9, 4);
    placePipe(g, 57, 9, 4);

    // Hidden 1-UP block
    g[8][64] = T.INVISIBLE_1UP;

    // Elevated brick & powerup bridge after first pit
    g[9][77] = T.BRICK;
    g[9][78] = T.Q_POWER;
    g[9][79] = T.BRICK;
    fillRect(g, 80, 5, 8, 1, T.BRICK);

    // Second high row + multi-coin brick
    fillRect(g, 91, 5, 3, 1, T.BRICK);
    g[5][94] = T.Q_COIN;
    g[9][94] = T.BRICK_MULTI;

    // Star block + brick cluster
    g[9][100] = T.BRICK;
    g[9][101] = T.Q_STAR;

    g[9][106] = T.Q_COIN;
    g[9][109] = T.Q_COIN;
    g[5][109] = T.Q_FLOWER;
    g[9][112] = T.Q_COIN;

    g[9][118] = T.BRICK;
    fillRect(g, 121, 5, 3, 1, T.BRICK);
    g[5][128] = T.BRICK;
    g[5][129] = T.Q_COIN;
    g[5][130] = T.Q_COIN;
    g[5][131] = T.BRICK;
    g[9][129] = T.BRICK;
    g[9][130] = T.BRICK;

    // Double opposing staircases
    for (let i = 0; i < 4; i++) fillRect(g, 134 + i, 12 - i, 1, i + 1, T.STAIR);
    for (let i = 0; i < 4; i++) fillRect(g, 140 + i, 9 + i, 1, 4 - i, T.STAIR);

    for (let i = 0; i < 4; i++) fillRect(g, 148 + i, 12 - i, 1, i + 1, T.STAIR);
    fillRect(g, 152, 9, 1, 4, T.STAIR);
    for (let i = 0; i < 4; i++) fillRect(g, 155 + i, 9 + i, 1, 4 - i, T.STAIR);

    // Bonus exit pipe
    placePipe(g, 163, 11, 2);

    // Final brick/coin cluster
    g[9][168] = T.BRICK;
    g[9][169] = T.BRICK;
    g[9][170] = T.Q_COIN;
    g[9][171] = T.BRICK;

    // Bonus exit pipe #2 (classic decor)
    placePipe(g, 179, 11, 2);

    // Final 8-step pyramid staircase
    for (let i = 0; i < 8; i++) fillRect(g, 181 + i, 12 - i, 1, i + 1, T.STAIR);
    fillRect(g, 189, 5, 1, 8, T.STAIR);

    // Flagpole & Castle
    placeFlagpole(g, 198);
    placeCastle(g, 202);

    return {
      id: "1-1",
      name: "1-1",
      theme: "overworld",
      music: "overworld",
      width: W,
      height: HEIGHT,
      time: 400,
      spawn: { x: 3, y: 11 },
      checkpointX: 96,
      flagpoleX: 198,
      castleDoorX: 204,
      nextLevel: "1-2",
      grid: g,
      warps: [
        { x: 57, y: 9, dir: "down", target: "1-1-bonus", spawnX: 2, spawnY: 2 }
      ],
      movingPlatforms: [],
      enemies: [
        { type: "goomba", x: 22, y: 12 },
        { type: "goomba", x: 40, y: 12 },
        { type: "goomba", x: 51, y: 12 },
        { type: "goomba", x: 52.5, y: 12 },
        { type: "piranha", x: 46.5, y: 9, pipeTopY: 9 },
        { type: "goomba", x: 80, y: 4 },
        { type: "goomba", x: 82, y: 4 },
        { type: "goomba", x: 97, y: 12 },
        { type: "goomba", x: 99, y: 12 },
        { type: "koopa", x: 107, y: 11.5 },
        { type: "goomba", x: 114, y: 12 },
        { type: "goomba", x: 116, y: 12 },
        { type: "goomba", x: 124, y: 12 },
        { type: "goomba", x: 126, y: 12 },
        { type: "goomba", x: 128, y: 12 },
        { type: "goomba", x: 130, y: 12 },
        { type: "goomba", x: 174, y: 12 },
        { type: "goomba", x: 176, y: 12 }
      ]
    };
  }

  // Secret Underground Coin Bonus Room for World 1-1
  function buildBonusRoom() {
    const W = 24;
    const g = makeGrid(W);

    fillRect(g, 0, 13, W, 2, T.GROUND);
    fillRect(g, 0, 0, 1, 13, T.BRICK);
    fillRect(g, W - 1, 0, 1, 13, T.BRICK);
    fillRect(g, 4, 2, 10, 1, T.BRICK);
    fillRect(g, 4, 10, 8, 3, T.BRICK);

    // Classic 3-tier coin treasure stash
    for (let x = 5; x <= 11; x++) {
      g[5][x] = T.COIN;
      g[7][x] = T.COIN;
      g[9][x] = T.COIN;
    }
    g[4][7] = T.COIN;
    g[4][8] = T.COIN;
    g[4][9] = T.COIN;

    // Exit pipe on right
    placePipe(g, 19, 10, 3);

    return {
      id: "1-1-bonus",
      name: "1-1",
      theme: "underground",
      music: "underground",
      width: W,
      height: HEIGHT,
      time: 400,
      spawn: { x: 2, y: 2 },
      checkpointX: 2,
      flagpoleX: -1,
      castleDoorX: -1,
      nextLevel: "1-2",
      grid: g,
      warps: [
        { x: 19, y: 10, dir: "down", target: "1-1", spawnX: 163.5, spawnY: 11, emerge: true }
      ],
      movingPlatforms: [],
      enemies: []
    };
  }

  // World 1-2: Underground Metropolis / Night Gauntlet
  function buildWorld1_2() {
    const W = 185;
    const g = makeGrid(W);

    // Floor with strategic pits
    fillRect(g, 0, 13, 46, 2, T.GROUND);
    fillRect(g, 49, 13, 35, 2, T.GROUND);
    fillRect(g, 87, 13, 32, 2, T.GROUND);
    fillRect(g, 122, 13, 22, 2, T.GROUND);
    fillRect(g, 147, 13, W - 147, 2, T.GROUND);

    // Ceiling brick corridor
    fillRect(g, 6, 1, 140, 1, T.BRICK);

    // Opening ? row
    g[9][10] = T.Q_POWER;
    g[9][11] = T.Q_COIN;
    g[9][12] = T.Q_COIN;
    g[9][13] = T.Q_COIN;
    g[9][14] = T.Q_COIN;

    // Stair pillars
    fillRect(g, 18, 11, 2, 2, T.STAIR);
    fillRect(g, 22, 9, 2, 4, T.STAIR);
    fillRect(g, 26, 7, 2, 6, T.STAIR);
    fillRect(g, 30, 9, 2, 4, T.STAIR);
    fillRect(g, 34, 11, 2, 2, T.STAIR);

    // Rooftop coin trail
    for (let x = 22; x <= 34; x += 2) g[4][x] = T.COIN;

    // Brick vault with Star & coins
    fillRect(g, 38, 9, 7, 1, T.BRICK);
    g[9][40] = T.Q_STAR;
    fillRect(g, 39, 5, 5, 1, T.BRICK);
    for (let x = 39; x <= 43; x++) g[4][x] = T.COIN;

    // Elevated brick walkway over pit
    fillRect(g, 46, 9, 4, 1, T.BRICK);
    g[7][47] = T.COIN;
    g[7][48] = T.COIN;

    // Double brick chamber
    fillRect(g, 54, 9, 6, 1, T.BRICK);
    g[9][56] = T.BRICK_MULTI;
    fillRect(g, 54, 5, 6, 1, T.BRICK);
    g[5][57] = T.Q_FLOWER;

    fillRect(g, 64, 8, 8, 1, T.BRICK);
    for (let x = 65; x <= 70; x++) g[7][x] = T.COIN;

    // Ascending pipe run
    placePipe(g, 76, 10, 3);
    placePipe(g, 82, 9, 4);
    placePipe(g, 90, 9, 4);

    // Mid-level challenge bricks + hidden 1-UP
    fillRect(g, 96, 9, 9, 1, T.BRICK);
    g[9][98] = T.Q_COIN;
    g[9][100] = T.INVISIBLE_1UP;
    g[9][102] = T.Q_COIN;
    g[5][100] = T.Q_POWER;

    // Pipes + Stair blocks
    placePipe(g, 110, 11, 2);
    fillRect(g, 115, 10, 3, 3, T.STAIR);

    // Moving platform pit zone (x=122..146)
    fillRect(g, 128, 8, 5, 1, T.BRICK);
    for (let x = 128; x <= 132; x++) g[6][x] = T.COIN;

    // Final staircase to Flagpole & Hall of Justice
    for (let i = 0; i < 8; i++) fillRect(g, 152 + i, 12 - i, 1, i + 1, T.STAIR);
    fillRect(g, 160, 5, 1, 8, T.STAIR);

    placeFlagpole(g, 170);
    placeCastle(g, 174);

    return {
      id: "1-2",
      name: "1-2",
      theme: "underground",
      music: "underground",
      width: W,
      height: HEIGHT,
      time: 400,
      spawn: { x: 3, y: 11 },
      checkpointX: 89,
      flagpoleX: 170,
      castleDoorX: 176,
      nextLevel: "1-3",
      grid: g,
      warps: [
        { x: 82, y: 9, dir: "down", target: "1-2-bonus", spawnX: 2, spawnY: 2 }
      ],
      movingPlatforms: [
        { x: 122, y: 9.5, w: 3, minY: 4.5, maxY: 12, vy: -1.4 },
        { x: 141, y: 6.5, w: 3, minY: 4.5, maxY: 12, vy: 1.5 }
      ],
      enemies: [
        { type: "goomba", x: 14, y: 12 },
        { type: "goomba", x: 16, y: 12 },
        { type: "koopa", x: 24, y: 7.5 },
        { type: "goomba", x: 40, y: 12 },
        { type: "goomba", x: 42, y: 12 },
        { type: "koopa", x: 56, y: 11.5 },
        { type: "goomba", x: 60, y: 12 },
        { type: "goomba", x: 67, y: 7 },
        { type: "goomba", x: 69, y: 7 },
        { type: "piranha", x: 76.5, y: 10, pipeTopY: 10 },
        { type: "piranha", x: 90.5, y: 9, pipeTopY: 9 },
        { type: "koopa", x: 98, y: 11.5 },
        { type: "koopa", x: 102, y: 11.5 },
        { type: "goomba", x: 106, y: 12 },
        { type: "goomba", x: 130, y: 7 },
        { type: "goomba", x: 149, y: 12 }
      ]
    };
  }

  // Secret Underground Coin Vault for World 1-2
  function buildWorld1_2Bonus() {
    const W = 24;
    const g = makeGrid(W);

    fillRect(g, 0, 13, W, 2, T.GROUND);
    fillRect(g, 0, 0, 1, 13, T.BRICK);
    fillRect(g, W - 1, 0, 1, 13, T.BRICK);
    fillRect(g, 4, 2, 12, 1, T.BRICK);
    fillRect(g, 4, 10, 10, 3, T.BRICK);

    for (let x = 5; x <= 13; x++) {
      g[5][x] = T.COIN;
      g[7][x] = T.COIN;
      g[9][x] = T.COIN;
    }
    g[4][9] = T.Q_POWER;

    placePipe(g, 19, 10, 3);

    return {
      id: "1-2-bonus",
      name: "1-2",
      theme: "underground",
      music: "underground",
      width: W,
      height: HEIGHT,
      time: 400,
      spawn: { x: 2, y: 2 },
      checkpointX: 2,
      flagpoleX: -1,
      castleDoorX: -1,
      nextLevel: null,
      grid: g,
      warps: [
        { x: 19, y: 10, dir: "down", target: "1-2", spawnX: 110.5, spawnY: 11, emerge: true }
      ],
      movingPlatforms: [],
      enemies: []
    };
  }

  // Helper for sky-bridge decks with decorative pillars beneath
  function placeBridge(g, x0, y, w) {
    fillRect(g, x0, y, w, 1, T.BRIDGE);
    const mid = x0 + Math.floor(w / 2);
    for (let py = y + 1; py < HEIGHT; py++) {
      g[py][mid] = T.PILLAR;
      if (w >= 7) {
        g[py][x0 + 1] = T.PILLAR;
        g[py][x0 + w - 2] = T.PILLAR;
      }
    }
  }

  // World 1-3: Sunset Athletic Sky-Bridges
  function buildWorld1_3() {
    const W = 176;
    const g = makeGrid(W);

    // Starting cliff plateau
    fillRect(g, 0, 13, 17, 2, T.GROUND);
    g[9][10] = T.Q_POWER;
    g[9][12] = T.Q_COIN;

    // Ascending sky-bridge chain with coin arcs
    placeBridge(g, 19, 11, 8);
    g[7][24] = T.Q_FLOWER; // Guaranteed Flower 2x Superpower!
    g[9][21] = T.COIN;
    g[9][22] = T.COIN;

    placeBridge(g, 30, 9, 7);
    g[6][32] = T.COIN;
    g[6][33] = T.COIN;
    g[6][34] = T.COIN;

    placeBridge(g, 40, 11, 9);
    g[8][44] = T.Q_COIN;
    g[5][44] = T.INVISIBLE_1UP;

    placeBridge(g, 52, 8, 8);
    for (let x = 53; x <= 58; x++) g[6][x] = T.COIN;

    // Mid-level horizontal moving platform gap (x=61..70)
    placeBridge(g, 71, 9, 10);
    g[5][76] = T.Q_FLOWER;
    g[7][73] = T.COIN;
    g[7][74] = T.COIN;

    // High/low split bridge section
    placeBridge(g, 84, 11, 9);
    placeBridge(g, 86, 7, 5);
    g[5][88] = T.Q_STAR;
    for (let x = 86; x <= 90; x++) g[6][x] = T.COIN;

    // Vertical lift gap (x=94..104)
    placeBridge(g, 105, 10, 10);
    g[6][109] = T.Q_COIN;
    g[6][110] = T.Q_COIN;

    // Final rapid bridge hops (easy 2-3 tile jumps)
    placeBridge(g, 118, 9, 6);
    placeBridge(g, 127, 11, 6);
    placeBridge(g, 136, 9, 6);

    // Final landing plateau, staircase, flagpole & Hall of Justice
    fillRect(g, 144, 13, W - 144, 2, T.GROUND);
    for (let i = 0; i < 8; i++) fillRect(g, 148 + i, 12 - i, 1, i + 1, T.STAIR);
    fillRect(g, 156, 5, 1, 8, T.STAIR);
    placeFlagpole(g, 162);
    placeCastle(g, 166);

    return {
      id: "1-3",
      name: "1-3",
      theme: "athletic",
      music: "overworld",
      width: W,
      height: HEIGHT,
      time: 400,
      spawn: { x: 3, y: 11 },
      checkpointX: 72,
      flagpoleX: 162,
      castleDoorX: 168,
      nextLevel: "1-4",
      grid: g,
      warps: [],
      movingPlatforms: [
        { x: 63, y: 10, w: 3, minX: 60, maxX: 68, vx: 1.5 },
        { x: 96, y: 8.5, w: 3, minY: 5, maxY: 12, vy: 1.4 }
      ],
      firebars: [],
      boss: null,
      enemies: [
        { type: "goomba", x: 23, y: 10 },
        { type: "koopa", x: 33, y: 7.5 },
        { type: "goomba", x: 43, y: 10 },
        { type: "goomba", x: 46, y: 10 },
        { type: "koopa", x: 55, y: 6.5 },
        { type: "goomba", x: 75, y: 8 },
        { type: "goomba", x: 78, y: 8 },
        { type: "koopa", x: 88, y: 9.5 },
        { type: "goomba", x: 108, y: 9 },
        { type: "koopa", x: 111, y: 8.5 },
        { type: "goomba", x: 121, y: 8 },
        { type: "goomba", x: 130, y: 10 }
      ]
    };
  }

  // World 1-4: Volcanic Lava Fortress & Darkseid Boss Bridge
  function buildWorld1_4() {
    const W = 164;
    const g = makeGrid(W);

    // Fortress ceiling throughout
    fillRect(g, 0, 0, W, 2, T.GROUND);

    // Molten lava sea underneath chasms
    fillRect(g, 0, 13, 24, 2, T.GROUND);
    fillRect(g, 24, 13, 4, 2, T.LAVA);
    fillRect(g, 28, 13, 18, 2, T.GROUND);
    fillRect(g, 46, 13, 4, 2, T.LAVA);
    fillRect(g, 50, 13, 20, 2, T.GROUND);
    fillRect(g, 70, 13, 5, 2, T.LAVA);
    fillRect(g, 75, 13, 18, 2, T.GROUND);
    fillRect(g, 93, 13, 6, 2, T.LAVA);
    fillRect(g, 99, 13, 24, 2, T.GROUND);
    fillRect(g, 123, 13, 8, 2, T.LAVA);
    // Boss Bridge lava chasm
    fillRect(g, 131, 13, 21, 2, T.LAVA);
    // Victory chamber floor
    fillRect(g, 151, 13, W - 151, 2, T.GROUND);

    // Opening chamber & powerup
    fillRect(g, 12, 9, 3, 1, T.STAIR);
    g[9][18] = T.Q_POWER;
    g[9][20] = T.Q_COIN;

    // First Firebar pillar
    fillRect(g, 35, 10, 2, 3, T.STAIR);
    g[7][40] = T.COIN;
    g[7][41] = T.COIN;

    // Elevated fortress ledge with guaranteed Flower 2x Superpower!
    fillRect(g, 54, 9, 5, 1, T.BRICK);
    g[9][56] = T.Q_FLOWER;
    fillRect(g, 60, 8, 2, 5, T.STAIR);

    // Second lava pit stepping bridge
    fillRect(g, 71, 10, 3, 1, T.BRIDGE);

    // Mid-castle corridor & firebar
    fillRect(g, 83, 10, 2, 3, T.STAIR);
    fillRect(g, 78, 6, 12, 1, T.BRICK);
    for (let x = 80; x <= 86; x += 2) g[5][x] = T.COIN;

    // Pre-boss staging area with second Flower 2x block!
    g[9][102] = T.Q_FLOWER;
    g[9][104] = T.Q_COIN;
    fillRect(g, 107, 7, 2, 2, T.STAIR);
    fillRect(g, 118, 10, 4, 3, T.STAIR);

    // Darkseid Boss Bridge (x=131..150) & Glowing Bridge Axe
    fillRect(g, 131, 11, 20, 1, T.BRIDGE);
    g[9][151] = T.AXE;
    // Enclosed back wall of victory chamber
    fillRect(g, 162, 2, 2, 11, T.GROUND);

    return {
      id: "1-4",
      name: "1-4",
      theme: "castle",
      music: "castle",
      width: W,
      height: HEIGHT,
      time: 400,
      spawn: { x: 3, y: 11 },
      checkpointX: 99,
      flagpoleX: -1,
      castleDoorX: -1,
      nextLevel: null,
      grid: g,
      warps: [],
      movingPlatforms: [
        { x: 124, y: 10.5, w: 3, minX: 123, maxX: 128, vx: 1.4 }
      ],
      firebars: [
        { x: 36, y: 10, len: 5, speed: 1.85 },
        { x: 61, y: 8, len: 5, speed: -2.05 },
        { x: 84, y: 10, len: 5, speed: 2.1 },
        { x: 108, y: 7, len: 5, speed: -1.95 }
      ],
      boss: {
        x: 144,
        y: 8.5,
        minX: 133,
        maxX: 149,
        hp: 6,
        maxHp: 6
      },
      enemies: [
        { type: "goomba", x: 30, y: 12 },
        { type: "koopa", x: 52, y: 11.5 },
        { type: "goomba", x: 77, y: 12 },
        { type: "koopa", x: 90, y: 11.5 },
        { type: "goomba", x: 112, y: 12 }
      ]
    };
  }

  function cloneLevel(id) {
    if (id === "1-1-bonus") return buildBonusRoom();
    if (id === "1-2-bonus") return buildWorld1_2Bonus();
    if (id === "1-2") return buildWorld1_2();
    if (id === "1-3") return buildWorld1_3();
    if (id === "1-4") return buildWorld1_4();
    return buildWorld1_1();
  }

  function isSolidTile(t) {
    return (
      t === T.GROUND ||
      t === T.BRICK ||
      t === T.BRICK_MULTI ||
      t === T.Q_COIN ||
      t === T.Q_POWER ||
      t === T.Q_FLOWER ||
      t === T.Q_STAR ||
      t === T.Q_1UP ||
      t === T.USED ||
      t === T.STAIR ||
      t === T.BRIDGE ||
      t === T.PIPE_TL ||
      t === T.PIPE_TR ||
      t === T.PIPE_BL ||
      t === T.PIPE_BR
    );
  }

  window.SuperDC.TILE = T;
  window.SuperDC.Levels = {
    HEIGHT: HEIGHT,
    get: cloneLevel,
    isSolidTile: isSolidTile
  };
})();
