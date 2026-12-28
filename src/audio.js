window.SuperDC = window.SuperDC || {};

(function () {
  let ctx = null;
  let muted = false;
  let musicTimer = null;
  let currentTrack = null;
  let stepIndex = 0;

  // Classic MIDI note number to frequency helper
  function midiToFreq(n) {
    if (!n || n <= 0) return 0;
    return 440 * Math.pow(2, (n - 69) / 12);
  }

  function ensureContext() {
    if (muted) return null;
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      try {
        ctx = new AC();
      } catch (e) {
        return null;
      }
    }
    if (ctx.state === "suspended") {
      try {
        ctx.resume();
      } catch (e) {
        // Ignore resume errors before gesture
      }
    }
    return ctx;
  }

  function tone(freq, endFreq, duration, type, volume, delay) {
    const c = ensureContext();
    if (!c) return;
    const t0 = c.currentTime + (delay || 0);
    const osc = c.createOscillator();
    const gain = c.createGain();
    osc.type = type || "square";
    osc.frequency.setValueAtTime(Math.max(40, freq), t0);
    if (endFreq && endFreq !== freq) {
      osc.frequency.exponentialRampToValueAtTime(Math.max(40, endFreq), t0 + duration);
    }
    gain.gain.setValueAtTime(0.0001, t0);
    gain.gain.linearRampToValueAtTime(volume || 0.08, t0 + 0.008);
    gain.gain.exponentialRampToValueAtTime(0.0001, t0 + duration);
    osc.connect(gain);
    gain.connect(c.destination);
    osc.start(t0);
    osc.stop(t0 + duration + 0.02);
  }

  function noise(duration, volume, filterFreq, delay) {
    const c = ensureContext();
    if (!c) return;
    const t0 = c.currentTime + (delay || 0);
    const sampleCount = Math.max(1, Math.floor(c.sampleRate * duration));
    const buffer = c.createBuffer(1, sampleCount, c.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < sampleCount; i++) {
      data[i] = Math.random() * 2 - 1;
    }
    const src = c.createBufferSource();
    src.buffer = buffer;

    const filter = c.createBiquadFilter();
    filter.type = "lowpass";
    filter.frequency.setValueAtTime(filterFreq || 1800, t0);

    const gain = c.createGain();
    gain.gain.setValueAtTime(volume || 0.08, t0);
    gain.gain.exponentialRampToValueAtTime(0.0001, t0 + duration);

    src.connect(filter);
    filter.connect(gain);
    gain.connect(c.destination);
    src.start(t0);
    src.stop(t0 + duration + 0.02);
  }

  // Upbeat chiptune loops (MIDI notes, 0 = rest)
  const TRACKS = {
    overworld: {
      tempoMs: 145,
      lead: [
        76, 76, 0, 76, 0, 72, 76, 0, 79, 0, 0, 0, 67, 0, 0, 0,
        72, 0, 0, 67, 0, 0, 64, 0, 0, 69, 0, 71, 0, 70, 69, 0,
        67, 76, 79, 81, 0, 77, 79, 0, 76, 0, 72, 74, 71, 0, 0, 0,
        72, 0, 0, 67, 0, 0, 64, 0, 0, 69, 0, 71, 0, 70, 69, 0,
        67, 76, 79, 81, 0, 77, 79, 0, 76, 0, 72, 74, 71, 0, 0, 0,
        0, 0, 79, 78, 77, 75, 0, 76, 0, 68, 69, 72, 0, 69, 72, 74,
        0, 0, 79, 78, 77, 75, 0, 76, 0, 84, 0, 84, 84, 0, 0, 0,
        0, 0, 79, 78, 77, 75, 0, 76, 0, 68, 69, 72, 0, 69, 72, 74,
        0, 0, 75, 0, 0, 74, 0, 0, 72, 0, 0, 0, 0, 0, 0, 0
      ],
      bass: [
        50, 50, 0, 50, 0, 50, 50, 0, 55, 0, 0, 0, 43, 0, 0, 0,
        48, 0, 0, 43, 0, 0, 40, 0, 0, 45, 0, 47, 0, 46, 45, 0,
        43, 52, 55, 57, 0, 53, 55, 0, 52, 0, 48, 50, 47, 0, 0, 0,
        48, 0, 0, 43, 0, 0, 40, 0, 0, 45, 0, 47, 0, 46, 45, 0,
        43, 52, 55, 57, 0, 53, 55, 0, 52, 0, 48, 50, 47, 0, 0, 0,
        48, 0, 0, 43, 0, 0, 48, 0, 41, 0, 0, 48, 48, 0, 41, 0,
        48, 0, 0, 40, 0, 0, 43, 48, 0, 55, 0, 55, 55, 0, 43, 0,
        48, 0, 0, 43, 0, 0, 48, 0, 41, 0, 0, 48, 48, 0, 41, 0,
        48, 0, 44, 0, 0, 46, 0, 0, 48, 0, 0, 43, 48, 0, 0, 0
      ]
    },
    underground: {
      tempoMs: 165,
      lead: [
        60, 72, 57, 69, 58, 70, 0, 0, 0, 0, 0, 0,
        60, 72, 57, 69, 58, 70, 0, 0, 0, 0, 0, 0,
        53, 65, 50, 62, 51, 63, 0, 0, 0, 0, 0, 0,
        53, 65, 50, 62, 51, 63, 0, 0,
        63, 62, 61, 60, 0, 63, 0, 62, 0, 56, 0, 55, 0, 61, 0, 0
      ],
      bass: [
        48, 0, 45, 0, 46, 0, 0, 0, 0, 0, 0, 0,
        48, 0, 45, 0, 46, 0, 0, 0, 0, 0, 0, 0,
        41, 0, 38, 0, 39, 0, 0, 0, 0, 0, 0, 0,
        41, 0, 38, 0, 39, 0, 0, 0,
        51, 0, 49, 0, 48, 0, 51, 0, 46, 0, 43, 0, 41, 0, 0, 0
      ]
    },
    star: {
      tempoMs: 105,
      lead: [
        79, 79, 79, 0, 79, 76, 79, 0, 81, 81, 81, 0, 81, 79, 81, 0,
        77, 77, 77, 0, 77, 74, 77, 0, 79, 79, 79, 0, 79, 76, 79, 0
      ],
      bass: [
        55, 0, 62, 0, 55, 0, 62, 0, 57, 0, 64, 0, 57, 0, 64, 0,
        53, 0, 60, 0, 53, 0, 60, 0, 55, 0, 62, 0, 55, 0, 62, 0
      ]
    },
    castle: {
      tempoMs: 120,
      lead: [
        55, 59, 63, 66, 63, 59, 55, 59, 63, 66, 63, 59,
        56, 60, 64, 67, 64, 60, 56, 60, 64, 67, 64, 60,
        54, 58, 62, 65, 62, 58, 54, 58, 62, 65, 62, 58,
        55, 59, 63, 67, 71, 67, 63, 59, 55, 0, 55, 0
      ],
      bass: [
        43, 0, 43, 0, 42, 0, 42, 0, 41, 0, 41, 0,
        44, 0, 44, 0, 43, 0, 43, 0, 40, 0, 40, 0,
        42, 0, 42, 0, 41, 0, 41, 0, 39, 0, 39, 0,
        43, 0, 36, 0, 43, 0, 38, 0, 43, 0, 0, 0
      ]
    }
  };

  function startMusic(track) {
    if (currentTrack === track && musicTimer) return;
    stopMusic();
    currentTrack = track;
    stepIndex = 0;
    const data = TRACKS[track];
    if (!data) return;

    musicTimer = setInterval(function () {
      if (muted || !ctx || ctx.state !== "running") return;
      const i = stepIndex % data.lead.length;
      const l = data.lead[i];
      const b = data.bass[i];
      const dur = data.tempoMs / 1000;
      if (l > 0) tone(midiToFreq(l), midiToFreq(l), dur * 0.78, "square", 0.032, 0);
      if (b > 0) tone(midiToFreq(b), midiToFreq(b), dur * 0.85, "triangle", 0.048, 0);
      if (track === "overworld" && i % 4 === 2) noise(0.03, 0.014, 2400, 0);
      if (track === "star" && i % 2 === 1) noise(0.025, 0.016, 3000, 0);
      stepIndex++;
    }, data.tempoMs);
  }

  function stopMusic() {
    if (musicTimer) {
      clearInterval(musicTimer);
      musicTimer = null;
    }
    currentTrack = null;
  }

  function playSfx(name) {
    if (muted) return;
    switch (name) {
      case "jump":
        tone(240, 620, 0.14, "square", 0.08, 0);
        break;
      case "superJump":
        tone(180, 560, 0.18, "square", 0.09, 0);
        break;
      case "doubleJump":
        tone(340, 820, 0.11, "triangle", 0.09, 0);
        break;
      case "coin":
        tone(987.77, 987.77, 0.07, "square", 0.075, 0);
        tone(1318.51, 1318.51, 0.22, "square", 0.075, 0.065);
        break;
      case "bump":
        tone(140, 72, 0.09, "triangle", 0.12, 0);
        break;
      case "breakBrick":
        noise(0.14, 0.12, 1100, 0);
        tone(180, 65, 0.12, "square", 0.06, 0);
        break;
      case "powerupAppear":
        [440, 523, 659, 784].forEach((f, idx) => {
          tone(f, f, 0.07, "square", 0.06, idx * 0.055);
        });
        break;
      case "powerup":
        [523, 659, 784, 1046, 784, 1046, 1318].forEach((f, idx) => {
          tone(f, f, 0.07, "square", 0.07, idx * 0.05);
        });
        break;
      case "stomp":
        tone(420, 120, 0.09, "triangle", 0.12, 0);
        break;
      case "kick":
        tone(220, 680, 0.08, "square", 0.09, 0);
        break;
      case "shoot":
        tone(760, 240, 0.09, "sawtooth", 0.065, 0);
        break;
      case "laser":
        tone(980, 320, 0.13, "sawtooth", 0.07, 0);
        noise(0.06, 0.04, 2400, 0);
        break;
      case "lasso":
        noise(0.09, 0.07, 3200, 0);
        tone(560, 880, 0.08, "square", 0.05, 0.02);
        break;
      case "dash":
        noise(0.16, 0.09, 2800, 0);
        tone(300, 1200, 0.14, "sawtooth", 0.06, 0);
        break;
      case "construct":
        tone(520, 780, 0.12, "triangle", 0.09, 0);
        tone(780, 1040, 0.14, "square", 0.05, 0.05);
        break;
      case "pipe":
        tone(280, 110, 0.28, "square", 0.07, 0);
        tone(220, 90, 0.24, "triangle", 0.08, 0.14);
        break;
      case "flagpole":
        stopMusic();
        [784, 740, 659, 587, 523, 392].forEach((f, idx) => {
          tone(f, f * 0.96, 0.09, "square", 0.07, idx * 0.085);
        });
        break;
      case "stageClear":
        stopMusic();
        [523, 659, 784, 1046, 784, 1046, 1318, 1568].forEach((f, idx) => {
          tone(f, f, idx === 7 ? 0.38 : 0.11, "square", 0.075, idx * 0.1);
        });
        break;
      case "hurt":
        tone(320, 100, 0.18, "sawtooth", 0.09, 0);
        tone(200, 75, 0.22, "square", 0.07, 0.06);
        break;
      case "die":
        stopMusic();
        [494, 440, 392, 330, 262, 196].forEach((f, idx) => {
          tone(f, f * 0.92, 0.13, "square", 0.075, idx * 0.11);
        });
        break;
      case "oneUp":
        [659, 784, 1318, 1046, 1174, 1568].forEach((f, idx) => {
          tone(f, f, 0.09, "square", 0.075, idx * 0.065);
        });
        break;
      case "swap":
        tone(440, 660, 0.07, "square", 0.06, 0);
        tone(660, 990, 0.09, "triangle", 0.06, 0.055);
        break;
      case "batplane":
        noise(0.55, 0.09, 1400, 0);
        tone(180, 520, 0.32, "sawtooth", 0.045, 0);
        tone(620, 980, 0.16, "triangle", 0.06, 0.25);
        break;
      case "flatten":
        tone(540, 95, 0.22, "square", 0.08, 0);
        noise(0.08, 0.05, 900, 0.06);
        break;
      case "tractorBeam":
        tone(140, 280, 0.38, "triangle", 0.07, 0);
        tone(280, 560, 0.45, "sine", 0.06, 0.12);
        tone(420, 640, 0.35, "square", 0.03, 0.24);
        break;
      case "castleSmash":
        noise(0.45, 0.16, 620, 0);
        tone(140, 48, 0.38, "sawtooth", 0.09, 0);
        noise(0.28, 0.1, 1300, 0.18);
        break;
      case "bossHit":
        tone(220, 65, 0.18, "sawtooth", 0.11, 0);
        noise(0.14, 0.12, 850, 0);
        break;
      case "bridgeCollapse":
        noise(0.12, 0.09, 1000, 0);
        tone(150, 60, 0.1, "square", 0.07, 0);
        break;
      case "truthSpin":
        [523, 659, 784, 1046, 1318].forEach((f, idx) => {
          tone(f, f * 1.04, 0.09, "triangle", 0.075, idx * 0.055);
        });
        break;
      case "dizzyFaint":
        tone(660, 440, 0.12, "sine", 0.07, 0);
        tone(480, 320, 0.14, "sine", 0.07, 0.11);
        tone(340, 170, 0.24, "triangle", 0.075, 0.22);
        break;
      default:
        break;
    }
  }

  window.SuperDC.Audio = {
    unlock: function () {
      ensureContext();
    },
    toggleMute: function () {
      muted = !muted;
      if (muted && ctx && ctx.state === "running") {
        // Music timer stays silent while muted
      }
      return muted;
    },
    isMuted: function () {
      return muted;
    },
    playSfx: playSfx,
    startMusic: startMusic,
    stopMusic: stopMusic
  };
})();
