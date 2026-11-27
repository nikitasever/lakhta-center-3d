import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import {
  FLOOR_HEIGHT,
  NUM_FLOORS,
  TOWER_TOP_HEIGHT,
  TOTAL_HEIGHT,
  L88_ELEVATION,
  getRadii,
  getTwistAngle,
  samplePetalStarContour,
  getCoreRadius,
  getColumnPositions,
  buildExtrudedPolyGeo,
  makeStrutBetweenBl,
  to3,
} from '../utils/math_core.js';

function safeMerge(geos) {
  const valid = geos.filter(Boolean).map((g) => (g.index ? g.toNonIndexed() : g));
  if (!valid.length) return null;
  const merged = mergeGeometries(valid, false);
  for (const g of valid) g.dispose();
  return merged;
}

export function buildTowerExterior(mats) {
  const root = new THREE.Group();
  root.name = 'Lakhta_Tower_Exterior';

  // ---------------------------------------------------------------------------
  // 1. FOUNDATION PIT (Stage 1: Slurry wall, 264 bored piles, rebar, slabs)
  // ---------------------------------------------------------------------------
  const foundationGroup = new THREE.Group();
  foundationGroup.name = 'Lakhta_Foundation';
  const rPit = 38.2;
  const wallT = 1.4;
  const pentOuter = [];
  const pentInner = [];
  for (let k = 0; k < 5; k++) {
    const a = k * ((2 * Math.PI) / 5);
    pentOuter.push([rPit * Math.cos(a), rPit * Math.sin(a)]);
    pentInner.push([(rPit - wallT) * Math.cos(a), (rPit - wallT) * Math.sin(a)]);
  }
  const slurryGeo = buildExtrudedPolyGeo(pentOuter, -30.0, 0.0, [pentInner]);
  const slurryMesh = new THREE.Mesh(slurryGeo, mats.concreteFoundation);
  foundationGroup.add(slurryMesh);

  // 264 bored piles Ø2.0m (InstancedMesh)
  const pileGeo = new THREE.CylinderGeometry(1.0, 1.0, 42.0, 6);
  const pileRings = [[6, 12], [12, 24], [18, 36], [24, 48], [30, 64], [35, 80]];
  const pileMats = [];
  const dm = new THREE.Matrix4();
  for (const [rr, cnt] of pileRings) {
    for (let i = 0; i < cnt; i++) {
      const a = (i / cnt) * Math.PI * 2;
      dm.makeTranslation(rr * Math.cos(a), -36.5, -(rr * Math.sin(a)));
      pileMats.push(dm.clone());
    }
  }
  const pileInst = new THREE.InstancedMesh(pileGeo, mats.concreteFoundation, pileMats.length);
  pileMats.forEach((m, i) => pileInst.setMatrixAt(i, m));
  pileInst.instanceMatrix.needsUpdate = true;
  foundationGroup.add(pileInst);

  // Bottom slab (-17.65 to -14.05), 10 radial diaphragms (-14.05 to -4.65), Top slab (-4.65 to -2.65)
  const botSlabGeo = buildExtrudedPolyGeo(pentInner, -17.65, -14.05);
  const botSlabMesh = new THREE.Mesh(botSlabGeo, mats.concreteFoundation);
  foundationGroup.add(botSlabMesh);

  const diagGeos = [];
  for (let k = 0; k < 10; k++) {
    const a = k * ((Math.PI * 2) / 10);
    const len = rPit - wallT - 13.0;
    const midR = 13.0 + len * 0.5;
    const g = new THREE.BoxGeometry(len, 9.4, 2.2);
    g.rotateY(a);
    g.translate(midR * Math.cos(a), -9.35, -(midR * Math.sin(a)));
    diagGeos.push(g);
  }
  const diagMesh = new THREE.Mesh(safeMerge(diagGeos), mats.concreteFoundation);
  foundationGroup.add(diagMesh);

  const topSlabGeo = buildExtrudedPolyGeo(pentInner, -4.65, -2.65, [
    Array.from({ length: 16 }, (_, i) => {
      const a = (i / 16) * Math.PI * 2;
      return [13.1 * Math.cos(a), 13.1 * Math.sin(a)];
    }),
  ]);
  const topSlabMesh = new THREE.Mesh(topSlabGeo, mats.concreteFoundation);
  foundationGroup.add(topSlabMesh);

  // Rebar grid layer exposed at Stage 1
  const rebarGeos = [];
  for (let i = -28; i <= 28; i += 4.0) {
    const g1 = new THREE.BoxGeometry(56, 0.12, 0.12);
    g1.translate(0, -14.0, i);
    const g2 = new THREE.BoxGeometry(0.12, 0.12, 56);
    g2.translate(i, -14.0, 0);
    rebarGeos.push(g1, g2);
  }
  const rebarMesh = new THREE.Mesh(safeMerge(rebarGeos), mats.rebarSteel);
  foundationGroup.add(rebarMesh);

  root.add(foundationGroup);

  // ---------------------------------------------------------------------------
  // 2. 86 OUTER FLOOR SLABS + RADIAL CELLULAR STEEL BEAMS
  // ---------------------------------------------------------------------------
  const slabsGroup = new THREE.Group();
  slabsGroup.name = 'Lakhta_Slabs';
  const slabGeos = [];
  const radialBeamMats = [];
  const beamUnitGeo = new THREE.BoxGeometry(1, 0.65, 0.24);
  const bmM = new THREE.Matrix4();
  const bmQ = new THREE.Quaternion();
  const bmS = new THREE.Vector3();
  const bmP = new THREE.Vector3();

  for (let fl = 1; fl <= NUM_FLOORS; fl++) {
    const zTop = fl * FLOOR_HEIGHT;
    const zBot = zTop - 0.36;
    const outer = samplePetalStarContour(zTop, 5);
    const rCore = getCoreRadius(zTop) + 0.15;
    const hole = [];
    for (let j = 0; j < 12; j++) {
      const a = (j / 12) * Math.PI * 2;
      hole.push([rCore * Math.cos(a), rCore * Math.sin(a)]);
    }
    slabGeos.push(buildExtrudedPolyGeo(outer, zBot, zTop, [hole]));

    // 10 radial steel ceiling beams per floor (every 36 deg)
    const theta = getTwistAngle(zTop);
    const [rTip, rVal] = getRadii(zTop);
    for (let k = 0; k < 10; k++) {
      const isTip = k % 2 === 0;
      const rEnd = (isTip ? rTip : rVal) - 0.8;
      if (rEnd <= rCore + 1.5) continue;
      const ang = theta + k * (Math.PI / 5);
      const len = rEnd - rCore;
      const midR = rCore + len * 0.5;
      bmP.set(midR * Math.cos(ang), zBot - 0.34, -(midR * Math.sin(ang)));
      bmQ.setFromAxisAngle(new THREE.Vector3(0, 1, 0), ang);
      bmS.set(len, 1, 1);
      bmM.compose(bmP, bmQ, bmS);
      radialBeamMats.push(bmM.clone());
    }
  }
  const slabsMesh = new THREE.Mesh(safeMerge(slabGeos), mats.concreteSlab);
  slabsMesh.castShadow = true;
  slabsMesh.receiveShadow = true;
  slabsGroup.add(slabsMesh);

  const radialBeamsInst = new THREE.InstancedMesh(beamUnitGeo, mats.steelBeamClipped, radialBeamMats.length);
  radialBeamMats.forEach((m, i) => radialBeamsInst.setMatrixAt(i, m));
  radialBeamsInst.instanceMatrix.needsUpdate = true;
  slabsGroup.add(radialBeamsInst);
  root.add(slabsGroup);

  // ---------------------------------------------------------------------------
  // 3. 15 SPIRALING COMPOSITE PERIMETER COLUMNS (L1-L88)
  // ---------------------------------------------------------------------------
  const colsGroup = new THREE.Group();
  colsGroup.name = 'Lakhta_Columns';
  const colSegGeos = [];
  let prevPts = getColumnPositions(0);
  for (let fl = 1; fl <= 88; fl++) {
    const curPts = getColumnPositions(fl);
    const maxN = Math.min(prevPts.length, curPts.length);
    for (let i = 0; i < maxN; i++) {
      const p0 = prevPts[i];
      const p1 = curPts[i];
      if (p0.kind !== p1.kind && fl > 56) continue;
      const rad = fl > 83 ? 0.45 : (p1.kind === 'tip' ? 0.72 : 0.62);
      const seg = makeStrutBetweenBl([p0.x, p0.y, p0.z], [p1.x, p1.y, p1.z], rad, 6);
      if (seg) colSegGeos.push(seg);
    }
    prevPts = curPts;
  }
  const colsMesh = new THREE.Mesh(safeMerge(colSegGeos), mats.steelColumns);
  colsMesh.castShadow = true;
  colsGroup.add(colsMesh);
  root.add(colsGroup);

  // ---------------------------------------------------------------------------
  // 4. 4 TWO-STORY OUTRIGGER BELT TRUSSES (L17-18, L33-34, L49-50, L65-66)
  // ---------------------------------------------------------------------------
  const outriggersGroup = new THREE.Group();
  outriggersGroup.name = 'Lakhta_Outriggers';
  const outGeos = [];
  for (const flBase of [17, 33, 49, 65]) {
    const zB = (flBase - 1) * FLOOR_HEIGHT;
    const zT = (flBase + 1) * FLOOR_HEIGHT;
    const rC = getCoreRadius(zB);
    const [rTip, rVal] = getRadii(zB);
    const thB = getTwistAngle(zB);
    const thT = getTwistAngle(zT);
    for (let k = 0; k < 5; k++) {
      const aB = thB + k * ((Math.PI * 2) / 5);
      const aT = thT + k * ((Math.PI * 2) / 5);
      const rOuter = rTip - 1.2;
      const pCB = [rC * Math.cos(aB), rC * Math.sin(aB), zB];
      const pCT = [rC * Math.cos(aT), rC * Math.sin(aT), zT];
      const pOB = [rOuter * Math.cos(aB), rOuter * Math.sin(aB), zB];
      const pOT = [rOuter * Math.cos(aT), rOuter * Math.sin(aT), zT];
      outGeos.push(
        makeStrutBetweenBl(pCB, pOB, 0.34, 6),
        makeStrutBetweenBl(pCT, pOT, 0.34, 6),
        makeStrutBetweenBl(pCB, pOT, 0.28, 6),
        makeStrutBetweenBl(pCT, pOB, 0.28, 6)
      );
      // Perimeter chord ring
      const aNext = thB + (k + 0.5) * ((Math.PI * 2) / 5);
      const pMid = [(rVal - 0.8) * Math.cos(aNext), (rVal - 0.8) * Math.sin(aNext), 0.5 * (zB + zT)];
      outGeos.push(
        makeStrutBetweenBl(pOB, pMid, 0.24, 6),
        makeStrutBetweenBl(pOT, pMid, 0.24, 6)
      );
    }
  }
  const outMesh = new THREE.Mesh(safeMerge(outGeos), mats.steelOutrigger);
  outriggersGroup.add(outMesh);
  root.add(outriggersGroup);

  // ---------------------------------------------------------------------------
  // 5. COLD-BENT FACADE GLAZING (0..377.35m) + 5 HELICAL LED RIBS + 15 BMU RAILS
  // ---------------------------------------------------------------------------
  const facadeGroup = new THREE.Group();
  facadeGroup.name = 'Lakhta_Facade';

  const ptsPerPetal = 8;
  const ringPtsCount = 5 * ptsPerPetal;
  const fPos = [];
  const fUv = [];
  const fIdx = [];
  const totalFacadeLevels = 90;
  for (let lv = 0; lv <= totalFacadeLevels; lv++) {
    const z = lv <= NUM_FLOORS ? lv * FLOOR_HEIGHT : TOWER_TOP_HEIGHT + ((lv - NUM_FLOORS) / 4) * (L88_ELEVATION - TOWER_TOP_HEIGHT);
    const contour = samplePetalStarContour(z, ptsPerPetal);
    for (let j = 0; j <= ringPtsCount; j++) {
      const [bx, by] = contour[j % ringPtsCount];
      fPos.push(bx, z, -by);
      fUv.push(j / ringPtsCount, lv / totalFacadeLevels);
    }
  }
  const stride = ringPtsCount + 1;
  for (let lv = 0; lv < totalFacadeLevels; lv++) {
    for (let j = 0; j < ringPtsCount; j++) {
      const a = lv * stride + j;
      const b = a + 1;
      const c = (lv + 1) * stride + j;
      const d = c + 1;
      fIdx.push(a, b, d, a, d, c);
    }
  }
  const facadeGeo = new THREE.BufferGeometry();
  facadeGeo.setAttribute('position', new THREE.Float32BufferAttribute(fPos, 3));
  facadeGeo.setAttribute('uv', new THREE.Float32BufferAttribute(fUv, 2));
  facadeGeo.setIndex(fIdx);
  facadeGeo.computeVertexNormals();
  const facadeMesh = new THREE.Mesh(facadeGeo, mats.facadeGlass);
  facadeMesh.name = 'Lakhta_Facade_Curtain_Wall';
  facadeMesh.renderOrder = 2;
  facadeGroup.add(facadeMesh);

  // 5 Helical LED Fin Ribbons along wing prows + 15 Vertical BMU rails
  const ledGeos = [];
  const bmuGeos = [];
  for (let lv = 0; lv < totalFacadeLevels; lv++) {
    const z0 = lv <= NUM_FLOORS ? lv * FLOOR_HEIGHT : TOWER_TOP_HEIGHT + ((lv - NUM_FLOORS) / 4) * (L88_ELEVATION - TOWER_TOP_HEIGHT);
    const z1 = (lv + 1) <= NUM_FLOORS ? (lv + 1) * FLOOR_HEIGHT : TOWER_TOP_HEIGHT + ((lv + 1 - NUM_FLOORS) / 4) * (L88_ELEVATION - TOWER_TOP_HEIGHT);
    const th0 = getTwistAngle(z0);
    const th1 = getTwistAngle(z1);
    const [rT0] = getRadii(z0);
    const [rT1] = getRadii(z1);
    for (let k = 0; k < 5; k++) {
      const a0 = th0 + k * ((Math.PI * 2) / 5);
      const a1 = th1 + k * ((Math.PI * 2) / 5);
      const p0 = [(rT0 + 0.16) * Math.cos(a0), (rT0 + 0.16) * Math.sin(a0), z0];
      const p1 = [(rT1 + 0.16) * Math.cos(a1), (rT1 + 0.16) * Math.sin(a1), z1];
      ledGeos.push(makeStrutBetweenBl(p0, p1, 0.14, 5));
      if (lv % 2 === 0 && lv < NUM_FLOORS) {
        for (const off of [-0.22, 0.22]) {
          const [, rV0] = getRadii(z0);
          const [, rV1] = getRadii(z1);
          const rB0 = rV0 + (rT0 - rV0) * 0.68 + 0.14;
          const rB1 = rV1 + (rT1 - rV1) * 0.68 + 0.14;
          bmuGeos.push(
            makeStrutBetweenBl(
              [rB0 * Math.cos(a0 + off), rB0 * Math.sin(a0 + off), z0],
              [rB1 * Math.cos(a1 + off), rB1 * Math.sin(a1 + off), z1],
              0.08,
              4
            )
          );
        }
      }
    }
  }
  const ledRibsMesh = new THREE.Mesh(safeMerge(ledGeos), mats.ledRibbon);
  ledRibsMesh.name = 'Lakhta_Facade_LED_Ribs';
  facadeGroup.add(ledRibsMesh);

  const bmuRailsMesh = new THREE.Mesh(safeMerge(bmuGeos), mats.bmuRailClipped);
  facadeGroup.add(bmuRailsMesh);
  root.add(facadeGroup);

  // ---------------------------------------------------------------------------
  // 6. 118-METER SPIRE (+348.6m -> +462.0m): Lattice, Louvered Crown, Mast, Beacons
  // ---------------------------------------------------------------------------
  const spireGroup = new THREE.Group();
  spireGroup.name = 'Lakhta_Spire';

  // Louvered crown glazing (377.35 -> 446.5m)
  const spPos = [];
  const spUv = [];
  const spIdx = [];
  const spLevels = 18;
  for (let lv = 0; lv <= spLevels; lv++) {
    const z = L88_ELEVATION + (lv / spLevels) * (446.5 - L88_ELEVATION);
    const contour = samplePetalStarContour(z, 6);
    const sCount = contour.length;
    for (let j = 0; j <= sCount; j++) {
      const [bx, by] = contour[j % sCount];
      spPos.push(bx, z, -by);
      spUv.push(j / sCount, lv / spLevels);
    }
  }
  const spStride = 5 * 6 + 1;
  for (let lv = 0; lv < spLevels; lv++) {
    for (let j = 0; j < spStride - 1; j++) {
      const a = lv * spStride + j;
      const b = a + 1;
      const c = (lv + 1) * spStride + j;
      const d = c + 1;
      spIdx.push(a, b, d, a, d, c);
    }
  }
  const spGlazeGeo = new THREE.BufferGeometry();
  spGlazeGeo.setAttribute('position', new THREE.Float32BufferAttribute(spPos, 3));
  spGlazeGeo.setAttribute('uv', new THREE.Float32BufferAttribute(spUv, 2));
  spGlazeGeo.setIndex(spIdx);
  spGlazeGeo.computeVertexNormals();
  const spGlazeMesh = new THREE.Mesh(spGlazeGeo, mats.spireLouverGlass);
  spGlazeMesh.renderOrder = 2;
  spireGroup.add(spGlazeMesh);

  // 5-tube spaceframe lattice + ring beams (377.35 -> 446.5m)
  const spFrameGeos = [];
  const spGlowGeos = [];
  let prevRing = null;
  for (let lv = 0; lv <= 14; lv++) {
    const z = L88_ELEVATION + (lv / 14) * (446.5 - L88_ELEVATION);
    const th = getTwistAngle(z);
    const [rTip] = getRadii(z);
    const ring = [];
    for (let k = 0; k < 5; k++) {
      const a = th + k * ((Math.PI * 2) / 5);
      const r = Math.max(0.55, rTip - 0.35);
      ring.push([r * Math.cos(a), r * Math.sin(a), z]);
    }
    for (let k = 0; k < 5; k++) {
      const kn = (k + 1) % 5;
      spFrameGeos.push(makeStrutBetweenBl(ring[k], ring[kn], 0.16, 6));
      if (prevRing) {
        spFrameGeos.push(makeStrutBetweenBl(prevRing[k], ring[k], 0.24, 6));
        spFrameGeos.push(makeStrutBetweenBl(prevRing[k], ring[kn], 0.11, 5));
        spGlowGeos.push(makeStrutBetweenBl(prevRing[k], ring[k], 0.10, 4));
      }
    }
    prevRing = ring;
  }
  // Central Ø1420mm mast (420..449m) + 13m pinnacle cone (449..462m)
  const mastGeo = new THREE.CylinderGeometry(0.71, 0.71, 29.0, 12);
  mastGeo.translate(0, 434.5, 0);
  spFrameGeos.push(mastGeo);
  const coneGeo = new THREE.CylinderGeometry(0.03, 0.71, 13.0, 12);
  coneGeo.translate(0, 455.5, 0);
  spFrameGeos.push(coneGeo);

  spireGroup.add(new THREE.Mesh(safeMerge(spFrameGeos), mats.steelSpire));
  spireGroup.add(new THREE.Mesh(safeMerge(spGlowGeos), mats.spireGlow));

  // Flashing ICAO aviation obstruction beacons
  const beaconMeshes = [];
  const beaconGeo = new THREE.SphereGeometry(0.55, 10, 8);
  for (const bz of [462.3, 418.0, 377.5]) {
    const bm = new THREE.Mesh(beaconGeo, mats.beaconRed);
    bm.position.set(0, bz, 0);
    spireGroup.add(bm);
    beaconMeshes.push(bm);
  }
  root.add(spireGroup);

  // ---------------------------------------------------------------------------
  // 7. 4 CLIMBING LIEBHERR CRANES (3x Exterior + 1x Internal K-4) & PERI ACS RIG
  // ---------------------------------------------------------------------------
  const cranesGroup = new THREE.Group();
  cranesGroup.name = 'Lakhta_Cranes';

  const makeCraneRig = (name, xBl, yBl, isInternal) => {
    const rig = new THREE.Group();
    rig.name = name;
    rig.position.set(xBl, 0, -yBl);

    // Truss mast (36m tall below slewing deck)
    const mastGeos = [];
    const mw = isInternal ? 0.95 : 1.15;
    for (const sx of [-mw, mw]) {
      for (const sz of [-mw, mw]) {
        const g = new THREE.BoxGeometry(0.22, 38.0, 0.22);
        g.translate(sx, -18.0, sz);
        mastGeos.push(g);
      }
    }
    for (let y = -34; y <= 0; y += 3.4) {
      const b1 = new THREE.BoxGeometry(mw * 2.1, 0.16, 0.16);
      b1.translate(0, y, mw);
      const b2 = b1.clone();
      b2.translate(0, 0, -mw * 2);
      const b3 = new THREE.BoxGeometry(0.16, 0.16, mw * 2.1);
      b3.translate(mw, y, 0);
      const b4 = b3.clone();
      b4.translate(-mw * 2, 0, 0);
      mastGeos.push(b1, b2, b3, b4);
    }
    rig.add(new THREE.Mesh(safeMerge(mastGeos), mats.craneYellow));

    // Slewing upper assembly
    const slewPivot = new THREE.Group();
    slewPivot.position.set(0, 1.8, 0);
    const cab = new THREE.Mesh(new THREE.BoxGeometry(3.2, 2.8, 3.4), mats.craneYellow);
    cab.position.set(-0.6, 1.4, 0);
    slewPivot.add(cab);

    const counterBoom = new THREE.Mesh(new THREE.BoxGeometry(12.0, 1.4, 2.2), mats.craneYellow);
    counterBoom.position.set(-7.0, 1.0, 0);
    slewPivot.add(counterBoom);

    const ballast = new THREE.Mesh(new THREE.BoxGeometry(4.2, 3.0, 2.6), mats.concreteSlab);
    ballast.position.set(-11.2, 1.6, 0);
    slewPivot.add(ballast);

    const gantry = new THREE.Mesh(new THREE.ConeGeometry(1.4, 7.5, 4), mats.craneYellow);
    gantry.position.set(-1.0, 6.0, 0);
    slewPivot.add(gantry);

    // Luffing 48m lattice boom
    const boomPivot = new THREE.Group();
    boomPivot.position.set(1.2, 1.5, 0);
    boomPivot.rotation.z = 0.68;
    const boomLen = isInternal ? 38.0 : 48.0;
    const boomBeam = new THREE.Mesh(new THREE.BoxGeometry(boomLen, 1.15, 1.15), mats.craneYellow);
    boomBeam.position.set(boomLen * 0.5, 0, 0);
    boomPivot.add(boomBeam);
    // Hazard hook block
    const hookRope = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 22.0, 5), mats.mullionDark);
    hookRope.position.set(boomLen * 0.92, -11.0, 0);
    boomPivot.add(hookRope);
    const hookBlock = new THREE.Mesh(new THREE.BoxGeometry(1.2, 1.4, 0.8), mats.craneHazard);
    hookBlock.position.set(boomLen * 0.92, -22.2, 0);
    boomPivot.add(hookBlock);

    slewPivot.add(boomPivot);
    rig.add(slewPivot);
    cranesGroup.add(rig);
    return { rig, slewPivot, boomPivot, baseAngle: Math.atan2(-yBl, xBl) };
  };

  const craneInstances = [
    makeCraneRig('Lakhta_Crane_1', 16.5 * Math.cos(0.7), 16.5 * Math.sin(0.7), false),
    makeCraneRig('Lakhta_Crane_2', 16.5 * Math.cos(2.79), 16.5 * Math.sin(2.79), false),
    makeCraneRig('Lakhta_Crane_3', 16.5 * Math.cos(4.88), 16.5 * Math.sin(4.88), false),
    makeCraneRig('Lakhta_Crane_4_Internal', 0, 0, true),
  ];

  // Peri ACS Self-Climbing Blue Weather Screen Rig
  const acsGroup = new THREE.Group();
  acsGroup.name = 'Lakhta_ACS_Formwork';
  const acsRing = new THREE.Mesh(new THREE.CylinderGeometry(14.5, 15.2, 11.0, 16, 1, true), mats.acsBlue);
  acsRing.material.side = THREE.DoubleSide;
  acsGroup.add(acsRing);
  const boomArm = new THREE.Mesh(new THREE.BoxGeometry(18.0, 0.45, 0.45), mats.boomRed);
  boomArm.position.set(9.0, 7.2, 0);
  boomArm.rotation.z = 0.25;
  acsGroup.add(boomArm);
  cranesGroup.add(acsGroup);
  root.add(cranesGroup);

  return {
    root,
    foundationGroup,
    slabsGroup,
    colsGroup,
    outriggersGroup,
    facadeGroup,
    facadeMesh,
    spireGroup,
    cranesGroup,
    acsGroup,
    craneInstances,
    beaconMeshes,
  };
}
