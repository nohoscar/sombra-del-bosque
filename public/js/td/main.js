// Flujo completo del juego cenital: menú, dificultad, guardado, cinemáticas,
// noches, interludios, finales, lectura de notas, pausa y controles táctiles.
window.addEventListener("load", () => {
  const canvas = document.getElementById("game");
  const ctx = canvas.getContext("2d");
  Input.init();
  const game = new TDGame(canvas);

  const $ = (id) => document.getElementById(id);
  const startScreen = $("start-screen");
  const nightScreen = $("night-screen");
  const pauseScreen = $("pause-screen");
  const gameoverScreen = $("gameover-screen");
  const winScreen = $("win-screen");
  const noteScreen = $("note-screen");
  const notePaper = $("note-paper");
  const noteTitle = $("note-title");
  const noteText = $("note-text");
  const nightLabel = $("night-label");
  const nightTitle = $("night-title");
  const nightText = $("night-text");
  const nightBtn = $("night-btn");
  const winText = $("win-text");
  const gameoverText = $("gameover-text");
  const pauseBtn = $("pause-btn");

  const show = (el) => el.classList.remove("hidden");
  const hide = (el) => el.classList.add("hidden");

  // Audio por gesto
  const initAudioOnce = () => {
    Sound.init(); Sound.resume();
    if (!startScreen.classList.contains("hidden")) Sound.menuStart();
    window.removeEventListener("pointerdown", initAudioOnce);
    window.removeEventListener("keydown", initAudioOnce);
  };
  window.addEventListener("pointerdown", initAudioOnce);
  window.addEventListener("keydown", initAudioOnce);
  MenuScene.init(canvas);

  // Paneles del menu (dificultad y controles)
  const menuMain = document.querySelector(".menu-left");
  const openPanel = (id) => { menuMain.classList.add("hidden"); show($(id)); };
  const closePanels = () => { hide($("panel-diff")); hide($("panel-controls")); menuMain.classList.remove("hidden"); };
  $("diff-open").addEventListener("click", () => openPanel("panel-diff"));
  $("controls-open").addEventListener("click", () => openPanel("panel-controls"));
  // Menos destellos: para quien es sensible a las luces que parpadean
  const refreshFlash = () => { $("flash-current").textContent = Settings.lessFlash ? "MENOS" : "NORMAL"; };
  $("flash-toggle").addEventListener("click", () => { Settings.setLessFlash(!Settings.lessFlash); refreshFlash(); });
  const refreshVideo = () => { $("video-current").textContent = Settings.videoQuality === "auto" ? "AUTO" : Settings.videoQuality + "p"; };
  $("video-toggle").addEventListener("click", () => { Settings.cycleVideoQuality(); refreshVideo(); });
  // Tutoriales: al volver a activarlos, se repiten desde el principio
  const refreshTuto = () => { $("tuto-current").textContent = Settings.tutorials ? "SI" : "NO"; };
  $("tuto-toggle").addEventListener("click", () => { Settings.setTutorials(!Settings.tutorials); if (Settings.tutorials) TDTuto.clear(); refreshTuto(); });
  refreshTuto();
  refreshVideo();
  refreshFlash();
  document.querySelectorAll(".panel-back").forEach((b) => b.addEventListener("click", closePanels));
  const backToMenu = () => { closePanels(); show(startScreen); refreshContinue(); Sound.menuStart(); };

  // ---- BETA: capitulos y cinematicas desbloqueados solo para el dueno (clave secreta en el enlace) ----
  // (la clave lo activa y queda guardado en este navegador; #dueno-off lo quita)
  try {
    if (location.hash === "#dueno-sbk7421") localStorage.setItem("sombra_beta", "1");
    if (location.hash === "#dueno-off") localStorage.removeItem("sombra_beta");
  } catch (e) {}
  const FULL = typeof EDITION !== "undefined" && EDITION === "completo";   // edicion completa: todo abierto
  const isBeta = FULL || (() => { try { return localStorage.getItem("sombra_beta") === "1"; } catch (e) { return false; } })();
  const PUBLIC_EPISODES = 2;   // version publica: Prologo + Noche 1
  if (!isBeta) $("beta-note").classList.remove("hidden");
  if (FULL) { $("beta-note").textContent = "Version completa en desarrollo"; $("beta-note").classList.remove("hidden"); }
  if (isBeta) document.querySelectorAll(".beta-only").forEach((b) => b.classList.remove("hidden"));
  const fillList = (id, items) => {
    const box = $(id);
    box.innerHTML = "";
    items.forEach((it) => {
      const b = document.createElement("button");
      b.className = "diff-btn";
      b.textContent = it.label;
      b.addEventListener("click", it.run);
      box.appendChild(b);
    });
  };
  const closeAllPanels = () => { ["panel-chapters", "panel-cines", "panel-install"].forEach((p) => hide($(p))); };
  $("chapters-open").addEventListener("click", () => openPanel("panel-chapters"));
  $("cines-open").addEventListener("click", () => openPanel("panel-cines"));
  document.querySelectorAll(".panel-back").forEach((b) => b.addEventListener("click", closeAllPanels));
  fillList("chapters-list", Array.from({ length: TDLevel.totalNights }, (_, i) => {
    const info = TDLevel.getInfo(i);
    return { label: `${info.label}: ${info.name}`, run: () => { closeAllPanels(); hide(startScreen); Sound.menuStop(); game.clearCheckpoint(); showNightIntro(i); } };
  }));
  const playCine = (scene) => () => { closeAllPanels(); hide(startScreen); Sound.menuStop(); Cinematic.play(scene, backToMenu); };
  fillList("cines-list", [
    { label: "Apertura", run: playCine(Cinematic.OPENING) },
    ...[1, 2, 3, 4, 5].map((n) => ({ label: `Antes de la Noche ${n}`, run: playCine(Cinematic.INTERLUDES[n]) })),
    { label: "Final triste", run: playCine(Cinematic.ENDING) },
    { label: "Final bueno", run: playCine(Cinematic.ENDING_GOOD) },
    { label: "Muerte: el Esbelto", run: playCine(Cinematic.DEATHS.esbelto) },
    { label: "Muerte: La Llorona", run: playCine(Cinematic.DEATHS.llorona) },
    { label: "Muerte: Jeff", run: playCine(Cinematic.DEATHS.jeff) },
      { label: "Muerte: la cordura", run: playCine(Cinematic.DEATHS.cordura) },
  ]);

  // Saltar cinematicas: boton (celular y PC), Esc en PC, y un toque en la pantalla pasa a la siguiente escena
  const skipCine = $("skip-cine");
  const doSkip = (e) => { e.preventDefault(); e.stopPropagation(); Cinematic.skipAll(); };
  skipCine.addEventListener("click", doSkip);
  skipCine.addEventListener("touchend", doSkip);
  canvas.addEventListener("pointerdown", () => { if (Cinematic.active) Cinematic.advance(); });

  // Puerta de entrada: el primer toque despierta el audio y arranca la musica del menu
  const gate = $("tap-gate");
  gate.addEventListener("click", () => { hide(gate); });

  // ---- Instalar como app, pantalla completa y service worker ----
  const standalone = () => window.matchMedia("(display-mode: fullscreen)").matches || window.matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
  const isIOS = /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  const installBtn = $("install-btn"), fsBtn = $("fs-btn");
  let deferredInstall = null;
  window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); deferredInstall = e; if (!standalone()) show(installBtn); });
  window.addEventListener("appinstalled", () => hide(installBtn));
  if (isIOS && !standalone()) show(installBtn);
  installBtn.addEventListener("click", async () => {
    if (deferredInstall) { deferredInstall.prompt(); try { await deferredInstall.userChoice; } catch (e) {} deferredInstall = null; hide(installBtn); }
    else openPanel("panel-install");
  });
  const fsOk = !!document.documentElement.requestFullscreen && !standalone();
  if (fsOk) show(fsBtn);
  const toggleFS = async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else {
        await document.documentElement.requestFullscreen({ navigationUI: "hide" });
        if (screen.orientation && screen.orientation.lock) await screen.orientation.lock("landscape").catch(() => {});
      }
    } catch (e) {}
  };
  fsBtn.addEventListener("click", toggleFS);
  document.addEventListener("fullscreenchange", () => { fsBtn.textContent = document.fullscreenElement ? "SALIR DE PANTALLA COMPLETA" : "PANTALLA COMPLETA"; });
  gate.addEventListener("click", () => { if (("ontouchstart" in window) && fsOk && !document.fullscreenElement) toggleFS(); });
  if ("serviceWorker" in navigator) window.addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));
  if (/^#(prueba|beta)/.test(location.hash) && /prueba/.test(location.hash)) hide(gate);   // atajos de prueba: sin puerta

  // Lectura de notas letra por letra
  let typeTimer = null, noteTyping = false, currentText = "", noteVoice = null;
  const KIND = { diario: "DIARIO", policial: "REPORTE", grabacion: "GRABACION", dibujo: "DIBUJO", cripta: "INSCRIPCION", aviso: "CARTEL" };
  const typeNote = (el, text) => {
    clearInterval(typeTimer); el.textContent = ""; noteTyping = true; let i = 0;
    typeTimer = setInterval(() => {
      if (i < text.length) { el.textContent += text[i++]; if (i % 2 === 0) Sound.readTick(); }
      else { clearInterval(typeTimer); noteTyping = false; }
    }, 26);
  };

  // Dificultad
  const diffBtns = document.querySelectorAll(".diff-btn");
  const diffDesc = $("diff-desc");
  const setDiff = (name) => {
    Difficulty.set(name);
    diffBtns.forEach((b) => b.classList.toggle("active", b.dataset.diff === name));
    diffDesc.textContent = Difficulty.get().desc;
    $("diff-current").textContent = Difficulty.get().label;
  };
  diffBtns.forEach((b) => b.addEventListener("click", () => setDiff(b.dataset.diff)));
  setDiff("normal");

  // Guardado
  const SAVE_KEY = "sombra_historia_v1";
  const loadProgress = () => {
    const v = parseInt(localStorage.getItem(SAVE_KEY) || "0", 10);
    return isNaN(v) ? 0 : Math.max(0, Math.min(v, isBeta ? TDLevel.totalNights - 1 : PUBLIC_EPISODES - 1));
  };
  const saveProgress = (n) => { if (n > loadProgress()) localStorage.setItem(SAVE_KEY, String(n)); };
  const continueBtn = $("continue-btn");
  const refreshContinue = () => {
    const u = loadProgress();
    MenuScene.progress = u;
    if (u > 0 && isBeta) { continueBtn.textContent = `CONTINUAR (${TDLevel.getInfo(u).label})`; show(continueBtn); }
    else hide(continueBtn);
  };
  refreshContinue();

  // Hora que marca la cinta en cada capitulo
  const STAMPS = ["MAR 17 NOV 1998  11:48 p.m.", "MIE 18 NOV 1998  12:31 a.m.", "MIE 18 NOV 1998  01:17 a.m.",
    "MIE 18 NOV 1998  02:09 a.m.", "MIE 18 NOV 1998  03:33 a.m.", "MIE 18 NOV 1998  05:58 a.m."];

  // Entre capitulos: narracion (si hay), luego el letrero de cinta, y el juego entra desde negro
  function showNightIntro(i) {
    const info = TDLevel.getInfo(i);
    const card = Cinematic.titleCard({
      label: info.num === 0 ? "PROLOGO" : `NOCHE ${info.num} DE ${TDLevel.totalNights - 1}`,
      title: info.name, text: info.intro || "", stamp: STAMPS[i] || "", hold: 6,
    });
    Cinematic.play([...(Cinematic.INTERLUDES[i] || []), ...card], () => {
      // Antes de la noche: un tramo de dia sin monstruo, si este acto lo tiene
      if (TDLevel._dayDefs && TDLevel._dayDefs[i]) { game.beginNight(i, true); return; }
      game.beginNight(i);
    });
  }
  game.on("daycomplete", (d) => {
    const info = TDLevel.getInfo(d.night);
    const card = Cinematic.titleCard({ label: "ANOCHECE", title: info.name, text: "El sol se esconde detras de los pinos.\nDe aqui en adelante, nadie te va a buscar.", stamp: "", hold: 5 });
    Cinematic.play(card, () => game.beginNight(d.night));
  });

  // Eventos del juego
  let pendingNoteMsg = null;
  game.on("note", (doc) => {
    const kind = doc.kind || "diario";
    // Cuaderno de Alex: todo lo que lees se guarda
    TDNotebook.add(doc, game);
    const concl = TDNotebook.concluir(game);
    const gotN = TDLevel.notes.filter((n) => n.collected).length, totN = TDLevel.notes.length;
    pendingNoteMsg = concl ? "Alex escribio su conclusion en el cuaderno (N)" : (totN && !game.isDay ? `Anotado en el cuaderno (N)  ·  ${gotN}/${totN}` : "Anotado en el cuaderno (N)");
    notePaper.className = "note-paper note-" + kind;
    noteTitle.textContent = (KIND[kind] ? KIND[kind] + "  \u2014  " : "") + (doc.title || "");
    currentText = doc.text;
    show(noteScreen);
    typeNote(noteText, doc.text);
    noteVoice = doc.voice || null;
    if (doc.voice && Sound.hasVoice(doc.voice)) Sound.playVoice(doc.voice);
    else Sound.startReading();
  });
  game.on("nightcomplete", (d) => {
    saveProgress(d.completed);
    const done = TDLevel.getInfo(d.completed - 1);
    const card = Cinematic.titleCard({
      label: d.completed === 1 ? "PROLOGO" : "SOBREVIVISTE",
      title: d.completed === 1 ? "Tommy no esta" : `${done.label} superada`,
      text: done.outro || "", stamp: "", hold: 6,
      voice: TDLevel._defs[d.completed - 1].outroVoice,
    });
    Cinematic.play([...(d.completed === 3 ? Cinematic.ACT2_TWIST : []), ...card], () => {
      // Version publica: solo Prologo y Noche 1. Quien abre con #beta (el dueno) ve todo.
      if (!isBeta && d.completed >= PUBLIC_EPISODES) { Sound.stopAmbience(); game.state = "menu"; show($("beta-end")); return; }
      showNightIntro(d.completed);
    });
  });
  $("beta-end-btn").addEventListener("click", () => { hide($("beta-end")); backToMenu(); });
  // Easter egg: al morir 3 veces se oye reir a Tommy. Mini juego de 25 s: atrapa dulces y esquiva las sombras.
  function playEscondidas(done) {
    const ov = document.createElement("div");
    ov.style.cssText = "position:fixed;inset:0;z-index:9999;background:#05060a;display:flex;align-items:center;justify-content:center;touch-action:none";
    const cv = document.createElement("canvas"); cv.width = 960; cv.height = 540;
    cv.style.cssText = "max-width:100%;max-height:100%;aspect-ratio:16/9;background:#0a0d18";
    ov.appendChild(cv); document.body.appendChild(ov);
    const c = cv.getContext("2d");
    const st = { x: 480, vx: 0, t: 25, score: 0, lives: 3, items: [], spawn: 0, hit: 0, over: false, tick: 0 };
    const keys = {};
    const onKey = (e, v) => { keys[e.key.toLowerCase()] = v; if (v && e.key === "Escape") finish(true); };
    const kd = (e) => onKey(e, true), ku = (e) => onKey(e, false);
    window.addEventListener("keydown", kd); window.addEventListener("keyup", ku);
    cv.addEventListener("pointermove", (e) => { const r = cv.getBoundingClientRect(); st.x = Math.max(30, Math.min(930, (e.clientX - r.left) / r.width * 960)); });
    cv.addEventListener("pointerdown", (e) => { const r = cv.getBoundingClientRect(); st.x = Math.max(30, Math.min(930, (e.clientX - r.left) / r.width * 960)); });
    let last = performance.now(), raf = 0, msg = "";
    function finish(quit) {
      cancelAnimationFrame(raf); window.removeEventListener("keydown", kd); window.removeEventListener("keyup", ku);
      const won = !quit && st.lives > 0 && st.score >= 8;
      if (won) TDMemory.gift = true;
      if (quit) { ov.remove(); done(false); return; }
      msg = won ? "Tommy se rio. Te guardo una pila." : "Tommy se escondio. Ya volvera.";
      st.over = true; draw();
      setTimeout(() => { ov.remove(); done(won); }, 2600);
    }
    function draw() {
      c.fillStyle = "#0a0d18"; c.fillRect(0, 0, 960, 540);
      for (let i = 0; i < 40; i++) { c.fillStyle = "rgba(220,230,255,0.5)"; c.fillRect((i * 97) % 960, (i * 53) % 300, 2, 2); }
      c.fillStyle = "#10151f"; c.fillRect(0, 470, 960, 70);
      for (const it of st.items) {
        if (it.bad) {
          c.fillStyle = "#1c1030"; c.beginPath(); c.arc(it.x, it.y, 22, 0, 6.28); c.fill();
          c.fillStyle = "#e8e8ff"; c.fillRect(it.x - 9, it.y - 6, 5, 7); c.fillRect(it.x + 4, it.y - 6, 5, 7);
        } else {
          c.fillStyle = "#ff6a9a"; c.beginPath(); c.arc(it.x, it.y, 11, 0, 6.28); c.fill();
          c.fillStyle = "#ffd0e0"; c.fillRect(it.x - 20, it.y - 4, 8, 8); c.fillRect(it.x + 12, it.y - 4, 8, 8);
        }
      }
      const flick = st.hit > 0 && Math.floor(st.hit * 14) % 2;
      if (!flick) {
        c.fillStyle = "#e0793a"; c.fillRect(st.x - 14, 430, 28, 36);
        c.fillStyle = "#e8c6a4"; c.beginPath(); c.arc(st.x, 418, 15, 0, 6.28); c.fill();
        c.fillStyle = "#3a2a1c"; c.fillRect(st.x - 15, 402, 30, 8);
        c.fillStyle = "#2a3a6a"; c.fillRect(st.x - 12, 466, 10, 14); c.fillRect(st.x + 2, 466, 10, 14);
      }
      c.fillStyle = "#cfd6e8"; c.font = "20px Georgia, serif"; c.textAlign = "left";
      c.fillText(`Dulces: ${st.score}   Vidas: ${"♥".repeat(Math.max(0, st.lives))}   ${Math.ceil(Math.max(0, st.t))}s`, 24, 36);
      c.textAlign = "center";
      if (st.tick < 3.5 && !st.over) { c.fillStyle = "rgba(230,230,255,0.85)"; c.font = "italic 24px Georgia, serif"; c.fillText("Tommy quiere jugar. Atrapa los dulces. Esquiva las sombras.", 480, 250); }
      if (st.over) { c.fillStyle = "rgba(0,0,0,0.7)"; c.fillRect(0, 200, 960, 100); c.fillStyle = "#f0e8d4"; c.font = "italic 30px Georgia, serif"; c.fillText(msg, 480, 260); }
    }
    function loop(now) {
      const dt = Math.min(0.05, (now - last) / 1000); last = now; st.tick += dt;
      const dir = (keys["arrowright"] || keys["d"] ? 1 : 0) - (keys["arrowleft"] || keys["a"] ? 1 : 0);
      st.x = Math.max(30, Math.min(930, st.x + dir * 460 * dt));
      st.t -= dt; st.hit = Math.max(0, st.hit - dt); st.spawn -= dt;
      if (st.spawn <= 0) { st.spawn = 0.45 + Math.random() * 0.35; st.items.push({ x: 40 + Math.random() * 880, y: -20, v: 170 + Math.random() * 110 + (25 - st.t) * 4, bad: Math.random() < 0.34 }); }
      for (const it of st.items) {
        it.y += it.v * dt;
        if (Math.abs(it.x - st.x) < 30 && it.y > 405 && it.y < 470 && !it.gone) {
          it.gone = true;
          if (it.bad) { if (st.hit <= 0) { st.lives--; st.hit = 1.2; try { Sound.hit(); } catch (e) {} } } else { st.score++; try { Sound.chime(); } catch (e) {} }
        }
      }
      st.items = st.items.filter((it) => !it.gone && it.y < 560);
      draw();
      if (st.t <= 0 || st.lives <= 0) { finish(false); return; }
      raf = requestAnimationFrame(loop);
    }
    raf = requestAnimationFrame(loop);
  }
  game.on("gameover", (d) => {
    Cinematic.play(Cinematic.deathScene(game.deathBy), () => {
      gameoverText.textContent = `Caiste en ${TDLevel.getInfo(d.night - 1).label}. El bosque te reclamo, como a los demas.`;
      // Easter egg: a la tercera muerte de la sesion se oye reir a un nino
      let egg = $("egg-btn");
      if (!egg) {
        egg = document.createElement("button"); egg.id = "egg-btn"; egg.className = $("retry-btn").className;
        egg.textContent = "¿Oyes a alguien reirse?"; egg.style.display = "none";
        $("retry-btn").insertAdjacentElement("afterend", egg);
        egg.addEventListener("click", () => { egg.style.display = "none"; hide(gameoverScreen); playEscondidas((won) => { show(gameoverScreen); if (!won) egg.style.display = ""; else TDMemory.eggDone = true; }); });
      }
      egg.style.display = (TDMemory.session === 3 && !TDMemory.eggDone) ? "" : "none";
      show(gameoverScreen);
    });
  });
  game.on("win", () => {
    const good = TDPieces.complete();   // con la caja completa: final bueno
    Cinematic.play(good ? Cinematic.ENDING_GOOD : Cinematic.ENDING, () => { winText.textContent = good ? TDLevel.finalTextGood : TDLevel.finalText; show(winScreen); });
  });

  // Botones
  $("start-btn").addEventListener("click", () => { hide(startScreen); Sound.menuStop(); game.clearCheckpoint(); TDPieces.clear(); TDNotebook.clear(); Cinematic.play(Cinematic.OPENING, () => showNightIntro(0)); });
  continueBtn.addEventListener("click", () => { hide(startScreen); Sound.menuStop(); showNightIntro(loadProgress()); });
  $("retry-btn").addEventListener("click", () => { hide(gameoverScreen); game.retry(); });
  nightBtn.addEventListener("click", () => Sound.stopVoice());
  $("win-btn").addEventListener("click", () => { hide(winScreen); game.state = "menu"; backToMenu(); });
  $("note-btn").addEventListener("click", () => {
    if (noteTyping) { clearInterval(typeTimer); noteText.textContent = currentText; noteTyping = false; return; }
    hide(noteScreen); Sound.stopReading(); Sound.stopVoiceIf(noteVoice); game.resumeFromNote();
    if (pendingNoteMsg) { game.hint(pendingNoteMsg, 4.5); pendingNoteMsg = null; }
  });

  // Cuaderno de Alex: lo que leiste, ordenado por acto. Se abre con la tecla N o desde la pausa.
  function openCuaderno() {
    if ($("cuaderno")) return;
    if (game.state === "playing" && !game.paused) doPause();
    const ov = document.createElement("div"); ov.id = "cuaderno";
    ov.style.cssText = "position:fixed;inset:0;z-index:10000;background:rgba(10,8,6,0.97);overflow:auto;padding:24px 18px;color:#e8dfc8;font-family:Georgia,'Times New Roman',serif;";
    const wrap = document.createElement("div"); wrap.style.cssText = "max-width:720px;margin:0 auto;";
    const h = document.createElement("div"); h.textContent = "CUADERNO DE ALEX"; h.style.cssText = "font-size:26px;letter-spacing:5px;margin-bottom:4px;color:#d8c48a;";
    const sub = document.createElement("div"); sub.style.cssText = "font-size:14px;opacity:.7;margin-bottom:18px;";
    wrap.appendChild(h); wrap.appendChild(sub);
    const groups = TDNotebook.groups();
    sub.textContent = groups.length ? `${TDNotebook.count()} anotaciones. Toca una para leerla.` : "Todavia no hay nada. Cada nota que leas se guardara aqui.";
    for (const gr of groups) {
      const gt = document.createElement("div"); gt.textContent = TDNotebook.label(gr); gt.style.cssText = "margin:18px 0 6px;font-size:15px;letter-spacing:2px;color:#9aa89a;border-bottom:1px solid #3a3a30;padding-bottom:4px;";
      wrap.appendChild(gt);
      for (const e of gr.items) {
        const row = document.createElement("div"); row.style.cssText = "margin:6px 0;";
        const b = document.createElement("button"); b.textContent = (e.concl ? "★ " : "") + e.title;
        b.style.cssText = "display:block;width:100%;text-align:left;padding:10px 12px;background:" + (e.concl ? "#2a2414" : "#17150f") + ";color:#e8dfc8;border:1px solid " + (e.concl ? "#8a7438" : "#3a3626") + ";font:inherit;font-size:15px;cursor:pointer;";
        const body = document.createElement("div"); body.style.cssText = "display:none;padding:12px 14px;background:#0f0d09;border:1px solid #2c2a20;border-top:none;font-size:15px;line-height:1.5;white-space:pre-wrap;";
        body.textContent = e.text;
        if (e.voice && Sound.hasVoice(e.voice)) {
          const pl = document.createElement("button"); pl.textContent = "▶ escuchar"; pl.style.cssText = "display:block;margin-top:10px;padding:5px 10px;background:#241f12;color:#d8c48a;border:1px solid #5a4c28;font:inherit;font-size:13px;cursor:pointer;";
          pl.addEventListener("click", (ev) => { ev.stopPropagation(); try { Sound.playVoice(e.voice); } catch (er) {} });
          body.appendChild(pl);
        }
        b.addEventListener("click", () => { body.style.display = body.style.display === "none" ? "block" : "none"; });
        row.appendChild(b); row.appendChild(body); wrap.appendChild(row);
      }
    }
    const close = document.createElement("button"); close.textContent = "CERRAR (N)";
    close.style.cssText = "margin:26px 0 10px;padding:10px 22px;background:#17150f;color:#e8dfc8;border:1px solid #5a4c28;font:inherit;font-size:15px;letter-spacing:3px;cursor:pointer;";
    close.addEventListener("click", () => ov.remove());
    wrap.appendChild(close); ov.appendChild(wrap); document.body.appendChild(ov);
  }
  const closeCuaderno = () => { const o = $("cuaderno"); if (o) o.remove(); };

  // Pausa
  const doPause = () => { if (game.state !== "playing") return; game.setPaused(true); show(pauseScreen); };
  const doResume = () => { game.setPaused(false); hide(pauseScreen); };
  pauseBtn.addEventListener("click", doPause);
  $("resume-btn").addEventListener("click", doResume);
  { const cb = document.createElement("button"); cb.id = "cuaderno-btn"; cb.className = $("resume-btn").className; cb.textContent = "CUADERNO";
    $("resume-btn").insertAdjacentElement("afterend", cb); cb.addEventListener("click", openCuaderno); }
  $("restart-night-btn").addEventListener("click", () => { hide(pauseScreen); game.retry(); });
  $("mute-btn").addEventListener("click", () => Sound.toggleMute());
  $("tomenu-btn").addEventListener("click", () => {
    hide(pauseScreen); Sound.stopAmbience(); game.state = "menu"; backToMenu();
  });

  // Si cambias de pestana o llega una llamada, el juego se pausa solo
  document.addEventListener("visibilitychange", () => { if (document.hidden) doPause(); });
  window.addEventListener("blur", () => doPause());

  window.addEventListener("keydown", (e) => {
    if (Cinematic.active && e.code === "Escape") { Cinematic.skipAll(); return; }
    if (e.code === "KeyM") Sound.toggleMute();
    if (e.code === "KeyN") { if ($("cuaderno")) closeCuaderno(); else if (game.state === "playing" || game.paused) openCuaderno(); return; }
    if (e.code === "Escape" && $("cuaderno")) { closeCuaderno(); return; }
    if (e.code === "KeyP" || e.code === "Escape") {
      if (game.paused) doResume();
      else if (game.state === "playing") doPause();
    }
  });

  // --- Controles táctiles ---
  const isTouch = ("ontouchstart" in window) || navigator.maxTouchPoints > 0;
  if (isTouch) $("touch-controls").classList.add("on");
  const joy = $("joystick"), knob = $("joystick-knob");
  let joyId = null, joyCx = 0, joyCy = 0, joyR = 1;
  const updateJoy = (t) => {
    let dx = t.clientX - joyCx, dy = t.clientY - joyCy;
    const d = Math.hypot(dx, dy);
    if (d > joyR) { dx = dx / d * joyR; dy = dy / d * joyR; }
    Input.setAxis(dx / joyR, dy / joyR);
    knob.style.transform = `translate(calc(-50% + ${dx}px), calc(-50% + ${dy}px))`;
  };
  joy.addEventListener("touchstart", (e) => {
    e.preventDefault();
    const t = e.changedTouches[0]; joyId = t.identifier;
    const rect = joy.getBoundingClientRect();
    joyCx = rect.left + rect.width / 2; joyCy = rect.top + rect.height / 2; joyR = rect.width / 2;
    updateJoy(t);
  }, { passive: false });
  joy.addEventListener("touchmove", (e) => { e.preventDefault(); for (const t of e.changedTouches) if (t.identifier === joyId) updateJoy(t); }, { passive: false });
  const endJoy = (e) => { for (const t of e.changedTouches) if (t.identifier === joyId) { joyId = null; Input.setAxis(0, 0); knob.style.transform = "translate(-50%, -50%)"; } };
  joy.addEventListener("touchend", endJoy);
  joy.addEventListener("touchcancel", endJoy);
  const bindBtn = (id, action) => {
    const el = $(id);
    el.addEventListener("touchstart", (e) => { e.preventDefault(); Input.press(action); }, { passive: false });
    const up = (e) => { e.preventDefault(); Input.release(action); };
    el.addEventListener("touchend", up); el.addEventListener("touchcancel", up);
  };
  bindBtn("btn-action", "interact");
  bindBtn("btn-light", "flashlight");
  bindBtn("btn-run", "run");

  // Bucle principal
  // ---- Mando: navegar menus con cruceta/palanca, A para elegir ----
  const PAD_SCREENS = ["tap-gate", "beta-end", "win-screen", "gameover-screen", "pause-screen", "night-screen", "start-screen"];
  function padMenu() {
    if (!Input.padUsed || Cinematic.active) return;
    document.body.classList.add("pad");
    const act = PAD_SCREENS.map($).find((el) => el && !el.classList.contains("hidden"));
    if (!act) return;
    if (act.id === "tap-gate") { if (Input.wasPressed("interact") || Input.wasPressed("pause")) act.click(); return; }
    const btns = [...act.querySelectorAll("button")].filter((b) => b.offsetParent !== null);
    if (!btns.length) return;
    let i = btns.indexOf(document.activeElement);
    if (Input.wasPressed("navDown")) i = (i + 1) % btns.length;
    else if (Input.wasPressed("navUp")) i = i <= 0 ? btns.length - 1 : i - 1;
    else if (Input.wasPressed("interact")) { btns[Math.max(0, i)].click(); return; }
    else return;
    btns[i].focus();
  }

  let last = performance.now();
  function loop(now) {
    let dt = (now - last) / 1000; last = now;
    if (dt > 0.05) dt = 0.05;
    Input.update();
    padMenu();
    if (Input.wasPressed("pause") && !$("tap-gate").offsetParent) {
      if (Cinematic.active) Cinematic.skipAll();
      else if (game.paused) doResume();
      else if (game.state === "playing") doPause();
    }
    if (Cinematic.active) { Cinematic.update(dt); Cinematic.draw(ctx, canvas.width, canvas.height); }
    else {
      game.update(dt); game.draw();
      if (game.state === "menu") { MenuScene.update(dt); MenuScene.draw(ctx); }
    }
    pauseBtn.classList.toggle("on", game.state === "playing" && !game.paused && !Cinematic.active);
    skipCine.classList.toggle("hidden", !Cinematic.active);
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);

  // Para probar: abrir con #prueba-1 empieza directo en esa noche (0 = prologo).
  // #prueba-cabana entra a la ultima cabana; #prueba-esbelto lo pone frente a tu linterna;
  // #prueba-letrero muestra el letrero de la Noche 2.
  const h = isBeta ? (location.hash || "") : (/^#prueba-[01]$/.test(location.hash) ? location.hash : "");   // atajos de prueba: solo el dueno
  const m = /^#prueba-(\d)$/.exec(h);
  if (m) { hide(startScreen); game.beginNight(Math.min(+m[1], TDLevel.totalNights - 1)); }
  if (h === "#prueba-dia1" || h === "#prueba-dia2" || h === "#prueba-dia3") { hide(startScreen); game.beginNight(+h.slice(-1), true); game.fadeIn = 0; }
  if (h === "#prueba-cabana") {
    hide(startScreen); game.beginNight(2);
    const cabs = TDLevel.props.filter((q) => q.kind === "cabana");
    cabs.slice(0, 3).forEach((q) => (q.checked = true));
    game.enterRoom(cabs[3]); game.player.flashlight = true; game.fadeIn = 0;
  }
  if (h === "#prueba-esbelto") {
    hide(startScreen); game.beginNight(3); game.fadeIn = 0;
    const p = game.player, s = game.slenders[0];
    p.flashlight = true; p.fx = 1; p.fy = 0;
    for (let d = 200; d > 90; d -= 10) if (!TDLevel.circleHitsWall(p.x + d, p.y, 14)) { s.x = p.x + d; s.y = p.y; break; }
    s.state = "chase"; s.blinkCd = 999; s.stunCd = 999; s.speed = 0; s.vis = 1; game.faceCd = 999;
  }
  if (h === "#prueba-rio") {
    hide(startScreen); game.beginNight(1); game.fadeIn = 0;
    const [r, c] = [...TDLevel.bridge][0].split(",").map(Number);
    const pt = TDLevel.center(c + 1, r - 2);
    game.player.x = pt.x; game.player.y = pt.y; game.player.flashlight = true; game.player.fx = 0; game.player.fy = 1;
    game._camera(true);
  }
  if (h === "#prueba-letrero") {
    hide(startScreen);
    Cinematic.play(Cinematic.titleCard({ label: "NOCHE 2 DE 5", title: "El Campamento", text: TDLevel._defs[2].intro, stamp: STAMPS[2] }), () => {});
  }
});




