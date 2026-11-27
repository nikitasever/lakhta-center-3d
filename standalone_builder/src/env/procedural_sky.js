import * as THREE from 'three';

export const TIME_PRESETS = {
  day: {
    label: 'День',
    sunAzimuthDeg: 215,
    sunElevationDeg: 38,
    sunColor: 0xfff5e4,
    sunIntensity: 2.8,
    hemiSky: 0x9ec5eb,
    hemiGround: 0x3b4852,
    hemiIntensity: 1.05,
    zenithColor: [0.16, 0.40, 0.76],
    horizonColor: [0.64, 0.77, 0.90],
    sunGlowColor: [1.0, 0.96, 0.88],
    cloudTint: [0.98, 0.99, 1.0],
    cloudShadow: [0.58, 0.66, 0.76],
    cloudDensity: 0.44,
    starIntensity: 0.0,
    fogColor: 0x95adc4,
    fogDensity: 0.000105,
    exposure: 0.94,
    envIntensity: 1.05,
    nightFactor: 0.0,
  },
  sunset: {
    label: 'Закат',
    sunAzimuthDeg: 272,
    sunElevationDeg: 8.5,
    sunColor: 0xff9b52,
    sunIntensity: 2.35,
    hemiSky: 0xd9927a,
    hemiGround: 0x262835,
    hemiIntensity: 0.82,
    zenithColor: [0.10, 0.17, 0.36],
    horizonColor: [0.88, 0.45, 0.25],
    sunGlowColor: [1.0, 0.62, 0.26],
    cloudTint: [1.0, 0.66, 0.46],
    cloudShadow: [0.28, 0.24, 0.34],
    cloudDensity: 0.46,
    starIntensity: 0.08,
    fogColor: 0x76504a,
    fogDensity: 0.000125,
    exposure: 0.92,
    envIntensity: 0.82,
    nightFactor: 0.42,
  },
  bluehour: {
    label: 'Синий час',
    sunAzimuthDeg: 288,
    sunElevationDeg: 1.5,
    sunColor: 0x6f8cc8,
    sunIntensity: 0.75,
    hemiSky: 0x41609a,
    hemiGround: 0x111824,
    hemiIntensity: 0.58,
    zenithColor: [0.032, 0.068, 0.175],
    horizonColor: [0.24, 0.32, 0.48],
    sunGlowColor: [0.95, 0.52, 0.28],
    cloudTint: [0.42, 0.48, 0.64],
    cloudShadow: [0.08, 0.12, 0.22],
    cloudDensity: 0.38,
    starIntensity: 0.45,
    fogColor: 0x1b2638,
    fogDensity: 0.00014,
    exposure: 0.90,
    envIntensity: 0.48,
    nightFactor: 0.82,
  },
  night: {
    label: 'Ночь',
    sunAzimuthDeg: 315,
    sunElevationDeg: -10,
    sunColor: 0x3b588c,
    sunIntensity: 0.08,
    hemiSky: 0x152238,
    hemiGround: 0x06080c,
    hemiIntensity: 0.16,
    zenithColor: [0.009, 0.016, 0.042],
    horizonColor: [0.036, 0.054, 0.098],
    sunGlowColor: [0.18, 0.25, 0.42],
    cloudTint: [0.08, 0.11, 0.18],
    cloudShadow: [0.015, 0.022, 0.045],
    cloudDensity: 0.30,
    starIntensity: 1.0,
    fogColor: 0x070b14,
    fogDensity: 0.00014,
    exposure: 0.88,
    envIntensity: 0.28,
    nightFactor: 1.0,
  },
};

const SKY_VERT = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_vertex>
varying vec3 vWorldDir;
void main() {
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vWorldDir = position;
  gl_Position = projectionMatrix * viewMatrix * wp;
  #include <logdepthbuf_vertex>
}
`;

const SKY_FRAG = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_fragment>
uniform vec3 uSunDir;
uniform vec3 uZenithColor;
uniform vec3 uHorizonColor;
uniform vec3 uSunGlowColor;
uniform vec3 uCloudTint;
uniform vec3 uCloudShadow;
uniform float uCloudDensity;
uniform float uStarIntensity;
uniform float uTime;

varying vec3 vWorldDir;

float hash21(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}

float noise2(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash21(i);
  float b = hash21(i + vec2(1.0, 0.0));
  float c = hash21(i + vec2(0.0, 1.0));
  float d = hash21(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
  float s = 0.0;
  float a = 0.5;
  mat2 rot = mat2(0.8, 0.6, -0.6, 0.8);
  for (int i = 0; i < 5; i++) {
    s += a * noise2(p);
    p = rot * p * 2.03;
    a *= 0.5;
  }
  return s;
}

void main() {
  vec3 d = normalize(vWorldDir);
  float y = clamp(d.y, -0.2, 1.0);
  float hFac = pow(1.0 - max(0.0, y), 2.6);
  vec3 sky = mix(uZenithColor, uHorizonColor, hFac);

  // Sun scattering & disc
  float sunCos = max(0.0, dot(d, normalize(uSunDir)));
  sky += uSunGlowColor * pow(sunCos, 8.0) * 0.35;
  sky += uSunGlowColor * pow(sunCos, 160.0) * 1.4;
  if (uSunDir.y > -0.02) {
    sky += uSunGlowColor * smoothstep(0.9993, 0.99985, dot(d, normalize(uSunDir))) * 6.0;
  }

  // Procedural Baltic cumulus clouds above horizon
  if (d.y > 0.025 && uCloudDensity > 0.01) {
    vec2 uv = d.xz / (d.y + 0.14) * 1.15 + vec2(uTime * 0.004, uTime * 0.0018);
    float n = fbm(uv);
    float cov = smoothstep(1.0 - uCloudDensity * 1.25, 0.92, n);
    float lightRim = smoothstep(0.2, 0.85, n + 0.25 * sunCos);
    vec3 cCol = mix(uCloudShadow, uCloudTint, lightRim);
    float horFade = smoothstep(0.025, 0.18, d.y);
    sky = mix(sky, cCol, cov * 0.82 * horFade);
  }

  // Crisp twilight/night stars
  if (uStarIntensity > 0.01 && d.y > 0.05) {
    vec2 suv = floor((d.xz / (d.y + 0.5)) * 280.0);
    float st = hash21(suv);
    if (st > 0.9965) {
      float tw = 0.65 + 0.35 * sin(uTime * 2.2 + st * 900.0);
      sky += vec3(0.85, 0.92, 1.0) * uStarIntensity * tw * smoothstep(0.05, 0.3, d.y);
    }
  }

  gl_FragColor = vec4(sky, 1.0);
  #include <logdepthbuf_fragment>
}
`;

export class ProceduralSkySystem {
  constructor(renderer, scene) {
    this.renderer = renderer;
    this.scene = scene;
    this.pmrem = new THREE.PMREMGenerator(renderer);
    this.pmrem.compileEquirectangularShader();
    this.envCache = new Map();

    this.uniforms = {
      uSunDir: { value: new THREE.Vector3(-0.5, 0.6, 0.6).normalize() },
      uZenithColor: { value: new THREE.Color(0.16, 0.40, 0.76) },
      uHorizonColor: { value: new THREE.Color(0.64, 0.77, 0.90) },
      uSunGlowColor: { value: new THREE.Color(1.0, 0.96, 0.88) },
      uCloudTint: { value: new THREE.Color(0.98, 0.99, 1.0) },
      uCloudShadow: { value: new THREE.Color(0.58, 0.66, 0.76) },
      uCloudDensity: { value: 0.44 },
      uStarIntensity: { value: 0.0 },
      uTime: { value: 0.0 },
    };

    this.skyMat = new THREE.ShaderMaterial({
      vertexShader: SKY_VERT,
      fragmentShader: SKY_FRAG,
      uniforms: this.uniforms,
      side: THREE.BackSide,
      depthWrite: false,
    });
    this.skyMesh = new THREE.Mesh(new THREE.SphereGeometry(90000, 48, 24), this.skyMat);
    this.skyMesh.frustumCulled = false;
    this.skyMesh.renderOrder = -10;
    this.scene.add(this.skyMesh);

    // Offscreen mini-scene for fast PMREM IBL generation
    this.iblScene = new THREE.Scene();
    this.iblSkyMesh = new THREE.Mesh(new THREE.SphereGeometry(50, 32, 16), this.skyMat);
    this.iblScene.add(this.iblSkyMesh);

    this.sunLight = new THREE.DirectionalLight(0xfff5e4, 2.8);
    this.sunLight.castShadow = true;
    this.sunLight.shadow.camera.near = 20;
    this.sunLight.shadow.camera.far = 1800;
    const sc = 420;
    this.sunLight.shadow.camera.left = -sc;
    this.sunLight.shadow.camera.right = sc;
    this.sunLight.shadow.camera.top = sc;
    this.sunLight.shadow.camera.bottom = -sc;
    this.sunLight.shadow.bias = -0.00045;
    this.sunLight.shadow.normalBias = 0.04;
    this.scene.add(this.sunLight);
    this.scene.add(this.sunLight.target);

    this.hemiLight = new THREE.HemisphereLight(0x9ec5eb, 0x3b4852, 1.05);
    this.scene.add(this.hemiLight);

    this.currentMode = 'day';
  }

  setShadowQuality(isMobile) {
    const s = isMobile ? 1024 : 2048;
    if (this.sunLight.shadow.mapSize.width !== s) {
      this.sunLight.shadow.mapSize.set(s, s);
      if (this.sunLight.shadow.map) {
        this.sunLight.shadow.map.dispose();
        this.sunLight.shadow.map = null;
      }
    }
  }

  applyTimeOfDay(mode) {
    const cfg = TIME_PRESETS[mode] || TIME_PRESETS.day;
    this.currentMode = mode;

    const az = (cfg.sunAzimuthDeg * Math.PI) / 180;
    const el = (cfg.sunElevationDeg * Math.PI) / 180;
    const sunDir = new THREE.Vector3(
      Math.cos(el) * Math.sin(az),
      Math.sin(el),
      Math.cos(el) * Math.cos(az)
    ).normalize();

    this.uniforms.uSunDir.value.copy(sunDir);
    this.uniforms.uZenithColor.value.setRGB(...cfg.zenithColor);
    this.uniforms.uHorizonColor.value.setRGB(...cfg.horizonColor);
    this.uniforms.uSunGlowColor.value.setRGB(...cfg.sunGlowColor);
    this.uniforms.uCloudTint.value.setRGB(...cfg.cloudTint);
    this.uniforms.uCloudShadow.value.setRGB(...cfg.cloudShadow);
    this.uniforms.uCloudDensity.value = cfg.cloudDensity;
    this.uniforms.uStarIntensity.value = cfg.starIntensity;

    this.sunLight.position.copy(sunDir).multiplyScalar(780);
    this.sunLight.target.position.set(0, 80, 0);
    this.sunLight.color.setHex(cfg.sunColor);
    this.sunLight.intensity = cfg.sunIntensity;
    this.sunLight.castShadow = cfg.sunElevationDeg > 0;

    this.hemiLight.color.setHex(cfg.hemiSky);
    this.hemiLight.groundColor.setHex(cfg.hemiGround);
    this.hemiLight.intensity = cfg.hemiIntensity;

    this.scene.fog = new THREE.FogExp2(cfg.fogColor, cfg.fogDensity);
    this.scene.environmentIntensity = cfg.envIntensity;
    this.renderer.toneMappingExposure = cfg.exposure;

    if (!this.envCache.has(mode)) {
      const rt = this.pmrem.fromScene(this.iblScene, 0.035);
      this.envCache.set(mode, rt.texture);
    }
    this.scene.environment = this.envCache.get(mode);
    return cfg;
  }

  update(tSec, camPos) {
    this.uniforms.uTime.value = tSec;
    this.skyMesh.position.set(camPos.x, 0, camPos.z);
  }
}
