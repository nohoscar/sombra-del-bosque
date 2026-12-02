// Prueba rapida sin navegador: carga el juego con un canvas falso y recorre
// el prologo y la Noche 1 por guion, para atrapar errores de codigo.
// Uso: node tools/smoke-test.mjs
import { readFileSync } from "node:fs";
import vm from "node:vm";
import path from "node:path";

const ROOT = path.resolve(process.cwd(), "public");
const files = ["js/input.js", "js/difficulty.js", "js/audio.js", "js/cinematic.js", "js/menu.js", "js/td/level.js",
  "js/td/player.js", "js/td/slender.js", "js/td/story.js", "js/td/world.js", "js/td/entities.js", "js/td/game.js"];

const ctx2d = new Proxy({}, {
  get(t, k) {
    if (k === "createRadialGradient" || k === "createLinearGradient") return () => ({ addColorStop() {} });
    if (k === "measureText") return () => ({ width: 100 });
    if (k in t) return t[k];
    return () => {};
  },
  set(t, k, v) { t[k] = v; return true; },
});
const mkCanvas = () => ({ width: 1024, height: 576, getContext: () => ctx2d });
const sandbox = {
  console, Math, Date, performance: { now: () => Date.now() },
  window: { addEventListener() {} },
  document: { createElement: () => mkCanvas(), addEventListener() {} },
  localStorage: { getItem: () => null, setItem() {} },
  requestAnimationFrame() {}, setTimeout, clearTimeout,
};
vm.createContext(sandbox);
const src = files.map((f) => readFileSync(path.join(ROOT, f), "utf8")).join("\n;\n") +
  "\n;globalThis.__api = { Input, TDLevel, TDGame, Story, Sound, Cinematic, TDEntities, TDPieces };";
vm.runInContext(src, sandbox, { filename: "juego.js" });
const { Input, TDLevel, TDGame, Story, Cinematic, TDEntities, TDPieces } = sandbox.__api;

let fails = 0;
const ok = (cond, msg) => { console.log((cond ? "  OK   " : "  FALLO ") + msg); if (!cond) fails++; };
const game = new TDGame(mkCanvas());
const step = (n = 1, dt = 1 / 60) => { for (let i = 0; i < n; i++) { Input.update(); game.update(dt); game.draw(); } };
const press = (a) => { Input.press(a); step(1); Input.release(a); };
const tp = (x, y) => { game.player.x = x; game.player.y = y; };
// Enciende todos los faroles/lamparas de la noche (mantener E en cada uno)
const lampAll = () => { for (const q of TDLevel.props.filter((p) => p.kind === "farola")) { tp(q.x, q.y + 20); Input.press("interact"); step(60 * 1.8); Input.release("interact"); step(2); } };
const closeNote = () => { if (game.state === "note") game.resumeFromNote(); };

console.log("\nPROLOGO");
game.beginNight(0);
ok(TDLevel.cols === 24 && TDLevel.rows === 16, "mapa de la casa 24x16");
ok(!TDLevel.circleHitsWall(game.player.x, game.player.y, game.player.r), "el jugador no empieza dentro de una pared");
step(400);
for (const n of TDLevel.notes) ok(!TDLevel.circleHitsWall(n.x, n.y, 18), `pista '${n.id}' alcanzable`);
const lin = TDLevel.batteries[0];
ok(lin && !TDLevel.circleHitsWall(lin.x, lin.y, 18), "linterna alcanzable");
// Ruta real desde el inicio hasta cada cosa (BFS)
const st = TDLevel.tileAtPx(game.player.x, game.player.y);
for (const t of [...TDLevel.notes, lin, TDLevel.exit]) {
  const tt = TDLevel.tileAtPx(t.x, t.y);
  ok(TDLevel.findPath(st.c, st.r, tt.c, tt.r) !== null, `hay camino a (${tt.c},${tt.r})`);
}
tp(TDLevel.exit.x, TDLevel.exit.y); press("interact");
ok(game.state === "playing", "la salida esta cerrada sin pistas");
for (const id of ["contestadora", "dibujo", "caja"]) {
  const n = TDLevel.notes.find((x) => x.id === id);
  tp(n.x, n.y); step(2); press("interact");
  ok(game.state === "note", `abre la pista '${id}'`); closeNote(); step(30);
}
tp(262, 5 * TDLevel.TILE); step(2);
ok(Story.flags.ventana, "susto de la ventana se dispara");
step(200);
tp(lin.x, lin.y); step(3);
ok(Story.flags.linterna && game.player.battery > 0, "recoge la linterna");
tp(TDLevel.exit.x, TDLevel.exit.y); step(2); press("interact");
ok(game.state === "nightcomplete", "sale de la casa");

console.log("\nNOCHE 1");
game.beginNight(1);
ok(game.dormant, "el Esbelto empieza dormido");
step(300);
const n1 = TDLevel.notes;
for (let k = 0; k < 2; k++) { tp(n1[k].x, n1[k].y); step(2); press("interact"); closeNote(); step(5); }
step(60 * 6);
ok(!game.dormant, "despues del primer encuentro, despierta");
let maxT = 0;
for (let i = 0; i < 60 * 20; i++) { Input.keys.right = i % 200 < 100; Input.keys.down = i % 300 < 150; step(1); maxT = Math.max(maxT, game.static); if (game.state !== "playing") break; }
Input.keys = {};
ok(true, `20 s jugando sin errores (estado: ${game.state}, estatica max ${Math.round(maxT)})`);

console.log("\nNOCHE 1: RIO Y BALIZA");
{
  vm.runInContext("TDMemory", sandbox).pending = false;   // una muerte anterior no debe abrir un recuerdo en medio de la prueba
  game.beginNight(1);
  ok(TDLevel.water.size > 20 && TDLevel.bridge.size >= 6, `hay rio (${TDLevel.water.size}) y puente (${TDLevel.bridge.size})`);
  const s0 = TDLevel.tileAtPx(TDLevel.start.x, TDLevel.start.y);
  const bz = TDLevel.props.find((q) => q.kind === "baliza");
  for (const t of [...TDLevel.notes.map((n) => n.tile), bz.tile, TDLevel.exit.tile, ...TDLevel.batteries.map((b) => TDLevel.tileAtPx(b.x, b.y))])
    ok(TDLevel.findPath(s0.c, s0.r, t.c, t.r) !== null, `  se llega a (${t.c},${t.r}) cruzando el puente`);
  game.slenders.forEach((s) => { s.x = 40; s.y = 40; s.speed = 0; s.blinkCd = 1e9; });
  for (const n of TDLevel.notes) n.collected = true;
  tp(TDLevel.exit.x, TDLevel.exit.y); step(2); press("interact");
  ok(game.state === "playing", "sin baliza no se puede salir");
  lampAll(); ok(TDLevel.props.filter((q) => q.kind === "farola" && q.done).length === 3, "los 3 faroles quedan encendidos");
  const bo = TDLevel.props.find((q) => q.kind === "bombilla");
  ok(!!bo, "N1: hay una bombilla que buscar");
  { const s0b = TDLevel.tileAtPx(TDLevel.start.x, TDLevel.start.y); ok(TDLevel.findPath(s0b.c, s0b.r, bo.tile.c, bo.tile.r) !== null, "N1: la bombilla se alcanza"); }
  tp(bz.x, bz.y + 30); Input.press("interact"); step(60 * 2.3); Input.release("interact"); step(2);
  ok(!bz.lit, "sin bombilla, la baliza no prende");
  tp(bo.x, bo.y + 20); Input.press("interact"); step(60 * 1.2); Input.release("interact"); step(2);
  ok(bo.done, "se toma la bombilla");
  tp(TDLevel.exit.x, TDLevel.exit.y); step(2); press("interact");
  ok(game.state === "playing", "con bombilla pero sin prender, sigue cerrada");
  tp(bz.x, bz.y + 30); Input.press("interact"); step(60 * 2.3); Input.release("interact"); step(2);
  ok(bz.lit, "mantener E prende la baliza");
  ok(game.slenders.some((s) => s.state === "chase"), "  y el viene por ti");
  game.slenders.forEach((s) => { s.state = "patrol"; s.detection = 0; });
  const gor = TDLevel.props.find((q) => q.kind === "gorra");
  ok(!!gor && !TDLevel.props.some((q) => q.kind === "ruiz"), "Acto 1 (noche): hay gorra y Ruiz ya no esta");
  ok(["a1_ruiz_1", "a1_alex_1", "a1_ruiz_2", "a1_alex_2", "a1_ruiz_3", "a1_alex_3", "a1_gorra"].every((k) => sandbox.__api.Sound.VOICES.includes(k)), "Acto 1: las 7 voces estan en la lista que se carga");
  for (const n of TDLevel.notes) n.collected = true;
  ok(TDLevel.findPath(s0.c, s0.r, gor.tile.c, gor.tile.r) !== null, "Acto 1: la gorra se alcanza");
  tp(TDLevel.exit.x, TDLevel.exit.y); step(2); press("interact");
  ok(game.state === "playing", "con la baliza prendida pero sin ver la gorra, sigue cerrada");
  ok(!gor.hidden, "la gorra aparece al prender la baliza");
  tp(gor.x, gor.y + 20); Input.press("interact"); step(60 * 1.2); Input.release("interact"); step(2);
  ok(gor.done && game.state === "note", `se toma la gorra y se lee (estado: ${game.state})`);
  game.state = "playing";
  game.slenders.forEach((s) => { s.state = "patrol"; s.detection = 0; });
  tp(TDLevel.exit.x, TDLevel.exit.y); step(2); press("interact");
  ok(game.state === "nightcomplete", `con la baliza prendida y la gorra, sales (estado: ${game.state})`);
}

console.log("\nGUARDADO A MEDIO CAMINO");
{
  game.clearCheckpoint();
  game.beginNight(2);
  game.slenders.forEach((s) => { s.x = 40; s.y = 40; s.speed = 0; s.blinkCd = 1e9; });
  for (let k = 0; k < 2; k++) { const n = TDLevel.notes[k]; tp(n.x, n.y); step(2); press("interact"); closeNote(); step(3); }
  game._lose(); ok(game.state === "gameover", "mueres");
  game.retry();
  ok(TDLevel.notes.filter((n) => n.collected).length === 2, "al reintentar, conservas las 2 notas");
  game.clearCheckpoint(); game.beginNight(2);
  ok(TDLevel.notes.every((n) => !n.collected), "nueva partida: empieza de cero");
}

console.log("\nNOCHE 2");
game.beginNight(2);
const fog = TDLevel.props[0];
ok(fog && !TDLevel.circleHitsWall(fog.x + 60, fog.y, 18), "la fogata tiene espacio alrededor");
{ const s0 = TDLevel.tileAtPx(game.player.x, game.player.y), ft = TDLevel.tileAtPx(fog.x + 60, fog.y);
  ok(TDLevel.findPath(s0.c, s0.r, ft.c, ft.r) !== null, "hay camino a la fogata"); }
step(120);
game.slenders.forEach((s) => { s.x = 40; s.y = 40; s.speed = 0; s.blinkCd = 1e9; });  // lejos, para probar el guion
tp(fog.x + 120, fog.y); step(3); step(80);
ok(Story.flags.cinta, "la cinta de la fogata suena al acercarse");
for (let k = 0; k < 3; k++) { const n = TDLevel.notes[k]; tp(n.x, n.y); step(2); press("interact"); closeNote(); step(5); }
step(60 * 7);
ok(Story.flags.llamado, "la voz falsa de Tommy te llama");
ok(game.state === "playing", `sigue jugando tras el susto (estado: ${game.state})`);
{
  const cabs = TDLevel.props.filter((q) => q.kind === "cabana");
  ok(cabs.length === 4, "hay 4 cabanas");
  const s0 = TDLevel.tileAtPx(TDLevel.start.x, TDLevel.start.y);
  for (const [i, cb] of cabs.entries()) {
    const dt0 = TDLevel.tileAtPx(cb.door.x, cb.door.y);
    ok(!TDLevel.circleHitsWall(cb.door.x, cb.door.y, 16) && TDLevel.findPath(s0.c, s0.r, dt0.c, dt0.r) !== null, `la puerta de la cabana ${i + 1} se alcanza`);
  }
  for (const n of TDLevel.notes) n.collected = true;
  tp(TDLevel.exit.x, TDLevel.exit.y); step(2); press("interact");
  ok(game.state === "playing", "no puedes salir sin revisar las cabanas");
  for (const [i, cb] of cabs.entries()) {
    tp(cb.door.x, cb.door.y); step(2); press("interact"); step(2);
    ok(!!TDLevel.room, `entras a la cabana ${i + 1}`);
    ok(TDLevel.beds.length === (i === 3 ? 2 : 3), `  tiene ${TDLevel.beds.length} literas`);
    const st = TDLevel.tileAtPx(game.player.x, game.player.y);
    for (const b of TDLevel.beds) {
      const t = TDLevel.tileAtPx(b.x, b.y);
      ok(TDLevel.findPath(st.c, st.r, t.c, t.r) !== null && !TDLevel.circleHitsWall(b.x, b.y, 18), "  litera alcanzable");
      tp(b.x, b.y); step(2); press("interact"); step(3);
    }
    if (i === 3) {
      step(60 * 6);
      ok(game.slenders.length === 1 && game.slenders[0].state === "chase", "en la ultima, el aparece adentro");
      ok(game.state === "playing", "  y te da tiempo de huir");
      game.slenders[0].speed = 0;
    }
    const ex = TDLevel.exit, s2 = TDLevel.tileAtPx(game.player.x, game.player.y), et = TDLevel.tileAtPx(ex.x, ex.y);
    ok(TDLevel.findPath(s2.c, s2.r, et.c, et.r) !== null, "  la puerta del cuarto se alcanza");
    tp(ex.x, ex.y); step(2); press("interact"); step(2);
    ok(!TDLevel.room && cb.checked, "  sales y queda revisada");
  }
  ok(cabs.every((q) => q.checked), "se revisan las 4 cabanas");
  step(60 * 7);
  console.log("    debug:", game.state, "estatica", Math.round(game.static), "atrapado", game.slenders.map((s) => [s.caught, s.state, Math.round(Math.hypot(s.x - game.player.x, s.y - game.player.y))]));
  for (const b of TDLevel.batteries) { const bt = TDLevel.tileAtPx(b.x, b.y); ok(TDLevel.grid[bt.r][bt.c] === 0, "bateria fuera de las paredes"); }
  tp(TDLevel.exit.x, TDLevel.exit.y); step(2); press("interact");
  ok(game.state === "playing", "con todo revisado pero sin las lamparas, sigue cerrado");
  lampAll();
  tp(TDLevel.exit.x, TDLevel.exit.y); step(2); press("interact");
  ok(game.state === "nightcomplete", `con todo revisado, sales del campamento (estado: ${game.state})`);
  game.beginNight(2);
  const s1 = TDLevel.tileAtPx(TDLevel.start.x, TDLevel.start.y);
  for (const n of TDLevel.notes) { const t = TDLevel.tileAtPx(n.x, n.y); ok(TDLevel.findPath(s1.c, s1.r, t.c, t.r) !== null, `nota en (${t.c},${t.r}) se alcanza`); }
  { const t = TDLevel.exit.tile; ok(TDLevel.findPath(s1.c, s1.r, t.c, t.r) !== null, "la salida se alcanza"); }
}

console.log("\nEL ESBELTO");
{
  game.beginNight(3);
  const s = game.slenders[0], p = game.player;
  s.state = "chase"; s.detection = 100;
  ok(s.onLit() === true && s.stun > 0, "la linterna lo congela");
  ok(s.onLit() === false, "no se puede congelar seguido");
  const x0 = s.x; s.update(0.5, p); ok(s.x === x0, "congelado no se mueve");
  // Esconderte justo enfrente: te encuentra
  s.stun = 0; s.state = "chase"; s.detection = 100;
  p.hidden = true; s.lastX = p.x; s.lastY = p.y; s.x = p.x + 20; s.y = p.y;
  s.update(1 / 60, p);
  ok(s.caught, "si te escondes frente a el, te encuentra");
  // No lo miras: aparece mas cerca
  p.hidden = false; s.caught = false; s.state = "chase"; s.stun = 0; s.blinkCd = 0;
  let moved = 0;
  for (let k = 0; k < 20 && !moved; k++) {
    const a = (Math.random() - 0.5) * 1.2; p.fx = -1; p.fy = 0; s.x = p.x + Math.cos(a) * 450; s.y = p.y + Math.sin(a) * 450;
    if (TDLevel.circleHitsWall(s.x, s.y, 14)) continue;
    const before = Math.hypot(s.x - p.x, s.y - p.y); s.blinkCd = 0;
    if (s.blink(p, false, 1 / 60)) moved = before - Math.hypot(s.x - p.x, s.y - p.y);
  }
  ok(moved > 50, `si no lo miras, aparece mas cerca (${Math.round(moved)} px)`);
  s.blinkCd = 0; ok(s.blink(p, true, 1 / 60) === null, "si lo miras, no se mueve de golpe");
}
ok(TDLevel.prints !== undefined, "datos de huellas listos");
game.beginNight(1);
ok(TDLevel.prints.length > 40 && TDLevel.prints.some((f) => f.big), `Noche 1 tiene rastro de huellas (${TDLevel.prints.length})`);

console.log("\nNOCHES 3-5: TAREAS Y CLIMA");
{
  const World = vm.runInContext("TDWorld", sandbox);
  const hold = (pr, secs) => { tp(pr.x, pr.y + 20); step(2); Input.press("interact"); step(Math.ceil(60 * secs)); Input.release("interact"); step(2); };
  const reach = (label) => {
    const s0 = TDLevel.tileAtPx(TDLevel.start.x, TDLevel.start.y);
    for (const pr of TDLevel.props) { const t = pr.tile; ok(TDLevel.findPath(s0.c, s0.r, t.c, t.r) !== null && !TDLevel.circleHitsWall(pr.x, pr.y + 20, 14), `${label}: se llega a ${pr.kind} (${t.c},${t.r})`); }
    const e = TDLevel.exit.tile; ok(TDLevel.findPath(s0.c, s0.r, e.c, e.r) !== null, `${label}: se llega a la salida`);
  };
  const tryExit = () => { tp(TDLevel.exit.x, TDLevel.exit.y); step(2); press("interact"); return game.state; };

  // NOCHE 3
  game.clearCheckpoint(); game.beginNight(3); reach("N3");
  ok(game.dormant && TDLevel.props.filter((q) => q.kind !== "consuelo").length === 6, "N3: el Esbelto duerme y hay 6 cosas (5 tareas y una pieza)");
  const fus = TDLevel.props.filter((q) => q.kind === "fusible"), caja = TDLevel.props.find((q) => q.kind === "caja"), ant = TDLevel.props.find((q) => q.kind === "antena");
  hold(caja, 2); ok(!caja.done, "N3: la caja no funciona sin fusibles");
  hold(ant, 4); ok(!ant.done, "N3: la antena no funciona sin luz");
  fus.forEach((f) => hold(f, 1)); ok(fus.every((f) => f.done), "N3: se toman los 3 fusibles");
  hold(caja, 2); ok(caja.done && caja.lit && caja.safe > 0, "N3: la caja da luz segura");
  ok(tryExit() === "playing", "N3: sin radio no se sale");
  hold(ant, 4); ok(ant.done, "N3: la antena llama por radio");
  step(60 * 10); ok(!game.dormant, "N3: tras la radio, el Esbelto despierta");
  game.slenders.forEach((s) => { s.x = 40; s.y = 40; s.speed = 0; s.blinkCd = 1e9; s.state = "patrol"; s.detection = 0; });
  ok(tryExit() === "nightcomplete", "N3: con la radio hecha, se sale");

  // NOCHE 4 (sin Jeff, que se prueba aparte)
  const _sj = TDEntities.spawnJeff; TDEntities.spawnJeff = () => false;
  game.clearCheckpoint(); game.beginNight(4); reach("N4");
  const st4 = TDLevel.props.filter((q) => q.kind === "piedra"), tm = TDLevel.props.find((q) => q.kind === "piedra_tommy");
  ok(game.dormant && st4.length === 6, "N4: 6 piedras y el Esbelto duerme");
  hold(tm, 3); ok(!tm.done, "N4: la piedra de Tommy espera a las demas");
  st4.forEach((q) => hold(q, 2.5)); ok(st4.every((q) => q.done), "N4: se rompen las 6 piedras");
  ok(World.ghosts.length > 0, "N4: salen ninos fantasma");
  ok(tryExit() === "playing", "N4: sin la piedra de Tommy no se sale");
  hold(tm, 3); ok(tm.done, "N4: se rompe la piedra de Tommy");
  game.slenders.forEach((s) => { s.x = 40; s.y = 40; s.speed = 0; s.blinkCd = 1e9; });
  step(60 * 8); ok(!game.dormant, "N4: al final el Esbelto despierta"); console.log("    estado N4:", game.state, Math.round(game.static));
  game.slenders.forEach((s) => { s.x = 40; s.y = 40; s.speed = 0; s.blinkCd = 1e9; s.state = "patrol"; s.detection = 0; });
  ok(tryExit() === "nightcomplete", "N4: con todo roto, se sale");

  TDEntities.spawnJeff = _sj;
  // NOCHE 5
  game.clearCheckpoint(); game.beginNight(5); reach("N5");
  const br = TDLevel.props.filter((q) => q.kind === "brasero");
  ok(!game.dormant && br.length === 3 && game.slenders.length === 3, "N5: 3 braseros y 3 sombras despiertas");
  ok(World.burnList.length > 20, `N5: hay arboles en llamas (${World.burnList.length})`);
  game.slenders.forEach((s) => { s.x = 40; s.y = 40; s.speed = 0; s.blinkCd = 1e9; });
  ok(tryExit() === "playing", "N5: sin braseros no se sale");
  br.forEach((q) => hold(q, 2)); ok(br.every((q) => q.done && q.lit), "N5: se prenden los 3 braseros");
  game.slenders.forEach((s) => { s.x = 40; s.y = 40; s.speed = 0; s.blinkCd = 1e9; s.state = "patrol"; s.detection = 0; });
  ok(tryExit() === "win", `N5: con los braseros, la puerta lleva al final (estado: ${game.state})`);
  // Guardado: lo hecho en la noche se conserva al morir
  game.clearCheckpoint(); game.beginNight(4);
  hold(TDLevel.props.filter((q) => q.kind === "piedra")[0], 2.5); step(5);
  game._lose(); game.retry();
  ok(TDLevel.props.filter((q) => q.kind === "piedra" && q.done).length === 1, "N4: al reintentar, la piedra rota sigue rota");
  // Clima: cada noche corre y dibuja
  for (let i = 0; i < TDLevel.totalNights; i++) {
    game.clearCheckpoint(); game.beginNight(i);
    ok(!TDLevel.circleHitsWall(game.player.x, game.player.y, game.player.r), `noche ${i}: el jugador no empieza dentro de una pared`);
    const x0 = game.player.x, y0 = game.player.y;
    game.slenders.forEach((s) => { s.x = 40; s.y = 40; s.speed = 0; s.blinkCd = 1e9; });
    Input.keys.right = true; Input.keys.down = true; step(120); Input.keys = {};
    ok(Math.hypot(game.player.x - x0, game.player.y - y0) > 50, `noche ${i}: el jugador se puede mover desde el inicio`);
  }
  for (let i = 0; i < TDLevel.totalNights; i++) { game.clearCheckpoint(); game.beginNight(i); step(900); ok(game.state === "playing" || game.state === "gameover", `noche ${i}: 15 s con clima sin errores`); }
}

console.log("\nLA LLORONA Y JEFF");
{
  const park = () => { game.dormant = true; };
  // La Llorona: quieto y sin luz, pasa de largo
  game.clearCheckpoint(); vm.runInContext("TDMemory", sandbox).pending = false; game.beginNight(2); park();
  const ll = TDEntities.llorona; ok(!!ll, "N2 tiene a La Llorona");
  game.player.flashlight = false; ll.spawn(game);
  ok(ll.state === "drift" && Math.hypot(ll.x - game.player.x, ll.y - game.player.y) > 400, "aparece lejos y se acerca");
  step(60 * 25);
  ok(ll.state === "gone" && game.state === "playing", `quieto y sin luz, pasa de largo (estado: ${ll.state}/${game.state})`);
  // Alumbrarla la enfurece
  ll.spawn(game); ll.state === "gone" || 0;
  { const p0 = game.player, dirs = [[200, 0], [-200, 0], [0, 200], [0, -200], [150, 150], [-150, 150], [150, -150], [-150, -150], [120, 0], [-120, 0]];
    for (const [dx, dy] of dirs) {
      if (TDLevel.circleHitsWall(p0.x + dx, p0.y + dy, 14) || !TDLevel.lineOfSight(p0.x, p0.y, p0.x + dx, p0.y + dy)) continue;
      const d = Math.hypot(dx, dy); ll.x = p0.x + dx; ll.y = p0.y + dy; p0.fx = dx / d; p0.fy = dy / d; break;
    } }
  game.player.flashlight = true;
  step(20); ok(ll.rush > 0, "si la alumbras, se lanza hacia ti");
  // Si te alcanza, te cuesta pila
  const bat0 = game.player.battery; ll.x = game.player.x + 20; ll.y = game.player.y; step(3);
  ok(game.player.battery < bat0 || ll.state === "gone", "al tocarte, pierdes pila");
  // En Noche 4 nunca aparece sola
  game.beginNight(4); ok(!TDEntities.llorona, "N4 no tiene Llorona");
  // Jeff: si no haces nada, te atrapa
  game.clearCheckpoint(); game.beginNight(4); park();
  game.player.flashlight = false; for (let k = 0; k < 8 && !TDEntities.jeffs.length; k++) TDEntities.spawnJeff(game);
  ok(TDEntities.jeffs.length > 0, "Jeff aparece");
  ok(TDEntities.jeffs.length === 1, "hay un Jeff");
  step(60 * 40); ok(game.state === "gameover", `Jeff te atrapa si no haces nada (estado: ${game.state})`);
  // Con la luz, lo frenas
  game.clearCheckpoint(); game.beginNight(4); park();
  for (let k = 0; k < 8 && !TDEntities.jeffs.length; k++) TDEntities.spawnJeff(game); const jf = TDEntities.jeffs[0];
  game.player.flashlight = true; game.player.battery = 100; game.player.fx = 1; game.player.fy = 0;
  jf.x = game.player.x + 260; jf.y = game.player.y; jf.state = "rush"; jf.t = 0; jf.pathT = 0;
  if (TDLevel.circleHitsWall(jf.x, jf.y, 14)) { const sp = TDLevel._snapOpen(Math.round(jf.x / TDLevel.TILE), Math.round(jf.y / TDLevel.TILE)); jf.x = sp.c * TDLevel.TILE + 26; jf.y = sp.r * TDLevel.TILE + 26; }
  let stunned = false; for (let i = 0; i < 120 && !stunned; i++) { game.player.fx = jf.x >= game.player.x ? 1 : -1; step(1); stunned = jf.stun > 0 || jf.hits > 0; }
  ok(stunned || game.state !== "playing", "la luz frena a Jeff");
}

console.log("\nMANDO");
{
  const pad = { connected: true, axes: [0, 0, 0, 0], buttons: Array.from({ length: 17 }, () => ({ pressed: false })) };
  sandbox.navigator = { getGamepads: () => [pad] };
  game.clearCheckpoint(); game.beginNight(1); game.dormant = true;
  const x0 = game.player.x; pad.axes[0] = 1; step(60); pad.axes[0] = 0; step(2);
  ok(game.player.x > x0 + 40, "la palanca mueve a Alex");
  ok(Input.moveX === 0, "al soltar la palanca, se detiene");
  pad.buttons[0].pressed = true; Input.update(); ok(Input.wasPressed("interact"), "A = examinar"); pad.buttons[0].pressed = false; Input.update();
  pad.buttons[2].pressed = true; Input.update(); ok(Input.isDown("flashlight"), "X = linterna"); pad.buttons[2].pressed = false; Input.update();
  pad.buttons[9].pressed = true; Input.update(); ok(Input.wasPressed("pause"), "Start = pausa"); pad.buttons[9].pressed = false; Input.update();
  pad.buttons[13].pressed = true; Input.update(); ok(Input.wasPressed("navDown"), "cruceta abajo navega menus"); pad.buttons[13].pressed = false; Input.update();
  delete sandbox.navigator; game.dormant = false;
}

console.log("\nCAJA DE MUSICA (5 piezas)");
{
  TDPieces.clear(); ok(TDPieces.count() === 0, "empieza sin piezas");
  const _sj2 = TDEntities.spawnJeff; TDEntities.spawnJeff = () => false;
  for (let i = 1; i <= 5; i++) {
    game.clearCheckpoint(); game.beginNight(i); game.dormant = true;
    const pc = TDLevel.props.find((q) => q.kind.startsWith("pieza_"));
    ok(!!pc, `Noche ${i}: hay una pieza escondida (${pc && pc.kind})`);
    const s0 = TDLevel.tileAtPx(TDLevel.start.x, TDLevel.start.y);
    ok(TDLevel.findPath(s0.c, s0.r, pc.tile.c, pc.tile.r) !== null, `Noche ${i}: la pieza se alcanza`);
    tp(pc.x, pc.y + 20); step(2); Input.press("interact"); step(70); Input.release("interact"); step(2);
    ok(pc.done && TDPieces.count() === i, `Noche ${i}: se toma la pieza (${TDPieces.count()}/5)`);
  }
  TDEntities.spawnJeff = _sj2;
  TDPieces.clear();
  for (let i = 1; i <= 5; i++) {
    const spots = new Set();
    for (let k = 0; k < 8; k++) {
      game.clearCheckpoint(); game.beginNight(i); game.dormant = true;
      const pc = TDLevel.props.find((q) => q.kind.startsWith("pieza_"));
      const s0 = TDLevel.tileAtPx(TDLevel.start.x, TDLevel.start.y);
      if (TDLevel.findPath(s0.c, s0.r, pc.tile.c, pc.tile.r) === null) spots.add("INALCANZABLE");
      spots.add(pc.tile.c + "," + pc.tile.r);
    }
    ok(spots.size > 1 && !spots.has("INALCANZABLE"), `Noche ${i}: la pieza cambia de lugar y siempre se alcanza (${spots.size} lugares en 8 intentos)`);
  }
  TDPieces.clear();
  for (let i = 1; i <= 5; i++) TDPieces.add(TDPieces.ALL[i - 1]);
  ok(TDPieces.complete(), "con las 5 piezas, la caja esta completa");
  ok(Story.exitPrompt() === "E: tocar la caja de musica", "en la puerta final se puede tocar la caja");
  game.beginNight(5); ok(TDLevel.props.find((q) => q.kind === "pieza_bailarina").done, "al volver, la pieza ya tomada no reaparece");
  TDPieces.clear(); ok(Story.exitPrompt() === "E: abrir la puerta... para Tommy", "sin la caja completa, queda el final triste");
}

console.log("\nTRAMOS DE DIA");
{
  const SAN = vm.runInContext("TDSanity", sandbox);
  for (const i of [1, 2, 3]) {
    game.clearCheckpoint(); game.beginNight(i, true);
    const s0 = TDLevel.tileAtPx(TDLevel.start.x, TDLevel.start.y);
    ok(game.isDay && game.slenders.length === 0 && !SAN.on, `Dia ${i}: sin monstruo ni cordura (${TDLevel.label}: ${TDLevel.name})`);
    ok(!TDLevel.circleHitsWall(TDLevel.start.x, TDLevel.start.y, 16), `Dia ${i}: el inicio esta libre`);
    for (const n of TDLevel.notes) ok(TDLevel.findPath(s0.c, s0.r, n.tile.c, n.tile.r) !== null, `Dia ${i}: se llega a ${n.id}`);
    const e = TDLevel.exit.tile; ok(TDLevel.findPath(s0.c, s0.r, e.c, e.r) !== null, `Dia ${i}: la salida se alcanza`);
    tp(TDLevel.exit.x, TDLevel.exit.y); step(2); press("interact");
    ok(game.state === "playing", `Dia ${i}: no sales sin ver todo`);
    if (i === 1) {
      const ru = TDLevel.props.find((q) => q.kind === "ruiz");
      ok(!!ru, "Dia 1: Ruiz esta en la caseta");
      for (const n of TDLevel.notes) n.collected = true;
      tp(TDLevel.exit.x, TDLevel.exit.y); step(2); press("interact");
      ok(game.state === "playing", "Dia 1: sin hablar con Ruiz sigue cerrada");
      tp(ru.x, ru.y + 20); Input.press("interact"); step(40); Input.release("interact"); step(2);
      ok(ru.done && Story.flags.ruiz && Story.timers.length >= 6, "Dia 1: hablar con Ruiz arranca la conversacion");
      step(60 * 32);
      ok(Story.flags.hablado, "Dia 1: la conversacion termina");
      tp(TDLevel.exit.x, TDLevel.exit.y); step(2); press("interact");
      ok(game.state === "playing", "Dia 1: sin la llave, la reja sigue cerrada");
      const lv = TDLevel.props.find((q) => q.kind === "llave_reja");
      ok(!!lv && TDLevel.findPath(s0.c, s0.r, lv.tile.c, lv.tile.r) !== null, "Dia 1: la llave de la reja se alcanza");
      tp(lv.x, lv.y + 20); Input.press("interact"); step(60 * 1); Input.release("interact"); step(2);
      ok(lv.done, "Dia 1: se toma la llave");
    } else {
      for (const n of TDLevel.notes) n.collected = true;
      step(60 * 6);
    }
    tp(TDLevel.exit.x, TDLevel.exit.y); step(2); press("interact");
    ok(game.state === "daycomplete", `Dia ${i}: al terminar, sale del tramo de dia (estado: ${game.state})`);
    ok(!game.checkpoint || game.checkpoint.night !== i || !game.isDay, `Dia ${i}: no pisa el guardado de la noche`);
  }
  game.clearCheckpoint(); game.beginNight(1);
  ok(!game.isDay && game.slenders.length > 0, "despues del dia, empieza la noche");
  // Toda voz que usan los tramos de dia, los recuerdos y los consejos esta en la lista que se carga
  const VO = sandbox.__api.Sound.VOICES, MEM = vm.runInContext("TDMemory", sandbox);
  const need = [];
  for (const i of [1, 2, 3]) for (const n of TDLevel._dayDefs[i].notes) if (n.voice) need.push(n.voice);
  for (let k = 1; k <= MEM.FRAGS.length; k++) need.push("rec_" + k);
  for (const k of Object.keys(MEM.ADVICE)) need.push("cons_" + k);
  ok(need.every((k) => k && VO.includes(k)), `las ${need.length} voces de dia, recuerdos y consejos estan en la lista (${need.filter((k) => !k || !VO.includes(k)).join(",")})`);
}

console.log("\nCUADERNO");
{
  const NB = vm.runInContext("TDNotebook", sandbox);
  vm.runInContext("TDMemory", sandbox).pending = false;
  NB.clear(); game.clearCheckpoint(); game.beginNight(1); game.dormant = true;
  const n0 = TDLevel.notes[0];
  ok(NB.add({ kind: n0.kind, title: n0.title, text: n0.text }, game) === true && NB.count() === 1, "leer una nota la guarda en el cuaderno");
  ok(NB.add({ kind: n0.kind, title: n0.title, text: n0.text }, game) === false && NB.count() === 1, "la misma nota no se repite");
  ok(NB.concluir(game) === false, "sin todas las notas, Alex no concluye");
  for (const n of TDLevel.notes) n.collected = true;
  ok(NB.concluir(game) === true && NB.list.some((e) => e.concl), "con todas las notas, Alex escribe su conclusion");
  ok(NB.concluir(game) === false, "la conclusion se escribe una sola vez");
  const gr = NB.groups(); ok(gr.length === 1 && /ACTO|NOCHE/.test(NB.label(gr[0])), `el cuaderno se ordena por acto (${NB.label(gr[0])})`);
  NB.clear(); ok(NB.count() === 0, "nueva partida limpia el cuaderno");
}

console.log("\nTUTORIALES");
{
  const TU = vm.runInContext("TDTuto", sandbox), ST = vm.runInContext("Settings", sandbox);
  vm.runInContext("TDMemory", sandbox).pending = false;
  TU.clear(); ST.setTutorials(true);
  game.clearCheckpoint(); game.beginNight(1); game.dormant = true; game.slenders.forEach((s) => { s.x = 40; s.y = 40; s.speed = 0; });
  step(60 * 9);                                     // que pasen los subtitulos del inicio
  const nt = TDLevel.notes[0]; tp(nt.x, nt.y + 40); step(10);
  ok(TU.cur && TU.cur.key === "nota", `cerca de una nota sale su tutorial (${TU.cur && TU.cur.key})`);
  const keyNow = TU.cur && TU.cur.key;
  step(60 * 11);
  ok(!TU.cur || TU.cur.key !== keyNow, "el tutorial se quita solo");
  tp(nt.x, nt.y + 40); step(60 * 5);
  ok(!TU.cur || TU.cur.key !== "nota", "no se repite la misma vez");
  ok(TU.has("nota"), "queda guardado como visto");
  // Cordura: sale la primera vez que baja
  game.sanity = 80; TU.cur = null; TU.gap = 0; tp(TDLevel.start.x, TDLevel.start.y); step(60 * 3);
  ok(TU.has("cordura") || (TU.cur && TU.cur.key === "cordura") || TU.seen.length > 1, "al bajar la cordura sale su tutorial");
  // Apagados no salen
  ST.setTutorials(false); TU.clear(); game.sanity = 70; step(60 * 3);
  ok(!TU.cur, "con tutoriales apagados no sale nada");
  ST.setTutorials(true); TU.clear();
}

console.log("\nCORDURA");
{
  const SAN = vm.runInContext("TDSanity", sandbox);
  game.clearCheckpoint(); game.beginNight(0);
  ok(!SAN.on && !TDLevel.props.some((q) => q.kind === "consuelo"), "Prologo: sin cordura");
  for (let i = 1; i <= 5; i++) {
    game.clearCheckpoint(); game.beginNight(i); game.dormant = true;
    const cs = TDLevel.props.filter((q) => q.kind === "consuelo"), s0 = TDLevel.tileAtPx(TDLevel.start.x, TDLevel.start.y);
    ok(SAN.on && game.sanity === 100 && cs.length === SAN.COUNT[i], `Noche ${i}: hay ${cs.length} cosas de Tommy y la cordura empieza en 100`);
    ok(cs.every((c) => TDLevel.findPath(s0.c, s0.r, c.tile.c, c.tile.r) !== null), `Noche ${i}: todas se alcanzan`);
  }
  game.clearCheckpoint(); game.beginNight(2); game.dormant = true;
  game.player.flashlight = false; tp(TDLevel.start.x, TDLevel.start.y); step(60 * 10);
  ok(game.sanity < 100, `en la oscuridad la cordura baja (${Math.round(game.sanity)})`);
  const c0 = TDLevel.props.find((q) => q.kind === "consuelo"); game.sanity = 40;
  tp(c0.x, c0.y + 20); Input.press("interact"); step(60 * 0.8); Input.release("interact"); step(2);
  ok(c0.done && game.sanity >= 64, `tomar algo de Tommy la sube (${Math.round(game.sanity)})`);
  game.sanity = 0; step(3);
  ok(game.state === "gameover", `con cordura 0 pierdes (estado: ${game.state})`);
  ok(game.deathBy === "cordura" && Cinematic.deathScene("cordura") !== Cinematic.deathScene("esbelto"), `la muerte es la de cordura (${game.deathBy})`);
  {
    const MEM = vm.runInContext("TDMemory", sandbox), dx = MEM.last.x, dy = MEM.last.y, before = MEM.total;
    ok(MEM.total >= 1 && MEM.last.cause === "cordura", "el bosque anota donde moriste");
    game.clearCheckpoint(); game.beginNight(2); game.dormant = true;
    const rs = TDLevel.props.find((q) => q.kind === "rastro");
    ok(!!rs && Math.hypot(rs.x - dx, rs.y - dy) < 1, "al reintentar, tu linterna esta donde caiste");
    game.player.battery = 10; TDLevel.props.filter((q) => q.kind === "consuelo" || q.kind.startsWith("pieza_")).forEach((q) => { q.done = true; });
    tp(rs.x, rs.y + 20); Input.press("interact"); step(60 * 0.9); Input.release("interact"); step(2);
    ok(rs.done && game.player.battery >= 40 && game.state === "note", `la linterna da bateria y una nota (bateria ${Math.round(game.player.battery)}, estado ${game.state})`);
    game.state = "playing";
    step(60 * 3);
    ok(MEM.pending === false && before >= 1, "el recuerdo de la muerte se muestra");
    game.state = "playing";
  }
  game.clearCheckpoint(); game.beginNight(2);
}

console.log("\nMENU");
{
  const MS = vm.runInContext("MenuScene", sandbox);
  const cv = mkCanvas(); MS.init(cv);
  for (const prog of [0, 1, 3]) { MS.progress = prog; for (let i = 0; i < 120; i++) { MS.update(1 / 60); MS.draw(cv.getContext()); } }
  ok(true, "el menu se dibuja con avance 0, 1 y 3");
  MS.slender = null; MS.nextSlender = 0; MS.mx = -500; MS.my = -500; MS.moved = 99; MS.update(1 / 60);
  ok(!!MS.slender, "el Esbelto aparece entre los pinos");
  for (let i = 0; i < 90; i++) MS.update(1 / 60);
  const s = MS.slender, par = (MS.mx / 1024 - 0.5) * 24;
  MS.mx = s.x - par; MS.my = s.y - s.h * 0.6; MS.moved = 5; MS.update(1 / 60);
  ok(!MS.slender && MS.glitch > 0, "si lo alumbras, desaparece con chispazo");
}

console.log("\nCINEMATICAS");
const ctx = mkCanvas().getContext();
for (const [name, sc] of [["OPENING", Cinematic.OPENING], ["LETRERO", Cinematic.titleCard({ title: "El Campamento", text: "linea", stamp: "01:17", label: "NOCHE 2" })], ["MUERTE", Cinematic.DEATH], ...Object.entries(Cinematic.INTERLUDES).map(([k, v]) => ["INTER " + k, v]), ["ENDING", Cinematic.ENDING]]) {
  let done = false; Cinematic.play(sc, () => (done = true));
  for (let i = 0; i < 60 * 60 && !done; i++) { Input.update(); Cinematic.update(1 / 60); Cinematic.draw(ctx, 1024, 576); }
  ok(done, `${name} termina`);
}

console.log(fails ? `\n${fails} FALLO(S)\n` : "\nTodo bien.\n");
process.exit(fails ? 1 : 0);








