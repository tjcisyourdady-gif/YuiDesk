/* YuiDesk 棋艺对弈前端：五子棋 / 围棋 / 国际象棋 / 中国象棋高清 Canvas 渲染 + 音效 + 桌宠联动 */
(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);

  // ---------- 1. 纯 Web Audio 合成木质棋盘音效（零外部音频依赖） ----------
  const SoundFX = (() => {
    let ctx = null;
    let enabled = true;

    function getCtx() {
      if (!enabled) return null;
      if (!ctx) {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) return null;
        ctx = new AC();
      }
      if (ctx.state === "suspended") {
        ctx.resume().catch(() => {});
      }
      return ctx;
    }

    function playStone() {
      const ac = getCtx();
      if (!ac) return;
      const now = ac.currentTime;
      const osc = ac.createOscillator();
      const gain = ac.createGain();
      osc.type = "triangle";
      osc.frequency.setValueAtTime(520, now);
      osc.frequency.exponentialRampToValueAtTime(140, now + 0.055);
      gain.gain.setValueAtTime(0.22, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.065);
      osc.connect(gain);
      gain.connect(ac.destination);
      osc.start(now);
      osc.stop(now + 0.07);
    }

    function playPiece() {
      const ac = getCtx();
      if (!ac) return;
      const now = ac.currentTime;
      const osc = ac.createOscillator();
      const gain = ac.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(240, now);
      osc.frequency.exponentialRampToValueAtTime(78, now + 0.08);
      gain.gain.setValueAtTime(0.26, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.09);
      osc.connect(gain);
      gain.connect(ac.destination);
      osc.start(now);
      osc.stop(now + 0.095);
    }

    function playCapture() {
      playPiece();
      const ac = getCtx();
      if (!ac) return;
      const now = ac.currentTime + 0.045;
      const osc = ac.createOscillator();
      const gain = ac.createGain();
      osc.type = "triangle";
      osc.frequency.setValueAtTime(340, now);
      osc.frequency.exponentialRampToValueAtTime(120, now + 0.06);
      gain.gain.setValueAtTime(0.18, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.07);
      osc.connect(gain);
      gain.connect(ac.destination);
      osc.start(now);
      osc.stop(now + 0.075);
    }

    function playCheck() {
      const ac = getCtx();
      if (!ac) return;
      const now = ac.currentTime;
      [660, 880].forEach((freq, i) => {
        const osc = ac.createOscillator();
        const gain = ac.createGain();
        osc.type = "sine";
        osc.frequency.setValueAtTime(freq, now + i * 0.08);
        gain.gain.setValueAtTime(0.14, now + i * 0.08);
        gain.gain.exponentialRampToValueAtTime(0.001, now + i * 0.08 + 0.16);
        osc.connect(gain);
        gain.connect(ac.destination);
        osc.start(now + i * 0.08);
        osc.stop(now + i * 0.08 + 0.17);
      });
    }

    function playFanfare(win) {
      const ac = getCtx();
      if (!ac) return;
      const now = ac.currentTime;
      const notes = win ? [523.25, 659.25, 783.99, 1046.5] : [392.0, 349.23, 311.13];
      notes.forEach((freq, i) => {
        const osc = ac.createOscillator();
        const gain = ac.createGain();
        osc.type = "triangle";
        osc.frequency.setValueAtTime(freq, now + i * 0.09);
        gain.gain.setValueAtTime(0.14, now + i * 0.09);
        gain.gain.exponentialRampToValueAtTime(0.001, now + i * 0.09 + 0.24);
        osc.connect(gain);
        gain.connect(ac.destination);
        osc.start(now + i * 0.09);
        osc.stop(now + i * 0.09 + 0.25);
      });
    }

    function playTaunt(kind = "blep") {
      const ac = getCtx();
      if (!ac) return;
      const now = ac.currentTime;
      if (kind === "laugh") {
        // 欠揍狂笑连音：he-he-he-ha!
        [720, 620, 740, 580, 440].forEach((freq, i) => {
          const osc = ac.createOscillator();
          const gain = ac.createGain();
          osc.type = "triangle";
          osc.frequency.setValueAtTime(freq, now + i * 0.068);
          osc.frequency.exponentialRampToValueAtTime(freq * 0.78, now + i * 0.068 + 0.055);
          gain.gain.setValueAtTime(0.14, now + i * 0.068);
          gain.gain.exponentialRampToValueAtTime(0.001, now + i * 0.068 + 0.062);
          osc.connect(gain);
          gain.connect(ac.destination);
          osc.start(now + i * 0.068);
          osc.stop(now + i * 0.068 + 0.068);
        });
        return;
      }
      if (kind === "alarm") {
        // 将军/杀招警示音
        [880, 660, 990].forEach((freq, i) => {
          const osc = ac.createOscillator();
          const gain = ac.createGain();
          osc.type = "sawtooth";
          osc.frequency.setValueAtTime(freq, now + i * 0.08);
          gain.gain.setValueAtTime(0.09, now + i * 0.08);
          gain.gain.exponentialRampToValueAtTime(0.001, now + i * 0.08 + 0.11);
          osc.connect(gain);
          gain.connect(ac.destination);
          osc.start(now + i * 0.08);
          osc.stop(now + i * 0.08 + 0.12);
        });
        return;
      }
      // 调皮欠揍的「略略略」双音滑音
      [
        [520, 720, 0.0, 0.085],
        [700, 410, 0.095, 0.14],
      ].forEach(([f0, f1, off, dur]) => {
        const osc = ac.createOscillator();
        const gain = ac.createGain();
        osc.type = "triangle";
        osc.frequency.setValueAtTime(f0, now + off);
        osc.frequency.exponentialRampToValueAtTime(f1, now + off + dur);
        gain.gain.setValueAtTime(0.15, now + off);
        gain.gain.exponentialRampToValueAtTime(0.001, now + off + dur + 0.02);
        osc.connect(gain);
        gain.connect(ac.destination);
        osc.start(now + off);
        osc.stop(now + off + dur + 0.03);
      });
    }

    return {
      isEnabled: () => enabled,
      toggle: () => {
        enabled = !enabled;
        return enabled;
      },
      playStone,
      playPiece,
      playCapture,
      playCheck,
      playFanfare,
      playTaunt,
    };
  })();

  // ---------- 2. 国际象棋 Staunton 矢量 SVG 棋子图集（100% 离线高清） ----------
  const CHESS_SVG_BODIES = {
    K: `<path d="M22.5 11.63V6M20 8h5" fill="none" stroke="STROKE" stroke-width="1.8" stroke-linecap="round"/><path d="M22.5 25s4.5-7.5 3-10.5c0 0-1-2.5-3-2.5s-3 2.5-3 2.5c-1.5 3 3 10.5 3 10.5" fill="FILL" stroke="STROKE" stroke-width="1.6"/><path d="M11.5 37c5.5 3.5 15.5 3.5 21 0v-7s9-4.5 6-10.5c-4-6.5-13.5-3.5-16 4V27v-3.5c-3.5-7.5-13-10.5-16-4-3 6 5 10 5 10V37z" fill="FILL" stroke="STROKE" stroke-width="1.6" stroke-linejoin="round"/><path d="M11.5 30c5.5-3 15.5-3 21 0M11.5 33.5c5.5-3 15.5-3 21 0M11.5 37c5.5-3 15.5-3 21 0" fill="none" stroke="DETAIL" stroke-width="1.3"/>`,
    Q: `<g fill="FILL" stroke="STROKE" stroke-width="1.5" stroke-linejoin="round"><circle cx="6" cy="12" r="2.6"/><circle cx="14" cy="9" r="2.6"/><circle cx="22.5" cy="8" r="2.6"/><circle cx="31" cy="9" r="2.6"/><circle cx="39" cy="12" r="2.6"/><path d="M9 26c8.5-1.5 21-1.5 27 0l2.5-12.5L31 25l-.3-14.1-5.2 13.6-3-14.5-3 14.5-5.2-13.6L14 25 6.5 13.5 9 26z"/><path d="M9 26c0 2 1.5 2 2.5 4 1 1.5 1 1 .5 3.5-1.5 1-1.5 2.5-1.5 2.5-1.5 1.5.5 2.5.5 2.5 6.5 1 16.5 1 23 0 0 0 1.5-1 0-2.5 0 0 .5-1.5-1-2.5-.5-2.5-.5-2 .5-3.5 1-2 2.5-2 2.5-4-8.5-1.5-18.5-1.5-27 0z"/></g><path d="M11.5 30c3.5-1 18.5-1 22 0M12 33.5c6-1 15-1 21 0" fill="none" stroke="DETAIL" stroke-width="1.3"/>`,
    R: `<g fill="FILL" stroke="STROKE" stroke-width="1.6" stroke-linejoin="round"><path d="M9 39h27v-3H9v3zM12 36v-4h21v4H12zM11 14V9h4v2h5V9h5v2h5V9h4v5"/><path d="M34 14l-3 3H14l-3-3"/><path d="M31 17v12.5H14V17"/><path d="M31 29.5l1.5 2.5h-20l1.5-2.5"/></g><path d="M14 17h17M14 29.5h17" fill="none" stroke="DETAIL" stroke-width="1.2"/>`,
    B: `<g fill="FILL" stroke="STROKE" stroke-width="1.6" stroke-linejoin="round"><path d="M9 36c3.39-.97 10.11.43 13.5-2 3.39 2.43 10.11 1.03 13.5 2 0 0 1.65.54 3 2-.68.97-1.65.99-3 .5-3.39-.97-10.11.46-13.5-1-3.39 1.46-10.11.03-13.5 1-1.35.49-2.32.47-3-.5 1.35-1.46 3-2 3-2z"/><path d="M15 32c2.5 2.5 12.5 2.5 15 0 .5-1.5 0-2 0-2 0-2.5-2.5-4-2.5-4 5.5-1.5 6-11.5-5-15.5-11 4-10.5 14-5 15.5 0 0-2.5 1.5-2.5 4 0 0-.5.5 0 2z"/><circle cx="22.5" cy="8" r="2.5"/></g><path d="M17.5 26h10M15 30h15M22.5 15.5v5M20 18h5" fill="none" stroke="DETAIL" stroke-width="1.4" stroke-linecap="round"/>`,
    N: `<g fill="FILL" stroke="STROKE" stroke-width="1.6" stroke-linejoin="round"><path d="M22 10c10.5 1 16.5 8 16 29H15c0-9 10-6.5 8-21"/><path d="M24 18c.38 2.91-5.55 7.37-8 9-3 2-2.82 4.34-5 4-1.042-.94 1.41-3.04 0-3-1 0 .19 1.23-1 2-1 0-4.003 1-4-4 0-2 6-12 6-12s1.89-1.9 2-3.5c-.73-.994-.5-2-.5-3 1-1 3 2.5 3 2.5h2s.78-1.992 2.5-3c1 0 1 3 1 3"/></g><circle cx="15.5" cy="14.5" r="1.2" fill="DETAIL"/><path d="M9.5 25.5a.8.8 0 1 1-1.6 0 .8.8 0 0 1 1.6 0z" fill="DETAIL"/>`,
    P: `<path d="M22.5 9c-2.21 0-4 1.79-4 4 0 .89.29 1.71.78 2.38C17.33 16.5 16 18.59 16 21c0 2.03.94 3.84 2.41 5.03-3 1.06-7.41 5.55-7.41 13.47h23c0-7.92-4.41-12.41-7.41-13.47 1.47-1.19 2.41-3 2.41-5.03 0-2.41-1.33-4.5-3.28-5.62.49-.67.78-1.49.78-2.38 0-2.21-1.79-4-4-4z" fill="FILL" stroke="STROKE" stroke-width="1.6" stroke-linecap="round"/>`,
  };

  const CHESS_IMAGES = {};
  (function preloadChessSprites() {
    for (const pt of ["K", "Q", "R", "B", "N", "P"]) {
      const wSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 45 45">${CHESS_SVG_BODIES[pt]
        .replaceAll("FILL", "#FFFDF8")
        .replaceAll("STROKE", "#23201D")
        .replaceAll("DETAIL", "#23201D")}</svg>`;
      const bSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 45 45">${CHESS_SVG_BODIES[pt]
        .replaceAll("FILL", "#26282E")
        .replaceAll("STROKE", "#111317")
        .replaceAll("DETAIL", "#F3EDE2")}</svg>`;
      const wImg = new Image();
      wImg.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(wSvg);
      CHESS_IMAGES[pt] = wImg;

      const bImg = new Image();
      bImg.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(bSvg);
      CHESS_IMAGES[pt.toLowerCase()] = bImg;
    }
  })();

  const CHESS_UNI = {
    K: "♔", Q: "♕", R: "♖", B: "♗", N: "♘", P: "♙",
    k: "♚", q: "♛", r: "♜", b: "♝", n: "♞", p: "♟",
  };

  const XIANGQI_CN = {
    K: "帥", A: "仕", E: "相", H: "馬", R: "車", C: "炮", P: "兵",
    k: "將", a: "士", e: "象", h: "馬", r: "車", c: "砲", p: "卒",
  };

  // ---------- 3. 前端全局状态 ----------
  const App = {
    meta: null,
    state: null,
    stats: null,
    skin: { id: "default_sprite", name: "小唯", accent_color: "#E56B4D" },
    selectedGame: "gomoku",
    selectedDiff: "medium",
    selectedSide: "black",
    selectedGoSize: 13,
    flipped: false,
    thinking: false,
    selectedCell: null, // {r, c} for chess / xiangqi
    hoverCell: null,    // {r, c}
    hintMove: null,
    pendingPromo: null, // {fr, fc, tr, tc}
    showGoScore: false,
    goScoreData: null,
    petAvatarState: "idle",
    avatarNonce: 0,
    layout: null, // Canvas 坐标映射缓存
    toastTimer: null,
    tauntEnabled: localStorage.getItem("yuidesk_board_taunt") !== "0",
    idleTauntTimer: null,
    idleWaitCount: 0,
    tauntVisualTimer: null,
    comicPopTimer: null,
    pokeBusy: false,
  };

  // ---------- 4. 主题适配与辅助工具 ----------
  function hexToRgb(hex) {
    const clean = (hex || "#E56B4D").replace("#", "");
    const num = parseInt(clean.length === 3 ? clean.split("").map((c) => c + c).join("") : clean, 16);
    if (Number.isNaN(num)) return [229, 107, 77];
    return [(num >> 16) & 255, (num >> 8) & 255, num & 255];
  }

  function applyAccent(hex) {
    const [r, g, b] = hexToRgb(hex);
    const root = document.documentElement.style;
    root.setProperty("--accent", hex || "#E56B4D");
    const dr = Math.max(0, Math.round(r * 0.86));
    const dg = Math.max(0, Math.round(g * 0.86));
    const db = Math.max(0, Math.round(b * 0.86));
    root.setProperty("--accent-hover", `rgb(${dr}, ${dg}, ${db})`);
    root.setProperty("--accent-soft", `rgba(${r}, ${g}, ${b}, 0.11)`);
  }

  function showToast(msg) {
    const el = $("toastMsg");
    el.textContent = msg;
    el.classList.remove("hidden");
    clearTimeout(App.toastTimer);
    App.toastTimer = setTimeout(() => el.classList.add("hidden"), 2400);
  }

  function spriteUrl(state) {
    return `/api/board/avatar?state=${encodeURIComponent(state || "idle")}&skin=${encodeURIComponent(App.skin.id)}&v=${App.avatarNonce}`;
  }

  function triggerBoardShake() {
    const frame = $("boardFrame");
    if (!frame) return;
    frame.classList.remove("shake-hit");
    void frame.offsetWidth;
    frame.classList.add("shake-hit");
    setTimeout(() => frame.classList.remove("shake-hit"), 420);
  }

  function showBoardCutin(taunt, poseState) {
    const cutin = $("boardTauntCutin");
    if (!cutin || !App.tauntEnabled) return;
    $("cutinBadge").textContent = taunt.badge || "😏 挑衅中";
    $("cutinPopText").textContent = taunt.pop_text || "略略略~";
    const img = $("cutinPetImg");
    img.src = spriteUrl(poseState);

    cutin.classList.remove("hidden", "pose-laugh", "pose-smug", "mirror-dance", "above-banner");
    if (App.state?.winner) cutin.classList.add("above-banner");
    if (poseState === "taunt_laugh") cutin.classList.add("pose-laugh");
    else if (poseState === "taunt_smug") cutin.classList.add("pose-smug");
    if (!App.skin.has_taunt_frames) cutin.classList.add("mirror-dance");

    cutin.style.animation = "none";
    void cutin.offsetWidth;
    cutin.style.animation = "";

    clearTimeout(App.comicPopTimer);
    App.comicPopTimer = setTimeout(() => {
      cutin.classList.add("hidden");
    }, 2800);
  }

  function setPetVisual(state, speech, taunt = null) {
    const isTaunt = !!(taunt && taunt.is_taunt && App.tauntEnabled);
    const poseState = isTaunt ? (taunt.pose || state || "taunt") : (state || "idle");
    App.petAvatarState = poseState;

    const img = $("petAvatarImg");
    img.src = spriteUrl(poseState);

    const stage = $("petStage");
    if (stage) {
      stage.classList.remove("thinking", "taunting", "pose-laugh", "pose-smug", "mirror-dance");
      if (poseState === "thinking") {
        stage.classList.add("thinking");
      } else if (isTaunt) {
        stage.classList.add("taunting");
        if (poseState === "taunt_laugh") stage.classList.add("pose-laugh");
        else if (poseState === "taunt_smug") stage.classList.add("pose-smug");
        if (!App.skin.has_taunt_frames) stage.classList.add("mirror-dance");
      }
    }

    $("stageThinkDots")?.classList.toggle("hidden", poseState !== "thinking");
    const markEl = $("stageComicMark");
    const tagEl = $("stageFloatTag");
    if (markEl && tagEl) {
      markEl.classList.toggle("hidden", !isTaunt);
      tagEl.classList.toggle("hidden", !isTaunt);
      if (isTaunt) {
        markEl.textContent = poseState === "taunt_laugh" ? "😂" : (poseState === "taunt_smug" ? "😒" : "💢");
        tagEl.textContent = taunt.pop_text || "略略略~";
      }
    }

    const bubbleBox = $("speechBubbleBox");
    const badgeEl = $("tauntInlineBadge");
    if (bubbleBox && badgeEl) {
      bubbleBox.classList.toggle("taunt-mode", isTaunt);
      if (isTaunt) {
        badgeEl.textContent = taunt.badge || "😏 挑衅中";
        badgeEl.classList.remove("hidden");
      } else {
        badgeEl.classList.add("hidden");
      }
    }

    if (speech) {
      $("petSpeech").textContent = speech;
    }

    clearTimeout(App.tauntVisualTimer);
    if (isTaunt) {
      if (taunt.cutin) {
        showBoardCutin(taunt, poseState);
      }
      if (taunt.shake) {
        triggerBoardShake();
      }
      const altPose = poseState === "taunt_laugh" ? "taunt" : (poseState === "taunt_smug" ? "taunt" : "taunt_laugh");
      const midSwitch = App.skin.has_taunt_frames
        ? setTimeout(() => {
            if (App.petAvatarState === poseState && !App.thinking) {
              img.src = spriteUrl(altPose);
              const cutImg = $("cutinPetImg");
              if (cutImg && !$("boardTauntCutin")?.classList.contains("hidden")) {
                cutImg.src = spriteUrl(altPose);
              }
            }
          }, 1500)
        : null;

      App.tauntVisualTimer = setTimeout(() => {
        if (midSwitch) clearTimeout(midSwitch);
        stage?.classList.remove("taunting", "pose-laugh", "pose-smug", "mirror-dance");
        markEl?.classList.add("hidden");
        tagEl?.classList.add("hidden");
        if (!App.thinking && App.petAvatarState.startsWith("taunt")) {
          App.petAvatarState = "idle";
          img.src = spriteUrl("idle");
        }
      }, 3900);
    }
  }

  function clearIdleTauntTimer() {
    clearTimeout(App.idleTauntTimer);
    App.idleTauntTimer = null;
  }

  function scheduleIdleTaunt() {
    clearIdleTauntTimer();
    const st = App.state;
    if (!App.tauntEnabled || !st || st.winner || st.ai_turn || App.thinking) return;
    // 更主动积极的催促节奏：首轮思考 7.5~10 秒就开催，之后每 12~16 秒持续嘴炮跳脸！
    const delayMs = App.idleWaitCount === 0
      ? (7500 + Math.floor(Math.random() * 2500))
      : (12000 + Math.floor(Math.random() * 4000));
    App.idleTauntTimer = setTimeout(async () => {
      const cur = App.state;
      if (!App.tauntEnabled || !cur || cur.winner || cur.ai_turn || App.thinking) return;
      if (document.visibilityState === "hidden") {
        scheduleIdleTaunt();
        return;
      }
      try {
        const res = await apiFetch("/api/board/taunt", {
          method: "POST",
          body: JSON.stringify({ reason: "idle", wait_sec: Math.round(delayMs / 1000) }),
        });
        if (res.triggered && res.comment) {
          App.idleWaitCount += 1;
          SoundFX.playTaunt(res.taunt?.sound || "blep");
          setPetVisual(res.pet_state || "taunt_smug", res.comment, res.taunt);
        }
      } catch (_err) {
        // 静默忽略网络抖动
      } finally {
        scheduleIdleTaunt();
      }
    }, delayMs);
  }

  async function triggerPokeBanter() {
    if (App.pokeBusy || App.thinking) return;
    App.pokeBusy = true;
    const stage = $("petStage");
    if (stage) {
      stage.classList.remove("poked");
      void stage.offsetWidth;
      stage.classList.add("poked");
      setTimeout(() => stage.classList.remove("poked"), 380);
    }
    const lines = App.meta?.poke_lines || ["就这？放马过来！"];
    const playerLine = lines[Math.floor(Math.random() * lines.length)];
    showToast(`你：「${playerLine}」`);
    try {
      const res = await apiFetch("/api/board/taunt", {
        method: "POST",
        body: JSON.stringify({ reason: "poke", player_line: playerLine }),
      });
      if (res.triggered && res.comment) {
        if (App.tauntEnabled) SoundFX.playTaunt(res.taunt?.sound || "blep");
        setPetVisual(
          res.pet_state || "taunt",
          res.comment,
          res.taunt || { is_taunt: true, badge: "💥 急眼互呛", pop_text: "急了急了!", pose: "taunt", cutin: true, shake: true }
        );
      }
    } catch (err) {
      showToast(err.message || "互呛失败");
    } finally {
      setTimeout(() => { App.pokeBusy = false; }, 500);
    }
  }

  function syncTauntToggleUI() {
    const btn = $("btnTauntToggle");
    if (!btn) return;
    btn.textContent = App.tauntEnabled ? "挑衅: 开" : "挑衅: 关";
    btn.classList.toggle("active-tool", App.tauntEnabled);
  }

  async function apiFetch(url, options = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || `请求失败 (${res.status})`);
    }
    return data;
  }

  // ---------- 5. UI 面板同步 ----------
  function getGameMeta(gid) {
    return (App.meta?.games || []).find((g) => g.id === gid) || null;
  }

  function getDiffMeta(did) {
    return (App.meta?.difficulties || []).find((d) => d.id === did) || null;
  }

  function sideLabelCn(game, side) {
    if (game === "xiangqi") return side === "red" ? "红方" : "黑方";
    return side === "white" ? "白方" : "黑方";
  }

  function syncControlsUI() {
    const gMeta = getGameMeta(App.selectedGame);
    const dMeta = getDiffMeta(App.selectedDiff);

    document.querySelectorAll(".game-tab").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.game === App.selectedGame);
    });
    document.querySelectorAll(".diff-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.diff === App.selectedDiff);
    });

    if (gMeta) {
      $("gameDescText").textContent = gMeta.desc;
      // 执子选择按钮
      const seg = $("sideSegGroup");
      seg.innerHTML = "";
      gMeta.sides.forEach((s) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "seg-btn" + (s.id === App.selectedSide ? " active" : "");
        b.textContent = s.label;
        b.addEventListener("click", () => {
          if (App.selectedSide !== s.id) {
            App.selectedSide = s.id;
            startNewGame(true);
          }
        });
        seg.appendChild(b);
      });
    }

    const isGo = App.selectedGame === "go";
    $("goSizeRow").classList.toggle("hidden", !isGo);
    $("goActionsRow").classList.toggle("hidden", !isGo);
    document.querySelectorAll("#goSizeGroup .seg-btn").forEach((b) => {
      b.classList.toggle("active", Number(b.dataset.size) === App.selectedGoSize);
    });

    // 翻转按钮仅国际象棋与中国象棋有意义
    const canFlip = App.selectedGame === "chess" || App.selectedGame === "xiangqi";
    $("btnFlipBoard").classList.toggle("hidden", !canFlip);

    if (dMeta) {
      const stars = "★".repeat(dMeta.stars);
      $("currentDiffChip").textContent = `${dMeta.name} ${stars}`;
      $("diffDesc").textContent = dMeta.desc;
      $("rewardHint").textContent = `胜局 +${dMeta.reward_coins} 零花钱`;
    }
    $("petNameLabel").textContent = App.skin.name || "助手";
  }

  function syncMatchUI(reward = null) {
    const st = App.state;
    if (!st) return;

    const pSideText = sideLabelCn(st.game, st.player_side);
    const firstSide = st.game === "chess" ? "white" : (st.game === "xiangqi" ? "red" : "black");
    const orderText = st.player_side === firstSide ? "先手" : "后手";
    $("matchSideInfo").textContent = `你执${pSideText}${orderText} · 第 ${st.move_count} 手`;

    const pill = $("turnStatusPill");
    pill.className = "status-pill";
    if (st.winner) {
      pill.classList.add("finished");
      if (st.winner === "draw") {
        pill.textContent = "本局和棋";
      } else if (st.winner === st.player_side) {
        pill.textContent = "恭喜你获胜！";
      } else {
        pill.textContent = `${App.skin.name} 获胜`;
      }
    } else if (App.thinking || st.ai_turn) {
      pill.classList.add("thinking");
      pill.textContent = `${App.skin.name} 思考中...`;
    } else if (st.in_check) {
      pill.classList.add("check");
      pill.textContent = "被将军！请应将";
    } else {
      pill.textContent = `轮到你落子 (${pSideText})`;
    }

    $("btnUndo").disabled = !st.can_undo || App.thinking;
    $("btnHint").disabled = !!st.winner || App.thinking || st.ai_turn;
    $("btnResign").disabled = !!st.winner || App.thinking;
    if (st.game === "go") {
      $("btnGoPass").disabled = !!st.winner || App.thinking || st.ai_turn;
      $("btnGoScore").classList.toggle("active-toggle", App.showGoScore);
    }

    // 终局结果卡片
    const banner = $("resultBanner");
    if (st.winner) {
      banner.classList.remove("hidden");
      let title = "本局弈和";
      if (st.winner === st.player_side) title = "🎉 恭喜你获胜！";
      else if (st.winner !== "draw") title = `🏆 ${App.skin.name} 获胜`;

      const details = [];
      if (st.end_reason) details.push(st.end_reason);
      if (st.game === "go" && st.final_score) {
        const fs = st.final_score;
        details.push(`黑 ${fs.black_score} 目 : 白 ${fs.white_score} 目（贴 ${fs.komi} 目）`);
      }
      if (reward && reward.coins) {
        details.push(`养成奖励：+${reward.coins} 零花钱，+${reward.exp} 经验`);
      }
      $("resultTitle").textContent = title;
      $("resultSub").textContent = details.join(" · ") || "精彩的对局！";
    } else {
      banner.classList.add("hidden");
    }

    // 附加对局信息（围棋提子与形势 / 象棋吃子）
    const extraCard = $("extraInfoCard");
    const extraBody = $("extraInfoBody");
    if (st.game === "go") {
      extraCard.classList.remove("hidden");
      $("extraInfoTitle").textContent = "围棋提子与形势";
      $("extraInfoSub").textContent = `${st.size}路 · 贴${st.komi}目`;
      const cap = st.captures || { black: 0, white: 0 };
      let html = `
        <div class="stat-row"><span>黑方提子：<strong>${cap.black}</strong></span><span>白方提子：<strong>${cap.white}</strong></span></div>
      `;
      const sc = st.final_score || (App.showGoScore ? App.goScoreData : null);
      if (sc) {
        const leadTxt = sc.leader === "draw"
          ? "势均力敌"
          : `${sc.leader === "black" ? "黑" : "白"}方领先 ${sc.diff} 目`;
        html += `<div class="stat-row"><span>黑 ${sc.black_score} : 白 ${sc.white_score}</span><strong>${leadTxt}</strong></div>`;
      }
      extraBody.innerHTML = html;
    } else if (st.game === "chess" || st.game === "xiangqi") {
      const cap = st.captured || {};
      const sideA = st.game === "chess" ? "white" : "red";
      const sideB = "black";
      const listA = cap[sideA] || [];
      const listB = cap[sideB] || [];
      if (listA.length || listB.length) {
        extraCard.classList.remove("hidden");
        $("extraInfoTitle").textContent = "吃子战果";
        $("extraInfoSub").textContent = "";
        const fmt = (arr) => arr.map((p) => (st.game === "chess" ? (CHESS_UNI[p] || p) : (XIANGQI_CN[p] || p))).join(" ");
        extraBody.innerHTML = `
          <div class="stat-row"><span>${sideLabelCn(st.game, sideA)}吃子</span><span class="captured-strip">${fmt(listA) || "—"}</span></div>
          <div class="stat-row"><span>${sideLabelCn(st.game, sideB)}吃子</span><span class="captured-strip">${fmt(listB) || "—"}</span></div>
        `;
      } else {
        extraCard.classList.add("hidden");
      }
    } else {
      extraCard.classList.add("hidden");
    }

    // 着法记录
    const moveList = $("moveList");
    const hist = st.history || [];
    if (!hist.length) {
      moveList.innerHTML = `<div class="move-empty">落子后将在此记录棋谱</div>`;
    } else {
      moveList.innerHTML = hist
        .map(
          (m, idx) => `
          <div class="move-item${idx === hist.length - 1 ? " latest" : ""}">
            <span class="move-ply">${m.ply}.</span>
            <span>${m.notation}</span>
          </div>`
        )
        .join("");
      moveList.scrollTop = moveList.scrollHeight;
    }

    // 战绩统计
    const rec = App.stats?.by_game?.[st.game]?.[st.difficulty] || { wins: 0, draws: 0, losses: 0 };
    $("statsPill").textContent = `本档 ${rec.wins}胜 ${rec.draws}和 ${rec.losses}负`;
  }

  // ---------- 6. 高清 Canvas 尺寸与绘制引擎 ----------
  function computeBoardPixelSize() {
    const stage = $("boardStage");
    const availW = Math.max(300, stage.clientWidth - 28);
    const availH = Math.max(300, stage.clientHeight - 28);
    const isXiangqi = App.state && App.state.game === "xiangqi";
    if (isXiangqi) {
      // 中国象棋 9×10 宽高比约 9.2 : 10.2
      const ratio = 9.2 / 10.2;
      let h = availH;
      let w = h * ratio;
      if (w > availW) {
        w = availW;
        h = w / ratio;
      }
      return { w: Math.floor(w), h: Math.floor(h) };
    }
    const s = Math.floor(Math.min(availW, availH));
    return { w: s, h: s };
  }

  function resizeAndRender() {
    const canvas = $("boardCanvas");
    const { w, h } = computeBoardPixelSize();
    const dpr = window.devicePixelRatio || 1;
    canvas.style.width = `${w}px`;
    canvas.style.height = `${h}px`;
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);

    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    renderBoard(ctx, w, h);
  }

  function drawWoodBackground(ctx, w, h, light = "#E8C382", mid = "#DCB068", dark = "#CE9E53") {
    const grad = ctx.createLinearGradient(0, 0, w, h);
    grad.addColorStop(0, light);
    grad.addColorStop(0.55, mid);
    grad.addColorStop(1, dark);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);

    // 细腻木纹横线
    ctx.save();
    ctx.strokeStyle = "rgba(110, 68, 22, 0.065)";
    ctx.lineWidth = 1;
    for (let y = 6; y < h; y += 9) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.bezierCurveTo(w * 0.33, y + Math.sin(y * 0.08) * 2.5, w * 0.66, y - Math.cos(y * 0.07) * 2.5, w, y);
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawStone(ctx, x, y, r, color, alpha = 1.0) {
    ctx.save();
    ctx.globalAlpha = alpha;
    // 柔影
    ctx.beginPath();
    ctx.arc(x + r * 0.12, y + r * 0.16, r * 0.98, 0, Math.PI * 2);
    ctx.fillStyle = "rgba(25, 18, 10, 0.32)";
    ctx.fill();

    // 立体渐变棋子
    const grad = ctx.createRadialGradient(x - r * 0.32, y - r * 0.32, r * 0.08, x, y, r);
    if (color === 1) {
      grad.addColorStop(0, "#5B606A");
      grad.addColorStop(0.32, "#24272D");
      grad.addColorStop(1, "#0B0D11");
    } else {
      grad.addColorStop(0, "#FFFFFF");
      grad.addColorStop(0.68, "#F1EDE4");
      grad.addColorStop(1, "#C9C1B3");
    }
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fillStyle = grad;
    ctx.fill();
    ctx.strokeStyle = color === 1 ? "rgba(0,0,0,0.45)" : "rgba(120,108,92,0.45)";
    ctx.lineWidth = 0.8;
    ctx.stroke();
    ctx.restore();
  }

  function drawHintArrow(ctx, x1, y1, x2, y2) {
    ctx.save();
    const angle = Math.atan2(y2 - y1, x2 - x1);
    const headLen = 14;
    ctx.strokeStyle = "rgba(234, 179, 8, 0.92)";
    ctx.fillStyle = "rgba(234, 179, 8, 0.92)";
    ctx.lineWidth = 5;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2 - Math.cos(angle) * 10, y2 - Math.sin(angle) * 10);
    ctx.stroke();

    ctx.beginPath();
    ctx.moveTo(x2, y2);
    ctx.lineTo(x2 - headLen * Math.cos(angle - Math.PI / 6), y2 - headLen * Math.sin(angle - Math.PI / 6));
    ctx.lineTo(x2 - headLen * Math.cos(angle + Math.PI / 6), y2 - headLen * Math.sin(angle + Math.PI / 6));
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  function renderGridGame(ctx, w, h, st) {
    const N = st.size;
    const isGo = st.game === "go";
    drawWoodBackground(ctx, w, h);

    const pad = Math.max(24, Math.min(34, w * 0.062));
    const span = w - pad * 2;
    const cell = span / (N - 1);
    App.layout = { type: "grid", N, pad, cell, w, h };

    // 坐标标注
    ctx.save();
    ctx.fillStyle = "rgba(78, 52, 22, 0.72)";
    ctx.font = `600 ${Math.max(9, Math.min(11, cell * 0.34))}px "Segoe UI", sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const letters = isGo ? "ABCDEFGHJKLMNOPQRST" : "ABCDEFGHIJKLMNO";
    for (let i = 0; i < N; i++) {
      const x = pad + i * cell;
      const y = pad + i * cell;
      ctx.fillText(letters[i], x, pad * 0.44);
      ctx.fillText(String(N - i), pad * 0.44, y);
    }
    ctx.restore();

    // 网格线
    ctx.save();
    ctx.strokeStyle = "#4A3319";
    for (let i = 0; i < N; i++) {
      const pos = Math.round(pad + i * cell) + 0.5;
      ctx.lineWidth = i === 0 || i === N - 1 ? 1.6 : 0.9;
      ctx.beginPath();
      ctx.moveTo(pad, pos);
      ctx.lineTo(pad + span, pos);
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(pos, pad);
      ctx.lineTo(pos, pad + span);
      ctx.stroke();
    }
    ctx.restore();

    // 星位
    let stars = [];
    if (N === 15) stars = [[3,3],[3,11],[7,7],[11,3],[11,11]];
    else if (N === 9) stars = [[2,2],[2,6],[4,4],[6,2],[6,6]];
    else if (N === 13) stars = [[3,3],[3,9],[6,6],[9,3],[9,9]];
    else if (N === 19) stars = [[3,3],[3,9],[3,15],[9,3],[9,9],[9,15],[15,3],[15,9],[15,15]];
    ctx.fillStyle = "#3D2912";
    const sr = Math.max(2.6, cell * 0.11);
    for (const [r, c] of stars) {
      ctx.beginPath();
      ctx.arc(pad + c * cell, pad + r * cell, sr, 0, Math.PI * 2);
      ctx.fill();
    }

    // 围棋形势判断 / 终局地盘归属可视化
    const scoreObj = isGo ? (st.final_score || (App.showGoScore ? App.goScoreData : null)) : null;
    if (scoreObj && scoreObj.ownership) {
      const sq = cell * 0.34;
      for (let r = 0; r < N; r++) {
        for (let c = 0; c < N; c++) {
          if (st.board[r][c] !== 0) continue;
          const v = scoreObj.ownership[r][c];
          if (Math.abs(v) < 0.25) continue;
          const cx = pad + c * cell;
          const cy = pad + r * cell;
          ctx.fillStyle = v > 0
            ? `rgba(18, 22, 30, ${Math.min(0.68, Math.abs(v) * 0.75)})`
            : `rgba(255, 255, 255, ${Math.min(0.84, Math.abs(v) * 0.9)})`;
          ctx.fillRect(cx - sq / 2, cy - sq / 2, sq, sq);
          ctx.strokeStyle = v > 0 ? "rgba(255,255,255,0.25)" : "rgba(80,70,55,0.45)";
          ctx.lineWidth = 0.8;
          ctx.strokeRect(cx - sq / 2, cy - sq / 2, sq, sq);
        }
      }
    }

    // 打劫禁着点标记
    if (isGo && st.ko_point) {
      const [kr, kc] = st.ko_point;
      const kx = pad + kc * cell;
      const ky = pad + kr * cell;
      const ks = cell * 0.22;
      ctx.save();
      ctx.strokeStyle = "#DC2626";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(kx - ks, ky - ks);
      ctx.lineTo(kx + ks, ky + ks);
      ctx.moveTo(kx + ks, ky - ks);
      ctx.lineTo(kx - ks, ky + ks);
      ctx.stroke();
      ctx.restore();
    }

    // 棋子
    const stoneR = cell * 0.455;
    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        const v = st.board[r][c];
        if (v === 1 || v === 2) {
          drawStone(ctx, pad + c * cell, pad + r * cell, stoneR, v);
        }
      }
    }

    // 悬停预览落子
    if (App.hoverCell && !st.winner && !st.ai_turn && !App.thinking) {
      const { r, c } = App.hoverCell;
      if (r >= 0 && r < N && c >= 0 && c < N && st.board[r][c] === 0) {
        const myColor = st.player_side === "black" ? 1 : 2;
        drawStone(ctx, pad + c * cell, pad + r * cell, stoneR, myColor, 0.42);
      }
    }

    // 最后一步高亮圈
    if (st.last_move) {
      const [lr, lc] = st.last_move;
      const lx = pad + lc * cell;
      const ly = pad + lr * cell;
      const v = st.board[lr]?.[lc];
      ctx.save();
      ctx.beginPath();
      ctx.arc(lx, ly, stoneR * 0.36, 0, Math.PI * 2);
      ctx.strokeStyle = v === 1 ? "#FBBF24" : "#DC2626";
      ctx.lineWidth = 2.2;
      ctx.stroke();
      ctx.restore();
    }

    // 提示点高亮
    if (App.hintMove && App.hintMove.r !== undefined) {
      const hx = pad + App.hintMove.c * cell;
      const hy = pad + App.hintMove.r * cell;
      ctx.save();
      ctx.beginPath();
      ctx.arc(hx, hy, stoneR * 0.72, 0, Math.PI * 2);
      ctx.strokeStyle = "#EAB308";
      ctx.lineWidth = 3;
      ctx.setLineDash([4, 3]);
      ctx.stroke();
      ctx.restore();
    }

    // 五子棋连五金光束
    if (!isGo && st.win_line && st.win_line.length >= 5) {
      const first = st.win_line[0];
      const last = st.win_line[st.win_line.length - 1];
      ctx.save();
      ctx.strokeStyle = "rgba(250, 204, 21, 0.88)";
      ctx.lineWidth = Math.max(5, cell * 0.22);
      ctx.lineCap = "round";
      ctx.shadowColor = "rgba(245, 158, 11, 0.75)";
      ctx.shadowBlur = 12;
      ctx.beginPath();
      ctx.moveTo(pad + first[1] * cell, pad + first[0] * cell);
      ctx.lineTo(pad + last[1] * cell, pad + last[0] * cell);
      ctx.stroke();
      ctx.restore();
    }
  }

  function renderChess(ctx, w, h, st) {
    const flip = App.flipped;
    const border = Math.max(18, Math.round(w * 0.042));
    const boardSpan = w - border * 2;
    const sq = boardSpan / 8;
    App.layout = { type: "chess", border, sq, flip, w, h };

    // 深胡桃木边框
    ctx.fillStyle = "#4A3424";
    ctx.fillRect(0, 0, w, h);

    const toDisp = (r, c) => (flip ? [7 - r, 7 - c] : [r, c]);

    // 8×8 棋盘格
    for (let r = 0; r < 8; r++) {
      for (let c = 0; c < 8; c++) {
        const [dr, dc] = toDisp(r, c);
        const x = border + dc * sq;
        const y = border + dr * sq;
        const isLight = (r + c) % 2 === 0;
        ctx.fillStyle = isLight ? "#F0D9B5" : "#B58863";
        ctx.fillRect(x, y, sq + 0.5, sq + 0.5);

        // 上一步起止格高亮
        if (st.last_move && ((st.last_move.fr === r && st.last_move.fc === c) || (st.last_move.tr === r && st.last_move.tc === c))) {
          ctx.fillStyle = "rgba(245, 208, 66, 0.44)";
          ctx.fillRect(x, y, sq, sq);
        }

        // 选中格高亮
        if (App.selectedCell && App.selectedCell.r === r && App.selectedCell.c === c) {
          ctx.fillStyle = "rgba(74, 144, 226, 0.42)";
          ctx.fillRect(x, y, sq, sq);
        }

        // 被将军红光警示
        if (st.check_square && st.check_square[0] === r && st.check_square[1] === c) {
          const rg = ctx.createRadialGradient(x + sq / 2, y + sq / 2, sq * 0.1, x + sq / 2, y + sq / 2, sq * 0.58);
          rg.addColorStop(0, "rgba(239, 68, 68, 0.85)");
          rg.addColorStop(1, "rgba(239, 68, 68, 0)");
          ctx.fillStyle = rg;
          ctx.fillRect(x, y, sq, sq);
        }
      }
    }

    // 坐标标注
    ctx.save();
    ctx.fillStyle = "#E8D7BE";
    ctx.font = `600 ${Math.max(10, Math.min(12, border * 0.56))}px "Segoe UI", sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (let i = 0; i < 8; i++) {
      const fileIdx = flip ? 7 - i : i;
      const rankNum = flip ? i + 1 : 8 - i;
      ctx.fillText(String.fromCharCode(97 + fileIdx), border + (i + 0.5) * sq, h - border / 2);
      ctx.fillText(String(rankNum), border / 2, border + (i + 0.5) * sq);
    }
    ctx.restore();

    // 合法着法提示圆点/吃子圆环
    if (App.selectedCell && st.legal_moves) {
      const key = `${App.selectedCell.r},${App.selectedCell.c}`;
      const list = st.legal_moves[key] || [];
      for (const mv of list) {
        const [dr, dc] = toDisp(mv.tr, mv.tc);
        const cx = border + (dc + 0.5) * sq;
        const cy = border + (dr + 0.5) * sq;
        ctx.save();
        if (mv.capture) {
          ctx.beginPath();
          ctx.arc(cx, cy, sq * 0.44, 0, Math.PI * 2);
          ctx.strokeStyle = "rgba(220, 38, 38, 0.72)";
          ctx.lineWidth = Math.max(3, sq * 0.08);
          ctx.stroke();
        } else {
          ctx.beginPath();
          ctx.arc(cx, cy, sq * 0.16, 0, Math.PI * 2);
          ctx.fillStyle = "rgba(22, 163, 74, 0.58)";
          ctx.fill();
        }
        ctx.restore();
      }
    }

    // 棋子
    for (let r = 0; r < 8; r++) {
      for (let c = 0; c < 8; c++) {
        const p = st.board[r][c];
        if (!p) continue;
        const [dr, dc] = toDisp(r, c);
        const x = border + dc * sq;
        const y = border + dr * sq;
        const img = CHESS_IMAGES[p];
        const padP = sq * 0.06;
        if (img && img.complete && img.naturalWidth > 0) {
          ctx.save();
          ctx.shadowColor = "rgba(0, 0, 0, 0.25)";
          ctx.shadowBlur = 4;
          ctx.shadowOffsetY = 2;
          ctx.drawImage(img, x + padP, y + padP, sq - padP * 2, sq - padP * 2);
          ctx.restore();
        } else {
          ctx.save();
          ctx.font = `${Math.round(sq * 0.74)}px serif`;
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillStyle = p === p.toUpperCase() ? "#FFFFFF" : "#18181B";
          ctx.fillText(CHESS_UNI[p] || p, x + sq / 2, y + sq / 2 + 2);
          ctx.restore();
        }
      }
    }

    // 提示箭头
    if (App.hintMove && App.hintMove.fr !== undefined) {
      const [dr1, dc1] = toDisp(App.hintMove.fr, App.hintMove.fc);
      const [dr2, dc2] = toDisp(App.hintMove.tr, App.hintMove.tc);
      drawHintArrow(
        ctx,
        border + (dc1 + 0.5) * sq,
        border + (dr1 + 0.5) * sq,
        border + (dc2 + 0.5) * sq,
        border + (dr2 + 0.5) * sq
      );
    }
  }

  function renderXiangqi(ctx, w, h, st) {
    const flip = App.flipped;
    drawWoodBackground(ctx, w, h, "#EED198", "#E2BC76", "#D4A75A");

    const padX = Math.max(26, w * 0.075);
    const padY = Math.max(26, h * 0.068);
    const cellX = (w - padX * 2) / 8;
    const cellY = (h - padY * 2) / 9;
    const cell = Math.min(cellX, cellY);
    const ox = (w - cell * 8) / 2;
    const oy = (h - cell * 9) / 2;
    App.layout = { type: "xiangqi", ox, oy, cell, flip, w, h };

    const toDisp = (r, c) => (flip ? [9 - r, 8 - c] : [r, c]);
    const ptX = (dc) => ox + dc * cell;
    const ptY = (dr) => oy + dr * cell;

    // 外装饰双线框
    ctx.save();
    ctx.strokeStyle = "#5B3A19";
    ctx.lineWidth = 2.6;
    ctx.strokeRect(ox - 6, oy - 6, cell * 8 + 12, cell * 9 + 12);
    ctx.lineWidth = 1.2;
    ctx.strokeRect(ox, oy, cell * 8, cell * 9);

    // 10 条横线
    for (let r = 1; r < 9; r++) {
      const y = Math.round(ptY(r)) + 0.5;
      ctx.beginPath();
      ctx.moveTo(ox, y);
      ctx.lineTo(ox + cell * 8, y);
      ctx.stroke();
    }

    // 9 条竖线（中间 7 条在楚河汉界断开）
    for (let c = 1; c < 8; c++) {
      const x = Math.round(ptX(c)) + 0.5;
      ctx.beginPath();
      ctx.moveTo(x, oy);
      ctx.lineTo(x, ptY(4));
      ctx.moveTo(x, ptY(5));
      ctx.lineTo(x, oy + cell * 9);
      ctx.stroke();
    }

    // 上下九宫斜线
    ctx.beginPath();
    ctx.moveTo(ptX(3), ptY(0));
    ctx.lineTo(ptX(5), ptY(2));
    ctx.moveTo(ptX(5), ptY(0));
    ctx.lineTo(ptX(3), ptY(2));
    ctx.moveTo(ptX(3), ptY(7));
    ctx.lineTo(ptX(5), ptY(9));
    ctx.moveTo(ptX(5), ptY(7));
    ctx.lineTo(ptX(3), ptY(9));
    ctx.stroke();

    // 炮位与兵卒位十字折角标记
    const marks = [
      [2, 1], [2, 7], [7, 1], [7, 7],
      [3, 0], [3, 2], [3, 4], [3, 6], [3, 8],
      [6, 0], [6, 2], [6, 4], [6, 6], [6, 8],
    ];
    const mGap = Math.max(3, cell * 0.08);
    const mLen = Math.max(5, cell * 0.14);
    for (const [mr, mc] of marks) {
      const mx = ptX(mc);
      const my = ptY(mr);
      const sides = [
        [-1, -1], [1, -1], [-1, 1], [1, 1],
      ];
      for (const [sx, sy] of sides) {
        if (mc === 0 && sx < 0) continue;
        if (mc === 8 && sx > 0) continue;
        ctx.beginPath();
        ctx.moveTo(mx + sx * (mGap + mLen), my + sy * mGap);
        ctx.lineTo(mx + sx * mGap, my + sy * mGap);
        ctx.lineTo(mx + sx * mGap, my + sy * (mGap + mLen));
        ctx.stroke();
      }
    }

    // 楚河 · 汉界书法字样
    ctx.fillStyle = "rgba(86, 52, 20, 0.78)";
    ctx.font = `700 ${Math.round(cell * 0.54)}px "KaiTi", "STKaiti", "FangSong", serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const riverY = oy + cell * 4.5;
    ctx.fillText(flip ? "漢 界" : "楚 河", ox + cell * 2, riverY);
    ctx.fillText(flip ? "楚 河" : "漢 界", ox + cell * 6, riverY);
    ctx.restore();

    // 上一步起点/终点标记框
    if (st.last_move) {
      const [dr1, dc1] = toDisp(st.last_move.fr, st.last_move.fc);
      const [dr2, dc2] = toDisp(st.last_move.tr, st.last_move.tc);
      ctx.save();
      ctx.strokeStyle = "rgba(37, 99, 235, 0.75)";
      ctx.lineWidth = 2.2;
      const boxR = cell * 0.45;
      ctx.strokeRect(ptX(dc1) - boxR, ptY(dr1) - boxR, boxR * 2, boxR * 2);
      ctx.strokeStyle = "rgba(234, 179, 8, 0.92)";
      ctx.strokeRect(ptX(dc2) - boxR, ptY(dr2) - boxR, boxR * 2, boxR * 2);
      ctx.restore();
    }

    // 绘制雕木象棋子
    const pieceR = cell * 0.44;
    for (let r = 0; r < 10; r++) {
      for (let c = 0; c < 9; c++) {
        const p = st.board[r][c];
        if (!p) continue;
        const [dr, dc] = toDisp(r, c);
        const cx = ptX(dc);
        const cy = ptY(dr);
        const isRed = p === p.toUpperCase();
        const isSel = App.selectedCell && App.selectedCell.r === r && App.selectedCell.c === c;
        const isCheckKing = st.check_square && st.check_square[0] === r && st.check_square[1] === c;

        ctx.save();
        if (isCheckKing) {
          const rg = ctx.createRadialGradient(cx, cy, pieceR * 0.3, cx, cy, pieceR * 1.35);
          rg.addColorStop(0, "rgba(239, 68, 68, 0.85)");
          rg.addColorStop(1, "rgba(239, 68, 68, 0)");
          ctx.fillStyle = rg;
          ctx.beginPath();
          ctx.arc(cx, cy, pieceR * 1.35, 0, Math.PI * 2);
          ctx.fill();
        }

        const lift = isSel ? -2.5 : 0;
        // 棋子阴影
        ctx.beginPath();
        ctx.arc(cx + 1.8, cy + 2.8, pieceR, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(42, 26, 10, 0.34)";
        ctx.fill();

        // 木质主体圆盘
        const grad = ctx.createRadialGradient(cx - pieceR * 0.3, cy + lift - pieceR * 0.3, pieceR * 0.1, cx, cy + lift, pieceR);
        grad.addColorStop(0, "#FFF9EB");
        grad.addColorStop(0.7, "#F2DFBA");
        grad.addColorStop(1, "#D2B078");
        ctx.beginPath();
        ctx.arc(cx, cy + lift, pieceR, 0, Math.PI * 2);
        ctx.fillStyle = grad;
        ctx.fill();

        ctx.strokeStyle = isSel ? "#2563EB" : "#8B6232";
        ctx.lineWidth = isSel ? 2.6 : 1.4;
        ctx.stroke();

        // 内色环
        const ink = isRed ? "#B91C1C" : "#1C2128";
        ctx.beginPath();
        ctx.arc(cx, cy + lift, pieceR * 0.82, 0, Math.PI * 2);
        ctx.strokeStyle = ink;
        ctx.lineWidth = 1.25;
        ctx.stroke();

        // 楷体字
        ctx.fillStyle = ink;
        ctx.font = `700 ${Math.round(pieceR * 1.18)}px "KaiTi", "STKaiti", "SimSun", serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(XIANGQI_CN[p] || p, cx, cy + lift + 1.5);
        ctx.restore();
      }
    }

    // 选中棋子的合法着法提示
    if (App.selectedCell && st.legal_moves) {
      const key = `${App.selectedCell.r},${App.selectedCell.c}`;
      const list = st.legal_moves[key] || [];
      for (const mv of list) {
        const [dr, dc] = toDisp(mv.tr, mv.tc);
        const cx = ptX(dc);
        const cy = ptY(dr);
        ctx.save();
        if (mv.capture) {
          ctx.beginPath();
          ctx.arc(cx, cy, pieceR * 1.06, 0, Math.PI * 2);
          ctx.strokeStyle = "rgba(220, 38, 38, 0.86)";
          ctx.lineWidth = 2.6;
          ctx.stroke();
        } else {
          ctx.beginPath();
          ctx.arc(cx, cy, cell * 0.14, 0, Math.PI * 2);
          ctx.fillStyle = "rgba(22, 163, 74, 0.72)";
          ctx.fill();
        }
        ctx.restore();
      }
    }

    // 提示箭头
    if (App.hintMove && App.hintMove.fr !== undefined) {
      const [dr1, dc1] = toDisp(App.hintMove.fr, App.hintMove.fc);
      const [dr2, dc2] = toDisp(App.hintMove.tr, App.hintMove.tc);
      drawHintArrow(ctx, ptX(dc1), ptY(dr1), ptX(dc2), ptY(dr2));
    }
  }

  function renderBoard(ctx, w, h) {
    const st = App.state;
    if (!st) return;
    ctx.clearRect(0, 0, w, h);
    if (st.game === "gomoku" || st.game === "go") {
      renderGridGame(ctx, w, h, st);
    } else if (st.game === "chess") {
      renderChess(ctx, w, h, st);
    } else if (st.game === "xiangqi") {
      renderXiangqi(ctx, w, h, st);
    }
  }

  // ---------- 7. Canvas 鼠标交互 ----------
  function canvasEventToCell(ev) {
    const canvas = $("boardCanvas");
    const rect = canvas.getBoundingClientRect();
    const x = ev.clientX - rect.left;
    const y = ev.clientY - rect.top;
    const L = App.layout;
    if (!L) return null;

    if (L.type === "grid") {
      const c = Math.round((x - L.pad) / L.cell);
      const r = Math.round((y - L.pad) / L.cell);
      if (r < 0 || r >= L.N || c < 0 || c >= L.N) return null;
      const dist = Math.hypot(x - (L.pad + c * L.cell), y - (L.pad + r * L.cell));
      if (dist > L.cell * 0.48) return null;
      return { r, c };
    }
    if (L.type === "chess") {
      const dc = Math.floor((x - L.border) / L.sq);
      const dr = Math.floor((y - L.border) / L.sq);
      if (dr < 0 || dr >= 8 || dc < 0 || dc >= 8) return null;
      return L.flip ? { r: 7 - dr, c: 7 - dc } : { r: dr, c: dc };
    }
    if (L.type === "xiangqi") {
      const dc = Math.round((x - L.ox) / L.cell);
      const dr = Math.round((y - L.oy) / L.cell);
      if (dr < 0 || dr >= 10 || dc < 0 || dc >= 9) return null;
      const dist = Math.hypot(x - (L.ox + dc * L.cell), y - (L.oy + dr * L.cell));
      if (dist > L.cell * 0.48) return null;
      return L.flip ? { r: 9 - dr, c: 8 - dc } : { r: dr, c: dc };
    }
    return null;
  }

  function isOwnPiece(st, r, c) {
    const p = st.board[r]?.[c];
    if (!p) return false;
    if (st.game === "chess") {
      return st.player_side === "white" ? p === p.toUpperCase() : p === p.toLowerCase();
    }
    if (st.game === "xiangqi") {
      return st.player_side === "red" ? p === p.toUpperCase() : p === p.toLowerCase();
    }
    return false;
  }

  async function onBoardClick(ev) {
    const st = App.state;
    if (!st || st.winner || st.ai_turn || App.thinking) return;
    if (!$("promoOverlay").classList.contains("hidden")) return;

    const cell = canvasEventToCell(ev);
    if (!cell) return;

    if (st.game === "gomoku" || st.game === "go") {
      if (st.board[cell.r][cell.c] !== 0) return;
      await submitPlayerMove({ r: cell.r, c: cell.c });
      return;
    }

    // 国际象棋 & 中国象棋：先选子再点目标格
    if (App.selectedCell) {
      const key = `${App.selectedCell.r},${App.selectedCell.c}`;
      const list = (st.legal_moves && st.legal_moves[key]) || [];
      const hit = list.find((m) => m.tr === cell.r && m.tc === cell.c);
      if (hit) {
        if (st.game === "chess" && hit.promo) {
          App.pendingPromo = {
            fr: App.selectedCell.r,
            fc: App.selectedCell.c,
            tr: cell.r,
            tc: cell.c,
          };
          $("promoOverlay").classList.remove("hidden");
          return;
        }
        const mv = { fr: App.selectedCell.r, fc: App.selectedCell.c, tr: cell.r, tc: cell.c };
        App.selectedCell = null;
        await submitPlayerMove(mv);
        return;
      }
    }

    if (isOwnPiece(st, cell.r, cell.c)) {
      const key = `${cell.r},${cell.c}`;
      if (st.legal_moves && st.legal_moves[key] && st.legal_moves[key].length > 0) {
        App.selectedCell = cell;
        resizeAndRender();
      } else {
        App.selectedCell = null;
        showToast("这颗棋子当前没有可走的位置");
        resizeAndRender();
      }
    } else if (App.selectedCell) {
      App.selectedCell = null;
      resizeAndRender();
    }
  }

  // ---------- 8. 对局动作流（玩家落子 -> 助手思考落子） ----------
  function playEventSound(game, moveInfo, state) {
    if (state.winner) {
      SoundFX.playFanfare(state.winner === state.player_side);
      return;
    }
    const ev = moveInfo?.event || "move";
    if (ev === "check") {
      SoundFX.playCheck();
    } else if (ev === "capture") {
      SoundFX.playCapture();
    } else if (game === "gomoku" || game === "go") {
      SoundFX.playStone();
    } else {
      SoundFX.playPiece();
    }
  }

  async function submitPlayerMove(move) {
    clearIdleTauntTimer();
    App.idleWaitCount = 0;
    App.hintMove = null;
    App.selectedCell = null;
    try {
      const res = await apiFetch("/api/board/move", {
        method: "POST",
        body: JSON.stringify({ move }),
      });
      App.state = res.state;
      App.stats = res.stats;
      App.goScoreData = null;
      playEventSound(App.state.game, res.move_info, App.state);
      if (res.taunt && App.tauntEnabled && !App.state.winner) {
        setTimeout(() => SoundFX.playTaunt(res.taunt.sound || "blep"), 130);
      }
      setPetVisual(res.pet_state || "idle", res.comment, res.taunt || null);
      syncMatchUI(res.reward || null);
      resizeAndRender();

      if (App.showGoScore && App.state.game === "go" && !App.state.winner) {
        refreshGoScore();
      }

      if (App.state.ai_turn && !App.state.winner) {
        // 若刚触发了抓破绽/嘴硬即时嘲讽，短暂停顿 0.85 秒让玩家看清吐槽再落子
        if (res.taunt && App.tauntEnabled) {
          await new Promise((r) => setTimeout(r, 850));
        }
        await triggerAiTurn();
      } else {
        scheduleIdleTaunt();
      }
    } catch (err) {
      showToast(err.message || "无法在此落子");
      scheduleIdleTaunt();
    }
  }

  async function triggerAiTurn() {
    if (!App.state || !App.state.ai_turn || App.state.winner || App.thinking) return;
    clearIdleTauntTimer();
    App.thinking = true;
    setPetVisual("thinking");
    syncMatchUI();

    try {
      const res = await apiFetch("/api/board/ai-move", { method: "POST" });
      App.thinking = false;
      if (res.skipped) {
        App.state = res.state;
        syncMatchUI();
        resizeAndRender();
        scheduleIdleTaunt();
        return;
      }
      App.state = res.state;
      App.stats = res.stats;
      App.goScoreData = null;
      if (res.think_ms !== undefined) {
        $("thinkTimeText").textContent = `助手思考耗时 ${res.think_ms} ms`;
      }
      playEventSound(App.state.game, res.move_info, App.state);
      if (res.taunt && App.tauntEnabled && !App.state.winner) {
        setTimeout(() => SoundFX.playTaunt(res.taunt.sound || "blep"), 140);
      }
      setPetVisual(res.pet_state || "idle", res.comment, res.taunt || null);
      syncMatchUI(res.reward || null);
      resizeAndRender();

      if (App.showGoScore && App.state.game === "go" && !App.state.winner) {
        refreshGoScore();
      }
      App.idleWaitCount = 0;
      scheduleIdleTaunt();
    } catch (err) {
      App.thinking = false;
      showToast(err.message || "助手思考出错");
      setPetVisual("idle");
      syncMatchUI();
      scheduleIdleTaunt();
    }
  }

  async function startNewGame(silent = false) {
    clearIdleTauntTimer();
    App.idleWaitCount = 0;
    App.thinking = false;
    App.selectedCell = null;
    App.hintMove = null;
    App.pendingPromo = null;
    App.showGoScore = false;
    App.goScoreData = null;
    $("promoOverlay").classList.add("hidden");
    $("boardTauntCutin")?.classList.add("hidden");
    $("thinkTimeText").textContent = "";

    // 国际象棋/中国象棋自动按玩家执方调整棋盘朝向（玩家执黑则黑方在下）
    App.flipped = (App.selectedGame === "chess" || App.selectedGame === "xiangqi") && App.selectedSide === "black";

    try {
      const res = await apiFetch("/api/board/new", {
        method: "POST",
        body: JSON.stringify({
          game: App.selectedGame,
          difficulty: App.selectedDiff,
          player_side: App.selectedSide,
          board_size: App.selectedGoSize,
        }),
      });
      App.state = res.state;
      App.stats = res.stats;
      syncControlsUI();
      if (res.taunt && App.tauntEnabled) SoundFX.playTaunt(res.taunt.sound || "blep");
      setPetVisual(res.pet_state || "happy", res.comment, res.taunt || null);
      syncMatchUI();
      resizeAndRender();
      if (!silent) {
        const dMeta = getDiffMeta(App.selectedDiff);
        showToast(`新对局开始：${App.state.name}（${dMeta?.name || App.selectedDiff}）`);
      }
      if (App.state.ai_turn) {
        await triggerAiTurn();
      } else {
        scheduleIdleTaunt();
      }
    } catch (err) {
      showToast(err.message || "开启新对局失败");
    }
  }

  async function refreshGoScore() {
    try {
      const res = await apiFetch("/api/board/score");
      App.goScoreData = res.score;
      syncMatchUI();
      resizeAndRender();
    } catch (err) {
      showToast(err.message || "形势判断失败");
    }
  }

  // ---------- 9. 绑定按钮与窗口事件 ----------
  function bindEvents() {
    const canvas = $("boardCanvas");
    canvas.addEventListener("click", onBoardClick);
    canvas.addEventListener("mousemove", (ev) => {
      if (!App.state || (App.state.game !== "gomoku" && App.state.game !== "go")) {
        if (App.hoverCell) {
          App.hoverCell = null;
          resizeAndRender();
        }
        return;
      }
      const cell = canvasEventToCell(ev);
      const prev = App.hoverCell;
      if ((cell?.r !== prev?.r) || (cell?.c !== prev?.c)) {
        App.hoverCell = cell;
        resizeAndRender();
      }
    });
    canvas.addEventListener("mouseleave", () => {
      if (App.hoverCell) {
        App.hoverCell = null;
        resizeAndRender();
      }
    });

    // 棋种切换
    document.querySelectorAll(".game-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        const gid = btn.dataset.game;
        if (gid === App.selectedGame) return;
        App.selectedGame = gid;
        const gm = getGameMeta(gid);
        App.selectedSide = gm ? gm.default_side : "black";
        startNewGame(false);
      });
    });

    // 难度切换
    document.querySelectorAll(".diff-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const did = btn.dataset.diff;
        if (did === App.selectedDiff) return;
        App.selectedDiff = did;
        startNewGame(false);
      });
    });

    // 围棋路数切换
    document.querySelectorAll("#goSizeGroup .seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const sz = Number(btn.dataset.size);
        if (sz === App.selectedGoSize) return;
        App.selectedGoSize = sz;
        startNewGame(false);
      });
    });

    $("btnNewGame").addEventListener("click", () => startNewGame(false));
    $("btnPlayAgain").addEventListener("click", () => startNewGame(false));

    $("btnUndo").addEventListener("click", async () => {
      clearIdleTauntTimer();
      try {
        const res = await apiFetch("/api/board/undo", { method: "POST" });
        App.state = res.state;
        App.stats = res.stats;
        App.selectedCell = null;
        App.hintMove = null;
        App.goScoreData = null;
        App.idleWaitCount = 0;
        if (res.taunt && App.tauntEnabled) SoundFX.playTaunt(res.taunt.sound || "blep");
        setPetVisual(res.pet_state || "taunt_smug", res.comment, res.taunt || null);
        syncMatchUI();
        resizeAndRender();
        scheduleIdleTaunt();
      } catch (err) {
        showToast(err.message || "无法悔棋");
      }
    });

    $("btnHint").addEventListener("click", async () => {
      if (!App.state || App.state.winner || App.thinking || App.state.ai_turn) return;
      $("btnHint").disabled = true;
      showToast("正在为你推演推荐着法...");
      try {
        const res = await apiFetch("/api/board/hint", { method: "POST" });
        App.hintMove = res.hint?.move || null;
        if (res.taunt && App.tauntEnabled) SoundFX.playTaunt(res.taunt.sound || "blep");
        setPetVisual(res.pet_state || "taunt_smug", res.comment, res.taunt || null);
        if (App.hintMove && App.hintMove.pass) {
          showToast("助手建议：当前局面可以直接「停一手」");
        }
        resizeAndRender();
      } catch (err) {
        showToast(err.message || "无法生成提示");
      } finally {
        syncMatchUI();
      }
    });

    $("btnResign").addEventListener("click", async () => {
      if (!App.state || App.state.winner || App.thinking) return;
      clearIdleTauntTimer();
      try {
        const res = await apiFetch("/api/board/resign", { method: "POST" });
        App.state = res.state;
        App.stats = res.stats;
        SoundFX.playFanfare(false);
        setPetVisual(res.pet_state || "taunt", res.comment, res.taunt || null);
        syncMatchUI(res.reward || null);
        resizeAndRender();
      } catch (err) {
        showToast(err.message || "认输失败");
      }
    });

    $("btnPokeTaunt").addEventListener("click", triggerPokeBanter);
    $("petStage").addEventListener("click", triggerPokeBanter);
    $("btnTauntToggle").addEventListener("click", () => {
      App.tauntEnabled = !App.tauntEnabled;
      localStorage.setItem("yuidesk_board_taunt", App.tauntEnabled ? "1" : "0");
      syncTauntToggleUI();
      if (App.tauntEnabled) {
        showToast("主动挑衅嘲讽已开启 😈");
        scheduleIdleTaunt();
      } else {
        clearIdleTauntTimer();
        $("boardTauntCutin")?.classList.add("hidden");
        $("petStage")?.classList.remove("taunting", "pose-laugh", "pose-smug", "mirror-dance");
        $("stageComicMark")?.classList.add("hidden");
        $("stageFloatTag")?.classList.add("hidden");
        $("speechBubbleBox")?.classList.remove("taunt-mode");
        $("tauntInlineBadge")?.classList.add("hidden");
        showToast("已切换为安静对弈模式");
      }
    });

    $("btnGoPass").addEventListener("click", async () => {
      if (!App.state || App.state.game !== "go" || App.state.winner || App.thinking || App.state.ai_turn) return;
      await submitPlayerMove({ pass: true });
    });

    $("btnGoScore").addEventListener("click", async () => {
      if (!App.state || App.state.game !== "go") return;
      App.showGoScore = !App.showGoScore;
      if (App.showGoScore) {
        await refreshGoScore();
      } else {
        App.goScoreData = null;
        syncMatchUI();
        resizeAndRender();
      }
    });

    $("btnFlipBoard").addEventListener("click", () => {
      App.flipped = !App.flipped;
      resizeAndRender();
    });

    $("btnSoundToggle").addEventListener("click", () => {
      const on = SoundFX.toggle();
      $("btnSoundToggle").textContent = on ? "音效: 开" : "音效: 关";
    });

    // 国际象棋升变弹窗按钮（点遮罩空白处可取消）
    $("promoOverlay").addEventListener("click", (ev) => {
      if (ev.target === $("promoOverlay")) {
        App.pendingPromo = null;
        $("promoOverlay").classList.add("hidden");
      }
    });
    document.querySelectorAll(".promo-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        if (!App.pendingPromo) return;
        const mv = { ...App.pendingPromo, promotion: btn.dataset.promo };
        App.pendingPromo = null;
        App.selectedCell = null;
        $("promoOverlay").classList.add("hidden");
        await submitPlayerMove(mv);
      });
    });

    window.addEventListener("resize", () => resizeAndRender());
  }

  // ---------- 10. 初始化与皮肤刷新钩子 ----------
  async function loadMetaAndInit(preserveSession = true) {
    const data = await apiFetch("/api/board/meta");
    App.meta = data;
    App.stats = data.stats;
    App.skin = data.skin || App.skin;
    App.avatarNonce += 1;
    applyAccent(App.skin.accent_color);

    if (preserveSession && data.state) {
      App.state = data.state;
      App.selectedGame = data.state.game;
      App.selectedDiff = data.state.difficulty;
      App.selectedSide = data.state.player_side;
      if (data.state.game === "go" && data.state.size) {
        App.selectedGoSize = data.state.size;
      }
      App.flipped = (App.selectedGame === "chess" || App.selectedGame === "xiangqi") && App.selectedSide === "black";
    }
    syncControlsUI();
    syncTauntToggleUI();
    setPetVisual(App.petAvatarState || "idle", App.state?.move_count === 0 ? data.greeting : null);
    syncMatchUI();
    scheduleIdleTaunt();
    // 稍微等待 SVG 棋子加载完再重绘一次
    resizeAndRender();
    setTimeout(resizeAndRender, 120);
  }

  window.refreshBoardMeta = () => {
    loadMetaAndInit(true).catch(() => {});
  };

  document.addEventListener("DOMContentLoaded", () => {
    bindEvents();
    loadMetaAndInit(true).catch((err) => showToast(err.message || "加载棋盘失败"));
  });
})();
