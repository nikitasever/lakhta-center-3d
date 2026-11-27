import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import {
  FLOOR_HEIGHT,
  NUM_FLOORS,
  L88_ELEVATION,
  PLAN_ROT_RAD,
  getCoreRadius,
  getCoreWallThickness,
  buildExtrudedPolyGeo,
  makeStrutBetweenBl,
} from '../utils/math_core.js';

function safeMerge(geos) {
  const valid = geos.filter(Boolean).map((g) => (g.index ? g.toNonIndexed() : g));
  if (!valid.length) return null;
  const merged = mergeGeometries(valid, false);
  for (const g of valid) g.dispose();
  return merged;
}

/** Exact 40 Zoned Elevator Shaft Registry matching lakhta_interior.py & lakhta_shafts_and_lifts.py */
export function getCoreShaftsSpec() {
  const shafts = [];
  let idx = 0;
  const add = (cx, cy, wx, dy, flMin, flMax, zone, carKind, mrFl) => {
    shafts.push({
      id: idx++,
      cx,
      cy,
      wx,
      dy,
      flMin,
      flMax,
      zone,
      carKind,
      mrFl,
    });
  };

  // 1. Inner row along main diametral lift hall (20 shafts)
  for (const sy of [1, -1]) {
    for (const sx of [-1, 1]) {
      if (sx < 0) {
        add(sx * 2.35, sy * 3.35, 1.4, 2.0, 1, 84, 'TOURIST_EXPRESS', 'panoramic', 87);
      } else {
        add(sx * 2.35, sy * 3.35, 1.4, 2.0, -2, 85, 'FIREFIGHTER_EXPRESS', 'service', 87);
      }
      add(sx * 3.85, sy * 3.35, 1.4, 2.0, 1, 52, 'EXPRESS_DOUBLE_DECK', 'double_deck', 54);
      add(sx * 5.35, sy * 3.35, 1.4, 2.0, 50, 78, 'HIGH_RISE_Z3', 'double_deck', 80);
      add(sx * 6.85, sy * 3.35, 1.4, 2.0, 32, 78, 'HIGH_RISE_Z3', 'standard', 80);
      add(sx * 8.35, sy * 3.35, 1.4, 2.0, 1, 52, 'MID_RISE_Z2', 'standard', 54);
    }
  }
  // 2. Back row NW & SE (8 shafts)
  for (const [sx, sy] of [[-1, 1], [1, -1]]) {
    add(sx * 2.35, sy * 5.65, 1.4, 1.9, 51, 78, 'HIGH_RISE_Z3', 'standard', 80);
    add(sx * 3.85, sy * 5.65, 1.4, 1.9, 31, 47, 'MID_HIGH_Z2', 'standard', 49);
    add(sx * 5.35, sy * 5.65, 1.4, 1.9, 31, 47, 'MID_HIGH_Z2', 'standard', 49);
    add(sx * 6.85, sy * 5.65, 1.4, 1.9, 1, 31, 'MID_LOW_Z2', 'standard', 33);
  }
  // 3. Rear bank NW & SE (6 shafts)
  for (const [sx, sy] of [[-1, 1], [1, -1]]) {
    add(sx * 2.35, sy * 7.65, 1.4, 1.7, 1, 31, 'MID_LOW_Z2', 'standard', 33);
    add(sx * 3.85, sy * 7.65, 1.4, 1.7, 1, 15, 'LOW_RISE_Z1', 'standard', 17);
    add(sx * 5.25, sy * 7.45, 1.2, 1.5, 1, 15, 'LOW_RISE_Z1', 'standard', 17);
  }
  // 4. Outer bays beside/behind twin stairwells NE & SW (6 shafts)
  for (const [sx, sy] of [[1, 1], [-1, -1]]) {
    add(sx * 6.25, sy * 5.60, 1.3, 1.7, 1, 15, 'LOW_RISE_Z1', 'standard', 17);
    add(sx * 2.35, sy * 8.30, 1.4, 1.5, 1, 31, 'MID_LOW_Z2', 'standard', 33);
    add(sx * 3.85, sy * 8.30, 1.4, 1.5, -2, 31, 'FREIGHT_LOW', 'freight', 33);
  }
  return shafts;
}

/** Rotate local core (lx, ly) by PLAN_ROT_RAD (33.75 deg) to Blender XY, then to Three.js XZ. */
function coreLocalToThreeXZ(lx, ly) {
  const c = Math.cos(PLAN_ROT_RAD);
  const s = Math.sin(PLAN_ROT_RAD);
  const bx = lx * c - ly * s;
  const by = lx * s + ly * c;
  return [bx, -by];
}

export function buildCoreShell(mats) {
  // Plumb 16-sided B80 core with 4 open through-portals {1, 5, 9, 13} aligned to 33.75 deg
  const coreGroup = new THREE.Group();
  coreGroup.name = 'Lakhta_Central_Core';

  const zLevels = [-17.65];
  for (let i = 0; i <= NUM_FLOORS; i++) zLevels.push(i * FLOOR_HEIGHT);
  zLevels.push(L88_ELEVATION);

  const sides = 16;
  const portalIndices = new Set([1, 5, 9, 13]);
  const pos = [];
  const uv = [];

  const pushQuad = (a, b, c, d) => {
    pos.push(...a, ...b, ...c, ...a, ...c, ...d);
    uv.push(0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1);
  };

  for (let lv = 0; lv < zLevels.length - 1; lv++) {
    const zB = zLevels[lv];
    const zT = zLevels[lv + 1];
    const rOut = getCoreRadius(Math.max(0, zT));
    const tWall = getCoreWallThickness(zB < 0 ? -0.5 : zT);
    const rIn = rOut - tWall;

    const ringOB = [];
    const ringOT = [];
    const ringIB = [];
    const ringIT = [];
    for (let j = 0; j < sides; j++) {
      const ang = PLAN_ROT_RAD + (j - 1.5) * ((Math.PI * 2) / sides);
      const cx = Math.cos(ang);
      const sy = Math.sin(ang);
      ringOB.push([rOut * cx, zB, -(rOut * sy)]);
      ringOT.push([rOut * cx, zT, -(rOut * sy)]);
      ringIB.push([rIn * cx, zB, -(rIn * sy)]);
      ringIT.push([rIn * cx, zT, -(rIn * sy)]);
    }

    for (let j = 0; j < sides; j++) {
      const jn = (j + 1) % sides;
      if (portalIndices.has(j) && zB >= 0 && lv <= NUM_FLOORS) {
        // Open doorway portal: left jamb, right jamb, threshold
        pushQuad(ringOB[j], ringIB[j], ringIT[j], ringOT[j]);
        pushQuad(ringIB[jn], ringOB[jn], ringOT[jn], ringIT[jn]);
        pushQuad(ringOB[j], ringOB[jn], ringIB[jn], ringIB[j]);
        continue;
      }
      pushQuad(ringOB[j], ringOB[jn], ringOT[jn], ringOT[j]);
      pushQuad(ringIB[jn], ringIB[j], ringIT[j], ringIT[jn]);
      if (lv === zLevels.length - 2) {
        pushQuad(ringOT[j], ringOT[jn], ringIT[jn], ringIT[j]);
      }
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  geo.computeVertexNormals();
  const mesh = new THREE.Mesh(geo, mats.concreteCore);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  coreGroup.add(mesh);
  return coreGroup;
}

/**
 * Builds the detailed interior of the Central Core (87 floors of punched slabs,
 * twin switchback stairwells with ice-blue LED stringers, 40 shafts' instanced rails/brackets,
 * 6 overhead machine rooms, Schindler PORT terminals, HI-FOG red pipes, EXIT signs,
 * and 40 animated 3D elevator cabs + counterweights + hoist ropes).
 */
export function buildCoreShaftsAndElevators(mats) {
  const group = new THREE.Group();
  group.name = 'Lakhta_Core_Shafts_And_Lifts';
  const shafts = getCoreShaftsSpec();

  // 1. Instanced Core Floor Slabs (punched visually via main lobby & cross-corridor strips)
  const coreSlabUnit = new THREE.BoxGeometry(1, 0.30, 1);
  const slabMats = [];
  const ledCoveUnit = new THREE.BoxGeometry(1, 0.12, 0.22);
  const ledCoveMats = [];
  const pipeUnit = new THREE.CylinderGeometry(0.08, 0.08, 1, 6);
  const pipeMats = [];
  const portUnit = new THREE.BoxGeometry(0.18, 1.15, 0.34);
  const portMats = [];

  const m4 = new THREE.Matrix4();
  const qRot = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), PLAN_ROT_RAD);
  const posV = new THREE.Vector3();
  const sclV = new THREE.Vector3();

  for (let fl = 0; fl <= 86; fl++) {
    const y = fl * FLOOR_HEIGHT;
    const rIn = getCoreRadius(y) - getCoreWallThickness(y) - 0.1;
    // Main diametral lift hall walkway (4.4m wide along local X)
    const hallLen = rIn * 1.9;
    posV.set(0, y - 0.15, 0);
    sclV.set(hallLen, 1, 4.4);
    m4.compose(posV, qRot, sclV);
    slabMats.push(m4.clone());

    // Transverse cross-corridor walkway (3.0m wide along local Y)
    sclV.set(3.0, 1, hallLen);
    m4.compose(posV, qRot, sclV);
    slabMats.push(m4.clone());

    // Ceiling warm LED light coves along lift hall
    for (const sy of [-1.85, 1.85]) {
      const [wx, wz] = coreLocalToThreeXZ(0, sy);
      posV.set(wx, y + 3.55, wz);
      sclV.set(hallLen * 0.78, 1, 1);
      m4.compose(posV, qRot, sclV);
      ledCoveMats.push(m4.clone());
    }

    // HI-FOG red watermist ceiling manifold every floor
    const [px, pz] = coreLocalToThreeXZ(0, 1.45);
    posV.set(px, y + 3.45, pz);
    sclV.set(1, hallLen * 0.85, 1);
    const qPipe = qRot.clone().multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), Math.PI * 0.5));
    m4.compose(posV, qPipe, sclV);
    pipeMats.push(m4.clone());

    // Schindler PORT cyan touch kiosks beside inner elevator bays
    for (const sx of [-1.45, 1.45]) {
      for (const sy of [-2.12, 2.12]) {
        const [kx, kz] = coreLocalToThreeXZ(sx, sy);
        posV.set(kx, y + 1.25, kz);
        sclV.set(1, 1, 1);
        m4.compose(posV, qRot, sclV);
        portMats.push(m4.clone());
      }
    }
  }

  const addInst = (geo, mat, matrices) => {
    const inst = new THREE.InstancedMesh(geo, mat, matrices.length);
    matrices.forEach((m, i) => inst.setMatrixAt(i, m));
    inst.instanceMatrix.needsUpdate = true;
    group.add(inst);
    return inst;
  };
  addInst(coreSlabUnit, mats.terrazzoFloor, slabMats);
  addInst(ledCoveUnit, mats.interiorWarmLed, ledCoveMats);
  addInst(pipeUnit, mats.watermistRed, pipeMats);
  addInst(portUnit, mats.portCyanLed, portMats);

  // 2. Twin Switchback Smoke-Free Stairwells (NE & SW) with signature Ice-Blue LED Stringers
  const stairTreadUnit = new THREE.BoxGeometry(1.35, 0.14, 3.6);
  const stairLedUnit = new THREE.BoxGeometry(0.08, 0.12, 3.7);
  const stairMats = [];
  const stairLedMats = [];
  const qStair1 = qRot.clone().multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), 0.52));
  const qStair2 = qRot.clone().multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -0.52));

  for (let fl = 0; fl < 80; fl++) {
    const y0 = fl * FLOOR_HEIGHT;
    for (const [sx, sy] of [[1, 1], [-1, -1]]) {
      const [bx1, bz1] = coreLocalToThreeXZ(sx * 2.8, sy * 5.8);
      posV.set(bx1, y0 + 1.15, bz1);
      m4.compose(posV, qStair1, new THREE.Vector3(1, 1, 1));
      stairMats.push(m4.clone());

      posV.set(bx1, y0 + 1.25, bz1);
      m4.compose(posV, qStair1, new THREE.Vector3(1, 1, 1));
      stairLedMats.push(m4.clone());

      const [bx2, bz2] = coreLocalToThreeXZ(sx * 4.3, sy * 5.8);
      posV.set(bx2, y0 + 3.15, bz2);
      m4.compose(posV, qStair2, new THREE.Vector3(1, 1, 1));
      stairMats.push(m4.clone());

      posV.set(bx2, y0 + 3.25, bz2);
      m4.compose(posV, qStair2, new THREE.Vector3(1, 1, 1));
      stairLedMats.push(m4.clone());
    }
  }
  addInst(stairTreadUnit, mats.whiteSculpt, stairMats);
  addInst(stairLedUnit, mats.stairBlueLed, stairLedMats);

  // 3. All 40 Shafts: Instanced Steel Guide T-Rails, Brackets, Pit Buffers & 6 Machine Rooms
  const railMatrices = [];
  const bracketMatrices = [];
  const dividerMatrices = [];
  const railUnit = new THREE.BoxGeometry(0.09, FLOOR_HEIGHT, 0.12);
  const bracketUnit = new THREE.BoxGeometry(1.55, 0.16, 0.16);
  const dividerUnit = new THREE.BoxGeometry(1.48, 0.22, 0.12);

  for (const s of shafts) {
    const flStart = Math.max(-3, s.flMin);
    const flEnd = s.flMax;
    const hTotal = (flEnd - flStart + 1) * FLOOR_HEIGHT;
    const yMid = (flStart + flEnd + 1) * 0.5 * FLOOR_HEIGHT;

    // Continuous vertical rails placed per-floor so InstancedMesh keeps crisp precision
    for (let fl = flStart; fl <= flEnd; fl++) {
      const yf = (fl + 0.5) * FLOOR_HEIGHT;
      for (const sideX of [-s.wx * 0.48, s.wx * 0.48]) {
        const [rx, rz] = coreLocalToThreeXZ(s.cx + sideX, s.cy);
        posV.set(rx, yf, rz);
        m4.compose(posV, qRot, new THREE.Vector3(1, 1, 1));
        railMatrices.push(m4.clone());
      }
      // Horizontal wall bracket & shaft divider beam at floor slab
      const [bx, bz] = coreLocalToThreeXZ(s.cx, s.cy + s.dy * 0.48);
      posV.set(bx, fl * FLOOR_HEIGHT + 0.3, bz);
      m4.compose(posV, qRot, new THREE.Vector3(1, 1, 1));
      bracketMatrices.push(m4.clone());

      const [dx, dz] = coreLocalToThreeXZ(s.cx, s.cy - s.dy * 0.48);
      posV.set(dx, fl * FLOOR_HEIGHT, dz);
      m4.compose(posV, qRot, new THREE.Vector3(1, 1, 1));
      dividerMatrices.push(m4.clone());
    }
    void hTotal;
    void yMid;
  }
  addInst(railUnit, mats.brushedStainless, railMatrices);
  addInst(bracketUnit, mats.steelOutrigger, bracketMatrices);
  addInst(dividerUnit, mats.mullionDark, dividerMatrices);

  // Machine Room Traction Motors & Sheaves at L17, L33, L49, L54, L65, L80, L87
  const mrGeos = [];
  for (const s of shafts) {
    const mrY = s.mrFl * FLOOR_HEIGHT + 1.2;
    const [mx, mz] = coreLocalToThreeXZ(s.cx, s.cy);
    const motor = new THREE.CylinderGeometry(0.45, 0.45, 1.1, 10);
    motor.rotateZ(Math.PI * 0.5);
    motor.rotateY(PLAN_ROT_RAD);
    motor.translate(mx, mrY, mz);
    mrGeos.push(motor);
  }
  group.add(new THREE.Mesh(safeMerge(mrGeos), mats.craneYellow));

  // Pit hydraulic oil buffers at -17.65m
  const bufGeos = [];
  for (const s of shafts) {
    const yPit = Math.max(-17.4, (s.flMin - 1) * FLOOR_HEIGHT);
    const [px, pz] = coreLocalToThreeXZ(s.cx, s.cy);
    const b = new THREE.CylinderGeometry(0.16, 0.18, 1.5, 8);
    b.translate(px, yPit + 0.75, pz);
    bufGeos.push(b);
  }
  group.add(new THREE.Mesh(safeMerge(bufGeos), mats.boomRed));

  // 4. 40 LIVE ANIMATED ELEVATOR CABS + COUNTERWEIGHTS + HOIST ROPES
  const elevators = [];
  const cabFrameGeo = new THREE.BoxGeometry(1.26, 2.9, 1.74);
  const cabGlassGeo = new THREE.BoxGeometry(1.28, 2.5, 0.14);
  const cabLightGeo = new THREE.BoxGeometry(1.05, 0.12, 1.45);
  const cwtGeo = new THREE.BoxGeometry(1.15, 2.6, 0.24);
  const ropeGeo = new THREE.CylinderGeometry(0.025, 0.025, 1.0, 4);

  for (const s of shafts) {
    const [cx, cz] = coreLocalToThreeXZ(s.cx, s.cy);
    const [cwtX, cwtZ] = coreLocalToThreeXZ(s.cx, s.cy + s.dy * 0.42);
    const yMin = s.flMin * FLOOR_HEIGHT + 1.5;
    const yMax = s.flMax * FLOOR_HEIGHT - 1.8;
    const mrY = s.mrFl * FLOOR_HEIGHT + 1.2;

    const cabGroup = new THREE.Group();
    cabGroup.position.set(cx, yMin, cz);
    cabGroup.rotation.y = PLAN_ROT_RAD;

    const isDouble = s.carKind === 'double_deck';
    const isPano = s.carKind === 'panoramic';
    const isFreight = s.carKind === 'freight' || s.carKind === 'service';

    const bodyMat = isPano ? mats.atriumGlass : (isFreight ? mats.craneYellow : mats.brushedStainless);
    const body = new THREE.Mesh(cabFrameGeo, bodyMat);
    body.scale.y = isDouble ? 1.95 : 1.0;
    cabGroup.add(body);

    const doorPanel = new THREE.Mesh(cabGlassGeo, isPano ? mats.portCyanLed : mats.atriumGlass);
    doorPanel.position.set(0, 0, -0.84);
    doorPanel.scale.y = isDouble ? 1.95 : 1.0;
    cabGroup.add(doorPanel);

    const lightPanel = new THREE.Mesh(cabLightGeo, mats.interiorWarmLed);
    lightPanel.position.set(0, isDouble ? 2.75 : 1.38, 0);
    cabGroup.add(lightPanel);

    group.add(cabGroup);

    const cwt = new THREE.Mesh(cwtGeo, mats.steelOutrigger);
    cwt.position.set(cwtX, yMax, cwtZ);
    cwt.rotation.y = PLAN_ROT_RAD;
    group.add(cwt);

    const ropeCab = new THREE.Mesh(ropeGeo, mats.mullionDark);
    ropeCab.position.set(cx, 0.5 * (yMin + mrY), cz);
    group.add(ropeCab);

    const ropeCwt = new THREE.Mesh(ropeGeo, mats.mullionDark);
    ropeCwt.position.set(cwtX, 0.5 * (yMax + mrY), cwtZ);
    group.add(ropeCwt);

    elevators.push({
      id: s.id,
      zone: s.zone,
      cabGroup,
      cwt,
      ropeCab,
      ropeCwt,
      yMin,
      yMax,
      mrY,
      cabHalfH: isDouble ? 2.9 : 1.45,
      speed: isPano ? 0.24 : (isDouble ? 0.19 : 0.12 + (s.id % 5) * 0.02),
      phase: s.id * 0.67,
    });
  }

  return { group, elevators };
}
