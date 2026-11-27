import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import {
  FLOOR_HEIGHT,
  getTwistAngle,
  makeBoxInBl,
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

/**
 * Builds the MFB Exterior Shell, ETFE Vaulted Atrium, Ø19m Mirrored Planetarium,
 * Eastern Entrance Pavilion #13 & 105m Grand Entrance Arch (visible in Stage 3-5).
 */
export function buildPodiumComplexExterior(mats) {
  const group = new THREE.Group();
  group.name = 'Lakhta_Podium_Complex';

  // Atrium canyon orthonormal basis centered at (-98, +17)
  const uDx = 55.0, uDy = 48.66;
  const uLen = Math.hypot(uDx, uDy);
  const ux = uDx / uLen, uy = uDy / uLen;
  const nx = -uy, ny = ux;

  const loftWing = (stations) => {
    const glassPos = [], glassUv = [];
    const roofPos = [], roofUv = [];
    const mullionGeos = [];
    const diagridGeos = [];
    const corniceGeos = [];

    const pushQuad = (arr, uvArr, a, b, c, d, u0 = 0, u1 = 1, v0 = 0, v1 = 1) => {
      arr.push(...a, ...b, ...c, ...a, ...c, ...d);
      uvArr.push(u0, v0, u1, v0, u1, v1, u0, v0, u1, v1, u0, v1);
    };

    const pts3 = (p) => [p[0], p[2], -p[1]];

    for (let i = 0; i < stations.length - 1; i++) {
      const r0 = stations[i];
      const r1 = stations[i + 1];
      const s0B = pts3(r0.sB), n0B = pts3(r0.nB), n0T = pts3(r0.nT), s0T = pts3(r0.sT);
      const s1B = pts3(r1.sB), n1B = pts3(r1.nB), n1T = pts3(r1.nT), s1T = pts3(r1.sT);

      // Glazed South & North facade walls
      pushQuad(glassPos, glassUv, s0B, s1B, s1T, s0T, 0, 2, 0, 4);
      pushQuad(glassPos, glassUv, n1B, n0B, n0T, n1T, 0, 2, 0, 4);
      // Soffit underside
      pushQuad(roofPos, roofUv, n0B, n1B, s1B, s0B);
      // Roof deck + central skylight strip
      const mid0A = [
        s0T[0] * 0.7 + n0T[0] * 0.3,
        s0T[1] * 0.7 + n0T[1] * 0.3,
        s0T[2] * 0.7 + n0T[2] * 0.3,
      ];
      const mid0B = [
        s0T[0] * 0.3 + n0T[0] * 0.7,
        s0T[1] * 0.3 + n0T[1] * 0.7,
        s0T[2] * 0.3 + n0T[2] * 0.7,
      ];
      const mid1A = [
        s1T[0] * 0.7 + n1T[0] * 0.3,
        s1T[1] * 0.7 + n1T[1] * 0.3,
        s1T[2] * 0.7 + n1T[2] * 0.3,
      ];
      const mid1B = [
        s1T[0] * 0.3 + n1T[0] * 0.7,
        s1T[1] * 0.3 + n1T[1] * 0.7,
        s1T[2] * 0.3 + n1T[2] * 0.7,
      ];
      pushQuad(roofPos, roofUv, s0T, s1T, mid1A, mid0A);
      pushQuad(roofPos, roofUv, mid0B, mid1B, n1T, n0T);
      // Skylight glazing & diagonal X-truss
      pushQuad(glassPos, glassUv, mid0A, mid1A, mid1B, mid0B, 0, 1, 0, 1);
      diagridGeos.push(
        makeStrutBetweenBl([r0.sT[0] * 0.7 + r0.nT[0] * 0.3, r0.sT[1] * 0.7 + r0.nT[1] * 0.3, r0.sT[2] + 0.1],
          [r1.sT[0] * 0.3 + r1.nT[0] * 0.7, r1.sT[1] * 0.3 + r1.nT[1] * 0.7, r1.nT[2] + 0.1], 0.12, 4),
        makeStrutBetweenBl([r0.sT[0] * 0.3 + r0.nT[0] * 0.7, r0.sT[1] * 0.3 + r0.nT[1] * 0.7, r0.nT[2] + 0.1],
          [r1.sT[0] * 0.7 + r1.nT[0] * 0.3, r1.sT[1] * 0.7 + r1.nT[1] * 0.3, r1.sT[2] + 0.1], 0.12, 4)
      );

      // Vertical mullions & roof cornice LED line
      mullionGeos.push(makeStrutBetweenBl(r0.sB, r0.sT, 0.14, 4));
      mullionGeos.push(makeStrutBetweenBl(r0.nB, r0.nT, 0.14, 4));
      corniceGeos.push(makeStrutBetweenBl([r0.sT[0], r0.sT[1], r0.sT[2] + 0.25], [r1.sT[0], r1.sT[1], r1.sT[2] + 0.25], 0.14, 4));
      corniceGeos.push(makeStrutBetweenBl([r0.nT[0], r0.nT[1], r0.nT[2] + 0.25], [r1.nT[0], r1.nT[1], r1.nT[2] + 0.25], 0.14, 4));
    }
    // End caps
    const rStart = stations[0];
    const rEnd = stations[stations.length - 1];
    pushQuad(glassPos, glassUv, pts3(rStart.nB), pts3(rStart.sB), pts3(rStart.sT), pts3(rStart.nT), 0, 2, 0, 4);
    pushQuad(glassPos, glassUv, pts3(rEnd.sB), pts3(rEnd.nB), pts3(rEnd.nT), pts3(rEnd.sT), 0, 2, 0, 4);

    const gGeo = new THREE.BufferGeometry();
    gGeo.setAttribute('position', new THREE.Float32BufferAttribute(glassPos, 3));
    gGeo.setAttribute('uv', new THREE.Float32BufferAttribute(glassUv, 2));
    gGeo.computeVertexNormals();
    const gMesh = new THREE.Mesh(gGeo, mats.mfbCurtainWall);
    group.add(gMesh);

    const rGeo = new THREE.BufferGeometry();
    rGeo.setAttribute('position', new THREE.Float32BufferAttribute(roofPos, 3));
    rGeo.setAttribute('uv', new THREE.Float32BufferAttribute(roofUv, 2));
    rGeo.computeVertexNormals();
    const rMesh = new THREE.Mesh(rGeo, mats.podiumTitanium);
    rMesh.castShadow = true;
    rMesh.receiveShadow = true;
    group.add(rMesh);

    group.add(new THREE.Mesh(safeMerge(mullionGeos), mats.mullionDark));
    group.add(new THREE.Mesh(safeMerge(diagridGeos), mats.brushedStainless));
    group.add(new THREE.Mesh(safeMerge(corniceGeos), mats.ledRibbon));
  };

  // MFB South-West + South-East Boomerang Wing
  const swStations = [];
  const cxJ0 = -98.0 - 27.8 * ux, cyJ0 = 17.0 - 27.8 * uy;
  const xsJ0 = cxJ0 - 39.8 * nx, ysJ0 = cyJ0 - 39.8 * ny;
  const xnJ0 = cxJ0 + 24.7 * nx, ynJ0 = cyJ0 + 24.7 * ny;
  for (let i = 0; i <= 16; i++) {
    const t = i / 16;
    const xs = -222.5 + t * (xsJ0 + 222.5);
    const ys = -48.0 * (1 - t) + ysJ0 * t - 7.5 * Math.sin(Math.PI * t);
    const xn = -212.5 * (1 - t) + xnJ0 * t - 4.0 * Math.sin(Math.PI * t);
    const yn = 40.5 * (1 - t) + ynJ0 * t + 3.0 * Math.sin(Math.PI * t);
    const zBot = Math.max(0, 19.5 * Math.pow(Math.max(0, 1 - t / 0.24), 1.35));
    const hs = 44.8 - 8.6 * Math.pow(t, 0.9) + 1.2 * Math.sin(Math.PI * t);
    const hn = 40.5 - 6.1 * Math.pow(t, 0.9) + 1.8 * Math.sin(Math.PI * t);
    swStations.push({
      sB: [xs, ys, zBot],
      nB: [xn, yn, zBot * 0.72],
      nT: [xn + 1.8 * (1 - t), yn, hn],
      sT: [xs + 1.8 * (1 - t), ys, hs],
    });
  }
  for (let i = 1; i <= 12; i++) {
    const t = i / 12;
    const sv = -27.8 + t * 55.6;
    const cxs = -98.0 + sv * ux, cys = 17.0 + sv * uy;
    const uIn = -24.7 - 2.6 * Math.sin(Math.PI * t);
    const uOut = -39.8 + 4.5 * Math.pow(t, 1.2);
    swStations.push({
      sB: [cxs + uOut * nx, cys + uOut * ny, 0],
      nB: [cxs + uIn * nx, cys + uIn * ny, 0],
      nT: [cxs + uIn * nx, cys + uIn * ny, 34.4 + 2.1 * Math.sin(Math.PI * t)],
      sT: [cxs + uOut * nx, cys + uOut * ny, 36.2 + 2.4 * Math.sin(Math.PI * t) - 2.5 * Math.pow(t, 1.5)],
    });
  }
  loftWing(swStations);

  // MFB North-West + North-East Boomerang Wing
  const nwStations = [];
  for (let i = 0; i <= 20; i++) {
    const t = i / 20;
    if (t <= 0.55) {
      const tl = t / 0.55;
      const sv = -27.8 + tl * 55.6;
      const cxs = -98.0 + sv * ux, cys = 17.0 + sv * uy;
      const uIn = 24.7 + 2.6 * Math.sin(Math.PI * tl);
      const uOut = 44.5 + 3.0 * Math.sin(Math.PI * tl);
      nwStations.push({
        sB: [cxs + uIn * nx, cys + uIn * ny, 0],
        nB: [cxs + uOut * nx, cys + uOut * ny, 0],
        nT: [cxs + uOut * nx, cys + uOut * ny, 39.2 + 3.0 * Math.sin(Math.PI * tl)],
        sT: [cxs + uIn * nx, cys + uIn * ny, 34.4 + 2.2 * Math.sin(Math.PI * tl)],
      });
    } else {
      const tl = (t - 0.55) / 0.45;
      const cx0 = -98.0 + 27.8 * ux, cy0 = 17.0 + 27.8 * uy;
      const xs0 = cx0 + 24.7 * nx, ys0 = cy0 + 24.7 * ny;
      const xn0 = cx0 + 44.5 * nx, yn0 = cy0 + 44.5 * ny;
      const xs = xs0 * (1 - tl) - 29.5 * tl + 3.5 * Math.sin(Math.PI * tl);
      const ys = ys0 * (1 - tl) + 104.5 * tl;
      const xn = xn0 * (1 - tl) - 72.0 * tl - 3.0 * Math.sin(Math.PI * tl);
      const yn = yn0 * (1 - tl) + 109.2 * tl;
      const zBot = Math.max(0, 7.5 * Math.pow(Math.max(0, (tl - 0.65) / 0.35), 1.3));
      nwStations.push({
        sB: [xs, ys, zBot],
        nB: [xn, yn, zBot],
        nT: [xn, yn, 39.2 * (1 - tl) + 32.5 * tl],
        sT: [xs, ys, 34.4 * (1 - tl) + 28.5 * tl],
      });
    }
  }
  loftWing(nwStations);

  // Grand Atrium Vaulted ETFE Roof + Lattice Arches + Concave Glass End Walls
  const atrSteps = 20, atrCols = 10;
  const etfePos = [];
  const atrRibGeos = [];
  const gridPts = [];
  for (let s = 0; s <= atrSteps; s++) {
    const t = s / atrSteps;
    const sv = -27.5 + t * 55.0;
    const cxA = -98.0 + sv * ux, cyA = 17.0 + sv * uy;
    const wHalf = 24.7 + 2.6 * Math.sin(Math.PI * t);
    const zSpring = 34.3 + 2.15 * Math.sin(Math.PI * t);
    const zCrown = 9.2 + 2.8 * Math.sin(Math.PI * t);
    const row = [];
    for (let c = 0; c <= atrCols; c++) {
      const un = -1 + 2 * (c / atrCols);
      const arch = Math.pow(Math.cos(un * Math.PI * 0.5), 0.8);
      row.push([cxA + nx * (un * wHalf), cyA + ny * (un * wHalf), zSpring + zCrown * arch]);
    }
    gridPts.push(row);
  }
  for (let s = 0; s < atrSteps; s++) {
    for (let c = 0; c < atrCols; c++) {
      const p00 = gridPts[s][c], p10 = gridPts[s + 1][c];
      const p11 = gridPts[s + 1][c + 1], p01 = gridPts[s][c + 1];
      etfePos.push(
        p00[0], p00[2], -p00[1],
        p10[0], p10[2], -p10[1],
        p11[0], p11[2], -p11[1],
        p00[0], p00[2], -p00[1],
        p11[0], p11[2], -p11[1],
        p01[0], p01[2], -p01[1]
      );
      atrRibGeos.push(makeStrutBetweenBl(p00, p01, 0.16, 4));
      atrRibGeos.push(makeStrutBetweenBl(p00, p10, 0.12, 4));
    }
  }
  const etfeGeo = new THREE.BufferGeometry();
  etfeGeo.setAttribute('position', new THREE.Float32BufferAttribute(etfePos, 3));
  etfeGeo.computeVertexNormals();
  group.add(new THREE.Mesh(etfeGeo, mats.etfeMembrane));
  group.add(new THREE.Mesh(safeMerge(atrRibGeos), mats.mullionDark));

  // Atrium End Curtain Walls (SE s=-27.5 & NE s=+27.5) with Revolving Entrance Doors
  const endWallPos = [];
  const endRibs = [];
  for (const [sEnd, signEnd] of [[-27.5, -1], [27.5, 1]]) {
    const cxE = -98.0 + sEnd * ux, cyE = 17.0 + sEnd * uy;
    const wE = 24.4, zTop = 34.3, bays = 14;
    for (let b = 0; b < bays; b++) {
      const u0 = -wE + (2 * wE * b) / bays;
      const u1 = -wE + (2 * wE * (b + 1)) / bays;
      const bow0 = 2.6 * Math.cos((u0 / wE) * Math.PI * 0.5) * (-signEnd);
      const bow1 = 2.6 * Math.cos((u1 / wE) * Math.PI * 0.5) * (-signEnd);
      const x0 = cxE + nx * u0 + ux * bow0, y0 = cyE + ny * u0 + uy * bow0;
      const x1 = cxE + nx * u1 + ux * bow1, y1 = cyE + ny * u1 + uy * bow1;
      // Leave center revolving door bay walkable at ground!
      const isDoor = Math.abs(0.5 * (u0 + u1)) < 4.5;
      const zBot = isDoor ? 3.5 : 0.0;
      endWallPos.push(
        x0, zBot, -y0, x1, zBot, -y1, x1, zTop, -y1,
        x0, zBot, -y0, x1, zTop, -y1, x0, zTop, -y0
      );
      endRibs.push(makeStrutBetweenBl([x0, y0, zBot], [x0, y0, zTop], 0.1, 4));
      for (const zt of [7.6, 15.2, 22.8, 30.4]) {
        endRibs.push(makeStrutBetweenBl([x0, y0, zt], [x1, y1, zt], 0.08, 4));
      }
    }
  }
  const endGeo = new THREE.BufferGeometry();
  endGeo.setAttribute('position', new THREE.Float32BufferAttribute(endWallPos, 3));
  endGeo.computeVertexNormals();
  group.add(new THREE.Mesh(endGeo, mats.atriumGlass));
  group.add(new THREE.Mesh(safeMerge(endRibs), mats.mullionDark));

  // Ø19m Geodesic Mirror Stainless Steel Planetarium Sphere (-89.2, +10.8, +21.0)
  const plCenter = to3(-89.2, 10.8, 21.0);
  const plSphere = new THREE.Mesh(new THREE.IcosahedronGeometry(9.5, 2), mats.planetariumMirror);
  plSphere.position.copy(plCenter);
  plSphere.name = 'Lakhta_Planetarium_Sphere_19m';
  group.add(plSphere);

  const plWire = new THREE.Mesh(
    new THREE.IcosahedronGeometry(9.53, 2),
    new THREE.MeshBasicMaterial({ color: 0x1a2026, wireframe: true })
  );
  plWire.position.copy(plCenter);
  group.add(plWire);

  // Eastern Visitor Entrance Pavilion "Вход №13" (Y[-76..+124], open walkthrough arch Y[-36..+4])
  const epPos = [], epRoofPos = [], epFins = [];
  const epProfile = (t) => {
    const yEp = -76.0 + t * 200.0;
    const taper = Math.sin(Math.PI * (0.06 + 0.88 * Math.min(1, Math.max(0, t))));
    const tVis = Math.min(1, Math.max(0, (yEp + 64.0) / 182.0));
    const xIn = 41.0 + 11.0 * Math.pow(tVis, 1.3) + 3.5 * Math.pow(Math.max(0, (yEp - 55.0) / 71.0), 1.4);
    const xOut = Math.max(72.0 + 32.0 * Math.pow(Math.sin(Math.PI * 0.5 * tVis), 1.15), 81.5)
      + 18.0 * Math.pow(Math.max(0, (-28.0 - yEp) / 46.0), 1.4)
      + 9.0 * Math.pow(Math.max(0, (yEp - 55.0) / 71.0), 1.4);
    const baseH = 9.0 + 9.6 * taper;
    let hEp = baseH;
    if (yEp >= -36 && yEp <= 4) {
      const uA = (yEp + 16) / 20;
      hEp = 25.0 + 1.8 * Math.cos(Math.PI * 0.5 * uA);
    } else if (yEp > -52 && yEp < -36) {
      const sr = (yEp + 52) / 16;
      const sm = sr * sr * (3 - 2 * sr);
      hEp = baseH * (1 - sm) + 25.0 * sm;
    } else if (yEp > 4 && yEp < 24) {
      const sr = (24 - yEp) / 20;
      const sm = sr * sr * (3 - 2 * sr);
      hEp = baseH * (1 - sm) + 25.0 * sm;
    }
    return { yEp, xIn, xOut, hEp };
  };
  let prevEp = null;
  for (let s = 0; s <= 40; s++) {
    const cur = epProfile(s / 40);
    if (prevEp) {
      const ym = 0.5 * (prevEp.yEp + cur.yEp);
      const inPortal = ym > -36 && ym < 4;
      if (!inPortal) {
        epPos.push(
          prevEp.xOut, 0.4, -prevEp.yEp, cur.xOut, 0.4, -cur.yEp, cur.xOut, cur.hEp - 1.2, -cur.yEp,
          prevEp.xOut, 0.4, -prevEp.yEp, cur.xOut, cur.hEp - 1.2, -cur.yEp, prevEp.xOut, prevEp.hEp - 1.2, -prevEp.yEp,
          cur.xIn, 0.4, -cur.yEp, prevEp.xIn, 0.4, -prevEp.yEp, prevEp.xIn, prevEp.hEp * 0.78, -prevEp.yEp,
          cur.xIn, 0.4, -cur.yEp, prevEp.xIn, prevEp.hEp * 0.78, -prevEp.yEp, cur.xIn, cur.hEp * 0.78, -cur.yEp
        );
        epFins.push(makeStrutBetweenBl([cur.xOut + 0.2, cur.yEp, 0.4], [cur.xOut + 0.2, cur.yEp, cur.hEp - 1.2], 0.14, 4));
      }
      // Continuous aerodynamic canopy roof
      epRoofPos.push(
        prevEp.xIn - 1.5, prevEp.hEp * 0.80, -prevEp.yEp,
        prevEp.xOut + 2.8, prevEp.hEp, -prevEp.yEp,
        cur.xOut + 2.8, cur.hEp, -cur.yEp,
        prevEp.xIn - 1.5, prevEp.hEp * 0.80, -prevEp.yEp,
        cur.xOut + 2.8, cur.hEp, -cur.yEp,
        cur.xIn - 1.5, cur.hEp * 0.80, -cur.yEp
      );
    }
    prevEp = cur;
  }
  const epWallGeo = new THREE.BufferGeometry();
  epWallGeo.setAttribute('position', new THREE.Float32BufferAttribute(epPos, 3));
  epWallGeo.computeVertexNormals();
  group.add(new THREE.Mesh(epWallGeo, mats.atriumGlass));

  const epRoofGeo = new THREE.BufferGeometry();
  epRoofGeo.setAttribute('position', new THREE.Float32BufferAttribute(epRoofPos, 3));
  epRoofGeo.computeVertexNormals();
  const epRoofMesh = new THREE.Mesh(epRoofGeo, mats.podiumTitanium);
  epRoofMesh.castShadow = true;
  group.add(epRoofMesh);
  group.add(new THREE.Mesh(safeMerge(epFins), mats.mullionDark));

  // 105m Tubular Steel Grand Entrance Arch "Арка А1-А6" at X=+114m, Y=-14m
  const archCx = 114.0, archCy = -14.0, archSpan = 96.0, archH = 25.5, archW = 10.5, archSteps = 28;
  const archSteelGeos = [], archDarkGeos = [], archGlassGeos = [];
  const chW = [], chE = [], chTop = [];
  for (let s = 0; s <= archSteps; s++) {
    const u = -0.5 + s / archSteps;
    const yl = archCy + u * archSpan;
    const zl = archH * Math.max(0, 1 - Math.pow(2 * u, 2));
    const hw = (archW * 0.5) * (1 - 0.35 * (1 - Math.pow(2 * u, 2)));
    chW.push([archCx - hw, yl, zl]);
    chE.push([archCx + hw, yl, zl]);
    chTop.push([archCx, yl, zl + 2.4]);
  }
  for (let s = 0; s < archSteps; s++) {
    archSteelGeos.push(
      makeStrutBetweenBl(chW[s], chW[s + 1], 0.28, 6),
      makeStrutBetweenBl(chE[s], chE[s + 1], 0.28, 6),
      makeStrutBetweenBl(chTop[s], chTop[s + 1], 0.24, 6)
    );
    archDarkGeos.push(
      makeStrutBetweenBl(chW[s], chE[s], 0.14, 5),
      makeStrutBetweenBl(chW[s], chTop[s], 0.13, 5),
      makeStrutBetweenBl(chE[s], chTop[s], 0.13, 5),
      makeStrutBetweenBl(chW[s], chTop[s + 1], 0.10, 4),
      makeStrutBetweenBl(chE[s], chTop[s + 1], 0.10, 4)
    );
    if (s >= 2 && s <= archSteps - 2) {
      const ym = 0.5 * (chTop[s][1] + chTop[s + 1][1]);
      const zt = 0.5 * (chW[s][2] + chW[s + 1][2]);
      const finH = (ym >= -38 && ym <= 6) ? Math.min(2.4, Math.max(0.6, zt - 17.4)) : Math.max(1.8, zt * 0.36);
      archGlassGeos.push(makeBoxInBl(archCx, ym, zt - finH * 0.5, archW * 0.82, 0.08, finH));
    }
  }
  group.add(new THREE.Mesh(safeMerge(archSteelGeos), mats.brushedStainless));
  group.add(new THREE.Mesh(safeMerge(archDarkGeos), mats.mullionDark));
  group.add(new THREE.Mesh(safeMerge(archGlassGeos), mats.atriumGlass));

  return { group, plSphere };
}

/**
 * Builds rich walkable interiors (built lazily on demand when entering interiors or X-Ray):
 * 1. Entrance #13 Lobby (terrazzo, S-curve white benches w/ LED coves, spiral 28-tread oak staircase, turnstiles)
 * 2. 3F-4F Excursion Hall (glowing Baltic masterplan table w/ Lakhta 1, MFB, Lakhta 2 & 3 models, escalator)
 * 3. MFB Central Vaulted Atrium (5-tier curved mezzanines, 2 criss-crossing skybridges, Ficus planters, inner Planetarium seats & Ohira starball)
 * 4. 7-Story Transformer Hall (494 tiered burgundy velvet seats, stage, walnut acoustic baffles)
 * 5. -1 Subterranean Logistics Tunnel (yellow H-posts, HVAC ducts, red watermist mains, semi-truck)
 * 6. L75 Sky-Restaurant, L83 Observation Deck (5 optical telescopes, benches, Russian Post kiosk), L88 300T Pendulum TMD & L89 Spire Stair
 */
export function buildComplexInteriorsSuite(mats) {
  const root = new THREE.Group();
  root.name = 'Lakhta_Interiors_Suite';

  const whiteGeos = [], woodGeos = [], steelGeos = [], darkGeos = [], ledGeos = [],
    glassGeos = [], velvetGeos = [], leafGeos = [], barkGeos = [], cyanGeos = [],
    yellowGeos = [], redGeos = [], terrazzoGeos = [];

  // 1. ENTRANCE #13 PAVILION INTERIOR (X=+44..+92, Y=-10..+46)
  terrazzoGeos.push(makeBoxInBl(68.0, 22.0, 0.28, 36.0, 56.0, 0.4));
  // 4 Revolving glass door drums at Y=+4
  for (const dx of [64.0, 72.0]) {
    const drum = new THREE.CylinderGeometry(1.75, 1.75, 3.4, 16, 1, true);
    drum.translate(dx, 2.0, -4.0);
    glassGeos.push(drum);
  }
  // Undulating S-curve white ribbon benches with warm LED underglow
  for (let i = 0; i < 16; i++) {
    const t = i / 15;
    const bx = 66.0 + Math.sin(t * Math.PI * 1.6) * 5.5;
    const by = 14.0 + t * 24.0;
    const ang = Math.cos(t * Math.PI * 1.6) * 0.45;
    whiteGeos.push(makeBoxInBl(bx, by, 0.65, 1.4, 2.1, 0.55, ang));
    woodGeos.push(makeBoxInBl(bx, by, 0.94, 1.15, 2.05, 0.08, ang));
    ledGeos.push(makeBoxInBl(bx, by, 0.36, 1.25, 2.0, 0.06, ang));
  }
  // 28-tread spiral oak staircase joining 2F mezzanine (centered at X=58, Y=30)
  for (let st = 0; st < 28; st++) {
    const ang = (st / 28) * Math.PI * 1.65;
    const r = 3.2;
    const sz = 0.5 + (st / 28) * 4.5;
    woodGeos.push(makeBoxInBl(58.0 + r * Math.cos(ang), 30.0 + r * Math.sin(ang), sz, 1.8, 0.42, 0.14, ang));
    whiteGeos.push(makeBoxInBl(58.0 + (r + 0.9) * Math.cos(ang), 30.0 + (r + 0.9) * Math.sin(ang), sz + 0.45, 0.08, 0.42, 0.95, ang));
  }
  // Security rotunda + turnstiles
  for (let i = 0; i < 18; i++) {
    const a = (i / 18) * Math.PI * 1.4;
    woodGeos.push(makeBoxInBl(73.0 + 3.8 * Math.cos(a), 18.0 + 3.8 * Math.sin(a), 1.9, 0.18, 0.18, 3.2, a));
  }
  for (let i = 0; i < 6; i++) {
    steelGeos.push(makeBoxInBl(65.0 + i * 1.1, 22.0, 0.95, 0.16, 1.35, 1.0));
  }

  // 2. 3F-4F EXCURSION HALL & INTERACTIVE MASTERPLAN TABLE (X=+4..+14, Y=-24..-14, Z=8.4..16.8m)
  darkGeos.push(makeBoxInBl(6.5, -18.0, 8.45, 18.0, 16.0, 0.2));
  // Glowing aqua Baltic masterplan table
  cyanGeos.push(makeBoxInBl(5.2, -16.5, 9.45, 6.2, 3.8, 0.18, 0.45));
  whiteGeos.push(makeBoxInBl(5.2, -16.5, 8.95, 6.0, 3.6, 0.85, 0.45));
  // Miniature models on table: Lakhta 1 (462m @ 1:250 = 1.85m), Lakhta 2 (2.8m), Lakhta 3 (2.2m)
  const mini1 = new THREE.ConeGeometry(0.16, 1.85, 5);
  mini1.translate(5.2, 10.45, 16.5);
  steelGeos.push(mini1);
  const mini2 = new THREE.ConeGeometry(0.18, 2.6, 6);
  mini2.translate(6.6, 10.8, 17.4);
  steelGeos.push(mini2);
  const mini3 = new THREE.ConeGeometry(0.15, 2.0, 5);
  mini3.translate(4.1, 10.5, 15.6);
  steelGeos.push(mini3);
  // 3F->4F Escalator
  for (let es = 0; es < 14; es++) {
    const t = es / 13;
    woodGeos.push(makeBoxInBl(10.5, -21.0 + t * 7.0, 8.6 + t * 4.2, 1.2, 0.45, 0.18));
    glassGeos.push(makeBoxInBl(9.85, -21.0 + t * 7.0, 9.4 + t * 4.2, 0.06, 0.55, 1.0));
  }

  // 3. MFB CENTRAL ATRIUM: 5-TIER MEZZANINES, DUAL GULL-WING SKYBRIDGES, PLANTERS & INNER PLANETARIUM
  const uDx = 55.0, uDy = 48.66;
  const uLen = Math.hypot(uDx, uDy);
  const ux = uDx / uLen, uy = uDy / uLen;
  const nx = -uy, ny = ux;
  const atrAng = Math.atan2(uy, ux);

  // Atrium terrazzo floor
  terrazzoGeos.push(makeBoxInBl(-98.0, 17.0, 0.18, 56.0, 50.0, 0.36, atrAng));

  // 5-tier curved glazed mezzanine balconies along SE & NW atrium flanks
  for (let tier = 1; tier <= 5; tier++) {
    const tz = tier * 5.2;
    for (const side of [-1, 1]) {
      const cxM = -98.0 + side * 22.8 * nx;
      const cyM = 17.0 + side * 22.8 * ny;
      whiteGeos.push(makeBoxInBl(cxM, cyM, tz, 52.0, 4.2, 0.38, atrAng));
      glassGeos.push(makeBoxInBl(cxM - side * 2.0 * nx, cyM - side * 2.0 * ny, tz + 0.72, 52.0, 0.08, 1.15, atrAng));
      steelGeos.push(makeBoxInBl(cxM - side * 2.0 * nx, cyM - side * 2.0 * ny, tz + 1.32, 52.0, 0.12, 0.08, atrAng));
    }
  }

  // Dual criss-crossing gull-wing white ribbon skybridges with warm LED soffits
  for (const [zBase, yawOff] of [[14.5, 0.22], [22.2, -0.22]]) {
    for (let i = 0; i < 16; i++) {
      const t = -0.5 + i / 15;
      const arc = Math.sin(t * Math.PI) * 1.2;
      const sx = -98.0 + t * 44.0 * Math.cos(atrAng + Math.PI * 0.5 + yawOff);
      const sy = 17.0 + t * 44.0 * Math.sin(atrAng + Math.PI * 0.5 + yawOff);
      whiteGeos.push(makeBoxInBl(sx, sy, zBase + arc, 3.6, 3.2, 0.55, atrAng + yawOff));
      ledGeos.push(makeBoxInBl(sx, sy, zBase + arc - 0.30, 3.2, 2.8, 0.08, atrAng + yawOff));
      glassGeos.push(makeBoxInBl(sx - 1.6, sy, zBase + arc + 0.85, 0.08, 3.2, 1.15, atrAng + yawOff));
      glassGeos.push(makeBoxInBl(sx + 1.6, sy, zBase + arc + 0.85, 0.08, 3.2, 1.15, atrAng + yawOff));
    }
  }

  // Branching Ficus trees in white polygonal planters across Atrium concourse (clear of Planetarium sightline)
  for (const [fx, fy] of [[-116, 14], [-104, 24], [-92, 33], [-80, 36], [-115, -2]]) {
    whiteGeos.push(makeBoxInBl(fx, fy, 0.45, 2.8, 2.4, 0.70, atrAng));
    const trunk = new THREE.CylinderGeometry(0.14, 0.22, 5.2, 7);
    trunk.translate(fx, 3.0, -fy);
    barkGeos.push(trunk);
    for (let b = 0; b < 6; b++) {
      const ba = (b / 6) * Math.PI * 2;
      const crown = new THREE.IcosahedronGeometry(0.75, 2);
      crown.scale(1.15, 0.58, 1.15);
      crown.translate(fx + Math.cos(ba) * 0.95, 5.3 + (b % 2) * 0.55, -(fy + Math.sin(ba) * 0.95));
      leafGeos.push(crown);
    }
  }

  // Planetarium inner auditorium (inside (-89.2, +10.8, +21.0)): tiered curved rows & Ohira starball
  for (let tier = 0; tier < 5; tier++) {
    const r = 3.2 + tier * 1.15;
    const zTier = 17.5 + tier * 0.48;
    for (let s = 0; s < 12; s++) {
      const a = -0.7 + (s / 11) * 1.4;
      velvetGeos.push(makeBoxInBl(-89.2 + r * Math.cos(a), 10.8 + r * Math.sin(a), zTier, 0.65, 0.65, 0.75, a));
    }
  }
  const starball = new THREE.SphereGeometry(0.58, 12, 10);
  starball.translate(-89.2, 19.6, -10.8);
  steelGeos.push(starball);

  // 4. 7-STORY TRANSFORMER HALL (MFB South Wing: X=-178..-148, Y=-34..-12)
  woodGeos.push(makeBoxInBl(-163.0, -23.0, 0.3, 30.0, 22.0, 0.4));
  // 14 tiered burgundy seating rows (494 seats representation)
  for (let row = 0; row < 14; row++) {
    const rx = -175.0 + row * 1.1;
    const rz = 5.5 - row * 0.32;
    whiteGeos.push(makeBoxInBl(rx, -23.0, rz - 0.35, 1.05, 18.0, 0.5));
    for (let seat = -8; seat <= 8; seat++) {
      velvetGeos.push(makeBoxInBl(rx, -23.0 + seat * 1.0, rz + 0.35, 0.55, 0.58, 0.85));
    }
  }
  // Stage + 4-story media backdrop + smoked walnut acoustic baffles
  woodGeos.push(makeBoxInBl(-153.0, -23.0, 1.1, 8.0, 18.0, 1.1));
  cyanGeos.push(makeBoxInBl(-149.2, -23.0, 11.5, 0.35, 17.0, 16.0));
  for (let b = 0; b < 14; b++) {
    woodGeos.push(makeBoxInBl(-174.0 + b * 1.8, -12.4, 13.0, 0.45, 0.75, 22.0));
    woodGeos.push(makeBoxInBl(-174.0 + b * 1.8, -33.6, 13.0, 0.45, 0.75, 22.0));
  }

  // 5. -1 SUBTERRANEAN LOGISTICS TUNNEL (X=-115..-78, Y=+8..+28, Z=-8.5..-3.2m)
  terrazzoGeos.push(makeBoxInBl(-96.0, 18.0, -8.6, 38.0, 10.5, 0.4, 0.72));
  for (let i = 0; i < 8; i++) {
    const t = -0.5 + i / 7;
    const tx = -96.0 + t * 32.0 * Math.cos(0.72);
    const ty = 18.0 + t * 32.0 * Math.sin(0.72);
    yellowGeos.push(makeBoxInBl(tx - 3.5, ty + 3.5, -6.0, 0.42, 0.42, 5.2, 0.72));
    yellowGeos.push(makeBoxInBl(tx + 3.5, ty - 3.5, -6.0, 0.42, 0.42, 5.2, 0.72));
    redGeos.push(makeBoxInBl(tx, ty, -3.6, 0.16, 8.2, 0.16, 0.72));
    steelGeos.push(makeBoxInBl(tx, ty, -3.1, 1.4, 8.2, 0.55, 0.72));
  }
  // Parked service semi-truck inside tunnel
  whiteGeos.push(makeBoxInBl(-100.5, 14.2, -6.5, 9.5, 2.5, 3.2, 0.72));
  yellowGeos.push(makeBoxInBl(-94.2, 19.6, -6.8, 3.2, 2.45, 2.6, 0.72));

  // 6. L75 SKY-RESTAURANT (Z=310.8m) & L83-L86 OBSERVATION DECK (Z=346.0m) + L88 300T TMD & L89 SPIRE STAIR
  const upperGroup = new THREE.Group();
  upperGroup.name = 'Lakhta_Upper_Interiors';
  const uWhite = [], uWood = [], uSteel = [], uLed = [], uVelvet = [], uCyan = [];
  const zL75 = 74 * FLOOR_HEIGHT;
  const thL75 = getTwistAngle(zL75 + 0.5);
  for (const bayK of [1, 2, 3]) {
    const angB = thL75 + bayK * ((Math.PI * 2) / 5);
    for (let t = 0; t < 3; t++) {
      const r = 13.5 + t * 3.2;
      const rx = r * Math.cos(angB), ry = r * Math.sin(angB);
      uWood.push(makeBoxInBl(rx, ry, zL75 + 0.75, 1.2, 1.2, 0.08, angB));
      uVelvet.push(makeBoxInBl(rx - 0.9, ry, zL75 + 0.45, 0.55, 1.2, 0.75, angB));
      uLed.push(makeBoxInBl(rx, ry, zL75 + 2.8, 0.35, 0.35, 0.25));
    }
  }
  const zObs = 344.5;
  const thObs = getTwistAngle(zObs);
  for (let k = 0; k < 5; k++) {
    const a = thObs + k * ((Math.PI * 2) / 5);
    const tx = 12.2 * Math.cos(a), ty = 12.2 * Math.sin(a);
    uSteel.push(makeBoxInBl(tx, ty, zObs + 0.75, 0.16, 0.16, 1.35));
    uSteel.push(makeBoxInBl(tx, ty, zObs + 1.48, 0.65, 0.34, 0.18, a));
    uWood.push(makeBoxInBl(9.8 * Math.cos(a + 0.2), 9.8 * Math.sin(a + 0.2), zObs + 0.45, 2.2, 0.65, 0.45, a + 0.2));
  }
  uWhite.push(makeBoxInBl(4.2, -1.8, zObs + 1.0, 1.1, 1.8, 1.9, 0.4));
  uCyan.push(makeBoxInBl(4.2, -1.8, zObs + 2.02, 1.15, 1.85, 0.16, 0.4));

  const tmdCyl = new THREE.CylinderGeometry(3.2, 3.2, 3.6, 20);
  tmdCyl.translate(0, 372.5, 0);
  uSteel.push(tmdCyl);
  for (let k = 0; k < 4; k++) {
    const a = k * (Math.PI * 0.5);
    uSteel.push(makeStrutBetweenBl([0, 0, 377.0], [2.8 * Math.cos(a), 2.8 * Math.sin(a), 374.0], 0.08, 5));
  }
  for (let st = 0; st < 85; st++) {
    const sz = 377.5 + st * 0.80;
    const sa = st * 0.35;
    uSteel.push(makeBoxInBl(1.4 * Math.cos(sa), 1.4 * Math.sin(sa), sz, 0.85, 0.28, 0.06, sa));
  }
  const addUpper = (geos, mat) => {
    if (!geos.length) return;
    const m = safeMerge(geos);
    if (m) upperGroup.add(new THREE.Mesh(m, mat));
  };
  addUpper(uWhite, mats.whiteSculpt);
  addUpper(uWood, mats.woodWarm);
  addUpper(uSteel, mats.brushedStainless);
  addUpper(uLed, mats.interiorWarmLed);
  addUpper(uVelvet, mats.velvetBurgundy);
  addUpper(uCyan, mats.portCyanLed);
  root.add(upperGroup);
  root.userData.upperGroup = upperGroup;

  const addMerged = (geos, mat) => {
    if (!geos.length) return;
    const m = safeMerge(geos);
    if (m) root.add(new THREE.Mesh(m, mat));
  };
  addMerged(terrazzoGeos, mats.terrazzoFloor);
  addMerged(whiteGeos, mats.whiteSculpt);
  addMerged(woodGeos, mats.woodWarm);
  addMerged(steelGeos, mats.brushedStainless);
  addMerged(darkGeos, mats.mullionDark);
  addMerged(ledGeos, mats.interiorWarmLed);
  addMerged(glassGeos, mats.atriumGlass);
  addMerged(velvetGeos, mats.velvetBurgundy);
  addMerged(leafGeos, mats.foliageLeaf);
  addMerged(barkGeos, mats.barkWood);
  addMerged(cyanGeos, mats.portCyanLed);
  addMerged(yellowGeos, mats.craneYellow);
  addMerged(redGeos, mats.watermistRed);

  return root;
}
