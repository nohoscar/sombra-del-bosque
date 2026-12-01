// Manejo de teclado. Guarda el estado de las teclas y "pulsaciones" de un frame.
const Input = {
  keys: {},          // estado continuo (mantener presionado)
  pressed: {},       // solo el frame en que se presionó
  _pressedBuffer: {},
  moveX: 0,          // eje analógico del joystick táctil (-1..1)
  moveY: 0,

  init() {
    window.addEventListener("keydown", (e) => {
      const k = this._normalize(e);
      if (k) {
        if (!this.keys[k]) this._pressedBuffer[k] = true;
        this.keys[k] = true;
        // Evita el scroll de la página con flechas/espacio
        if (["up", "down", "left", "right", "jump"].includes(k)) e.preventDefault();
      }
    });

    window.addEventListener("keyup", (e) => {
      const k = this._normalize(e);
      if (k) this.keys[k] = false;
    });

    // Si la ventana pierde foco, soltamos todo (evita quedarse "corriendo")
    window.addEventListener("blur", () => {
      this.keys = {};
    });
  },

  // Traduce códigos de tecla a acciones del juego
  _normalize(e) {
    switch (e.code) {
      case "ArrowLeft":
      case "KeyA": return "left";
      case "ArrowRight":
      case "KeyD": return "right";
      case "ArrowUp":
      case "KeyW": return "up";
      case "ArrowDown":
      case "KeyS": return "down";
      case "Space": return "jump";
      case "ShiftLeft":
      case "ShiftRight": return "run";
      case "ControlLeft":
      case "ControlRight": return "crouch";
      case "KeyE": return "interact";
      case "KeyQ": return "throw";
      case "KeyF": return "flashlight";
      default: return null;
    }
  },

  // Copia el buffer de pulsaciones al inicio de cada frame
  update() {
    this._pollPad();
    this.pressed = { ...this._pressedBuffer };
    this._pressedBuffer = {};
  },

  // --- Mando (Gamepad API): palanca izquierda o cruceta = moverse; A = examinar; X/LB/RB = linterna;
  //     RT/LT/B = correr; Start = pausa. Arriba/abajo del mando navegan los menus. ---
  padUsed: false,
  _padOn: {},
  _padAxisOn: false,
  _padNav: { up: false, down: false },
  _pollPad() {
    const list = (typeof navigator !== "undefined" && navigator.getGamepads) ? Array.from(navigator.getGamepads() || []) : [];
    const p = list.find((x) => x && x.connected);
    if (!p) return;
    const b = (i) => !!(p.buttons[i] && p.buttons[i].pressed);
    let ax = p.axes[0] || 0, ay = p.axes[1] || 0;
    if (Math.hypot(ax, ay) < 0.25) { ax = 0; ay = 0; }
    const dx = (b(15) ? 1 : 0) - (b(14) ? 1 : 0), dy = (b(13) ? 1 : 0) - (b(12) ? 1 : 0);
    if (dx || dy) { ax = dx; ay = dy; }
    if (ax || ay) { this.moveX = ax; this.moveY = ay; this._padAxisOn = true; this.padUsed = true; }
    else if (this._padAxisOn) { this.moveX = 0; this.moveY = 0; this._padAxisOn = false; }
    const acts = { interact: b(0), flashlight: b(2) || b(4) || b(5), run: b(1) || b(6) || b(7) || b(10), pause: b(9), throw: b(3) };
    for (const k in acts) {
      if (acts[k]) this.padUsed = true;
      if (acts[k] && !this._padOn[k]) this.press(k);
      else if (!acts[k] && this._padOn[k]) this.release(k);
      this._padOn[k] = acts[k];
    }
    // Navegacion de menus (flanco de subida)
    const up = b(12) || ay < -0.6, down = b(13) || ay > 0.6;
    if (up && !this._padNav.up) this._pressedBuffer.navUp = true;
    if (down && !this._padNav.down) this._pressedBuffer.navDown = true;
    this._padNav.up = up; this._padNav.down = down;
  },

  isDown(action) {
    return !!this.keys[action];
  },

  wasPressed(action) {
    return !!this.pressed[action];
  },

  // --- Entrada virtual (controles táctiles) ---
  press(action) {
    if (!this.keys[action]) this._pressedBuffer[action] = true;
    this.keys[action] = true;
  },
  release(action) {
    this.keys[action] = false;
  },
  setAxis(x, y) {
    this.moveX = x;
    this.moveY = y;
  },
};
