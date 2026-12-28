window.SuperDC = window.SuperDC || {};

(function () {
  const VIEW_W = 384;
  const VIEW_H = 240;
  const RENDER_SCALE = 3; // 1152 × 720 true HD canvas
  const TILE_SIZE = 16;
  const FIXED_DT = 1 / 60;

  // Authentic variable-arc SMB jump physics (clears 4-tile 64px pipes easily!)
  // Standing apex = 364^2 / (2 * 860) ≈ 77.0px (4.81 tiles!)
  // Running apex  = 400^2 / (2 * 860) ≈ 93.0px (5.81 tiles!)
  const GRAVITY_RISE_HOLD = 860;
  const GRAVITY_RISE_RELEASE = 1900;
  const GRAVITY_FALL = 1420;
  const MAX_FALL = 430;
  const BASE_WALK_SPEED = 100;
  const BASE_RUN_SPEED = 154;
  const BASE_JUMP_VEL = -364;
  const RUN_JUMP_BONUS = -36;
  const SUPERMAN_FLIGHT_SECONDS = 3.5; // 7.0s with Flower 2× Superpower
  const SUPERMAN_RECHARGE_SECONDS = 4.0; // Mandatory recharge wait after exhausting flight

  const T = window.SuperDC.TILE;
  const Levels = window.SuperDC.Levels;
  const Sprites = window.SuperDC.Sprites;
  const Audio = window.SuperDC.Audio;
  const HEROES = window.SuperDC.HEROES;
  const HERO_ORDER = window.SuperDC.HERO_ORDER;

  // DOM references
  const canvas = document.getElementById("game-canvas");
  const ctx = canvas.getContext("2d");
  ctx.imageSmoothingEnabled = true;

  const hudHeroName = document.getElementById("hud-hero-name");
  const hudScore = document.getElementById("hud-score");
  const hudCoins = document.getElementById("hud-coins");
  const hudWorld = document.getElementById("hud-world");
  const hudTime = document.getElementById("hud-time");
  const hudLives = document.getElementById("hud-lives");

  const titleOverlay = document.getElementById("title-overlay");
  const pauseOverlay = document.getElementById("pause-overlay");
  const clearOverlay = document.getElementById("clear-overlay");
  const gameoverOverlay = document.getElementById("gameover-overlay");
  const heroToast = document.getElementById("hero-toast");
  const heroGrid = document.getElementById("hero-grid");
  const worldPicker = document.getElementById("world-picker");

  const btnStart = document.getElementById("btn-start");
  const btnContinue = document.getElementById("btn-continue");
  const btnReel = document.getElementById("btn-reel");
  const btnReelToggle = document.getElementById("btn-reel-toggle");
  const btnSwap = document.getElementById("btn-swap");
  const btnMute = document.getElementById("btn-mute");
  const btnTouch = document.getElementById("btn-touch");
  const btnPause = document.getElementById("btn-pause");
  const btnResume = document.getElementById("btn-resume");
  const btnPauseSwap = document.getElementById("btn-pause-swap");
  const btnPauseRestart = document.getElementById("btn-pause-restart");
  const btnPauseTitle = document.getElementById("btn-pause-title");
  const btnNextStage = document.getElementById("btn-next-stage");
  const btnClearTitle = document.getElementById("btn-clear-title");
  const btnRetry = document.getElementById("btn-retry");
  const btnOverTitle = document.getElementById("btn-over-title");
  const pauseHeroInfo = document.getElementById("pause-hero-info");

  const clearBadge = document.getElementById("clear-badge");
  const clearTitle = document.getElementById("clear-title");
  const clearScore = document.getElementById("clear-score");
  const clearCoins = document.getElementById("clear-coins");
  const clearBonus = document.getElementById("clear-bonus");
  const overScore = document.getElementById("over-score");
  const overWorld = document.getElementById("over-world");

  const dpad = document.getElementById("dpad");
  const touchSwap = document.getElementById("touch-swap");
  const touchA = document.getElementById("touch-a");
  const touchB = document.getElementById("touch-b");

  // Input state
  const keys = {};
  const touch = { left: false, right: false, down: false, jump: false, action: false };
  let touchJumpQueued = false;
  let touchActionQueued = false;
  let prevJump = false;
  let prevAction = false;
  let gpState = { left: false, right: false, up: false, down: false, jump: false, action: false, nextHero: false, prevHero: false, reel: false, start: false };
  let gpPrev = { left: false, right: false, jump: false, action: false, nextHero: false, prevHero: false, reel: false, start: false };
  let activeGamepadConnected = false;

  // Game state
  let mode = "title";
  let reelMode = true;
  let selectedHeroId = "superman";
  let selectedStartWorld = "1-1";
  let level = null;
  let currentLevelId = "1-1";
  let cameraX = 0;
  let maxCamX = 0;
  let animTime = 0;
  let timeLeft = 400;
  let score = 0;
  let coins = 0;
  let lives = 3;
  let hitCheckpoint = false;
  let toastTimer = 0;
  let screenShake = 0;
  let hitStop = 0;

  // Entities
  let player = null;
  let enemies = [];
  let powerups = [];
  let projectiles = [];
  let platforms = [];
  let glConstruct = null;
  let particles = [];
  let popups = [];
  let afterimages = [];
  let blockBumps = [];
  let brickCoinsLeft = {};
  let fireworks = [];
  let dustMotes = [];
  let flagY = 3 * TILE_SIZE + 8;
  let pipeAnim = null;
  let flagpoleTimer = 0;
  let flagpoleBonus = 0;
  let castleMarchDone = false;
  let flattenedPipes = [];
  let pulledCastle = null;
  let castleSmashed = false;
  let batplaneRescue = null;
  let shockwaves = [];
  let firebars = [];
  let boss = null;
  let bossClearState = null;
  let lassoFlagAnim = null;
  let castleSmashState = null;
  let castleDebris = [];
  let smokePuffs = [];
  let impactFlash = 0;

  // Ambient floating sunlight / dusk motes
  for (let i = 0; i < 24; i++) {
    dustMotes.push({
      x: Math.random() * VIEW_W,
      y: Math.random() * (VIEW_H - 36),
      vx: -6 - Math.random() * 10,
      vy: -2 + Math.random() * 4,
      r: 0.7 + Math.random() * 1.1,
      a: 0.25 + Math.random() * 0.45
    });
  }

  // Utilities
  function clamp(v, lo, hi) {
    return v < lo ? lo : v > hi ? hi : v;
  }

  function pad(n, len) {
    let s = String(Math.max(0, Math.floor(n)));
    while (s.length < len) s = "0" + s;
    return s;
  }

  function aabb(ax, ay, aw, ah, bx, by, bw, bh) {
    return ax < bx + bw && ax + aw > bx && ay < by + bh && ay + ah > by;
  }

  function showToast(text) {
    heroToast.textContent = text;
    heroToast.classList.add("show");
    toastTimer = 1.45;
  }

  function addScore(pts, x, y, label) {
    score += pts;
    if (x !== undefined && y !== undefined) {
      popups.push({
        x: x,
        y: y,
        vy: -38,
        text: label || String(pts),
        life: 0.85,
        color: label === "1UP" ? "#4ade80" : "#fef08a"
      });
    }
    updateHud();
  }

  function addCoin(x, y) {
    coins++;
    if (coins >= 100) {
      coins = 0;
      lives++;
      Audio.playSfx("oneUp");
      addScore(0, x, y - 10, "1UP");
    } else {
      Audio.playSfx("coin");
      addScore(200, x, y);
    }
    updateHud();
  }

  function setOverlay(which) {
    titleOverlay.classList.toggle("visible", which === "title");
    pauseOverlay.classList.toggle("visible", which === "pause");
    clearOverlay.classList.toggle("visible", which === "clear");
    gameoverOverlay.classList.toggle("visible", which === "gameover");
  }

  function getPowerLabel(h) {
    return reelMode && h.reelPowerLabel ? h.reelPowerLabel : h.powerLabel;
  }

  function syncReelButtons() {
    if (btnReel) {
      btnReel.classList.toggle("active", reelMode);
      btnReel.setAttribute("aria-pressed", reelMode ? "true" : "false");
      btnReel.textContent = reelMode ? "REEL MODE: ON" : "CLASSIC MODE";
    }
    if (btnReelToggle) {
      btnReelToggle.classList.toggle("active", reelMode);
      btnReelToggle.setAttribute("aria-pressed", reelMode ? "true" : "false");
      btnReelToggle.textContent = reelMode ? "REEL MODE: ON" : "CLASSIC MODE";
    }
    const cards = heroGrid.querySelectorAll(".hero-card");
    cards.forEach(function (card) {
      const h = HEROES[card.dataset.hero];
      const pw = card.querySelector(".hero-card-power");
      if (h && pw) pw.textContent = getPowerLabel(h);
    });
  }

  function toggleReelMode() {
    reelMode = !reelMode;
    syncReelButtons();
    if (!reelMode && player) player.flying = false;
    Audio.playSfx("swap");
    showToast(reelMode ? "REEL PARODY MODE: ON!" : "CLASSIC MODE: ON");
    updateHud();
  }

  function updateHud() {
    const hero = HEROES[player ? player.heroId : selectedHeroId];
    const is2x = player && player.power >= 2;
    hudHeroName.textContent = hero.shortName + (is2x ? " 2×" : "");
    hudScore.textContent = pad(score, 6);
    hudCoins.textContent = pad(coins, 2);
    hudWorld.textContent = level ? level.name : "1-1";
    hudTime.textContent = pad(Math.ceil(timeLeft), 3);
    hudLives.textContent = "×" + Math.max(0, lives);
    if (pauseHeroInfo) {
      pauseHeroInfo.textContent = "Active Hero: " + hero.name + " (" + getPowerLabel(hero) + ")";
    }
  }

  // Hero select UI cards (HD 96×96 portraits)
  function buildHeroGrid() {
    heroGrid.innerHTML = "";
    HERO_ORDER.forEach(function (id) {
      const h = HEROES[id];
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "hero-card" + (id === selectedHeroId ? " selected" : "");
      btn.style.setProperty("--hero-accent", h.accent);
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", id === selectedHeroId ? "true" : "false");
      btn.dataset.hero = id;

      const c = document.createElement("canvas");
      c.width = 96;
      c.height = 96;
      c.className = "hero-preview";
      Sprites.drawPreview(id, c);

      const k = document.createElement("span");
      k.className = "hero-card-key";
      k.textContent = "KEY " + h.key;

      const nm = document.createElement("span");
      nm.className = "hero-card-name";
      nm.textContent = h.name;

      const pw = document.createElement("span");
      pw.className = "hero-card-power";
      pw.textContent = getPowerLabel(h);

      btn.appendChild(c);
      btn.appendChild(k);
      btn.appendChild(nm);
      btn.appendChild(pw);

      btn.addEventListener("click", function () {
        Audio.unlock();
        selectHero(id, true);
        Audio.playSfx("swap");
      });
      heroGrid.appendChild(btn);
    });
  }

  function selectHero(id, silent) {
    if (!HEROES[id]) return;
    selectedHeroId = id;
    const cards = heroGrid.querySelectorAll(".hero-card");
    cards.forEach(function (card) {
      const active = card.dataset.hero === id;
      card.classList.toggle("selected", active);
      card.setAttribute("aria-checked", active ? "true" : "false");
    });
    if (player) {
      player.heroId = id;
      player.doubleJumpUsed = false;
      player.dashTimer = 0;
      player.lassoTimer = 0;
      player.heatTimer = 0;
      player.glideEnergy = 1.0;
      player.flightCooldown = 0;
      player.hasFlown = false;
      player.flying = false;
      player.crouching = false;
      const oldBottom = player.y + player.h;
      player.h = getStandingHeight();
      player.y = oldBottom - player.h;
      player.specialCd = 0;
      player.scaleX = 1.18;
      player.scaleY = 0.86;
      if (!silent) {
        Audio.playSfx("swap");
        spawnBurst(player.x + player.w / 2, player.y + player.h / 2, HEROES[id].accent, 14);
        showToast(HEROES[id].name.toUpperCase() + " — " + getPowerLabel(HEROES[id]).toUpperCase());
      }
    }
    updateHud();
  }

  function cycleHero(dir) {
    const step = dir === -1 ? -1 : 1;
    const cur = player ? player.heroId : selectedHeroId;
    const idx = HERO_ORDER.indexOf(cur);
    const next = HERO_ORDER[(idx + step + HERO_ORDER.length) % HERO_ORDER.length];
    selectHero(next, false);
  }

  function getStandingHeight() {
    return player && player.power > 0 ? 22 : 15;
  }

  function getCrouchHeight() {
    return player && player.power > 0 ? 14 : 11;
  }

  function canStandUp() {
    if (!player || !level) return true;
    const standH = getStandingHeight();
    if (player.h >= standH) return true;
    const testY = player.y + player.h - standH;
    const x0 = Math.floor((player.x + 1) / TILE_SIZE);
    const x1 = Math.floor((player.x + player.w - 1) / TILE_SIZE);
    const ty = Math.floor(testY / TILE_SIZE);
    for (let tx = x0; tx <= x1; tx++) {
      if (Levels.isSolidTile(getTile(tx, ty))) return false;
    }
    return true;
  }

  function setCrouch(wantCrouch) {
    if (!player) return;
    if (wantCrouch && !player.crouching) {
      const oldBottom = player.y + player.h;
      player.crouching = true;
      player.h = getCrouchHeight();
      player.y = oldBottom - player.h;
    } else if (!wantCrouch && player.crouching) {
      if (!canStandUp()) return;
      const oldBottom = player.y + player.h;
      player.crouching = false;
      player.h = getStandingHeight();
      player.y = oldBottom - player.h;
    }
  }

  function getStandingWarpPipe() {
    if (!player || !player.onGround || !level || !level.warps) return null;
    for (let i = 0; i < level.warps.length; i++) {
      const w = level.warps[i];
      if (!isPipeTile(getTile(w.x, w.y))) continue;
      const wx = w.x * TILE_SIZE;
      const wy = w.y * TILE_SIZE;
      if (
        Math.abs(player.x + player.w / 2 - (wx + TILE_SIZE)) <= 14 &&
        Math.abs(player.y + player.h - wy) <= 4
      ) {
        return w;
      }
    }
    return null;
  }

  function createPlayer(heroId, spawnX, spawnY, keepPower) {
    const power = keepPower && player ? player.power : 0;
    const h = power > 0 ? 22 : 15;
    return {
      heroId: heroId,
      x: spawnX * TILE_SIZE + 2,
      y: spawnY * TILE_SIZE + (TILE_SIZE - h),
      w: 12,
      h: h,
      vx: 0,
      vy: 0,
      facing: 1,
      onGround: false,
      wasOnGround: false,
      coyote: 0,
      jumpBuf: 0,
      power: power,
      invuln: 0,
      starTimer: 0,
      runFrame: 0,
      doubleJumpUsed: false,
      glideEnergy: 1.0,
      flightCooldown: 0,
      hasFlown: false,
      gliding: false,
      flying: false,
      crouching: false,
      specialCd: 0,
      dashTimer: 0,
      dashDir: 1,
      lassoTimer: 0,
      heatTimer: 0,
      deathTimer: 0,
      scaleX: 1,
      scaleY: 1
    };
  }

  function loadLevel(levelId, options) {
    const opts = options || {};
    level = Levels.get(levelId);
    currentLevelId = levelId;
    if (!opts.keepTime) timeLeft = level.time;
    brickCoinsLeft = {};
    blockBumps = [];
    powerups = [];
    projectiles = [];
    particles = [];
    popups = [];
    afterimages = [];
    fireworks = [];
    glConstruct = null;
    flagY = 3 * TILE_SIZE + 8;
    pipeAnim = null;
    flagpoleTimer = 0;
    castleMarchDone = false;
    flattenedPipes = [];
    pulledCastle = null;
    castleSmashed = false;
    batplaneRescue = null;
    shockwaves = [];
    bossClearState = null;
    lassoFlagAnim = null;
    castleSmashState = null;
    castleDebris = [];
    smokePuffs = [];
    impactFlash = 0;

    firebars = (level.firebars || []).map(function (fb) {
      return {
        x: fb.x * TILE_SIZE + 8,
        y: fb.y * TILE_SIZE + 8,
        len: fb.len || 5,
        speed: fb.speed || 2.0,
        angle: Math.random() * Math.PI * 2
      };
    });

    boss = level.boss
      ? {
          x: level.boss.x * TILE_SIZE,
          y: level.boss.y * TILE_SIZE,
          w: 28,
          h: 36,
          vx: -34,
          vy: 0,
          facing: -1,
          minX: level.boss.minX * TILE_SIZE,
          maxX: level.boss.maxX * TILE_SIZE,
          hp: level.boss.hp || 6,
          maxHp: level.boss.maxHp || 6,
          fireTimer: 1.5,
          jumpTimer: 2.2,
          hitFlash: 0,
          falling: false
        }
      : null;

    platforms = level.movingPlatforms.map(function (p) {
      return {
        x: p.x * TILE_SIZE,
        y: p.y * TILE_SIZE,
        w: p.w * TILE_SIZE,
        h: 8,
        minX: p.minX !== undefined ? p.minX * TILE_SIZE : p.x * TILE_SIZE,
        maxX: p.maxX !== undefined ? p.maxX * TILE_SIZE : p.x * TILE_SIZE,
        minY: p.minY !== undefined ? p.minY * TILE_SIZE : p.y * TILE_SIZE,
        maxY: p.maxY !== undefined ? p.maxY * TILE_SIZE : p.y * TILE_SIZE,
        vx: (p.vx || 0) * 28,
        vy: (p.vy || 0) * 26
      };
    });

    enemies = level.enemies.map(function (e) {
      const h = e.type === "koopa" ? 22 : e.type === "piranha" ? 22 : 14;
      const w = e.type === "piranha" ? 12 : 14;
      return {
        type: e.type,
        x: e.x * TILE_SIZE,
        y: e.type === "piranha" ? e.pipeTopY * TILE_SIZE : e.y * TILE_SIZE + (TILE_SIZE - h),
        w: w,
        h: h,
        vx: e.type === "piranha" ? 0 : -34,
        vy: 0,
        active: false,
        state: "walk",
        timer: 0,
        baseY: e.pipeTopY ? e.pipeTopY * TILE_SIZE : 0,
        phase: Math.random() * Math.PI * 2,
        frame: 0
      };
    });

    const sx = opts.spawnX !== undefined ? opts.spawnX : hitCheckpoint && level.checkpointX ? level.checkpointX : level.spawn.x;
    const sy = opts.spawnY !== undefined ? opts.spawnY : level.spawn.y;
    player = createPlayer(selectedHeroId, sx, sy, opts.keepPower !== false);
    cameraX = clamp(player.x - VIEW_W * 0.35, 0, Math.max(0, level.width * TILE_SIZE - VIEW_W));
    maxCamX = cameraX;

    if (opts.emerge) {
      // Classic emergence rising out of the exit warp pipe
      const targetY = opts.spawnY * TILE_SIZE - player.h;
      player.x = sx * TILE_SIZE - player.w / 2;
      player.y = opts.spawnY * TILE_SIZE + 4;
      mode = "pipe";
      pipeAnim = { dir: -1, targetY: targetY, timer: 0.58 };
      Audio.playSfx("pipe");
    } else {
      mode = "playing";
    }
    if (levelId === "1-1" || levelId === "1-2" || levelId === "1-3" || levelId === "1-4") {
      saveGameProgress({ levelId: levelId });
    }
    setOverlay(null);
    updateHud();
    Audio.startMusic(level.music || "overworld");
  }

  const SAVE_KEY = "superdc_save_v1";

  function normalizeLevelId(id) {
    if (id === "1-1-bonus") return "1-1";
    if (id === "1-2-bonus") return "1-2";
    if (id === "1-2" || id === "1-3" || id === "1-4") return id;
    return "1-1";
  }

  function syncWorldPicker() {
    if (!worldPicker) return;
    worldPicker.querySelectorAll(".world-pill").forEach(function (btn) {
      const sel = btn.dataset.world === selectedStartWorld;
      btn.classList.toggle("selected", sel);
      btn.setAttribute("aria-checked", sel ? "true" : "false");
    });
  }

  function loadSavedGame() {
    try {
      const raw = window.localStorage.getItem(SAVE_KEY);
      if (!raw) return null;
      const data = JSON.parse(raw);
      if (!data || typeof data !== "object") return null;
      const levelId = normalizeLevelId(data.levelId);
      const heroId = HEROES[data.heroId] ? data.heroId : "superman";
      return {
        levelId: levelId,
        heroId: heroId,
        score: Math.max(0, Number(data.score) || 0),
        coins: Math.max(0, Math.min(99, Number(data.coins) || 0)),
        lives: Math.max(1, Number(data.lives) || 3),
        power: Math.max(0, Math.min(2, Number(data.power) || 0)),
        hitCheckpoint: !!data.hitCheckpoint,
        reelMode: data.reelMode !== undefined ? !!data.reelMode : true
      };
    } catch (err) {
      return null;
    }
  }

  function saveGameProgress(override) {
    const o = override || {};
    const payload = {
      levelId: normalizeLevelId(o.levelId !== undefined ? o.levelId : currentLevelId),
      heroId: HEROES[o.heroId || selectedHeroId] ? (o.heroId || selectedHeroId) : "superman",
      score: o.score !== undefined ? o.score : score,
      coins: o.coins !== undefined ? o.coins : coins,
      lives: o.lives !== undefined ? o.lives : lives,
      power: o.power !== undefined ? o.power : (player ? player.power : 0),
      hitCheckpoint: o.hitCheckpoint !== undefined ? o.hitCheckpoint : hitCheckpoint,
      reelMode: o.reelMode !== undefined ? o.reelMode : reelMode
    };
    try {
      window.localStorage.setItem(SAVE_KEY, JSON.stringify(payload));
    } catch (err) {
      // Ignore storage errors (private mode / quota)
    }
  }

  function clearSavedGame() {
    try {
      window.localStorage.removeItem(SAVE_KEY);
    } catch (err) {
      // Ignore storage errors
    }
  }

  function refreshTitleSaveUI() {
    const save = loadSavedGame();
    if (btnContinue) {
      if (save) {
        btnContinue.classList.remove("hidden");
        btnContinue.textContent = "CONTINUE " + save.levelId;
      } else {
        btnContinue.classList.add("hidden");
      }
    }
    if (btnStart) {
      if (save) {
        btnStart.classList.remove("primary");
        btnStart.textContent = "NEW " + selectedStartWorld;
      } else {
        btnStart.classList.add("primary");
        btnStart.textContent = "PLAY " + selectedStartWorld;
      }
    }
  }

  function continueSavedGame() {
    const save = loadSavedGame();
    if (!save) {
      startNewGame();
      return;
    }
    Audio.unlock();
    score = save.score;
    coins = save.coins;
    lives = Math.max(1, save.lives);
    hitCheckpoint = save.hitCheckpoint;
    loadLevel(save.levelId, { keepPower: false, keepTime: false });
    if (save.power > 0 && player) {
      const oldBottom = player.y + player.h;
      player.power = save.power;
      player.h = getStandingHeight();
      player.y = oldBottom - player.h;
    }
    showToast("CONTINUING WORLD " + save.levelId + "!");
  }

  function startNewGame() {
    Audio.unlock();
    clearSavedGame();
    score = 0;
    coins = 0;
    lives = 3;
    hitCheckpoint = false;
    const wId = normalizeLevelId(selectedStartWorld);
    loadLevel(wId, { keepPower: false, keepTime: false });
    saveGameProgress({ levelId: wId, score: 0, coins: 0, lives: 3, power: 0, hitCheckpoint: false });
    showToast(HEROES[selectedHeroId].name.toUpperCase() + " — WORLD " + wId + "!");
  }

  // Particles
  function spawnBurst(x, y, color, count) {
    for (let i = 0; i < (count || 8); i++) {
      const ang = (Math.PI * 2 * i) / (count || 8) + Math.random() * 0.4;
      const spd = 48 + Math.random() * 100;
      particles.push({
        x: x,
        y: y,
        vx: Math.cos(ang) * spd,
        vy: Math.sin(ang) * spd - 45,
        size: 2.2 + Math.random() * 1.8,
        color: color,
        life: 0.36 + Math.random() * 0.25,
        maxLife: 0.6,
        gravity: 270,
        glow: true
      });
    }
  }

  function spawnDust(x, y, count) {
    for (let i = 0; i < (count || 5); i++) {
      particles.push({
        x: x + (Math.random() - 0.5) * 10,
        y: y - 1,
        vx: (Math.random() - 0.5) * 44,
        vy: -14 - Math.random() * 24,
        size: 2 + Math.random() * 2,
        color: level && level.theme === "underground" ? "rgba(186,230,253,0.65)" : "rgba(255,248,230,0.75)",
        life: 0.28 + Math.random() * 0.14,
        maxLife: 0.42,
        gravity: 25
      });
    }
  }

  function spawnBrickDebris(tx, ty) {
    const cx = tx * TILE_SIZE + 8;
    const cy = ty * TILE_SIZE + 8;
    const col = level.theme === "underground" ? "#3b82f6" : "#c2410c";
    [
      { vx: -62, vy: -190 },
      { vx: 62, vy: -190 },
      { vx: -42, vy: -130 },
      { vx: 42, vy: -130 }
    ].forEach(function (v) {
      particles.push({
        x: cx,
        y: cy,
        vx: v.vx,
        vy: v.vy,
        size: 5,
        color: col,
        life: 0.95,
        maxLife: 0.95,
        gravity: 680,
        rot: Math.random() * 3
      });
    });
  }

  // Tile helpers
  function getTile(tx, ty) {
    if (!level) return T.EMPTY;
    if (tx < 0 || tx >= level.width) return T.STAIR;
    if (ty < 0 || ty >= level.height) return T.EMPTY;
    return level.grid[ty][tx];
  }

  function setTile(tx, ty, val) {
    if (!level || tx < 0 || tx >= level.width || ty < 0 || ty >= level.height) return;
    level.grid[ty][tx] = val;
  }

  function bumpBlock(tx, ty, fromStrong) {
    const tile = getTile(tx, ty);
    if (tile === T.EMPTY) return;

    enemies.forEach(function (e) {
      if (e.state === "dead" || e.state === "flat" || e.type === "piranha") return;
      if (
        e.x + e.w > tx * TILE_SIZE &&
        e.x < (tx + 1) * TILE_SIZE &&
        Math.abs(e.y + e.h - ty * TILE_SIZE) < 8
      ) {
        defeatEnemy(e, e.x < tx * TILE_SIZE + 8 ? -65 : 65);
      }
    });

    if (tile === T.INVISIBLE_1UP) {
      setTile(tx, ty, T.USED);
      blockBumps.push({ tx: tx, ty: ty, offset: -5.5 });
      spawnPowerup("oneup", tx, ty);
      Audio.playSfx("powerupAppear");
      return;
    }

    if (tile === T.Q_COIN) {
      setTile(tx, ty, T.USED);
      blockBumps.push({ tx: tx, ty: ty, offset: -5.5 });
      addCoin(tx * TILE_SIZE + 8, ty * TILE_SIZE - 4);
      spawnBurst(tx * TILE_SIZE + 8, ty * TILE_SIZE, "#fde047", 6);
      particles.push({ x: tx * TILE_SIZE + 8, y: ty * TILE_SIZE - 6, vx: 0, vy: -205, size: 7, color: "#facc15", life: 0.44, maxLife: 0.44, gravity: 520, isCoin: true });
      return;
    }

    if (tile === T.Q_FLOWER) {
      setTile(tx, ty, T.USED);
      blockBumps.push({ tx: tx, ty: ty, offset: -5.5 });
      spawnPowerup("flower", tx, ty);
      Audio.playSfx("powerupAppear");
      return;
    }

    if (tile === T.Q_POWER) {
      setTile(tx, ty, T.USED);
      blockBumps.push({ tx: tx, ty: ty, offset: -5.5 });
      spawnPowerup(player.power > 0 ? "flower" : "mushroom", tx, ty);
      Audio.playSfx("powerupAppear");
      return;
    }

    if (tile === T.Q_STAR) {
      setTile(tx, ty, T.USED);
      blockBumps.push({ tx: tx, ty: ty, offset: -5.5 });
      spawnPowerup("star", tx, ty);
      Audio.playSfx("powerupAppear");
      return;
    }

    if (tile === T.Q_1UP) {
      setTile(tx, ty, T.USED);
      blockBumps.push({ tx: tx, ty: ty, offset: -5.5 });
      spawnPowerup("oneup", tx, ty);
      Audio.playSfx("powerupAppear");
      return;
    }

    if (tile === T.BRICK_MULTI) {
      const key = tx + "," + ty;
      if (brickCoinsLeft[key] === undefined) brickCoinsLeft[key] = 5;
      brickCoinsLeft[key]--;
      blockBumps.push({ tx: tx, ty: ty, offset: -5.5 });
      addCoin(tx * TILE_SIZE + 8, ty * TILE_SIZE - 4);
      particles.push({ x: tx * TILE_SIZE + 8, y: ty * TILE_SIZE - 6, vx: 0, vy: -205, size: 7, color: "#facc15", life: 0.44, maxLife: 0.44, gravity: 520, isCoin: true });
      if (brickCoinsLeft[key] <= 0) setTile(tx, ty, T.USED);
      return;
    }

    if (tile === T.BRICK) {
      if (fromStrong || player.power > 0) {
        setTile(tx, ty, T.EMPTY);
        spawnBrickDebris(tx, ty);
        addScore(50);
        Audio.playSfx("breakBrick");
        screenShake = 0.1;
        hitStop = 0.025;
      } else {
        blockBumps.push({ tx: tx, ty: ty, offset: -4.5 });
        Audio.playSfx("bump");
      }
      return;
    }

    Audio.playSfx("bump");
  }

  function spawnPowerup(type, tx, ty) {
    powerups.push({
      type: type,
      x: tx * TILE_SIZE + 1,
      y: ty * TILE_SIZE - 14,
      w: 14,
      h: 14,
      vx: type === "flower" ? 0 : 48,
      vy: type === "star" ? -185 : 0,
      emergeTimer: 0.28
    });
  }

  function defeatEnemy(e, launchVx) {
    if (e.state === "dead") return;
    e.state = "dead";
    e.vx = launchVx !== undefined ? launchVx : 45;
    e.vy = -165;
    e.timer = 1.2;
    hitStop = 0.025;
    Audio.playSfx("kick");
    spawnBurst(e.x + e.w / 2, e.y + e.h / 2, "#fde047", 7);
    addScore(100, e.x + 7, e.y);
  }

  function growPlayer(toLevel) {
    if (toLevel <= player.power) {
      addScore(1000, player.x + 6, player.y);
      Audio.playSfx("powerup");
      return;
    }
    const oldBottom = player.y + player.h;
    player.power = toLevel;
    player.crouching = false;
    player.h = player.power > 0 ? 22 : 15;
    player.y = oldBottom - player.h;
    player.scaleX = 1.24;
    player.scaleY = 0.8;
    Audio.playSfx("powerup");
    spawnBurst(player.x + player.w / 2, player.y + player.h / 2, toLevel >= 2 ? "#fef08a" : "#fde047", 18);
    if (toLevel >= 2) {
      showToast("2× SUPERPOWER ACTIVATED!");
      addScore(1000, player.x + 6, player.y, "2× POWER!");
    } else {
      addScore(1000, player.x + 6, player.y);
    }
  }

  function damagePlayer() {
    if (player.invuln > 0 || player.starTimer > 0 || player.dashTimer > 0) return;
    player.flying = false;
    player.crouching = false;
    if (player.power > 0) {
      const oldBottom = player.y + player.h;
      player.power = 0;
      player.h = 15;
      player.y = oldBottom - player.h;
      player.invuln = 1.9;
      Audio.playSfx("hurt");
      rumble(180, 0.5, 0.7);
      spawnBurst(player.x + player.w / 2, player.y + player.h / 2, "#ffffff", 12);
      screenShake = 0.16;
      return;
    }
    killPlayer();
  }

  function killPlayer() {
    if (mode === "dying") return;
    player.flying = false;
    player.crouching = false;
    mode = "dying";
    player.vy = -305;
    player.vx = 0;
    player.deathTimer = 1.85;
    Audio.playSfx("die");
  }

  function isPipeTile(t) {
    return t === T.PIPE_TL || t === T.PIPE_TR || t === T.PIPE_BL || t === T.PIPE_BR;
  }

  function flattenPipeAt(tx, ty) {
    const t = getTile(tx, ty);
    if (!isPipeTile(t)) return false;
    const leftX = (t === T.PIPE_TR || t === T.PIPE_BR) ? tx - 1 : tx;
    let topY = ty;
    while (topY > 0 && isPipeTile(getTile(leftX, topY - 1))) topY--;
    let botY = ty;
    while (botY < level.height - 1 && isPipeTile(getTile(leftX, botY + 1))) botY++;
    for (let y = topY; y <= botY; y++) {
      setTile(leftX, y, T.EMPTY);
      setTile(leftX + 1, y, T.EMPTY);
    }
    // Remove any piranha plant living in this pipe
    enemies = enemies.filter(function (e) {
      if (e.type !== "piranha") return true;
      return !(e.x >= leftX * TILE_SIZE - 8 && e.x <= (leftX + 2) * TILE_SIZE + 8);
    });
    const groundY = (botY + 1) * TILE_SIZE;
    flattenedPipes.push({ x: leftX * TILE_SIZE, y: groundY });
    Audio.playSfx("flatten");
    spawnBurst(leftX * TILE_SIZE + 16, groundY - 6, "#4ade80", 14);
    addScore(200, leftX * TILE_SIZE + 16, groundY - 14, "SQUASHED!");
    screenShake = 0.14;
    return true;
  }

  function triggerBatplaneRescue() {
    let safeTx = -1;
    const curTx = Math.floor(player.x / TILE_SIZE);
    for (let tx = curTx + 1; tx < Math.min(level.width - 5, curTx + 18); tx++) {
      if (getTile(tx, 13) === T.GROUND && !Levels.isSolidTile(getTile(tx, 12))) {
        safeTx = tx;
        break;
      }
    }
    if (safeTx < 0) {
      for (let tx = curTx - 1; tx >= Math.max(2, curTx - 14); tx--) {
        if (getTile(tx, 13) === T.GROUND && !Levels.isSolidTile(getTile(tx, 12))) {
          safeTx = tx;
          break;
        }
      }
    }
    if (safeTx < 0) safeTx = Math.max(2, curTx);
    const targetX = safeTx * TILE_SIZE + 2;
    const targetY = 12 * TILE_SIZE - player.h;

    mode = "batplane";
    player.vx = 0;
    player.vy = 0;
    player.onGround = false;
    batplaneRescue = {
      phase: 0, // 0=fly in & drop rope, 1=hoist & carry, 2=release & fly off
      timer: 0,
      planeX: cameraX - 48,
      planeY: 28,
      startX: player.x,
      startY: Math.min(player.y, 13 * TILE_SIZE + 10),
      targetX: targetX,
      targetY: targetY,
      ropeLen: 0
    };
    Audio.playSfx("batplane");
    showToast("BATPLANE RESCUE!");
  }

  function spawnCastleExplosion(cx, cy, count, includeGold) {
    for (let i = 0; i < count; i++) {
      const ang = -Math.PI * 0.92 + Math.random() * Math.PI * 0.84;
      const spd = 65 + Math.random() * 190;
      const isGold = includeGold && i % 4 === 0;
      castleDebris.push({
        x: cx + (Math.random() - 0.5) * 26,
        y: cy + (Math.random() - 0.5) * 20,
        vx: Math.cos(ang) * spd + (Math.random() < 0.5 ? -35 : 35),
        vy: Math.sin(ang) * spd - 40 - Math.random() * 80,
        w: 4 + Math.random() * 5.5,
        h: 3.5 + Math.random() * 4.5,
        rot: Math.random() * Math.PI,
        vr: (Math.random() - 0.5) * 14,
        color: isGold ? (i % 8 === 0 ? "#fef08a" : "#f59e0b") : (i % 2 === 0 ? "#94a3b8" : "#475569"),
        life: 2.2 + Math.random() * 0.9,
        maxLife: 3.1
      });
    }
    for (let s = 0; s < 8; s++) {
      smokePuffs.push({
        x: cx + (Math.random() - 0.5) * 34,
        y: cy + (Math.random() - 0.5) * 22,
        vx: (Math.random() - 0.5) * 48,
        vy: -22 - Math.random() * 38,
        r: 7 + Math.random() * 6,
        grow: 18 + Math.random() * 14,
        life: 1.3 + Math.random() * 0.6,
        maxLife: 1.9,
        color: s % 3 === 0 ? "#fef3c7" : "#94a3b8"
      });
    }
  }

  function triggerCastleSmash() {
    if (castleSmashed || mode === "castleSmash" || level.castleDoorX <= 0) return;
    const dx = level.castleDoorX;
    const cx = dx * TILE_SIZE + 8;
    const cy = 10 * TILE_SIZE + 8;
    mode = "castleSmash";
    player.vx = 0;
    player.vy = 0;
    player.flying = false;
    player.hasFlown = false;
    player.x = cx - 22;
    player.y = 9 * TILE_SIZE + 10;
    player.facing = 1;
    impactFlash = 0.9;
    screenShake = 0.72;
    hitStop = 0.08;
    Audio.playSfx("castleSmash");
    shockwaves.push({ x: cx, y: cy, r: 8, maxR: 78, color: "#fef08a" });
    shockwaves.push({ x: cx, y: cy, r: 4, maxR: 54, color: "#ef4444" });
    spawnCastleExplosion(cx, cy, 18, false);
    castleSmashState = {
      phase: 0, // 0 = punch impact, 1 = progressive collapse, 2 = hero lands in smoking ruins
      timer: 0,
      step: 0,
      dx: dx,
      cx: cx,
      cy: cy
    };
  }

  function startCastlePull() {
    const dx = level.castleDoorX;
    for (let y = 8; y <= 12; y++) {
      for (let x = dx - 2; x <= dx + 2; x++) {
        setTile(x, y, T.EMPTY);
      }
    }
    pulledCastle = {
      x: dx * TILE_SIZE + 8,
      y: 10 * TILE_SIZE + 8,
      startX: dx * TILE_SIZE + 8,
      targetX: player.x + 56,
      angle: 0,
      phase: 0, // 0=lift & tilt, 1=pull, 2=slam
      timer: 0
    };
    mode = "castlePull";
    player.vx = 0;
    player.vy = 0;
    player.facing = 1;
    Audio.playSfx("tractorBeam");
    showToast("HOME DELIVERY!");
  }

  function finishStageClear() {
    mode = "clear";
    saveGameProgress({
      levelId: level.nextLevel ? level.nextLevel : "1-1",
      hitCheckpoint: false,
      power: level.nextLevel && player ? player.power : 0,
      lives: Math.max(3, lives)
    });
    clearScore.textContent = pad(score, 6);
    clearCoins.textContent = pad(coins, 2);
    clearBonus.textContent = String(flagpoleBonus);
    if (level.nextLevel) {
      clearBadge.textContent = "STAGE CLEAR";
      clearTitle.textContent = "WORLD " + level.name + " COMPLETE!";
      btnNextStage.textContent = "PLAY WORLD " + level.nextLevel;
    } else {
      clearBadge.textContent = "VICTORY!";
      clearTitle.textContent = "JUSTICE LEAGUE SAVED THE WORLD!";
      btnNextStage.textContent = "PLAY AGAIN";
    }
    setOverlay("clear");
  }

  function damageBoss(dmg) {
    if (!boss || boss.falling || boss.hp <= 0) return;
    boss.hp = Math.max(0, boss.hp - (dmg || 1));
    boss.hitFlash = 0.16;
    Audio.playSfx("bossHit");
    rumble(130, 0.5, 0.65);
    spawnBurst(boss.x + boss.w / 2, boss.y + boss.h / 2, "#ef4444", 10);
    addScore(200 * (dmg || 1), boss.x + boss.w / 2, boss.y - 6, "-" + (dmg || 1));
    if (boss.hp <= 0) {
      triggerBossClear();
    }
  }

  function triggerBossClear() {
    if (mode === "bossClear") return;
    mode = "bossClear";
    player.vx = 0;
    player.vy = 0;
    player.flying = false;
    bossClearState = {
      timer: 0,
      collapseCol: 150,
      collapseTick: 0,
      bossDropped: false
    };
    if (boss) {
      boss.falling = true;
      boss.vy = -80;
    }
    flagpoleBonus = 5000;
    addScore(5000, (boss ? boss.x : player.x) + 12, 120, "DARKSEID DEFEATED!");
    showToast("DARKSEID DEFEATED!");
    Audio.playSfx("castleSmash");
    screenShake = 0.38;
  }

  // Lasso of Truth private secrets confessed by enemies!
  const ENEMY_SECRETS = {
    goomba: [
      "I like to eat mushroom pizza!",
      "I secretly root for Superman!",
      "I'm terrified of plumbers!",
      "I only walk left to look busy!",
      "My helmet is two sizes too big!"
    ],
    koopa: [
      "I hide in my shell when I cry!",
      "Lex never gave me dental!",
      "I wax my shell every Tuesday!",
      "I get motion sick when kicked!"
    ],
    piranha: [
      "I'm actually a vegetarian!",
      "I just want a little sunlight!",
      "I'm allergic to Miracle-Gro!"
    ],
    boss: [
      "I sleep with a nightlight on Apokolips!",
      "My Anti-Life Equation has a typo!",
      "I watch rom-coms in secret!"
    ]
  };
  const secretCounters = { goomba: 0, koopa: 0, piranha: 0, boss: 0 };

  function nextSecret(type) {
    const pool = ENEMY_SECRETS[type] || ENEMY_SECRETS.goomba;
    const idx = secretCounters[type] || 0;
    secretCounters[type] = (idx + 1) % pool.length;
    return pool[idx];
  }

  function lassoEnemy(e) {
    if (e.state === "dead" || e.state === "flat" || e.state === "lassoed" || e.state === "dizzy") return;
    e.state = "lassoed";
    e.timer = 1.75;
    e.spinAngle = 0;
    e.lassoBaseY = e.y;
    e.secret = nextSecret(e.type);
    e.vx = 0;
    e.vy = 0;
    Audio.playSfx("truthSpin");
    rumble(110, 0.35, 0.45);
    spawnBurst(e.x + e.w / 2, e.y + e.h / 2, "#fde047", 10);
  }

  // Hero special abilities (2× Enhanced with Flower / Solar Crest!)
  function triggerHeroSpecial() {
    if (player.specialCd > 0) return;
    const h = HEROES[player.heroId];
    const is2x = player.power >= 2;
    const cdMult = is2x ? 0.5 : 1.0;
    player.specialCd = h.specialCooldown * cdMult;

    if (player.heroId === "superman") {
      player.heatTimer = is2x ? 0.32 : 0.22;
      Audio.playSfx("laser");
      const bw = is2x ? 32 : 18;
      const bh = is2x ? 8 : 4;
      projectiles.push({
        type: "heat",
        x: player.facing > 0 ? player.x + player.w : player.x - bw,
        y: player.y + (player.power > 0 ? (is2x ? 3 : 5) : 4),
        w: bw,
        h: bh,
        vx: player.facing * (is2x ? 420 : 305),
        vy: 0,
        life: is2x ? 0.85 : 0.6,
        strong: player.power > 0,
        damage: is2x ? 2 : 1,
        enhanced: is2x
      });
    } else if (player.heroId === "batman") {
      const maxBats = is2x ? 4 : 1;
      if (projectiles.filter((p) => p.type === "batarang").length >= maxBats) return;
      Audio.playSfx("shoot");
      const shots = is2x ? [-52, 26] : [-12];
      shots.forEach(function (vyVal) {
        projectiles.push({
          type: "batarang",
          x: player.x + (player.facing > 0 ? player.w : -10),
          y: player.y + 4,
          w: is2x ? 18 : 14,
          h: is2x ? 13 : 10,
          vx: player.facing * (is2x ? 275 : 225),
          vy: vyVal,
          dir: player.facing,
          age: 0,
          life: is2x ? 1.8 : 1.5,
          returning: false,
          damage: is2x ? 2 : 1,
          enhanced: is2x
        });
      });
    } else if (player.heroId === "wonderwoman") {
      // Allow Wonder Woman to lasso the golden orb at the top of the flagpole!
      if (level.flagpoleX > 0 && mode === "playing") {
        const flagTopX = level.flagpoleX * TILE_SIZE + 8;
        const flagTopY = 3 * TILE_SIZE + 8;
        const distX = flagTopX - (player.x + player.w / 2);
        const maxFlagReach = is2x ? 220 : 175;
        const facingPole = (player.facing > 0 && distX > 4) || (player.facing < 0 && distX < -4);
        if (facingPole && Math.abs(distX) <= maxFlagReach) {
          mode = "lassoFlag";
          player.vx = 0;
          player.vy = 0;
          player.crouching = false;
          lassoFlagAnim = {
            phase: 0, // 0 = throw lasso to finial, 1 = zip up to top of pole
            timer: 0,
            startX: player.x,
            startY: player.y,
            flagTopX: flagTopX,
            flagTopY: flagTopY
          };
          Audio.playSfx("lasso");
          Audio.playSfx("truthSpin");
          spawnBurst(flagTopX, flagTopY, "#fde047", 14);
          return;
        }
      }
      player.lassoTimer = is2x ? 0.32 : 0.26;
      Audio.playSfx("lasso");
      const baseReach = reelMode ? 84 : 54;
      const reach = is2x ? Math.round(baseReach * 1.75) : baseReach;
      const lx = player.facing > 0 ? player.x + player.w : player.x - reach;
      const ly = player.y + (is2x ? -2 : 3);
      const lh = is2x ? 22 : 12;

      enemies.forEach(function (e) {
        if (e.state === "dead" || e.state === "flat" || e.state === "lassoed" || e.state === "dizzy") return;
        if (aabb(lx, ly, reach, lh, e.x, e.y, e.w, e.h)) {
          lassoEnemy(e);
        }
      });
      if (boss && !boss.falling && aabb(lx, ly, reach, lh, boss.x, boss.y, boss.w, boss.h)) {
        damageBoss(is2x ? 2 : 1);
        boss.secret = nextSecret("boss");
        boss.secretTimer = 2.0;
        Audio.playSfx("truthSpin");
      }

      const x0 = Math.floor(lx / TILE_SIZE);
      const x1 = Math.floor((lx + reach) / TILE_SIZE);
      const y0 = Math.floor(ly / TILE_SIZE);
      const y1 = Math.floor((ly + lh) / TILE_SIZE);
      for (let ty = y0; ty <= y1; ty++) {
        for (let tx = x0; tx <= x1; tx++) {
          const tile = getTile(tx, ty);
          if (tile === T.COIN) {
            setTile(tx, ty, T.EMPTY);
            addCoin(tx * TILE_SIZE + 8, ty * TILE_SIZE);
          } else if (tile === T.Q_COIN || tile === T.Q_POWER || tile === T.Q_FLOWER || tile === T.Q_STAR) {
            bumpBlock(tx, ty, false);
          } else if ((reelMode || is2x) && (tile === T.BRICK || tile === T.BRICK_MULTI)) {
            setTile(tx, ty, T.EMPTY);
            spawnBrickDebris(tx, ty);
            addScore(50);
            Audio.playSfx("breakBrick");
          }
        }
      }
      powerups.forEach(function (p) {
        if (aabb(lx, ly, reach, lh, p.x, p.y, p.w, p.h)) {
          p.x = player.x;
          p.y = player.y;
        }
      });
    } else if (player.heroId === "flash") {
      player.dashTimer = is2x ? 0.48 : 0.24;
      player.dashDir = player.facing;
      player.vy = Math.min(player.vy, 0);
      Audio.playSfx("dash");
      spawnBurst(player.x + player.w / 2, player.y + player.h / 2, "#fde047", is2x ? 20 : 12);
    } else if (player.heroId === "greenlantern") {
      if (
        reelMode &&
        level.castleDoorX > 0 &&
        !pulledCastle &&
        !castleSmashed &&
        player.x >= (level.flagpoleX - 34) * TILE_SIZE &&
        player.x < (level.flagpoleX - 2) * TILE_SIZE
      ) {
        startCastlePull();
        return;
      }
      if (!player.onGround && !glConstruct) {
        const bw = is2x ? 88 : 44;
        glConstruct = {
          x: player.x + player.w / 2 - bw / 2,
          y: player.y + player.h + 1,
          w: bw,
          h: 6,
          life: is2x ? 7.0 : 3.5
        };
        player.vy = Math.min(player.vy, -38);
        Audio.playSfx("construct");
        spawnBurst(glConstruct.x + bw / 2, glConstruct.y + 3, "#4ade80", is2x ? 18 : 12);
      } else {
        Audio.playSfx("shoot");
        const ow = is2x ? 20 : 12;
        const oh = is2x ? 12 : 7;
        projectiles.push({
          type: "ring",
          x: player.facing > 0 ? player.x + player.w : player.x - ow,
          y: player.y + (is2x ? 3 : 5),
          w: ow,
          h: oh,
          vx: player.facing * (is2x ? 320 : 245),
          vy: 0,
          life: is2x ? 1.25 : 0.95,
          damage: is2x ? 2 : 1,
          enhanced: is2x
        });
      }
    }
  }

  function rumble(durationMs, weak, strong) {
    const getPads = navigator.getGamepads || navigator.webkitGetGamepads;
    if (!getPads) return;
    try {
      const pads = getPads.call(navigator) || [];
      for (let i = 0; i < pads.length; i++) {
        const gp = pads[i];
        if (gp && gp.vibrationActuator && gp.vibrationActuator.playEffect) {
          gp.vibrationActuator.playEffect("dual-rumble", {
            startDelay: 0,
            duration: durationMs || 90,
            weakMagnitude: weak !== undefined ? weak : 0.35,
            strongMagnitude: strong !== undefined ? strong : 0.35
          });
        }
      }
    } catch (err) {
      // Ignore unsupported vibration API errors
    }
  }

  function pollGamepad() {
    const getPads = navigator.getGamepads || navigator.webkitGetGamepads;
    gpPrev = {
      left: gpState.left,
      right: gpState.right,
      jump: gpState.jump,
      action: gpState.action,
      nextHero: gpState.nextHero,
      prevHero: gpState.prevHero,
      reel: gpState.reel,
      start: gpState.start
    };
    const next = { left: false, right: false, up: false, down: false, jump: false, action: false, nextHero: false, prevHero: false, reel: false, start: false };
    let anyPressed = false;
    if (getPads) {
      const pads = getPads.call(navigator) || [];
      for (let i = 0; i < pads.length; i++) {
        const gp = pads[i];
        if (!gp) continue;
        const ax = gp.axes && gp.axes.length > 0 ? gp.axes[0] : 0;
        const ay = gp.axes && gp.axes.length > 1 ? gp.axes[1] : 0;
        if (ax < -0.32 || (gp.buttons[14] && gp.buttons[14].pressed)) next.left = true;
        if (ax > 0.32 || (gp.buttons[15] && gp.buttons[15].pressed)) next.right = true;
        if (ay < -0.45 || (gp.buttons[12] && gp.buttons[12].pressed)) next.up = true;
        if (ay > 0.45 || (gp.buttons[13] && gp.buttons[13].pressed)) next.down = true;
        // Fallback hat-switch axis (some generic Bluetooth pads map D-pad to axes[9])
        if (gp.axes && gp.axes.length > 9 && gp.axes[9] >= -1 && gp.axes[9] <= 1.05) {
          const hat = gp.axes[9];
          if (hat < -0.7 || hat > 0.7) next.up = true;
          if (hat > -0.8 && hat < -0.1) next.right = true;
          if (hat > -0.2 && hat < 0.45) next.down = true;
          if (hat > 0.35 && hat < 0.9) next.left = true;
        }
        if (gp.buttons[0] && gp.buttons[0].pressed) next.jump = true;
        if (
          (gp.buttons[1] && gp.buttons[1].pressed) ||
          (gp.buttons[2] && gp.buttons[2].pressed) ||
          (gp.buttons[7] && gp.buttons[7].pressed)
        ) next.action = true;
        if ((gp.buttons[5] && gp.buttons[5].pressed) || (gp.buttons[3] && gp.buttons[3].pressed)) next.nextHero = true;
        if (gp.buttons[4] && gp.buttons[4].pressed) next.prevHero = true;
        if ((gp.buttons[8] && gp.buttons[8].pressed) || (gp.buttons[6] && gp.buttons[6].pressed)) next.reel = true;
        if (gp.buttons[9] && gp.buttons[9].pressed) next.start = true;
        if (gp.buttons) {
          for (let b = 0; b < gp.buttons.length; b++) {
            if (gp.buttons[b] && gp.buttons[b].pressed) { anyPressed = true; break; }
          }
        }
      }
    }
    gpState = next;
    if (anyPressed) Audio.unlock();

    const startPressed = gpState.start && !gpPrev.start;
    const jumpEdge = gpState.jump && !gpPrev.jump;
    const actionEdge = gpState.action && !gpPrev.action;
    const nextHeroEdge = gpState.nextHero && !gpPrev.nextHero;
    const prevHeroEdge = gpState.prevHero && !gpPrev.prevHero;
    const reelEdge = gpState.reel && !gpPrev.reel;
    const leftEdge = gpState.left && !gpPrev.left;
    const rightEdge = gpState.right && !gpPrev.right;

    if (reelEdge) {
      toggleReelMode();
    }

    if (mode === "title") {
      if (leftEdge) cycleHero(-1);
      else if (rightEdge) cycleHero(1);
      else if (nextHeroEdge) cycleHero(1);
      else if (prevHeroEdge) cycleHero(-1);
      else if (startPressed || jumpEdge) startNewGame();
      return;
    }

    if (mode === "clear") {
      if (startPressed || jumpEdge) {
        if (level && level.nextLevel) {
          hitCheckpoint = false;
          loadLevel(level.nextLevel, { keepPower: true, keepTime: false });
        } else {
          startNewGame();
        }
      }
      return;
    }

    if (mode === "gameover") {
      if (startPressed || jumpEdge) startNewGame();
      return;
    }

    if (startPressed) {
      if (mode === "playing") {
        mode = "paused";
        setOverlay("pause");
        updateHud();
      } else if (mode === "paused") {
        mode = "playing";
        setOverlay(null);
      }
      return;
    }

    if (mode === "paused" && actionEdge) {
      mode = "playing";
      setOverlay(null);
      return;
    }

    if (mode === "playing" || mode === "paused") {
      if (nextHeroEdge) cycleHero(1);
      else if (prevHeroEdge) cycleHero(-1);
    }
  }

  function getInput() {
    const left = !!(keys.ArrowLeft || touch.left || gpState.left);
    const right = !!(keys.ArrowRight || touch.right || gpState.right);
    const down = !!(keys.ArrowDown || touch.down || gpState.down);
    const up = !!(keys.ArrowUp || gpState.up);
    const jump = !!(keys.Space || keys.ArrowUp || keys.KeyA || keys.KeyZ || touch.jump || gpState.jump);
    const action = !!(keys.ShiftLeft || keys.ShiftRight || keys.KeyX || keys.KeyB || keys.KeyC || touch.action || gpState.action);
    const jumpPressed = (jump && !prevJump) || touchJumpQueued;
    const actionPressed = (action && !prevAction) || touchActionQueued;
    touchJumpQueued = false;
    touchActionQueued = false;
    return {
      left: left,
      right: right,
      up: up,
      down: down,
      jump: jump || jumpPressed,
      jumpPressed: jumpPressed,
      action: action || actionPressed,
      actionPressed: actionPressed
    };
  }

  function moveEntityX(ent, dt) {
    ent.x += ent.vx * dt;
    if (ent === player && ent.x < cameraX) {
      ent.x = cameraX;
      if (ent.vx < 0) ent.vx = 0;
    }
    const maxX = level.width * TILE_SIZE - ent.w;
    if (ent.x > maxX) {
      ent.x = maxX;
      if (ent.vx > 0) ent.vx = 0;
    }

    const y0 = Math.floor((ent.y + 1) / TILE_SIZE);
    const y1 = Math.floor((ent.y + ent.h - 1) / TILE_SIZE);

    if (ent.vx > 0) {
      const tx = Math.floor((ent.x + ent.w) / TILE_SIZE);
      for (let ty = y0; ty <= y1; ty++) {
        const tile = getTile(tx, ty);
        if (Levels.isSolidTile(tile)) {
          // Reel Parody Mode: Superman bulldozes straight through bricks & stairs!
          if (
            ent === player &&
            reelMode &&
            player.heroId === "superman" &&
            (player.flying || Math.abs(player.vx) > 115) &&
            (tile === T.BRICK || tile === T.BRICK_MULTI || tile === T.STAIR)
          ) {
            setTile(tx, ty, T.EMPTY);
            spawnBrickDebris(tx, ty);
            addScore(50, tx * TILE_SIZE + 8, ty * TILE_SIZE);
            Audio.playSfx("breakBrick");
            screenShake = 0.08;
            continue;
          }
          // Reel Parody Mode: Flash auto-steps smoothly up 1-tile stairs!
          if (
            ent === player &&
            reelMode &&
            player.heroId === "flash" &&
            tile === T.STAIR &&
            !Levels.isSolidTile(getTile(tx, ty - 1)) &&
            ent.y + ent.h - ty * TILE_SIZE <= TILE_SIZE + 3
          ) {
            ent.y = ty * TILE_SIZE - ent.h;
            continue;
          }
          ent.x = tx * TILE_SIZE - ent.w;
          ent.vx = 0;
          return true;
        }
      }
    } else if (ent.vx < 0) {
      const tx = Math.floor(ent.x / TILE_SIZE);
      for (let ty = y0; ty <= y1; ty++) {
        const tile = getTile(tx, ty);
        if (Levels.isSolidTile(tile)) {
          if (
            ent === player &&
            reelMode &&
            player.heroId === "superman" &&
            (player.flying || Math.abs(player.vx) > 115) &&
            (tile === T.BRICK || tile === T.BRICK_MULTI || tile === T.STAIR)
          ) {
            setTile(tx, ty, T.EMPTY);
            spawnBrickDebris(tx, ty);
            addScore(50, tx * TILE_SIZE + 8, ty * TILE_SIZE);
            Audio.playSfx("breakBrick");
            screenShake = 0.08;
            continue;
          }
          ent.x = (tx + 1) * TILE_SIZE;
          ent.vx = 0;
          return true;
        }
      }
    }
    return false;
  }

  function movePlayerY(dt) {
    const prevBottom = player.y + player.h;
    player.y += player.vy * dt;
    player.onGround = false;

    const x0 = Math.floor((player.x + 1) / TILE_SIZE);
    const x1 = Math.floor((player.x + player.w - 1) / TILE_SIZE);

    if (player.vy >= 0) {
      const ty = Math.floor((player.y + player.h) / TILE_SIZE);
      for (let tx = x0; tx <= x1; tx++) {
        if (Levels.isSolidTile(getTile(tx, ty))) {
          player.y = ty * TILE_SIZE - player.h;
          player.vy = 0;
          player.onGround = true;
          return;
        }
      }

      for (let i = 0; i < platforms.length; i++) {
        const p = platforms[i];
        if (
          player.x + player.w > p.x + 1 &&
          player.x < p.x + p.w - 1 &&
          prevBottom <= p.y + 4 &&
          player.y + player.h >= p.y
        ) {
          player.y = p.y - player.h;
          player.vy = 0;
          player.onGround = true;
          return;
        }
      }

      if (
        glConstruct &&
        player.x + player.w > glConstruct.x + 1 &&
        player.x < glConstruct.x + glConstruct.w - 1 &&
        prevBottom <= glConstruct.y + 5 &&
        player.y + player.h >= glConstruct.y
      ) {
        player.y = glConstruct.y - player.h;
        player.vy = 0;
        player.onGround = true;
        return;
      }
    } else if (player.vy < 0) {
      const ty = Math.floor(player.y / TILE_SIZE);
      let bumped = false;
      for (let tx = x0; tx <= x1; tx++) {
        const tile = getTile(tx, ty);
        if (tile === T.INVISIBLE_1UP) {
          player.y = (ty + 1) * TILE_SIZE;
          player.vy = 20;
          bumpBlock(tx, ty, false);
          return;
        }
        if (Levels.isSolidTile(tile)) {
          const blockCenter = tx * TILE_SIZE + 8;
          const playerCenter = player.x + player.w / 2;
          const dist = playerCenter - blockCenter;
          if (!bumped && Math.abs(dist) > 10 && x0 !== x1) {
            player.x += dist > 0 ? 3 : -3;
            continue;
          }
          player.y = (ty + 1) * TILE_SIZE;
          player.vy = 25;
          bumpBlock(tx, ty, false);
          bumped = true;
          return;
        }
      }
    }
  }

  function update(dt) {
    animTime += dt;
    if (screenShake > 0) screenShake = Math.max(0, screenShake - dt);
    if (toastTimer > 0) {
      toastTimer -= dt;
      if (toastTimer <= 0) heroToast.classList.remove("show");
    }

    // Update ambient sunlight motes
    dustMotes.forEach(function (m) {
      m.x += m.vx * dt;
      m.y += m.vy * dt + Math.sin(animTime * 1.4 + m.x * 0.05) * 4 * dt;
      if (m.x < -6) m.x = VIEW_W + 6;
      if (m.y < 0) m.y = VIEW_H - 40;
      if (m.y > VIEW_H - 36) m.y = 4;
    });

    if (impactFlash > 0) impactFlash = Math.max(0, impactFlash - dt * 3.6);
    castleDebris.forEach(function (d) {
      d.life -= dt;
      d.vy += 580 * dt;
      d.x += d.vx * dt;
      d.y += d.vy * dt;
      d.rot += d.vr * dt;
      if (d.y + d.h / 2 >= 208) {
        d.y = 208 - d.h / 2;
        d.vy = -d.vy * 0.38;
        d.vx *= 0.72;
        d.vr *= 0.65;
      }
    });
    castleDebris = castleDebris.filter(function (d) { return d.life > 0; });
    smokePuffs.forEach(function (s) {
      s.life -= dt;
      s.x += s.vx * dt;
      s.y += s.vy * dt;
      s.r += s.grow * dt;
      s.vx *= 0.96;
    });
    smokePuffs = smokePuffs.filter(function (s) { return s.life > 0; });

    if (hitStop > 0) {
      hitStop = Math.max(0, hitStop - dt);
      return;
    }

    pollGamepad();
    const inp = getInput();
    prevJump = inp.jump;
    prevAction = inp.action;

    if (mode === "title" || mode === "paused" || mode === "clear" || mode === "gameover") {
      updateParticles(dt);
      return;
    }

    if (mode === "dying") {
      player.vy += GRAVITY_FALL * 0.85 * dt;
      player.y += player.vy * dt;
      player.deathTimer -= dt;
      if (player.deathTimer <= 0) {
        lives--;
        if (lives <= 0) {
          mode = "gameover";
          saveGameProgress({
            levelId: normalizeLevelId(currentLevelId),
            score: 0,
            coins: 0,
            lives: 3,
            power: 0,
            hitCheckpoint: false
          });
          overScore.textContent = pad(score, 6);
          overWorld.textContent = level.name;
          setOverlay("gameover");
        } else {
          loadLevel(currentLevelId === "1-1-bonus" ? "1-1" : currentLevelId === "1-2-bonus" ? "1-2" : currentLevelId, { keepPower: false, keepTime: false });
        }
      }
      updateHud();
      return;
    }

    if (mode === "batplane" && batplaneRescue) {
      const br = batplaneRescue;
      br.timer += dt;
      if (br.phase === 0) {
        // Batplane flies overhead to Batman and lowers rope
        br.planeX += (br.startX + 6 - br.planeX) * Math.min(1, dt * 6);
        br.ropeLen = Math.min(Math.max(40, br.startY - br.planeY), br.ropeLen + 260 * dt);
        if (br.timer > 0.45) {
          br.phase = 1;
          br.timer = 0;
        }
      } else if (br.phase === 1) {
        // Hoist Batman up and swing forward onto safe ground!
        const p = Math.min(1, br.timer / 0.85);
        const eased = p * p * (3 - 2 * p);
        br.planeX = br.startX + (br.targetX - br.startX) * eased;
        player.x = br.planeX - 2;
        player.y = br.startY + (br.targetY - 22 - br.startY) * eased;
        br.ropeLen = Math.max(22, player.y - br.planeY + 4);
        cameraX += (clamp(player.x - VIEW_W * 0.4, 0, Math.max(0, level.width * TILE_SIZE - VIEW_W)) - cameraX) * Math.min(1, dt * 8);
        if (p >= 1) {
          br.phase = 2;
          br.timer = 0;
          player.x = br.targetX;
          player.y = br.targetY;
          player.vy = -80;
          player.invuln = 1.2;
          spawnDust(player.x + 6, player.y + player.h, 8);
        }
      } else {
        // Release & Batplane zooms away!
        br.planeX += 310 * dt;
        br.ropeLen = Math.max(0, br.ropeLen - 220 * dt);
        if (br.timer > 0.65) {
          batplaneRescue = null;
          mode = "playing";
        }
      }
      updateParticles(dt);
      updatePopups(dt);
      updateHud();
      return;
    }

    if (mode === "castlePull" && pulledCastle) {
      const pc = pulledCastle;
      pc.timer += dt;
      if (pc.phase === 0) {
        // Lift & tilt castle off its base
        const p = Math.min(1, pc.timer / 0.55);
        pc.y = (10 * TILE_SIZE + 8) - p * 34;
        pc.angle = -p * 0.22;
        screenShake = 0.1;
        if (p >= 1) {
          pc.phase = 1;
          pc.timer = 0;
        }
      } else if (pc.phase === 1) {
        // Pull floating castle swiftly right toward Green Lantern!
        const p = Math.min(1, pc.timer / 0.95);
        const eased = p * p * (3 - 2 * p);
        pc.x = pc.startX + (pc.targetX - pc.startX) * eased;
        pc.y = (10 * TILE_SIZE - 26) + Math.sin(p * Math.PI) * -14;
        pc.angle = -0.22 + Math.sin(p * Math.PI * 2) * 0.08;
        if (p >= 1) {
          pc.phase = 2;
          pc.timer = 0;
        }
      } else if (pc.phase === 2) {
        // Slam castle down slightly tilted right in front of him!
        const p = Math.min(1, pc.timer / 0.28);
        pc.y = (10 * TILE_SIZE - 26) + p * 34;
        pc.angle = -0.14;
        if (p >= 1) {
          screenShake = 0.35;
          Audio.playSfx("castleSmash");
          spawnBurst(pc.x, pc.y + 30, "#4ade80", 20);
          spawnDust(pc.x, 13 * TILE_SIZE, 14);
          flagpoleBonus = 5000;
          addScore(5000, pc.x, pc.y - 36, "HOME DELIVERY!");
          Audio.playSfx("stageClear");
          pc.phase = 3;
          pc.timer = 0;
        }
      } else {
        // Fireworks celebration -> Stage Clear
        if (Math.random() < 0.25) {
          fireworks.push({
            x: cameraX + 120 + Math.random() * 200,
            y: 30 + Math.random() * 72,
            color: ["#4ade80", "#fde047", "#38bdf8", "#ffffff"][Math.floor(Math.random() * 4)],
            r: 2,
            maxR: 22 + Math.random() * 18
          });
        }
        if (pc.timer > 1.9) {
          finishStageClear();
        }
      }
      updateFireworks(dt);
      updateParticles(dt);
      updatePopups(dt);
      updateHud();
      return;
    }

    if (mode === "bossClear" && bossClearState) {
      const bc = bossClearState;
      bc.timer += dt;
      bc.collapseTick += dt;
      if (bc.collapseCol >= 131 && bc.collapseTick > 0.05) {
        bc.collapseTick = 0;
        if (getTile(bc.collapseCol, 11) === T.BRIDGE) {
          setTile(bc.collapseCol, 11, T.EMPTY);
          spawnBrickDebris(bc.collapseCol, 11);
          Audio.playSfx("bridgeCollapse");
        }
        bc.collapseCol--;
      }
      if (boss) {
        boss.vy += 420 * dt;
        boss.y += boss.vy * dt;
        if (boss.y > 14 * TILE_SIZE) {
          spawnBurst(boss.x + boss.w / 2, 13 * TILE_SIZE, "#f97316", 10);
        }
      }
      if (Math.random() < 0.25) {
        fireworks.push({
          x: cameraX + 120 + Math.random() * 200,
          y: 35 + Math.random() * 75,
          color: ["#fde047", "#ef4444", "#38bdf8", "#4ade80"][Math.floor(Math.random() * 4)],
          r: 2,
          maxR: 22 + Math.random() * 18
        });
      }
      if (bc.timer > 2.2) {
        Audio.playSfx("stageClear");
        finishStageClear();
      }
      updateParticles(dt);
      updateFireworks(dt);
      updatePopups(dt);
      updateHud();
      return;
    }

    if (mode === "castleSmash" && castleSmashState) {
      const cs = castleSmashState;
      cs.timer += dt;
      shockwaves.forEach(function (sw) { sw.r += 210 * dt; });
      shockwaves = shockwaves.filter(function (sw) { return sw.r < sw.maxR; });

      if (cs.phase === 0) {
        // Brief explosive punch moment
        if (cs.timer >= 0.16) {
          cs.phase = 1;
          cs.timer = 0;
          cs.step = 0;
        }
      } else if (cs.phase === 1) {
        // Progressive staggered collapse from center breach outward + dome!
        if (cs.step === 0 && cs.timer >= 0) {
          for (let y = 10; y <= 12; y++) setTile(cs.dx, y, T.EMPTY);
          spawnCastleExplosion(cs.cx, 11 * TILE_SIZE, 16, false);
          Audio.playSfx("bridgeCollapse");
          screenShake = Math.max(screenShake, 0.52);
          cs.step = 1;
        } else if (cs.step === 1 && cs.timer >= 0.16) {
          for (let y = 9; y <= 12; y++) {
            setTile(cs.dx - 1, y, T.EMPTY);
            setTile(cs.dx + 1, y, T.EMPTY);
          }
          spawnCastleExplosion(cs.cx, 10 * TILE_SIZE, 18, false);
          Audio.playSfx("bridgeCollapse");
          screenShake = Math.max(screenShake, 0.48);
          cs.step = 2;
        } else if (cs.step === 2 && cs.timer >= 0.34) {
          for (let y = 8; y <= 12; y++) {
            setTile(cs.dx - 2, y, T.EMPTY);
            setTile(cs.dx + 2, y, T.EMPTY);
          }
          castleSmashed = true;
          spawnCastleExplosion(cs.cx, 8.5 * TILE_SIZE, 24, true);
          Audio.playSfx("castleSmash");
          screenShake = 0.6;
          impactFlash = 0.45;
          cs.step = 3;
        } else if (cs.step === 3 && cs.timer >= 0.62) {
          cs.phase = 2;
          cs.timer = 0;
          player.x = cs.cx - player.w / 2;
          player.y = 12 * TILE_SIZE - player.h;
          flagpoleBonus = 5000;
          addScore(5000, cs.cx, 130, "CASTLE SMASHED!");
          showToast("CASTLE SMASHED!");
          Audio.playSfx("stageClear");
        }
      } else {
        // Heroic landing in smoking ruins + fireworks
        if (Math.random() < 0.28) {
          fireworks.push({
            x: cameraX + 140 + Math.random() * 190,
            y: 32 + Math.random() * 68,
            color: ["#fde047", "#ef4444", "#38bdf8", "#4ade80"][Math.floor(Math.random() * 4)],
            r: 2,
            maxR: 22 + Math.random() * 18
          });
        }
        if (cs.timer >= 2.0) {
          castleSmashState = null;
          finishStageClear();
        }
      }
      updateFireworks(dt);
      updateParticles(dt);
      updatePopups(dt);
      updateHud();
      return;
    }

    if (mode === "lassoFlag" && lassoFlagAnim) {
      const lf = lassoFlagAnim;
      lf.timer += dt;
      if (lf.phase === 0) {
        if (lf.timer >= 0.22) {
          lf.phase = 1;
          lf.timer = 0;
          spawnBurst(lf.flagTopX, lf.flagTopY, "#fef08a", 16);
        }
      } else {
        const p = Math.min(1, lf.timer / 0.42);
        const eased = p * p * (3 - 2 * p);
        const targetX = lf.flagTopX - player.w / 2 - 2;
        const targetY = 3 * TILE_SIZE + 4;
        player.x = lf.startX + (targetX - lf.startX) * eased;
        player.y = lf.startY + (targetY - lf.startY) * eased;
        if (Math.random() < 0.65) {
          particles.push({
            x: player.x + player.w / 2,
            y: player.y + player.h / 2,
            vx: (Math.random() - 0.5) * 35,
            vy: (Math.random() - 0.5) * 35,
            size: 2.4,
            color: "#fde047",
            life: 0.28,
            maxLife: 0.28,
            gravity: 0,
            glow: true
          });
        }
        const targetCam = clamp(player.x - VIEW_W * 0.45, 0, Math.max(0, level.width * TILE_SIZE - VIEW_W));
        cameraX += (targetCam - cameraX) * Math.min(1, dt * 8);
        if (p >= 1) {
          lassoFlagAnim = null;
          mode = "flagpole";
          player.x = targetX;
          player.y = targetY;
          player.vx = 0;
          player.vy = 0;
          flagpoleTimer = 0;
          flagpoleBonus = 5000;
          addScore(5000, lf.flagTopX, lf.flagTopY, "LASSO GRAB!");
          showToast("TOP OF THE POLE!");
          Audio.playSfx("flagpole");
        }
      }
      updateParticles(dt);
      updatePopups(dt);
      updateHud();
      return;
    }

    if (mode === "pipe") {
      pipeAnim.timer -= dt;
      player.y += pipeAnim.dir * 38 * dt;
      if (pipeAnim.dir < 0) {
        if (player.y <= pipeAnim.targetY || pipeAnim.timer <= 0) {
          player.y = pipeAnim.targetY;
          player.vy = 0;
          player.onGround = true;
          pipeAnim = null;
          mode = "playing";
        }
      } else if (pipeAnim.timer <= 0) {
        const w = pipeAnim.warp;
        loadLevel(w.target, {
          spawnX: w.spawnX,
          spawnY: w.spawnY,
          emerge: !!w.emerge,
          keepPower: true,
          keepTime: true
        });
      }
      return;
    }

    if (mode === "flagpole") {
      flagpoleTimer += dt;
      const bottomY = 12 * TILE_SIZE - player.h;
      if (!castleMarchDone) {
        if (player.y < bottomY) {
          player.y = Math.min(bottomY, player.y + 135 * dt);
          flagY = Math.min(11 * TILE_SIZE - 4, flagY + 125 * dt);
        } else if (flagpoleTimer > 0.7) {
          const targetX = level.castleDoorX * TILE_SIZE;
          player.facing = 1;
          player.x += 62 * dt;
          player.runFrame += dt * 10;
          if (player.x >= targetX) {
            player.x = targetX;
            castleMarchDone = true;
            flagpoleTimer = 0;
            Audio.playSfx("stageClear");
          }
        }
      } else {
        if (timeLeft > 0) {
          const take = Math.min(timeLeft, dt * 160);
          timeLeft -= take;
          score += Math.round(take * 50);
          if (Math.random() < 0.22) {
            fireworks.push({
              x: cameraX + 160 + Math.random() * 170,
              y: 30 + Math.random() * 72,
              color: ["#fde047", "#ef4444", "#38bdf8", "#4ade80"][Math.floor(Math.random() * 4)],
              r: 2,
              maxR: 22 + Math.random() * 18
            });
          }
        } else if (flagpoleTimer > 1.8) {
          finishStageClear();
        }
      }
      updateFireworks(dt);
      updatePopups(dt);
      updateHud();
      return;
    }

    // Active gameplay timer
    timeLeft = Math.max(0, timeLeft - dt);
    if (timeLeft <= 0) {
      killPlayer();
      return;
    }

    if (level.checkpointX && player.x >= level.checkpointX * TILE_SIZE) {
      if (!hitCheckpoint) {
        hitCheckpoint = true;
        saveGameProgress();
      }
    }

    platforms.forEach(function (p) {
      const prevX = p.x;
      if (p.vx) {
        p.x += p.vx * dt;
        if (p.x < p.minX) { p.x = p.minX; p.vx = Math.abs(p.vx); }
        if (p.x > p.maxX) { p.x = p.maxX; p.vx = -Math.abs(p.vx); }
        // Carry player horizontally when standing on platform
        if (
          player.onGround &&
          player.x + player.w > prevX + 1 &&
          player.x < prevX + p.w - 1 &&
          Math.abs(player.y + player.h - p.y) < 3
        ) {
          player.x += p.x - prevX;
        }
      }
      if (p.vy) {
        p.y += p.vy * dt;
        if (p.y < p.minY) { p.y = p.minY; p.vy = Math.abs(p.vy); }
        if (p.y > p.maxY) { p.y = p.maxY; p.vy = -Math.abs(p.vy); }
      }
    });

    // Rotating Firebars (World 1-4)
    firebars.forEach(function (fb) {
      fb.angle += fb.speed * dt;
      for (let i = 1; i <= fb.len; i++) {
        const fx = fb.x + Math.cos(fb.angle) * (i * 8);
        const fy = fb.y + Math.sin(fb.angle) * (i * 8);
        if (aabb(player.x + 2, player.y + 2, player.w - 4, player.h - 4, fx - 3, fy - 3, 6, 6)) {
          damagePlayer();
        }
      }
    });

    // Darkseid Boss AI (World 1-4)
    if (boss && !boss.falling) {
      if (boss.hitFlash > 0) boss.hitFlash = Math.max(0, boss.hitFlash - dt);
      if (boss.secretTimer > 0) boss.secretTimer = Math.max(0, boss.secretTimer - dt);
      if (boss.x > cameraX - 40 && boss.x < cameraX + VIEW_W + 90) {
        boss.x += boss.vx * dt;
        if (boss.x < boss.minX) { boss.x = boss.minX; boss.vx = Math.abs(boss.vx); }
        if (boss.x + boss.w > boss.maxX + TILE_SIZE) { boss.x = boss.maxX + TILE_SIZE - boss.w; boss.vx = -Math.abs(boss.vx); }
        boss.facing = player.x < boss.x ? -1 : 1;

        // Boss vertical hop on bridge
        const groundY = 11 * TILE_SIZE - boss.h;
        boss.jumpTimer -= dt;
        if (boss.jumpTimer <= 0 && boss.y >= groundY - 1) {
          boss.vy = -195;
          boss.jumpTimer = 2.4 + Math.random() * 1.4;
        }
        boss.vy += 620 * dt;
        boss.y += boss.vy * dt;
        if (boss.y > groundY) { boss.y = groundY; boss.vy = 0; }

        // Omega Fireball attack
        boss.fireTimer -= dt;
        if (boss.fireTimer <= 0) {
          boss.fireTimer = 1.9 + Math.random() * 1.1;
          Audio.playSfx("laser");
          projectiles.push({
            type: "omegaFire",
            x: boss.x - 8,
            y: boss.y + 10,
            w: 10,
            h: 8,
            vx: (player.x < boss.x ? -1 : 1) * 145,
            vy: 0,
            life: 2.6,
            fromEnemy: true
          });
        }

        if (aabb(player.x + 2, player.y + 2, player.w - 4, player.h - 2, boss.x + 2, boss.y + 2, boss.w - 4, boss.h - 2)) {
          if (player.starTimer > 0 || player.dashTimer > 0) {
            damageBoss(player.power >= 2 ? 2 : 1);
          } else {
            damagePlayer();
          }
        }
      }
    }

    if (glConstruct) {
      glConstruct.life -= dt;
      if (glConstruct.life <= 0) glConstruct = null;
    }

    if (player.invuln > 0) player.invuln = Math.max(0, player.invuln - dt);
    if (player.starTimer > 0) {
      player.starTimer = Math.max(0, player.starTimer - dt);
      if (player.starTimer <= 0) Audio.startMusic(level.music || "overworld");
    }
    if (player.specialCd > 0) player.specialCd = Math.max(0, player.specialCd - dt);
    if (player.lassoTimer > 0) player.lassoTimer = Math.max(0, player.lassoTimer - dt);
    if (player.heatTimer > 0) player.heatTimer = Math.max(0, player.heatTimer - dt);

    // Smooth squash & stretch recovery
    player.scaleX += (1 - player.scaleX) * Math.min(1, dt * 16);
    player.scaleY += (1 - player.scaleY) * Math.min(1, dt * 16);

    const hero = HEROES[player.heroId];

    if (inp.actionPressed) {
      triggerHeroSpecial();
    }

    // Ducking / Crouching (locks feet to floor, checks headroom before standing)
    const wantCrouch = player.onGround && inp.down && !player.flying && player.dashTimer <= 0;
    setCrouch(wantCrouch);

    if (player.dashTimer > 0) {
      const is2x = player.power >= 2;
      player.dashTimer -= dt;
      player.vx = player.dashDir * (is2x ? 410 : 305);
      player.vy = 0;
      afterimages.push({ x: player.x, y: player.y, facing: player.facing, life: 0.24, color: "#fde047", heroId: player.heroId });
      enemies.forEach(function (e) {
        if (e.state === "dead") return;
        if (aabb(player.x, player.y, player.w, player.h, e.x, e.y, e.w, e.h)) {
          defeatEnemy(e, player.dashDir * 125);
        }
      });
      if (boss && !boss.falling && aabb(player.x, player.y, player.w, player.h, boss.x, boss.y, boss.w, boss.h)) {
        damageBoss(is2x ? 2 : 1);
      }
    } else if (player.flying && reelMode && player.heroId === "superman") {
      // Reel Parody Mode: Free 360° Superman Flight with finite flight timer! (2× with Flower!)
      player.hasFlown = true;
      const is2x = player.power >= 2;
      const maxFlightSec = is2x ? SUPERMAN_FLIGHT_SECONDS * 2 : SUPERMAN_FLIGHT_SECONDS;
      player.glideEnergy = Math.max(0, player.glideEnergy - dt / maxFlightSec);
      if (player.glideEnergy <= 0) {
        player.flying = false;
        player.hasFlown = false;
        player.flightCooldown = SUPERMAN_RECHARGE_SECONDS;
        player.vy = 25;
        spawnDust(player.x + player.w / 2, player.y + player.h, 6);
        showToast("FLIGHT RECHARGING (4s)!");
      } else {
        const fSpdX = is2x ? (inp.action ? 280 : 215) : (inp.action ? 215 : 165);
        const fSpdY = is2x ? (inp.action ? 210 : 160) : (inp.action ? 155 : 120);
        if (inp.left && !inp.right) { player.vx = -fSpdX; player.facing = -1; }
        else if (inp.right && !inp.left) { player.vx = fSpdX; player.facing = 1; }
        else player.vx *= 0.86;
        if ((inp.jump || inp.up) && !inp.down) player.vy = -fSpdY;
        else if (inp.down && !(inp.jump || inp.up)) player.vy = fSpdY;
        else player.vy = Math.sin(animTime * 6) * 8;
        // Keep inside sky ceiling
        if (player.y < 6) { player.y = 6; if (player.vy < 0) player.vy = 0; }
        if (Math.abs(player.vx) > 130 && Math.random() < 0.35) {
          afterimages.push({ x: player.x, y: player.y, facing: player.facing, life: 0.14, color: "#60a5fa", heroId: "superman" });
        }
        enemies.forEach(function (e) {
          if (e.state === "dead") return;
          if (aabb(player.x, player.y, player.w, player.h, e.x, e.y, e.w, e.h)) {
            defeatEnemy(e, player.facing * 120);
          }
        });
      }
    } else {
      const flashBoost = (reelMode && player.heroId === "flash" ? 1.24 : 1.0) * (player.heroId === "flash" && player.power >= 2 ? 1.2 : 1.0);
      const maxSpd = (inp.action ? BASE_RUN_SPEED : BASE_WALK_SPEED) * hero.runMult * flashBoost;
      const accel = player.onGround ? 620 * flashBoost : 420;
      const decel = player.onGround ? (player.crouching ? 440 : 560) : 120;

      if (!player.crouching && inp.left && !inp.right) {
        if (player.vx > 0 && player.onGround) player.vx -= accel * 1.65 * dt;
        else player.vx -= accel * dt;
        player.facing = -1;
      } else if (!player.crouching && inp.right && !inp.left) {
        if (player.vx < 0 && player.onGround) player.vx += accel * 1.65 * dt;
        else player.vx += accel * dt;
        player.facing = 1;
      } else {
        if (player.vx > 0) player.vx = Math.max(0, player.vx - decel * dt);
        if (player.vx < 0) player.vx = Math.min(0, player.vx + decel * dt);
      }
      player.vx = clamp(player.vx, -maxSpd, maxSpd);

      if (player.heroId === "flash" && Math.abs(player.vx) > 125 && Math.random() < (reelMode ? 0.65 : 0.45)) {
        afterimages.push({ x: player.x, y: player.y, facing: player.facing, life: 0.16, color: reelMode && Math.random() < 0.5 ? "#fde047" : "#ef4444", heroId: "flash" });
      }
      // Reel Parody Mode: Hyper-speed Flash bowls right through enemies!
      if (reelMode && player.heroId === "flash" && Math.abs(player.vx) > 170) {
        enemies.forEach(function (e) {
          if (e.state === "dead") return;
          if (aabb(player.x, player.y, player.w, player.h, e.x, e.y, e.w, e.h)) {
            defeatEnemy(e, player.vx > 0 ? 120 : -120);
          }
        });
      }
    }

    if (player.flightCooldown > 0) {
      player.flightCooldown = Math.max(0, player.flightCooldown - dt);
      player.glideEnergy = 1 - player.flightCooldown / SUPERMAN_RECHARGE_SECONDS;
      if (player.flightCooldown <= 0) {
        player.glideEnergy = 1.0;
        spawnBurst(player.x + player.w / 2, player.y + player.h / 2, "#38bdf8", 8);
        addScore(0, player.x + player.w / 2, player.y - 8, "FLIGHT READY!");
      }
    }

    if (player.onGround) {
      player.coyote = 0.095;
      player.doubleJumpUsed = false;
      // Landing after using flight enforces the mandatory 4-second recharge wait!
      if (player.hasFlown && player.heroId === "superman" && player.flightCooldown <= 0) {
        player.hasFlown = false;
        player.glideEnergy = 0;
        player.flightCooldown = SUPERMAN_RECHARGE_SECONDS;
        showToast("FLIGHT RECHARGING (4s)!");
      }
      player.gliding = false;
      player.flying = false;
    } else {
      player.coyote = Math.max(0, player.coyote - dt);
    }
    if (inp.jumpPressed) player.jumpBuf = 0.12;
    else player.jumpBuf = Math.max(0, player.jumpBuf - dt);

    // Jump execution with speed-scaled bonus
    if (player.jumpBuf > 0 && player.coyote > 0) {
      const speedRatio = Math.min(1, Math.abs(player.vx) / (BASE_RUN_SPEED * hero.runMult));
      player.vy = (BASE_JUMP_VEL + RUN_JUMP_BONUS * speedRatio) * hero.jumpMult;
      player.onGround = false;
      player.coyote = 0;
      player.jumpBuf = 0;
      player.scaleX = 0.85;
      player.scaleY = 1.18;
      spawnDust(player.x + player.w / 2, player.y + player.h, 5);
      Audio.playSfx(player.power > 0 ? "superJump" : "jump");
    } else if (inp.jumpPressed && !player.onGround && reelMode && player.heroId === "superman" && !player.flying && player.flightCooldown <= 0 && player.glideEnergy > 0.08) {
      // Reel Parody Mode: Superman Free Flight activation (requires flight energy)!
      player.flying = true;
      player.vy = -80;
      Audio.playSfx("dash");
      spawnBurst(player.x + player.w / 2, player.y + player.h / 2, "#60a5fa", 10);
      showToast("UP, UP & AWAY!");
    } else if (inp.jumpPressed && !player.onGround && hero.doubleJump && !player.doubleJumpUsed) {
      player.vy = BASE_JUMP_VEL * 0.9;
      player.doubleJumpUsed = true;
      player.scaleX = 0.86;
      player.scaleY = 1.16;
      Audio.playSfx("doubleJump");
      spawnBurst(player.x + player.w / 2, player.y + player.h, "#facc15", 8);
    }

    // Superman Cape Glide (Classic mode or before pressing Jump again)
    player.gliding = false;
    if (hero.glide && !player.flying && !player.onGround && inp.jump && player.vy > 0 && player.flightCooldown <= 0 && player.glideEnergy > 0.08) {
      if (reelMode) {
        player.flying = true;
      } else {
        player.gliding = true;
        player.glideEnergy = Math.max(0, player.glideEnergy - dt * (player.power >= 2 ? 0.32 : 0.65));
        if (player.glideEnergy <= 0) {
          player.gliding = false;
          player.flightCooldown = SUPERMAN_RECHARGE_SECONDS;
          showToast("FLIGHT RECHARGING (4s)!");
        }
        player.vy = Math.min(player.vy, 48);
      }
    }

    // Variable-arc gravity
    if (player.dashTimer <= 0 && !player.gliding && !player.flying) {
      let g = GRAVITY_FALL;
      if (player.vy < 0) {
        g = inp.jump ? GRAVITY_RISE_HOLD : GRAVITY_RISE_RELEASE;
      }
      player.vy = Math.min(MAX_FALL, player.vy + g * dt);
    }

    player.wasOnGround = player.onGround;
    const prevVy = player.vy;
    moveEntityX(player, dt);
    movePlayerY(dt);

    // Landing squash, dust & Wonder Woman Shockwave
    if (!player.wasOnGround && player.onGround) {
      player.flying = false;
      player.scaleX = 1.22;
      player.scaleY = 0.8;
      spawnDust(player.x + player.w / 2, player.y + player.h, 6);
      if (reelMode && player.heroId === "wonderwoman" && prevVy > 220) {
        const is2x = player.power >= 2;
        shockwaves.push({ x: player.x + player.w / 2, y: player.y + player.h, r: 6, maxR: is2x ? 96 : 50, color: "#fde047" });
        Audio.playSfx("bump");
        screenShake = 0.14;
        const rad = is2x ? 92 : 46;
        enemies.forEach(function (e) {
          if (e.state === "dead") return;
          if (Math.abs(e.x + e.w / 2 - (player.x + player.w / 2)) < rad && Math.abs(e.y - player.y) < 36) {
            defeatEnemy(e, e.x < player.x ? -95 : 95);
          }
        });
      }
    }

    if (player.onGround && Math.abs(player.vx) > 8) {
      player.runFrame += dt * (Math.abs(player.vx) * 0.08);
    }

    // Collect floating coins, lava hazard & boss bridge axe
    const cx0 = Math.floor(player.x / TILE_SIZE);
    const cx1 = Math.floor((player.x + player.w) / TILE_SIZE);
    const cy0 = Math.floor(player.y / TILE_SIZE);
    const cy1 = Math.floor((player.y + player.h) / TILE_SIZE);
    for (let ty = cy0; ty <= cy1; ty++) {
      for (let tx = cx0; tx <= cx1; tx++) {
        const tile = getTile(tx, ty);
        if (tile === T.COIN) {
          setTile(tx, ty, T.EMPTY);
          spawnBurst(tx * TILE_SIZE + 8, ty * TILE_SIZE + 8, "#fde047", 6);
          addCoin(tx * TILE_SIZE + 8, ty * TILE_SIZE);
        } else if (tile === T.AXE && mode === "playing") {
          setTile(tx, ty, T.EMPTY);
          triggerBossClear();
          return;
        } else if (tile === T.LAVA && !player.flying) {
          if (reelMode && player.heroId === "batman") {
            triggerBatplaneRescue();
          } else {
            killPlayer();
          }
          return;
        }
      }
    }

    // Warp pipe check (hold Down while centered on an enterable pipe)
    if (inp.down && player.onGround) {
      const w = getStandingWarpPipe();
      if (w) {
        setCrouch(false);
        player.flying = false;
        player.vx = 0;
        player.vy = 0;
        player.x = w.x * TILE_SIZE + TILE_SIZE - player.w / 2;
        mode = "pipe";
        pipeAnim = { warp: w, dir: 1, timer: 0.58 };
        Audio.playSfx("pipe");
        return;
      }
    }

    // Reel Parody Mode: Superman smashes straight through the castle!
    if (
      reelMode &&
      player.heroId === "superman" &&
      level.castleDoorX > 0 &&
      !castleSmashed &&
      player.x >= (level.castleDoorX - 2) * TILE_SIZE
    ) {
      triggerCastleSmash();
      return;
    }

    // Flagpole trigger
    if (level.flagpoleX > 0) {
      const fx = level.flagpoleX * TILE_SIZE + 6;
      if (player.x + player.w >= fx && player.y < 12 * TILE_SIZE) {
        // Superman in Reel Mode flies straight past the flagpole to smash the castle!
        if (reelMode && player.heroId === "superman") {
          // Do not grab the pole — let him smash the castle!
        } else if (reelMode && player.heroId === "batman" && player.y <= 4 * TILE_SIZE) {
          // Batman vaults right over the flagpole!
          flagpoleBonus = 5000;
          addScore(5000, player.x + 8, player.y, "BAT-VAULT!");
          showToast("BAT-VAULT!");
          mode = "flagpole";
          castleMarchDone = true;
          flagpoleTimer = 0;
          player.x = level.castleDoorX * TILE_SIZE;
          player.y = 12 * TILE_SIZE - player.h;
          Audio.playSfx("stageClear");
          return;
        } else {
          mode = "flagpole";
          player.x = fx - player.w / 2 - 2;
          player.vx = 0;
          player.vy = 0;
          flagpoleTimer = 0;
          const ratio = clamp(1 - (player.y - 3 * TILE_SIZE) / (9 * TILE_SIZE), 0, 1);
          flagpoleBonus = ratio > 0.85 ? 5000 : ratio > 0.6 ? 2000 : ratio > 0.35 ? 800 : 400;
          addScore(flagpoleBonus, player.x + 8, player.y);
          Audio.playSfx("flagpole");
          return;
        }
      }
    }

    // Pit check (Batman gets rescued by the Batplane in Reel Mode!)
    if (reelMode && player.heroId === "batman" && player.y > level.height * TILE_SIZE - 8) {
      triggerBatplaneRescue();
      return;
    }

    if (player.y > level.height * TILE_SIZE + 28) {
      killPlayer();
      return;
    }

    // Smooth camera with subtle 64px backtrack allowance
    const targetCam = clamp(player.x - VIEW_W * 0.38, 0, Math.max(0, level.width * TILE_SIZE - VIEW_W));
    if (targetCam > maxCamX) maxCamX = targetCam;
    const minCam = Math.max(0, maxCamX - 64);
    cameraX += (clamp(targetCam, minCam, maxCamX) - cameraX) * Math.min(1, dt * 8);

    updateEnemies(dt);
    updatePowerups(dt);
    updateProjectiles(dt);
    updateParticles(dt);
    updatePopups(dt);
    updateBlockBumps(dt);
    updateAfterimages(dt);
    shockwaves.forEach(function (sw) { sw.r += 165 * dt; });
    shockwaves = shockwaves.filter(function (sw) { return sw.r < sw.maxR; });
    updateHud();
  }

  function updateEnemies(dt) {
    enemies.forEach(function (e) {
      if (e.state === "dead") {
        e.vy += GRAVITY_FALL * 0.65 * dt;
        e.x += e.vx * dt;
        e.y += e.vy * dt;
        e.timer -= dt;
        return;
      }

      if (!e.active && e.x < cameraX + VIEW_W + 48) {
        e.active = true;
      }
      if (!e.active) return;

      e.frame += dt * 6;

      if (e.type === "piranha") {
        const playerOver = Math.abs(player.x + player.w / 2 - (e.x + 6)) < 22;
        const cycle = (Math.sin(animTime * 2.1 + e.phase) + 1) * 0.5;
        const targetOffset = playerOver && e.y >= e.baseY - 2 ? 0 : cycle * 24;
        e.y = e.baseY - targetOffset;
        if (targetOffset > 6 && aabb(player.x + 2, player.y + 2, player.w - 4, player.h - 2, e.x + 1, e.y + 2, e.w - 2, e.h - 2)) {
          if (player.starTimer > 0) defeatEnemy(e, 45);
          else damagePlayer();
        }
        return;
      }

      if (e.state === "flat") {
        e.timer -= dt;
        return;
      }

      if (e.state === "lassoed") {
        e.timer -= dt;
        e.spinAngle = (e.spinAngle || 0) + dt * 26;
        // Pull spinning enemy smoothly toward Wonder Woman
        const targetX = player.x + (e.x >= player.x ? 26 : -26);
        e.x += (targetX - e.x) * Math.min(1, dt * 3.8);
        e.y = (e.lassoBaseY !== undefined ? e.lassoBaseY : e.y) - 6 + Math.sin(animTime * 16) * 3;
        if (e.timer <= 0) {
          e.state = "dizzy";
          e.timer = 1.0;
          e.y = (e.lassoBaseY !== undefined ? e.lassoBaseY : e.y) + 2;
          Audio.playSfx("dizzyFaint");
          addScore(200, e.x + e.w / 2, e.y - 6, "TRUTH!");
          spawnBurst(e.x + e.w / 2, e.y + e.h / 2, "#fde047", 8);
        }
        return;
      }

      if (e.state === "dizzy") {
        e.timer -= dt;
        e.spinAngle = (e.spinAngle || 0) + dt * 6;
        return;
      }

      e.vy = Math.min(MAX_FALL, e.vy + GRAVITY_FALL * 0.75 * dt);
      const oldVx = e.vx;
      const hitWall = moveEntityX(e, dt);
      if (hitWall) {
        e.vx = -oldVx;
        if (e.state === "shell" && Math.abs(e.vx) > 80) Audio.playSfx("bump");
      }

      e.y += e.vy * dt;
      const x0 = Math.floor((e.x + 1) / TILE_SIZE);
      const x1 = Math.floor((e.x + e.w - 1) / TILE_SIZE);
      if (e.vy >= 0) {
        const ty = Math.floor((e.y + e.h) / TILE_SIZE);
        for (let tx = x0; tx <= x1; tx++) {
          if (Levels.isSolidTile(getTile(tx, ty))) {
            e.y = ty * TILE_SIZE - e.h;
            e.vy = 0;
            break;
          }
        }
      }

      if (e.state === "shell" && Math.abs(e.vx) > 80) {
        enemies.forEach(function (other) {
          if (other === e || other.state === "dead" || other.type === "piranha") return;
          if (aabb(e.x, e.y, e.w, e.h, other.x, other.y, other.w, other.h)) {
            defeatEnemy(other, e.vx > 0 ? 75 : -75);
          }
        });
      }

      if (e.y > level.height * TILE_SIZE + 40) {
        e.state = "dead";
        e.timer = 0;
        return;
      }

      if (aabb(player.x + 1, player.y + 1, player.w - 2, player.h - 1, e.x + 1, e.y + 1, e.w - 2, e.h - 2)) {
        if (player.starTimer > 0) {
          defeatEnemy(e, player.x < e.x ? 85 : -85);
          return;
        }
        const stomp = player.vy > 0 && player.y + player.h - player.vy * dt <= e.y + e.h * 0.58;
        if (stomp) {
          player.vy = (keys.Space || keys.ArrowUp || keys.KeyA || keys.KeyZ || touch.jump) ? -325 : -220;
          player.scaleX = 1.24;
          player.scaleY = 0.78;
          hitStop = 0.025;
          Audio.playSfx("stomp");
          spawnDust(e.x + e.w / 2, e.y + 4, 6);
          if (e.state === "lassoed") {
        // Golden Lasso tether pulling spinning enemy toward Wonder Woman
        if (player && player.heroId === "wonderwoman") {
          ctx.save();
          ctx.globalCompositeOperation = "lighter";
          ctx.strokeStyle = "rgba(251,191,36,0.5)";
          ctx.lineWidth = 3.2;
          ctx.beginPath();
          ctx.moveTo(player.x + player.w / 2 - cameraX, player.y + 8);
          ctx.lineTo(dx + e.w / 2, dy + e.h / 2);
          ctx.stroke();
          ctx.strokeStyle = "#fef9c3";
          ctx.lineWidth = 1.2;
          ctx.stroke();
          ctx.restore();
        }
        // Fast horizontal spin visual
        const spinScale = Math.cos(e.spinAngle || 0);
        ctx.translate(dx + e.w / 2, dy + e.h / 2);
        ctx.scale(Math.abs(spinScale) < 0.16 ? (spinScale >= 0 ? 0.16 : -0.16) : spinScale, 1);
        const spr = e.type === "koopa" ? Sprites.tiles.koopa[f] : e.type === "piranha" ? Sprites.tiles.piranha[f] : Sprites.tiles.goomba[f];
        ctx.drawImage(spr, -8, -e.h / 2 - 1, 16, e.type === "goomba" ? 16 : 24);
        ctx.restore();

        // Wrapped golden Lasso rings
        ctx.save();
        ctx.strokeStyle = "#fde047";
        ctx.lineWidth = 1.6;
        ctx.beginPath(); ctx.ellipse(dx + e.w / 2, dy + e.h * 0.42, 9, 2.5, 0.15, 0, Math.PI * 2); ctx.stroke();
        ctx.beginPath(); ctx.ellipse(dx + e.w / 2, dy + e.h * 0.68, 8.5, 2.3, -0.15, 0, Math.PI * 2); ctx.stroke();
        // Orbiting dizzy stars above head
        for (let s = 0; s < 3; s++) {
          const sa = animTime * 9 + (s * Math.PI * 2) / 3;
          ctx.fillStyle = "#fef08a";
          ctx.beginPath();
          ctx.arc(dx + e.w / 2 + Math.cos(sa) * 8, dy - 4 + Math.sin(sa) * 2.5, 1.4, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();
        return;
      }

      if (e.state === "dizzy") {
        ctx.globalAlpha = Math.max(0.15, Math.min(1, e.timer / 0.35));
        ctx.translate(dx + e.w / 2, dy + e.h / 2 + 2);
        ctx.rotate(Math.PI / 2);
        const spr = e.type === "koopa" ? Sprites.tiles.koopa[0] : e.type === "piranha" ? Sprites.tiles.piranha[0] : Sprites.tiles.goomba[0];
        ctx.drawImage(spr, -8, -e.h / 2, 16, e.type === "goomba" ? 16 : 24);
        ctx.restore();

        ctx.save();
        ctx.globalAlpha = Math.max(0.2, Math.min(1, e.timer / 0.35));
        for (let s = 0; s < 3; s++) {
          const sa = animTime * 7 + (s * Math.PI * 2) / 3;
          ctx.fillStyle = "#fef08a";
          ctx.beginPath();
          ctx.arc(dx + e.w / 2 + Math.cos(sa) * 8, dy - 5 + Math.sin(sa) * 2.2, 1.5, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.font = "bold 6.5px system-ui, sans-serif";
        ctx.textAlign = "center";
        ctx.fillStyle = "#fef08a";
        ctx.strokeStyle = "#0b0f1c";
        ctx.lineWidth = 1.6;
        ctx.strokeText("Zzz...", dx + e.w / 2, dy - 10);
        ctx.fillText("Zzz...", dx + e.w / 2, dy - 10);
        ctx.restore();
        return;
      }

      if (e.type === "goomba") {
            e.state = "flat";
            e.timer = 0.45;
            addScore(100, e.x + 7, e.y);
          } else if (e.type === "koopa") {
            if (e.state === "walk") {
              e.state = "shell";
              e.h = 14;
              e.y += 8;
              e.vx = 0;
              addScore(100, e.x + 7, e.y);
            } else {
              e.vx = 0;
              addScore(100, e.x + 7, e.y);
            }
          }
        } else if (e.state === "shell" && Math.abs(e.vx) < 10) {
          e.vx = player.x < e.x ? 195 : -195;
          e.x += e.vx > 0 ? 4 : -4;
          Audio.playSfx("kick");
          addScore(100, e.x + 7, e.y);
        } else {
          damagePlayer();
        }
      }
    });

    enemies = enemies.filter(function (e) {
      return (
        !(e.state === "dead" && e.timer <= 0) &&
        !(e.state === "flat" && e.timer <= 0) &&
        !(e.state === "dizzy" && e.timer <= 0)
      );
    });
  }

  function updatePowerups(dt) {
    powerups.forEach(function (p) {
      if (p.emergeTimer > 0) {
        p.emergeTimer -= dt;
        return;
      }
      if (p.type !== "flower") {
        p.vy = Math.min(MAX_FALL, p.vy + GRAVITY_FALL * 0.65 * dt);
        const oldVx = p.vx;
        if (moveEntityX(p, dt)) p.vx = -oldVx;
        p.y += p.vy * dt;
        const x0 = Math.floor((p.x + 1) / TILE_SIZE);
        const x1 = Math.floor((p.x + p.w - 1) / TILE_SIZE);
        if (p.vy >= 0) {
          const ty = Math.floor((p.y + p.h) / TILE_SIZE);
          for (let tx = x0; tx <= x1; tx++) {
            if (Levels.isSolidTile(getTile(tx, ty))) {
              p.y = ty * TILE_SIZE - p.h;
              p.vy = p.type === "star" ? -255 : 0;
              break;
            }
          }
        }
      }

      if (aabb(player.x, player.y, player.w, player.h, p.x, p.y, p.w, p.h)) {
        p.collected = true;
        if (p.type === "mushroom") growPlayer(1);
        else if (p.type === "flower") growPlayer(2);
        else if (p.type === "star") {
          player.starTimer = 10.5;
          Audio.playSfx("powerup");
          Audio.startMusic("star");
          spawnBurst(p.x + 7, p.y + 7, "#fef08a", 16);
          addScore(1000, p.x, p.y);
          showToast("JUSTICE STAR INVINCIBILITY!");
        } else if (p.type === "oneup") {
          lives++;
          Audio.playSfx("oneUp");
          spawnBurst(p.x + 7, p.y + 7, "#4ade80", 14);
          addScore(0, p.x, p.y, "1UP");
        }
      }
    });
    powerups = powerups.filter(function (p) {
      return !p.collected && p.y < level.height * TILE_SIZE + 40;
    });
  }

  function updateProjectiles(dt) {
    projectiles.forEach(function (pr) {
      pr.life -= dt;
      pr.age = (pr.age || 0) + dt;

      if (pr.type === "batarang") {
        if (!pr.returning && pr.age > 0.36) pr.returning = true;
        if (pr.returning) {
          const dx = player.x + player.w / 2 - pr.x;
          const dy = player.y + player.h / 2 - pr.y;
          const dist = Math.hypot(dx, dy) || 1;
          pr.vx += (dx / dist) * 920 * dt;
          pr.vy += (dy / dist) * 920 * dt;
          const spd = Math.hypot(pr.vx, pr.vy);
          if (spd > 245) { pr.vx = (pr.vx / spd) * 245; pr.vy = (pr.vy / spd) * 245; }
          if (dist < 14) pr.life = 0;
        }
        pr.x += pr.vx * dt;
        pr.y += pr.vy * dt;
        const tx = Math.floor((pr.x + 6) / TILE_SIZE);
        const ty = Math.floor((pr.y + 5) / TILE_SIZE);
        if (getTile(tx, ty) === T.COIN) {
          setTile(tx, ty, T.EMPTY);
          addCoin(tx * TILE_SIZE + 8, ty * TILE_SIZE);
        }
      } else {
        pr.x += pr.vx * dt;
        pr.y += pr.vy * dt;
        const tx = Math.floor((pr.x + pr.w / 2) / TILE_SIZE);
        const ty = Math.floor((pr.y + pr.h / 2) / TILE_SIZE);
        const tile = getTile(tx, ty);
        if (Levels.isSolidTile(tile)) {
          if (reelMode && pr.type === "ring" && isPipeTile(tile)) {
            flattenPipeAt(tx, ty);
            pr.life = 0;
          } else if (reelMode && pr.type === "ring" && (tile === T.BRICK || tile === T.BRICK_MULTI)) {
            setTile(tx, ty, T.EMPTY);
            spawnBrickDebris(tx, ty);
            spawnBurst(pr.x, pr.y, "#4ade80", 8);
            addScore(100);
            Audio.playSfx("breakBrick");
            pr.life = 0;
          } else if (pr.type === "heat" && (pr.strong || reelMode) && (tile === T.BRICK || (reelMode && tile === T.STAIR))) {
            setTile(tx, ty, T.EMPTY);
            spawnBrickDebris(tx, ty);
            Audio.playSfx("breakBrick");
            pr.life = 0;
          } else {
            const heatCol = (player && player.heroId === "superman") ? "#4ade80" : "#ef4444";
            spawnBurst(pr.x, pr.y, pr.type === "heat" ? heatCol : "#4ade80", 7);
            pr.life = 0;
          }
        }
      }

      if (pr.fromEnemy) {
        if (aabb(pr.x, pr.y, pr.w, pr.h, player.x + 1, player.y + 1, player.w - 2, player.h - 2)) {
          damagePlayer();
          pr.life = 0;
        }
      } else {
        enemies.forEach(function (e) {
          if (e.state === "dead") return;
          if (aabb(pr.x, pr.y, pr.w, pr.h, e.x, e.y, e.w, e.h)) {
            defeatEnemy(e, pr.vx >= 0 ? 85 : -85);
            if (pr.type !== "batarang" && pr.type !== "heat" && !pr.enhanced) pr.life = 0;
          }
        });
        if (boss && !boss.falling && aabb(pr.x, pr.y, pr.w, pr.h, boss.x, boss.y, boss.w, boss.h)) {
          damageBoss(pr.damage || 1);
          pr.life = 0;
        }
      }
    });

    projectiles = projectiles.filter(function (pr) {
      return pr.life > 0 && pr.x > cameraX - 80 && pr.x < cameraX + VIEW_W + 80;
    });
  }

  function updateParticles(dt) {
    particles.forEach(function (p) {
      p.life -= dt;
      p.vy += (p.gravity || 300) * dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      if (p.rot !== undefined) p.rot += dt * 10;
    });
    particles = particles.filter(function (p) { return p.life > 0; });
  }

  function updatePopups(dt) {
    popups.forEach(function (p) {
      p.life -= dt;
      p.y += p.vy * dt;
    });
    popups = popups.filter(function (p) { return p.life > 0; });
  }

  function updateBlockBumps(dt) {
    blockBumps.forEach(function (b) { b.offset += 28 * dt; });
    blockBumps = blockBumps.filter(function (b) { return b.offset < 0; });
  }

  function updateAfterimages(dt) {
    afterimages.forEach(function (a) { a.life -= dt; });
    afterimages = afterimages.filter(function (a) { return a.life > 0; });
  }

  function updateFireworks(dt) {
    fireworks.forEach(function (f) { f.r += 54 * dt; });
    fireworks = fireworks.filter(function (f) { return f.r < f.maxR; });
  }

  // =========================================================================
  // AAA HD RENDERING PIPELINE (1152×720 logical 384×240 @ 3×)
  // =========================================================================
  function drawBackground() {
    if (level && level.theme === "castle") {
      // Dark volcanic Apokolips fortress interior
      const sky = ctx.createLinearGradient(0, 0, 0, VIEW_H);
      sky.addColorStop(0, "#12070c");
      sky.addColorStop(0.55, "#260f16");
      sky.addColorStop(1, "#5c1b0e");
      ctx.fillStyle = sky;
      ctx.fillRect(0, 0, VIEW_W, VIEW_H);

      // Vaulted stone arches in background parallax
      const ax = Math.floor(cameraX * 0.35);
      ctx.fillStyle = "rgba(15, 8, 12, 0.55)";
      for (let i = -1; i < 8; i++) {
        const x = i * 74 - (ax % 74);
        ctx.fillRect(x, 32, 16, VIEW_H - 32);
        // Flickering wall torch sconce
        const tx = x + 36;
        const ty = 112;
        ctx.fillStyle = "#451a03";
        ctx.fillRect(tx - 1.5, ty, 3, 10);
        Sprites.drawFireball(ctx, tx, ty - 2, 4.5, animTime + i);
        ctx.fillStyle = "rgba(15, 8, 12, 0.55)";
      }
      // Ambient molten under-glow from lava sea
      const lavaGlow = ctx.createLinearGradient(0, VIEW_H - 56, 0, VIEW_H);
      lavaGlow.addColorStop(0, "rgba(249,115,22,0)");
      lavaGlow.addColorStop(1, "rgba(249,115,22,0.34)");
      ctx.fillStyle = lavaGlow;
      ctx.fillRect(0, VIEW_H - 56, VIEW_W, 56);
      return;
    }

    if (level && level.theme === "athletic") {
      // Golden-hour sunset sky for World 1-3 athletic sky-bridges
      const sky = ctx.createLinearGradient(0, 0, 0, VIEW_H);
      sky.addColorStop(0, "#1d356e");
      sky.addColorStop(0.38, "#c2410c");
      sky.addColorStop(0.72, "#fb923c");
      sky.addColorStop(1, "#fef08a");
      ctx.fillStyle = sky;
      ctx.fillRect(0, 0, VIEW_W, VIEW_H);

      // Large glowing sunset disk
      const sunX = 290;
      const sunY = 128;
      const sg = ctx.createRadialGradient(sunX, sunY, 10, sunX, sunY, 85);
      sg.addColorStop(0, "rgba(255,252,220,0.95)");
      sg.addColorStop(0.4, "rgba(253,186,116,0.45)");
      sg.addColorStop(1, "rgba(251,146,60,0)");
      ctx.fillStyle = sg;
      ctx.beginPath(); ctx.arc(sunX, sunY, 85, 0, Math.PI * 2); ctx.fill();

      // Distant silhouetted spires
      const sx = Math.floor(cameraX * 0.12);
      ctx.fillStyle = "rgba(67, 20, 7, 0.36)";
      for (let i = -1; i < 12; i++) {
        const x = i * 48 - (sx % 48);
        const h = 40 + ((i * 29 + 7) % 58);
        ctx.fillRect(x, VIEW_H - h, 28, h);
      }

      // Warm sunset clouds
      const cx = cameraX * 0.24 + animTime * 5;
      for (let i = 0; i < 8; i++) {
        const x = ((i * 105 + 12) - (cx % 840) + 840) % 840 - 60;
        const y = 32 + (i % 3) * 22;
        ctx.fillStyle = "rgba(254,215,170,0.72)";
        ctx.beginPath();
        ctx.arc(x + 12, y + 8, 9, 0, Math.PI * 2);
        ctx.arc(x + 25, y + 4, 12, 0, Math.PI * 2);
        ctx.arc(x + 39, y + 8, 9, 0, Math.PI * 2);
        ctx.fill();
      }
      return;
    }

    if (level && level.theme === "underground") {
      // Midnight Gotham / Metropolis sky
      const sky = ctx.createLinearGradient(0, 0, 0, VIEW_H);
      sky.addColorStop(0, "#040714");
      sky.addColorStop(0.55, "#0d1634");
      sky.addColorStop(1, "#1e2954");
      ctx.fillStyle = sky;
      ctx.fillRect(0, 0, VIEW_W, VIEW_H);

      // Glowing stars
      ctx.fillStyle = "rgba(255,255,255,0.7)";
      for (let i = 0; i < 36; i++) {
        const sx = (i * 73 + 19) % VIEW_W;
        const sy = (i * 41 + 9) % 105;
        const tw = 0.4 + 0.6 * Math.abs(Math.sin(animTime * 2 + i));
        ctx.globalAlpha = tw * 0.75;
        ctx.fillRect(sx, sy, 1.1, 1.1);
      }
      ctx.globalAlpha = 1;

      // Full glowing moon + halo
      const mx = 310 - cameraX * 0.02;
      const my = 46;
      const halo = ctx.createRadialGradient(mx, my, 12, mx, my, 58);
      halo.addColorStop(0, "rgba(254,249,195,0.38)");
      halo.addColorStop(0.5, "rgba(147,197,253,0.12)");
      halo.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = halo;
      ctx.beginPath(); ctx.arc(mx, my, 58, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#fef9c3";
      ctx.beginPath(); ctx.arc(mx, my, 15, 0, Math.PI * 2); ctx.fill();

      // Sweeping Bat-Signal searchlight beam
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const sw = Math.sin(animTime * 0.55) * 28;
      const beam = ctx.createLinearGradient(110, 210, 145 + sw, 42);
      beam.addColorStop(0, "rgba(254,240,138,0.12)");
      beam.addColorStop(1, "rgba(254,240,138,0.03)");
      ctx.fillStyle = beam;
      ctx.beginPath();
      ctx.moveTo(106, 210);
      ctx.lineTo(126 + sw, 38);
      ctx.lineTo(166 + sw, 38);
      ctx.lineTo(116, 210);
      ctx.closePath();
      ctx.fill();
      ctx.restore();

      // Distant illuminated skyline (0.18× parallax)
      const px = Math.floor(cameraX * 0.18);
      for (let i = -1; i < 14; i++) {
        const bx = i * 38 - (px % 38);
        const bh = 62 + ((i * 31 + 19) & 63);
        const bg = ctx.createLinearGradient(bx, VIEW_H - bh, bx, VIEW_H);
        bg.addColorStop(0, "#1c2850");
        bg.addColorStop(1, "#0b1126");
        ctx.fillStyle = bg;
        ctx.fillRect(bx, VIEW_H - bh, 32, bh);
        ctx.fillStyle = "rgba(253,224,71,0.34)";
        for (let wy = VIEW_H - bh + 9; wy < VIEW_H - 36; wy += 9) {
          if ((wy + i * 7) % 3 !== 0) ctx.fillRect(bx + 5, wy, 3, 4);
          if ((wy + i * 5) % 2 === 0) ctx.fillRect(bx + 14, wy, 3, 4);
          if ((wy + i * 3) % 3 !== 1) ctx.fillRect(bx + 23, wy, 3, 4);
        }
      }
      return;
    }

    // Overworld Day — lush cerulean sky gradient
    const sky = ctx.createLinearGradient(0, 0, 0, VIEW_H);
    sky.addColorStop(0, "#1d63dc");
    sky.addColorStop(0.45, "#4fa3ff");
    sky.addColorStop(0.82, "#a5dcff");
    sky.addColorStop(1, "#fef3c7");
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, VIEW_W, VIEW_H);

    // Radiant Sun + subtle angled volumetric sunbeams
    const sunX = 324;
    const sunY = 44;
    const sunGlow = ctx.createRadialGradient(sunX, sunY, 8, sunX, sunY, 86);
    sunGlow.addColorStop(0, "rgba(255,252,220,0.95)");
    sunGlow.addColorStop(0.28, "rgba(254,240,138,0.45)");
    sunGlow.addColorStop(1, "rgba(255,255,255,0)");
    ctx.fillStyle = sunGlow;
    ctx.beginPath(); ctx.arc(sunX, sunY, 86, 0, Math.PI * 2); ctx.fill();

    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    for (let i = 0; i < 3; i++) {
      ctx.fillStyle = "rgba(255,250,210,0.065)";
      ctx.beginPath();
      const ox = 80 + i * 95;
      ctx.moveTo(sunX - 10, sunY);
      ctx.lineTo(sunX + 18, sunY);
      ctx.lineTo(ox + 58, VIEW_H);
      ctx.lineTo(ox - 10, VIEW_H);
      ctx.closePath();
      ctx.fill();
    }
    ctx.restore();

    // Layer 1: Distant Metropolis skyline (0.08× parallax, Daily Planet globe!)
    const sx = Math.floor(cameraX * 0.08);
    ctx.fillStyle = "rgba(74, 128, 204, 0.38)";
    for (let i = -1; i < 12; i++) {
      const x = i * 52 - (sx % 52);
      const h = 42 + ((i * 23 + 11) % 52);
      ctx.fillRect(x, 208 - h, 26, h);
      // Tapered art-deco spire on every 3rd skyscraper
      if ((i + 12) % 3 === 0) {
        ctx.fillRect(x + 6, 208 - h - 12, 14, 12);
        ctx.fillRect(x + 11, 208 - h - 22, 4, 10);
      }
      // Iconic Daily Planet globe tower
      if ((i + 12) % 5 === 2) {
        ctx.beginPath();
        ctx.arc(x + 13, 208 - h - 8, 9, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = "rgba(254,240,138,0.4)";
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.ellipse(x + 13, 208 - h - 8, 13, 3.5, -0.3, 0, Math.PI * 2);
        ctx.stroke();
      }
    }

    // Layer 2: Sculpted sunlit clouds (0.2× parallax + slow breeze)
    const cx = cameraX * 0.2 + animTime * 4;
    for (let i = 0; i < 8; i++) {
      const x = ((i * 110 + 18) - (cx % 880) + 880) % 880 - 70;
      const y = 26 + (i % 3) * 20;
      // Cloud shadow base
      ctx.fillStyle = "rgba(186,220,255,0.9)";
      ctx.beginPath();
      ctx.ellipse(x + 26, y + 12, 26, 7, 0, 0, Math.PI * 2);
      ctx.fill();
      // Sunlit cream-white puffs
      ctx.fillStyle = "#ffffff";
      ctx.beginPath();
      ctx.arc(x + 12, y + 9, 9, 0, Math.PI * 2);
      ctx.arc(x + 25, y + 5, 12, 0, Math.PI * 2);
      ctx.arc(x + 39, y + 9, 9.5, 0, Math.PI * 2);
      ctx.fill();
    }

    // Layer 3: Rolling cel-shaded emerald hills (0.4× parallax)
    const hx = cameraX * 0.4;
    for (let i = -1; i < 7; i++) {
      const x = i * 118 - (hx % 118);
      const peak = 128 + ((i * 29 + 13) % 24);
      const hg = ctx.createLinearGradient(x, peak, x, 208);
      hg.addColorStop(0, "#4ade80");
      hg.addColorStop(0.55, "#16a34a");
      hg.addColorStop(1, "#0f6e33");
      ctx.fillStyle = hg;
      ctx.beginPath();
      ctx.moveTo(x - 10, 208);
      ctx.quadraticCurveTo(x + 59, peak - 28, x + 128, 208);
      ctx.closePath();
      ctx.fill();
      // Sunlit rim highlight
      ctx.strokeStyle = "rgba(220,252,231,0.5)";
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(x + 8, 198);
      ctx.quadraticCurveTo(x + 59, peak - 20, x + 98, 178);
      ctx.stroke();
    }

    // Layer 4: Foreground lush bushes & wildflowers (0.7× parallax)
    const bx = cameraX * 0.7;
    for (let i = -1; i < 10; i++) {
      const x = i * 86 + 22 - (bx % 86);
      ctx.fillStyle = "#15803d";
      ctx.beginPath();
      ctx.arc(x, 206, 11, 0, Math.PI * 2);
      ctx.arc(x + 13, 202, 14, 0, Math.PI * 2);
      ctx.arc(x + 26, 206, 10, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#4ade80";
      ctx.beginPath();
      ctx.arc(x + 12, 196, 8, 0, Math.PI * 2);
      ctx.fill();
      // Tiny wildflowers
      ctx.fillStyle = i % 2 === 0 ? "#fef08a" : "#fb7185";
      ctx.fillRect(x + 6, 202, 2, 2);
      ctx.fillRect(x + 20, 200, 2, 2);
    }

    // Ambient floating sunlight motes
    ctx.fillStyle = "#fef9c3";
    dustMotes.forEach(function (m) {
      ctx.globalAlpha = m.a * 0.55;
      ctx.beginPath();
      ctx.arc(m.x, m.y, m.r, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.globalAlpha = 1;
  }

  function drawTiles() {
    const startCol = Math.max(0, Math.floor(cameraX / TILE_SIZE) - 1);
    const endCol = Math.min(level.width - 1, Math.ceil((cameraX + VIEW_W) / TILE_SIZE) + 1);
    const qFrame = Math.floor(animTime * 6) % Sprites.tiles.question.length;
    const cFrame = Math.floor(animTime * 10) % Sprites.tiles.coin.length;
    const lFrame = Math.floor(animTime * 4) % 2;
    const ug = level.theme === "underground";
    const cst = level.theme === "castle";

    for (let ty = 0; ty < level.height; ty++) {
      for (let tx = startCol; tx <= endCol; tx++) {
        const tile = level.grid[ty][tx];
        if (tile === T.EMPTY || tile === T.INVISIBLE_1UP) continue;

        let dy = 0;
        for (let i = 0; i < blockBumps.length; i++) {
          if (blockBumps[i].tx === tx && blockBumps[i].ty === ty) {
            dy = blockBumps[i].offset;
            break;
          }
        }
        const dx = tx * TILE_SIZE - cameraX;
        const py = ty * TILE_SIZE + dy;

        switch (tile) {
          case T.GROUND: {
            const aboveSolid = ty > 0 && level.grid[ty - 1][tx] === T.GROUND;
            const spr = cst
              ? Sprites.tiles.ground_castle
              : ug
                ? (aboveSolid ? Sprites.tiles.ground_ug : Sprites.tiles.ground_ug_top)
                : (aboveSolid ? Sprites.tiles.ground : Sprites.tiles.ground_top);
            ctx.drawImage(spr, dx, py, TILE_SIZE, TILE_SIZE);
            break;
          }
          case T.BRICK:
          case T.BRICK_MULTI:
            ctx.drawImage(cst ? Sprites.tiles.ground_castle : ug ? Sprites.tiles.brick_ug : Sprites.tiles.brick, dx, py, TILE_SIZE, TILE_SIZE);
            break;
          case T.Q_COIN:
          case T.Q_POWER:
          case T.Q_FLOWER:
          case T.Q_STAR:
          case T.Q_1UP:
            ctx.drawImage(Sprites.tiles.question[qFrame], dx, py, TILE_SIZE, TILE_SIZE);
            break;
          case T.BRIDGE:
            ctx.drawImage(Sprites.tiles.bridge, dx, py, TILE_SIZE, TILE_SIZE);
            break;
          case T.PILLAR:
            ctx.drawImage(Sprites.tiles.pillar, dx, py, TILE_SIZE, TILE_SIZE);
            break;
          case T.LAVA:
            ctx.drawImage(Sprites.tiles.lava[lFrame], dx, py, TILE_SIZE, TILE_SIZE);
            break;
          case T.AXE: {
            const floatY = Math.sin(animTime * 5) * 2;
            ctx.drawImage(Sprites.tiles.axe, dx, py + floatY, TILE_SIZE, TILE_SIZE);
            break;
          }
          case T.USED:
            ctx.drawImage(Sprites.tiles.used, dx, py, TILE_SIZE, TILE_SIZE);
            break;
          case T.STAIR:
            ctx.drawImage(ug ? Sprites.tiles.ground_ug_top : Sprites.tiles.stair, dx, py, TILE_SIZE, TILE_SIZE);
            break;
          case T.PIPE_TL:
            ctx.drawImage(Sprites.tiles.pipe_tl, dx, py, TILE_SIZE, TILE_SIZE);
            break;
          case T.PIPE_TR:
            ctx.drawImage(Sprites.tiles.pipe_tr, dx, py, TILE_SIZE, TILE_SIZE);
            break;
          case T.PIPE_BL:
            ctx.drawImage(Sprites.tiles.pipe_bl, dx, py, TILE_SIZE, TILE_SIZE);
            break;
          case T.PIPE_BR:
            ctx.drawImage(Sprites.tiles.pipe_br, dx, py, TILE_SIZE, TILE_SIZE);
            break;
          case T.CASTLE:
            ctx.drawImage(Sprites.tiles.castle, dx, py, TILE_SIZE, TILE_SIZE);
            break;
          case T.COIN: {
            const floatY = Math.sin(animTime * 4 + tx * 0.7) * 1.4;
            ctx.drawImage(Sprites.tiles.coin[cFrame], dx, py + floatY, TILE_SIZE, TILE_SIZE);
            break;
          }
          case T.FLAG_POLE: {
            const pg = ctx.createLinearGradient(dx + 6, 0, dx + 10, 0);
            pg.addColorStop(0, "#64748b");
            pg.addColorStop(0.45, "#f8fafc");
            pg.addColorStop(1, "#334155");
            ctx.fillStyle = pg;
            ctx.fillRect(dx + 6.5, py, 3, TILE_SIZE);
            break;
          }
          case T.FLAG_TOP: {
            const fg = ctx.createRadialGradient(dx + 6, py + 6, 1, dx + 8, py + 8, 6);
            fg.addColorStop(0, "#fef9c3");
            fg.addColorStop(0.55, "#facc15");
            fg.addColorStop(1, "#a16207");
            ctx.fillStyle = fg;
            ctx.beginPath(); ctx.arc(dx + 8, py + 8, 5.5, 0, Math.PI * 2); ctx.fill();
            ctx.strokeStyle = "#451a03"; ctx.lineWidth = 0.8; ctx.stroke();
            break;
          }
          default:
            break;
        }
      }
    }

    // Grand Hall of Justice architectural details (or smashed rubble / floating pulled castle!)
    if (level.castleDoorX > 0 && !pulledCastle && !castleSmashed) {
      const doorX = level.castleDoorX * TILE_SIZE - cameraX;
      // Golden dome crowning the fortress
      const dome = ctx.createLinearGradient(doorX - 10, 6 * TILE_SIZE, doorX + 26, 8 * TILE_SIZE);
      dome.addColorStop(0, "#fef08a");
      dome.addColorStop(0.5, "#f59e0b");
      dome.addColorStop(1, "#b45309");
      ctx.fillStyle = dome;
      ctx.beginPath();
      ctx.arc(doorX + 8, 8 * TILE_SIZE, 16, Math.PI, 0);
      ctx.fill();
      ctx.strokeStyle = "#451a03"; ctx.lineWidth = 0.9; ctx.stroke();

      // Archway door with warm inner glow
      const dg = ctx.createLinearGradient(doorX, 10 * TILE_SIZE + 10, doorX, 13 * TILE_SIZE);
      dg.addColorStop(0, "#0b1020");
      dg.addColorStop(1, "#1e293b");
      ctx.fillStyle = dg;
      ctx.beginPath();
      ctx.arc(doorX + 8, 11 * TILE_SIZE + 6, 7.5, Math.PI, 0);
      ctx.lineTo(doorX + 15.5, 13 * TILE_SIZE);
      ctx.lineTo(doorX + 0.5, 13 * TILE_SIZE);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = "#facc15"; ctx.lineWidth = 1.1; ctx.stroke();

      // Golden JL emblem badge
      ctx.fillStyle = "#facc15";
      ctx.beginPath(); ctx.arc(doorX + 8, 9 * TILE_SIZE + 5, 5, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = "#451a03"; ctx.lineWidth = 0.8; ctx.stroke();
    } else if (castleSmashed && level.castleDoorX > 0) {
      Sprites.drawSmashedCastleRubble(ctx, level.castleDoorX * TILE_SIZE - cameraX, animTime);
    }

    // Squashed Green Lantern pipes
    flattenedPipes.forEach(function (fp) {
      Sprites.drawFlatPipe(ctx, fp.x - cameraX, fp.y);
    });

    // Pulled floating castle & emerald tractor beam
    if (pulledCastle) {
      const pc = pulledCastle;
      const sx = player.x + player.w - cameraX;
      const sy = player.y + 6;
      const ex = pc.x - cameraX;
      const ey = pc.y;
      if (pc.phase < 3) {
        ctx.save();
        ctx.globalCompositeOperation = "lighter";
        ctx.strokeStyle = "rgba(74,222,128,0.55)";
        ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(sx, sy); ctx.lineTo(ex, ey); ctx.stroke();
        ctx.strokeStyle = "#dcfce7";
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.restore();
      }
      Sprites.drawFloatingCastle(ctx, ex, ey, pc.angle, pc.phase < 3);
    }

    // Waving Justice League pennant flag
    if (level.flagpoleX > 0) {
      const fx = level.flagpoleX * TILE_SIZE - cameraX;
      const wv = Math.sin(animTime * 6) * 1.4;
      ctx.fillStyle = "#16a34a";
      ctx.beginPath();
      ctx.moveTo(fx + 6, flagY);
      ctx.quadraticCurveTo(fx - 4, flagY + wv, fx - 12, flagY + 1 + wv * 0.5);
      ctx.lineTo(fx - 12, flagY + 11 + wv * 0.5);
      ctx.quadraticCurveTo(fx - 4, flagY + 10 + wv, fx + 6, flagY + 10);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = "#052e16"; ctx.lineWidth = 0.7; ctx.stroke();
      ctx.fillStyle = "#fde047";
      ctx.beginPath(); ctx.arc(fx - 3, flagY + 5 + wv * 0.4, 2.8, 0, Math.PI * 2); ctx.fill();
    }
  }

  function drawPlatforms() {
    platforms.forEach(function (p) {
      const dx = p.x - cameraX;
      const pg = ctx.createLinearGradient(0, p.y, 0, p.y + p.h);
      pg.addColorStop(0, "#fef08a");
      pg.addColorStop(0.5, "#f59e0b");
      pg.addColorStop(1, "#92400e");
      ctx.fillStyle = pg;
      ctx.fillRect(dx, p.y, p.w, p.h);
      ctx.strokeStyle = "#451a03";
      ctx.lineWidth = 0.8;
      ctx.strokeRect(dx, p.y, p.w, p.h);
    });

    // Green Lantern hard-light Emerald Bridge Construct
    if (glConstruct) {
      const dx = glConstruct.x - cameraX;
      const dy = glConstruct.y;
      const alpha = glConstruct.life < 1 ? (Math.floor(animTime * 16) % 2 === 0 ? 0.4 : 0.92) : 0.92;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.globalAlpha = alpha * 0.45;
      ctx.fillStyle = "#22c55e";
      ctx.fillRect(dx - 3, dy - 3, glConstruct.w + 6, glConstruct.h + 6);
      ctx.globalAlpha = alpha;
      ctx.fillStyle = "#4ade80";
      ctx.fillRect(dx, dy, glConstruct.w, glConstruct.h);
      ctx.fillStyle = "#dcfce7";
      ctx.fillRect(dx + 2, dy + 1, glConstruct.w - 4, 2);
      // Hexagonal hard-light segments
      ctx.strokeStyle = "rgba(5,46,22,0.55)";
      ctx.lineWidth = 0.7;
      for (let hx = dx + 6; hx < dx + glConstruct.w - 2; hx += 8) {
        ctx.beginPath(); ctx.moveTo(hx, dy); ctx.lineTo(hx, dy + glConstruct.h); ctx.stroke();
      }
      ctx.restore();
    }
  }

  function drawShadow(cx, footY, w) {
    ctx.save();
    ctx.fillStyle = "rgba(0,0,0,0.28)";
    ctx.beginPath();
    ctx.ellipse(cx, footY, w, 2.2, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawEnemies() {
    enemies.forEach(function (e) {
      if (e.state !== "dead" && !e.active) return;
      const dx = e.x - cameraX;
      const dy = e.y;
      const f = Math.floor(e.frame) % 2;

      if (e.type !== "piranha" && e.state !== "dead") {
        drawShadow(dx + e.w / 2, dy + e.h + 0.5, e.w * 0.55);
      }

      ctx.save();
      if (e.state === "dead") {
        ctx.translate(dx + e.w / 2, dy + e.h / 2);
        ctx.scale(1, -1);
        const spr = e.type === "koopa" ? Sprites.tiles.shell : Sprites.tiles.goomba[0];
        ctx.drawImage(spr, -8, -8, 16, 16);
        ctx.restore();
        return;
      }

      if (e.state === "lassoed") {
        // Golden Lasso tether pulling spinning enemy toward Wonder Woman
        if (player && player.heroId === "wonderwoman") {
          ctx.save();
          ctx.globalCompositeOperation = "lighter";
          ctx.strokeStyle = "rgba(251,191,36,0.5)";
          ctx.lineWidth = 3.2;
          ctx.beginPath();
          ctx.moveTo(player.x + player.w / 2 - cameraX, player.y + 8);
          ctx.lineTo(dx + e.w / 2, dy + e.h / 2);
          ctx.stroke();
          ctx.strokeStyle = "#fef9c3";
          ctx.lineWidth = 1.2;
          ctx.stroke();
          ctx.restore();
        }
        // Fast horizontal spin visual
        const spinScale = Math.cos(e.spinAngle || 0);
        ctx.translate(dx + e.w / 2, dy + e.h / 2);
        ctx.scale(Math.abs(spinScale) < 0.16 ? (spinScale >= 0 ? 0.16 : -0.16) : spinScale, 1);
        const spr = e.type === "koopa" ? Sprites.tiles.koopa[f] : e.type === "piranha" ? Sprites.tiles.piranha[f] : Sprites.tiles.goomba[f];
        ctx.drawImage(spr, -8, -e.h / 2 - 1, 16, e.type === "goomba" ? 16 : 24);
        ctx.restore();

        // Wrapped golden Lasso rings
        ctx.save();
        ctx.strokeStyle = "#fde047";
        ctx.lineWidth = 1.6;
        ctx.beginPath(); ctx.ellipse(dx + e.w / 2, dy + e.h * 0.42, 9, 2.5, 0.15, 0, Math.PI * 2); ctx.stroke();
        ctx.beginPath(); ctx.ellipse(dx + e.w / 2, dy + e.h * 0.68, 8.5, 2.3, -0.15, 0, Math.PI * 2); ctx.stroke();
        // Orbiting dizzy stars above head
        for (let s = 0; s < 3; s++) {
          const sa = animTime * 9 + (s * Math.PI * 2) / 3;
          ctx.fillStyle = "#fef08a";
          ctx.beginPath();
          ctx.arc(dx + e.w / 2 + Math.cos(sa) * 8, dy - 4 + Math.sin(sa) * 2.5, 1.4, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();
        return;
      }

      if (e.state === "dizzy") {
        ctx.globalAlpha = Math.max(0.15, Math.min(1, e.timer / 0.35));
        ctx.translate(dx + e.w / 2, dy + e.h / 2 + 2);
        ctx.rotate(Math.PI / 2);
        const spr = e.type === "koopa" ? Sprites.tiles.koopa[0] : e.type === "piranha" ? Sprites.tiles.piranha[0] : Sprites.tiles.goomba[0];
        ctx.drawImage(spr, -8, -e.h / 2, 16, e.type === "goomba" ? 16 : 24);
        ctx.restore();

        ctx.save();
        ctx.globalAlpha = Math.max(0.2, Math.min(1, e.timer / 0.35));
        for (let s = 0; s < 3; s++) {
          const sa = animTime * 7 + (s * Math.PI * 2) / 3;
          ctx.fillStyle = "#fef08a";
          ctx.beginPath();
          ctx.arc(dx + e.w / 2 + Math.cos(sa) * 8, dy - 5 + Math.sin(sa) * 2.2, 1.5, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.font = "bold 6.5px system-ui, sans-serif";
        ctx.textAlign = "center";
        ctx.fillStyle = "#fef08a";
        ctx.strokeStyle = "#0b0f1c";
        ctx.lineWidth = 1.6;
        ctx.strokeText("Zzz...", dx + e.w / 2, dy - 10);
        ctx.fillText("Zzz...", dx + e.w / 2, dy - 10);
        ctx.restore();
        return;
      }

      if (e.type === "goomba") {
        const spr = e.state === "flat" ? Sprites.tiles.goomba_flat : Sprites.tiles.goomba[f];
        ctx.drawImage(spr, dx - 1, dy - 1.5, 16, 16);
      } else if (e.type === "koopa") {
        if (e.state === "shell") {
          ctx.drawImage(Sprites.tiles.shell, dx - 1, dy - 1, 16, 16);
        } else if (e.vx > 0) {
          ctx.translate(dx + e.w, dy);
          ctx.scale(-1, 1);
          ctx.drawImage(Sprites.tiles.koopa[f], -1, -2, 16, 24);
        } else {
          ctx.drawImage(Sprites.tiles.koopa[f], dx - 1, dy - 2, 16, 24);
        }
      } else if (e.type === "piranha") {
        ctx.drawImage(Sprites.tiles.piranha[f], dx - 2, dy, 16, 24);
      }
      ctx.restore();
    });
  }

  function drawPowerups() {
    powerups.forEach(function (p) {
      const dx = p.x - cameraX;
      const dy = p.y;
      drawShadow(dx + p.w / 2, dy + p.h, 6);
      const spr =
        p.type === "mushroom" ? Sprites.tiles.mushroom :
        p.type === "flower" ? Sprites.tiles.flower :
        p.type === "star" ? Sprites.tiles.star :
        Sprites.tiles.oneup;
      ctx.drawImage(spr, dx - 1, dy - 1, 16, 16);
    });
  }

  function drawProjectiles() {
    projectiles.forEach(function (pr) {
      const dx = pr.x - cameraX;
      const dy = pr.y;
      if (pr.type === "heat") {
        const isSup = player && player.heroId === "superman";
        ctx.save();
        ctx.globalCompositeOperation = "lighter";
        ctx.fillStyle = isSup ? "rgba(34,197,94,0.65)" : "rgba(239,68,68,0.65)";
        ctx.fillRect(dx - 3, dy - 2.5, pr.w + 6, pr.h + 5);
        ctx.fillStyle = isSup ? "#22c55e" : "#ef4444";
        ctx.fillRect(dx, dy, pr.w, pr.h);
        ctx.fillStyle = isSup ? "#dcfce7" : "#fffef0";
        ctx.fillRect(dx + 1, dy + 1, pr.w - 2, pr.h - 2);
        ctx.restore();
      } else if (pr.type === "batarang") {
        const f = Math.floor(animTime * 20) % 4;
        ctx.save();
        ctx.globalCompositeOperation = "lighter";
        ctx.strokeStyle = "rgba(250,204,21,0.45)";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(dx + 6, dy + 5, 8, animTime * 16, animTime * 16 + Math.PI * 1.1);
        ctx.stroke();
        ctx.restore();
        ctx.drawImage(Sprites.tiles.batarang[f], dx - 2, dy - 3, 16, 16);
      } else if (pr.type === "ring") {
        ctx.save();
        ctx.globalCompositeOperation = "lighter";
        const rad = pr.enhanced ? 16 : 10;
        const rg = ctx.createRadialGradient(dx + pr.w / 2, dy + pr.h / 2, 1, dx + pr.w / 2, dy + pr.h / 2, rad);
        rg.addColorStop(0, "#ffffff");
        rg.addColorStop(0.45, "#4ade80");
        rg.addColorStop(1, "rgba(34,197,94,0)");
        ctx.fillStyle = rg;
        ctx.beginPath(); ctx.arc(dx + pr.w / 2, dy + pr.h / 2, rad, 0, Math.PI * 2); ctx.fill();
        ctx.restore();
      } else if (pr.type === "omegaFire") {
        Sprites.drawFireball(ctx, dx + pr.w / 2, dy + pr.h / 2, 6, animTime, !!(player && player.heroId === "superman"));
      }
    });

    // Wonder Woman Lasso of Truth (additive glowing golden whip)
    if (player && player.lassoTimer > 0) {
      const is2x = player.power >= 2;
      const baseReach = reelMode ? 84 : 54;
      const reach = is2x ? Math.round(baseReach * 1.75) : baseReach;
      const startX = player.facing > 0 ? player.x + player.w - cameraX : player.x - cameraX;
      const endX = player.facing > 0 ? startX + reach : startX - reach;
      const ly = player.y + 8;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.strokeStyle = "rgba(251,191,36,0.55)";
      ctx.lineWidth = 4.5;
      ctx.beginPath();
      ctx.moveTo(startX, ly);
      ctx.quadraticCurveTo((startX + endX) / 2, ly + Math.sin(animTime * 48) * 6, endX, ly);
      ctx.stroke();
      ctx.strokeStyle = "#fef9c3";
      ctx.lineWidth = 1.6;
      ctx.stroke();
      ctx.beginPath(); ctx.arc(endX, ly, 4.5, 0, Math.PI * 2); ctx.stroke();
      ctx.restore();
    }

    // Wonder Woman Flagpole Lasso Grapple visual
    if (mode === "lassoFlag" && lassoFlagAnim) {
      const lf = lassoFlagAnim;
      const sx = player.x + player.w / 2 - cameraX;
      const sy = player.y + 7;
      const frac = lf.phase === 0 ? Math.min(1, lf.timer / 0.22) : 1;
      const ex = sx + ((lf.flagTopX - cameraX) - sx) * frac;
      const ey = sy + (lf.flagTopY - sy) * frac;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.strokeStyle = "rgba(251,191,36,0.6)";
      ctx.lineWidth = 4.2;
      ctx.beginPath();
      ctx.moveTo(sx, sy);
      ctx.lineTo(ex, ey);
      ctx.stroke();
      ctx.strokeStyle = "#fef9c3";
      ctx.lineWidth = 1.6;
      ctx.stroke();
      // Golden lasso loop wrapped around the top orb
      ctx.strokeStyle = "#fde047";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(ex, ey, 6.5, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    // Superman Heat Vision eye muzzle flare
    if (player && player.heatTimer > 0) {
      const ex = player.x - cameraX + (player.facing > 0 ? player.w - 1 : 1);
      const ey = player.y + (player.power > 0 ? 5.5 : 4.5);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const isSup = player.heroId === "superman";
      const eg = ctx.createRadialGradient(ex, ey, 0.5, ex, ey, 9);
      eg.addColorStop(0, "#ffffff");
      eg.addColorStop(0.4, isSup ? "#22c55e" : "#ef4444");
      eg.addColorStop(1, isSup ? "rgba(34,197,94,0)" : "rgba(239,68,68,0)");
      ctx.fillStyle = eg;
      ctx.beginPath(); ctx.arc(ex, ey, 9, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    }
  }

  function drawPlayer() {
    if (!player) return;

    // Flash / Dash Speed Force ghosts
    afterimages.forEach(function (a) {
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.globalAlpha = a.life * 2.2;
      ctx.fillStyle = a.color;
      ctx.beginPath();
      ctx.roundRect(a.x - cameraX, a.y + 1, player.w, player.h - 1, 4);
      ctx.fill();
      ctx.restore();
    });

    if (player.invuln > 0 && Math.floor(animTime * 18) % 2 === 0) return;

    if (player.onGround) {
      drawShadow(player.x + player.w / 2 - cameraX, player.y + player.h + 0.5, 7);
    }

    // Translate into world coordinates for HD articulated hero draw
    ctx.save();
    ctx.translate(-cameraX, 0);
    Sprites.drawHero(ctx, player, animTime);
    ctx.restore();

    // Superman flight / glide timer bar + 4s recharge countdown
    if (player.heroId === "superman" && (player.flying || player.gliding || player.flightCooldown > 0 || player.glideEnergy < 0.99)) {
      const recharging = player.flightCooldown > 0;
      const maxSec = player.power >= 2 ? SUPERMAN_FLIGHT_SECONDS * 2 : SUPERMAN_FLIGHT_SECONDS;
      const secsLeft = recharging ? player.flightCooldown : Math.max(0, player.glideEnergy * maxSec);
      const bw = recharging ? 30 : 24;
      const bx = player.x + player.w / 2 - cameraX - bw / 2;
      const by = player.y - 11;
      const ratio = clamp(player.glideEnergy, 0, 1);
      const barCol = recharging
        ? "#f59e0b"
        : ratio > 0.4 ? "#38bdf8" : ratio > 0.2 ? "#fbbf24" : (Math.floor(animTime * 14) % 2 === 0 ? "#ef4444" : "#fef08a");

      ctx.save();
      ctx.fillStyle = "rgba(7, 11, 20, 0.85)";
      ctx.beginPath();
      ctx.roundRect(bx, by, bw, 4, 2);
      ctx.fill();
      ctx.fillStyle = barCol;
      ctx.beginPath();
      ctx.roundRect(bx + 0.75, by + 0.75, Math.max(0, (bw - 1.5) * ratio), 2.5, 1.2);
      ctx.fill();
      ctx.strokeStyle = "rgba(255,255,255,0.45)";
      ctx.lineWidth = 0.5;
      ctx.stroke();

      ctx.font = "800 6px ui-monospace, monospace";
      ctx.textAlign = "center";
      ctx.lineWidth = 1.6;
      ctx.strokeStyle = "#0b0f1c";
      const label = recharging ? ("CHG " + secsLeft.toFixed(1) + "s") : (secsLeft.toFixed(1) + "s");
      ctx.strokeText(label, bx + bw / 2, by - 2);
      ctx.fillStyle = recharging ? "#fde68a" : (ratio > 0.2 ? "#f8fbff" : "#fecaca");
      ctx.fillText(label, bx + bw / 2, by - 2);
      ctx.restore();
    }
  }

  function drawParticles() {
    particles.forEach(function (p) {
      const dx = p.x - cameraX;
      const dy = p.y;
      const a = p.maxLife ? Math.max(0, p.life / p.maxLife) : 1;
      ctx.save();
      ctx.globalAlpha = a;
      if (p.glow) ctx.globalCompositeOperation = "lighter";
      ctx.fillStyle = p.color;
      if (p.isCoin) {
        ctx.drawImage(Sprites.tiles.coin[Math.floor(animTime * 18) % 8], dx - 6, dy - 6, 12, 12);
      } else if (p.rot !== undefined) {
        ctx.translate(dx, dy);
        ctx.rotate(p.rot);
        ctx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size);
      } else {
        ctx.beginPath();
        ctx.arc(dx, dy, p.size * 0.55, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    });

    fireworks.forEach(function (f) {
      const dx = f.x - cameraX;
      const dy = f.y;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.globalAlpha = Math.max(0, 1 - f.r / f.maxR);
      ctx.fillStyle = f.color;
      for (let i = 0; i < 12; i++) {
        const ang = (Math.PI * 2 * i) / 12;
        ctx.beginPath();
        ctx.arc(dx + Math.cos(ang) * f.r, dy + Math.sin(ang) * f.r, 1.8, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    });

    popups.forEach(function (p) {
      ctx.save();
      ctx.font = "900 8px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.lineWidth = 2.4;
      ctx.strokeStyle = "#0b0f1c";
      ctx.strokeText(p.text, p.x - cameraX, p.y);
      ctx.fillStyle = p.color;
      ctx.fillText(p.text, p.x - cameraX, p.y);
      ctx.restore();
    });
  }

  function drawSpeechBubble(targetX, targetY, text) {
    if (!text) return;
    ctx.save();
    ctx.font = "800 6.5px system-ui, sans-serif";
    // Word wrap into short crisp comic lines
    const maxLineW = 84;
    const words = text.split(" ");
    const lines = [];
    let cur = "";
    for (let i = 0; i < words.length; i++) {
      const test = cur ? cur + " " + words[i] : words[i];
      if (ctx.measureText(test).width > maxLineW && cur) {
        lines.push(cur);
        cur = words[i];
      } else {
        cur = test;
      }
    }
    if (cur) lines.push(cur);

    let bw = 0;
    lines.forEach(function (ln) {
      bw = Math.max(bw, ctx.measureText(ln).width);
    });
    const padX = 6;
    const padY = 4;
    const lineH = 8.2;
    const w = bw + padX * 2;
    const h = lines.length * lineH + padY * 2;
    let bx = clamp(targetX - w / 2, 8, VIEW_W - w - 8);
    let by = clamp(targetY - h - 10, 40, VIEW_H - h - 10);

    // Golden truth halo behind speech bubble
    ctx.shadowColor = "rgba(250, 204, 21, 0.75)";
    ctx.shadowBlur = 6;
    ctx.fillStyle = "#fffef5";
    ctx.strokeStyle = "#0b0f1c";
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.roundRect(bx, by, w, h, 4);
    ctx.fill();
    ctx.shadowBlur = 0;
    ctx.stroke();

    // Pointer tail toward speaker
    const tailX = clamp(targetX, bx + 7, bx + w - 7);
    ctx.fillStyle = "#fffef5";
    ctx.beginPath();
    ctx.moveTo(tailX - 3, by + h - 0.5);
    ctx.lineTo(tailX + 3, by + h - 0.5);
    ctx.lineTo(clamp(targetX, bx + 5, bx + w - 5), by + h + 5);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = "#0b0f1c";
    ctx.beginPath();
    ctx.moveTo(tailX - 3, by + h);
    ctx.lineTo(clamp(targetX, bx + 5, bx + w - 5), by + h + 5);
    ctx.lineTo(tailX + 3, by + h);
    ctx.stroke();

    ctx.fillStyle = "#0b0f1c";
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    lines.forEach(function (ln, idx) {
      ctx.fillText(ln, bx + w / 2, by + padY + idx * lineH);
    });
    ctx.restore();
  }

  function drawVignette() {
    const vg = ctx.createRadialGradient(VIEW_W / 2, VIEW_H / 2, VIEW_W * 0.34, VIEW_W / 2, VIEW_H / 2, VIEW_W * 0.68);
    vg.addColorStop(0, "rgba(0,0,0,0)");
    vg.addColorStop(1, "rgba(0,0,0,0.28)");
    ctx.fillStyle = vg;
    ctx.fillRect(0, 0, VIEW_W, VIEW_H);
  }

  function render() {
    if (!level) return;
    ctx.setTransform(RENDER_SCALE, 0, 0, RENDER_SCALE, 0, 0);
    ctx.imageSmoothingEnabled = true;

    ctx.save();
    if (screenShake > 0) {
      ctx.translate((Math.random() - 0.5) * 3.5, (Math.random() - 0.5) * 3.5);
    }
    drawBackground();
    if (mode === "pipe") {
      // Draw hero behind pipe tiles so sinking/emerging looks authentic
      drawPlayer();
      drawTiles();
    } else {
      drawTiles();
    }
    drawPlatforms();
    drawPowerups();
    drawEnemies();
    // Draw rotating Firebars (World 1-4 — Kryptonite green when Superman is active!)
    const isSupFire = !!(player && player.heroId === "superman");
    firebars.forEach(function (fb) {
      const cx = fb.x - cameraX;
      const cy = fb.y;
      ctx.fillStyle = isSupFire ? "#86efac" : "#fde047";
      ctx.beginPath(); ctx.arc(cx, cy, 3, 0, Math.PI * 2); ctx.fill();
      for (let i = 1; i <= fb.len; i++) {
        const fx = cx + Math.cos(fb.angle) * (i * 8);
        const fy = cy + Math.sin(fb.angle) * (i * 8);
        Sprites.drawFireball(ctx, fx, fy, 4, animTime + i * 0.4, isSupFire);
      }
    });
    // Draw Darkseid boss (World 1-4)
    if (boss) {
      ctx.save();
      ctx.translate(-cameraX, 0);
      Sprites.drawDarkseid(ctx, boss, animTime);
      ctx.restore();
    }
    drawProjectiles();
    if (mode !== "pipe") {
      drawPlayer();
      // Subtle bobbing golden ▼ cue when standing on an enterable warp pipe
      if (mode === "playing" && getStandingWarpPipe()) {
        const ix = player.x + player.w / 2 - cameraX;
        const iy = player.y - 10 + Math.sin(animTime * 8) * 2;
        ctx.save();
        ctx.fillStyle = "#fde047";
        ctx.strokeStyle = "#451a03";
        ctx.lineWidth = 0.8;
        ctx.beginPath();
        ctx.moveTo(ix - 3.5, iy - 3);
        ctx.lineTo(ix + 3.5, iy - 3);
        ctx.lineTo(ix, iy + 2.5);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        ctx.restore();
      }
    }
    // Wonder Woman landing shockwaves
    shockwaves.forEach(function (sw) {
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.globalAlpha = Math.max(0, 1 - sw.r / sw.maxR);
      ctx.strokeStyle = sw.color;
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.ellipse(sw.x - cameraX, sw.y, sw.r, sw.r * 0.25, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    });
    // Batplane Rescue overlay
    if (batplaneRescue) {
      const br = batplaneRescue;
      const px = br.planeX - cameraX;
      if (br.ropeLen > 2) {
        ctx.strokeStyle = "#f8fafc";
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(px, br.planeY + 6);
        ctx.lineTo(px, br.planeY + 6 + br.ropeLen);
        ctx.stroke();
      }
      Sprites.drawBatplane(ctx, px, br.planeY, animTime);
    }
    drawParticles();
    // Cinematic Castle Smash billowing smoke & rotating bouncing debris slabs
    smokePuffs.forEach(function (s) {
      ctx.save();
      ctx.globalAlpha = Math.max(0, (s.life / s.maxLife) * 0.62);
      ctx.fillStyle = s.color;
      ctx.beginPath();
      ctx.arc(s.x - cameraX, s.y, s.r, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    });
    castleDebris.forEach(function (d) {
      ctx.save();
      ctx.globalAlpha = Math.max(0, Math.min(1, d.life / 0.45));
      ctx.translate(d.x - cameraX, d.y);
      ctx.rotate(d.rot);
      ctx.fillStyle = d.color;
      ctx.strokeStyle = "#0f172a";
      ctx.lineWidth = 0.7;
      ctx.fillRect(-d.w / 2, -d.h / 2, d.w, d.h);
      ctx.strokeRect(-d.w / 2, -d.h / 2, d.w, d.h);
      ctx.restore();
    });
    if (impactFlash > 0) {
      ctx.save();
      ctx.globalAlpha = impactFlash * 0.75;
      ctx.fillStyle = "#fffef5";
      ctx.fillRect(0, 0, VIEW_W, VIEW_H);
      ctx.restore();
    }
    // Comic speech bubbles for Wonder Woman's Lasso of Truth confessions!
    enemies.forEach(function (e) {
      if (e.state === "lassoed" && e.secret) {
        drawSpeechBubble(e.x + e.w / 2 - cameraX, e.y - 4, e.secret);
      }
    });
    if (boss && boss.secretTimer > 0 && boss.secret) {
      drawSpeechBubble(boss.x + boss.w / 2 - cameraX, boss.y - 16, boss.secret);
    }
    drawVignette();
    ctx.restore();
  }

  // Main fixed-timestep loop
  let lastTime = 0;
  let accumulator = 0;
  function loop(ts) {
    if (!lastTime) lastTime = ts;
    let delta = (ts - lastTime) / 1000;
    lastTime = ts;
    if (delta > 0.1) delta = 0.1;
    accumulator += delta;

    while (accumulator >= FIXED_DT) {
      update(FIXED_DT);
      accumulator -= FIXED_DT;
    }
    render();
    requestAnimationFrame(loop);
  }

  // Events
  window.addEventListener("keydown", function (e) {
    if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Space", "Tab"].indexOf(e.code) >= 0) {
      e.preventDefault();
    }
    Audio.unlock();
    keys[e.code] = true;

    if (mode === "title") {
      if (e.code === "Enter" || e.code === "Space") startNewGame();
      if (e.key >= "1" && e.key <= "5") selectHero(HERO_ORDER[Number(e.key) - 1], false);
      return;
    }

    if (e.code === "KeyM") {
      const m = Audio.toggleMute();
      if (btnMute) {
        btnMute.classList.toggle("muted", m);
        btnMute.textContent = m ? "SOUND: OFF" : "SOUND: ON";
      }
      return;
    }

    if (e.code === "KeyP" || e.code === "Escape") {
      if (mode === "playing") {
        mode = "paused";
        setOverlay("pause");
        updateHud();
      } else if (mode === "paused") {
        mode = "playing";
        setOverlay(null);
      }
      return;
    }

    if (mode === "playing" || mode === "paused") {
      if (e.key >= "1" && e.key <= "5") selectHero(HERO_ORDER[Number(e.key) - 1], false);
      else if (e.code === "Tab") cycleHero();
    }
  });

  window.addEventListener("keyup", function (e) {
    keys[e.code] = false;
  });

  // External Bluetooth Controller connect/disconnect handling
  window.addEventListener("gamepadconnected", function (e) {
    activeGamepadConnected = true;
    document.body.classList.add("hide-touch");
    if (btnTouch) btnTouch.classList.remove("active");
    const label = e.gamepad && e.gamepad.id ? "CONTROLLER CONNECTED!" : "BLUETOOTH CONTROLLER CONNECTED!";
    showToast(label);
    Audio.unlock();
  });

  window.addEventListener("gamepaddisconnected", function () {
    activeGamepadConnected = false;
    document.body.classList.remove("hide-touch");
    showToast("CONTROLLER DISCONNECTED");
  });

  // World picker buttons on Title screen
  if (worldPicker) {
    worldPicker.querySelectorAll(".world-pill").forEach(function (btn) {
      btn.addEventListener("click", function () {
        Audio.unlock();
        selectedStartWorld = btn.dataset.world || "1-1";
        syncWorldPicker();
        refreshTitleSaveUI();
        Audio.playSfx("swap");
      });
    });
  }

  // Button wiring
  btnStart.addEventListener("click", startNewGame);
  if (btnContinue) btnContinue.addEventListener("click", continueSavedGame);
  if (btnReel) btnReel.addEventListener("click", function () { Audio.unlock(); toggleReelMode(); });
  if (btnReelToggle) btnReelToggle.addEventListener("click", function () { Audio.unlock(); toggleReelMode(); });
  if (btnSwap) btnSwap.addEventListener("click", function () { Audio.unlock(); cycleHero(); });
  if (btnMute) {
    btnMute.addEventListener("click", function () {
      Audio.unlock();
      const muted = Audio.toggleMute();
      btnMute.classList.toggle("muted", muted);
      btnMute.textContent = muted ? "SOUND: OFF" : "SOUND: ON";
    });
  }
  if (btnTouch) {
    btnTouch.addEventListener("click", function () {
      if (document.body.classList.contains("show-touch")) {
        document.body.classList.remove("show-touch");
        document.body.classList.add("hide-touch");
        btnTouch.classList.remove("active");
      } else if (document.body.classList.contains("hide-touch")) {
        document.body.classList.remove("hide-touch");
        document.body.classList.add("show-touch");
        btnTouch.classList.add("active");
      } else {
        document.body.classList.add("show-touch");
        btnTouch.classList.add("active");
      }
    });
  }
  btnPause.addEventListener("click", function () {
    if (mode === "playing") { mode = "paused"; setOverlay("pause"); updateHud(); }
    else if (mode === "paused") { mode = "playing"; setOverlay(null); }
  });
  btnResume.addEventListener("click", function () { mode = "playing"; setOverlay(null); });
  btnPauseSwap.addEventListener("click", cycleHero);
  btnPauseRestart.addEventListener("click", function () {
    hitCheckpoint = false;
    loadLevel(currentLevelId === "1-1-bonus" ? "1-1" : currentLevelId === "1-2-bonus" ? "1-2" : currentLevelId, { keepPower: false, keepTime: false });
  });
  btnPauseTitle.addEventListener("click", function () {
    saveGameProgress();
    Audio.stopMusic();
    mode = "title";
    refreshTitleSaveUI();
    setOverlay("title");
  });
  btnNextStage.addEventListener("click", function () {
    if (level && level.nextLevel) {
      hitCheckpoint = false;
      loadLevel(level.nextLevel, { keepPower: true, keepTime: false });
    } else {
      startNewGame();
    }
  });
  btnClearTitle.addEventListener("click", function () {
    Audio.stopMusic();
    mode = "title";
    refreshTitleSaveUI();
    setOverlay("title");
  });
  btnRetry.addEventListener("click", startNewGame);
  btnOverTitle.addEventListener("click", function () {
    Audio.stopMusic();
    mode = "title";
    refreshTitleSaveUI();
    setOverlay("title");
  });

  // Multi-touch Pointer Controls with slide-tracking D-pad
  let dpadPointerId = null;
  function updateDpadFromPoint(clientX, clientY) {
    const rect = dpad.getBoundingClientRect();
    const rx = (clientX - rect.left) / rect.width;
    const ry = (clientY - rect.top) / rect.height;
    touch.left = rx < 0.42 && ry < 0.78;
    touch.right = rx > 0.58 && ry < 0.78;
    touch.down = ry > 0.62 && rx > 0.22 && rx < 0.78;
    dpad.querySelector(".dpad-left").classList.toggle("pressed", touch.left);
    dpad.querySelector(".dpad-right").classList.toggle("pressed", touch.right);
    dpad.querySelector(".dpad-down").classList.toggle("pressed", touch.down);
  }
  function clearDpad() {
    touch.left = false; touch.right = false; touch.down = false;
    dpad.querySelectorAll(".dpad-btn").forEach(function (b) { b.classList.remove("pressed"); });
  }
  dpad.addEventListener("pointerdown", function (e) {
    e.preventDefault(); Audio.unlock();
    dpadPointerId = e.pointerId;
    dpad.setPointerCapture(e.pointerId);
    updateDpadFromPoint(e.clientX, e.clientY);
  });
  dpad.addEventListener("pointermove", function (e) {
    if (e.pointerId !== dpadPointerId) return;
    e.preventDefault();
    updateDpadFromPoint(e.clientX, e.clientY);
  });
  dpad.addEventListener("pointerup", function (e) {
    if (e.pointerId !== dpadPointerId) return;
    dpadPointerId = null; clearDpad();
  });
  dpad.addEventListener("pointercancel", function (e) {
    if (e.pointerId !== dpadPointerId) return;
    dpadPointerId = null; clearDpad();
  });

  function bindActionButton(btn, key) {
    let pid = null;
    btn.addEventListener("pointerdown", function (e) {
      e.preventDefault();
      Audio.unlock();
      if (btn.blur) btn.blur();
      pid = e.pointerId;
      try { btn.setPointerCapture(e.pointerId); } catch (err) {}
      touch[key] = true;
      if (key === "jump") touchJumpQueued = true;
      if (key === "action") touchActionQueued = true;
      btn.classList.add("pressed");
    });
    const end = function (e) {
      if (pid !== null && e.pointerId !== undefined && e.pointerId !== pid) return;
      pid = null;
      touch[key] = false;
      btn.classList.remove("pressed");
    };
    btn.addEventListener("pointerup", end);
    btn.addEventListener("pointercancel", end);
    btn.addEventListener("lostpointercapture", end);
  }
  bindActionButton(touchA, "jump");
  bindActionButton(touchB, "action");
  touchSwap.addEventListener("click", function () { Audio.unlock(); cycleHero(); });

  // Read-only debug helper for verifying jump physics
  window.SuperDC.getStats = function () {
    return {
      mode: mode,
      hero: player ? player.heroId : selectedHeroId,
      playerX: player ? player.x : 0,
      playerY: player ? player.y : 0,
      cameraX: cameraX,
      maxStandingJumpPx: (BASE_JUMP_VEL * BASE_JUMP_VEL) / (2 * GRAVITY_RISE_HOLD),
      maxRunningJumpPx: ((BASE_JUMP_VEL + RUN_JUMP_BONUS) * (BASE_JUMP_VEL + RUN_JUMP_BONUS)) / (2 * GRAVITY_RISE_HOLD)
    };
  };

  // Boot title screen with live HD World 1-1 backdrop & restore saved progress
  const initialSave = loadSavedGame();
  if (initialSave) {
    selectedHeroId = initialSave.heroId;
    reelMode = initialSave.reelMode;
  }
  buildHeroGrid();
  syncReelButtons();
  syncWorldPicker();
  refreshTitleSaveUI();
  level = Levels.get("1-1");
  player = createPlayer(selectedHeroId, level.spawn.x, level.spawn.y, false);
  enemies = level.enemies.map(function (e) {
    return {
      type: e.type,
      x: e.x * TILE_SIZE,
      y: e.y * TILE_SIZE,
      w: 14,
      h: 14,
      vx: -34,
      vy: 0,
      active: false,
      state: "walk",
      frame: 0
    };
  });
  mode = "title";
  setOverlay("title");
  updateHud();
  requestAnimationFrame(loop);
})();
