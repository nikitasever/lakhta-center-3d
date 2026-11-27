import * as THREE from 'three';
import { SITE_DATA } from '../data/site_data.js';

function hash2(x, y) {
  const n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123;
  return n - Math.floor(n);
}

function makeCanvas(w, h, drawFn) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const ctx = c.getContext('2d');
  drawFn(ctx, w, h);
  return c;
}

function toTex(canvas, { repeatX = 1, repeatY = 1, srgb = true, anisotropy = 8 } = {}) {
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.anisotropy = anisotropy;
  tex.needsUpdate = true;
  return tex;
}

export function createProceduralTextureLibrary(isMobile = false) {
  const sz = isMobile ? 512 : 1024;
  const aniso = isMobile ? 4 : 12;

  // 1. Josef Gartner Cold-Bent Curtain Wall Glass (Mullions + Spandrels + Pillow Ripple)
  // Tile = 8 bays wide x 8 floors tall -> repeatX=17.5 (140 bays), repeatY=11.25 (90 floors)
  const facadeColor = toTex(makeCanvas(sz, sz, (ctx, w, h) => {
    ctx.fillStyle = '#87acc4';
    ctx.fillRect(0, 0, w, h);

    const bays = 8;
    const rows = 8;
    const bw = w / bays;
    const rh = h / rows;
    for (let r = 0; r < rows; r++) {
      for (let i = 0; i < bays; i++) {
        const y0 = r * rh;
        const g = ctx.createLinearGradient(0, y0, 0, y0 + rh * 0.80);
        const tint = Math.floor((hash2(i, r * 3.1) - 0.5) * 14);
        g.addColorStop(0.0, `rgb(${155 + tint},${192 + tint},${218 + tint})`);
        g.addColorStop(0.55, `rgb(${124 + tint},${164 + tint},${194 + tint})`);
        g.addColorStop(1.0, `rgb(${108 + tint},${146 + tint},${176 + tint})`);
        ctx.fillStyle = g;
        ctx.fillRect(i * bw + 2, y0 + 1, bw - 3, rh * 0.80);
        // Crisp dark vertical mullion
        ctx.fillStyle = '#1f2830';
        ctx.fillRect(i * bw, y0, Math.max(2, w * 0.0035), rh);
      }
      // Titanium horizontal floor spandrel band
      ctx.fillStyle = '#33404b';
      ctx.fillRect(0, r * rh + rh * 0.80, w, rh * 0.20);
      ctx.fillStyle = '#8ca1b2';
      ctx.fillRect(0, r * rh + rh * 0.80, w, Math.max(1.5, h * 0.003));
    }
  }), { repeatX: 17.5, repeatY: 11.25, srgb: true, anisotropy: aniso });

  const facadeBump = toTex(makeCanvas(sz / 2, sz / 2, (ctx, w, h) => {
    ctx.fillStyle = '#808080';
    ctx.fillRect(0, 0, w, h);
    const bays = 8, rows = 8;
    const bw = w / bays, rh = h / rows;
    for (let r = 0; r < rows; r++) {
      for (let i = 0; i < bays; i++) {
        const g = ctx.createRadialGradient(i * bw + bw * 0.5, r * rh + rh * 0.4, bw * 0.06, i * bw + bw * 0.5, r * rh + rh * 0.4, bw * 0.6);
        g.addColorStop(0, '#a0a0a0');
        g.addColorStop(1, '#707070');
        ctx.fillStyle = g;
        ctx.fillRect(i * bw + 2, r * rh + 1, bw - 3, rh * 0.78);
        ctx.fillStyle = '#303030';
        ctx.fillRect(i * bw, r * rh, 2, rh);
      }
      ctx.fillStyle = '#484848';
      ctx.fillRect(0, r * rh + rh * 0.80, w, rh * 0.20);
    }
  }), { repeatX: 17.5, repeatY: 11.25, srgb: false, anisotropy: aniso });

  // Warm interior window emissive texture for tower dusk/night
  const towerNightEmissive = toTex(makeCanvas(sz / 2, sz / 2, (ctx, w, h) => {
    ctx.fillStyle = '#000000';
    ctx.fillRect(0, 0, w, h);
    const bays = 16;
    const rows = 8;
    const bw = w / bays;
    const rh = h / rows;
    for (let r = 0; r < rows; r++) {
      for (let i = 0; i < bays; i++) {
        const rnd = hash2(i + r * 17, r * 31.7);
        if (rnd > 0.62) {
          const lum = Math.floor(70 + 95 * ((rnd - 0.62) / 0.38));
          ctx.fillStyle = `rgb(${lum}, ${Math.floor(lum * 0.78)}, ${Math.floor(lum * 0.50)})`;
          ctx.fillRect(i * bw + 2, r * rh + 3, bw - 4, rh * 0.52);
        }
      }
    }
  }), { repeatX: 6, repeatY: 16, srgb: true, anisotropy: aniso });

  // 2. B80 Architectural Concrete (Formwork panels & tie-rod cone holes)
  const concreteTex = toTex(makeCanvas(sz, sz, (ctx, w, h) => {
    ctx.fillStyle = '#8b9094';
    ctx.fillRect(0, 0, w, h);
    const cols = 4, rows = 4;
    const pw = w / cols, ph = h / rows;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const v = Math.floor(132 + (hash2(c, r) - 0.5) * 18);
        ctx.fillStyle = `rgb(${v},${v + 2},${v + 4})`;
        ctx.fillRect(c * pw + 1, r * ph + 1, pw - 2, ph - 2);
        // Subtle mottled grain
        for (let k = 0; k < 220; k++) {
          const gx = c * pw + hash2(k, c * 7 + r) * pw;
          const gy = r * ph + hash2(r * 13 + k, c) * ph;
          const dv = hash2(gx, gy) > 0.5 ? 255 : 0;
          ctx.fillStyle = `rgba(${dv},${dv},${dv},0.035)`;
          ctx.fillRect(gx, gy, 3, 3);
        }
        // Formwork tie holes
        ctx.fillStyle = 'rgba(40,44,48,0.45)';
        for (const ox of [0.22, 0.78]) {
          for (const oy of [0.25, 0.75]) {
            ctx.beginPath();
            ctx.arc(c * pw + pw * ox, r * ph + ph * oy, Math.max(2, w * 0.0045), 0, Math.PI * 2);
            ctx.fill();
          }
        }
      }
    }
  }), { repeatX: 6, repeatY: 18, srgb: true, anisotropy: aniso });

  // 3. St. Petersburg Rapakivi Granite & Radial Plaza Paving (UVs are already meter*0.04 = 25m/tile)
  const graniteTex = toTex(makeCanvas(sz, sz, (ctx, w, h) => {
    ctx.fillStyle = '#c8c4bc';
    ctx.fillRect(0, 0, w, h);
    const cells = 10;
    const cw = w / cells;
    for (let y = 0; y < cells; y++) {
      for (let x = 0; x < cells; x++) {
        const tone = Math.floor(194 + (hash2(x * 3, y * 5) - 0.5) * 16);
        ctx.fillStyle = `rgb(${tone + 2},${tone},${tone - 4})`;
        ctx.fillRect(x * cw + 1.5, y * cw + 1.5, cw - 3, cw - 3);
      }
    }
    for (let i = 0; i < (isMobile ? 3000 : 7500); i++) {
      const px = hash2(i, 1.3) * w;
      const py = hash2(2.7, i) * h;
      const r = 1 + hash2(i, i * 0.3) * 2.0;
      const sel = hash2(px, py);
      ctx.fillStyle = sel > 0.68 ? 'rgba(242,238,232,0.34)' : (sel < 0.25 ? 'rgba(92,88,84,0.22)' : 'rgba(175,152,142,0.20)');
      ctx.fillRect(px, py, r, r);
    }
  }), { repeatX: 1, repeatY: 1, srgb: true, anisotropy: aniso });

  // 4. Atrium Honed Terrazzo
  const terrazzoTex = toTex(makeCanvas(sz / 2, sz / 2, (ctx, w, h) => {
    ctx.fillStyle = '#dcdad5';
    ctx.fillRect(0, 0, w, h);
    for (let i = 0; i < 2400; i++) {
      const px = hash2(i, 4.1) * w;
      const py = hash2(7.9, i) * h;
      const s = 1.5 + hash2(px, py) * 3.5;
      const c = hash2(i * 0.7, py);
      ctx.fillStyle = c > 0.7 ? '#8c8a84' : (c > 0.35 ? '#b8b4ac' : '#f2f0eb');
      ctx.fillRect(px, py, s, s * 0.8);
    }
  }), { repeatX: 16, repeatY: 16, srgb: true, anisotropy: aniso });

  // 5. Warm Oak Treads / Acoustic Wood Slats
  const woodTex = toTex(makeCanvas(sz / 2, sz / 2, (ctx, w, h) => {
    ctx.fillStyle = '#9a714c';
    ctx.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y += 2) {
      const n = Math.sin(y * 0.14 + hash2(y, 1.2) * 3.0) * 14;
      const r = Math.min(255, Math.max(0, 152 + n));
      const g = Math.min(255, Math.max(0, 110 + n * 0.75));
      const b = Math.min(255, Math.max(0, 72 + n * 0.5));
      ctx.fillStyle = `rgb(${r | 0},${g | 0},${b | 0})`;
      ctx.fillRect(0, y, w, 2);
    }
    ctx.fillStyle = 'rgba(35,20,10,0.35)';
    for (let x = 0; x < w; x += w / 16) ctx.fillRect(x, 0, 2, h);
  }), { repeatX: 4, repeatY: 4, srgb: true, anisotropy: aniso });

  // 6. Primorsky Residential District Day Albedo + Night Lit Windows (crisp porcelain/brick bays)
  const cityColor = toTex(makeCanvas(sz / 2, sz / 2, (ctx, w, h) => {
    ctx.fillStyle = '#d4cec6';
    ctx.fillRect(0, 0, w, h);
    const cols = 10, rows = 12;
    const cw = w / cols, rh = h / rows;
    for (let r = 0; r < rows; r++) {
      ctx.fillStyle = r % 3 === 0 ? '#bcb5ac' : '#dbd5cd';
      ctx.fillRect(0, r * rh, w, rh * 0.28);
      for (let c = 0; c < cols; c++) {
        ctx.fillStyle = '#273848';
        ctx.fillRect(c * cw + 3, r * rh + rh * 0.28, cw - 6, rh * 0.60);
        ctx.fillStyle = '#6f8598';
        ctx.fillRect(c * cw + 4, r * rh + rh * 0.31, cw - 8, rh * 0.16);
      }
    }
  }), { repeatX: 2, repeatY: 4, srgb: true, anisotropy: aniso });

  const cityNightEmissive = toTex(makeCanvas(sz / 2, sz / 2, (ctx, w, h) => {
    ctx.fillStyle = '#000000';
    ctx.fillRect(0, 0, w, h);
    const cols = 10, rows = 12;
    const cw = w / cols, rh = h / rows;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const rnd = hash2(c * 11 + r, r * 29 + c);
        if (rnd > 0.58) {
          const warm = rnd > 0.72;
          ctx.fillStyle = warm ? '#ffcf88' : '#b7d6f5';
          ctx.fillRect(c * cw + 4, r * rh + rh * 0.30, cw - 8, rh * 0.54);
        }
      }
    }
  }), { repeatX: 2, repeatY: 4, srgb: true, anisotropy: aniso });

  // 7. Crane Hazard Stripes
  const hazardTex = toTex(makeCanvas(256, 256, (ctx, w, h) => {
    ctx.fillStyle = '#f2b705';
    ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = '#181a1c';
    for (let i = -h; i < w + h; i += 48) {
      ctx.beginPath();
      ctx.moveTo(i, 0); ctx.lineTo(i + 24, 0);
      ctx.lineTo(i + 24 - h, h); ctx.lineTo(i - h, h);
      ctx.closePath(); ctx.fill();
    }
  }), { repeatX: 2, repeatY: 2, srgb: true, anisotropy: aniso });

  // 8. Historic 3 Flags (Russia, USSR, Russian Empire)
  const makeFlag = (draw) => {
    const tex = toTex(makeCanvas(256, 160, draw), { repeatX: 1, repeatY: 1, srgb: true, anisotropy: 4 });
    tex.wrapS = THREE.ClampToEdgeWrapping;
    tex.wrapT = THREE.ClampToEdgeWrapping;
    return tex;
  };
  const flagRussia = makeFlag((ctx, w, h) => {
    ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, w, h / 3);
    ctx.fillStyle = '#0039a6'; ctx.fillRect(0, h / 3, w, h / 3);
    ctx.fillStyle = '#d52b1e'; ctx.fillRect(0, (2 * h) / 3, w, h / 3);
  });
  const flagUSSR = makeFlag((ctx, w, h) => {
    ctx.fillStyle = '#cc1111'; ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = '#ffd230';
    ctx.beginPath(); ctx.arc(46, 36, 14, 0.3, Math.PI * 1.7); ctx.lineWidth = 4; ctx.strokeStyle = '#ffd230'; ctx.stroke();
    ctx.fillRect(38, 32, 16, 4);
  });
  const flagEmpire = makeFlag((ctx, w, h) => {
    ctx.fillStyle = '#111111'; ctx.fillRect(0, 0, w, h / 3);
    ctx.fillStyle = '#f2be1a'; ctx.fillRect(0, h / 3, w, h / 3);
    ctx.fillStyle = '#ffffff'; ctx.fillRect(0, (2 * h) / 3, w, h / 3);
  });

  // 9. Embedded Satellite Orthophotos from compact WebP Data-URIs
  const loader = new THREE.TextureLoader();
  const ortho18Tex = loader.load(SITE_DATA.ortho18.uri);
  ortho18Tex.colorSpace = THREE.SRGBColorSpace;
  ortho18Tex.anisotropy = aniso;

  const ortho16Tex = loader.load(SITE_DATA.ortho16.uri);
  ortho16Tex.colorSpace = THREE.SRGBColorSpace;
  ortho16Tex.anisotropy = aniso;

  return {
    facadeColor,
    facadeBump,
    towerNightEmissive,
    concreteTex,
    graniteTex,
    terrazzoTex,
    woodTex,
    cityColor,
    cityNightEmissive,
    hazardTex,
    flagRussia,
    flagUSSR,
    flagEmpire,
    ortho18Tex,
    ortho16Tex,
  };
}
