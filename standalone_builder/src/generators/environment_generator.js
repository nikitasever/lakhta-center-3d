import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { SITE_DATA } from '../data/site_data.js';
import { buildExtrudedPolyGeo, buildFlatPolyGeo, makeBoxInBl, makeStrutBetweenBl, to3 } from '../utils/math_core.js';

function safeMerge(geos) {
  const valid = geos.filter(Boolean).map((g) => (g.index ? g.toNonIndexed() : g));
  if (!valid.length) return null;
  const merged = mergeGeometries(valid, false);
  for (const g of valid) g.dispose();
  return merged;
}

const PENINSULA_POLY = [
  [-437.0, -173.0], [-432.0, -140.0], [-361.0, -129.0], [-195.0, -130.0],
  [-25.0, -131.5], [60.5, -131.5], [114.0, -149.0], [176.9, -167.8],
  [207.9, -140.2], [206.3, -125.0], [215.4, 67.0], [235.5, 129.4],
  [246.1, 143.3], [195.0, 195.0], [140.0, 185.0], [52.7, 172.2],
  [-35.0, 192.0], [-230.0, 208.0], [-437.0, 218.0],
];

const KZ2_OUTER_POLY = [
  [-276.24, 45.02], [-473.21, 74.22], [-494.42, 76.24], [-511.66, 72.75],
  [-523.89, 66.07], [-533.44, 54.60], [-539.45, 36.34], [-538.73, -76.59],
  [-413.38, -69.35], [-419.26, -25.32], [-418.36, -19.50], [-414.92, -15.02],
  [-407.87, -11.27], [-293.43, -15.48],
];

const HARBOR_COAST_PTS = [
  [-952.96, -8.96], [-925.55, -26.49], [-905.43, -44.83], [-890.47, -68.71],
  [-890.55, -78.83], [-892.16, -100.30], [-895.50, -100.49], [-901.36, -115.99],
  [-966.64, -392.84], [-967.24, -408.98], [-963.65, -416.76], [-958.85, -425.73],
  [-947.48, -436.49], [-667.19, -502.27], [-655.81, -503.17], [-644.88, -498.52],
  [-635.75, -491.06], [-628.11, -475.51], [-600.41, -360.11], [-593.15, -361.82],
  [-591.13, -349.11], [-591.72, -340.44], [-594.42, -332.96], [-600.56, -327.22],
  [-608.70, -325.09], [-614.95, -325.30], [-621.30, -327.82], [-628.11, -334.09],
  [-632.12, -341.44], [-658.48, -454.62], [-833.60, -412.41], [-890.25, -398.76],
  [-830.45, -142.57], [-699.15, -173.69], [-710.68, -223.13], [-633.38, -241.12],
  [-637.51, -260.43], [-629.98, -260.32], [-623.36, -257.55], [-619.47, -251.98],
  [-606.02, -166.79], [-596.05, -168.71], [-575.89, -171.32], [-570.01, -168.83],
  [-565.92, -166.09], [-562.98, -163.53], [-559.08, -161.07], [-545.40, -156.31],
  [-503.76, -148.57], [-477.47, -177.62], [-451.58, -173.47], [-437.29, -173.19],
];

export function buildSiteEnvironment(mats, tex, isMobile = false) {
  const root = new THREE.Group();
  root.name = 'Lakhta_Environment_And_City';

  // ---------------------------------------------------------------------------
  // 1. GULF OF FINLAND BALTIC SEA (Animated GLSL Water Plane)
  // ---------------------------------------------------------------------------
  const waterGeo = new THREE.CircleGeometry(95000, 64);
  waterGeo.rotateX(-Math.PI / 2);
  const waterMesh = new THREE.Mesh(waterGeo, mats.waterMat);
  waterMesh.position.y = -0.60;
  waterMesh.name = 'Gulf_Of_Finland_Water';
  root.add(waterMesh);

  // ---------------------------------------------------------------------------
  // 2. PENINSULA SATELLITE ORTHO + GRANITE SEAWALL + 3D PLAZA + AMPHITHEATER
  // ---------------------------------------------------------------------------
  const pitHole = [];
  for (let i = 0; i < 40; i++) {
    const th = (i / 40) * Math.PI * 2;
    const phi = (th % ((Math.PI * 2) / 5)) - Math.PI / 5;
    const r = (38.2 * Math.cos(Math.PI / 5)) / Math.cos(phi);
    pitHole.push([r * Math.cos(th), r * Math.sin(th)]);
  }
  const penGeo = buildExtrudedPolyGeo(PENINSULA_POLY, -2.8, 0.02, [pitHole]);
  // Re-map UVs to exact ortho18 bounds
  const b18 = SITE_DATA.ortho18.bounds;
  const posAttr = penGeo.attributes.position;
  const uvArr = new Float32Array(posAttr.count * 2);
  for (let i = 0; i < posAttr.count; i++) {
    const x = posAttr.getX(i);
    const yBl = -posAttr.getZ(i);
    uvArr[i * 2] = (x - b18.x_min) / (b18.x_max - b18.x_min);
    uvArr[i * 2 + 1] = (yBl - b18.y_min) / (b18.y_max - b18.y_min);
  }
  penGeo.setAttribute('uv', new THREE.BufferAttribute(uvArr, 2));
  const penOrthoMat = new THREE.MeshStandardMaterial({
    map: tex.ortho18Tex,
    roughness: 0.88,
    metalness: 0.02,
  });
  const penMesh = new THREE.Mesh(penGeo, penOrthoMat);
  penMesh.receiveShadow = true;
  root.add(penMesh);

  // Pit Cap Deck (shown Stage 3+)
  const pitCapGeo = buildFlatPolyGeo(
    pitHole.map(([x, y]) => [x * 1.02, y * 1.02]),
    0.075,
    [Array.from({ length: 16 }, (_, i) => [12.8 * Math.cos((i / 16) * Math.PI * 2), 12.8 * Math.sin((i / 16) * Math.PI * 2)])]
  );
  const pitCapMesh = new THREE.Mesh(pitCapGeo, mats.granitePlaza);
  pitCapMesh.receiveShadow = true;
  pitCapMesh.name = 'Lakhta_Plaza_Pit_Cap';
  root.add(pitCapMesh);

  const stage3Group = new THREE.Group();
  stage3Group.name = 'Lakhta_Peninsula_Stage3';

  // Crisp 3D Granite Plaza Paving & Radial Rings (pure upward normals, zero edge shadow artifacts)
  const plazaPaveGeo = buildFlatPolyGeo(PENINSULA_POLY, 0.068, [pitHole]);
  const plazaPaveMesh = new THREE.Mesh(plazaPaveGeo, mats.granitePlaza);
  plazaPaveMesh.receiveShadow = true;
  stage3Group.add(plazaPaveMesh);

  // Dark granite concentric promenade rings around Tower
  for (const [rIn, rOut] of [[42, 44], [64, 66.5], [90, 92.5]]) {
    const ringGeo = new THREE.RingGeometry(rIn, rOut, 48);
    ringGeo.rotateX(-Math.PI / 2);
    ringGeo.translate(0, 0.08, 0);
    stage3Group.add(new THREE.Mesh(ringGeo, mats.graniteDark));
  }

  // Granite Embankment Seawall & Balustrade + Waterfront Steps
  const seawallGeos = [], balGeos = [], stepLedGeos = [], lawnGeos = [];
  for (let i = 0; i < 12; i++) {
    const a = PENINSULA_POLY[i];
    const b = PENINSULA_POLY[i + 1];
    seawallGeos.push(makeStrutBetweenBl([a[0], a[1], 0.45], [b[0], b[1], 0.45], 0.45, 4));
    balGeos.push(makeStrutBetweenBl([a[0], a[1], 1.55], [b[0], b[1], 1.55], 0.08, 4));
    if (i < 9) {
      stepLedGeos.push(makeStrutBetweenBl([a[0], a[1], -0.2], [b[0], b[1], -0.2], 0.12, 4));
    }
  }
  // Manicured lawn zones on peninsula plaza
  for (const [lx, ly, lw, ld, rot] of [
    [-40, -108, 34, 20, 0.05],
    [45, -105, 38, 18, -0.1],
    [138, -112, 42, 22, -0.28],
    [-165, -108, 55, 20, 0.02],
  ]) {
    lawnGeos.push(makeBoxInBl(lx, ly, 0.14, lw, ld, 0.18, rot));
  }
  // Waterfront Amphitheater (South of Tower at X=-8, Y=-96)
  const amphGeos = [];
  for (let tier = 0; tier < 7; tier++) {
    const r = 14 + tier * 2.4;
    const h = 0.25 + tier * 0.42;
    const arc = new THREE.CylinderGeometry(r + 1.1, r + 1.1, h, 24, 1, false, Math.PI * 0.15, Math.PI * 0.7);
    arc.translate(-8.0, h * 0.5, 96.0);
    amphGeos.push(arc);
  }
  stage3Group.add(new THREE.Mesh(safeMerge(seawallGeos), mats.graniteDark));
  stage3Group.add(new THREE.Mesh(safeMerge(balGeos), mats.brushedStainless));
  stage3Group.add(new THREE.Mesh(safeMerge(stepLedGeos), mats.ledRibbon));
  stage3Group.add(new THREE.Mesh(safeMerge(lawnGeos), mats.lawnGreen));
  stage3Group.add(new THREE.Mesh(safeMerge(amphGeos), mats.granitePlaza));
  root.add(stage3Group);

  // ---------------------------------------------------------------------------
  // 3. KZ-2 OFFICE COMPLEX, VIADUCT TEARDROP & NW BREAKWATER MARINA
  // ---------------------------------------------------------------------------
  const kz2Group = new THREE.Group();
  kz2Group.name = 'Lakhta_KZ2_And_Harbor';
  const kz2BodyGeo = buildExtrudedPolyGeo(KZ2_OUTER_POLY, 0.0, 47.6);
  const kz2Mesh = new THREE.Mesh(kz2BodyGeo, mats.mfbCurtainWall);
  kz2Mesh.castShadow = true;
  kz2Mesh.receiveShadow = true;
  kz2Group.add(kz2Mesh);

  // KZ-2 Roof & Skylight Diagrid Frame + Titanium Fascia
  const kz2RoofGeo = buildExtrudedPolyGeo(KZ2_OUTER_POLY, 47.2, 48.2);
  kz2Group.add(new THREE.Mesh(kz2RoofGeo, mats.podiumTitanium));
  for (const [sx, sy, rot] of [[-380, 32, -0.14], [-485, 25, 0.35], [-475, -35, -0.1]]) {
    kz2Group.add(new THREE.Mesh(makeBoxInBl(sx, sy, 48.35, 110, 14, 0.45, rot), mats.atriumGlass));
    kz2Group.add(new THREE.Mesh(makeBoxInBl(sx, sy, 48.45, 110, 1.2, 0.55, rot), mats.brushedStainless));
  }

  // Viaduct Overpass + Three Bobylka Bridges connecting Peninsula to Mainland
  const viaductGeo = makeBoxInBl(-260.0, 70.0, 6.2, 11.5, 340.0, 1.4);
  kz2Group.add(new THREE.Mesh(viaductGeo, mats.concreteFoundation));
  const bridges = [
    makeBoxInBl(41.0, 256.0, 2.2, 28.0, 36.0, 1.4, -0.22), // 1-й Лахтинский мост
    makeBoxInBl(315.0, 232.0, 2.8, 195.0, 18.0, 1.5, 0.28), // Прозрачный мост
    makeBoxInBl(520.0, 345.0, 3.4, 620.0, 14.0, 1.4, 0.42), // Кристальный мост
  ];
  kz2Group.add(new THREE.Mesh(safeMerge(bridges), mats.granitePlaza));

  // NW C-Shaped Armored Breakwater Yacht Harbor
  const bwGeos = [];
  for (let i = 0; i < HARBOR_COAST_PTS.length - 1; i++) {
    const a = HARBOR_COAST_PTS[i], b = HARBOR_COAST_PTS[i + 1];
    bwGeos.push(makeStrutBetweenBl([a[0], a[1], 1.2], [b[0], b[1], 1.2], 3.2, 5));
  }
  // Chapel of St. Nicholas on South Mole Head (-613, -343)
  bwGeos.push(makeBoxInBl(-613.0, -343.0, 4.5, 9.5, 9.5, 9.0, 0.2));
  const bwMesh = new THREE.Mesh(safeMerge(bwGeos), mats.graniteDark);
  bwMesh.receiveShadow = true;
  kz2Group.add(bwMesh);

  // 4 Floating Marina Pontoons & 22 Sleek Moored Yachts
  const yachtGeos = [];
  for (let p = 0; p < 4; p++) {
    const py = -210 - p * 48;
    kz2Group.add(new THREE.Mesh(makeBoxInBl(-775, py, 0.15, 76, 3.2, 0.45, -0.22), mats.woodWarm));
    for (let y = 0; y < 5; y++) {
      const yx = -805 + y * 14;
      yachtGeos.push(makeBoxInBl(yx, py + (y % 2 === 0 ? 7.5 : -7.5), 0.75, 3.2, 10.5, 1.6, 0.25));
      yachtGeos.push(makeBoxInBl(yx, py + (y % 2 === 0 ? 7.5 : -7.5), 2.1, 2.0, 4.5, 1.3, 0.25));
    }
  }
  kz2Group.add(new THREE.Mesh(safeMerge(yachtGeos), mats.whiteSculpt));
  root.add(kz2Group);

  // ---------------------------------------------------------------------------
  // 4. 32KM HEIGHTMAP MAINLAND + MACRO 5KM ORTHO + GAZPROM ARENA + 3 FLAGS + OSM CITY
  // ---------------------------------------------------------------------------
  // 5km Macro Satellite Ortho Ground Plane (RGBA alpha-masked coastline -> zero sawtooth triangles!)
  const b16 = SITE_DATA.ortho16.bounds;
  const macroW = b16.x_max - b16.x_min;
  const macroH = b16.y_max - b16.y_min;
  const dem = SITE_DATA.dem;
  const gN = dem.grid;
  const macroGeo = new THREE.PlaneGeometry(macroW, macroH, gN - 1, gN - 1);
  macroGeo.rotateX(-Math.PI / 2);
  const mPos = macroGeo.attributes.position;
  for (let row = 0; row < gN; row++) {
    for (let col = 0; col < gN; col++) {
      const idx = row * gN + col;
      const wx = mPos.getX(idx) + 0.5 * (b16.x_min + b16.x_max);
      const wz = mPos.getZ(idx) - 0.5 * (b16.y_min + b16.y_max);
      const elev = Math.max(0.04, dem.elev_dm[idx] * 0.1);
      mPos.setXYZ(idx, wx, elev, wz);
    }
  }
  macroGeo.computeVertexNormals();
  const macroMat = new THREE.MeshStandardMaterial({
    map: tex.ortho16Tex,
    alphaTest: 0.48,
    roughness: 0.92,
    metalness: 0.0,
    envMapIntensity: 0.35,
  });
  const macroMesh = new THREE.Mesh(macroGeo, macroMat);
  macroMesh.receiveShadow = true;
  root.add(macroMesh);

  // Far Mainland 32km Green Horizon Ring (north of Y=+220m)
  const farGround = new THREE.Mesh(new THREE.PlaneGeometry(34000, 18000), new THREE.MeshStandardMaterial({ color: 0x3b4f34, roughness: 0.95 }));
  farGround.rotation.x = -Math.PI / 2;
  farGround.position.set(0, -1.8, -11000);
  root.add(farGround);

  // Real OSM Buildings via 3 InstancedMeshes with architectural facade color variation
  const osmB = SITE_DATA.osm.buildings.filter(([cx, cy]) => !(cx > 250 && cy < -450 && cx < 1300));
  const hiList = [], comList = [], cotList = [];
  for (const b of osmB) {
    if (b[6] === 1) hiList.push(b);
    else if (b[6] === 2) comList.push(b);
    else cotList.push(b);
  }
  const paletteHi = [new THREE.Color(0xe6dfd6), new THREE.Color(0xdcb49a), new THREE.Color(0xc7cdd4), new THREE.Color(0xe3d1be)];
  const makeBldgInst = (list, mat, maxCount, usePalette = false) => {
    const used = isMobile ? list.slice(0, maxCount) : list;
    if (!used.length) return;
    const unit = new THREE.BoxGeometry(1, 1, 1);
    const inst = new THREE.InstancedMesh(unit, mat, used.length);
    const m4 = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    const p = new THREE.Vector3();
    const s = new THREE.Vector3();
    used.forEach(([cx, cy, w, d, angDeg, h], i) => {
      p.set(cx, h * 0.5, -cy);
      q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), (angDeg * Math.PI) / 180);
      s.set(w, h, d);
      m4.compose(p, q, s);
      inst.setMatrixAt(i, m4);
      if (usePalette) inst.setColorAt(i, paletteHi[i % paletteHi.length]);
    });
    inst.instanceMatrix.needsUpdate = true;
    if (usePalette && inst.instanceColor) inst.instanceColor.needsUpdate = true;
    root.add(inst);
  };
  makeBldgInst(hiList, mats.cityHighrise, 420, true);
  makeBldgInst(comList, mats.mfbCurtainWall, 200, false);
  makeBldgInst(cotList, mats.cityCottage, 260, false);

  // Coastal Park & Park 300-letiya Trees (InstancedMesh)
  const treeCanopyGeo = new THREE.ConeGeometry(3.2, 8.5, 6);
  const treeCoords = [];
  for (let i = 0; i < 180; i++) {
    const tx = 440 + ((i * 73) % 980);
    const ty = -290 + ((i * 41) % 340);
    treeCoords.push([tx, ty, 0.8 + (i % 5) * 0.16]);
  }
  for (let i = 0; i < 90; i++) {
    const tx = -950 + ((i * 89) % 720);
    const ty = 260 + ((i * 53) % 420);
    treeCoords.push([tx, ty, 0.9 + (i % 4) * 0.18]);
  }
  const treeInst = new THREE.InstancedMesh(treeCanopyGeo, mats.foliageLeaf, treeCoords.length);
  const tm4 = new THREE.Matrix4(), tq = new THREE.Quaternion(), tp = new THREE.Vector3(), ts = new THREE.Vector3();
  treeCoords.forEach(([tx, ty, sc], i) => {
    tp.set(tx, 4.8 * sc, -ty);
    ts.set(sc, sc, sc);
    tm4.compose(tp, tq, ts);
    treeInst.setMatrixAt(i, tm4);
  });
  treeInst.instanceMatrix.needsUpdate = true;
  root.add(treeInst);

  // Real OSM Roads & Primorskoye Viaducts
  const roadGeos = [];
  for (const [w, isBridge, layer, pts] of SITE_DATA.osm.roads) {
    const zR = isBridge ? 4.5 + Math.max(0, layer) * 3.5 : 0.45;
    for (let i = 0; i < pts.length - 1; i++) {
      const [x0, y0] = pts[i], [x1, y1] = pts[i + 1];
      const dx = x1 - x0, dy = y1 - y0;
      const len = Math.hypot(dx, dy);
      if (len < 1.0) continue;
      roadGeos.push(makeBoxInBl(0.5 * (x0 + x1), 0.5 * (y0 + y1), zR, len, w, isBridge ? 1.2 : 0.35, Math.atan2(dy, dx)));
    }
  }
  root.add(new THREE.Mesh(safeMerge(roadGeos), mats.roadAsphalt));

  // Gazprom Arena on Krestovsky Island (X=+1850, Y=-1850 in Blender)
  const arenaGroup = new THREE.Group();
  arenaGroup.position.copy(to3(1850, -1850, 0));
  const arenaBowl = new THREE.Mesh(new THREE.CylinderGeometry(142, 118, 56, 32), mats.whiteSculpt);
  arenaBowl.position.y = 28;
  arenaGroup.add(arenaBowl);
  const arenaRoof = new THREE.Mesh(new THREE.CylinderGeometry(148, 148, 8, 32), mats.gazpromCyan);
  arenaRoof.position.y = 58;
  arenaGroup.add(arenaRoof);
  for (let p = 0; p < 8; p++) {
    const a = (p / 8) * Math.PI * 2;
    const pylon = new THREE.Mesh(new THREE.CylinderGeometry(1.8, 2.6, 112, 8), mats.brushedStainless);
    pylon.position.set(110 * Math.cos(a), 54, 110 * Math.sin(a));
    arenaGroup.add(pylon);
  }
  root.add(arenaGroup);

  // Piterland Dome (X=+1350, Y=-620)
  const piterland = new THREE.Mesh(new THREE.SphereGeometry(52, 20, 12, 0, Math.PI * 2, 0, Math.PI * 0.5), mats.atriumGlass);
  piterland.position.copy(to3(1350, -620, 0));
  root.add(piterland);

  // Park 300-letiya 3x 179.5m Giant Flagpoles (Russia, USSR, Empire)
  const flagMeshes = [];
  const flagDefs = [
    { x: 640, y: -240, tex: tex.flagRussia },
    { x: 760, y: -285, tex: tex.flagUSSR },
    { x: 880, y: -330, tex: tex.flagEmpire },
  ];
  for (const fd of flagDefs) {
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.65, 1.5, 179.5, 10), mats.brushedStainless);
    pole.position.copy(to3(fd.x, fd.y, 89.75));
    root.add(pole);
    const flagGeo = new THREE.PlaneGeometry(58, 38, 12, 6);
    flagGeo.translate(29, 0, 0);
    const flagMesh = new THREE.Mesh(
      flagGeo,
      new THREE.MeshStandardMaterial({ map: fd.tex, side: THREE.DoubleSide, roughness: 0.72 })
    );
    flagMesh.position.copy(to3(fd.x, fd.y, 158.0));
    root.add(flagMesh);
    flagMeshes.push(flagMesh);
  }

  return { root, stage3Group, kz2Group, pitCapMesh, flagMeshes };
}
