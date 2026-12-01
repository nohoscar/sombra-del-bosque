// Publica el juego en Cloudflare.
//   node tools/publicar.mjs beta       -> https://sombra-del-bosque.sbkoscar.workers.dev          (publico: Prologo + Noche 1)
//   node tools/publicar.mjs completo   -> https://sombra-del-bosque-completo.sbkoscar.workers.dev (todo abierto, sin indexar)
// Las dos salen del mismo codigo; solo cambia public/js/edition.js en la copia que se sube.
import { cpSync, rmSync, mkdirSync, writeFileSync, existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import path from "node:path";

const which = process.argv[2];
if (!["beta", "completo"].includes(which)) { console.error("Uso: node tools/publicar.mjs beta|completo"); process.exit(1); }
const root = process.cwd();

if (which === "beta") {
  const r = spawnSync("npx", ["wrangler", "deploy"], { cwd: root, stdio: "inherit", shell: true });
  process.exit(r.status ?? 1);
}

const out = path.join(root, ".build", "completo");
if (existsSync(out)) rmSync(out, { recursive: true, force: true });   // solo esta carpeta temporal
mkdirSync(out, { recursive: true });
cpSync(path.join(root, "public"), out, { recursive: true });
writeFileSync(path.join(out, "js", "edition.js"), 'const EDITION = "completo";\n');
writeFileSync(path.join(out, "_headers"), "/*\n  X-Robots-Tag: noindex, nofollow\n");
const r = spawnSync("npx", ["wrangler", "deploy", "--config", "wrangler.completo.jsonc"], { cwd: root, stdio: "inherit", shell: true });
process.exit(r.status ?? 1);
