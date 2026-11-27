import * as THREE from 'three';

export const TOTAL_HEIGHT = 462.0;
export const NUM_FLOORS = 86;
export const FLOOR_HEIGHT = 4.20;
export const TOWER_TOP_HEIGHT = NUM_FLOORS * FLOOR_HEIGHT; // 361.20m
export const L83_ELEVATION = 83 * FLOOR_HEIGHT; // 348.60m
export const L88_ELEVATION = 377.35;
export const TOTAL_TWIST_DEG = 90.0;
export const TWIST_PER_FLOOR_DEG = 0.82;
export const TOTAL_TWIST_RAD = (TOTAL_TWIST_DEG * Math.PI) / 180.0;

export const CORE_RADIUS_L1_58 = 13.05;
export const CORE_RADIUS_L59_80 = 10.50;
export const CORE_RADIUS_L88 = 7.50;
export const PLAN_ROT_RAD = (33.75 * Math.PI) / 180.0;

/** Convert Blender Z-up (x, y, z) to Three.js Y-up (x, z, -y). */
export function to3(x, y, z = 0) {
  return new THREE.Vector3(x, z, -y);
}

export function getTwistAngle(z) {
  if (z <= TOWER_TOP_HEIGHT) {
    const fl = z / FLOOR_HEIGHT;
    return (fl * TWIST_PER_FLOOR_DEG * Math.PI) / 180.0;
  }
  const s = Math.max(0, Math.min(1, (z - TOWER_TOP_HEIGHT) / (TOTAL_HEIGHT - TOWER_TOP_HEIGHT)));
  const topFlTwist = (NUM_FLOORS * TWIST_PER_FLOOR_DEG * Math.PI) / 180.0;
  return topFlTwist + s * (TOTAL_TWIST_RAD - topFlTwist);
}

export function getRadii(z) {
  const zBelly = 67.2;
  const rBase = 29.2;
  const rBelly = 32.8;
  let rTip;
  if (z <= zBelly) {
    const zc = Math.max(0, z);
    rTip = rBelly - (rBelly - rBase) * Math.pow((zBelly - zc) / zBelly, 2.0);
  } else {
    const u = Math.min(1, Math.max(0, (z - zBelly) / (TOTAL_HEIGHT - zBelly)));
    const ogive = 1.0 - Math.pow(u, 1.90);
    rTip = 0.06 + (rBelly - 0.06) * Math.max(0, ogive);
  }
  const tSp = Math.min(1, Math.max(0, (z - TOWER_TOP_HEIGHT) / (449.0 - TOWER_TOP_HEIGHT)));
  const sSp = tSp * tSp * (3.0 - 2.0 * tSp);
  const valleyRatio = 0.745 * (1.0 - sSp) + 0.62 * sSp;
  return [Math.max(0.06, rTip), Math.max(0.04, rTip * valleyRatio)];
}

export function petalProfileFactor(u) {
  const halfPetal = Math.PI / 5.0;
  const au = Math.min(1.0, Math.abs(u) / halfPetal);
  return 0.74 * (1.0 - Math.pow(au, 1.25)) + 0.26 * Math.max(0.0, Math.cos(2.5 * u));
}

export function samplePetalStarContour(z, ptsPerPetal = 8) {
  const theta0 = getTwistAngle(z);
  const [rTip, rValley] = getRadii(z);
  const pts = [];
  const stepAng = (2.0 * Math.PI) / 5.0;
  for (let k = 0; k < 5; k++) {
    const phiK = theta0 + k * stepAng;
    for (let i = 0; i < ptsPerPetal; i++) {
      const u = -Math.PI / 5.0 + (i / ptsPerPetal) * (2.0 * Math.PI / 5.0);
      const r = rValley + (rTip - rValley) * petalProfileFactor(u);
      const ang = phiK + u;
      pts.push([r * Math.cos(ang), r * Math.sin(ang)]);
    }
  }
  return pts;
}

export function getCoreRadius(z) {
  if (z <= 58 * FLOOR_HEIGHT) return CORE_RADIUS_L1_58;
  if (z <= 80 * FLOOR_HEIGHT) {
    const s = (z - 58 * FLOOR_HEIGHT) / (22 * FLOOR_HEIGHT);
    return CORE_RADIUS_L1_58 * (1.0 - s) + CORE_RADIUS_L59_80 * s;
  }
  if (z <= L88_ELEVATION) {
    const s = (z - 80 * FLOOR_HEIGHT) / (L88_ELEVATION - 80 * FLOOR_HEIGHT);
    return CORE_RADIUS_L59_80 * (1.0 - s) + CORE_RADIUS_L88 * s;
  }
  return CORE_RADIUS_L88;
}

export function getCoreWallThickness(z) {
  if (z < 0) return 2.5;
  if (z <= 1 * FLOOR_HEIGHT) return 2.0;
  if (z <= 3 * FLOOR_HEIGHT) return 1.7;
  if (z <= 5 * FLOOR_HEIGHT) return 1.4;
  if (z <= 7 * FLOOR_HEIGHT) return 1.1;
  if (z <= 67 * FLOOR_HEIGHT) return 0.8;
  if (z <= 80 * FLOOR_HEIGHT) return 0.6;
  return 0.4;
}

export function getCoreClearRadius(fl) {
  const zCheck = fl <= 0 ? 0.0 : fl * FLOOR_HEIGHT;
  const rOut = getCoreRadius(zCheck);
  const tWall = getCoreWallThickness(fl <= 0 ? -0.5 : zCheck);
  const rIn = rOut - tWall;
  return rIn * Math.cos(Math.PI / 16.0) - 0.14;
}

export function getColumnPositions(fl) {
  const z = fl * FLOOR_HEIGHT;
  const theta = getTwistAngle(z);
  const [rTip, rValley] = getRadii(z);
  const pos = [];
  for (let k = 0; k < 5; k++) {
    const phiK = theta + k * ((2.0 * Math.PI) / 5.0);
    pos.push({
      kind: 'tip',
      x: (rTip - 1.2) * Math.cos(phiK),
      y: (rTip - 1.2) * Math.sin(phiK),
      z,
    });
    if (fl <= 56) {
      const phiL = phiK - 0.22;
      const rL = rValley + (rTip - rValley) * petalProfileFactor(-0.22) - 1.0;
      pos.push({ kind: 'flankL', x: rL * Math.cos(phiL), y: rL * Math.sin(phiL), z });
    }
    if (fl <= 83) {
      const phiR = phiK + 0.22;
      const rR = rValley + (rTip - rValley) * petalProfileFactor(0.22) - 1.0;
      pos.push({ kind: 'flankR', x: rR * Math.cos(phiR), y: rR * Math.sin(phiR), z });
    }
  }
  return pos;
}

/**
 * Builds an extruded horizontal slab or closed prism in Three.js Y-up from a 2D Blender-XY polygon
 * (with optional hole polygons in Blender-XY).
 */
export function buildExtrudedPolyGeo(outerPts, zBot, zTop, holePolys = []) {
  // THREE.Shape is in XY plane; ShapeGeometry/ExtrudeGeometry extrudes along +Z.
  // To convert Blender (x, y, z) -> Three (x, z, -y), map shape (x, y_bl) and rotateX(-PI/2):
  // rotateX(-PI/2) transforms (X, Y, Z_extrude) -> (X, Z_extrude, -Y)!
  const shape = new THREE.Shape();
  outerPts.forEach(([x, y], idx) => {
    if (idx === 0) shape.moveTo(x, y);
    else shape.lineTo(x, y);
  });
  shape.closePath();
  for (const hole of holePolys) {
    if (!hole || hole.length < 3) continue;
    const path = new THREE.Path();
    hole.forEach(([x, y], idx) => {
      if (idx === 0) path.moveTo(x, y);
      else path.lineTo(x, y);
    });
    path.closePath();
    shape.holes.push(path);
  }
  const depth = Math.max(0.02, zTop - zBot);
  const geo = new THREE.ExtrudeGeometry(shape, {
    depth,
    bevelEnabled: false,
    curveSegments: 1,
    steps: 1,
  });
  geo.rotateX(-Math.PI / 2);
  geo.translate(0, zBot, 0);
  geo.computeVertexNormals();
  // Normalize UVs to clean world-meter scale (0.04 = 1 tile per 25m) to avoid subpixel aliasing
  const pos = geo.attributes.position;
  const norm = geo.attributes.normal;
  const uvs = new Float32Array(pos.count * 2);
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    const z = pos.getZ(i);
    if (Math.abs(norm.getY(i)) > 0.6) {
      uvs[i * 2] = x * 0.04;
      uvs[i * 2 + 1] = z * 0.04;
    } else {
      uvs[i * 2] = (x + z) * 0.04;
      uvs[i * 2 + 1] = y * 0.04;
    }
  }
  geo.setAttribute('uv', new THREE.BufferAttribute(uvs, 2));
  return geo;
}

/** Flat horizontal polygon with pure (0,+1,0) upward normals and world-meter UVs. */
export function buildFlatPolyGeo(outerPts, yPos, holePolys = []) {
  const shape = new THREE.Shape();
  outerPts.forEach(([x, y], idx) => {
    if (idx === 0) shape.moveTo(x, y);
    else shape.lineTo(x, y);
  });
  shape.closePath();
  for (const hole of holePolys) {
    if (!hole || hole.length < 3) continue;
    const path = new THREE.Path();
    hole.forEach(([x, y], idx) => {
      if (idx === 0) path.moveTo(x, y);
      else path.lineTo(x, y);
    });
    path.closePath();
    shape.holes.push(path);
  }
  const geo = new THREE.ShapeGeometry(shape, 1);
  geo.rotateX(-Math.PI / 2);
  geo.translate(0, yPos, 0);
  geo.computeVertexNormals();
  const pos = geo.attributes.position;
  const uvs = new Float32Array(pos.count * 2);
  for (let i = 0; i < pos.count; i++) {
    uvs[i * 2] = pos.getX(i) * 0.04;
    uvs[i * 2 + 1] = pos.getZ(i) * 0.04;
  }
  geo.setAttribute('uv', new THREE.BufferAttribute(uvs, 2));
  return geo;
}

/** Fast box helper in Blender Z-up coordinates -> Three.js Y-up BoxGeometry translated/rotated. */
export function makeBoxInBl(cx, cy, cz, sx, sy, sz, rotZRad = 0) {
  const geo = new THREE.BoxGeometry(sx, sz, sy);
  if (rotZRad !== 0) geo.rotateY(rotZRad);
  geo.translate(cx, cz, -cy);
  return geo;
}

/** Fast strut/beam cylinder between two Blender (x,y,z) points in Three.js Y-up. */
export function makeStrutBetweenBl(p0, p1, radius = 0.15, radialSegments = 6) {
  const a = to3(p0[0], p0[1], p0[2]);
  const b = to3(p1[0], p1[1], p1[2]);
  const dir = new THREE.Vector3().subVectors(b, a);
  const len = dir.length();
  if (len < 1e-4) return null;
  const geo = new THREE.CylinderGeometry(radius, radius, len, radialSegments, 1);
  const mid = new THREE.Vector3().addVectors(a, b).multiplyScalar(0.5);
  const quat = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
  const mat = new THREE.Matrix4().compose(mid, quat, new THREE.Vector3(1, 1, 1));
  geo.applyMatrix4(mat);
  return geo;
}
