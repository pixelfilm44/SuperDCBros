window.SuperDC = window.SuperDC || {};

(function () {
  function makeCanvas(w, h) {
    const c = document.createElement("canvas");
    c.width = w;
    c.height = h;
    return c;
  }

  function roundRectPath(g, x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    g.beginPath();
    g.moveTo(x + rad, y);
    g.lineTo(x + w - rad, y);
    g.quadraticCurveTo(x + w, y, x + w, y + rad);
    g.lineTo(x + w, y + h - rad);
    g.quadraticCurveTo(x + w, y + h, x + w - rad, y + h);
    g.lineTo(x + rad, y + h);
    g.quadraticCurveTo(x, y + h, x, y + h - rad);
    g.lineTo(x, y + rad);
    g.quadraticCurveTo(x, y, x + rad, y);
    g.closePath();
  }

  // Hero metadata & tuned Justice League stats/powers
  const HERO_ORDER = ["superman", "batman", "wonderwoman", "flash", "greenlantern"];
  const HEROES = {
    superman: {
      id: "superman",
      name: "Superman",
      shortName: "SUPERMAN",
      key: "1",
      color: "#2563eb",
      accent: "#ef4444",
      glow: "#3b82f6",
      powerLabel: "Cape Glide + Heat Vision",
      reelPowerLabel: "Free Flight + Smash Castle",
      runMult: 1.0,
      jumpMult: 1.03,
      doubleJump: false,
      glide: true,
      specialCooldown: 0.42
    },
    batman: {
      id: "batman",
      name: "Batman",
      shortName: "BATMAN",
      key: "2",
      color: "#334155",
      accent: "#facc15",
      glow: "#facc15",
      powerLabel: "Double Jump + Batarang",
      reelPowerLabel: "Batplane Rescue + Batarang",
      runMult: 1.02,
      jumpMult: 1.0,
      doubleJump: true,
      glide: false,
      specialCooldown: 0.36
    },
    wonderwoman: {
      id: "wonderwoman",
      name: "Wonder Woman",
      shortName: "WONDER W.",
      key: "3",
      color: "#dc2626",
      accent: "#f59e0b",
      glow: "#f59e0b",
      powerLabel: "High Leap + Lasso Whip",
      reelPowerLabel: "Super Lasso + Shockwave",
      runMult: 1.04,
      jumpMult: 1.07,
      doubleJump: false,
      glide: false,
      specialCooldown: 0.38
    },
    flash: {
      id: "flash",
      name: "The Flash",
      shortName: "FLASH",
      key: "4",
      color: "#dc2626",
      accent: "#fde047",
      glow: "#ef4444",
      powerLabel: "Super Speed + Dash",
      reelPowerLabel: "Hyper Speed + Stair Zoom",
      runMult: 1.28,
      jumpMult: 1.01,
      doubleJump: false,
      glide: false,
      specialCooldown: 0.85
    },
    greenlantern: {
      id: "greenlantern",
      name: "Green Lantern",
      shortName: "G. LANTERN",
      key: "5",
      color: "#16a34a",
      accent: "#86efac",
      glow: "#22c55e",
      powerLabel: "Ring Blast + Air Bridge",
      reelPowerLabel: "Squash Pipes + Pull Castle",
      runMult: 0.99,
      jumpMult: 1.0,
      doubleJump: false,
      glide: false,
      specialCooldown: 0.36
    }
  };

  // =========================================================================
  // HD PRE-RENDERED ENVIRONMENT TILES (64×64 offscreen -> drawn into 16×16)
  // =========================================================================
  const tiles = {};
  const S = 64;

  function drawStoneWall(g, palette, seed) {
    g.fillStyle = palette.mortar;
    g.fillRect(0, 0, S, S);

    const courses = [
      [{ x: 2, w: 36 }, { x: 40, w: 22 }],
      [{ x: 2, w: 18 }, { x: 22, w: 40 }],
      [{ x: 2, w: 30 }, { x: 34, w: 28 }],
      [{ x: 2, w: 44 }, { x: 48, w: 14 }]
    ];
    const ch = 14;
    for (let r = 0; r < 4; r++) {
      const y = r * 16 + 1;
      courses[r].forEach(function (st, idx) {
        const shade = ((r * 7 + idx * 13 + seed) % 3);
        const grad = g.createLinearGradient(st.x, y, st.x, y + ch);
        grad.addColorStop(0, shade === 0 ? palette.top : palette.topAlt);
        grad.addColorStop(0.5, palette.mid);
        grad.addColorStop(1, palette.bot);
        roundRectPath(g, st.x, y, st.w, ch, 2.5);
        g.fillStyle = grad;
        g.fill();

        // Top specular edge
        g.fillStyle = palette.spec;
        g.fillRect(st.x + 2, y + 1, st.w - 4, 2);

        // Subtle stone grain speckles
        g.fillStyle = "rgba(0,0,0,0.12)";
        g.fillRect(st.x + ((r * 9 + 5) % Math.max(4, st.w - 6)), y + 6, 3, 2);
        g.fillStyle = "rgba(255,255,255,0.1)";
        g.fillRect(st.x + ((r * 11 + 8) % Math.max(4, st.w - 6)), y + 4, 4, 1.5);
      });
    }
  }

  function buildTiles() {
    // 1. Overworld sculpted stone ground
    tiles.ground = makeCanvas(S, S);
    drawStoneWall(tiles.ground.getContext("2d"), {
      mortar: "#3e1a0c",
      top: "#cf6d39",
      topAlt: "#bf602f",
      mid: "#9e4921",
      bot: "#6e2e12",
      spec: "rgba(255,215,175,0.34)"
    }, 1);

    // Overworld grass-capped top ground tile
    tiles.ground_top = makeCanvas(S, S);
    {
      const g = tiles.ground_top.getContext("2d");
      g.drawImage(tiles.ground, 0, 0);

      // Soil lip shadow under turf
      const sh = g.createLinearGradient(0, 14, 0, 26);
      sh.addColorStop(0, "rgba(20, 8, 2, 0.58)");
      sh.addColorStop(1, "rgba(20, 8, 2, 0)");
      g.fillStyle = sh;
      g.fillRect(0, 14, S, 12);

      // Lush emerald turf overhang
      const grassGrad = g.createLinearGradient(0, 0, 0, 18);
      grassGrad.addColorStop(0, "#86efac");
      grassGrad.addColorStop(0.28, "#22c55e");
      grassGrad.addColorStop(0.78, "#15803d");
      grassGrad.addColorStop(1, "#065f46");
      g.fillStyle = grassGrad;
      g.beginPath();
      g.moveTo(0, 0);
      g.lineTo(S, 0);
      g.lineTo(S, 14);
      g.quadraticCurveTo(54, 21, 46, 13);
      g.quadraticCurveTo(37, 22, 29, 14);
      g.quadraticCurveTo(20, 20, 12, 13);
      g.quadraticCurveTo(5, 20, 0, 14);
      g.closePath();
      g.fill();

      // Sunlit top grass blades
      g.fillStyle = "#dcfce7";
      g.fillRect(0, 0, S, 2.5);
      g.fillStyle = "#4ade80";
      for (let x = 2; x < S; x += 8) {
        g.beginPath();
        g.moveTo(x, 6);
        g.lineTo(x + 3, 0);
        g.lineTo(x + 6, 6);
        g.closePath();
        g.fill();
      }
      // Subtle grass outline
      g.strokeStyle = "#052e16";
      g.lineWidth = 1.6;
      g.beginPath();
      g.moveTo(0, 14);
      g.quadraticCurveTo(5, 20, 12, 13);
      g.quadraticCurveTo(20, 20, 29, 14);
      g.quadraticCurveTo(37, 22, 46, 13);
      g.quadraticCurveTo(54, 21, S, 14);
      g.stroke();
    }

    // 2. Underground Metropolis slate-stone ground
    tiles.ground_ug = makeCanvas(S, S);
    drawStoneWall(tiles.ground_ug.getContext("2d"), {
      mortar: "#06111f",
      top: "#336996",
      topAlt: "#28577f",
      mid: "#1b3d5c",
      bot: "#0f2438",
      spec: "rgba(125,211,252,0.3)"
    }, 3);

    tiles.ground_ug_top = makeCanvas(S, S);
    {
      const g = tiles.ground_ug_top.getContext("2d");
      g.drawImage(tiles.ground_ug, 0, 0);
      const lip = g.createLinearGradient(0, 0, 0, 10);
      lip.addColorStop(0, "#7dd3fc");
      lip.addColorStop(0.45, "#0ea5e9");
      lip.addColorStop(1, "#0c4a6e");
      g.fillStyle = lip;
      g.fillRect(0, 0, S, 10);
      g.fillStyle = "rgba(0,0,0,0.45)";
      g.fillRect(0, 10, S, 5);
    }

    // 3. Breakable masonry bricks (Overworld)
    tiles.brick = makeCanvas(S, S);
    {
      const g = tiles.brick.getContext("2d");
      g.fillStyle = "#2d1106";
      g.fillRect(0, 0, S, S);
      const rows = [
        [{ x: 2, w: 28 }, { x: 34, w: 28 }],
        [{ x: 2, w: 12 }, { x: 18, w: 28 }, { x: 50, w: 12 }],
        [{ x: 2, w: 28 }, { x: 34, w: 28 }],
        [{ x: 2, w: 12 }, { x: 18, w: 28 }, { x: 50, w: 12 }]
      ];
      rows.forEach(function (row, r) {
        const y = r * 16 + 2;
        row.forEach(function (b, idx) {
          const grad = g.createLinearGradient(b.x, y, b.x, y + 12);
          grad.addColorStop(0, idx % 2 === 0 ? "#ef8343" : "#e07133");
          grad.addColorStop(0.55, "#b9461a");
          grad.addColorStop(1, "#7c280b");
          roundRectPath(g, b.x, y, b.w, 12, 2);
          g.fillStyle = grad;
          g.fill();
          g.fillStyle = "rgba(255,230,200,0.38)";
          g.fillRect(b.x + 2, y + 1, b.w - 4, 2);
        });
      });
    }

    // Underground reinforced brick
    tiles.brick_ug = makeCanvas(S, S);
    {
      const g = tiles.brick_ug.getContext("2d");
      g.fillStyle = "#040d18";
      g.fillRect(0, 0, S, S);
      const rows = [
        [{ x: 2, w: 28 }, { x: 34, w: 28 }],
        [{ x: 2, w: 12 }, { x: 18, w: 28 }, { x: 50, w: 12 }],
        [{ x: 2, w: 28 }, { x: 34, w: 28 }],
        [{ x: 2, w: 12 }, { x: 18, w: 28 }, { x: 50, w: 12 }]
      ];
      rows.forEach(function (row, r) {
        const y = r * 16 + 2;
        row.forEach(function (b) {
          const grad = g.createLinearGradient(b.x, y, b.x, y + 12);
          grad.addColorStop(0, "#3b82b6");
          grad.addColorStop(0.55, "#1e4e79");
          grad.addColorStop(1, "#102a43");
          roundRectPath(g, b.x, y, b.w, 12, 2);
          g.fillStyle = grad;
          g.fill();
          g.fillStyle = "rgba(186,230,253,0.32)";
          g.fillRect(b.x + 2, y + 1, b.w - 4, 2);
        });
      });
    }

    // 4. Metallic Golden ? Block (4 animated sheen frames)
    tiles.question = [0, 1, 2, 3].map(function (frame) {
      const c = makeCanvas(S, S);
      const g = c.getContext("2d");

      // Outer ink bevel
      roundRectPath(g, 1, 1, S - 2, S - 2, 8);
      g.fillStyle = "#451a03";
      g.fill();

      // Brushed gold gradient plate
      const grad = g.createLinearGradient(0, 4, S, S - 4);
      const pulse = frame === 1 ? "#fef9c3" : frame === 2 ? "#fef08a" : "#fde047";
      grad.addColorStop(0, pulse);
      grad.addColorStop(0.45, "#f59e0b");
      grad.addColorStop(1, "#b45309");
      roundRectPath(g, 4, 4, S - 8, S - 8, 6);
      g.fillStyle = grad;
      g.fill();

      // Moving diagonal sheen band
      g.save();
      roundRectPath(g, 4, 4, S - 8, S - 8, 6);
      g.clip();
      const sx = -18 + frame * 26;
      const sheen = g.createLinearGradient(sx, 0, sx + 20, S);
      sheen.addColorStop(0, "rgba(255,255,255,0)");
      sheen.addColorStop(0.5, "rgba(255,255,255,0.45)");
      sheen.addColorStop(1, "rgba(255,255,255,0)");
      g.fillStyle = sheen;
      g.fillRect(0, 0, S, S);
      g.restore();

      // Inner frame bevel
      roundRectPath(g, 4, 4, S - 8, S - 8, 6);
      g.strokeStyle = "rgba(255,255,255,0.55)";
      g.lineWidth = 2;
      g.stroke();

      // 4 Corner Rivets
      [[11, 11], [53, 11], [11, 53], [53, 53]].forEach(function (pt) {
        g.beginPath();
        g.arc(pt[0], pt[1], 3.2, 0, Math.PI * 2);
        g.fillStyle = "#78350f";
        g.fill();
        g.beginPath();
        g.arc(pt[0] - 0.8, pt[1] - 0.8, 1.5, 0, Math.PI * 2);
        g.fillStyle = "#fef9c3";
        g.fill();
      });

      // Embossed ? symbol
      g.font = "900 39px 'Arial Black', Impact, sans-serif";
      g.textAlign = "center";
      g.textBaseline = "middle";
      g.lineWidth = 7;
      g.strokeStyle = "#451a03";
      g.strokeText("?", 33, 35);
      g.fillStyle = "#fffef2";
      g.fillText("?", 31.5, 33.5);
      return c;
    });

    // 5. Used Block (riveted gunmetal bronze)
    tiles.used = makeCanvas(S, S);
    {
      const g = tiles.used.getContext("2d");
      roundRectPath(g, 1, 1, S - 2, S - 2, 7);
      g.fillStyle = "#1c1917";
      g.fill();
      const grad = g.createLinearGradient(0, 4, 0, S - 4);
      grad.addColorStop(0, "#7c685a");
      grad.addColorStop(0.5, "#57483e");
      grad.addColorStop(1, "#332a24");
      roundRectPath(g, 4, 4, S - 8, S - 8, 5);
      g.fillStyle = grad;
      g.fill();
      g.strokeStyle = "rgba(255,255,255,0.16)";
      g.lineWidth = 2;
      g.stroke();
      [[11, 11], [53, 11], [11, 53], [53, 53]].forEach(function (pt) {
        g.beginPath();
        g.arc(pt[0], pt[1], 2.8, 0, Math.PI * 2);
        g.fillStyle = "#29221d";
        g.fill();
      });
    }

    // 6. Chiseled Pyramid Stair Block (3D chamfered facets)
    tiles.stair = makeCanvas(S, S);
    {
      const g = tiles.stair.getContext("2d");
      roundRectPath(g, 0, 0, S, S, 4);
      g.fillStyle = "#3a1a0d";
      g.fill();
      // Top bevel
      g.fillStyle = "#e08d5a";
      g.beginPath(); g.moveTo(2, 2); g.lineTo(62, 2); g.lineTo(50, 14); g.lineTo(14, 14); g.closePath(); g.fill();
      // Left bevel
      g.fillStyle = "#c96f3e";
      g.beginPath(); g.moveTo(2, 2); g.lineTo(14, 14); g.lineTo(14, 50); g.lineTo(2, 62); g.closePath(); g.fill();
      // Right bevel
      g.fillStyle = "#8a3e1a";
      g.beginPath(); g.moveTo(62, 2); g.lineTo(62, 62); g.lineTo(50, 50); g.lineTo(50, 14); g.closePath(); g.fill();
      // Bottom bevel
      g.fillStyle = "#692c11";
      g.beginPath(); g.moveTo(2, 62); g.lineTo(14, 50); g.lineTo(50, 50); g.lineTo(62, 62); g.closePath(); g.fill();
      // Center face
      const mid = g.createLinearGradient(14, 14, 50, 50);
      mid.addColorStop(0, "#b95c2d");
      mid.addColorStop(1, "#8f3f19");
      g.fillStyle = mid;
      g.fillRect(14, 14, 36, 36);
      g.strokeStyle = "rgba(255,220,185,0.28)";
      g.lineWidth = 2;
      g.strokeRect(14, 14, 36, 36);
    }

    // 7. Glossy Cylindrical Enamel Warp Pipes
    function makePipeSegment(isTop, isLeft) {
      const c = makeCanvas(S, S);
      const g = c.getContext("2d");
      const fullW = S * 2;
      const ox = isLeft ? 0 : -S;

      const grad = g.createLinearGradient(ox, 0, ox + fullW, 0);
      grad.addColorStop(0, "#052e16");
      grad.addColorStop(0.11, "#16a34a");
      grad.addColorStop(0.22, "#bbf7d0");
      grad.addColorStop(0.32, "#4ade80");
      grad.addColorStop(0.55, "#15803d");
      grad.addColorStop(0.84, "#0b4622");
      grad.addColorStop(1, "#042010");

      if (isTop) {
        g.fillStyle = grad;
        g.fillRect(0, 2, S, S - 4);
        // Gloss top lip highlight
        const topRim = g.createLinearGradient(0, 0, 0, 14);
        topRim.addColorStop(0, "rgba(255,255,255,0.42)");
        topRim.addColorStop(1, "rgba(255,255,255,0)");
        g.fillStyle = topRim;
        g.fillRect(0, 2, S, 12);
        // Bottom rim shadow
        g.fillStyle = "rgba(0,0,0,0.45)";
        g.fillRect(0, S - 10, S, 8);
        // Outer ink borders
        g.fillStyle = "#031a0c";
        g.fillRect(0, 0, S, 3);
        g.fillRect(0, S - 3, S, 3);
        if (isLeft) g.fillRect(0, 0, 3, S);
        else g.fillRect(S - 3, 0, 3, S);
      } else {
        const bx = isLeft ? 7 : 0;
        const bw = isLeft ? S - 7 : S - 7;
        g.fillStyle = grad;
        g.fillRect(bx, 0, bw, S);
        // Cast shadow from pipe top overhang
        const drop = g.createLinearGradient(0, 0, 0, 12);
        drop.addColorStop(0, "rgba(0,0,0,0.42)");
        drop.addColorStop(1, "rgba(0,0,0,0)");
        g.fillStyle = drop;
        g.fillRect(bx, 0, bw, 12);
        // Side borders
        g.fillStyle = "#031a0c";
        if (isLeft) g.fillRect(7, 0, 3, S);
        else g.fillRect(S - 10, 0, 3, S);
      }
      return c;
    }

    tiles.pipe_tl = makePipeSegment(true, true);
    tiles.pipe_tr = makePipeSegment(true, false);
    tiles.pipe_bl = makePipeSegment(false, true);
    tiles.pipe_br = makePipeSegment(false, false);

    // 8. Hall of Justice limestone fortress block
    tiles.castle = makeCanvas(S, S);
    {
      const g = tiles.castle.getContext("2d");
      drawStoneWall(g, {
        mortar: "#1e293b",
        top: "#e2e8f0",
        topAlt: "#cbd5e1",
        mid: "#94a3b8",
        bot: "#64748b",
        spec: "rgba(255,255,255,0.45)"
      }, 7);
    }

    // 9. HD 3D-foreshortened golden Justice medallion coin (8 spin frames)
    tiles.coin = [0, 1, 2, 3, 4, 5, 6, 7].map(function (i) {
      const c = makeCanvas(S, S);
      const g = c.getContext("2d");
      const phase = (i / 8) * Math.PI * 2;
      const sx = Math.max(0.16, Math.abs(Math.cos(phase)));
      const rx = 20 * sx;
      const ry = 23;

      g.save();
      g.translate(32, 32);

      // Edge thickness for 3D coin look
      g.fillStyle = "#92400e";
      g.beginPath();
      g.ellipse(sx < 0.7 ? 3 : 2, 0, rx, ry, 0, 0, Math.PI * 2);
      g.fill();

      // Main golden face
      const grad = g.createLinearGradient(-rx, -ry, rx, ry);
      grad.addColorStop(0, "#fef9c3");
      grad.addColorStop(0.35, "#facc15");
      grad.addColorStop(0.75, "#eab308");
      grad.addColorStop(1, "#a16207");
      g.fillStyle = grad;
      g.beginPath();
      g.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2);
      g.fill();
      g.strokeStyle = "#451a03";
      g.lineWidth = 3;
      g.stroke();

      // Inner embossed emblem
      if (sx > 0.35) {
        g.strokeStyle = "#b45309";
        g.lineWidth = 2.5;
        g.beginPath();
        g.ellipse(0, 0, rx * 0.7, ry * 0.72, 0, 0, Math.PI * 2);
        g.stroke();

        // Stylized star/diamond center
        g.fillStyle = "#fef9c3";
        g.beginPath();
        g.moveTo(0, -10);
        g.lineTo(rx * 0.35, 0);
        g.lineTo(0, 10);
        g.lineTo(-rx * 0.35, 0);
        g.closePath();
        g.fill();
      }
      g.restore();
      return c;
    });

    // 10. Powerups (HD 64×64)
    // Super Core (Crimson-Gold armored dome)
    tiles.mushroom = makeCanvas(S, S);
    {
      const g = tiles.mushroom.getContext("2d");
      // Base pedestal
      const stem = g.createLinearGradient(16, 36, 48, 58);
      stem.addColorStop(0, "#fef3c7");
      stem.addColorStop(1, "#d9b382");
      roundRectPath(g, 16, 34, 32, 24, 9);
      g.fillStyle = stem;
      g.fill();
      g.strokeStyle = "#291408";
      g.lineWidth = 3.5;
      g.stroke();

      // Eyes
      g.fillStyle = "#0f172a";
      roundRectPath(g, 24, 41, 4.5, 9, 2); g.fill();
      roundRectPath(g, 35.5, 41, 4.5, 9, 2); g.fill();
      g.fillStyle = "#fff";
      g.fillRect(25, 42.5, 1.8, 3);
      g.fillRect(36.5, 42.5, 1.8, 3);

      // Glossy dome cap
      const cap = g.createRadialGradient(24, 16, 4, 32, 26, 28);
      cap.addColorStop(0, "#ff6b6b");
      cap.addColorStop(0.5, "#dc2626");
      cap.addColorStop(1, "#7f1d1d");
      g.beginPath();
      g.arc(32, 31, 25, Math.PI, 0, false);
      g.quadraticCurveTo(57, 40, 32, 40);
      g.quadraticCurveTo(7, 40, 7, 31);
      g.closePath();
      g.fillStyle = cap;
      g.fill();
      g.strokeStyle = "#291408";
      g.lineWidth = 3.5;
      g.stroke();

      // Golden power emblems on cap
      g.fillStyle = "#fef08a";
      g.beginPath(); g.arc(32, 20, 7, 0, Math.PI * 2); g.fill();
      g.beginPath(); g.ellipse(15, 29, 5, 7, -0.35, 0, Math.PI * 2); g.fill();
      g.beginPath(); g.ellipse(49, 29, 5, 7, 0.35, 0, Math.PI * 2); g.fill();

      // Glossy rim highlight
      g.fillStyle = "rgba(255,255,255,0.45)";
      g.beginPath(); g.ellipse(23, 14, 7, 3.5, -0.45, 0, Math.PI * 2); g.fill();
    }

    // 1-UP Core (Emerald-Silver)
    tiles.oneup = makeCanvas(S, S);
    {
      const g = tiles.oneup.getContext("2d");
      const stem = g.createLinearGradient(16, 36, 48, 58);
      stem.addColorStop(0, "#f0fdf4");
      stem.addColorStop(1, "#bbf7d0");
      roundRectPath(g, 16, 34, 32, 24, 9);
      g.fillStyle = stem;
      g.fill();
      g.strokeStyle = "#052e16";
      g.lineWidth = 3.5;
      g.stroke();
      g.fillStyle = "#052e16";
      roundRectPath(g, 24, 41, 4.5, 9, 2); g.fill();
      roundRectPath(g, 35.5, 41, 4.5, 9, 2); g.fill();

      const cap = g.createRadialGradient(24, 16, 4, 32, 26, 28);
      cap.addColorStop(0, "#86efac");
      cap.addColorStop(0.5, "#16a34a");
      cap.addColorStop(1, "#064e24");
      g.beginPath();
      g.arc(32, 31, 25, Math.PI, 0, false);
      g.quadraticCurveTo(57, 40, 32, 40);
      g.quadraticCurveTo(7, 40, 7, 31);
      g.closePath();
      g.fillStyle = cap;
      g.fill();
      g.strokeStyle = "#052e16";
      g.lineWidth = 3.5;
      g.stroke();

      g.fillStyle = "#dcfce7";
      g.beginPath(); g.arc(32, 20, 7, 0, Math.PI * 2); g.fill();
      g.beginPath(); g.ellipse(15, 29, 5, 7, -0.35, 0, Math.PI * 2); g.fill();
      g.beginPath(); g.ellipse(49, 29, 5, 7, 0.35, 0, Math.PI * 2); g.fill();
    }

    // Solar Crest (Fire Flower)
    tiles.flower = makeCanvas(S, S);
    {
      const g = tiles.flower.getContext("2d");
      // Stem & leaves
      g.strokeStyle = "#052e16";
      g.lineWidth = 9;
      g.beginPath(); g.moveTo(32, 32); g.lineTo(32, 58); g.stroke();
      g.strokeStyle = "#22c55e";
      g.lineWidth = 5;
      g.beginPath(); g.moveTo(32, 32); g.lineTo(32, 58); g.stroke();

      [[-1, -0.35], [1, 0.35]].forEach(function (d) {
        g.save();
        g.translate(32 + d[0] * 12, 47);
        g.rotate(d[1]);
        g.fillStyle = "#22c55e";
        g.beginPath(); g.ellipse(0, 0, 12, 6, 0, 0, Math.PI * 2); g.fill();
        g.strokeStyle = "#052e16"; g.lineWidth = 3; g.stroke();
        g.restore();
      });

      // Radiant sun petals
      const fg = g.createRadialGradient(32, 22, 4, 32, 22, 22);
      fg.addColorStop(0, "#ffffff");
      fg.addColorStop(0.32, "#fef08a");
      fg.addColorStop(0.68, "#f97316");
      fg.addColorStop(1, "#dc2626");
      g.fillStyle = fg;
      g.beginPath(); g.ellipse(32, 22, 23, 16, 0, 0, Math.PI * 2); g.fill();
      g.strokeStyle = "#451a03"; g.lineWidth = 3.5; g.stroke();

      g.fillStyle = "#fef9c3";
      g.beginPath(); g.ellipse(32, 22, 13, 8, 0, 0, Math.PI * 2); g.fill();
      g.fillStyle = "#1e293b";
      g.fillRect(26, 18, 3, 7);
      g.fillRect(35, 18, 3, 7);
    }

    // Justice Star
    tiles.star = makeCanvas(S, S);
    {
      const g = tiles.star.getContext("2d");
      g.save();
      g.translate(32, 33);
      g.beginPath();
      for (let i = 0; i < 10; i++) {
        const ang = (i * Math.PI) / 5 - Math.PI / 2;
        const r = i % 2 === 0 ? 27 : 12.5;
        const px = Math.cos(ang) * r;
        const py = Math.sin(ang) * r;
        if (i === 0) g.moveTo(px, py);
        else g.lineTo(px, py);
      }
      g.closePath();
      const sg = g.createRadialGradient(-6, -8, 3, 0, 0, 28);
      sg.addColorStop(0, "#ffffff");
      sg.addColorStop(0.3, "#fef08a");
      sg.addColorStop(0.75, "#f59e0b");
      sg.addColorStop(1, "#b45309");
      g.fillStyle = sg;
      g.fill();
      g.strokeStyle = "#451a03";
      g.lineWidth = 3.5;
      g.lineJoin = "round";
      g.stroke();

      // Expressive eyes
      g.fillStyle = "#1e293b";
      roundRectPath(g, -7, -6, 4.5, 10, 2); g.fill();
      roundRectPath(g, 2.5, -6, 4.5, 10, 2); g.fill();
      g.fillStyle = "#fff";
      g.fillRect(-6, -4.5, 1.8, 3);
      g.fillRect(3.5, -4.5, 1.8, 3);
      g.restore();
    }

    // 11. Enemies (HD 64×64 and 64×96)
    // Parademon-Goomba (2 walk frames + flat)
    function makeGoomba(step) {
      const c = makeCanvas(S, S);
      const g = c.getContext("2d");
      // Feet
      const lOff = step === 0 ? -4 : 4;
      const rOff = -lOff;
      [
        { x: 14 + lOff, y: 48 },
        { x: 34 + rOff, y: 48 }
      ].forEach(function (f) {
        roundRectPath(g, f.x, f.y, 16, 12, 5);
        g.fillStyle = "#1e293b";
        g.fill();
        g.strokeStyle = "#090b10";
        g.lineWidth = 3;
        g.stroke();
      });

      // Armored torso
      const body = g.createLinearGradient(18, 34, 46, 52);
      body.addColorStop(0, "#94a3b8");
      body.addColorStop(1, "#475569");
      roundRectPath(g, 18, 36, 28, 17, 7);
      g.fillStyle = body;
      g.fill();
      g.strokeStyle = "#0f172a";
      g.lineWidth = 3;
      g.stroke();

      // Domed Parademon helmet head
      const head = g.createRadialGradient(24, 16, 4, 32, 24, 28);
      head.addColorStop(0, "#a78bfa");
      head.addColorStop(0.5, "#6d28d9");
      head.addColorStop(1, "#3b0764");
      g.beginPath();
      g.moveTo(7, 36);
      g.quadraticCurveTo(10, 6, 32, 6);
      g.quadraticCurveTo(54, 6, 57, 36);
      g.quadraticCurveTo(32, 43, 7, 36);
      g.closePath();
      g.fillStyle = head;
      g.fill();
      g.strokeStyle = "#140729";
      g.lineWidth = 3.5;
      g.stroke();

      // Curved horns
      [[-1, 16], [1, 48]].forEach(function (h) {
        g.fillStyle = "#cbd5e1";
        g.beginPath();
        g.moveTo(h[1], 14);
        g.lineTo(h[1] + h[0] * 10, 3);
        g.lineTo(h[1] + h[0] * 3, 18);
        g.closePath();
        g.fill();
        g.strokeStyle = "#0f172a"; g.lineWidth = 2.5; g.stroke();
      });

      // Fierce glowing goggles
      [[17, 22, 11, 10, 0.2], [36, 22, 11, 10, -0.2]].forEach(function (ey) {
        g.save();
        g.translate(ey[0] + ey[2] / 2, ey[1] + ey[3] / 2);
        g.rotate(ey[4]);
        roundRectPath(g, -ey[2] / 2, -ey[3] / 2, ey[2], ey[3], 3);
        g.fillStyle = "#fef08a";
        g.fill();
        g.strokeStyle = "#140729"; g.lineWidth = 2.8; g.stroke();
        g.fillStyle = "#dc2626";
        g.beginPath(); g.arc(0, 1, 2.5, 0, Math.PI * 2); g.fill();
        g.restore();
      });

      // Gloss highlight
      g.fillStyle = "rgba(255,255,255,0.28)";
      g.beginPath(); g.ellipse(25, 13, 8, 3, -0.35, 0, Math.PI * 2); g.fill();
      return c;
    }

    tiles.goomba = [makeGoomba(0), makeGoomba(1)];
    tiles.goomba_flat = makeCanvas(S, S);
    {
      const g = tiles.goomba_flat.getContext("2d");
      roundRectPath(g, 4, 42, 56, 17, 8);
      const grad = g.createLinearGradient(0, 42, 0, 59);
      grad.addColorStop(0, "#7c3aed");
      grad.addColorStop(1, "#2e1065");
      g.fillStyle = grad;
      g.fill();
      g.strokeStyle = "#140729"; g.lineWidth = 3; g.stroke();
      g.fillStyle = "#fef08a";
      g.fillRect(15, 48, 12, 4);
      g.fillRect(37, 48, 12, 4);
    }

    // LexCorp Koopa (64×96) + Shell (64×64)
    function makeKoopa(step) {
      const c = makeCanvas(S, 96);
      const g = c.getContext("2d");
      const legOff = step === 0 ? -5 : 5;

      // Armored boots
      [18 + legOff, 34 - legOff].forEach(function (lx) {
        roundRectPath(g, lx, 74, 15, 16, 5);
        g.fillStyle = "#eab308";
        g.fill();
        g.strokeStyle = "#142214"; g.lineWidth = 3; g.stroke();
        g.fillStyle = "#fef9c3"; g.fillRect(lx + 3, 77, 7, 3);
      });

      // Purple-emerald power shell on back
      const shell = g.createRadialGradient(28, 48, 6, 34, 54, 24);
      shell.addColorStop(0, "#c084fc");
      shell.addColorStop(0.5, "#7e22ce");
      shell.addColorStop(1, "#3b0764");
      g.beginPath();
      g.ellipse(36, 56, 19, 23, 0.15, 0, Math.PI * 2);
      g.fillStyle = shell;
      g.fill();
      g.strokeStyle = "#1e1b4b"; g.lineWidth = 3.5; g.stroke();

      // Glowing green LexCorp trim
      g.strokeStyle = "#4ade80";
      g.lineWidth = 3;
      g.beginPath(); g.ellipse(37, 56, 11, 14, 0.15, 0, Math.PI * 2); g.stroke();

      // Front green armored chest
      roundRectPath(g, 18, 44, 22, 30, 8);
      const chest = g.createLinearGradient(18, 44, 40, 44);
      chest.addColorStop(0, "#4ade80");
      chest.addColorStop(1, "#15803d");
      g.fillStyle = chest;
      g.fill();
      g.strokeStyle = "#052e16"; g.lineWidth = 3; g.stroke();

      // Helmeted head facing left
      const head = g.createRadialGradient(22, 22, 3, 24, 26, 18);
      head.addColorStop(0, "#86efac");
      head.addColorStop(0.6, "#16a34a");
      head.addColorStop(1, "#064e24");
      g.beginPath();
      g.ellipse(24, 27, 16, 15, -0.1, 0, Math.PI * 2);
      g.fillStyle = head;
      g.fill();
      g.strokeStyle = "#052e16"; g.lineWidth = 3.2; g.stroke();

      // Glowing LexCorp visor eye
      roundRectPath(g, 10, 21, 16, 9, 4);
      g.fillStyle = "#0f172a"; g.fill();
      g.fillStyle = "#a855f7";
      roundRectPath(g, 12, 23, 11, 5, 2); g.fill();
      g.fillStyle = "#f5d0fe";
      g.fillRect(13, 24, 4, 2);
      return c;
    }

    tiles.koopa = [makeKoopa(0), makeKoopa(1)];
    tiles.shell = makeCanvas(S, S);
    {
      const g = tiles.shell.getContext("2d");
      const sh = g.createRadialGradient(24, 24, 5, 32, 34, 28);
      sh.addColorStop(0, "#d8b4fe");
      sh.addColorStop(0.45, "#9333ea");
      sh.addColorStop(1, "#3b0764");
      g.beginPath();
      g.ellipse(32, 36, 26, 21, 0, 0, Math.PI * 2);
      g.fillStyle = sh;
      g.fill();
      g.strokeStyle = "#1e1b4b"; g.lineWidth = 4; g.stroke();

      // Metallic bottom rim
      roundRectPath(g, 6, 42, 52, 13, 6);
      const rim = g.createLinearGradient(0, 42, 0, 55);
      rim.addColorStop(0, "#fef08a");
      rim.addColorStop(1, "#ca8a04");
      g.fillStyle = rim;
      g.fill();
      g.strokeStyle = "#451a03"; g.lineWidth = 3; g.stroke();

      // Hex core stripe
      g.strokeStyle = "#4ade80"; g.lineWidth = 3;
      g.beginPath(); g.ellipse(32, 30, 13, 10, 0, 0, Math.PI * 2); g.stroke();
      g.fillStyle = "rgba(255,255,255,0.35)";
      g.beginPath(); g.ellipse(22, 22, 7, 3.5, -0.4, 0, Math.PI * 2); g.fill();
    }

    // Ivy Chomper Piranha (64×96)
    function makePiranha(open) {
      const c = makeCanvas(S, 96);
      const g = c.getContext("2d");
      // Vine stalk
      const stalk = g.createLinearGradient(25, 0, 39, 0);
      stalk.addColorStop(0, "#052e16");
      stalk.addColorStop(0.4, "#22c55e");
      stalk.addColorStop(1, "#14532d");
      g.fillStyle = stalk;
      g.fillRect(26, 36, 12, 56);
      g.strokeStyle = "#052e16"; g.lineWidth = 2.5; g.strokeRect(26, 36, 12, 56);

      // Leaves
      [[-1, -0.5], [1, 0.5]].forEach(function (lf) {
        g.save();
        g.translate(32 + lf[0] * 14, 56);
        g.rotate(lf[1]);
        g.fillStyle = "#16a34a";
        g.beginPath(); g.ellipse(0, 0, 15, 7, 0, 0, Math.PI * 2); g.fill();
        g.strokeStyle = "#052e16"; g.lineWidth = 3; g.stroke();
        g.restore();
      });

      // Crimson head bulb
      const hd = g.createRadialGradient(22, 18, 4, 32, 26, 26);
      hd.addColorStop(0, "#fb7185");
      hd.addColorStop(0.5, "#dc2626");
      hd.addColorStop(1, "#7f1d1d");
      g.fillStyle = hd;
      g.beginPath(); g.arc(32, 26, 23, 0, Math.PI * 2); g.fill();
      g.strokeStyle = "#2b0a0a"; g.lineWidth = 3.5; g.stroke();

      // Spots
      g.fillStyle = "#fef2f2";
      [[18, 30, 4], [46, 30, 4], [24, 40, 3], [40, 40, 3]].forEach(function (sp) {
        g.beginPath(); g.arc(sp[0], sp[1], sp[2], 0, Math.PI * 2); g.fill();
      });

      // Snapping mouth & fangs
      const jawOpen = open ? 15 : 5;
      g.fillStyle = "#1c0a0a";
      g.beginPath();
      g.moveTo(14, 22 - jawOpen * 0.6);
      g.quadraticCurveTo(32, 18, 50, 22 - jawOpen * 0.6);
      g.lineTo(32, 26 + jawOpen * 0.4);
      g.closePath();
      g.fill();

      // White teeth
      g.fillStyle = "#fff";
      for (let tx = 18; tx <= 42; tx += 8) {
        g.beginPath();
        g.moveTo(tx, 18);
        g.lineTo(tx + 3, 25);
        g.lineTo(tx + 6, 18);
        g.closePath();
        g.fill();
      }
      return c;
    }

    tiles.piranha = [makePiranha(true), makePiranha(false)];

    // Metallic Batarang (4 smooth spin frames)
    tiles.batarang = [0, 1, 2, 3].map(function (i) {
      const c = makeCanvas(S, S);
      const g = c.getContext("2d");
      g.save();
      g.translate(32, 32);
      g.rotate((i * Math.PI) / 2);
      const metal = g.createLinearGradient(-26, -12, 26, 12);
      metal.addColorStop(0, "#64748b");
      metal.addColorStop(0.5, "#0f172a");
      metal.addColorStop(1, "#334155");
      g.fillStyle = metal;
      g.beginPath();
      g.moveTo(0, -10);
      g.lineTo(6, -18);
      g.lineTo(10, -8);
      g.quadraticCurveTo(22, -16, 28, -4);
      g.quadraticCurveTo(18, 4, 12, 12);
      g.quadraticCurveTo(6, 4, 0, 14);
      g.quadraticCurveTo(-6, 4, -12, 12);
      g.quadraticCurveTo(-18, 4, -28, -4);
      g.quadraticCurveTo(-22, -16, -10, -8);
      g.lineTo(-6, -18);
      g.closePath();
      g.fill();
      g.strokeStyle = "#facc15";
      g.lineWidth = 2.6;
      g.stroke();
      g.restore();
      return c;
    });
  }

  // =========================================================================
  // HD ARTICULATED JUSTICE LEAGUE HERO RENDERER (cel-shaded + ink + cape)
  // =========================================================================
  const HERO_PAL = {
    superman: { suit: "#2563eb", suitDark: "#1d4ed8", suitHi: "#60a5fa", accent: "#dc2626", belt: "#facc15", skin: "#f6c6a2", hair: "#111827", cape: "#dc2626", capeDark: "#991b1b", boot: "#dc2626", eye: "#1d4ed8" },
    batman: { suit: "#475569", suitDark: "#1e293b", suitHi: "#94a3b8", accent: "#0f172a", belt: "#facc15", skin: "#f2c6a6", hair: "#0b1120", cape: "#0f172a", capeDark: "#020617", boot: "#0f172a", eye: "#f8fafc" },
    wonderwoman: { suit: "#dc2626", suitDark: "#991b1b", suitHi: "#fb7185", accent: "#1d4ed8", belt: "#facc15", skin: "#f3c09a", hair: "#0f172a", cape: null, capeDark: null, boot: "#dc2626", eye: "#1d4ed8" },
    flash: { suit: "#dc2626", suitDark: "#991b1b", suitHi: "#f87171", accent: "#fde047", belt: "#fde047", skin: "#f5c4a0", hair: "#dc2626", cape: null, capeDark: null, boot: "#fde047", eye: "#ffffff" },
    greenlantern: { suit: "#16a34a", suitDark: "#14532d", suitHi: "#4ade80", accent: "#0f172a", belt: "#16a34a", skin: "#f2be96", hair: "#3b2314", cape: null, capeDark: null, boot: "#16a34a", eye: "#f0fdf4" }
  };

  function drawHeroArt(g, heroId, opts) {
    const p = HERO_PAL[heroId] || HERO_PAL.superman;
    const isTall = !!opts.tall;
    const isPowered = !!opts.powered;
    const pose = opts.pose || "idle";
    const t = opts.time || 0;
    const speed = opts.speed || 0;
    const gliding = !!opts.gliding;
    const heat = !!opts.heat;

    const H = isTall ? 24 : 18;
    const bodyScaleY = isTall ? 1.0 : 0.78;
    const ink = "#0b0f1c";

    g.save();
    g.lineJoin = "round";
    g.lineCap = "round";

    // Subtle powered golden-hero aura
    if (isPowered) {
      g.save();
      g.globalCompositeOperation = "lighter";
      const auraCol = heroId === "greenlantern" ? "rgba(74,222,128,0.34)" :
                      heroId === "flash" ? "rgba(253,224,71,0.38)" :
                      "rgba(251,191,36,0.34)";
      const rad = g.createRadialGradient(0, -H * 0.55, 2, 0, -H * 0.55, 16);
      rad.addColorStop(0, auraCol);
      rad.addColorStop(1, "rgba(255,255,255,0)");
      g.fillStyle = rad;
      g.beginPath();
      g.arc(0, -H * 0.55, 16, 0, Math.PI * 2);
      g.fill();
      g.restore();
    }

    // Dynamic articulated angles
    let legA = 0, legB = 0, armF = 0, armB = 0, bob = 0, lean = 0;
    if (pose === "run") {
      const s = Math.sin(opts.phase || 0);
      legA = s * 0.68;
      legB = -s * 0.68;
      armF = -s * 0.62;
      armB = s * 0.62;
      bob = -Math.abs(Math.cos(opts.phase || 0)) * 1.4;
      lean = 0.14;
    } else if (pose === "jump") {
      legA = -0.55;
      legB = 0.42;
      armF = -1.15;
      armB = 0.5;
      lean = gliding ? 0.34 : 0.12;
    } else if (pose === "skid") {
      legA = 0.45;
      legB = -0.3;
      armF = -0.4;
      lean = -0.18;
    } else if (pose === "dash") {
      legA = -0.8;
      legB = 0.7;
      armF = -0.9;
      armB = 0.9;
      lean = 0.38;
    } else if (pose === "fly") {
      legA = 0.14;
      legB = -0.06;
      armF = -1.62;
      armB = 0.32;
      lean = 1.24;
      bob = Math.sin(t * 9) * 1.1;
    } else if (pose === "crouch") {
      legA = 0.72;
      legB = -0.58;
      armF = 0.42;
      armB = -0.25;
      lean = 0.24;
      bob = 1.2;
    } else {
      bob = Math.sin(t * 3.2) * 0.35;
    }

    g.translate(0, bob);
    g.rotate(lean);
    g.scale(pose === "crouch" ? 1.06 : 1, pose === "crouch" ? bodyScaleY * 0.72 : bodyScaleY);

    // 1. Dynamic billowing cloth Cape (Superman & Batman)
    if (p.cape) {
      const wave = Math.sin(t * (speed > 20 || pose === "jump" ? 16 : 5.5)) * 2.2;
      const capeLen = gliding ? 18 : 11 + Math.min(8, speed * 0.045);
      g.beginPath();
      g.moveTo(-2.5, -14.5);
      g.quadraticCurveTo(-capeLen * 0.65, -10 + wave, -capeLen, gliding ? -14 + wave * 0.6 : -3 + wave);
      if (heroId === "batman") {
        // Scalloped bat-cape edge
        g.lineTo(-capeLen + 3.5, -1 + wave * 0.4);
        g.lineTo(-capeLen + 6.5, -3 + wave * 0.3);
        g.lineTo(-2.5, -6);
      } else {
        g.lineTo(-capeLen + 2, -1 + wave * 0.5);
        g.lineTo(-2, -6);
      }
      g.closePath();
      const cg = g.createLinearGradient(-capeLen, -14, 0, -2);
      cg.addColorStop(0, p.capeDark);
      cg.addColorStop(1, p.cape);
      g.fillStyle = cg;
      g.fill();
      g.strokeStyle = ink;
      g.lineWidth = 0.9;
      g.stroke();
    }

    // 2. Back arm
    g.save();
    g.translate(0, -13);
    g.rotate(armB);
    g.fillStyle = heroId === "wonderwoman" ? p.skin : p.suitDark;
    g.strokeStyle = ink;
    g.lineWidth = 0.9;
    roundRectPath(g, -1.6, 0, 3.2, 6.2, 1.5);
    g.fill(); g.stroke();
    g.restore();

    // 3. Back leg + boot
    g.save();
    g.translate(-1.2, -7.2);
    g.rotate(legB);
    g.fillStyle = heroId === "wonderwoman" ? p.skin : p.suitDark;
    g.strokeStyle = ink; g.lineWidth = 0.9;
    roundRectPath(g, -1.7, 0, 3.5, 5.2, 1.2); g.fill(); g.stroke();
    g.fillStyle = p.boot;
    roundRectPath(g, -1.8, 3.6, 4.4, 3.8, 1.3); g.fill(); g.stroke();
    g.restore();

    // 4. Front leg + boot
    g.save();
    g.translate(1.2, -7.2);
    g.rotate(legA);
    g.fillStyle = heroId === "wonderwoman" ? p.skin : p.suit;
    g.strokeStyle = ink; g.lineWidth = 0.9;
    roundRectPath(g, -1.8, 0, 3.7, 5.2, 1.3); g.fill(); g.stroke();
    g.fillStyle = p.boot;
    roundRectPath(g, -1.9, 3.6, 4.8, 3.8, 1.3); g.fill(); g.stroke();
    if (heroId === "wonderwoman") {
      g.fillStyle = "#fff"; g.fillRect(-0.5, 4.1, 1.1, 3.0);
    }
    g.restore();

    // 5. Torso (sculpted cel-shaded hero chest)
    const torsoG = g.createLinearGradient(-4, -15, 5, -7);
    torsoG.addColorStop(0, p.suitHi);
    torsoG.addColorStop(0.5, p.suit);
    torsoG.addColorStop(1, p.suitDark);
    g.fillStyle = isPowered && heroId === "superman" ? "#fef08a" : torsoG;
    g.strokeStyle = ink;
    g.lineWidth = 1.0;
    roundRectPath(g, -4.4, -15.2, 8.8, 8.8, 2.8);
    g.fill(); g.stroke();

    // Trunks / Skirt
    g.fillStyle = p.accent;
    roundRectPath(g, -4.4, -8.8, 8.8, heroId === "wonderwoman" ? 4.4 : 2.9, 1.2);
    g.fill(); g.stroke();
    if (heroId === "wonderwoman") {
      g.fillStyle = "#fff";
      g.fillRect(-2.5, -7.6, 1.2, 1.2);
      g.fillRect(0.6, -6.8, 1.2, 1.2);
      g.fillRect(2.1, -7.8, 1.0, 1.0);
    }

    // Belt
    g.fillStyle = p.belt;
    g.fillRect(-4.2, -9.8, 8.4, 1.7);
    if (heroId === "batman") {
      g.fillStyle = "#b45309";
      g.fillRect(-2.8, -9.8, 1.1, 1.7);
      g.fillRect(1.6, -9.8, 1.1, 1.7);
    }

    // Iconic Chest Emblem
    if (heroId === "superman") {
      g.fillStyle = "#facc15";
      g.beginPath(); g.moveTo(0.8, -14.2); g.lineTo(3.6, -12.6); g.lineTo(0.8, -10.4); g.lineTo(-2, -12.6); g.closePath(); g.fill();
      g.strokeStyle = "#dc2626"; g.lineWidth = 0.85; g.stroke();
      g.fillStyle = "#dc2626";
      g.fillRect(-0.2, -13.1, 2.0, 1.6);
    } else if (heroId === "batman") {
      g.fillStyle = "#facc15";
      g.beginPath(); g.ellipse(0.8, -12.4, 2.8, 1.6, 0, 0, Math.PI * 2); g.fill();
      g.fillStyle = "#0f172a";
      g.fillRect(-1.0, -12.9, 3.6, 1.1);
    } else if (heroId === "flash") {
      g.fillStyle = "#fff";
      g.beginPath(); g.arc(0.8, -12.4, 2.2, 0, Math.PI * 2); g.fill();
      g.fillStyle = "#facc15";
      g.beginPath(); g.moveTo(1.2, -14.2); g.lineTo(-0.3, -12.3); g.lineTo(1.0, -12.3); g.lineTo(0.2, -10.4); g.strokeStyle = "#b45309"; g.lineWidth = 0.4; g.stroke(); g.fill();
    } else if (heroId === "greenlantern") {
      g.fillStyle = "#0f172a";
      g.fillRect(-4, -14.4, 8, 1.6);
      g.fillStyle = "#ffffff";
      g.beginPath(); g.arc(0.8, -12.2, 2.2, 0, Math.PI * 2); g.fill();
      g.strokeStyle = "#16a34a"; g.lineWidth = 0.8; g.stroke();
    } else if (heroId === "wonderwoman") {
      g.fillStyle = "#facc15";
      g.beginPath(); g.moveTo(-2.5, -14.2); g.lineTo(0.8, -13.1); g.lineTo(3.8, -14.2); g.lineTo(3.2, -12.7); g.lineTo(0.8, -11.9); g.lineTo(-1.8, -12.7); g.closePath(); g.fill();
    }

    // 6. Front arm + iconic gauntlets/ring
    g.save();
    g.translate(1.2, -13.2);
    g.rotate(armF);
    g.fillStyle = heroId === "wonderwoman" ? p.skin : p.suit;
    g.strokeStyle = ink; g.lineWidth = 0.9;
    roundRectPath(g, -1.5, 0, 3.3, 6.2, 1.5); g.fill(); g.stroke();
    if (heroId === "wonderwoman") {
      g.fillStyle = "#facc15";
      g.fillRect(-1.5, 3.2, 3.3, 2.1);
    } else if (heroId === "greenlantern") {
      // Glowing emerald ring fist
      g.fillStyle = "#4ade80";
      g.beginPath(); g.arc(0.4, 5.8, 2.0, 0, Math.PI * 2); g.fill();
      g.save();
      g.globalCompositeOperation = "lighter";
      g.fillStyle = "rgba(74,222,128,0.6)";
      g.beginPath(); g.arc(0.4, 5.8, 4.2, 0, Math.PI * 2); g.fill();
      g.restore();
    }
    g.restore();

    // 7. Head + Mask / Hair / Cowl / Tiara
    g.save();
    g.translate(0.4, -19.2);

    // Flowing hair behind Wonder Woman
    if (heroId === "wonderwoman") {
      const hw = Math.sin(t * 7) * 1.2;
      g.fillStyle = "#0f172a";
      g.beginPath();
      g.moveTo(-1, -3);
      g.quadraticCurveTo(-7.5, 0, -6.5 + hw, 7.5);
      g.lineTo(-1.5, 5);
      g.closePath();
      g.fill();
      g.strokeStyle = ink; g.lineWidth = 0.85; g.stroke();
    }

    // Face
    g.fillStyle = p.skin;
    g.strokeStyle = ink; g.lineWidth = 1.0;
    g.beginPath();
    g.arc(0, 0, 4.9, 0, Math.PI * 2);
    g.fill(); g.stroke();

    if (heroId === "batman") {
      // Midnight cowl with sharp bat ears
      g.fillStyle = "#0f172a";
      g.beginPath();
      g.arc(0, -0.5, 5.1, Math.PI * 0.88, Math.PI * 2.12);
      g.lineTo(5.0, 0.8);
      g.lineTo(1.2, 0.6);
      g.lineTo(0.2, 2.2);
      g.lineTo(-1.4, 0.6);
      g.lineTo(-5.0, 1.5);
      g.closePath();
      g.fill(); g.stroke();
      // Sharp bat ears
      g.beginPath(); g.moveTo(-4.2, -3.5); g.lineTo(-4.8, -8.5); g.lineTo(-1.6, -4.5); g.closePath(); g.fill(); g.stroke();
      g.beginPath(); g.moveTo(0.6, -4.6); g.lineTo(2.4, -8.5); g.lineTo(3.8, -3.8); g.closePath(); g.fill(); g.stroke();
      // Glowing white eye slit
      g.fillStyle = "#f8fafc";
      g.beginPath(); g.moveTo(0.8, -1.6); g.lineTo(4.0, -2.0); g.lineTo(3.6, -0.5); g.closePath(); g.fill();
    } else if (heroId === "flash") {
      // Aerodynamic crimson cowl + golden ear wings
      g.fillStyle = "#dc2626";
      g.beginPath();
      g.arc(0, -0.5, 5.1, Math.PI * 0.72, Math.PI * 2.08);
      g.lineTo(5.0, 0.5);
      g.lineTo(0.8, 0.7);
      g.lineTo(-0.5, 2.2);
      g.lineTo(-4.8, 2.0);
      g.closePath();
      g.fill(); g.stroke();
      // Ear lightning wing
      g.fillStyle = "#fde047";
      g.beginPath(); g.moveTo(-1.8, -1.0); g.lineTo(-6.2, -3.8); g.lineTo(-3.2, -0.5); g.lineTo(-5.4, 0.6); g.lineTo(-1.4, 1.0); g.closePath(); g.fill();
      g.strokeStyle = "#92400e"; g.lineWidth = 0.5; g.stroke();
      // White glowing eye
      g.fillStyle = "#ffffff";
      g.fillRect(1.5, -1.8, 2.4, 1.6);
    } else if (heroId === "superman") {
      // Sculpted dark hair + iconic forehead curl
      g.fillStyle = "#111827";
      g.beginPath();
      g.arc(0, -1.3, 5.0, Math.PI * 0.92, Math.PI * 2.02);
      g.quadraticCurveTo(2, -3.8, -1.5, -3.2);
      g.quadraticCurveTo(-4.6, -2.5, -4.8, 0.5);
      g.closePath();
      g.fill(); g.stroke();
      // Forehead curl
      g.strokeStyle = "#111827"; g.lineWidth = 1.0;
      g.beginPath(); g.arc(2.5, -2.5, 1.1, -0.5, Math.PI * 1.1); g.stroke();
      // Eyes (blazing Kryptonite green during Heat Vision!)
      g.fillStyle = heat ? "#22c55e" : "#0f172a";
      g.fillRect(1.4, -1.2, 1.8, 1.7);
      if (heat) {
        g.fillStyle = "#dcfce7";
        g.fillRect(1.7, -0.9, 1.0, 1.0);
      }
    } else if (heroId === "wonderwoman") {
      // Hair crown + Golden Tiara with red star
      g.fillStyle = "#0f172a";
      g.beginPath();
      g.arc(0, -1.4, 5.1, Math.PI * 0.9, Math.PI * 2.05);
      g.closePath();
      g.fill(); g.stroke();
      g.fillStyle = "#facc15";
      g.beginPath(); g.moveTo(-4.6, -2.1); g.lineTo(1.2, -3.8); g.lineTo(5.0, -2.1); g.lineTo(4.8, -1.0); g.lineTo(-4.6, -1.0); g.closePath(); g.fill();
      g.strokeStyle = "#78350f"; g.lineWidth = 0.6; g.stroke();
      g.fillStyle = "#dc2626";
      g.beginPath(); g.arc(1.2, -2.5, 0.95, 0, Math.PI * 2); g.fill();
      // Eye
      g.fillStyle = "#1e3a8a";
      g.fillRect(1.4, -0.4, 1.7, 1.6);
    } else if (heroId === "greenlantern") {
      // Brown swept hair + emerald domino mask
      g.fillStyle = "#3b2314";
      g.beginPath();
      g.arc(0, -1.5, 5.0, Math.PI * 0.9, Math.PI * 2.08);
      g.closePath();
      g.fill(); g.stroke();
      g.fillStyle = "#16a34a";
      roundRectPath(g, -2.2, -2.2, 6.8, 2.7, 1.1);
      g.fill();
      g.strokeStyle = "#052e16"; g.lineWidth = 0.7; g.stroke();
      g.fillStyle = "#f0fdf4";
      g.fillRect(1.2, -1.5, 2.4, 1.3);
    }

    // Subtle heroic smile/jaw line
    g.strokeStyle = "#7c3f26";
    g.lineWidth = 0.6;
    g.beginPath();
    g.moveTo(1.6, 2.2);
    g.lineTo(3.2, 1.9);
    g.stroke();

    g.restore(); // head
    g.restore(); // root
  }

  function drawHero(ctx, player, animTime) {
    const isTall = player.power > 0;
    const speed = Math.abs(player.vx);
    let pose = "idle";
    if (player.flying) pose = "fly";
    else if (player.dashTimer > 0) pose = "dash";
    else if (player.crouching) pose = "crouch";
    else if (!player.onGround) pose = "jump";
    else if (speed > 8) pose = "run";

    const footX = Math.floor(player.x + player.w / 2);
    const footY = Math.floor(player.y + player.h - (player.flying ? 4 : 0));

    ctx.save();
    ctx.translate(footX, footY);
    ctx.scale(player.facing * (player.scaleX || 1), player.scaleY || 1);
    drawHeroArt(ctx, player.heroId, {
      tall: isTall,
      powered: player.power >= 2 || (player.starTimer > 0 && Math.floor(animTime * 14) % 2 === 0),
      pose: pose,
      phase: player.runFrame * 2.2,
      time: animTime,
      speed: player.flying ? 180 : speed,
      gliding: player.gliding || player.flying,
      heat: player.heatTimer > 0
    });
    ctx.restore();
  }

  // =========================================================================
  // REEL PARODY MODE HD VISUAL HELPERS
  // =========================================================================
  function drawBatplane(ctx, x, y, animTime) {
    ctx.save();
    ctx.translate(x, y);

    // Twin afterburner exhaust jets
    const flicker = 0.7 + Math.sin(animTime * 40) * 0.3;
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    const flame = ctx.createLinearGradient(-34 - flicker * 14, 0, -18, 0);
    flame.addColorStop(0, "rgba(56,189,248,0)");
    flame.addColorStop(0.55, "rgba(56,189,248,0.8)");
    flame.addColorStop(1, "rgba(254,240,138,0.95)");
    ctx.fillStyle = flame;
    ctx.beginPath();
    ctx.moveTo(-18, -3);
    ctx.lineTo(-34 - flicker * 16, 0);
    ctx.lineTo(-18, 3);
    ctx.closePath();
    ctx.fill();
    ctx.restore();

    // Sleek Batwing silhouette
    const bodyG = ctx.createLinearGradient(0, -12, 0, 10);
    bodyG.addColorStop(0, "#475569");
    bodyG.addColorStop(0.45, "#0f172a");
    bodyG.addColorStop(1, "#020617");
    ctx.fillStyle = bodyG;
    ctx.strokeStyle = "#facc15";
    ctx.lineWidth = 0.9;
    ctx.beginPath();
    ctx.moveTo(30, 1);
    ctx.lineTo(14, -4);
    ctx.lineTo(2, -13);
    ctx.lineTo(-10, -12);
    ctx.lineTo(-16, -6);
    ctx.lineTo(-26, -9);
    ctx.lineTo(-20, 0);
    ctx.lineTo(-26, 7);
    ctx.lineTo(-12, 6);
    ctx.lineTo(6, 7);
    ctx.lineTo(24, 5);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Golden cockpit canopy
    ctx.fillStyle = "#fde047";
    ctx.beginPath();
    ctx.ellipse(6, -1.5, 9, 3.2, -0.08, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "rgba(255,255,255,0.65)";
    ctx.beginPath();
    ctx.ellipse(8, -2.5, 4, 1.1, -0.08, 0, Math.PI * 2);
    ctx.fill();

    // Small underside winch pod
    ctx.fillStyle = "#334155";
    ctx.fillRect(-3, 5, 6, 3);
    ctx.restore();
  }

  function drawFlatPipe(ctx, x, y) {
    ctx.save();
    const grad = ctx.createLinearGradient(x, y - 5, x + 32, y - 5);
    grad.addColorStop(0, "#052e16");
    grad.addColorStop(0.18, "#22c55e");
    grad.addColorStop(0.32, "#bbf7d0");
    grad.addColorStop(0.65, "#15803d");
    grad.addColorStop(1, "#052e16");
    ctx.fillStyle = grad;
    ctx.strokeStyle = "#031a0c";
    ctx.lineWidth = 0.8;
    roundRectPath(ctx, x - 2, y - 5, 36, 5, 1.5);
    ctx.fill();
    ctx.stroke();

    // Comical squashed rim line
    ctx.fillStyle = "rgba(255,255,255,0.45)";
    ctx.fillRect(x, y - 4, 30, 1.2);
    ctx.restore();
  }

  function drawFloatingCastle(ctx, x, y, angle, emeraldGlow) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle || 0);

    if (emeraldGlow) {
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const glow = ctx.createRadialGradient(0, -10, 10, 0, -10, 56);
      glow.addColorStop(0, "rgba(74,222,128,0.55)");
      glow.addColorStop(0.55, "rgba(34,197,94,0.28)");
      glow.addColorStop(1, "rgba(34,197,94,0)");
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(0, -10, 56, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    // Main fortress limestone base (5x3 tiles = 80x48 centered)
    for (let ry = 0; ry < 3; ry++) {
      for (let rx = 0; rx < 5; rx++) {
        ctx.drawImage(tiles.castle, -40 + rx * 16, -8 + ry * 16, 16, 16);
      }
    }
    // Upper tower (3x2 tiles = 48x32)
    for (let ry = 0; ry < 2; ry++) {
      for (let rx = 0; rx < 3; rx++) {
        ctx.drawImage(tiles.castle, -24 + rx * 16, -40 + ry * 16, 16, 16);
      }
    }
    // Golden dome
    const dome = ctx.createLinearGradient(-16, -56, 16, -40);
    dome.addColorStop(0, "#fef08a");
    dome.addColorStop(0.5, "#f59e0b");
    dome.addColorStop(1, "#b45309");
    ctx.fillStyle = dome;
    ctx.beginPath();
    ctx.arc(0, -40, 16, Math.PI, 0);
    ctx.fill();
    ctx.strokeStyle = "#451a03";
    ctx.lineWidth = 0.9;
    ctx.stroke();

    // Archway door
    ctx.fillStyle = "#0b1020";
    ctx.beginPath();
    ctx.arc(0, 22, 7.5, Math.PI, 0);
    ctx.lineTo(7.5, 40);
    ctx.lineTo(-7.5, 40);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = "#facc15";
    ctx.lineWidth = 1.1;
    ctx.stroke();

    // JL emblem badge
    ctx.fillStyle = "#facc15";
    ctx.beginPath();
    ctx.arc(0, -19, 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#451a03";
    ctx.lineWidth = 0.8;
    ctx.stroke();

    ctx.restore();
  }

  function drawSmashedCastleRubble(ctx, doorX, animTime) {
    ctx.save();
    const t = animTime || 0;

    // Subtle rising crater smoke wisps
    for (let i = 0; i < 5; i++) {
      const p = ((t * 0.45 + i * 0.21) % 1);
      const sx = doorX - 10 + i * 9 + Math.sin(t * 2 + i) * 3;
      const sy = 202 - p * 44;
      const sr = 6 + p * 12;
      ctx.fillStyle = "rgba(100,116,139," + ((1 - p) * 0.28).toFixed(3) + ")";
      ctx.beginPath();
      ctx.arc(sx, sy, sr, 0, Math.PI * 2);
      ctx.fill();
    }

    // Left shattered limestone outer wall ruin
    const leftWall = ctx.createLinearGradient(doorX - 32, 160, doorX - 8, 208);
    leftWall.addColorStop(0, "#94a3b8");
    leftWall.addColorStop(0.55, "#64748b");
    leftWall.addColorStop(1, "#334155");
    ctx.fillStyle = leftWall;
    ctx.strokeStyle = "#0f172a";
    ctx.lineWidth = 1.0;
    ctx.beginPath();
    ctx.moveTo(doorX - 32, 208);
    ctx.lineTo(doorX - 32, 152);
    ctx.lineTo(doorX - 24, 156);
    ctx.lineTo(doorX - 22, 166);
    ctx.lineTo(doorX - 14, 170);
    ctx.lineTo(doorX - 12, 184);
    ctx.lineTo(doorX - 6, 192);
    ctx.lineTo(doorX - 8, 208);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Right shattered limestone outer wall ruin
    const rightWall = ctx.createLinearGradient(doorX + 20, 160, doorX + 48, 208);
    rightWall.addColorStop(0, "#64748b");
    rightWall.addColorStop(0.55, "#475569");
    rightWall.addColorStop(1, "#1e293b");
    ctx.fillStyle = rightWall;
    ctx.beginPath();
    ctx.moveTo(doorX + 48, 208);
    ctx.lineTo(doorX + 48, 150);
    ctx.lineTo(doorX + 39, 158);
    ctx.lineTo(doorX + 36, 168);
    ctx.lineTo(doorX + 27, 174);
    ctx.lineTo(doorX + 26, 188);
    ctx.lineTo(doorX + 20, 196);
    ctx.lineTo(doorX + 22, 208);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Exposed mortar cracks on remaining wall ruins
    ctx.strokeStyle = "rgba(15,23,42,0.7)";
    ctx.lineWidth = 0.7;
    ctx.beginPath();
    ctx.moveTo(doorX - 28, 166); ctx.lineTo(doorX - 20, 176); ctx.lineTo(doorX - 24, 186);
    ctx.moveTo(doorX + 42, 164); ctx.lineTo(doorX + 34, 174); ctx.lineTo(doorX + 38, 188);
    ctx.stroke();

    // Cracked tilted half of the golden dome embedded in the rubble!
    ctx.save();
    ctx.translate(doorX + 18, 204);
    ctx.rotate(0.42);
    const dg = ctx.createLinearGradient(-12, -14, 12, 0);
    dg.addColorStop(0, "#fef08a");
    dg.addColorStop(0.55, "#f59e0b");
    dg.addColorStop(1, "#92400e");
    ctx.fillStyle = dg;
    ctx.strokeStyle = "#451a03";
    ctx.lineWidth = 0.9;
    ctx.beginPath();
    ctx.arc(0, 0, 12, Math.PI, 0.15);
    ctx.lineTo(4, -3);
    ctx.lineTo(-2, 0);
    ctx.lineTo(-7, -2);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.restore();

    // Layered foreground stone rubble mounds
    const mounds = [
      { x: -16, y: 205, w: 10, h: 6, c: "#475569" },
      { x: -6, y: 204, w: 11, h: 7, c: "#94a3b8" },
      { x: 4, y: 206, w: 12, h: 6, c: "#64748b" },
      { x: 14, y: 205, w: 9, h: 5, c: "#475569" },
      { x: 26, y: 205, w: 10, h: 6, c: "#94a3b8" },
      { x: 0, y: 202, w: 6, h: 4, c: "#f59e0b" }
    ];
    mounds.forEach(function (m) {
      ctx.fillStyle = m.c;
      ctx.strokeStyle = "#0f172a";
      ctx.lineWidth = 0.7;
      roundRectPath(ctx, doorX + m.x - m.w / 2, m.y - m.h / 2, m.w, m.h, 2);
      ctx.fill();
      ctx.stroke();
    });
    ctx.restore();
  }

  // High-res hero portrait card for Title Screen (96×96)
  function drawPreview(heroId, canvas) {
    if (!canvas) return;
    const h = HEROES[heroId];
    if (!h) return;
    const g = canvas.getContext("2d");
    const w = canvas.width;
    const ch = canvas.height;
    g.clearRect(0, 0, w, ch);

    // Character-themed radial glow badge
    const bg = g.createRadialGradient(w / 2, ch * 0.45, 6, w / 2, ch / 2, w * 0.48);
    bg.addColorStop(0, h.glow + "66");
    bg.addColorStop(0.7, h.color + "22");
    bg.addColorStop(1, "rgba(0,0,0,0)");
    g.fillStyle = bg;
    g.fillRect(0, 0, w, ch);

    // Soft spotlight rim
    g.strokeStyle = h.accent + "55";
    g.lineWidth = 2;
    g.beginPath();
    g.arc(w / 2, ch / 2, w * 0.42, 0, Math.PI * 2);
    g.stroke();

    // Draw full-body heroic HD character
    g.save();
    g.translate(w * 0.52, ch * 0.87);
    const scale = ch / 31;
    g.scale(scale, scale);
    drawHeroArt(g, heroId, {
      tall: true,
      powered: false,
      pose: "idle",
      phase: 0,
      time: 0.6,
      speed: 25
    });
    g.restore();
  }

  // =========================================================================
  // WORLD 1-3 & 1-4 BOSS / HAZARD RENDER HELPERS
  // =========================================================================
  function buildExtraTiles() {
    // Dark obsidian fortress stonework (World 1-4)
    tiles.ground_castle = makeCanvas(S, S);
    drawStoneWall(tiles.ground_castle.getContext("2d"), {
      mortar: "#12090d",
      top: "#4a3f4a",
      topAlt: "#3b323c",
      mid: "#2b242c",
      bot: "#1a141c",
      spec: "rgba(251,146,60,0.22)"
    }, 9);

    // Metallic gold-and-iron suspension bridge deck (1-3 & 1-4)
    tiles.bridge = makeCanvas(S, S);
    {
      const g = tiles.bridge.getContext("2d");
      // Top deck beam
      const grad = g.createLinearGradient(0, 0, 0, 26);
      grad.addColorStop(0, "#fde047");
      grad.addColorStop(0.35, "#d97706");
      grad.addColorStop(1, "#78350f");
      roundRectPath(g, 0, 0, S, 24, 3);
      g.fillStyle = grad;
      g.fill();
      g.strokeStyle = "#2b1404";
      g.lineWidth = 3;
      g.stroke();
      // Iron rivets
      for (let rx = 8; rx < S; rx += 16) {
        g.fillStyle = "#fef9c3";
        g.beginPath(); g.arc(rx, 8, 2.5, 0, Math.PI * 2); g.fill();
      }
      // Subtle under-truss lattice
      g.strokeStyle = "rgba(55, 30, 12, 0.85)";
      g.lineWidth = 4;
      g.beginPath();
      g.moveTo(0, 24); g.lineTo(16, 40); g.lineTo(32, 24); g.lineTo(48, 40); g.lineTo(64, 24);
      g.stroke();
    }

    // Sky-bridge support pillar (decorative non-solid trunk)
    tiles.pillar = makeCanvas(S, S);
    {
      const g = tiles.pillar.getContext("2d");
      const pg = g.createLinearGradient(14, 0, 50, 0);
      pg.addColorStop(0, "#3b2314");
      pg.addColorStop(0.32, "#92522d");
      pg.addColorStop(0.55, "#b46a3c");
      pg.addColorStop(1, "#2a160c");
      g.fillStyle = pg;
      g.fillRect(14, 0, 36, S);
      g.strokeStyle = "#1c0e06";
      g.lineWidth = 2.5;
      g.strokeRect(14, 0, 36, S);
    }

    // Molten lava (2 bubbling animation frames)
    tiles.lava = [0, 1].map(function (frame) {
      const c = makeCanvas(S, S);
      const g = c.getContext("2d");
      const lg = g.createLinearGradient(0, 0, 0, S);
      lg.addColorStop(0, "#fef08a");
      lg.addColorStop(0.22, "#f97316");
      lg.addColorStop(0.65, "#dc2626");
      lg.addColorStop(1, "#7f1d1d");
      g.fillStyle = lg;
      g.beginPath();
      g.moveTo(0, 10 + (frame === 0 ? -3 : 3));
      g.quadraticCurveTo(16, frame === 0 ? 18 : 2, 32, 10);
      g.quadraticCurveTo(48, frame === 0 ? 2 : 18, S, 10 + (frame === 0 ? -3 : 3));
      g.lineTo(S, S);
      g.lineTo(0, S);
      g.closePath();
      g.fill();
      // Glowing magma bubbles
      g.fillStyle = "#fef9c3";
      g.beginPath(); g.ellipse(frame === 0 ? 18 : 44, 18, 6, 3, 0, 0, Math.PI * 2); g.fill();
      g.fillStyle = "#fb923c";
      g.beginPath(); g.ellipse(frame === 0 ? 48 : 20, 34, 8, 4, 0, 0, Math.PI * 2); g.fill();
      return c;
    });

    // Golden Bridge Axe (Boss Switch)
    tiles.axe = makeCanvas(S, S);
    {
      const g = tiles.axe.getContext("2d");
      g.save();
      g.translate(32, 34);
      // Soft halo
      const hg = g.createRadialGradient(0, 0, 4, 0, 0, 30);
      hg.addColorStop(0, "rgba(254,240,138,0.8)");
      hg.addColorStop(1, "rgba(254,240,138,0)");
      g.fillStyle = hg;
      g.beginPath(); g.arc(0, 0, 30, 0, Math.PI * 2); g.fill();
      // Shaft
      g.fillStyle = "#92400e";
      g.strokeStyle = "#2b1404";
      g.lineWidth = 3;
      roundRectPath(g, -4, -18, 8, 44, 3);
      g.fill(); g.stroke();
      // Double blade
      const bg = g.createLinearGradient(-24, -22, 24, 6);
      bg.addColorStop(0, "#fef9c3");
      bg.addColorStop(0.5, "#f59e0b");
      bg.addColorStop(1, "#b45309");
      g.fillStyle = bg;
      g.beginPath();
      g.moveTo(-4, -14);
      g.quadraticCurveTo(-24, -26, -24, -4);
      g.quadraticCurveTo(-24, 12, -4, 4);
      g.lineTo(4, 4);
      g.quadraticCurveTo(24, 12, 24, -4);
      g.quadraticCurveTo(24, -26, 4, -14);
      g.closePath();
      g.fill(); g.stroke();
      g.restore();
    }
  }

  function drawFireball(ctx, x, y, r, animTime, isGreen) {
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    const pulse = 1 + Math.sin(animTime * 22 + x) * 0.14;
    const rad = r * pulse;
    const fg = ctx.createRadialGradient(x, y, rad * 0.15, x, y, rad * 1.9);
    if (isGreen) {
      fg.addColorStop(0, "#ffffff");
      fg.addColorStop(0.32, "#bbf7d0");
      fg.addColorStop(0.62, "#22c55e");
      fg.addColorStop(1, "rgba(21,128,61,0)");
    } else {
      fg.addColorStop(0, "#ffffff");
      fg.addColorStop(0.32, "#fef08a");
      fg.addColorStop(0.62, "#f97316");
      fg.addColorStop(1, "rgba(220,38,38,0)");
    }
    ctx.fillStyle = fg;
    ctx.beginPath();
    ctx.arc(x, y, rad * 1.9, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawDarkseid(ctx, boss, animTime) {
    ctx.save();
    const cx = boss.x + boss.w / 2;
    const footY = boss.y + boss.h;
    ctx.translate(cx, footY);
    if (boss.facing > 0) ctx.scale(-1, 1);

    // Subtle red Omega aura
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    const aura = ctx.createRadialGradient(0, -18, 4, 0, -18, 28);
    aura.addColorStop(0, "rgba(239,68,68,0.28)");
    aura.addColorStop(1, "rgba(239,68,68,0)");
    ctx.fillStyle = aura;
    ctx.beginPath(); ctx.arc(0, -18, 28, 0, Math.PI * 2); ctx.fill();
    ctx.restore();

    const flash = boss.hitFlash > 0;
    const ink = "#090b10";
    const stone = flash ? "#ffffff" : "#475569";
    const armor = flash ? "#fef08a" : "#1e3a8a";
    const step = Math.sin(animTime * 7) * 2.5;

    // Hulking boots
    ctx.fillStyle = armor;
    ctx.strokeStyle = ink;
    ctx.lineWidth = 1.1;
    roundRectPath(ctx, -10 + step, -8, 9, 8, 2); ctx.fill(); ctx.stroke();
    roundRectPath(ctx, 1 - step, -8, 9, 8, 2); ctx.fill(); ctx.stroke();

    // Massive armored torso
    const tg = ctx.createLinearGradient(-13, -27, 13, -7);
    tg.addColorStop(0, flash ? "#fff" : "#334155");
    tg.addColorStop(1, armor);
    ctx.fillStyle = tg;
    roundRectPath(ctx, -13, -27, 26, 20, 4); ctx.fill(); ctx.stroke();

    // Glowing Omega chest emblem
    ctx.strokeStyle = "#ef4444";
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.arc(0, -18, 4, Math.PI * 0.75, Math.PI * 2.25);
    ctx.stroke();

    // Heavy stone fists
    ctx.fillStyle = stone;
    roundRectPath(ctx, -17, -23 + Math.sin(animTime * 5) * 1.5, 6, 10, 2); ctx.fill(); ctx.stroke();
    roundRectPath(ctx, 11, -23 - Math.sin(animTime * 5) * 1.5, 6, 10, 2); ctx.fill(); ctx.stroke();

    // Granite horned cowl & blazing red eyes
    ctx.fillStyle = stone;
    roundRectPath(ctx, -9, -37, 18, 12, 3); ctx.fill(); ctx.stroke();
    ctx.fillStyle = armor;
    ctx.beginPath();
    ctx.moveTo(-9, -34); ctx.lineTo(-9, -39); ctx.lineTo(9, -39); ctx.lineTo(9, -34);
    ctx.closePath();
    ctx.fill(); ctx.stroke();

    // Piercing crimson Omega eyes
    ctx.fillStyle = "#ef4444";
    ctx.fillRect(-6, -32, 4, 2.5);
    ctx.fillRect(0, -32, 4, 2.5);
    ctx.fillStyle = "#fef08a";
    ctx.fillRect(-5, -31.5, 1.5, 1.5);
    ctx.fillRect(1, -31.5, 1.5, 1.5);

    ctx.restore();

    // Boss HP bar hovering above head
    if (boss.hp > 0 && boss.maxHp > 0) {
      const bw = 36;
      const bx = cx - bw / 2;
      const by = boss.y - 16;
      ctx.fillStyle = "rgba(0,0,0,0.75)";
      ctx.fillRect(bx, by, bw, 4);
      ctx.fillStyle = "#ef4444";
      ctx.fillRect(bx + 1, by + 1, (bw - 2) * Math.max(0, boss.hp / boss.maxHp), 2);
      ctx.strokeStyle = "#fde047";
      ctx.lineWidth = 0.5;
      ctx.strokeRect(bx, by, bw, 4);
    }
  }

  buildTiles();
  buildExtraTiles();

  window.SuperDC.HERO_ORDER = HERO_ORDER;
  window.SuperDC.HEROES = HEROES;
  window.SuperDC.Sprites = {
    tiles: tiles,
    drawHero: drawHero,
    drawPreview: drawPreview,
    drawBatplane: drawBatplane,
    drawFlatPipe: drawFlatPipe,
    drawFloatingCastle: drawFloatingCastle,
    drawSmashedCastleRubble: drawSmashedCastleRubble,
    drawDarkseid: drawDarkseid,
    drawFireball: drawFireball
  };
})();
