import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

export const TOUR_PRESETS = [
  { id: 'overview_bay', cat: 'Экстерьер и стройка', label: 'Общий вид с залива', pos: [500, 220, 650], target: [0, 195, 0], fov: 48, stage: 1.0 },
  { id: 'stage1_foundation', cat: 'Экстерьер и стройка', label: 'Котлован и фундамент (Этап 1)', pos: [120, 42, 95], target: [0, -8, 0], fov: 48, stage: 0.14 },
  { id: 'stage2_core_cranes', cat: 'Экстерьер и стройка', label: 'Рост ядра и краны (Этап 2)', pos: [195, 138, 165], target: [0, 95, 0], fov: 48, stage: 0.36 },
  { id: 'stage3_facade_outriggers', cat: 'Экстерьер и стройка', label: 'Монтаж фасада и краны (Этап 3)', pos: [-260, 230, 320], target: [0, 190, 0], fov: 50, stage: 0.62 },
  { id: 'stage4_crown_spire', cat: 'Экстерьер и стройка', label: 'Корона и шпиль +462 м (Этап 4)', pos: [-202, 392, 200], target: [0, 365, 0], fov: 46, stage: 0.80 },
  { id: 'stage5_marina_kz2', cat: 'Экстерьер и стройка', label: 'Комплекс и марина КЗ-2 (Этап 5)', pos: [-210, 125, 320], target: [-180, 30, 60], fov: 48, stage: 1.0 },

  { id: 'arch_entrance13', cat: 'Проходы и помещения', label: 'Арка А1-А6 и Вход №13', pos: [132, 7.5, 22], target: [62, 5.5, 2], fov: 54, stage: 1.0, interior: true, mode: 'walk' },
  { id: 'excursion_3f_4f', cat: 'Проходы и помещения', label: 'Экскурсионный зал 3F–4F (макет)', pos: [11.5, 11.2, 23.0], target: [5.2, 10.2, 16.5], fov: 55, stage: 1.0, interior: true, mode: 'walk' },
  { id: 'mfb_atrium_planetarium', cat: 'Проходы и помещения', label: 'Атриум МФЗ и Планетарий Ø19 м', pos: [-114, 5.2, -4], target: [-89.2, 19.0, -10.8], fov: 56, stage: 1.0, interior: true, mode: 'walk' },
  { id: 'transformer_hall', cat: 'Проходы и помещения', label: 'Зал-трансформер (494 места)', pos: [-174, 8.2, 23], target: [-153, 6.0, 23], fov: 58, stage: 1.0, interior: true, mode: 'walk' },
  { id: 'underground_tunnel', cat: 'Проходы и помещения', label: 'Подземный тоннель -1', pos: [-88, -6.2, -12], target: [-104, -6.4, -22], fov: 58, stage: 1.0, interior: true, mode: 'walk' },

  { id: 'obs_deck_l83', cat: 'Башня, лифты и шахты', label: 'Смотровая площадка L83 (+346 м)', pos: [5.0, 346.2, 10.2], target: [16.5, 345.4, 3.0], fov: 56, stage: 1.0, interior: true, mode: 'walk' },
  { id: 'restaurant_l75', cat: 'Башня, лифты и шахты', label: 'Ресторан L75 (+311 м)', pos: [7.4, 312.5, -9.8], target: [13.5, 311.8, -14.2], fov: 55, stage: 1.0, interior: true, mode: 'walk' },
  { id: 'core_lift_lobby_shafts', cat: 'Башня, лифты и шахты', label: 'Лифтовой холл и 40 шахт (Разрез)', pos: [-26, 134.5, 19.5], target: [0, 132, 0], fov: 54, stage: 1.0, interior: true, xray: 'shafts' },
  { id: 'inside_shaft_ride', cat: 'Башня, лифты и шахты', label: 'Внутри шахт ядра (L32)', pos: [-1.8, 136.0, 1.5], target: [4.2, 135.6, -2.5], fov: 62, stage: 1.0, interior: true, xray: 'none', mode: 'walk' },
  { id: 'spire_spiral_l89', cat: 'Башня, лифты и шахты', label: 'Шпиль L88 Демпфер и лестница', pos: [-14.0, 379.0, 13.5], target: [0, 376, 0], fov: 55, stage: 1.0, interior: true, xray: 'facade' },
];

export class DualCameraController {
  constructor(camera, domElement) {
    this.camera = camera;
    this.dom = domElement;
    this.mode = 'orbit'; // 'orbit' | 'walk'
    this.moveSpeed = 16.0;

    this.orbit = new OrbitControls(camera, domElement);
    this.orbit.enableDamping = true;
    this.orbit.dampingFactor = 0.065;
    this.orbit.maxDistance = 4500;
    this.orbit.minDistance = 1.2;
    this.orbit.maxPolarAngle = Math.PI * 0.94;

    this.yaw = 0;
    this.pitch = 0;
    this.keys = new Set();
    this.joyMove = { x: 0, y: 0 }; // -1..1
    this.liftVel = 0; // -1..1 vertical shaft travel
    this.flyAnim = null;

    this._lookTouchId = null;
    this._lastTouch = { x: 0, y: 0 };
    this._mouseDrag = false;
    this._lastMouse = { x: 0, y: 0 };
    this._onModeChange = null;

    this._bindEvents();
  }

  _bindEvents() {
    window.addEventListener('keydown', (e) => {
      if (e.target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName)) return;
      this.keys.add(e.code);
    });
    window.addEventListener('keyup', (e) => this.keys.delete(e.code));

    this.dom.addEventListener('mousedown', (e) => {
      if (this.mode !== 'walk') return;
      this._mouseDrag = true;
      this._lastMouse = { x: e.clientX, y: e.clientY };
    });
    window.addEventListener('mouseup', () => { this._mouseDrag = false; });
    window.addEventListener('mousemove', (e) => {
      if (this.mode !== 'walk' || !this._mouseDrag) return;
      const dx = e.clientX - this._lastMouse.x;
      const dy = e.clientY - this._lastMouse.y;
      this._lastMouse = { x: e.clientX, y: e.clientY };
      this._rotateLook(-dx * 0.0032, -dy * 0.0032);
    });

    this.dom.addEventListener('touchstart', (e) => {
      if (this.mode !== 'walk') return;
      for (const t of e.changedTouches) {
        if (this._lookTouchId === null) {
          this._lookTouchId = t.identifier;
          this._lastTouch = { x: t.clientX, y: t.clientY };
        }
      }
    }, { passive: true });
    this.dom.addEventListener('touchmove', (e) => {
      if (this.mode !== 'walk' || this._lookTouchId === null) return;
      for (const t of e.changedTouches) {
        if (t.identifier === this._lookTouchId) {
          const dx = t.clientX - this._lastTouch.x;
          const dy = t.clientY - this._lastTouch.y;
          this._lastTouch = { x: t.clientX, y: t.clientY };
          this._rotateLook(-dx * 0.0042, -dy * 0.0042);
        }
      }
    }, { passive: true });
    const endTouch = (e) => {
      for (const t of e.changedTouches) {
        if (t.identifier === this._lookTouchId) this._lookTouchId = null;
      }
    };
    this.dom.addEventListener('touchend', endTouch, { passive: true });
    this.dom.addEventListener('touchcancel', endTouch, { passive: true });
  }

  _rotateLook(dYaw, dPitch) {
    this.yaw += dYaw;
    this.pitch = Math.max(-Math.PI * 0.48, Math.min(Math.PI * 0.48, this.pitch + dPitch));
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(this.pitch, this.yaw, 0, 'YXZ'));
    this.camera.quaternion.copy(q);
  }

  setMode(mode) {
    this.mode = mode === 'walk' ? 'walk' : 'orbit';
    this.orbit.enabled = this.mode === 'orbit';
    if (this.mode === 'walk') {
      const euler = new THREE.Euler().setFromQuaternion(this.camera.quaternion, 'YXZ');
      this.yaw = euler.y;
      this.pitch = euler.x;
    } else {
      const forward = new THREE.Vector3(0, 0, -1).applyQuaternion(this.camera.quaternion);
      this.orbit.target.copy(this.camera.position).addScaledVector(forward, 25);
      this.orbit.update();
    }
    if (this._onModeChange) this._onModeChange(this.mode);
  }

  flyTo(posArr, targetArr, fov = 48, duration = 1.15) {
    const startPos = this.camera.position.clone();
    const startTarget = this.orbit.target.clone();
    const endPos = new THREE.Vector3(...posArr);
    const endTarget = new THREE.Vector3(...targetArr);
    const startFov = this.camera.fov;
    this.flyAnim = { startPos, startTarget, endPos, endTarget, startFov, endFov: fov, t: 0, duration };
  }

  update(dt) {
    if (this.flyAnim) {
      this.flyAnim.t += dt / this.flyAnim.duration;
      const u = Math.min(1, this.flyAnim.t);
      const ease = u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
      this.camera.position.lerpVectors(this.flyAnim.startPos, this.flyAnim.endPos, ease);
      this.orbit.target.lerpVectors(this.flyAnim.startTarget, this.flyAnim.endTarget, ease);
      this.camera.fov = this.flyAnim.startFov + (this.flyAnim.endFov - this.flyAnim.startFov) * ease;
      this.camera.updateProjectionMatrix();
      this.camera.lookAt(this.orbit.target);
      if (u >= 1) {
        const euler = new THREE.Euler().setFromQuaternion(this.camera.quaternion, 'YXZ');
        this.yaw = euler.y;
        this.pitch = euler.x;
        this.flyAnim = null;
      }
      return;
    }

    if (this.mode === 'orbit') {
      this.orbit.update();
      return;
    }

    // Walk / Fly inside passages, rooms & elevator shafts
    const spd = this.moveSpeed * (this.keys.has('ShiftLeft') || this.keys.has('ShiftRight') ? 2.8 : 1.0);
    const fwd = new THREE.Vector3(0, 0, -1).applyAxisAngle(new THREE.Vector3(0, 1, 0), this.yaw);
    const right = new THREE.Vector3(1, 0, 0).applyAxisAngle(new THREE.Vector3(0, 1, 0), this.yaw);

    let mx = this.joyMove.x;
    let mz = this.joyMove.y;
    let my = this.liftVel;
    if (this.keys.has('KeyW') || this.keys.has('ArrowUp')) mz += 1;
    if (this.keys.has('KeyS') || this.keys.has('ArrowDown')) mz -= 1;
    if (this.keys.has('KeyD') || this.keys.has('ArrowRight')) mx += 1;
    if (this.keys.has('KeyA') || this.keys.has('ArrowLeft')) mx -= 1;
    if (this.keys.has('KeyE') || this.keys.has('Space')) my += 1;
    if (this.keys.has('KeyQ') || this.keys.has('KeyC')) my -= 1;

    this.camera.position.addScaledVector(fwd, mz * spd * dt);
    this.camera.position.addScaledVector(right, mx * spd * dt);
    this.camera.position.y += my * spd * dt;
    this.camera.position.y = Math.max(-16.5, Math.min(490, this.camera.position.y));
  }
}
