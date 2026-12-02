// Criaturas con reglas propias (no son el Esbelto):
//  La Llorona (Noches 2 y 3): su llanto se acerca. No la alumbres, no corras: quedate quieto y sin luz.
//  Jeff the Killer (Noche 4): sale tras romper ciertas piedras, rie y corre hacia ti. La luz lo frena un instante.
// Sus sonidos suben el miedo (estatica) y, si fallas, te cuestan pila, luz y aire.

Object.assign(Sound, {
  // Efecto de voz sin cortar a Alex ni al guion
  playFx(key, pan = 0, vol = 0.7) {
    if (!this.started || !this.voices[key]) return 0;
    const c = this.ctx, s = c.createBufferSource(); s.buffer = this.voices[key];
    const g = c.createGain(); g.gain.value = vol;
    s.connect(g); this._pan(pan, g); s.start();
    return s.buffer.duration;
  },
  // Lamento sintetico que acompana a La Llorona entre un grito y otro
  wail(pan = 0, vol = 0.4) {
    if (!this.started) return;
    const c = this.ctx, t = c.currentTime, dur = 2.6;
    const o = c.createOscillator(); o.type = "triangle";
    o.frequency.setValueAtTime(520, t); o.frequency.exponentialRampToValueAtTime(300, t + dur);
    const lfo = c.createOscillator(); lfo.frequency.value = 6.2;
    const lg = c.createGain(); lg.gain.value = 14; lfo.connect(lg); lg.connect(o.frequency);
    const bp = c.createBiquadFilter(); bp.type = "bandpass"; bp.frequency.value = 1000; bp.Q.value = 3;
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol * 0.18, t + 0.5); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(bp); bp.connect(g); this._pan(pan, g);
    o.start(t); lfo.start(t); o.stop(t + dur + 0.1); lfo.stop(t + dur + 0.1);
  },
});

const _angTo = (p, x, y) => {
  const dx = x - p.x, dy = y - p.y, d = Math.hypot(dx, dy) || 1;
  return Math.acos(Math.max(-1, Math.min(1, (p.fx * dx + p.fy * dy) / d)));
};

// ---------------------------------------------------------------- La Llorona
class TDLlorona {
  constructor() { this.state = "gone"; this.x = 0; this.y = 0; this.vis = 0; this.still = 0; this.rush = 0; this.wailT = 0; this.hintShown = false; this.t = 0; this.next = 0; }

  spawn(g) {
    const p = g.player;
    for (let k = 0; k < 10; k++) {
      const a = Math.random() * Math.PI * 2, T = TDLevel.TILE;
      const sp = TDLevel._snapOpen(Math.round((p.x + Math.cos(a) * 640) / T), Math.round((p.y + Math.sin(a) * 640) / T));
      const x = sp.c * T + T / 2, y = sp.r * T + T / 2;
      if (Math.hypot(x - p.x, y - p.y) > 420) { this.x = x; this.y = y; break; }
    }
    this.state = "drift"; this.vis = 0; this.still = 0; this.rush = 0; this.wailT = 0.4; this.life = 0; this.blockT = 0;
    const d = Math.hypot(this.x - p.x, this.y - p.y);
    Sound.playFx("ll_1", Math.max(-1, Math.min(1, (this.x - p.x) / 500)), 0.5);
    TDBark.later("llorona", 7.5);
    if (!this.hintShown) { this.hintShown = true; g.hint("Su llanto se acerca. No la alumbres. Quedate quieto y sin luz.", 6); }
  }

  vanish(g, why) {
    this.state = "gone"; this.rush = 0;
    this.next = 40 + Math.random() * 40;
    if (why === "pasa") g.hint("Paso de largo...", 2.5);
  }

  update(g, dt) {
    const p = g.player;
    if (this.state === "gone") {
      if ((this.next -= dt) <= 0 && !TDLevel.room) this.spawn(g);
      return;
    }
    if (TDLevel.room) { this.vanish(g); return; }
    this.t += dt;
    const dx = p.x - this.x, dy = p.y - this.y, d = Math.hypot(dx, dy) || 1;
    const pan = Math.max(-1, Math.min(1, -dx / 420));
    // Zonas con luz encendida (fogata, caja): no puede acercarse
    let blocked = null;
    for (const pr of TDLevel.props) if (pr.lit && (pr.kind === "fogata" || pr.safe)) {
      const rad = (pr.safe || 150) + 40;
      if (Math.hypot(this.x - pr.x, this.y - pr.y) < rad) blocked = pr;
    }
    const noisy = p.moving && p.running && d < 300;
    const speed = this.rush > 0 ? 165 : (noisy ? 95 : 58);
    if (blocked) {
      const bx = this.x - blocked.x, by = this.y - blocked.y, bd = Math.hypot(bx, by) || 1;
      this.x += bx / bd * 70 * dt; this.y += by / bd * 70 * dt;
      if ((this.blockT = (this.blockT || 0) + dt) > 4) { this.blockT = 0; this.vanish(g); return; }
    } else {
      this.blockT = Math.max(0, (this.blockT || 0) - dt * 0.3);
      this.x += dx / d * speed * dt; this.y += dy / d * speed * dt;
    }
    if ((this.life = (this.life ?? 0) + dt) > 45) { this.life = 0; this.vanish(g); return; }
    if (this.rush > 0) this.rush -= dt;

    // Su llanto: mas fuerte mientras mas cerca
    if ((this.wailT -= dt) <= 0) {
      this.wailT = 3.2 + Math.random() * 1.6 - Math.min(1.5, (1 - d / 700) * 1.5);
      const vol = Math.max(0.2, 1 - d / 780);
      if (Math.random() < 0.4) Sound.playFx(Math.random() < 0.5 ? "ll_1" : "ll_2", pan, 0.35 + 0.5 * vol);
      else Sound.wail(pan, vol);
    }
    // Miedo: sube con la cercania
    if (d < 420) g.static = Math.min(100, g.static + (d < 260 ? 7 : 3) * dt);
    if (d < 260 && Math.random() < 1.4 * dt) g.flickerLight(0.15 + Math.random() * 0.25);

    // Alumbrarla la enfurece
    const lit = p.flashlight && !(g.lightFlicker > 0) && d < 330 && _angTo(p, this.x, this.y) < 0.55;
    this.vis += ((lit ? 1 : (d < 140 ? 0.75 : 0)) - this.vis) * Math.min(1, dt * (lit ? 9 : 2.5));
    if (lit && this.rush <= 0) {
      this.rush = 2.4; g.static = Math.min(100, g.static + 18); g.flickerLight(1.1);
      Sound.playFx("ll_3", pan, 0.75); Sound.glitchBurst(0.3);
    }
    // Quieto y sin luz (o escondido): pasa de largo
    if ((!p.flashlight && !p.moving) || p.hidden) this.still += dt; else this.still = Math.max(0, this.still - dt * 2);
    if (d < 340 && this.still > 3.2 && this.rush <= 0) { this.vanish(g, "pasa"); return; }
    // Si te alcanza
    if (d < 36) {
      g.static = Math.min(100, g.static + 45);
      p.battery = Math.max(0, p.battery - 25);
      p.stamina = Math.max(0, p.stamina - 40);
      g.flickerLight(2.4); Sound.playFx("ll_3", 0, 0.9); Sound.hit();
      g.hint("Te toco. La luz se debilito.", 3);
      this.vanish(g);
    }
  }

  draw(ctx) {
    if (this.state === "gone") return;
    const x = this.x, y = this.y + Math.sin(this.t * 2.1) * 3, a = Math.min(1, this.vis);
    // aliento frio: se siente aunque no se vea
    const gl = ctx.createRadialGradient(x, y - 20, 4, x, y - 20, 70);
    gl.addColorStop(0, `rgba(190,215,255,${0.10 + 0.16 * a})`); gl.addColorStop(1, "rgba(190,215,255,0)");
    ctx.fillStyle = gl; ctx.fillRect(x - 70, y - 90, 140, 140);
    if (a < 0.03) return;
    ctx.save(); ctx.globalAlpha = a * (Math.random() < 0.06 ? 0.4 : 1);
    // vestido blanco que se arrastra
    const sw = Math.sin(this.t * 3) * 3;
    ctx.fillStyle = "#e4e6ea";
    ctx.beginPath(); ctx.moveTo(x - 6, y - 40); ctx.lineTo(x + 6, y - 40); ctx.lineTo(x + 20 + sw, y + 6); ctx.quadraticCurveTo(x + 6, y + 11, x, y + 6); ctx.quadraticCurveTo(x - 8, y + 12, x - 20 + sw, y + 6); ctx.closePath(); ctx.fill();
    ctx.fillStyle = "rgba(0,0,0,0.12)"; ctx.fillRect(x - 3, y - 36, 6, 40);
    // brazos largos colgando
    ctx.strokeStyle = "#d7dadf"; ctx.lineWidth = 3; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(x - 6, y - 36); ctx.lineTo(x - 12 + sw, y - 10); ctx.moveTo(x + 6, y - 36); ctx.lineTo(x + 12 + sw, y - 10); ctx.stroke();
    // cabeza con el pelo negro cubriendo la cara
    ctx.fillStyle = "#050506"; ctx.beginPath(); ctx.ellipse(x, y - 46, 9, 11, 0, 0, 6.2832); ctx.fill();
    ctx.beginPath(); ctx.moveTo(x - 9, y - 46); ctx.lineTo(x - 11 + sw * 0.4, y - 14); ctx.lineTo(x - 4, y - 18); ctx.lineTo(x, y - 12); ctx.lineTo(x + 4, y - 18); ctx.lineTo(x + 11 + sw * 0.4, y - 14); ctx.lineTo(x + 9, y - 46); ctx.closePath(); ctx.fill();
    ctx.restore();
  }
}

// ---------------------------------------------------------------- Jeff the Killer
class TDJeff extends TDSlender {
  constructor(x, y) {
    super({ x, y, speed: 170, viewDist: 600, persistence: 1 });
    this.state = "laugh"; this.t = 1.7; this.life = 22; this.vis = 0; this.hits = 0; this.gone = false; this.tt = 0; this.laughT = 7;
  }
  blink() { return null; }
  update(dt, p, g) {
    this.tt += dt;
    if (this.stun > 0) this.stun -= dt;
    if (this.stunCd > 0) this.stunCd -= dt;
    const dx = p.x - this.x, dy = p.y - this.y, d = Math.hypot(dx, dy) || 1;
    const pan = Math.max(-1, Math.min(1, -dx / 420));
    this.fx = dx / d; this.fy = dy / d;
    if (this.state === "laugh") {
      this.vis = Math.min(1, this.vis + dt * 1.2);
      if ((this.t -= dt) <= 0) { this.state = "rush"; Sound.playFx("j_2", pan, 0.75); g.static = Math.min(100, g.static + 14); }
      return;
    }
    if (this.state === "leave") {
      this.vis -= dt * 1.5; if (this.vis <= 0) this.gone = true;
      return;
    }
    // Persecucion
    this.life -= dt;
    if (this.stun <= 0) this._navigate(p.x, p.y, this.speed, dt, 0.3);
    if ((this.laughT -= dt) <= 0) { this.laughT = 8; Sound.playFx("j_2", pan, 0.55); }
    if (d < 420) g.static = Math.min(100, g.static + (d < 220 ? 9 : 4) * dt);
    const los = TDLevel.lineOfSight(p.x, p.y, this.x, this.y);
    const lit = p.flashlight && !(g.lightFlicker > 0) && los && d < 330 && _angTo(p, this.x, this.y) < 0.55;
    // La luz lo frena un instante (y le gasta pila)
    if (lit && this.stunCd <= 0) {
      this.stun = 1.8; this.stunCd = 4.5; this.hits++;
      p.battery = Math.max(0, p.battery - 12);
      Sound.playFx("j_3", pan, 0.7); g.flickerLight(0.4);
      if (this.hits >= 3) this._leave(g, pan);
    }
    if (this.life <= 0) this._leave(g, pan);
    if (d < 26) this.caught = true;
  }
  _leave(g, pan) { this.state = "leave"; Sound.playFx("j_2", pan, 0.5); TDBark.later("jeffgone", 2.2); }
  draw(ctx) {
    if (this.vis < 0.03) return;
    const x = this.x, y = this.y, run = this.stun <= 0 && this.state === "rush";
    const bob = run ? Math.sin(this.tt * 20) * 2 : 0, sw = run ? Math.sin(this.tt * 20) * 5 : 0;
    ctx.save(); ctx.globalAlpha = Math.min(1, this.vis);
    ctx.fillStyle = "rgba(0,0,0,0.4)"; ctx.beginPath(); ctx.ellipse(x, y + 12, 13, 5, 0, 0, 6.2832); ctx.fill();
    ctx.fillStyle = "#171a24"; ctx.fillRect(x - 7, y - 2 + bob, 6, 14 + sw * 0.3); ctx.fillRect(x + 1, y - 2 + bob, 6, 14 - sw * 0.3);
    ctx.fillStyle = "#e1ded7"; ctx.beginPath(); ctx.roundRect(x - 10, y - 24 + bob, 20, 24, 4); ctx.fill();
    ctx.fillStyle = "rgba(0,0,0,0.12)"; ctx.fillRect(x - 10, y - 8 + bob, 20, 8);
    ctx.strokeStyle = "#d4d1ca"; ctx.lineWidth = 4; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(x - 10, y - 20 + bob); ctx.lineTo(x - 15, y - 6 + bob - sw * 0.4); ctx.moveTo(x + 10, y - 20 + bob); ctx.lineTo(x + 15, y - 6 + bob + sw * 0.4); ctx.stroke();
    // cabeza palida, pelo negro, ojos sin parpados y la sonrisa tallada
    ctx.fillStyle = "#eeeae2"; ctx.beginPath(); ctx.arc(x, y - 32 + bob, 9, 0, 6.2832); ctx.fill();
    ctx.fillStyle = "#08080a"; ctx.beginPath(); ctx.arc(x, y - 35 + bob, 9.6, Math.PI, 0); ctx.lineTo(x + 9.6, y - 31 + bob); ctx.lineTo(x - 9.6, y - 31 + bob); ctx.closePath(); ctx.fill();
    ctx.fillStyle = "#000"; ctx.beginPath(); ctx.arc(x - 3.6, y - 31 + bob, 3, 0, 6.2832); ctx.arc(x + 3.6, y - 31 + bob, 3, 0, 6.2832); ctx.fill();
    ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.arc(x - 3.6, y - 31 + bob, 1.3, 0, 6.2832); ctx.arc(x + 3.6, y - 31 + bob, 1.3, 0, 6.2832); ctx.fill();
    ctx.strokeStyle = "#b01212"; ctx.lineWidth = 1.7;
    ctx.beginPath(); ctx.moveTo(x - 8, y - 33 + bob); ctx.quadraticCurveTo(x, y - 20 + bob, x + 8, y - 33 + bob); ctx.stroke();
    ctx.strokeStyle = "#fff"; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(x - 5, y - 27 + bob); ctx.quadraticCurveTo(x, y - 23 + bob, x + 5, y - 27 + bob); ctx.stroke();
    ctx.restore();
  }
}

// ---------------------------------------------------------------- Administrador
const TDEntities = {
  llorona: null, jeffs: [], hintJeff: false,
  LL: { 2: 32, 3: 50 },        // noche -> segundos hasta su primera aparicion

  start(g, i) {
    this.jeffs = []; this.llorona = null;
    if (this.LL[i] != null) { this.llorona = new TDLlorona(); this.llorona.next = this.LL[i]; }
  },

  update(g, dt) {
    if (this.llorona) this.llorona.update(g, dt);
    for (const j of this.jeffs) {
      j.update(dt, g.player, g);
      if (j.caught) { g._lose(); return; }
    }
    this.jeffs = this.jeffs.filter((j) => !j.gone);
  },

  // Quien te mato (para elegir la escena de muerte)
  cause(g) {
    if (typeof TDSanity !== "undefined" && TDSanity.on && g.sanity <= 0 && !this.jeffs.some((j) => j.caught) && !g.slenders.some((s) => s.caught) && g.static < 100) return "cordura";
    if (this.jeffs.some((j) => j.caught)) return "jeff";
    const ll = this.llorona, p = g.player;
    if (ll && ll.state !== "gone" && Math.hypot(ll.x - p.x, ll.y - p.y) < 450 && !g.slenders.some((s) => s.caught)) return "llorona";
    return "esbelto";
  },

  spawnJeff(g) {
    const p = g.player, T = TDLevel.TILE;
    for (let k = 0; k < 12; k++) {
      const a = Math.atan2(-p.fy, -p.fx) + (Math.random() - 0.5) * 1.6 + (k > 6 ? Math.PI : 0);
      const sp = TDLevel._snapOpen(Math.round((p.x + Math.cos(a) * 560) / T), Math.round((p.y + Math.sin(a) * 560) / T));
      const x = sp.c * T + T / 2, y = sp.r * T + T / 2;
      if (Math.hypot(x - p.x, y - p.y) < 380) continue;
      this.jeffs.push(new TDJeff(x, y));
      Sound.glitchBurst(0.35); Sound.playFx("j_1", Math.max(-1, Math.min(1, (x - p.x) / 500)), 0.75);
      g.flickerLight(1.4); g.static = Math.min(100, g.static + 12);
      TDBark.later("jeff", 3);
      if (!this.hintJeff) { this.hintJeff = true; g.hint("¡Alumbralo! La luz lo frena un instante.", 5); }
      return true;
    }
    return false;
  },

  sprites(items, ctx) {
    if (this.llorona && this.llorona.state !== "gone") items.push({ y: this.llorona.y + 10, fn: () => this.llorona.draw(ctx) });
    for (const j of this.jeffs) items.push({ y: j.y + 12, fn: () => j.draw(ctx) });
  },
};

