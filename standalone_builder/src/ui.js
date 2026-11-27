import { TOUR_PRESETS } from './presets_and_controls.js';

export class StandaloneUI {
  constructor(root, app) {
    this.root = root;
    this.app = app;
    this.drawerOpen = false;
    this.mobileMoreOpen = false;
    this.render();
    this.sync();
  }

  render() {
    this.root.innerHTML = `
      <div class="hud-topbar">
        <div class="hud-pill brand-pill">
          <span class="brand-title">ЛАХТА ЦЕНТР</span>
          <span class="stage-badge" id="ui-stage-badge">Этап 5 • 2018–2025</span>
          <span class="status-dot" id="ui-status-dot" title="Генерация интерьеров"></span>
        </div>
        <div class="hud-pill top-actions">
          <button class="btn" id="btn-autotour">Автотур 60с</button>
          <button class="btn" id="btn-presets">Локации</button>
          <button class="btn" id="btn-quality" title="Профиль графики">Авто</button>
        </div>
      </div>

      <div class="drawer panel" id="ui-drawer"></div>

      <div class="walk-pad panel" id="ui-walk-pad"><div class="walk-knob" id="ui-walk-knob"></div></div>
      <div class="lift-controls panel" id="ui-lift-controls">
        <button class="lift-btn" id="btn-lift-up" title="Вверх по шахте / этажам">▲</button>
        <div class="lift-tag">Лифт</div>
        <button class="lift-btn" id="btn-lift-down" title="Вниз по шахте / этажам">▼</button>
      </div>

      <div class="mobile-sheet panel" id="ui-mobile-sheet">
        <div class="timeline-row">
          <span class="ctrl-lbl">Этап:</span>
          <input type="range" id="mob-stage-range" min="0" max="100" value="100" />
          <span class="stage-label" id="mob-stage-pct">100%</span>
        </div>
        <div class="controls-row">
          <span class="ctrl-lbl">Время:</span>
          <button class="btn time-btn" data-time="day">День</button>
          <button class="btn time-btn" data-time="sunset">Закат</button>
          <button class="btn time-btn" data-time="bluehour">Синий час</button>
          <button class="btn time-btn" data-time="night">Ночь</button>
        </div>
        <div class="controls-row">
          <span class="ctrl-lbl">Разрез:</span>
          <button class="btn xray-btn" data-xray="none">Обычный</button>
          <button class="btn xray-btn" data-xray="facade">Снять фасад</button>
          <button class="btn xray-btn" data-xray="core">Разрез ядра</button>
          <button class="btn xray-btn" data-xray="shafts">Только шахты</button>
        </div>
        <div class="controls-row">
          <span class="ctrl-lbl">Скорость:</span>
          <input type="range" id="mob-speed-range" min="2" max="65" value="16" style="flex:1" />
        </div>
      </div>

      <div class="hud-bottom-dock panel">
        <div class="timeline-row desktop-only">
          <button class="btn" id="btn-play-stage">▶</button>
          <input type="range" id="desk-stage-range" min="0" max="100" value="100" />
          <span class="stage-label" id="desk-stage-pct">2018–2025 • 100%</span>
        </div>
        <div class="controls-row desktop-only">
          <div class="ctrl-group">
            <span class="ctrl-lbl">Время</span>
            <button class="btn time-btn" data-time="day">День</button>
            <button class="btn time-btn" data-time="sunset">Закат</button>
            <button class="btn time-btn" data-time="bluehour">Синий час</button>
            <button class="btn time-btn" data-time="night">Ночь</button>
          </div>
          <div class="ctrl-group">
            <span class="ctrl-lbl">Разрез</span>
            <button class="btn xray-btn" data-xray="none">Обычный</button>
            <button class="btn xray-btn" data-xray="facade">Снять фасад</button>
            <button class="btn xray-btn" data-xray="core">Разрез ядра</button>
            <button class="btn xray-btn" data-xray="shafts">Только шахты</button>
          </div>
          <div class="ctrl-group">
            <span class="ctrl-lbl">Камера</span>
            <button class="btn mode-btn" data-mode="orbit">Орбита</button>
            <button class="btn mode-btn" data-mode="walk">Прогулка</button>
          </div>
        </div>

        <div class="controls-row mobile-only" style="justify-content:center">
          <button class="btn" id="btn-mob-play">▶</button>
          <button class="btn" id="btn-mob-mode">Орбита</button>
          <button class="btn" id="btn-mob-xray">Разрез</button>
          <button class="btn" id="btn-mob-time">День</button>
          <button class="btn" id="btn-mob-more">Ещё ▲</button>
        </div>
      </div>
    `;

    this._buildPresetsDrawer();
    this._bindHandlers();
  }

  _buildPresetsDrawer() {
    const drawer = this.root.querySelector('#ui-drawer');
    const cats = [...new Set(TOUR_PRESETS.map((p) => p.cat))];
    drawer.innerHTML = '';
    for (const cat of cats) {
      const hdr = document.createElement('div');
      hdr.className = 'drawer-cat';
      hdr.textContent = cat;
      drawer.appendChild(hdr);

      const list = document.createElement('div');
      list.className = 'preset-list';
      for (const p of TOUR_PRESETS.filter((x) => x.cat === cat)) {
        const b = document.createElement('button');
        b.className = 'preset-btn';
        b.dataset.preset = p.id;
        b.textContent = p.label;
        b.onclick = () => {
          this.app.focusPreset(p.id);
          this.drawerOpen = false;
          drawer.classList.remove('open');
          this.sync();
        };
        list.appendChild(b);
      }
      drawer.appendChild(list);
    }
  }

  _bindHandlers() {
    const q = (sel) => this.root.querySelector(sel);
    const qa = (sel) => this.root.querySelectorAll(sel);

    q('#btn-presets').onclick = () => {
      this.drawerOpen = !this.drawerOpen;
      q('#ui-drawer').classList.toggle('open', this.drawerOpen);
    };
    q('#btn-autotour').onclick = () => {
      this.app.toggleAutoTour();
      this.sync();
    };
    q('#btn-quality').onclick = () => {
      const order = ['auto', 'desktop', 'mobile'];
      const nxt = order[(order.indexOf(this.app.qualityMode) + 1) % order.length];
      this.app.setQualityMode(nxt);
      this.sync();
    };

    const onStage = (val) => {
      this.app.setStageProgress(Number(val) / 100);
      this.sync();
    };
    q('#desk-stage-range').oninput = (e) => onStage(e.target.value);
    q('#mob-stage-range').oninput = (e) => onStage(e.target.value);
    q('#mob-speed-range').oninput = (e) => {
      this.app.controls.moveSpeed = Number(e.target.value);
    };

    const toggleStagePlay = () => {
      this.app.playingStages = !this.app.playingStages;
      if (this.app.playingStages && this.app.stageProgress >= 0.99) this.app.setStageProgress(0.02);
      this.sync();
    };
    q('#btn-play-stage').onclick = toggleStagePlay;
    q('#btn-mob-play').onclick = toggleStagePlay;

    qa('.time-btn').forEach((b) => {
      b.onclick = () => { this.app.setTimeOfDay(b.dataset.time); this.sync(); };
    });
    qa('.xray-btn').forEach((b) => {
      b.onclick = () => { this.app.setXRayMode(b.dataset.xray); this.sync(); };
    });
    qa('.mode-btn').forEach((b) => {
      b.onclick = () => { this.app.controls.setMode(b.dataset.mode); this.sync(); };
    });

    q('#btn-mob-mode').onclick = () => {
      const nxt = this.app.controls.mode === 'orbit' ? 'walk' : 'orbit';
      this.app.controls.setMode(nxt);
      this.sync();
    };
    q('#btn-mob-xray').onclick = () => {
      const order = ['none', 'facade', 'core', 'shafts'];
      const nxt = order[(order.indexOf(this.app.xrayMode) + 1) % order.length];
      this.app.setXRayMode(nxt);
      this.sync();
    };
    q('#btn-mob-time').onclick = () => {
      const order = ['day', 'sunset', 'bluehour', 'night'];
      const nxt = order[(order.indexOf(this.app.timeOfDay) + 1) % order.length];
      this.app.setTimeOfDay(nxt);
      this.sync();
    };
    q('#btn-mob-more').onclick = () => {
      this.mobileMoreOpen = !this.mobileMoreOpen;
      q('#ui-mobile-sheet').classList.toggle('open', this.mobileMoreOpen);
      q('#btn-mob-more').textContent = this.mobileMoreOpen ? 'Скрыть ▼' : 'Ещё ▲';
    };

    // Virtual thumbstick for mobile walkthrough inside corridors/shafts
    const pad = q('#ui-walk-pad');
    const knob = q('#ui-walk-knob');
    let padTouch = null;
    const updatePad = (cx, cy) => {
      const rect = pad.getBoundingClientRect();
      const ox = rect.left + rect.width * 0.5;
      const oy = rect.top + rect.height * 0.5;
      const maxR = rect.width * 0.36;
      let dx = cx - ox;
      let dy = cy - oy;
      const len = Math.hypot(dx, dy);
      if (len > maxR) { dx = (dx / len) * maxR; dy = (dy / len) * maxR; }
      knob.style.transform = `translate(${dx}px, ${dy}px)`;
      this.app.controls.joyMove.x = dx / maxR;
      this.app.controls.joyMove.y = -dy / maxR;
    };
    pad.addEventListener('touchstart', (e) => {
      e.stopPropagation();
      padTouch = e.changedTouches[0].identifier;
      updatePad(e.changedTouches[0].clientX, e.changedTouches[0].clientY);
    });
    pad.addEventListener('touchmove', (e) => {
      e.stopPropagation();
      for (const t of e.changedTouches) {
        if (t.identifier === padTouch) updatePad(t.clientX, t.clientY);
      }
    });
    const resetPad = () => {
      padTouch = null;
      knob.style.transform = 'translate(0px, 0px)';
      this.app.controls.joyMove.x = 0;
      this.app.controls.joyMove.y = 0;
    };
    pad.addEventListener('touchend', resetPad);
    pad.addEventListener('touchcancel', resetPad);

    const holdBtn = (el, val) => {
      const setV = (v) => (e) => { e.preventDefault(); this.app.controls.liftVel = v; };
      el.addEventListener('mousedown', setV(val));
      el.addEventListener('touchstart', setV(val));
      ['mouseup', 'mouseleave', 'touchend', 'touchcancel'].forEach((ev) => el.addEventListener(ev, setV(0)));
    };
    holdBtn(q('#btn-lift-up'), 1);
    holdBtn(q('#btn-lift-down'), -1);
  }

  sync() {
    const q = (sel) => this.root.querySelector(sel);
    const qa = (sel) => this.root.querySelectorAll(sel);
    const info = this.app.getStageInfo();
    const pct = Math.round(this.app.stageProgress * 100);
    const isNarrow = window.innerWidth <= 768;

    q('#ui-stage-badge').textContent = isNarrow ? `Эт.${info.stage}` : `Этап ${info.stage} • ${info.year}`;
    q('#btn-autotour').textContent = isNarrow ? 'Тур' : 'Автотур 60с';
    q('#desk-stage-range').value = pct;
    q('#mob-stage-range').value = pct;
    q('#desk-stage-pct').textContent = `${info.year} • ${pct}%`;
    q('#mob-stage-pct').textContent = `${pct}%`;

    const playIcon = this.app.playingStages ? '⏸' : '▶';
    q('#btn-play-stage').textContent = playIcon;
    q('#btn-mob-play').textContent = playIcon;

    q('#btn-autotour').classList.toggle('active', this.app.autoTourActive);
    const qLabels = isNarrow
      ? { auto: 'Авто', desktop: 'ПК', mobile: 'Моб.' }
      : { auto: `Авто (${this.app.resolvedProfile === 'mobile' ? 'Моб' : 'ПК'})`, desktop: 'ПК 4K', mobile: 'Моб. 60fps' };
    q('#btn-quality').textContent = qLabels[this.app.qualityMode] || 'Авто';

    qa('.time-btn').forEach((b) => b.classList.toggle('active', b.dataset.time === this.app.timeOfDay));
    qa('.xray-btn').forEach((b) => b.classList.toggle('active', b.dataset.xray === this.app.xrayMode));
    qa('.mode-btn').forEach((b) => b.classList.toggle('active', b.dataset.mode === this.app.controls.mode));

    const timeNames = { day: 'День', sunset: 'Закат', bluehour: 'Синий', night: 'Ночь' };
    const xrayNames = { none: 'Разрез', facade: 'Без фасада', core: 'Ядро', shafts: 'Шахты' };
    q('#btn-mob-time').textContent = timeNames[this.app.timeOfDay];
    q('#btn-mob-xray').textContent = xrayNames[this.app.xrayMode];
    q('#btn-mob-xray').classList.toggle('active', this.app.xrayMode !== 'none');
    q('#btn-mob-mode').textContent = this.app.controls.mode === 'walk' ? 'Ходьба' : 'Орбита';
    q('#btn-mob-mode').classList.toggle('active', this.app.controls.mode === 'walk');

    const isWalk = this.app.controls.mode === 'walk';
    q('#ui-walk-pad').classList.toggle('visible', isWalk);
    q('#ui-lift-controls').classList.toggle('visible', isWalk);
  }
}
