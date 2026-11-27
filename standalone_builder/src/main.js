import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';

import { createProceduralTextureLibrary } from './textures/procedural_textures.js';
import { createMaterialLibrary } from './textures/material_library.js';
import { ProceduralSkySystem } from './env/procedural_sky.js';
import { buildTowerExterior } from './generators/tower_generator.js';
import { buildCoreShell, buildCoreShaftsAndElevators } from './generators/core_shafts_generator.js';
import { buildPodiumComplexExterior, buildComplexInteriorsSuite } from './generators/complex_interiors_generator.js';
import { buildSiteEnvironment } from './generators/environment_generator.js';
import { DualCameraController, TOUR_PRESETS } from './presets_and_controls.js';
import { StandaloneUI } from './ui.js';

class LakhtaStandaloneApp {
  constructor() {
    this.container = document.getElementById('canvas-container');
    this.uiRoot = document.getElementById('ui-root');

    this.qualityMode = 'auto';
    this.resolvedProfile = this._detectMobile() ? 'mobile' : 'desktop';
    this.stageProgress = 1.0;
    this.playingStages = false;
    this.timeOfDay = 'day';
    this.xrayMode = 'none';
    this.autoTourActive = false;
    this.autoTourTime = 0;

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(48, window.innerWidth / window.innerHeight, 0.25, 160000);
    this.camera.position.set(500, 220, 650);
    const camTarget = new THREE.Vector3(0, 195, 0);

    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      powerPreference: 'high-performance',
      logarithmicDepthBuffer: true,
    });
    this.renderer.toneMapping = THREE.AgXToneMapping;
    this.renderer.toneMappingExposure = 0.94;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.container.appendChild(this.renderer.domElement);

    this.controls = new DualCameraController(this.camera, this.renderer.domElement);
    this.controls.orbit.target.copy(camTarget);
    this.controls.orbit.update();
    this.controls._onModeChange = () => this.ui && this.ui.sync();

    this.sky = new ProceduralSkySystem(this.renderer, this.scene);
    this.tex = createProceduralTextureLibrary(this.resolvedProfile === 'mobile');
    this.mats = createMaterialLibrary(this.tex, this.resolvedProfile === 'mobile');

    // Generate core exterior architecture immediately by formulas
    this.tower = buildTowerExterior(this.mats);
    this.scene.add(this.tower.root);

    this.coreShell = buildCoreShell(this.mats);
    this.scene.add(this.coreShell);

    this.podium = buildPodiumComplexExterior(this.mats);
    this.scene.add(this.podium.group);

    this.env = buildSiteEnvironment(this.mats, this.tex, this.resolvedProfile === 'mobile');
    this.scene.add(this.env.root);

    // Lazy on-demand procedural generators (40 shafts & elevators + interior suites)
    this.coreShafts = null;
    this.interiors = null;
    this.cubeCam = null;

    this._setupPostProcessing();
    this.setQualityMode('auto');
    this.setTimeOfDay('day');
    this.setStageProgress(1.0);

    this.ui = new StandaloneUI(this.uiRoot, this);
    window.__LAKHTA_STANDALONE__ = this;

    // On desktop, pre-build shafts & interiors right after initial paint; on mobile, build lazily when requested
    if (this.resolvedProfile === 'desktop') {
      setTimeout(() => this.ensureInteriorsBuilt(), 120);
    }

    this._applyQueryParams();
    window.addEventListener('resize', () => this._onResize());
    this._lastTime = performance.now();
    this._animate();
  }

  _detectMobile() {
    return /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent) || window.innerWidth < 768;
  }

  _setupPostProcessing() {
    const rt = new THREE.WebGLRenderTarget(window.innerWidth, window.innerHeight, {
      type: THREE.HalfFloatType,
      samples: 2,
    });
    this.composer = new EffectComposer(this.renderer, rt);
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    this.bloomPass = new UnrealBloomPass(
      new THREE.Vector2(window.innerWidth, window.innerHeight),
      0.34,
      0.55,
      1.05
    );
    this.composer.addPass(this.bloomPass);
    this.composer.addPass(new OutputPass());
  }

  setQualityMode(mode) {
    this.qualityMode = mode;
    this.resolvedProfile = mode === 'auto' ? (this._detectMobile() ? 'mobile' : 'desktop') : mode;
    const isMob = this.resolvedProfile === 'mobile';
    const dpr = Math.min(window.devicePixelRatio || 1, isMob ? 1.5 : 2.0);
    this.renderer.setPixelRatio(dpr);
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    if (this.composer) {
      this.composer.setPixelRatio(dpr);
      this.composer.setSize(window.innerWidth, window.innerHeight);
    }
    this.sky.setShadowQuality(isMob);
    this.mats.facadeGlass.clearcoat = isMob ? 0.5 : 0.95;
  }

  ensureInteriorsBuilt() {
    if (this.coreShafts && this.interiors) return;
    const dot = document.getElementById('ui-status-dot');
    if (dot) dot.classList.add('busy');

    if (!this.coreShafts) {
      this.coreShafts = buildCoreShaftsAndElevators(this.mats);
      this.scene.add(this.coreShafts.group);
    }
    if (!this.interiors) {
      this.interiors = buildComplexInteriorsSuite(this.mats);
      this.scene.add(this.interiors);
    }
    this.interiors.visible = this.stageProgress >= 0.45;
    if (this.interiors.userData.upperGroup) {
      this.interiors.userData.upperGroup.visible = this.stageProgress >= 0.72;
    }
    if (!this.cubeCam && this.resolvedProfile === 'desktop') {
      const rt = new THREE.WebGLCubeRenderTarget(256, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
      this.cubeCam = new THREE.CubeCamera(1.0, 600, rt);
      this.cubeCam.position.copy(this.podium.plSphere.position);
      this.scene.add(this.cubeCam);
      this.mats.planetariumMirror.envMap = rt.texture;
      this.podium.plSphere.visible = false;
      this.cubeCam.update(this.renderer, this.scene);
      this.podium.plSphere.visible = true;
    }

    if (dot) dot.classList.remove('busy');
    this.setXRayMode(this.xrayMode);
  }

  getStageInfo(p = this.stageProgress) {
    if (p < 0.18) return { stage: 1, year: '2012–2015', label: 'Фундамент и котлован' };
    if (p < 0.42) return { stage: 2, year: '2015–2016', label: 'Ядро B80, колонны и краны' };
    if (p < 0.72) return { stage: 3, year: '2016–2017', label: 'Остекление, аутригеры и МФЗ' };
    if (p < 0.92) return { stage: 4, year: '2017–2018', label: 'Корона и шпиль +462 м' };
    return { stage: 5, year: '2018–2025', label: 'Завершение и подсветка' };
  }

  setStageProgress(p) {
    this.stageProgress = Math.max(0, Math.min(1, p));
    const u = this.stageProgress;

    const coreH = u < 0.18 ? 0 : Math.min(378, ((u - 0.18) / 0.58) * 378);
    const colH = u < 0.20 ? 0 : Math.min(378, ((u - 0.20) / 0.56) * 378);
    const slabH = u < 0.22 ? 0 : Math.min(362, ((u - 0.22) / 0.55) * 362);
    const facH = u < 0.42 ? -10 : Math.min(378, ((u - 0.42) / 0.36) * 378);

    this.mats.clipUniforms.clipCore.value = coreH;
    this.mats.clipUniforms.clipColumns.value = colH;
    this.mats.clipUniforms.clipSlabs.value = slabH;
    this.mats.clipUniforms.clipFacade.value = facH;

    this.tower.foundationGroup.visible = u < 0.50;
    this.tower.spireGroup.visible = u >= 0.72;
    this.tower.outriggersGroup.visible = u >= 0.45;
    this.tower.cranesGroup.visible = u >= 0.18 && u < 0.92;
    if (this.tower.cranesGroup.visible) {
      const climbY = Math.max(12, Math.min(388, coreH + 6));
      for (const c of this.tower.craneInstances) c.rig.position.y = climbY;
      this.tower.acsGroup.position.y = Math.max(4, coreH - 4);
    }

    const showComplex = u >= 0.45;
    this.podium.group.visible = showComplex;
    this.env.stage3Group.visible = showComplex;
    this.env.kz2Group.visible = showComplex;
    this.env.pitCapMesh.visible = showComplex;
    if (this.interiors) {
      this.interiors.visible = showComplex;
      if (this.interiors.userData.upperGroup) {
        this.interiors.userData.upperGroup.visible = u >= 0.72;
      }
    }

    this.setXRayMode(this.xrayMode);
  }

  setTimeOfDay(mode) {
    this.timeOfDay = mode;
    const cfg = this.sky.applyTimeOfDay(mode);
    const nf = cfg.nightFactor;

    this.mats.waterUniforms.uSunDir.value.copy(this.sky.uniforms.uSunDir.value);
    this.mats.waterUniforms.uSkyHorizon.value.setRGB(...cfg.horizonColor);
    this.mats.waterUniforms.uSunColor.value.setRGB(...cfg.sunGlowColor);
    this.mats.waterUniforms.uNightFactor.value = nf;

    this.mats.ledRibbon.emissiveIntensity = nf * 3.2;
    this.mats.spireGlow.emissiveIntensity = nf * 3.4;
    this.mats.facadeGlass.emissiveIntensity = nf * 0.28;
    this.mats.mfbCurtainWall.emissiveIntensity = nf * 0.14;
    this.mats.cityHighrise.emissiveIntensity = nf * 0.45;
    this.mats.cityCottage.emissiveIntensity = nf * 0.10;
    this.mats.gazpromCyan.emissiveIntensity = nf * 1.85;
  }

  setXRayMode(mode) {
    this.xrayMode = mode;
    if (mode !== 'none') this.ensureInteriorsBuilt();

    const u = this.stageProgress;
    this.tower.facadeGroup.visible = u >= 0.42 && (mode === 'none' || mode === 'core');
    this.tower.slabsGroup.visible = u >= 0.22 && (mode === 'none' || mode === 'facade');
    this.coreShell.visible = u >= 0.18 && (mode === 'none' || mode === 'facade');

    if (mode === 'facade') {
      this.mats.facadeGlass.opacity = 0.20;
    } else {
      this.mats.facadeGlass.opacity = this.resolvedProfile === 'mobile' ? 0.72 : 0.66;
    }
    if (this.coreShafts) {
      this.coreShafts.group.visible = (u >= 0.88) || (mode !== 'none' && u >= 0.18);
    }
  }

  focusPreset(id) {
    const p = TOUR_PRESETS.find((x) => x.id === id);
    if (!p) return;
    if (p.interior) this.ensureInteriorsBuilt();
    if (typeof p.stage === 'number') this.setStageProgress(p.stage);
    if (p.xray) this.setXRayMode(p.xray);
    else if (p.interior) this.setXRayMode('none');
    if (p.mode) this.controls.setMode(p.mode);
    else this.controls.setMode('orbit');
    this.controls.flyTo(p.pos, p.target, p.fov || 48, 1.05);
  }

  toggleAutoTour() {
    this.autoTourActive = !this.autoTourActive;
    if (this.autoTourActive) {
      this.ensureInteriorsBuilt();
      this.autoTourTime = 0;
      this.controls.setMode('orbit');
    }
  }

  _applyQueryParams() {
    const sp = new URLSearchParams(window.location.search);
    if (sp.has('quality')) this.setQualityMode(sp.get('quality'));
    if (sp.has('stage')) this.setStageProgress(Number(sp.get('stage')));
    if (sp.has('time')) this.setTimeOfDay(sp.get('time'));
    if (sp.has('xray')) this.setXRayMode(sp.get('xray'));
    if (sp.has('preset')) {
      const p = TOUR_PRESETS.find((x) => x.id === sp.get('preset'));
      if (p) {
        if (p.interior) this.ensureInteriorsBuilt();
        if (typeof p.stage === 'number' && !sp.has('stage')) this.setStageProgress(p.stage);
        if (p.xray && !sp.has('xray')) this.setXRayMode(p.xray);
        this.camera.position.set(...p.pos);
        this.controls.orbit.target.set(...p.target);
        this.camera.fov = p.fov || 48;
        this.camera.updateProjectionMatrix();
        this.camera.lookAt(this.controls.orbit.target);
        if (p.mode) this.controls.setMode(p.mode);
      }
    }
    if (sp.has('mode')) this.controls.setMode(sp.get('mode'));
    this.ui.sync();
  }

  _onResize() {
    const w = window.innerWidth, h = window.innerHeight;
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h);
    if (this.composer) this.composer.setSize(w, h);
    this.ui.sync();
  }

  _animate() {
    requestAnimationFrame(() => this._animate());
    const now = performance.now();
    const dt = Math.min(0.05, (now - this._lastTime) / 1000);
    this._lastTime = now;
    const tSec = now * 0.001;

    if (this.playingStages) {
      this.setStageProgress(this.stageProgress + dt * 0.065);
      if (this.stageProgress >= 1.0) this.playingStages = false;
      this.ui.sync();
    }

    if (this.autoTourActive) {
      this.autoTourTime = (this.autoTourTime + dt) % 60.0;
      const u = this.autoTourTime / 60.0;
      if (u < 0.45) {
        const ang = u * Math.PI * 3.0;
        const r = 360 - u * 120;
        this.camera.position.set(Math.cos(ang) * r, 55 + u * 620, Math.sin(ang) * r);
        this.controls.orbit.target.set(0, 60 + u * 420, 0);
        this.setStageProgress(Math.min(1, u / 0.42));
      } else if (u < 0.72) {
        this.setStageProgress(1.0);
        const k = (u - 0.45) / 0.27;
        this.camera.position.set(-112 + k * 24, 5.2 + k * 4, -7 - k * 14);
        this.controls.orbit.target.set(-90, 17, -14);
      } else {
        const k = (u - 0.72) / 0.28;
        if (k > 0.35 && this.timeOfDay !== 'night') this.setTimeOfDay('night');
        else if (k <= 0.35 && this.timeOfDay !== 'sunset') this.setTimeOfDay('sunset');
        const ang = k * Math.PI * 1.4;
        this.camera.position.set(Math.cos(ang) * 520, 185, Math.sin(ang) * 520);
        this.controls.orbit.target.set(0, 170, 0);
      }
      this.ui.sync();
    }

    this.controls.update(dt);
    this.mats.waterUniforms.uTime.value = tSec;
    this.sky.update(tSec, this.camera.position);

    // Animate cranes slewing
    if (this.tower.cranesGroup.visible) {
      for (const c of this.tower.craneInstances) {
        c.slewPivot.rotation.y = c.baseAngle + Math.sin(tSec * 0.35 + c.baseAngle) * 0.65;
      }
    }

    // Blink aviation beacons
    const blink = Math.sin(tSec * 4.2) > 0.25 ? 2.6 : 0.15;
    this.mats.beaconRed.emissiveIntensity = blink;

    // Animate all 40 elevators, counterweights & dynamic hoist ropes
    if (this.coreShafts && this.coreShafts.group.visible) {
      for (const el of this.coreShafts.elevators) {
        const s = 0.5 + 0.5 * Math.sin(tSec * el.speed + el.phase);
        const cabY = el.yMin + s * (el.yMax - el.yMin);
        const cwtY = el.yMax - s * (el.yMax - el.yMin);
        el.cabGroup.position.y = cabY;
        el.cwt.position.y = cwtY;

        const cabLen = Math.max(0.5, el.mrY - (cabY + el.cabHalfH));
        el.ropeCab.scale.y = cabLen;
        el.ropeCab.position.y = cabY + el.cabHalfH + cabLen * 0.5;

        const cwtLen = Math.max(0.5, el.mrY - (cwtY + 1.3));
        el.ropeCwt.scale.y = cwtLen;
        el.ropeCwt.position.y = cwtY + 1.3 + cwtLen * 0.5;
      }
    }

    // Wind-flutter Park 300-letiya flags
    this.env.flagMeshes.forEach((fm, idx) => {
      fm.rotation.y = 0.35 + Math.sin(tSec * 2.1 + idx) * 0.14;
    });

    if (this.resolvedProfile === 'desktop' && this.composer) {
      this.composer.render();
    } else {
      this.renderer.render(this.scene, this.camera);
    }
  }
}

new LakhtaStandaloneApp();
