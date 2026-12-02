// Modo historia: guion de cada capitulo (eventos, dialogos, sustos).
// El motor (game.js) llama a estos ganchos; aqui vive todo lo que "pasa".
const Story = {
  ch: 0,
  timers: [],
  flags: {},

  start(g, i) {
    this.ch = i;
    this.timers = [];
    this.flags = {};
    const s = this.chapters[i];
    if (s && s.start) s.start(g, this);
  },

  after(sec, fn) { this.timers.push({ t: sec, fn }); },

  update(g, dt) {
    for (const tm of this.timers) tm.t -= dt;
    const due = this.timers.filter((tm) => tm.t <= 0);
    this.timers = this.timers.filter((tm) => tm.t > 0);
    due.forEach((tm) => tm.fn());
    const s = this.chapters[this.ch];
    if (s && s.update) s.update(g, this, dt);
  },

  onNote(g, note) { const s = this.chapters[this.ch]; if (s && s.onNote) s.onNote(g, this, note); },
  onItem(g, item) { const s = this.chapters[this.ch]; if (s && s.onItem) s.onItem(g, this, item); },
  onProp(g, prop) { const s = this.chapters[this.ch]; if (s && s.onProp) s.onProp(g, this, prop); },

  // Texto de la meta que se ve arriba a la izquierda
  goal(g) {
    const s = this.chapters[this.ch];
    if (s && s.goal) return s.goal(g, this);
    return (TDLevel.def && TDLevel.def.goal) || "Junta las notas y escapa";
  },

  // Devuelve un texto si la salida sigue bloqueada, o null si ya se puede salir
  exitBlock(g) {
    const s = this.chapters[this.ch];
    if (s && s.exitBlock) return s.exitBlock(g, this);
    const st = TDLevel.canExit();
    return st.pagesLeft > 0 ? `Faltan ${st.pagesLeft} nota(s)` : null;
  },
  exitPrompt() {
    const s = this.chapters[this.ch];
    const p = s && s.exitPrompt;
    return typeof p === "function" ? p.call(s) : (p || "E: escapar");
  },
  // Texto si una tarea aun no se puede hacer (null = si se puede)
  taskNeed(g, pr) {
    const s = this.chapters[this.ch];
    return s && s.need ? s.need(g, this, pr) : null;
  },

  // Busca un punto de piso visible frente al jugador (para apariciones)
  _pointAhead(g, dist) {
    const p = g.player;
    for (let d = dist; d > 90; d -= 20) {
      for (const turn of [0, 0.35, -0.35, 0.7, -0.7]) {
        const a = Math.atan2(p.fy, p.fx) + turn;
        const x = p.x + Math.cos(a) * d, y = p.y + Math.sin(a) * d;
        if (!TDLevel.circleHitsWall(x, y, 14) && TDLevel.lineOfSight(p.x, p.y, x, y)) return { x, y };
      }
    }
    return null;
  },

  chapters: {
    // ---------------- ACTO 1, DIA: la entrada del parque (1.2 El guardabosques) ----------------
    d1: {
      exitPrompt: "E: pasar la reja y entrar al sendero",
      start(g, S) {
        Sound.setMusic("home");
        S.after(0.8, () => g.hint("ACTO 1  ·  1.2  EL GUARDABOSQUES", 4));
        S.after(2.0, () => g.say("Cerraron el parque. Pero las huellas de Tommy siguen hasta la reja.", 5, "d1_inicio"));
        S.after(8, () => g.hint("Hay luz en la caseta. E: hablar con el guardabosques", 7));
      },
      onProp(g, S, pr) {
        if (pr.kind === "llave_reja") { S.flags.llave = true; g.say("La llave de la reja. Ya puedo pasar.", 3, null); return; }
        if (pr.kind !== "ruiz") return;
        S.flags.ruiz = true;
        // Conversacion con Ruiz: cada linea espera a que termine la anterior
        const seq = [
          ["a1_ruiz_1", "Ruiz: ¡Oye, oye! El parque cerró hace una hora. Aquí no puedes pasar.", 3.84],
          ["a1_alex_1", "Alex: Mi hermano entró. Tiene nueve años. Vi sus huellas.", 3.2],
          ["a1_ruiz_2", "Ruiz: ...Ahí no hay nada, muchacho. Vete a tu casa. Es lo que hacen todos.", 3.52],
          ["a1_alex_2", "Alex: ¿Todos? ¿Cuáles todos?", 2.08],
          ["a1_ruiz_3", "Ruiz: Toma, una radio vieja. Si ves algo alto entre los pinos, no lo mires. Y no uses el camino ancho. Yo ya perdí a uno en ese bosque. Vete. Yo no te vi.", 14.9],
          ["a1_alex_3", "Alex: Sabe más de lo que dice.", 1.5],
        ];
        let t = 0;
        for (const [v, txt, d] of seq) { const at = t; S.after(at, () => g.say(txt, d, v)); t += d + 0.5; }
        S.after(t, () => { S.flags.hablado = true; g.hint("La reja del sendero esta al fondo. Ya puedes pasar.", 5); });
      },
      goal(g, S) {
        const left = TDLevel.notes.filter((n) => !n.collected).length;
        if (!S.flags.ruiz) return "Habla con el guardabosques";
        if (!S.flags.hablado) return "Escucha a Ruiz";
        if (left) return `Mira los carteles (faltan ${left})`;
        if (!TDWorld.count("llave_reja")) return "Busca la llave de la reja (junto a las bancas)";
        return "Pasa la reja del sendero";
      },
      exitBlock(g, S) {
        if (!S.flags.hablado) return "Alguien esta en la caseta. Habla con el.";
        const left = TDLevel.notes.filter((n) => !n.collected).length;
        if (left) return `Mira los carteles de la entrada (faltan ${left})`;
        if (!TDWorld.count("llave_reja")) return "La reja tiene candado. La llave debe estar por las bancas.";
        return null;
      },
    },

    // ---------------- ACTO 3, DIA: el patio de la estacion (3.1) ----------------
    d3: {
      exitPrompt: "E: forzar la puerta de la estacion",
      start(g, S) {
        Sound.setMusic("home");
        S.after(0.8, () => g.hint("ACTO 3  ·  3.1  EL PATIO", 4));
        S.after(2.0, () => g.say("La estacion de guardabosques. Todo cerrado, y aun asi... la antena tiene una luz roja.", 6, "d3_inicio"));
      },
      update(g, S) {
        const p = g.player;
        // Cerca de la fachada, la radio de Ruiz capta una voz entre estatica: Miller, que ya murio
        if (!S.flags.radio && p.x > 14 * TDLevel.TILE && g.state === "playing") {
          S.flags.radio = true;
          Sound.silence(1.0);
          S.after(1.0, () => g.say("Radio: '...Base, responda... No entren a la estacion. Ellos ya saben que vienen.'", 7, "d3_radio"));
        }
      },
      goal(g) {
        const left = TDLevel.notes.filter((n) => !n.collected).length;
        return left ? `Revisa el patio (faltan ${left})` : "Entra a la estacion";
      },
      exitBlock(g) {
        const left = TDLevel.notes.filter((n) => !n.collected).length;
        return left ? `Revisa el patio (faltan ${left})` : null;
      },
    },

    // ---------------- ACTO 2, DIA: el camino al campamento (2.1 La fogata) ----------------
    d2: {
      exitPrompt: "E: seguir el camino hacia el campamento",
      start(g, S) {
        Sound.setMusic("home");
        S.after(0.8, () => g.hint("ACTO 2  ·  2.1  EL CAMINO", 4));
        S.after(2.0, () => g.say("El sendero se acabo en un camino de terraceria. Las huellas siguen.", 5, "d2_inicio"));
      },
      update(g, S) {
        const p = g.player;
        // A mitad del camino, la radio de Ruiz se prende sola: una cancion de ninos, muy lejos
        if (!S.flags.radio && p.x > 20 * TDLevel.TILE && g.state === "playing") {
          S.flags.radio = true;
          Sound.silence(1.0);
          S.after(1.0, () => {
            const b = Sound.clips.whisper2;
            if (b && Sound.started) { const c = Sound.ctx, src = c.createBufferSource(), gn = c.createGain(); src.buffer = b; gn.gain.value = 0.35; src.connect(gn); Sound._pan(0.6, gn); src.start(); }
            g.say("La radio de Ruiz se prendio sola. Una cancion de ninos, muy lejos...", 5.5, "d2_radio");
          });
        }
      },
      goal(g) {
        const left = TDLevel.notes.filter((n) => !n.collected).length;
        return left ? `Revisa el camino (faltan ${left})` : "Sigue el camino hasta el campamento";
      },
      exitBlock(g) {
        const left = TDLevel.notes.filter((n) => !n.collected).length;
        return left ? `Revisa el camino (faltan ${left})` : null;
      },
    },

    // ---------------- PRÓLOGO: la casa ----------------
    0: {
      exitPrompt: "E: salir al bosque",
      start(g, S) {
        Sound.setMusic("home");
        S.after(1.2, () => g.say("Tommy? ...Ya estas dormido?", 3.5, "pr_tommy"));
        S.after(5.5, () => g.hint("WASD / Flechas: moverte   ·   E: examinar", 6));
      },
      update(g, S) {
        const p = g.player;
        // La ventana del cuarto de Tommy (casillas 4-5 de la pared de arriba)
        if (S.flags.dibujo && !S.flags.ventana && g.state === "playing" && p.y < 6 * TDLevel.TILE && Math.abs(p.x - 260) < 150) {
          S.flags.ventana = true;
          Sound.silence(1.3);
          S.after(1.3, () => {
            g.appear(262, 88, 2.4);
            g.flickerLight(2.4);
            g.static = Math.min(100, g.static + 32);
            Sound.hit();
          });
          S.after(3.9, () => g.say("Habia alguien alla afuera. Junto a los pinos.", 4, "pr_ventana"));
          S.after(8.5, () => { if (!S.flags.caja) g.hint("Papa guarda sus cosas en su cuarto...", 4); });
        }
      },
      onNote(g, S, note) {
        S.flags[note.id] = true;
        if (note.id === "dibujo") Sound.theme();
      },
      onItem(g, S, item) {
        if (item.id === "linterna") {
          S.flags.linterna = true;
          S.after(0.3, () => g.say("La linterna de papa.", 2.5, "pr_linterna"));
          S.after(3, () => g.hint("F: prender / apagar la linterna", 5));
        }
      },
      exitBlock(g, S) {
        const left = TDLevel.notes.filter((n) => !n.collected).length;
        if (left > 0) return "Algo no esta bien. Revisa la casa.";
        if (!S.flags.linterna) return "Necesito una linterna. Papa guarda una en la cocina.";
        if (!S.flags.listo) {
          S.flags.listo = true;
          g.say("Las huellas van hacia el bosque. Tengo que ir por el.", 4, "pr_salir");
        }
        return null;
      },
    },

    // ---------------- NOCHE 1: el sendero ----------------
    1: {
      start(g, S) {
        Sound.setMusic("calm");
        S.after(0.8, () => g.hint("ACTO 1  ·  1.3  LAS HUELLAS", 4));
        S.after(1.6, () => g.say("Las huellas siguen el sendero. Las de Tommy... y otras.", 4.5, "n1_inicio"));
        S.after(7, () => g.hint("Junta las 5 notas   ·   SHIFT: correr   ·   Arbustos: esconderte", 6));
      },
      update(g, S) {
        const p = g.player;
        // La gorra solo aparece cuando la baliza ya esta prendida
        const gr = TDLevel.props.find((q) => q.kind === "gorra"), bz0 = TDLevel.props.find((q) => q.kind === "baliza");
        if (gr) gr.hidden = !(bz0 && bz0.lit);
        if (p.hidden && !S.flags.arbusto) {
          S.flags.arbusto = true;
          g.say("Aqui no me ve. Creo.", 2.5, "n1_arbusto");
        }
        // Primer encuentro: despues de la segunda nota, cuando vuelves a jugar
        if (S.flags.avistar && !S.flags.avistado && g.state === "playing") {
          S.flags.avistado = true;
          Sound.silence(1.5);
          S.after(1.5, () => {
            const pt = S._pointAhead(g, 260) || { x: p.x + 200, y: p.y };
            g.appear(pt.x, pt.y, 2.6);
            g.flickerLight(2.6);
            g.static = Math.min(100, g.static + 38);
            Sound.hit();
            g.say("...Ahi esta.", 2.2, "n1_ahi");
          });
          S.after(4.3, () => {
            g.wake();
            g.hint("Ya te busca. Que no te vea.", 4);
          });
        }
      },
      onNote(g, S) {
        const got = TDLevel.notes.filter((n) => n.collected).length;
        if (got >= 2) S.flags.avistar = true;
        if (got === TDLevel.notes.length) {
          g.hint("1.4  ·  LA BALIZA", 4);
          S.after(4.5, () => g.hint("La baliza no tiene bombilla. Busca algo que brille entre los pinos.", 6));
        }
      },
      // La baliza: ilumina el camino a la salida... y le avisa que estas aqui
      onProp(g, S, pr) {
        if (pr.kind === "gorra") {
          S.flags.gorra = true;
          Sound.hit();
          g.state = "note";
          g._emit("note", { kind: "policial", title: "LA GORRA", voice: "a1_gorra",
            text: "Una gorra azul, vieja, colgada de un pino a dos metros.\nAdentro, bordado a mano: DANIEL.\n\nEs la misma gorra del recorte de 1971.\nPapa estuvo aqui. Y nunca me lo dijo." });
          S.after(0.5, () => g.hint("FIN DEL ACTO 1", 5));
          return;
        }
        if (pr.kind === "farola") {
          const k = TDWorld.count("farola"), n = TDWorld.total("farola");
          g.hint(k < n ? `Farol encendido (${k}/${n})` : "Los tres faroles encendidos. Hay corriente en la baliza.", 4);
          if (k >= n) S.after(1.2, () => g.say("Ahora si. La baliza deberia tener corriente.", 3.5, null));
          return;
        }
        if (pr.kind === "bombilla") { Sound.hit(); g.say("La bombilla de la baliza. Ahora a prenderla... aunque el me va a ver.", 5); return; }
        if (pr.kind !== "baliza") return;
        S.after(8, () => g.hint("Algo cuelga de un pino, cerca del camino.", 6));
        Sound.hit();
        g.static = Math.min(100, g.static + 20);
        g.say("Ya se donde esta la salida. Y el ya sabe donde estoy.", 4.5, "n1_baliza_on");
        let best = null, bd = Infinity;
        for (const s of g.slenders) { const d = Math.hypot(s.x - pr.x, s.y - pr.y); if (d < bd) { bd = d; best = s; } }
        if (best) { g.wake(); best.enrage(); best.blinkCd = 2; }
      },
      goal(g) {
        const left = TDLevel.notes.filter((n) => !n.collected).length;
        if (left) return `Sigue las huellas de Tommy (${TDLevel.notes.length - left}/${TDLevel.notes.length})`;
        if (TDWorld.count("farola") < TDWorld.total("farola")) return `Enciende los faroles del parque (${TDWorld.count("farola")}/${TDWorld.total("farola")})`;
        const bz = TDLevel.props.find((q) => q.kind === "baliza");
        if (!TDWorld.count("bombilla")) return "Encuentra la bombilla de la baliza";
        if (bz && !bz.lit) return "Prende la baliza del sendero";
        const gr = TDLevel.props.find((q) => q.kind === "gorra");
        if (gr && !gr.done) return "Revisa lo que cuelga cerca de la baliza";
        return "Sigue el camino iluminado hasta la salida";
      },
      exitBlock(g) {
        const left = TDLevel.notes.filter((n) => !n.collected).length;
        if (left) return `Faltan ${left} nota(s)`;
        if (TDWorld.count("farola") < TDWorld.total("farola")) return `Faltan faroles por encender (${TDWorld.count("farola")}/${TDWorld.total("farola")})`;
        const bz = TDLevel.props.find((q) => q.kind === "baliza");
        if (!TDWorld.count("bombilla")) return "Esta muy oscuro. A la baliza le falta la bombilla.";
        if (bz && !bz.lit) return "Esta muy oscuro. Prende la baliza primero.";
        const gr = TDLevel.props.find((q) => q.kind === "gorra");
        if (gr && !gr.done) return "Algo cuelga de un pino cerca de la baliza. Revisalo.";
        return null;
      },
    },

    // ---------------- NOCHE 2: el campamento ----------------
    2: {
      start(g, S) {
        S.after(0.8, () => g.hint("ACTO 2  ·  2.2  LA FOGATA", 4));
        S.after(1.0, () => g.say("El campamento Willow. Cerrado hace anos. Y la fogata... sigue encendida.", 5, "n2_inicio"));
      },
      update(g, S) {
        const p = g.player, f = TDLevel.props[0];
        // La cinta de la fogata suena sola cuando te acercas
        if (f && !S.flags.cinta && Math.hypot(p.x - f.x, p.y - f.y) < 230) {
          S.flags.cinta = true;
          Sound.silence(0.8);
          S.after(0.8, () => g.say("'Canten mas fuerte, ninos... Si lo ven... no lo miren a la cara.'", 6, "n2_cinta"));
          // Un nino te guia hacia las cabanas
          S.after(8, () => {
            g.hint("2.3  ·  LAS CABANAS", 4);
            const cab = TDLevel.props.filter((q) => q.kind === "cabana" && !q.checked).sort((a, b) => Math.hypot(a.x - p.x, a.y - p.y) - Math.hypot(b.x - p.x, b.y - p.y))[0];
            if (cab) { TDWorld.ghost(cab.x, cab.y + 40, true); g.say("Una voz de nino: 'Por aqui... no hagas ruido. Ella oye.'", 4.5, "k_guia"); }
          });
        }
        // Al juntar 3 pistas, alguien te llama con la voz de Tommy
        if (S.flags.llamar && !S.flags.llamado && g.state === "playing" && !TDLevel.room) {
          S.flags.llamado = true;
          Sound.silence(1.2);
          S.after(1.2, () => {
            // A un lado del jugador, donde haya piso a la vista
            const a = Math.atan2(p.fy, p.fx) + (Math.random() < 0.5 ? 1.5 : -1.5);
            let pt = null;
            for (let d = 300; d > 100 && !pt; d -= 25) {
              const x = p.x + Math.cos(a) * d, y = p.y + Math.sin(a) * d;
              if (!TDLevel.circleHitsWall(x, y, 14) && TDLevel.lineOfSight(p.x, p.y, x, y)) pt = { x, y };
            }
            pt = pt || S._pointAhead(g, 260) || { x: p.x + 220, y: p.y };
            const side = Math.sign((pt.x - p.x) || 1);
            g.say("'Alex... por aqui. Ven.'", 3.5, "n2_tommy", side * 0.9);
            S.after(1.6, () => { g.appear(pt.x, pt.y, 2.2); g.flickerLight(2.2); g.static = Math.min(100, g.static + 30); Sound.hit(); });
            S.after(4.6, () => g.say("Esa no es la voz de Tommy.", 3, "n2_nolo"));
          });
        }
      },
      onNote(g, S, note) {
        if (note.id === "dibujo") Sound.theme(true);
        const got = TDLevel.notes.filter((n) => n.collected).length;
        if (got >= 3) { S.flags.llamar = true; if (!S.flags.cap23) { S.flags.cap23 = true; g.hint("2.4  ·  EL LLANTO", 4); } }
      },
      onProp(g, S, pr) {
        if (pr.kind === "farola") {
          const k = TDWorld.count("farola"), n = TDWorld.total("farola");
          g.hint(k < n ? `Lampara encendida (${k}/${n})` : "Las tres lamparas encendidas. El campamento ya no esta a oscuras.", 4);
          return;
        }
        const cabs = TDLevel.props.length ? TDLevel.props : g._outside.lvl.props;
        const n = cabs.filter((q) => q.kind === "cabana" && q.checked).length;
        if (n < 4) {
          g.say(["Tres literas.", "Seis.", "Nueve."][n - 1], 2.5, "n2_cab" + n);
          // Cada cabana guarda una epoca
          const era = [
            "En la pared, tallado: 1953. Un nombre rascado, casi borrado.",
            "Una litera dice DANIEL, 1971. La letra es igual a la de la gorra.",
            "Doce nombres de 1985. Uno esta tachado con fuerza.",
          ][n - 1];
          const eraKey = "a2_era" + n;
          if (era) S.after(3.4, () => g.say(era, 5, eraKey));
          return;
        }
        // La ultima cabana: la cuenta no cuadra... la puerta se cierra y algo esta en la esquina
        g.say("Once. Solo once camas... y en la lista hay doce nombres.", 5, "n2_literas");
        S.after(4.2, () => {
          Sound.silence(1.0);
          S.after(1.0, () => {
            Sound.hit();
            g.flickerLight(2.6);
            g.static = Math.min(100, g.static + 36);
            const T = TDLevel.TILE;
            g.spawnInRoom(7.5 * T, 1.6 * T);   // donde faltaba la litera
            g.hint("Sal de la cabana. Ya.", 3);
          });
        });
      },
      goal(g) {
        if (TDLevel.room) return `Cuenta las literas (${TDLevel.beds.filter((b) => b.counted).length}/${TDLevel.beds.length})`;
        const cabs = TDLevel.props.filter((q) => q.kind === "cabana");
        const left = cabs.filter((q) => !q.checked).length;
        const notes = TDLevel.notes.filter((n) => !n.collected).length;
        if (left) return `Revisa las cabanas (${cabs.length - left}/${cabs.length}) y junta las notas`;
        if (notes) return `Junta las notas (faltan ${notes})`;
        if (TDWorld.count("farola") < TDWorld.total("farola")) return `Enciende las lamparas del campamento (${TDWorld.count("farola")}/${TDWorld.total("farola")})`;
        return "Escapa del campamento";
      },
      exitBlock(g) {
        const left = TDLevel.props.filter((q) => q.kind === "cabana" && !q.checked).length;
        const notes = TDLevel.notes.filter((n) => !n.collected).length;
        if (left) return `Faltan ${left} cabana(s) por revisar`;
        if (notes) return `Faltan ${notes} nota(s)`;
        if (TDWorld.count("farola") < TDWorld.total("farola")) return `Faltan lamparas por encender (${TDWorld.count("farola")}/${TDWorld.total("farola")})`;
        return null;
      },
    },

    // ---------------- NOCHE 3: la estacion (fusibles, caja, antena, radio) ----------------
    3: {
      start(g, S) {
        S.after(1.2, () => g.say("La estacion de guardabosques. Sin luz... y una antena con la luz roja encendida.", 5.5));
        S.after(7.5, () => g.hint("Busca 3 fusibles para devolver la luz", 5));
      },
      need(g, S, pr) {
        const fus = TDWorld.count("fusible");
        if (pr.kind === "caja" && fus < 3) return `Faltan fusibles (${fus}/3)`;
        if (pr.kind === "antena" && !TDWorld.count("caja")) return "Sin luz no hay radio. Primero la caja de fusibles.";
        return null;
      },
      onProp(g, S, pr) {
        if (pr.kind === "fusible") {
          const n = TDWorld.count("fusible");
          g.say(["Un fusible. Quedan dos.", "Otro. Falta uno.", "Los tres. A la caja de la estacion."][n - 1], 3.2);
          if (n === 1) S.after(3, () => { const pt = S._pointAhead(g, 330); if (pt) g.appear(pt.x, pt.y, 1.4); });
          if (n === 2) { Sound.silence(0.6); g.flickerLight(1.6); g.static = Math.min(100, g.static + 14); }
        }
        if (pr.kind === "caja") {
          Sound.hit();
          g.say("Hay luz en la estacion. Dentro de ese circulo, el no entra.", 5);
          S.after(5.4, () => g.hint("Ahora sube a la antena y llama por radio", 5));
        }
        if (pr.kind === "antena") {
          Sound.silence(1.2);
          S.after(1.2, () => g.say("'...base, responda... no es un animal... esta en la habitacion, esta en la...'", 6));
          S.after(7.4, () => {
            Sound.hit(); g.flickerLight(2.2); g.static = Math.min(100, g.static + 30);
            g.say("Esa era la voz de Miller. Y lo que dijo... ya esta aqui.", 4.5);
          });
          S.after(8.6, () => {
            S.flags.despierto = true; g.wake();
            g.slenders.forEach((s) => { s.enrage(); s.blinkCd = 3; });
            g.hint("Corre a la salida. Quedate en la luz si puedes.", 5);
          });
        }
      },
      goal(g) {
        const fus = TDWorld.count("fusible");
        if (fus < 3) return `Busca los fusibles (${fus}/3)`;
        if (!TDWorld.count("caja")) return "Pon los fusibles en la caja";
        if (!TDWorld.count("antena")) return "Sube a la antena y llama por radio";
        return "Corre a la salida";
      },
      exitBlock() { return TDWorld.count("antena") ? null : "Primero llama por la antena"; },
    },

    // ---------------- NOCHE 4: el claro (romper piedras, liberar ninos) ----------------
    4: {
      LINES: [
        "'Soy Ana. 1953. Me dijo que jugaramos a las escondidas.'",
        "'Pablo, 1966. Conte hasta cien. Nadie vino.'",
        "'Daniel, 1971. Mi hermano mayor me vio entrar... y no dijo nada.'",
        "'Rosa, 1979. Aqui nunca amanece.'",
        "'Luis, 1985. Los de la fogata somos muchos.'",
        "'Ines, 1989. Dile a mi mama que ya no tengo frio.'",
      ],
      start(g, S) {
        S.after(1.2, () => g.say("Circulos de piedra. En cada una, el nombre de un nino y un ano.", 5.5));
        S.after(7.2, () => g.hint("Rompe las piedras: cada una libera a un nino", 5));
        S.flags.app = 30;
      },
      update(g, S, dt) {
        // El claro nunca esta del todo vacio: a veces algo se asoma entre la niebla
        if (S.flags.despierto || g.state !== "playing" || TDLevel.room) return;
        if ((S.flags.app -= dt) <= 0) {
          S.flags.app = 26 + Math.random() * 22;
          const pt = S._pointAhead(g, 360);
          if (pt) { g.appear(pt.x, pt.y, 1.5); g.static = Math.min(100, g.static + 7); Sound.branch(0, 0.6); }
        }
      },
      need(g, S, pr) {
        const n = TDWorld.count("piedra");
        return pr.kind === "piedra_tommy" && n < 6 ? `Primero libera a los demas (${n}/6)` : null;
      },
      onProp(g, S, pr) {
        if (pr.kind === "piedra") {
          const n = TDWorld.count("piedra");
          TDWorld.ghost(g, pr.x, pr.y - 6, true);
          Sound.glitchBurst(0.1);
          g.say(this.LINES[n - 1], 6);
          if ([2, 4, 6].includes(n)) S.after(4.5, () => TDEntities.spawnJeff(g));
          if (n === 6) S.after(6.5, () => g.hint("Solo queda la piedra de Tommy, en el centro", 5));
        } else if (pr.kind === "piedra_tommy") {
          Sound.hit(); Sound.silence(1.0);
          g.say("'Alex... gracias por no dejarme.'", 4);
          S.after(4.6, () => g.say("Algo enorme se mueve en el centro del claro.", 4));
          S.after(6.2, () => {
            S.flags.despierto = true; g.wake();
            g.slenders.forEach((s) => { s.enrage(); s.blinkCd = 3; });
            g.static = Math.min(100, g.static + 30);
            g.hint("Corre a la salida", 4);
          });
        }
      },
      goal(g) {
        const n = TDWorld.count("piedra");
        if (n < 6) return `Rompe las piedras (${n}/6)`;
        if (!TDWorld.count("piedra_tommy")) return "Rompe la piedra de Tommy";
        return "Corre a la salida";
      },
      exitBlock() { return TDWorld.count("piedra_tommy") ? null : "Aun falta la piedra de Tommy"; },
    },

    // ---------------- NOCHE 5: el corazon (braseros y la puerta) ----------------
    5: {
      start(g, S) {
        S.after(1.2, () => g.say("El corazon del bosque. Todo arde... y todo late.", 5));
        S.after(6.5, () => g.hint("Prende los 3 braseros. Las sombras no cruzan el fuego.", 6));
      },
      onProp(g, S, pr) {
        const n = TDWorld.count("brasero");
        if (n === 1) g.say("Una llama. Las sombras no se acercan.", 3.2);
        if (n === 2) g.say("Otra. Ya casi amanece.", 3.2);
        if (n === 3) {
          Sound.hit();
          g.say("'No mires atras, hermano. Corre.'", 3.5, "c5_2");
          S.after(3.8, () => g.hint(TDPieces.complete() ? "Tengo la caja de musica completa. Quiza no tenga que quedarme. Llega a la puerta." : "La puerta del amanecer esta abierta. Llega a ella.", 6));
        }
      },
      goal(g) {
        const n = TDWorld.count("brasero");
        return n < 3 ? `Prende los braseros (${n}/3)` : "Corre a la puerta del amanecer";
      },
      exitBlock() {
        const n = TDWorld.count("brasero");
        return n < 3 ? `Faltan ${3 - n} brasero(s)` : null;
      },
      exitPrompt() { return TDPieces.complete() ? "E: tocar la caja de musica" : "E: abrir la puerta... para Tommy"; },
    },
  },
};


