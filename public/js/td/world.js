// Mundo vivo: clima, animales, fuego y tareas de cada noche.
// game.js llama a TDWorld.start / update / drawWeather / sprites / interact / lightPoints.
// Los sonidos nuevos se agregan a Sound aqui mismo (todo sintetizado, sin archivos).

Object.assign(Sound, {
  _pan(pan, node) {
    const c = this.ctx;
    if (c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = pan; node.connect(p); p.connect(this.master); }
    else node.connect(this.master);
  },
  // Aullido de lobo, lejos
  wolf(pan = 0, vol = 0.5) {
    if (!this.started) return;
    const c = this.ctx, t = c.currentTime, dur = 3.8 + Math.random() * 1.2;
    const o = c.createOscillator(); o.type = "sawtooth";
    o.frequency.setValueAtTime(250, t);
    o.frequency.linearRampToValueAtTime(540, t + 1.0);
    o.frequency.linearRampToValueAtTime(500, t + dur * 0.62);
    o.frequency.linearRampToValueAtTime(290, t + dur);
    const lfo = c.createOscillator(); lfo.frequency.value = 5.2;
    const lg = c.createGain(); lg.gain.value = 9; lfo.connect(lg); lg.connect(o.frequency);
    const bp = c.createBiquadFilter(); bp.type = "bandpass"; bp.frequency.value = 850; bp.Q.value = 2.4;
    const lp = c.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 1900;
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(vol * 0.2, t + 0.9);
    g.gain.setValueAtTime(vol * 0.2, t + dur * 0.62);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(bp); bp.connect(lp); lp.connect(g); this._pan(pan, g);
    o.start(t); lfo.start(t); o.stop(t + dur + 0.1); lfo.stop(t + dur + 0.1);
  },
  // Buho: hu... hu-hu
  owl(pan = 0, vol = 0.5) {
    if (!this.started) return;
    const c = this.ctx, t0 = c.currentTime;
    [[0, 0.38], [0.62, 0.3], [1.05, 0.5]].forEach(([d, len]) => {
      const t = t0 + d, o = c.createOscillator(), g = c.createGain();
      o.type = "sine"; o.frequency.setValueAtTime(430, t); o.frequency.exponentialRampToValueAtTime(340, t + len);
      g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol * 0.16, t + 0.08); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
      o.connect(g); this._pan(pan, g); o.start(t); o.stop(t + len + 0.05);
    });
  },
  // Cuervo: caw, caw, caw
  crow(pan = 0, vol = 0.5) {
    if (!this.started) return;
    const c = this.ctx, t0 = c.currentTime, n = 2 + Math.floor(Math.random() * 3);
    for (let i = 0; i < n; i++) {
      const t = t0 + i * 0.34, o = c.createOscillator(), bp = c.createBiquadFilter(), g = c.createGain();
      o.type = "sawtooth"; o.frequency.setValueAtTime(640, t); o.frequency.exponentialRampToValueAtTime(380, t + 0.22);
      bp.type = "bandpass"; bp.frequency.value = 1150; bp.Q.value = 1.6;
      g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol * 0.16, t + 0.03); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.26);
      o.connect(bp); bp.connect(g); this._pan(pan, g); o.start(t); o.stop(t + 0.3);
    }
  },
  // Trueno: ruido grave que rueda
  thunder(vol = 0.7) {
    if (!this.started) return;
    const c = this.ctx, t = c.currentTime, dur = 3.6;
    const s = c.createBufferSource(); s.buffer = this._noiseBuf; s.loop = true;
    const lp = c.createBiquadFilter(); lp.type = "lowpass";
    lp.frequency.setValueAtTime(700, t); lp.frequency.exponentialRampToValueAtTime(70, t + dur);
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol * 0.5, t + 0.12);
    g.gain.setTargetAtTime(vol * 0.18, t + 0.5, 0.7); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    s.connect(lp); lp.connect(g); g.connect(this.master); s.start(t); s.stop(t + dur + 0.1);
    const o = c.createOscillator(), og = c.createGain();
    o.type = "sine"; o.frequency.setValueAtTime(52, t); o.frequency.exponentialRampToValueAtTime(30, t + dur);
    og.gain.setValueAtTime(0.0001, t); og.gain.linearRampToValueAtTime(vol * 0.4, t + 0.2); og.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(og); og.connect(this.master); o.start(t); o.stop(t + dur + 0.1);
  },
  // Lluvia continua (0 = apagada). `muffle` 0..1: bajo techo se oye apagada y grave.
  setRain(level, muffle = 0) {
    if (!this.started) return;
    const c = this.ctx;
    if (!this._rain) {
      const s = c.createBufferSource(); s.buffer = this._noiseBuf; s.loop = true; s.playbackRate.value = 0.7;
      const hp = c.createBiquadFilter(); hp.type = "highpass"; hp.frequency.value = 380;
      const lp = c.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 4200; lp.Q.value = 0.4;
      const g = c.createGain(); g.gain.value = 0;
      // Rachas suaves: la lluvia sube y baja, no es un silbido fijo
      const lfo = c.createOscillator(), lg = c.createGain(); lfo.frequency.value = 0.13; lg.gain.value = 0.25;
      const mod = c.createGain(); mod.gain.value = 1; lfo.connect(lg); lg.connect(mod.gain);
      s.connect(hp); hp.connect(lp); lp.connect(mod); mod.connect(g); g.connect(this.master); s.start(); lfo.start();
      this._rain = { s, g, lp };
    }
    this._rain.g.gain.setTargetAtTime(level * 0.085, c.currentTime, 0.9);
    this._rain.lp.frequency.setTargetAtTime(4200 - muffle * 3000, c.currentTime, 0.6);
  },
  // Chasquido de fuego
  crackle(pan = 0, vol = 0.5) {
    if (!this.started) return;
    const c = this.ctx, t = c.currentTime;
    const s = c.createBufferSource(); s.buffer = this._noiseBuf;
    const hp = c.createBiquadFilter(); hp.type = "highpass"; hp.frequency.value = 2200 + Math.random() * 1500;
    const g = c.createGain();
    g.gain.setValueAtTime(vol * 0.2, t); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.03 + Math.random() * 0.05);
    s.connect(hp); hp.connect(g); this._pan(pan, g); s.start(t, Math.random() * 1.5); s.stop(t + 0.12);
  },
  // Rama que cruje en la oscuridad
  branch(pan = 0, vol = 0.5) {
    if (!this.started) return;
    const c = this.ctx, t0 = c.currentTime;
    [0, 0.07 + Math.random() * 0.06].forEach((d, i) => {
      const t = t0 + d, s = c.createBufferSource(); s.buffer = this._noiseBuf;
      const bp = c.createBiquadFilter(); bp.type = "bandpass"; bp.frequency.value = 1500 + i * 700; bp.Q.value = 3;
      const g = c.createGain();
      g.gain.setValueAtTime(vol * 0.35, t); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.05);
      s.connect(bp); bp.connect(g); this._pan(pan, g); s.start(t, Math.random()); s.stop(t + 0.1);
    });
  },
  // Latido del bosque
  // Campanita al encontrar una pieza
  chime() {
    if (!this.started) return;
    const c = this.ctx, t = c.currentTime;
    [[1174.7, 0], [1568, 0.11], [2093, 0.22]].forEach(([f, d]) => {
      const o = c.createOscillator(), g = c.createGain();
      o.type = "sine"; o.frequency.value = f;
      g.gain.setValueAtTime(0.0001, t + d); g.gain.linearRampToValueAtTime(0.14, t + d + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + d + 1.4);
      o.connect(g); g.connect(this.master); o.start(t + d); o.stop(t + d + 1.5);
    });
  },
  thump(vol = 0.3) {
    if (!this.started) return;
    const c = this.ctx, t = c.currentTime, o = c.createOscillator(), g = c.createGain();
    o.type = "sine"; o.frequency.setValueAtTime(74, t); o.frequency.exponentialRampToValueAtTime(36, t + 0.24);
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.3);
    o.connect(g); g.connect(this.master); o.start(t); o.stop(t + 0.32);
  },
});

// La caja de musica de Tommy: 5 piezas, una escondida en cada noche. Se guardan en este navegador.
// Con las 5, en la puerta final se puede tocar la caja: final bueno.
const TDPieces = {
  KEY: "sombra_pieces",
  ALL: ["llave", "peine", "cilindro", "tapa", "bailarina"],
  NAME: { llave: "la llave", peine: "el peine de metal", cilindro: "el cilindro", tapa: "la tapa grabada", bailarina: "la bailarina" },
  mem: null,
  _load() {
    if (this.mem) return;
    try { this.mem = JSON.parse(localStorage.getItem(this.KEY) || "[]"); } catch (e) { this.mem = []; }
    if (!Array.isArray(this.mem)) this.mem = [];
  },
  has(k) { this._load(); return this.mem.includes(k); },
  count() { this._load(); return this.ALL.filter((k) => this.mem.includes(k)).length; },
  add(k) { this._load(); if (!this.mem.includes(k)) { this.mem.push(k); try { localStorage.setItem(this.KEY, JSON.stringify(this.mem)); } catch (e) {} } },
  clear() { this.mem = []; try { localStorage.removeItem(this.KEY); } catch (e) {} },
  complete() { return this.count() >= this.ALL.length; },
  take(g, pr) {
    const k = pr.kind.replace("pieza_", ""), first = this.count() === 0;
    this.add(k);
    try { Sound.chime(); } catch (e) {}
    g.say(first ? "Una caja de musica... la de Tommy. Esto es solo una pieza. Debe haber mas." : `Otra pieza de la caja de Tommy: ${this.NAME[k]}. (${this.count()}/5)`, 5);
  },
};
// Cuaderno de Alex: cada nota que lees queda guardada aqui, y al juntar todas las de una noche Alex escribe una conclusion.
const TDNotebook = {
  KEY: "sombra_cuaderno", list: null,
  CONCL: {
    0: "Papa sabe algo. Un dibujo de Tommy con 'un amigo muy alto', una caja que nunca abre y un recorte de 1971 con nuestro apellido. Esto no empezo esta noche.",
    1: "Papa estuvo aqui en 1971, y Daniel era su hermano. Tommy sigue el mismo camino, con alguien muy alto a su lado. Y Papa nunca me dijo nada.",
    2: "Los ninos del campamento no huyen del hombre alto. Alguien mas los busca de noche, y a ella si le tienen miedo.",
    3: "No se lleva a cualquiera: vuelve por las mismas sangres. Miller lo supo antes que nadie. Y la radio no siempre dice la verdad.",
    4: "Cada piedra guarda a un nino. Una de ellas es la de Daniel. Y la ultima es la de mi hermano.",
    5: "Una sola puerta, una sola vez, solo para uno. Ya se lo que me va a costar.",
  },
  _load() { if (this.list) return; try { this.list = JSON.parse(localStorage.getItem(this.KEY) || "[]"); } catch (e) { this.list = []; } if (!Array.isArray(this.list)) this.list = []; },
  _save() { try { localStorage.setItem(this.KEY, JSON.stringify(this.list)); } catch (e) {} },
  count() { this._load(); return this.list.length; },
  clear() { this.list = []; this._save(); },
  add(doc, g) {
    this._load();
    const e = { act: g.night, day: !!g.isDay, kind: doc.kind || "diario", title: doc.title || "", text: doc.text || "", voice: doc.voice || null };
    if (this.list.some((q) => q.act === e.act && q.day === e.day && q.title === e.title && q.text === e.text)) return false;
    this.list.push(e); this._save(); return true;
  },
  // Si ya tienes todas las notas de esta noche, Alex escribe lo que concluye (una sola vez)
  concluir(g) {
    this._load();
    if (g.isDay || !TDLevel.notes.length || !TDLevel.notes.every((n) => n.collected) || !this.CONCL[g.night]) return false;
    const title = "CONCLUSION - " + (TDLevel.label || "") + ": " + (TDLevel.name || "");
    if (this.list.some((q) => q.act === g.night && !q.day && q.title === title)) return false;
    this.list.push({ act: g.night, day: false, kind: "diario", title, text: this.CONCL[g.night], voice: null, concl: true });
    this._save(); return true;
  },
  groups() {
    this._load();
    const m = new Map();
    for (const e of this.list) { const k = (e.day ? "d" : "n") + e.act; if (!m.has(k)) m.set(k, { key: k, act: e.act, day: e.day, items: [] }); m.get(k).items.push(e); }
    return [...m.values()].sort((a, b) => a.act - b.act || (b.day ? 1 : 0) - (a.day ? 1 : 0));
  },
  label(gr) {
    const d = gr.day ? TDLevel._dayDefs[gr.act] : TDLevel._defs[gr.act];
    return d ? `${d.label}: ${d.name}${gr.day ? " (dia)" : ""}` : "";
  },
};
// Tutoriales: avisos cortos la primera vez que pasa algo nuevo (pilas, notas, cordura...). Se guardan en este navegador.
const TDTuto = {
  KEY: "sombra_tuto",
  seen: null, cur: null, gap: 2,
  TEXTS: {
    pieza: ["CAJA DE MUSICA", "Hay una pieza escondida por noche. Con las 5 se abre el final bueno. Cambian de lugar en cada partida."],
    consuelo: ["COSAS DE TOMMY", "Dulces, dibujos y fotos de Tommy devuelven cordura. Mantén E para tomarlos. Hay varios por noche."],
    nota: ["NOTAS", "Acércate a una nota y pulsa E para leerla. Cuentan la historia y las necesitas para poder salir."],
    cuaderno: ["EL CUADERNO", "Cada nota que lees se guarda en el cuaderno de Alex: pausa y CUADERNO, o la tecla N. Al juntar todas las de una noche, Alex escribe su conclusión."],
    pila: ["PILAS", "Recargan tu linterna: solo camina sobre ellas. F prende o apaga la luz. Sin luz ahorras pila, pero baja tu cordura."],
    mantener: ["MANTEN E", "Para recoger o activar algo, mantén E hasta llenar el porcentaje. Si hace ruido, los monstruos lo oyen."],
    esconder: ["ESCONDERTE", "Los arbustos te esconden. Quédate quieto y aguanta: el monstruo pasa de largo."],
    correr: ["CORRER", "SHIFT para correr. Gasta AGUANTE y hace ruido. Si se acaba, te quedas sin aire."],
    miedo: ["EL PULSO", "El pulso de arriba es tu miedo. Late más rápido cuando algo se acerca. Si se llena, pierdes."],
    cordura: ["CORDURA", "Baja en la oscuridad y cerca de los monstruos. Con poca oyes susurros y ves cosas que no existen. A cero pierdes. Se recupera con cosas de Tommy o junto a una luz segura."],
    luz: ["LUZ SEGURA", "Junto a una fogata o un foco encendido los monstruos no entran y tu cordura sube sola."],
  },
  _load() { if (this.seen) return; try { this.seen = JSON.parse(localStorage.getItem(this.KEY) || "[]"); } catch (e) { this.seen = []; } if (!Array.isArray(this.seen)) this.seen = []; },
  has(k) { this._load(); return this.seen.includes(k); },
  clear() { this.seen = []; this.cur = null; try { localStorage.removeItem(this.KEY); } catch (e) {} },
  show(k) {
    this._load(); this.seen.push(k); this.cur = { key: k, t: 10, age: 0 };
    try { localStorage.setItem(this.KEY, JSON.stringify(this.seen)); } catch (e) {}
    try { Sound.readTick(); } catch (e) {}
  },
  update(g, dt) {
    if (typeof Settings !== "undefined" && !Settings.tutorials) { this.cur = null; return; }
    if (g.state !== "playing") return;
    if (this.cur) { this.cur.age += dt; if ((this.cur.t -= dt) <= 0) { this.cur = null; this.gap = 3; } return; }
    if ((this.gap -= dt) > 0 || g.subtitle || TDLevel.room) return;
    const p = g.player, near = (o, d) => Math.hypot(o.x - p.x, o.y - p.y) < d, night = !g.isDay;
    const props = TDLevel.props.filter((q) => !q.done && !q.hidden);
    const T = TDLevel.TILE, pt = TDLevel.tileAtPx(p.x, p.y);
    const bush = () => { if (!TDLevel.bushes) return false; for (let r = pt.r - 2; r <= pt.r + 2; r++) for (let c = pt.c - 2; c <= pt.c + 2; c++) if (TDLevel.bushes.has(r + "," + c)) return true; return false; };
    const checks = [
      ["pieza", () => props.some((q) => q.kind.startsWith("pieza_") && near(q, 120))],
      ["consuelo", () => props.some((q) => q.kind === "consuelo" && near(q, 120))],
      ["nota", () => TDLevel.notes.some((n) => !n.collected && near(n, 110))],
      ["cuaderno", () => TDNotebook.count() > 0],
      ["pila", () => TDLevel.batteries.some((b) => !b.taken && near(b, 120))],
      ["mantener", () => props.some((q) => TDWorld.TASKS[q.kind] && !["ruiz", "rastro"].includes(q.kind) && near(q, 90))],
      ["esconder", () => night && (p.hidden || bush())],
      ["correr", () => night && p.stamina < 75],
      ["miedo", () => night && g.static > 22],
      ["cordura", () => night && TDSanity.on && g.sanity < 92],
      ["luz", () => night && TDSanity.on && TDSanity._safe(g)],
    ];
    for (const [k, cond] of checks) if (!this.has(k) && cond()) { this.show(k); break; }
  },
  draw(ctx, g) {
    const c = this.cur; if (!c || (typeof Settings !== "undefined" && !Settings.tutorials)) return;
    const tx = this.TEXTS[c.key]; if (!tx) return;
    const a = Math.max(0, Math.min(1, c.t, c.age * 3));
    const x = 20, y = 172, w = 350, pad = 12;
    ctx.save(); ctx.globalAlpha = a; ctx.font = "13px 'Trebuchet MS', sans-serif";
    const words = tx[1].split(" "), lines = []; let cur = "";
    for (const wd of words) { const t2 = cur ? cur + " " + wd : wd; if (ctx.measureText(t2).width > w - pad * 2 - 4 && cur) { lines.push(cur); cur = wd; } else cur = t2; }
    lines.push(cur);
    const h = 30 + lines.length * 17 + pad;
    ctx.fillStyle = "rgba(8,10,16,0.84)"; ctx.fillRect(x, y, w, h);
    ctx.fillStyle = "#c9b27a"; ctx.fillRect(x, y, 3, h);
    ctx.fillStyle = "#c9b27a"; ctx.font = "bold 12px 'Trebuchet MS', sans-serif"; ctx.fillText("?  TUTORIAL  ·  " + tx[0], x + pad + 2, y + 20);
    ctx.fillStyle = "#e4e8e0"; ctx.font = "13px 'Trebuchet MS', sans-serif";
    lines.forEach((ln, i) => ctx.fillText(ln, x + pad + 2, y + 40 + i * 17));
    ctx.restore();
  },
};
// El bosque te recuerda: donde moriste queda tu linterna con una nota tuya, y cada muerte revela un recuerdo.
const TDMemory = {
  KEY: "sombra_muertes",
  FRAGS: [
    ["1953", "Elias, 10 anos, no volvio del bosque.\nSu madre lo busco todas las noches, hasta que ya no pudo mas."],
    ["1971", "Daniel, 9 anos, dijo que oia un llanto entre los pinos.\nSu hermano mayor, de 12, corrio. Solo uno volvio a casa."],
    ["1985", "Campamento Willow. Doce ninos.\nLa consejera conto las literas: falta una. Nadie recuerda de quien era."],
    ["1985", "Guardabosques Miller, dia catorce:\n'Nunca hay cuerpos. Los perros se sientan y miran hacia arriba.'"],
    ["PAPA", "Papa guarda una caja de musica en su cuarto.\nNunca la abre. Nunca dijo de quien era."],
    ["SIN FECHA", "Alguien cuida a los ninos que se pierden en el bosque.\nNo se si es bueno o malo. Nadie lo ha visto de frente."],
    ["1998", "Tommy dibujo a su amigo, el senor muy alto.\nAbajo escribio: 'el me cuida'. Yo me reia."],
    ["LA PUERTA", "Una sola vez cada trece anos, el bosque abre una puerta.\nSe abre una sola vez. Y solo para uno."],
  ],
  ADVICE: {
    esbelto: "Aqui me alcanzo el Esbelto. Corri, y eso le gusta.\nSi me escondo en un arbusto y aguanto la respiracion, me pierde.",
    llorona: "Aqui me alcanzo su llanto. Alumbre y corri, y se lanzo contra mi.\nQuedarme quieto y sin luz. No correr. La fogata la frena.",
    jeff: "Aqui me atrapo Jeff. Se rie antes de llegar.\nLa luz lo frena un instante. No darle la espalda.",
    cordura: "Aqui perdi la cabeza. Oia a Tommy y no estaba.\nHay cosas suyas por el bosque. Y una luz segura ayuda.",
  },
  TALK: { 2: "...otra vez.", 5: "Cada vez que caes, yo te recuerdo. No me tengas miedo.", 10: "Sigue. Yo tambien me canse de esperar." },
  total: null, session: 0, last: null, pending: false, gift: false, eggDone: false,
  _load() { if (this.total !== null) return; try { this.total = parseInt(localStorage.getItem(this.KEY) || "0", 10) || 0; } catch (e) { this.total = 0; } },
  record(g) {
    this._load(); this.total++; this.session++; this.pending = true;
    try { localStorage.setItem(this.KEY, String(this.total)); } catch (e) {}
    this.last = { night: g.night, x: g.player.x, y: g.player.y, cause: g.deathBy || "esbelto" };
  },
  apply(g, i) {
    if (!this.pending) return;
    this.pending = false;
    const L = this.last, n = this.total;
    // Tu linterna donde caiste (y el Esbelto, si fue el, te espera cerca)
    if (L && L.night === i && !TDLevel.room) {
      const t = TDLevel.tileAtPx(L.x, L.y);
      TDLevel.props.push({ x: L.x, y: L.y, tile: t, kind: "rastro", lit: false, cause: L.cause });
      if (L.cause === "esbelto" && !g.dormant && g.slenders.length) {
        const s0 = TDLevel.tileAtPx(TDLevel.start.x, TDLevel.start.y);
        if (Math.hypot(t.c - s0.c, t.r - s0.r) > 14) {
          const sp = TDLevel._snapOpen(t.c, t.r), s = g.slenders[0];
          s.x = sp.c * TDLevel.TILE + TDLevel.TILE / 2; s.y = sp.r * TDLevel.TILE + TDLevel.TILE / 2;
        }
      }
    }
    if (this.gift) { this.gift = false; g.player.battery = 100; Story.after(2, () => g.hint("Tommy te guardo una pila. Bateria al maximo", 5)); }
    const f = this.FRAGS[n - 1];
    if (f) Story.after(2.5, () => {
      if (g.state !== "playing") return;
      g.state = "note";
      g._emit("note", { kind: "diario", title: `RECUERDO ${n}/${this.FRAGS.length}  ·  ${f[0]}`, voice: "rec_" + n, text: f[1] });
    });
    if (this.TALK[n]) Story.after(this.FRAGS[n - 1] ? 14 : 4, () => {
      if (g.state !== "playing") return;
      const b = Sound.clips["whisper" + (1 + Math.floor(Math.random() * 3))];
      if (b && Sound.started) { const c = Sound.ctx, src = c.createBufferSource(), gn = c.createGain(); src.buffer = b; gn.gain.value = 0.5; src.connect(gn); Sound._pan(0, gn); src.start(); }
      g.say("El Esbelto: " + this.TALK[n], 5, null);
    });
  },
  onMarker(g, q) {
    g.player.battery = Math.min(100, g.player.battery + 30);
    g.state = "note";
    g._emit("note", { kind: "diario", title: "MI LINTERNA", voice: "cons_" + (this.ADVICE[q.cause] ? q.cause : "esbelto"), text: this.ADVICE[q.cause] || this.ADVICE.esbelto });
  },
};
// Cordura: baja en la oscuridad y cerca de lo que te persigue. Con poca, oyes y ves cosas que no estan.
// Se recupera con cosas de Tommy (dulces, dibujos...) y junto a una luz segura. A cero, pierdes.
const TDSanity = {
  FACTOR: [0, 0.5, 0.8, 1, 1.1, 1.2],       // por noche (el prologo no la usa)
  COUNT: [0, 2, 3, 3, 3, 3],                  // cuantas cosas de Tommy hay por noche
  ITEMS: [
    ["dulce", "Un dulce de Tommy"], ["dibujo", "Un dibujo de Tommy"],
    ["foto", "Una foto de la familia"], ["llavero", "El llavero de Tommy"],
  ],
  reset(g, i) {
    this.on = i >= 1; this.night = i; g.sanity = 100; this.t = 0;
    this.nextWhisper = 20 + Math.random() * 15; this.nextSee = 30 + Math.random() * 20; this.nextFake = 45 + Math.random() * 25;
    this.bark = { 60: false, 30: false, 12: false };
    if (!this.on) return;
    for (let k = 0; k < (this.COUNT[i] || 0); k++) {
      const [v, name] = this.ITEMS[(k + Math.floor(Math.random() * 4)) % 4];
      TDLevel.props.push({ x: TDLevel.start.x, y: TDLevel.start.y, tile: TDLevel.tileAtPx(TDLevel.start.x, TDLevel.start.y), kind: "consuelo", lit: false, variant: v, name });
    }
  },
  add(g, n, msg) {
    g.sanity = Math.min(100, g.sanity + n);
    try { Sound.chime(); } catch (e) {}
    if (msg) g.hint(`${msg}. Cordura +${n}`, 4);
  },
  _safe(g) {
    const p = g.player;
    return TDLevel.props.some((q) => q.lit && Math.hypot(p.x - q.x, p.y - q.y) < (q.safe || 150)) ||
      TDLevel.generators.some((q) => q.active && Math.hypot(p.x - q.x, p.y - q.y) < q.radius);
  },
  update(g, dt) {
    if (!this.on || g.state !== "playing") return;
    const p = g.player;
    if (TDLevel.room) { g.sanity = Math.min(100, g.sanity + 0.4 * dt); return; }
    this.t += dt;
    const f = this.FACTOR[this.night] || 1;
    const llo = (typeof TDEntities !== "undefined" && TDEntities.llorona && TDEntities.llorona.state !== "gone") ? TDEntities.llorona : null;
    let d = p.flashlight && p.battery > 0 ? 0.18 : 0.5;
    d += 2.2 * (g.proximity || 0);
    if (llo && Math.hypot(llo.x - p.x, llo.y - p.y) < 500) d += 1.0;
    if (g.threatState() === "chase") d += 0.8;
    if (this._safe(g)) g.sanity = Math.min(100, g.sanity + 2.2 * dt);
    else g.sanity = Math.max(0, g.sanity - d * f * dt);
    const s = g.sanity;
    // Frases de Alex al cruzar ciertos umbrales
    if (s < 60 && !this.bark[60]) { this.bark[60] = true; g.say("Estoy oyendo cosas... no es real.", 3.5, null); }
    if (s < 30 && !this.bark[30]) { this.bark[30] = true; g.say("Siento que me voy a quebrar. Necesito algo de Tommy.", 4, null); }
    if (s < 12 && !this.bark[12]) { this.bark[12] = true; g.hint("¡Casi pierdes la cabeza! Busca algo de Tommy o una luz", 5); }
    const pan = () => Math.random() * 2 - 1;
    // Susurros al azar
    if (s < 70 && (this.nextWhisper -= dt) <= 0) {
      this.nextWhisper = 8 + (s / 70) * 28 + Math.random() * 10;
      const b = Sound.clips["whisper" + (1 + Math.floor(Math.random() * 3))];
      if (b && Sound.started) {
        const c = Sound.ctx, src = c.createBufferSource(), gn = c.createGain(); src.buffer = b; gn.gain.value = 0.22 + (1 - s / 70) * 0.35;
        src.connect(gn); Sound._pan(pan(), gn); src.start();
      }
    }
    // Figuras en el borde de la vista
    if (s < 55 && (this.nextSee -= dt) <= 0) {
      this.nextSee = 10 + (s / 55) * 30 + Math.random() * 10;
      for (let k = 0; k < 10; k++) {
        const a = Math.random() * 6.2832, dist = 260 + Math.random() * 120;
        const x = p.x + Math.cos(a) * dist, y = p.y + Math.sin(a) * dist;
        if (TDLevel.circleHitsWall(x, y, 14)) continue;
        g.appear(x, y, 1.4); g.flickerLight(0.5); g.static = Math.min(95, g.static + 5); try { Sound.glitchBurst(0.1); } catch (e) {}
        break;
      }
    }
    // Sonidos falsos: pasos detras de ti, la voz de Tommy
    if (s < 40 && (this.nextFake -= dt) <= 0) {
      this.nextFake = 12 + (s / 40) * 35 + Math.random() * 12;
      if (Math.random() < 0.5) { const q = pan(); for (let k = 0; k < 4; k++) setTimeout(() => { try { Sound.slenderStep(q, 0.45); } catch (e) {} }, k * 420); }
      else Sound.playFx("n2_tommy", pan(), 0.5);
    }
  },
  // Pantalla: bordes oscuros y violetas, y ruido de imagen con poca cordura
  draw(ctx, g) {
    if (!this.on || TDLevel.room) return;
    const s = g.sanity; if (s >= 70) return;
    const k = (70 - s) / 70, W = g.W, H = g.H;
    const vg = ctx.createRadialGradient(W / 2, H / 2, H * 0.3, W / 2, H / 2, H * 0.85);
    vg.addColorStop(0, "rgba(40,10,60,0)"); vg.addColorStop(1, `rgba(30,8,50,${0.55 * k})`);
    ctx.fillStyle = vg; ctx.fillRect(0, 0, W, H);
    if (s < 35 && Math.random() < 0.25) {
      ctx.fillStyle = `rgba(200,200,255,${0.03 + 0.05 * k})`;
      for (let n = 0; n < 3; n++) ctx.fillRect(0, Math.random() * H, W, 1 + Math.random() * 3);
    }
  },
};
// Alex habla solo: cansancio, pila, miedo, animales. Frases cortas, con espera entre una y otra.
const TDBark = {
  LINES: {
    bat1: "Se me esta acabando la pila... hay que cuidarla.",
    bat2: "La luz esta muy debil. No voy a ver nada.",
    bat0: "Se apago... Tommy, aguanta.",
    batnew: "Una pila. Gracias a quien la dejo.",
    tired1: "No puedo mas... necesito respirar.",
    tired2: "Las piernas me tiemblan...",
    hide: "Shhh... ni respirar.",
    near: "Esta cerca. Lo siento en la nuca.",
    fear: "Calma, Alex... no es real. No es real.",
    chase: "¡Corre! ¡Corre!",
    safe: "Creo que lo perdi... por ahora.",
    idle: "Tengo que seguir. Tommy me necesita.",
    wolf: "Lobos... lo que faltaba.",
    thunder: "¡Ese trueno! Casi me da un infarto.",
    fire: "Todo esta ardiendo... y no hay humo.",
    rain: "Llueve a cantaros. Perfecto.",
    llorona: "Ese llanto... no la mires. Quedate quieto.",
    jeff: "¿Quien es ese...? ¡Esta sonriendo!",
    jeffgone: "Se fue... riendose.",
  },
  // Cuanto esperar para repetir cada frase (0 = una sola vez por noche)
  GAP: { batnew: 20, tired1: 50, tired2: 50, hide: 40, near: 70, fear: 90, chase: 60, safe: 60, idle: 55 },
  cd: 0, last: {}, said: {}, idle: 0, prevBat: 100, prevHidden: false, chasing: 0, wasChase: false, lowT: 0, tiredAlt: 0, t: 0, pending: [],

  reset(g) {
    this.cd = 7; this.last = {}; this.said = {}; this.idle = 0; this.prevBat = (g && g.player) ? g.player.battery : 100; this.prevHidden = false;
    this.chasing = 0; this.wasChase = false; this.tiredAlt = 0; this.t = 0; this.pending = [];
  },
  say(g, key, force) {
    if (g.state !== "playing" || TDLevel.room && key !== "chase") return false;
    const gap = this.GAP[key];
    if (gap == null ? this.said[key] : (this.t - (this.last[key] ?? -1e9)) < gap) return false;
    if (!force && (g.subtitle || this.cd > 0)) return false;
    this.said[key] = true; this.last[key] = this.t; this.cd = 13;
    g.say(this.LINES[key], 3.4, "b_" + key);
    return true;
  },
  later(key, secs) { this.pending.push({ key, t: secs }); },
  update(g, dt) {
    const p = g.player;
    this.t += dt; if (this.cd > 0) this.cd -= dt;
    for (const q of this.pending) q.t -= dt;
    for (const q of this.pending.filter((x) => x.t <= 0)) this.say(g, q.key);
    this.pending = this.pending.filter((x) => x.t > 0);
    // Pila
    if (p.battery > this.prevBat + 20 && this.prevBat < 50) this.say(g, "batnew", true);
    else if (p.battery <= 0 && this.prevBat > 0) this.say(g, "bat0", true);
    else if (p.battery < 15 && p.battery > 0) this.say(g, "bat2");
    else if (p.battery < 35 && p.battery >= 15) this.say(g, "bat1");
    this.prevBat = p.battery;
    // Cansancio
    if (p.stamina < 18) { if (this.say(g, this.tiredAlt ? "tired2" : "tired1")) this.tiredAlt ^= 1; }
    // Esconderse y miedo
    if (p.hidden && !this.prevHidden) this.say(g, "hide");
    this.prevHidden = p.hidden;
    if (g.proximity > 0.55) this.say(g, "near");
    if (g.static > 70) this.say(g, "fear");
    // Persecucion
    const chase = !g.dormant && g.slenders.some((s) => s.state === "chase");
    if (chase) { this.chasing += dt; if (!this.wasChase) this.say(g, "chase", true); this.lowT = 0; }
    else { this.lowT += dt; if (this.wasChase && this.chasing > 4 && this.lowT > 6) { this.say(g, "safe"); this.chasing = 0; } if (this.lowT > 6) this.chasing = 0; }
    this.wasChase = chase;
    // Quieto mucho rato
    if (p.moving) this.idle = 0; else this.idle += dt;
    if (this.idle > 22) { this.say(g, "idle"); this.idle = 0; }
  },
};

const TDWorld = {
  night: -1, prof: null, t: 0, drops: [], embers: [], motes: [], flies: [], blobs: [],
  ghosts: [], flash: 0, thunderIn: -1, burning: new Set(), burnList: [], timers: {}, pulseT: 0,

  // ---- Clima y animales por noche ----
  PROFILES: {
    0: { rain: 0.45, thunder: [28, 55, 0.35], inside: true },
    1: { fog: 0.35, sounds: [["owl", 16, 32, 0.5], ["wolf", 60, 100, 0.3], ["branch", 22, 40, 0.5]] },
    2: { fog: 0.15, flies: 16, sounds: [["owl", 18, 36, 0.5], ["wolf", 70, 120, 0.3], ["branch", 26, 46, 0.5]] },
    3: { rain: 1, fog: 0.2, thunder: [9, 22, 1], sounds: [["branch", 18, 34, 0.5]] },
    4: { fog: 0.85, motes: 26, sounds: [["wolf", 13, 26, 0.6], ["branch", 16, 30, 0.5]] },
    5: { fog: 0.3, embers: 70, fireTrees: true, pulse: true, sounds: [["crow", 14, 28, 0.5], ["wolf", 40, 70, 0.35], ["branch", 9, 18, 0.5]] },
  },

  // ---- Tareas (props con E sostenido) ----
  TASKS: {
    fusible: { hold: 0.6, label: "Tomando fusible" },
    bombilla: { hold: 0.9, label: "Tomando la bombilla" },
    pieza_llave: { hold: 0.9, label: "Tomando la pieza", piece: true },
    pieza_peine: { hold: 0.9, label: "Tomando la pieza", piece: true },
    pieza_cilindro: { hold: 0.9, label: "Tomando la pieza", piece: true },
    pieza_tapa: { hold: 0.9, label: "Tomando la pieza", piece: true },
    pieza_bailarina: { hold: 0.9, label: "Tomando la pieza", piece: true },
    caja: { hold: 1.4, label: "Colocando fusibles", lit: true, safe: 260 },
    antena: { hold: 3.2, label: "Llamando por radio", noisy: true },
    piedra: { hold: 2.0, label: "Rompiendo la piedra", noisy: true },
    piedra_tommy: { hold: 2.6, label: "Rompiendo la piedra", noisy: true },
    brasero: { hold: 1.6, label: "Encendiendo el brasero", noisy: true, lit: true, safe: 200 },
    ruiz: { hold: 0.25, label: "Hablando con Ruiz" },
    farola: { hold: 1.4, label: "Encendiendo el farol", noisy: true, lit: true, safe: 170 },
    llave_reja: { hold: 0.6, label: "Tomando la llave" },
    consuelo: { hold: 0.5, label: "Tomando algo de Tommy", sanity: 25 },
    rastro: { hold: 0.6, label: "Recogiendo tu linterna", marker: true },
    gorra: { hold: 0.8, label: "Descolgando la gorra" },
  },
  count(kind, doneOnly = true) {
    return TDLevel.props.filter((q) => q.kind === kind && (!doneOnly || q.done)).length;
  },
  total(kind) { return TDLevel.props.filter((q) => q.kind === kind).length; },
  restore(q) { const c = this.TASKS[q.kind]; if (c && c.lit) { q.lit = true; q.safe = c.safe; } },

  start(g, i) {
    this.night = i; this.prof = this.PROFILES[i] || null; this.t = 0; this.ghosts = []; this.flash = 0; this.thunderIn = -1;
    this.drops = []; this.embers = []; this.motes = []; this.flies = []; this.blobs = [];
    this.timers = {}; this.pulseT = 0; this.burning = new Set(); this.burnList = []; this.inside = 0; this._rainIn = -1;
    TDBark.reset(g);
    TDSanity.reset(g, i);
    for (const pr of TDLevel.props) if (pr.kind.startsWith("pieza_") && TDPieces.has(pr.kind.slice(6))) pr.done = true;   // ya la tienes
    this._placePieces();
    if (i === 3) TDBark.later("rain", 16);
    const p = this.prof;
    Sound.setRain(p && p.rain ? p.rain : 0, p && p.inside ? 1 : 0);
    if (!p) return;
    const W = g.W, H = g.H, rnd = Math.random;
    if (p.rain && !p.inside) for (let k = 0; k < 110; k++) this.drops.push({ x: rnd() * W, y: rnd() * H, v: 620 + rnd() * 260, l: 10 + rnd() * 12 });
    if (p.embers) for (let k = 0; k < p.embers; k++) this.embers.push(this._ember(W, H, true));
    if (p.motes) for (let k = 0; k < p.motes; k++) this.motes.push({ x: rnd() * W, y: rnd() * H, a: rnd() * 6.28, s: 8 + rnd() * 14 });
    if (p.flies) for (let k = 0; k < p.flies; k++) this.flies.push({ x: rnd() * W, y: rnd() * H, a: rnd() * 6.28, ph: rnd() * 6.28 });
    if (p.fog) for (let k = 0; k < 16; k++) this.blobs.push({ x: rnd() * TDLevel.cols * TDLevel.TILE, y: rnd() * TDLevel.rows * TDLevel.TILE, r: 170 + rnd() * 170, v: 6 + rnd() * 10 });
    if (p.fireTrees) {
      for (let r = 0; r < TDLevel.rows; r++) for (let c = 0; c < TDLevel.cols; c++) {
        if (TDLevel.grid[r][c] !== 1) continue;
        if ((r * 7 + c * 3) % 5 === 0) continue;                 // piedras
        if (TDLevel.propTiles && TDLevel.propTiles.has(r + "," + c)) continue;
        if ((c * 13 + r * 29) % 8 === 0) { this.burning.add(r + "," + c); this.burnList.push({ c, r }); }
      }
    }
    (p.sounds || []).forEach(([k, a, b]) => { this.timers[k] = a + rnd() * (b - a) * 0.8; });
    if (p.thunder) this.timers.thunder = p.thunder[0] + rnd() * (p.thunder[1] - p.thunder[0]);
  },

  // La pieza de la caja cambia de lugar cada vez que empiezas o reintentas la noche.
  // Solo cae en casillas abiertas a las que se puede llegar desde el inicio, lejos del inicio, de la salida y de otros objetos.
  _placePieces() {
    const L = TDLevel, T = L.TILE;
    const pcs = L.props.filter((q) => (q.kind.startsWith("pieza_") || q.kind === "consuelo") && !q.done);
    if (!pcs.length || !L.grid || !L.start) return;
    const sc = Math.floor(L.start.x / T), sr = Math.floor(L.start.y / T);
    const seen = new Uint8Array(L.rows * L.cols), reach = [], st = [[sc, sr]];
    seen[sr * L.cols + sc] = 1;
    while (st.length) {
      const [c, r] = st.pop(); reach.push([c, r]);
      for (const [dc, dr] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const nc = c + dc, nr = r + dr;
        if (L.isWallTile(nc, nr) || seen[nr * L.cols + nc]) continue;
        seen[nr * L.cols + nc] = 1; st.push([nc, nr]);
      }
    }
    const ex = L.exit ? L.exit.tile : null;
    const others = [].concat(L.notes || [], L.batteries || [], L.props.filter((q) => !pcs.includes(q)));
    const far = (c, r, list, d) => !list.some((o) => { const oc = Math.floor(o.x / T), or = Math.floor(o.y / T); return Math.hypot(oc - c, or - r) < d; });
    const roomy = (c, r) => !L.isWallTile(c + 1, r) && !L.isWallTile(c - 1, r) && !L.isWallTile(c, r + 1) && !L.isWallTile(c, r - 1);
    const picked = [];
    for (const q of pcs) {
      const ok = (c, r, dStart, dExit, dOther) =>
        roomy(c, r) && Math.hypot(c - sc, r - sr) >= dStart && (!ex || Math.hypot(c - ex.c, r - ex.r) >= dExit) &&
        far(c, r, others, dOther) && far(c, r, picked, dOther) && !(L.propTiles && L.propTiles.has(r + "," + c));
      let cand = reach.filter(([c, r]) => ok(c, r, 14, 8, 3));
      if (!cand.length) cand = reach.filter(([c, r]) => ok(c, r, 7, 4, 2));
      if (!cand.length) continue;                                 // sin lugar bueno: se queda donde estaba
      const [c, r] = cand[Math.floor(Math.random() * cand.length)];
      const p = L.center(c, r);
      q.x = p.x; q.y = p.y; q.tile = { c, r };
      picked.push({ x: p.x, y: p.y });
    }
  },

  stop() { this.prof = null; try { Sound.setRain(0); } catch (e) {} },

  _ember(W, H, any) {
    const rnd = Math.random;
    return { x: rnd() * W, y: any ? rnd() * H : H + 10, v: 24 + rnd() * 50, s: 1 + rnd() * 2.2, ph: rnd() * 6.28, w: 8 + rnd() * 20 };
  },

  update(g, dt) {
    const p = this.prof;
    this.t += dt;
    TDSanity.update(g, dt);
    TDTuto.update(g, dt);
    if (this.flash > 0) this.flash -= dt * 1.6;
    if (this.thunderIn >= 0 && (this.thunderIn -= dt) < 0) { this.thunderIn = -1; Sound.thunder(p && p.rain >= 1 ? 0.8 : 0.45); TDBark.later("thunder", 1.2); }
    const pl = g.player, W = g.W, H = g.H;
    // Bajo techo: la lluvia deja de verse y casi no se oye
    let under = !!TDLevel.room;
    if (!under && TDLevel.tileMap && TDLevel.def && TDLevel.def.theme) {
      const tt = TDLevel.tileAtPx(pl.x, pl.y);
      under = !!(TDLevel.tileMap[tt.r] && TDLevel.tileMap[tt.r][tt.c] === ".");
    }
    this.inside = (this.inside || 0) + ((under ? 1 : 0) - (this.inside || 0)) * Math.min(1, dt * 3);
    if (p && p.rain && Math.abs(this.inside - (this._rainIn ?? -1)) > 0.02) {
      this._rainIn = this.inside; Sound.setRain(p.rain * (1 - 0.8 * this.inside), p.inside ? 1 : this.inside);
    }
    // Zonas de luz: nada del bosque entra donde hay fuego o luz encendida
    for (const pr of TDLevel.props) {
      if (!(pr.safe && pr.lit) || g.dormant) continue;
      for (const s of g.slenders) if (Math.hypot(s.x - pr.x, s.y - pr.y) < pr.safe) s.fleeFrom(pr.x, pr.y, dt);
    }
    // Ninos liberados: distraen al Esbelto
    for (const gh of this.ghosts) {
      gh.t -= dt; gh.y -= 6 * dt; gh.x += Math.sin(this.t * 1.3 + gh.ph) * 8 * dt;
      if (gh.lure && !g.dormant) for (const s of g.slenders) if (s.state !== "chase") s.lureTo(gh.x, gh.y, dt);
    }
    this.ghosts = this.ghosts.filter((gh) => gh.t > 0);
    TDBark.update(g, dt);
    if (!p) return;
    // Sonidos al azar (pan al azar para que vengan de un lado)
    for (const [k, a, b, vol] of (p.sounds || [])) {
      if ((this.timers[k] -= dt) <= 0) {
        this.timers[k] = a + Math.random() * (b - a);
        Sound[k]((Math.random() * 2 - 1) * 0.9, vol);
        if (k === "wolf") TDBark.later("wolf", 4.5);
      }
    }
    if (p.thunder && (this.timers.thunder -= dt) <= 0) {
      this.timers.thunder = p.thunder[0] + Math.random() * (p.thunder[1] - p.thunder[0]);
      this.flash = Settings.lessFlash ? 0.25 : 1;
      this.thunderIn = 0.35 + Math.random() * 1.6;
    }
    // Fuego cerca: se oye
    let fire = null, fd = 1e9;
    for (const pr of TDLevel.props) if (pr.lit && (pr.kind === "fogata" || pr.kind === "brasero")) {
      const d = Math.hypot(pl.x - pr.x, pl.y - pr.y); if (d < fd) { fd = d; fire = pr; }
    }
    if (p.fireTrees) for (const b of this.burnList) {
      const x = b.c * TDLevel.TILE, y = b.r * TDLevel.TILE, d = Math.hypot(pl.x - x, pl.y - y);
      if (d < fd) { fd = d; fire = { x, y }; }
    }
    if (fire && fd < 380 && Math.random() < dt * (3 + (1 - fd / 380) * 6)) {
      Sound.crackle(Math.max(-1, Math.min(1, (fire.x - pl.x) / 300)), 0.25 + 0.75 * (1 - fd / 380));
    }
    if (p.fireTrees && fire && fd < 260) TDBark.say(g, "fire");
    // Latido del bosque (Noche 5)
    if (p.pulse && (this.pulseT -= dt) <= 0) {
      this.pulseT = 1.15; Sound.thump(0.2);
      setTimeout(() => Sound.thump(0.12), 190);
    }
    // Particulas
    for (const d of this.drops) { d.y += d.v * dt; d.x -= d.v * 0.22 * dt; if (d.y > H) { d.y = -20; d.x = Math.random() * (W + 120); } }
    for (const e of this.embers) { e.y -= e.v * dt; e.x += Math.sin(this.t * 1.5 + e.ph) * e.w * dt; if (e.y < -10) Object.assign(e, this._ember(W, H, false)); }
    for (const m of this.motes) { m.a += (Math.random() - 0.5) * dt * 2; m.x += Math.cos(m.a) * m.s * dt; m.y += Math.sin(m.a) * m.s * dt - 3 * dt; if (m.x < -10) m.x = W; if (m.x > W + 10) m.x = 0; if (m.y < -10) m.y = H; if (m.y > H + 10) m.y = 0; }
    for (const f of this.flies) { f.a += (Math.random() - 0.5) * dt * 3; f.x += Math.cos(f.a) * 18 * dt; f.y += Math.sin(f.a) * 18 * dt; if (f.x < 0) f.x = W; if (f.x > W) f.x = 0; if (f.y < 0) f.y = H; if (f.y > H) f.y = 0; }
    for (const b of this.blobs) b.x += b.v * dt;
  },

  // ---- Dibujo del clima (en pantalla, antes de la oscuridad) ----
  drawWeather(ctx, g) {
    const p = this.prof; if (!p || g.state === "menu") return;
    const W = g.W, H = g.H;
    if (p.fog && !(TDLevel.tileMap)) {
      const span = TDLevel.cols * TDLevel.TILE;
      for (const b of this.blobs) {
        const x = ((b.x % span) + span) % span - g.camX, y = b.y - g.camY;
        if (x < -b.r || x > W + b.r || y < -b.r || y > H + b.r) continue;
        const gr = ctx.createRadialGradient(x, y, 10, x, y, b.r);
        gr.addColorStop(0, `rgba(150,165,185,${0.2 * p.fog})`); gr.addColorStop(1, "rgba(150,165,185,0)");
        ctx.fillStyle = gr; ctx.beginPath(); ctx.arc(x, y, b.r, 0, 6.2832); ctx.fill();
      }
    }
    if (this.drops.length && this.inside < 0.97) {
      ctx.strokeStyle = `rgba(170,190,220,${0.32 * (1 - this.inside)})`; ctx.lineWidth = 1; ctx.beginPath();
      for (const d of this.drops) { ctx.moveTo(d.x, d.y); ctx.lineTo(d.x + d.l * 0.22, d.y - d.l); }
      ctx.stroke();
    }
    if (this.embers.length) {
      ctx.save(); ctx.globalCompositeOperation = "lighter";
      for (const e of this.embers) {
        const fl = 0.55 + 0.45 * Math.sin(this.t * 7 + e.ph);
        ctx.fillStyle = `rgba(255,${120 + Math.floor(e.s * 40)},40,${0.75 * fl})`;
        ctx.fillRect(e.x, e.y, e.s, e.s);
      }
      ctx.restore();
    }
    if (this.flies.length) {
      ctx.save(); ctx.globalCompositeOperation = "lighter";
      for (const f of this.flies) {
        const k = 0.5 + 0.5 * Math.sin(this.t * 2.2 + f.ph);
        const gr = ctx.createRadialGradient(f.x, f.y, 0, f.x, f.y, 9);
        gr.addColorStop(0, `rgba(210,255,120,${0.8 * k})`); gr.addColorStop(1, "rgba(210,255,120,0)");
        ctx.fillStyle = gr; ctx.fillRect(f.x - 9, f.y - 9, 18, 18);
      }
      ctx.restore();
    }
    if (this.motes.length) {
      ctx.save(); ctx.globalCompositeOperation = "lighter";
      for (const m of this.motes) {
        const k = 0.35 + 0.35 * Math.sin(this.t * 1.6 + m.a);
        ctx.fillStyle = `rgba(150,200,255,${k})`; ctx.fillRect(m.x, m.y, 2, 2);
      }
      ctx.restore();
    }
  },

  // Encima de la oscuridad: relampagos y el latido rojo del corazon
  drawOver(ctx, g) {
    TDSanity.draw(ctx, g);
    const n = TDPieces.count();
    if (n > 0 && g.state === "playing") {
      ctx.save(); ctx.font = "14px Georgia, serif"; ctx.textAlign = "right";
      ctx.fillStyle = n >= 5 ? "rgba(255,226,140,0.95)" : "rgba(217,179,106,0.85)";
      ctx.fillText(`Caja de musica ${n}/5`, g.W - 24, 92); ctx.restore();
    }
    const p = this.prof; if (!p) return;
    const W = g.W, H = g.H;
    if (this.flash > 0) {
      ctx.fillStyle = `rgba(205,220,255,${Math.min(0.5, this.flash * 0.5)})`; ctx.fillRect(0, 0, W, H);
    }
    if (p.pulse) {
      const ph = (this.t % 1.15) / 1.15;
      const k = Math.max(0, Math.exp(-ph * 6) + 0.6 * Math.exp(-Math.abs(ph - 0.17) * 22)) * 0.5;
      const gr = ctx.createRadialGradient(W / 2, H / 2, H * 0.3, W / 2, H / 2, H * 0.95);
      gr.addColorStop(0, "rgba(120,10,5,0)"); gr.addColorStop(1, `rgba(150,16,8,${0.18 + k * 0.4})`);
      ctx.fillStyle = gr; ctx.fillRect(0, 0, W, H);
    }
  },

  // Luces que se recortan de la oscuridad: arboles que arden, braseros, caja de la estacion
  lightPoints(g) {
    const out = [], T = TDLevel.TILE, v = g._visibleTiles();
    for (const b of this.burnList) {
      if (b.c < v.c0 - 4 || b.c > v.c1 + 4 || b.r < v.r0 - 4 || b.r > v.r1 + 4) continue;
      out.push({ x: b.c * T + T / 2, y: b.r * T, r: 150, warm: true });
    }
    for (const pr of TDLevel.props) if (pr.lit && pr.kind !== "fogata") out.push({ x: pr.x, y: pr.y, r: pr.kind === "caja" ? 230 : 190, warm: pr.kind !== "caja" });
    return out;
  },

  // ---- Fuego ----
  flame(ctx, x, y, s, seed) {
    const t = this.t;
    ctx.save(); ctx.globalCompositeOperation = "lighter";
    const cols = ["rgba(255,80,20,0.5)", "rgba(255,140,30,0.55)", "rgba(255,205,80,0.6)", "rgba(255,248,200,0.65)"];
    for (let k = 0; k < 4; k++) {
      const ph = t * 9 + seed * 3 + k * 1.7, sw = Math.sin(ph) * s * 0.13;
      const h = s * (0.95 + 0.25 * Math.sin(ph * 1.3)) * (1 - k * 0.2), w = s * (0.4 - k * 0.07);
      ctx.fillStyle = cols[k];
      ctx.beginPath(); ctx.moveTo(x - w, y);
      ctx.quadraticCurveTo(x - w * 1.1 + sw, y - h * 0.5, x + sw * 1.7, y - h);
      ctx.quadraticCurveTo(x + w * 1.1 + sw, y - h * 0.5, x + w, y); ctx.closePath(); ctx.fill();
    }
    ctx.restore();
  },
  afterTree(ctx, c, r) {
    if (!this.prof || !this.burning.has(r + "," + c)) return;
    const T = TDLevel.TILE, x = c * T + T / 2, base = r * T + T * 0.95;
    this.flame(ctx, x - 6, base - T * 0.85, T * 0.9, c + r);
    this.flame(ctx, x + 9, base - T * 0.6, T * 0.6, c * 2 + r);
    this.flame(ctx, x, base - T * 0.1, T * 0.45, c + r * 3);
    ctx.save(); ctx.globalCompositeOperation = "lighter";
    const gr = ctx.createRadialGradient(x, base - T * 0.6, 4, x, base - T * 0.6, T * 1.6);
    gr.addColorStop(0, "rgba(255,120,30,0.28)"); gr.addColorStop(1, "rgba(255,120,30,0)");
    ctx.fillStyle = gr; ctx.fillRect(x - T * 1.6, base - T * 2.2, T * 3.2, T * 3.2);
    ctx.restore();
  },

  // ---- Nino fantasma que se libera de una piedra ----
  ghost(g, x, y, lure) {
    this.ghosts.push({ x, y, t: 9, max: 9, ph: Math.random() * 6, lure: !!lure });
  },

  // ---- Sprites de las tareas ----
  sprites(items, ctx, g) {
    for (const pr of TDLevel.props) {
      if (!this.TASKS[pr.kind] || pr.hidden) continue;
      items.push({ y: pr.y + 16, fn: () => this._drawTask(ctx, pr) });
    }
    for (const gh of this.ghosts) items.push({ y: gh.y + 10, fn: () => this._drawGhost(ctx, gh) });
  },
  _drawGhost(ctx, gh) {
    const k = gh.t / gh.max, a = Math.min(1, (1 - k) * 4, k * 2.2) * 0.8;
    if (a <= 0) return;
    ctx.save(); ctx.globalAlpha = a;
    const gr = ctx.createRadialGradient(gh.x, gh.y - 10, 2, gh.x, gh.y - 10, 34);
    gr.addColorStop(0, "rgba(170,210,255,0.5)"); gr.addColorStop(1, "rgba(170,210,255,0)");
    ctx.fillStyle = gr; ctx.fillRect(gh.x - 34, gh.y - 44, 68, 68);
    ctx.fillStyle = "rgba(215,232,255,0.92)";
    ctx.beginPath(); ctx.arc(gh.x, gh.y - 20, 6, 0, 6.2832); ctx.fill();
    ctx.beginPath(); ctx.moveTo(gh.x - 7, gh.y + 4); ctx.quadraticCurveTo(gh.x, gh.y - 18, gh.x + 7, gh.y + 4);
    ctx.quadraticCurveTo(gh.x + 3, gh.y + 8, gh.x, gh.y + 4); ctx.quadraticCurveTo(gh.x - 3, gh.y + 8, gh.x - 7, gh.y + 4); ctx.fill();
    ctx.restore();
  },
  _drawTask(ctx, pr) {
    const x = pr.x, y = pr.y, t = this.t, done = !!pr.done, T0 = TDLevel.TILE;
    ctx.save();
    ctx.fillStyle = "rgba(0,0,0,0.35)"; ctx.beginPath(); ctx.ellipse(x, y + 14, 18, 6, 0, 0, 6.2832); ctx.fill();
    if (pr.kind === "fusible") {
      if (done) { ctx.restore(); return; }
      const k = 0.6 + 0.4 * Math.sin(t * 3 + x);
      const gr = ctx.createRadialGradient(x, y, 2, x, y, 26);
      gr.addColorStop(0, `rgba(255,230,120,${0.45 * k})`); gr.addColorStop(1, "rgba(255,230,120,0)");
      ctx.fillStyle = gr; ctx.fillRect(x - 26, y - 26, 52, 52);
      ctx.fillStyle = "#cfc9b8"; ctx.fillRect(x - 3, y - 9, 6, 16);
      ctx.fillStyle = "#e8b53a"; ctx.fillRect(x - 4, y - 11, 8, 4); ctx.fillRect(x - 4, y + 5, 8, 3);
    } else if (pr.kind === "bombilla") {
      if (done) { ctx.restore(); return; }
      const k = 0.65 + 0.35 * Math.sin(t * 2.4 + x);
      ctx.globalCompositeOperation = "lighter";
      const gr = ctx.createRadialGradient(x, y - 6, 2, x, y - 6, 70);
      gr.addColorStop(0, `rgba(255,236,150,${0.55 * k})`); gr.addColorStop(1, "rgba(255,236,150,0)");
      ctx.fillStyle = gr; ctx.fillRect(x - 70, y - 76, 140, 140);
      ctx.globalCompositeOperation = "source-over";
      ctx.fillStyle = "rgba(255,244,190,0.95)"; ctx.beginPath(); ctx.ellipse(x, y - 8, 7, 9, 0, 0, 6.2832); ctx.fill();
      ctx.fillStyle = "#8a8f98"; ctx.fillRect(x - 4, y, 8, 6);
    } else if (pr.kind.startsWith("pieza_")) {
      if (done) { ctx.restore(); return; }
      const k = 0.6 + 0.4 * Math.sin(t * 2.2 + x * 0.05), kind = pr.kind.slice(6);
      ctx.globalCompositeOperation = "lighter";
      const gr = ctx.createRadialGradient(x, y - 6, 2, x, y - 6, 62);
      gr.addColorStop(0, `rgba(255,205,110,${0.5 * k})`); gr.addColorStop(1, "rgba(255,205,110,0)");
      ctx.fillStyle = gr; ctx.fillRect(x - 62, y - 68, 124, 124);
      ctx.globalCompositeOperation = "source-over";
      ctx.fillStyle = "#c9a24a"; ctx.strokeStyle = "#8a6a22"; ctx.lineWidth = 1.5;
      if (kind === "llave") { ctx.beginPath(); ctx.arc(x - 6, y - 8, 5, 0, 6.2832); ctx.stroke(); ctx.fillRect(x - 2, y - 10, 14, 3); ctx.fillRect(x + 8, y - 10, 3, 8); ctx.fillRect(x + 3, y - 10, 3, 6); }
      else if (kind === "peine") { ctx.fillRect(x - 11, y - 8, 22, 4); for (let i = 0; i < 7; i++) ctx.fillRect(x - 10 + i * 3.3, y - 4, 1.6, 9 - (i % 3)); }
      else if (kind === "cilindro") { ctx.fillRect(x - 9, y - 12, 18, 14); ctx.fillStyle = "#7d5f1c"; for (let i = 0; i < 6; i++) ctx.fillRect(x - 8 + i * 3, y - 10 + (i * 5) % 9, 1.6, 1.6); }
      else if (kind === "tapa") { ctx.fillStyle = "#7a5230"; ctx.fillRect(x - 13, y - 10, 26, 12); ctx.fillStyle = "#c9a24a"; ctx.fillRect(x - 3, y - 7, 6, 6); }
      else { ctx.beginPath(); ctx.arc(x, y - 14, 3.5, 0, 6.2832); ctx.fill(); ctx.beginPath(); ctx.moveTo(x - 8, y + 2); ctx.lineTo(x, y - 10); ctx.lineTo(x + 8, y + 2); ctx.closePath(); ctx.fill(); }
    } else if (pr.kind === "ruiz") {
      // Guardabosques Ruiz: abrigo verde, sombrero, linterna en la mano
      const sway = Math.sin(t * 1.3) * 0.6;
      ctx.fillStyle = "#2d3a2a"; ctx.fillRect(x - 8, y - 18 + sway, 16, 26);           // abrigo
      ctx.fillStyle = "#222b21"; ctx.fillRect(x - 7, y + 6, 6, 8); ctx.fillRect(x + 1, y + 6, 6, 8);   // botas
      ctx.fillStyle = "#c79a76"; ctx.beginPath(); ctx.arc(x, y - 24 + sway, 6, 0, 6.2832); ctx.fill();    // cara
      ctx.fillStyle = "#4a3b22"; ctx.fillRect(x - 10, y - 29 + sway, 20, 3); ctx.fillRect(x - 6, y - 36 + sway, 12, 8);   // sombrero
      ctx.fillStyle = "#d9c37a"; ctx.fillRect(x + 8, y - 8, 4, 5);                       // linterna
      ctx.globalCompositeOperation = "lighter";
      const gr = ctx.createRadialGradient(x + 10, y - 6, 2, x + 10, y - 6, 46);
      gr.addColorStop(0, "rgba(255,230,160,0.35)"); gr.addColorStop(1, "rgba(255,230,160,0)");
      ctx.fillStyle = gr; ctx.fillRect(x - 40, y - 52, 100, 100);
      ctx.globalCompositeOperation = "source-over";
    } else if (pr.kind === "gorra") {
      // La gorra de Daniel, colgada de una rama
      if (done) { ctx.restore(); return; }
      const k = 0.6 + 0.4 * Math.sin(t * 2 + x), sw = Math.sin(t * 1.4) * 2;
      ctx.globalCompositeOperation = "lighter";
      const gr = ctx.createRadialGradient(x, y - 18, 2, x, y - 18, 60);
      gr.addColorStop(0, `rgba(190,215,255,${0.4 * k})`); gr.addColorStop(1, "rgba(190,215,255,0)");
      ctx.fillStyle = gr; ctx.fillRect(x - 60, y - 78, 120, 120);
      ctx.globalCompositeOperation = "source-over";
      ctx.strokeStyle = "#3a2e22"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x - 14, y - 40); ctx.lineTo(x + 14, y - 40); ctx.stroke();
      ctx.fillStyle = "#3d5a8a"; ctx.beginPath(); ctx.ellipse(x + sw * 0.4, y - 30, 9, 7, 0, Math.PI, 0); ctx.fill();
      ctx.fillStyle = "#2c4268"; ctx.fillRect(x - 11 + sw * 0.4, y - 30, 14, 3);
    } else if (pr.kind === "consuelo") {
      // Algo de Tommy: brilla suave, azul claro (distinto de las piezas doradas)
      if (done) { ctx.restore(); return; }
      const k = 0.6 + 0.4 * Math.sin(t * 2.6 + x * 0.04), v = pr.variant;
      ctx.globalCompositeOperation = "lighter";
      const gr = ctx.createRadialGradient(x, y - 6, 2, x, y - 6, 52);
      gr.addColorStop(0, `rgba(170,215,255,${0.45 * k})`); gr.addColorStop(1, "rgba(170,215,255,0)");
      ctx.fillStyle = gr; ctx.fillRect(x - 52, y - 58, 104, 104);
      ctx.globalCompositeOperation = "source-over";
      if (v === "dulce") { ctx.fillStyle = "#e0486a"; ctx.beginPath(); ctx.ellipse(x, y - 6, 7, 5, 0, 0, 6.2832); ctx.fill(); ctx.fillStyle = "#f0d0d8"; ctx.fillRect(x - 12, y - 8, 5, 4); ctx.fillRect(x + 7, y - 8, 5, 4); }
      else if (v === "dibujo") { ctx.fillStyle = "#e8e2cf"; ctx.fillRect(x - 9, y - 14, 18, 14); ctx.strokeStyle = "#d05a3a"; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(x - 6, y - 4); ctx.lineTo(x - 1, y - 11); ctx.lineTo(x + 4, y - 5); ctx.lineTo(x + 7, y - 9); ctx.stroke(); }
      else if (v === "foto") { ctx.fillStyle = "#d9d4c4"; ctx.fillRect(x - 9, y - 14, 18, 14); ctx.fillStyle = "#6a7a8a"; ctx.fillRect(x - 7, y - 12, 14, 8); ctx.fillStyle = "#2a2a2a"; ctx.fillRect(x - 3, y - 10, 2, 4); ctx.fillRect(x + 1, y - 10, 2, 4); }
      else { ctx.strokeStyle = "#c9c9d6"; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(x, y - 12, 4, 0, 6.2832); ctx.stroke(); ctx.fillStyle = "#c9c9d6"; ctx.fillRect(x - 1, y - 8, 2, 8); ctx.fillStyle = "#4a8ad0"; ctx.fillRect(x - 5, y - 2, 10, 5); }
    } else if (pr.kind === "rastro") {
      // Tu linterna tirada donde moriste, con un brillo rojo que late
      if (done) { ctx.restore(); return; }
      const k = 0.5 + 0.5 * Math.sin(t * 3);
      ctx.globalCompositeOperation = "lighter";
      const gr = ctx.createRadialGradient(x, y, 2, x, y, 48);
      gr.addColorStop(0, `rgba(255,70,60,${0.35 * k})`); gr.addColorStop(1, "rgba(255,70,60,0)");
      ctx.fillStyle = gr; ctx.fillRect(x - 48, y - 48, 96, 96);
      ctx.globalCompositeOperation = "source-over";
      ctx.save(); ctx.translate(x, y); ctx.rotate(-0.5);
      ctx.fillStyle = "#4a4f58"; ctx.fillRect(-12, -3, 18, 6); ctx.fillStyle = "#e8d878"; ctx.fillRect(6, -4, 6, 8);
      ctx.restore();
    } else if (pr.kind === "farola") {
      // Farol apagado (con un aro tenue que invita a tocarlo) o encendido, con luz calida
      const k = 0.6 + 0.4 * Math.sin(t * 5 + x);
      ctx.fillStyle = "#2a2d33"; ctx.fillRect(x - 2, y - T0 * 1.2, 4, T0 * 1.2); ctx.fillRect(x - 7, y + 6, 14, 5);
      ctx.fillStyle = "#383b42"; ctx.fillRect(x - 8, y - T0 * 1.32, 16, 10);
      if (done) {
        ctx.globalCompositeOperation = "lighter";
        const gr = ctx.createRadialGradient(x, y - T0 * 1.25, 4, x, y - T0 * 1.25, 150);
        gr.addColorStop(0, `rgba(255,214,140,${0.42 * k})`); gr.addColorStop(1, "rgba(255,214,140,0)");
        ctx.fillStyle = gr; ctx.fillRect(x - 150, y - T0 * 1.25 - 150, 300, 300);
        ctx.globalCompositeOperation = "source-over";
        ctx.fillStyle = "#ffe0a0"; ctx.fillRect(x - 5, y - T0 * 1.28, 10, 6);
      } else {
        ctx.strokeStyle = `rgba(190,215,255,${0.25 + 0.2 * k})`; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.ellipse(x, y + 10, 22, 8, 0, 0, 6.2832); ctx.stroke();
        ctx.fillStyle = "#4a4e58"; ctx.fillRect(x - 5, y - T0 * 1.28, 10, 6);
      }
    } else if (pr.kind === "llave_reja") {
      if (done) { ctx.restore(); return; }
      const k = 0.6 + 0.4 * Math.sin(t * 3 + x);
      ctx.globalCompositeOperation = "lighter";
      const gr = ctx.createRadialGradient(x, y - 4, 2, x, y - 4, 44);
      gr.addColorStop(0, `rgba(255,220,130,${0.5 * k})`); gr.addColorStop(1, "rgba(255,220,130,0)");
      ctx.fillStyle = gr; ctx.fillRect(x - 44, y - 48, 88, 88);
      ctx.globalCompositeOperation = "source-over";
      ctx.strokeStyle = "#c9a24a"; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(x - 6, y - 6, 5, 0, 6.2832); ctx.stroke();
      ctx.fillStyle = "#c9a24a"; ctx.fillRect(x - 2, y - 7, 14, 3); ctx.fillRect(x + 7, y - 7, 3, 8); ctx.fillRect(x + 2, y - 7, 3, 5);
    } else if (pr.kind === "caja") {
      ctx.fillStyle = "#3b3f45"; ctx.fillRect(x - 5, y - 4, 10, 22);
      ctx.fillStyle = "#5d636b"; ctx.fillRect(x - 17, y - 34, 34, 34);
      ctx.fillStyle = "#4a5057"; ctx.fillRect(x - 14, y - 31, 28, 28);
      ctx.fillStyle = done ? "#58e07a" : (Math.sin(t * 5) > 0 ? "#e04a3a" : "#5a2018");
      ctx.beginPath(); ctx.arc(x + 9, y - 25, 3, 0, 6.2832); ctx.fill();
      if (done) {
        ctx.globalCompositeOperation = "lighter";
        const gr = ctx.createRadialGradient(x, y - 40, 4, x, y - 40, 120);
        gr.addColorStop(0, "rgba(255,240,190,0.35)"); gr.addColorStop(1, "rgba(255,240,190,0)");
        ctx.fillStyle = gr; ctx.fillRect(x - 120, y - 160, 240, 240);
      }
    } else if (pr.kind === "antena") {
      ctx.strokeStyle = "#2a2d33"; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(x - 20, y + 12); ctx.lineTo(x, y - 130); ctx.lineTo(x + 20, y + 12); ctx.stroke();
      ctx.lineWidth = 2;
      for (let k = 0; k < 6; k++) { const yy = y + 8 - k * 22, w = 19 - k * 3; ctx.beginPath(); ctx.moveTo(x - w, yy); ctx.lineTo(x + w, yy - 11); ctx.moveTo(x + w, yy); ctx.lineTo(x - w, yy - 11); ctx.stroke(); }
      const on = done || Math.sin(t * 3.4) > 0;
      ctx.globalCompositeOperation = "lighter";
      if (on) {
        const gr = ctx.createRadialGradient(x, y - 132, 2, x, y - 132, done ? 70 : 46);
        gr.addColorStop(0, "rgba(255,40,30,0.8)"); gr.addColorStop(1, "rgba(255,40,30,0)");
        ctx.fillStyle = gr; ctx.fillRect(x - 70, y - 202, 140, 140);
      }
      if (done) {
        const ph = (t * 0.8) % 1;
        ctx.strokeStyle = `rgba(255,70,50,${0.5 * (1 - ph)})`; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.arc(x, y - 132, 12 + ph * 80, 0, 6.2832); ctx.stroke();
      }
    } else if (pr.kind === "piedra" || pr.kind === "piedra_tommy") {
      const big = pr.kind === "piedra_tommy", w = big ? 24 : 19, h = big ? 64 : 52;
      if (done) {
        ctx.fillStyle = "#4f535b"; ctx.fillRect(x - 17, y + 2, 12, 9); ctx.fillRect(x + 4, y + 5, 14, 7); ctx.fillRect(x - 6, y + 9, 8, 5);
      } else {
        ctx.fillStyle = "#6a6e77";
        ctx.beginPath(); ctx.moveTo(x - w, y + 12); ctx.lineTo(x - w, y - h + 14); ctx.quadraticCurveTo(x, y - h - 8, x + w, y - h + 14); ctx.lineTo(x + w, y + 12); ctx.closePath(); ctx.fill();
        ctx.fillStyle = "#555962"; ctx.fillRect(x + w * 0.35, y - h + 18, w * 0.65, h - 6);
        ctx.strokeStyle = "rgba(0,0,0,0.4)"; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(x - 4, y - h + 8); ctx.lineTo(x + 2, y - h * 0.4); ctx.lineTo(x - 5, y - 8); ctx.stroke();
        const k = 0.55 + 0.45 * Math.sin(t * 2 + x * 0.1);
        ctx.globalCompositeOperation = "lighter";
        ctx.strokeStyle = big ? `rgba(255,205,110,${0.9 * k})` : `rgba(150,205,255,${0.7 * k})`; ctx.lineWidth = 2;
        for (let l = 0; l < 3; l++) { ctx.beginPath(); ctx.moveTo(x - w * 0.6, y - h * 0.55 + l * 11); ctx.lineTo(x + w * 0.35 - l * 3, y - h * 0.55 + l * 11); ctx.stroke(); }
        if (big) {
          ctx.globalCompositeOperation = "source-over";
          ctx.fillStyle = "#c0392b"; ctx.beginPath(); ctx.moveTo(x - 14, y - h + 14); ctx.quadraticCurveTo(x, y - h + 4, x + 14, y - h + 14); ctx.lineTo(x + 20, y - h + 20); ctx.lineTo(x - 14, y - h + 20); ctx.closePath(); ctx.fill();
          ctx.globalCompositeOperation = "lighter";
          const gr = ctx.createRadialGradient(x, y - 20, 4, x, y - 20, 90);
          gr.addColorStop(0, `rgba(255,190,90,${0.3 * k})`); gr.addColorStop(1, "rgba(255,190,90,0)");
          ctx.fillStyle = gr; ctx.fillRect(x - 90, y - 110, 180, 180);
        }
      }
    } else if (pr.kind === "brasero") {
      ctx.strokeStyle = "#1e1c1a"; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(x - 16, y + 14); ctx.lineTo(x - 6, y - 12); ctx.moveTo(x + 16, y + 14); ctx.lineTo(x + 6, y - 12); ctx.moveTo(x, y + 16); ctx.lineTo(x, y - 12); ctx.stroke();
      ctx.fillStyle = "#2a2724"; ctx.beginPath(); ctx.ellipse(x, y - 14, 17, 7, 0, 0, 6.2832); ctx.fill();
      ctx.fillStyle = "#0c0b0a"; ctx.beginPath(); ctx.ellipse(x, y - 15, 13, 4.5, 0, 0, 6.2832); ctx.fill();
      if (pr.lit) {
        this.flame(ctx, x, y - 15, 62, x);
        this.flame(ctx, x + 6, y - 15, 38, x + 2);
      } else {
        ctx.globalCompositeOperation = "lighter";
        ctx.fillStyle = `rgba(255,70,30,${0.4 + 0.3 * Math.sin(t * 3 + x)})`; ctx.fillRect(x - 6, y - 17, 3, 2); ctx.fillRect(x + 3, y - 16, 3, 2);
      }
    }
    ctx.restore();
  },

  // ---- Interaccion: mantener E cerca de la tarea ----
  interact(g, dt, need) {
    const p = g.player;
    let target = null;
    for (const pr of TDLevel.props) {
      const cfg = this.TASKS[pr.kind];
      if (!cfg || pr.done || pr.hidden) continue;
      if (Math.hypot(p.x - pr.x, p.y - pr.y) < 50) { target = pr; break; }
    }
    for (const pr of TDLevel.props) if (pr !== target && pr.prog) pr.prog = 0;
    if (!target) return;
    const cfg = this.TASKS[target.kind];
    const block = need ? need(g, target) : null;
    if (block) { g._notify(block); target.prog = 0; return; }
    if (!Input.isDown("interact")) { target.prog = 0; g._notify(`Manten E: ${cfg.label.toLowerCase()}`); return; }
    target.prog = (target.prog || 0) + dt;
    if (cfg.noisy && !g.dormant) g.channelPoint = { x: target.x, y: target.y };
    g._notify(`${cfg.label}... ${Math.min(100, Math.round(target.prog / cfg.hold * 100))}%`);
    if (target.prog >= cfg.hold) {
      target.done = true; target.prog = 0;
      this.restore(target);
      if (cfg.piece) TDPieces.take(g, target);
      else if (cfg.sanity) TDSanity.add(g, cfg.sanity, target.name || "Algo de Tommy");
      else if (cfg.marker) TDMemory.onMarker(g, target);
      else Story.onProp(g, target);
    }
  },
};

// ---- Escenarios: baldosas de la estacion, arboles muertos o carbonizados, anillos del claro, grietas de lava ----
Object.assign(TDWorld, {
  themeTile(ctx, th, ch, x, y, c, r) {
    const T = TDLevel.TILE, yard = ch === "_" || ch === "," || ch === "T" || ch === "S" || ch === "X" || ch === "V";
    const col = yard ? th.yard : th.floor;
    ctx.fillStyle = col[(r + c) % 2]; ctx.fillRect(x, y, T, T);
    const h = ((c * 73856093) ^ (r * 19349663)) >>> 0;
    if (yard) {
      if (h % 7 === 0) { ctx.strokeStyle = "rgba(0,0,0,0.35)"; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(x + (h % 40), y); ctx.lineTo(x + ((h >> 3) % 48), y + T); ctx.stroke(); }
      if (h % 11 === 0) { ctx.fillStyle = "rgba(0,0,0,0.18)"; ctx.fillRect(x + 6, y + 6, T - 14, T - 18); }
      if (r >= 29 && r <= 33 && c >= 18 && c <= 38 && c % 3 === 0) { ctx.fillStyle = "rgba(220,220,200,0.35)"; ctx.fillRect(x + T - 3, y, 3, T); }
    } else {
      ctx.strokeStyle = "rgba(0,0,0,0.3)"; ctx.lineWidth = 1; ctx.strokeRect(x + 0.5, y + 0.5, T - 1, T - 1);
      if (h % 9 === 0) { ctx.fillStyle = "rgba(0,0,0,0.12)"; ctx.fillRect(x + 4, y + 4, T - 8, T - 8); }
    }
  },

  customTree(ctx, c, r) {
    const st = TDLevel.def && TDLevel.def.treeStyle; if (!st) return false;
    if (st === "parque" || st === "campamento" || st === "dia") return this._styleTree(ctx, c, r, st);
    const T = TDLevel.TILE, x = c * T + T / 2, base = r * T + T * 0.95, h = ((c * 73856093) ^ (r * 19349663)) >>> 0;
    ctx.fillStyle = "rgba(0,0,0,0.38)"; ctx.beginPath(); ctx.ellipse(x, base, T * 0.4, T * 0.14, 0, 0, 6.2832); ctx.fill();
    const dead = st === "muerto";
    const trunk = dead ? "#55524c" : "#0c0909", branch = dead ? "#45423d" : "#100c0b";
    ctx.fillStyle = trunk;
    ctx.beginPath(); ctx.moveTo(x - 7, base); ctx.lineTo(x - 3, base - T * 1.15); ctx.lineTo(x + 3, base - T * 1.15); ctx.lineTo(x + 7, base); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = branch; ctx.lineCap = "round";
    for (let k = 0; k < 5; k++) {
      const a = -Math.PI / 2 + (((h >> (k * 3)) & 7) - 3.5) * 0.28, y0 = base - T * (0.45 + k * 0.14), len = T * (0.5 - k * 0.04), sx = k % 2 ? 1 : -1;
      ctx.lineWidth = 3.2 - k * 0.4;
      ctx.beginPath(); ctx.moveTo(x, y0); ctx.lineTo(x + sx * Math.cos(a + 1.2) * len * 0.8 + Math.sin(a) * 4, y0 - len * 0.7);
      ctx.lineTo(x + sx * len * 0.95, y0 - len * 0.95); ctx.stroke();
    }
    if (!dead) {   // brasas en los bordes del tronco carbonizado
      ctx.save(); ctx.globalCompositeOperation = "lighter";
      const k = 0.5 + 0.5 * Math.sin(this.t * 6 + h);
      ctx.strokeStyle = `rgba(255,70,20,${0.35 + 0.35 * k})`; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(x - 3, base - 4); ctx.lineTo(x - 2, base - T * 0.5); ctx.lineTo(x - 3, base - T * 1.0); ctx.stroke();
      ctx.restore();
    }
    this.afterTree(ctx, c, r);
    return true;
  },

  // Noche 1 (parque con rio): arboles de hoja ancha. Noche 2 (campamento): pinos altos y flacos.
  _styleTree(ctx, c, r, st) {
    const T = TDLevel.TILE, x = c * T + T / 2, base = r * T + T * 0.95, h = ((c * 73856093) ^ (r * 19349663)) >>> 0;
    ctx.fillStyle = "rgba(0,0,0,0.38)"; ctx.beginPath(); ctx.ellipse(x, base, T * 0.42, T * 0.15, 0, 0, 6.2832); ctx.fill();
    if (st === "parque" || st === "dia") {
      ctx.fillStyle = "#4a3a2c"; ctx.fillRect(x - 5, base - T * 0.7, 10, T * 0.7);
      ctx.fillStyle = "#37291f"; ctx.fillRect(x + 1, base - T * 0.65, 3, T * 0.65);
      const hue = h % 3, cols = st === "dia" ? [["#3f7a3a", "#4f9446", "#66ad56"], ["#46803a", "#58984a", "#70b05c"], ["#3a6e34", "#4a8641", "#5f9f50"]][hue] : [["#1f3320", "#2a4a2c", "#3a5c36"], ["#2d3a1c", "#3d4d24", "#506030"], ["#3a2c1a", "#4d3a20", "#664a28"]][hue];
      ctx.fillStyle = cols[0]; ctx.beginPath(); ctx.arc(x, base - T * 1.0, T * 0.62, 0, 6.2832); ctx.fill();
      ctx.fillStyle = cols[1]; ctx.beginPath(); ctx.arc(x - T * 0.2, base - T * 1.15, T * 0.46, 0, 6.2832); ctx.fill();
      ctx.fillStyle = cols[2]; ctx.beginPath(); ctx.arc(x - T * 0.28, base - T * 1.28, T * 0.24, 0, 6.2832); ctx.fill();
    } else {
      ctx.fillStyle = "#2c2118"; ctx.fillRect(x - 3, base - T * 0.4, 6, T * 0.4);
      const cols = ["#0d1f1b", "#13291f", "#1a3626"];
      for (let k = 0; k < 4; k++) {
        const w = T * (0.62 - k * 0.12), y0 = base - T * (0.3 + k * 0.38);
        ctx.fillStyle = cols[k % 3];
        ctx.beginPath(); ctx.moveTo(x - w, y0); ctx.lineTo(x, y0 - T * 0.62); ctx.lineTo(x + w, y0); ctx.closePath(); ctx.fill();
      }
      ctx.fillStyle = "rgba(160,190,230,0.10)";   // nieve de luna en la punta
      ctx.beginPath(); ctx.moveTo(x - 4, base - T * 1.95); ctx.lineTo(x, base - T * 2.15); ctx.lineTo(x + 4, base - T * 1.95); ctx.closePath(); ctx.fill();
    }
    this.afterTree(ctx, c, r);
    return true;
  },

  // En lugar de piedras: farolas, bancas y mesas (parque) o tiendas, lenos y hachas (campamento). Siguen siendo paredes.
  customRock(ctx, c, r) {
    const st = TDLevel.def && TDLevel.def.treeStyle; if (st !== "parque" && st !== "campamento") return false;
    const T = TDLevel.TILE, x = c * T + T / 2, base = r * T + T * 0.88, h = ((c * 73856093) ^ (r * 19349663)) >>> 0, v = h % 4;
    ctx.fillStyle = "rgba(0,0,0,0.35)"; ctx.beginPath(); ctx.ellipse(x, base, T * 0.45, T * 0.14, 0, 0, 6.2832); ctx.fill();
    if (st === "parque") {
      if (v === 0 || v === 3) {                                   // farola (algunas rotas)
        ctx.fillStyle = "#2a2d33"; ctx.fillRect(x - 2, base - T * 1.35, 4, T * 1.35); ctx.fillRect(x - 7, base - T * 0.1, 14, 5);
        ctx.fillStyle = "#383b42"; ctx.fillRect(x - 8, base - T * 1.5, 16, 10);
        if (v === 0) {
          const k = 0.7 + 0.3 * Math.sin(this.t * 3 + h) * (h % 2 ? Math.random() * 0.6 + 0.4 : 1);
          ctx.save(); ctx.globalCompositeOperation = "lighter";
          const gr = ctx.createRadialGradient(x, base - T * 1.4, 2, x, base - T * 1.4, 90);
          gr.addColorStop(0, `rgba(255,214,140,${0.32 * k})`); gr.addColorStop(1, "rgba(255,214,140,0)");
          ctx.fillStyle = gr; ctx.fillRect(x - 90, base - T * 1.4 - 90, 180, 180); ctx.restore();
          ctx.fillStyle = "#ffe0a0"; ctx.fillRect(x - 5, base - T * 1.46, 10, 5);
        }
      } else if (v === 1) {                                       // banca
        ctx.fillStyle = "#3a2a1e"; ctx.fillRect(x - T * 0.42, base - T * 0.58, T * 0.84, T * 0.1);
        ctx.fillStyle = "#4a3524"; ctx.fillRect(x - T * 0.42, base - T * 0.34, T * 0.84, T * 0.1);
        ctx.fillStyle = "#26262a"; ctx.fillRect(x - T * 0.38, base - T * 0.24, 4, T * 0.24); ctx.fillRect(x + T * 0.38 - 4, base - T * 0.24, 4, T * 0.24);
      } else {                                                    // mesa de picnic
        ctx.fillStyle = "#503a26"; ctx.fillRect(x - T * 0.46, base - T * 0.42, T * 0.92, T * 0.14);
        ctx.fillStyle = "#3a2a1c"; ctx.fillRect(x - T * 0.46, base - T * 0.28, T * 0.92, T * 0.05);
        ctx.fillStyle = "#2c2118"; ctx.fillRect(x - T * 0.36, base - T * 0.24, 5, T * 0.24); ctx.fillRect(x + T * 0.36 - 5, base - T * 0.24, 5, T * 0.24);
      }
    } else {
      if (v === 0 || v === 3) {                                   // tienda de campana
        ctx.fillStyle = "#364b5e"; ctx.beginPath(); ctx.moveTo(x - T * 0.52, base); ctx.lineTo(x, base - T * 0.95); ctx.lineTo(x + T * 0.52, base); ctx.closePath(); ctx.fill();
        ctx.fillStyle = "#2a3c4c"; ctx.beginPath(); ctx.moveTo(x, base - T * 0.95); ctx.lineTo(x + T * 0.52, base); ctx.lineTo(x + T * 0.1, base); ctx.closePath(); ctx.fill();
        ctx.fillStyle = "#07090d"; ctx.beginPath(); ctx.moveTo(x - T * 0.12, base); ctx.lineTo(x, base - T * 0.5); ctx.lineTo(x + T * 0.1, base); ctx.closePath(); ctx.fill();
        ctx.strokeStyle = "rgba(200,210,220,0.35)"; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(x - T * 0.5, base); ctx.lineTo(x - T * 0.7, base + 4); ctx.moveTo(x + T * 0.5, base); ctx.lineTo(x + T * 0.7, base + 4); ctx.stroke();
      } else if (v === 1) {                                       // pila de lenos
        for (let k = 0; k < 3; k++) { ctx.fillStyle = k % 2 ? "#4a3624" : "#573f2a"; ctx.fillRect(x - T * 0.42 + (k % 2) * 4, base - T * (0.14 + k * 0.14), T * 0.78, T * 0.12); }
        ctx.fillStyle = "#2c2118"; for (let k = 0; k < 3; k++) { ctx.beginPath(); ctx.arc(x + T * 0.36, base - T * (0.08 + k * 0.14), 4, 0, 6.2832); ctx.fill(); }
      } else {                                                    // tronco con hacha clavada
        ctx.fillStyle = "#5a4330"; ctx.fillRect(x - T * 0.24, base - T * 0.42, T * 0.48, T * 0.42);
        ctx.fillStyle = "#7a5c40"; ctx.beginPath(); ctx.ellipse(x, base - T * 0.42, T * 0.24, T * 0.09, 0, 0, 6.2832); ctx.fill();
        ctx.strokeStyle = "#3a2a1c"; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(x + 4, base - T * 0.5); ctx.lineTo(x + T * 0.26, base - T * 0.95); ctx.stroke();
        ctx.fillStyle = "#8a9099"; ctx.fillRect(x - 2, base - T * 0.55, 10, 7);
      }
    }
    return true;
  },

  // Dibujo sobre el suelo: anillos de tiza del claro y grietas (de lava en el corazon)
  groundDeco(ctx, g) {
    const d = TDLevel.def; if (!d || !(d.rings || d.terrain) || TDLevel.room) return;
    if (this._crN !== TDLevel.current) {
      this._crN = TDLevel.current; this.cracks = []; this.pathTiles = null;
      const T = TDLevel.TILE, tuft = d.terrain && d.terrain.tuft;
      for (let k = 0; k < (tuft ? 520 : 170); k++) {
        const c = 2 + Math.floor(Math.random() * (TDLevel.cols - 4)), r = 2 + Math.floor(Math.random() * (TDLevel.rows - 4));
        if (TDLevel.grid[r][c] !== 0) continue;
        let x = c * T + Math.random() * T, y = r * T + Math.random() * T; const pts = [[x, y]];
        if (tuft) { pts.push([x + (Math.random() - 0.5) * 5, y - 5 - Math.random() * 6]); this.cracks.push(pts); continue; }
        for (let s = 0; s < 5; s++) { x += (Math.random() - 0.5) * 46; y += (Math.random() - 0.3) * 40; pts.push([x, y]); }
        this.cracks.push(pts);
      }
      // Camino: de tierra o grava, del inicio hacia la parada principal y a la salida
      if (d.pathStyle) {
        const s0 = TDLevel.tileAtPx(TDLevel.start.x, TDLevel.start.y), e0 = TDLevel.exit.tile;
        const mid = TDLevel.props.find((q) => q.kind === (d.pathStyle === "grava" ? "baliza" : "fogata"));
        const stops = [s0, ...(mid ? [mid.tile] : []), e0], tiles = [];
        for (let k = 0; k + 1 < stops.length; k++) {
          const seg = TDLevel.findPath(stops[k].c, stops[k].r, stops[k + 1].c, stops[k + 1].r);
          if (seg) for (const p of seg) tiles.push(TDLevel.tileAtPx(p.x, p.y));
        }
        this.pathTiles = tiles;
      }
    }
    const V = { x0: g.camX - 60, x1: g.camX + g.W + 60, y0: g.camY - 60, y1: g.camY + g.H + 60 };
    if (this.pathTiles) {
      const T = TDLevel.TILE, grava = d.pathStyle === "grava";
      ctx.save();
      for (const t of this.pathTiles) {
        const x = t.c * T, y = t.r * T; if (x < V.x0 || x > V.x1 || y < V.y0 || y > V.y1) continue;
        if (TDLevel.bridge && TDLevel.bridge.has(t.r + "," + t.c)) continue;
        const hh = ((t.c * 73856093) ^ (t.r * 19349663)) >>> 0;
        ctx.fillStyle = grava ? "rgba(120,112,98,0.30)" : "rgba(96,74,46,0.40)";
        ctx.beginPath(); ctx.roundRect ? ctx.roundRect(x - 1, y - 1, T + 2, T + 2, 14) : ctx.rect(x, y, T, T); ctx.fill();
        ctx.fillStyle = grava ? "rgba(200,194,180,0.22)" : "rgba(40,28,16,0.35)";
        for (let k = 0; k < 4; k++) ctx.fillRect(x + ((hh >> (k * 4)) % (T - 6)) + 2, y + ((hh >> (k * 3 + 2)) % (T - 6)) + 2, 3, 2);
      }
      ctx.restore();
    }
    if (d.pathStyle === "tierra") {   // circulo de piedras alrededor de la fogata
      const fg = TDLevel.props.find((q) => q.kind === "fogata");
      if (fg) {
        ctx.save(); ctx.fillStyle = "rgba(0,0,0,0.25)"; ctx.beginPath(); ctx.arc(fg.x, fg.y + 6, 62, 0, 6.2832); ctx.fill();
        ctx.fillStyle = "#4a4a50";
        for (let k = 0; k < 14; k++) { const a = k / 14 * 6.2832; ctx.beginPath(); ctx.ellipse(fg.x + Math.cos(a) * 52, fg.y + 8 + Math.sin(a) * 40, 7, 5, 0, 0, 6.2832); ctx.fill(); }
        ctx.restore();
      }
    }
    if (d.rings) {
      const cen = TDLevel.props.find((q) => q.kind === "piedra_tommy") || { x: TDLevel.worldW / 2, y: TDLevel.worldH / 2 };
      ctx.save(); ctx.strokeStyle = "rgba(205,212,225,0.12)"; ctx.lineWidth = 3; ctx.setLineDash([16, 12]);
      for (const rad of [150, 300, 450, 600]) { ctx.beginPath(); ctx.arc(cen.x, cen.y, rad, 0, 6.2832); ctx.stroke(); }
      ctx.setLineDash([]); ctx.restore();
    }
    ctx.save(); ctx.lineWidth = 2; ctx.lineJoin = "round";
    const ph = (this.t % 1.15) / 1.15, pulse = d.lava ? 0.4 + 0.5 * Math.exp(-ph * 5) : 0;
    for (const pts of this.cracks) {
      if (pts[0][0] < V.x0 || pts[0][0] > V.x1 || pts[0][1] < V.y0 || pts[0][1] > V.y1) continue;
      ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
      ctx.strokeStyle = d.terrain.crack; ctx.stroke();
      if (d.lava) {
        ctx.globalCompositeOperation = "lighter"; ctx.strokeStyle = `rgba(255,${70 + 40 * pulse},20,${0.28 + 0.4 * pulse})`; ctx.lineWidth = 1.6; ctx.stroke();
        ctx.globalCompositeOperation = "source-over"; ctx.lineWidth = 2;
      }
    }
    ctx.restore();
  },
});
// Al parar el ambiente de la noche, tambien para la lluvia
const _stopAmb = Sound.stopAmbience;
Sound.stopAmbience = function () { _stopAmb.apply(this, arguments); TDWorld.stop(); };





