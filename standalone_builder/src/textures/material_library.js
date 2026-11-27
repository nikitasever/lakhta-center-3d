import * as THREE from 'three';

export function attachClipY(mat, clipUniform) {
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uClipMaxY = clipUniform;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying float vWorldYClip;')
      .replace(
        '#include <worldpos_vertex>',
        `#include <worldpos_vertex>
        #ifdef USE_INSTANCING
          vWorldYClip = (modelMatrix * instanceMatrix * vec4(transformed, 1.0)).y;
        #else
          vWorldYClip = (modelMatrix * vec4(transformed, 1.0)).y;
        #endif`
      );
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uClipMaxY;\nvarying float vWorldYClip;')
      .replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif (vWorldYClip > uClipMaxY) discard;');
  };
  mat.customProgramCacheKey = () => 'lakhta-clip-y-v2';
  return mat;
}

export function createMaterialLibrary(tex, isMobile = false) {
  const clipCore = { value: 600.0 };
  const clipColumns = { value: 600.0 };
  const clipSlabs = { value: 600.0 };
  const clipFacade = { value: 600.0 };

  const concreteCore = attachClipY(
    new THREE.MeshStandardMaterial({
      map: tex.concreteTex,
      bumpMap: tex.concreteTex,
      bumpScale: 0.08,
      color: 0xa2a7ac,
      roughness: 0.85,
      metalness: 0.04,
    }),
    clipCore
  );

  const concreteSlab = attachClipY(
    new THREE.MeshStandardMaterial({
      map: tex.concreteTex,
      color: 0x9aa0a6,
      roughness: 0.82,
      metalness: 0.06,
    }),
    clipSlabs
  );

  const concreteFoundation = new THREE.MeshStandardMaterial({
    map: tex.concreteTex,
    color: 0x7f858b,
    roughness: 0.88,
    metalness: 0.05,
  });

  const steelColumns = attachClipY(
    new THREE.MeshStandardMaterial({
      color: 0x5c646d,
      roughness: 0.34,
      metalness: 0.86,
    }),
    clipColumns
  );

  const steelOutrigger = attachClipY(
    new THREE.MeshStandardMaterial({
      color: 0x4b535c,
      roughness: 0.36,
      metalness: 0.84,
    }),
    clipSlabs
  );

  const steelBeamClipped = attachClipY(
    new THREE.MeshStandardMaterial({
      color: 0x4b535c,
      roughness: 0.36,
      metalness: 0.84,
    }),
    clipSlabs
  );

  const steelSpire = new THREE.MeshStandardMaterial({
    color: 0xc8d2db,
    roughness: 0.24,
    metalness: 0.92,
  });

  const facadeGlass = attachClipY(
    new THREE.MeshPhysicalMaterial({
      map: tex.facadeColor,
      bumpMap: tex.facadeBump,
      bumpScale: 0.035,
      emissiveMap: tex.towerNightEmissive,
      emissive: new THREE.Color(0xffd79b),
      emissiveIntensity: 0.0,
      color: 0xb9d7ea,
      metalness: 0.22,
      roughness: isMobile ? 0.14 : 0.10,
      ior: 1.54,
      reflectivity: 0.95,
      clearcoat: isMobile ? 0.55 : 0.95,
      clearcoatRoughness: 0.08,
      transparent: true,
      opacity: isMobile ? 0.72 : 0.66,
      side: THREE.DoubleSide,
    }),
    clipFacade
  );

  const spireLouverGlass = new THREE.MeshPhysicalMaterial({
    map: tex.facadeColor,
    color: 0xd0e3f0,
    metalness: 0.30,
    roughness: 0.14,
    clearcoat: 0.85,
    transparent: true,
    opacity: 0.50,
    side: THREE.DoubleSide,
  });

  const mullionDark = new THREE.MeshStandardMaterial({
    color: 0x1e242b,
    roughness: 0.42,
    metalness: 0.78,
  });

  const brushedStainless = new THREE.MeshStandardMaterial({
    color: 0xcdd5dc,
    roughness: 0.26,
    metalness: 0.90,
  });

  const planetariumMirror = new THREE.MeshStandardMaterial({
    color: 0xeaf0f6,
    roughness: 0.05,
    metalness: 0.98,
    envMapIntensity: 1.85,
  });

  const podiumTitanium = new THREE.MeshStandardMaterial({
    color: 0x5c6670,
    roughness: 0.34,
    metalness: 0.78,
  });

  const atriumGlass = new THREE.MeshPhysicalMaterial({
    color: 0xc2def0,
    roughness: 0.10,
    metalness: 0.12,
    clearcoat: 0.9,
    transparent: true,
    opacity: 0.36,
    side: THREE.DoubleSide,
    depthWrite: false,
  });

  const etfeMembrane = new THREE.MeshPhysicalMaterial({
    color: 0xdfeef7,
    roughness: 0.22,
    metalness: 0.06,
    emissive: new THREE.Color(0xfff1d6),
    emissiveIntensity: 0.08,
    transparent: true,
    opacity: 0.52,
    side: THREE.DoubleSide,
  });

  const mfbCurtainWall = new THREE.MeshPhysicalMaterial({
    map: tex.facadeColor,
    emissiveMap: tex.towerNightEmissive,
    emissive: new THREE.Color(0xffd7a0),
    emissiveIntensity: 0.0,
    color: 0x3b4d5e,
    roughness: 0.15,
    metalness: 0.38,
    clearcoat: 0.85,
    transparent: true,
    opacity: 0.84,
  });

  const granitePlaza = new THREE.MeshStandardMaterial({
    map: tex.graniteTex,
    bumpMap: tex.graniteTex,
    bumpScale: 0.03,
    color: 0xd8d5ce,
    roughness: 0.84,
    metalness: 0.01,
    envMapIntensity: 0.24,
  });

  const graniteDark = new THREE.MeshStandardMaterial({
    map: tex.graniteTex,
    color: 0x565a60,
    roughness: 0.72,
    metalness: 0.04,
    envMapIntensity: 0.45,
  });

  const terrazzoFloor = new THREE.MeshStandardMaterial({
    map: tex.terrazzoTex,
    color: 0xe6e3dc,
    roughness: 0.28,
    metalness: 0.05,
  });

  const woodWarm = new THREE.MeshStandardMaterial({
    map: tex.woodTex,
    color: 0xc29368,
    roughness: 0.52,
    metalness: 0.04,
  });

  const whiteSculpt = new THREE.MeshStandardMaterial({
    color: 0xe7eaee,
    roughness: 0.36,
    metalness: 0.04,
  });

  const lawnGreen = new THREE.MeshStandardMaterial({
    color: 0x3d6d36,
    roughness: 0.88,
    metalness: 0.0,
  });

  const craneYellow = new THREE.MeshStandardMaterial({
    color: 0xe8a810,
    roughness: 0.38,
    metalness: 0.35,
  });

  const craneHazard = new THREE.MeshStandardMaterial({
    map: tex.hazardTex,
    roughness: 0.42,
    metalness: 0.25,
  });

  const acsBlue = new THREE.MeshStandardMaterial({
    color: 0x1e5c9c,
    roughness: 0.42,
    metalness: 0.22,
  });

  const boomRed = new THREE.MeshStandardMaterial({
    color: 0xc4281c,
    roughness: 0.40,
    metalness: 0.25,
  });

  const stairBlueLed = new THREE.MeshStandardMaterial({
    color: 0x70d8ff,
    emissive: new THREE.Color(0x38b6ff),
    emissiveIntensity: 1.35,
    roughness: 0.2,
  });

  const ledRibbon = attachClipY(
    new THREE.MeshStandardMaterial({
      color: 0xc8d8e6,
      emissive: new THREE.Color(0xffe1ae),
      emissiveIntensity: 0.0,
      roughness: 0.22,
      metalness: 0.4,
    }),
    clipFacade
  );

  const bmuRailClipped = attachClipY(
    new THREE.MeshStandardMaterial({
      color: 0x222930,
      roughness: 0.40,
      metalness: 0.78,
    }),
    clipFacade
  );

  const spireGlow = new THREE.MeshStandardMaterial({
    color: 0xdce8f4,
    emissive: new THREE.Color(0xffe7bc),
    emissiveIntensity: 0.0,
    roughness: 0.25,
  });

  const interiorWarmLed = new THREE.MeshStandardMaterial({
    color: 0xfff3dc,
    emissive: new THREE.Color(0xffdfa8),
    emissiveIntensity: 1.15,
    roughness: 0.25,
  });

  const portCyanLed = new THREE.MeshStandardMaterial({
    color: 0x4de6ff,
    emissive: new THREE.Color(0x1bcaff),
    emissiveIntensity: 1.5,
    roughness: 0.15,
  });

  const exitGreenLed = new THREE.MeshStandardMaterial({
    color: 0x3cff88,
    emissive: new THREE.Color(0x16e066),
    emissiveIntensity: 1.4,
    roughness: 0.2,
  });

  const beaconRed = new THREE.MeshStandardMaterial({
    color: 0xff2222,
    emissive: new THREE.Color(0xff1a1a),
    emissiveIntensity: 2.2,
    roughness: 0.2,
  });

  const watermistRed = new THREE.MeshStandardMaterial({
    color: 0xb8221e,
    roughness: 0.35,
    metalness: 0.45,
  });

  const velvetBurgundy = new THREE.MeshStandardMaterial({
    color: 0x6b1826,
    roughness: 0.85,
    metalness: 0.02,
  });

  const foliageLeaf = new THREE.MeshStandardMaterial({
    color: 0x3b6e2e,
    roughness: 0.72,
    metalness: 0.02,
  });

  const barkWood = new THREE.MeshStandardMaterial({
    color: 0x5c4636,
    roughness: 0.88,
    metalness: 0.0,
  });

  const gazpromCyan = new THREE.MeshStandardMaterial({
    color: 0x2a7d9c,
    emissive: new THREE.Color(0x1ab3e6),
    emissiveIntensity: 0.0,
    roughness: 0.28,
    metalness: 0.45,
  });

  const cityHighrise = new THREE.MeshStandardMaterial({
    map: tex.cityColor,
    emissiveMap: tex.cityNightEmissive,
    emissive: new THREE.Color(0xffd394),
    emissiveIntensity: 0.0,
    roughness: 0.72,
    metalness: 0.08,
  });

  const cityCottage = new THREE.MeshStandardMaterial({
    color: 0xb38e6d,
    emissive: new THREE.Color(0xffc988),
    emissiveIntensity: 0.0,
    roughness: 0.84,
    metalness: 0.02,
  });

  const roadAsphalt = new THREE.MeshStandardMaterial({
    color: 0x32363b,
    roughness: 0.85,
    metalness: 0.04,
  });

  const rebarSteel = new THREE.MeshStandardMaterial({
    color: 0x5d4436,
    roughness: 0.72,
    metalness: 0.65,
  });

  // Animated GLSL Gulf of Finland Baltic Water
  const waterUniforms = {
    uTime: { value: 0 },
    uSunDir: { value: new THREE.Vector3(-0.5, 0.6, 0.6).normalize() },
    uDeepColor: { value: new THREE.Color(0x143347) },
    uShallowColor: { value: new THREE.Color(0x234c63) },
    uSkyHorizon: { value: new THREE.Color(0x8baac7) },
    uSunColor: { value: new THREE.Color(0xfff1d6) },
    uNightFactor: { value: 0.0 },
  };
  const waterMat = new THREE.ShaderMaterial({
    uniforms: waterUniforms,
    vertexShader: /* glsl */ `
      #include <common>
      #include <logdepthbuf_pars_vertex>
      varying vec3 vWorldPos;
      void main() {
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
        #include <logdepthbuf_vertex>
      }
    `,
    fragmentShader: /* glsl */ `
      #include <common>
      #include <logdepthbuf_pars_fragment>
      uniform float uTime;
      uniform vec3 uSunDir;
      uniform vec3 uDeepColor;
      uniform vec3 uShallowColor;
      uniform vec3 uSkyHorizon;
      uniform vec3 uSunColor;
      uniform float uNightFactor;
      varying vec3 vWorldPos;

      void main() {
        vec3 viewVec = cameraPosition - vWorldPos;
        float dist = length(viewVec);
        vec3 V = viewVec / max(dist, 0.001);

        // Multi-octave rotated waves attenuated by distance (zero moire!)
        float atten = exp(-dist * 0.0038);
        vec2 p = vWorldPos.xz;
        float w1 = sin(dot(p, vec2(0.37, 0.21)) + uTime * 1.45);
        float w2 = cos(dot(p, vec2(-0.29, 0.43)) - uTime * 1.15);
        float w3 = sin(dot(p, vec2(0.81, -0.56)) + uTime * 2.05) * 0.5;
        vec2 grad = (vec2(0.37 * cos(dot(p, vec2(0.37, 0.21)) + uTime * 1.45),
                          0.21 * cos(dot(p, vec2(0.37, 0.21)) + uTime * 1.45))
                   + vec2(0.29 * sin(dot(p, vec2(-0.29, 0.43)) - uTime * 1.15),
                         -0.43 * sin(dot(p, vec2(-0.29, 0.43)) - uTime * 1.15))
                   + vec2(0.81, -0.56) * cos(dot(p, vec2(0.81, -0.56)) + uTime * 2.05) * 0.4) * 0.055 * atten;

        vec3 N = normalize(vec3(-grad.x, 1.0, -grad.y));
        float fresnel = pow(1.0 - max(0.0, dot(N, V)), 4.0);
        fresnel = clamp(0.04 + 0.96 * fresnel, 0.0, 0.95);

        float coastFade = smoothstep(140.0, 900.0, length(vWorldPos.xz));
        vec3 baseCol = mix(uShallowColor, uDeepColor, coastFade);
        vec3 col = mix(baseCol, uSkyHorizon * (1.0 - 0.55 * uNightFactor), fresnel * 0.78);

        // Sun / Moon specular glints
        vec3 L = normalize(vec3(uSunDir.x, max(0.08, abs(uSunDir.y)), uSunDir.z));
        vec3 H = normalize(L + V);
        float spec = pow(max(0.0, dot(N, H)), 140.0) * (1.0 - 0.72 * uNightFactor);
        col += uSunColor * spec * 1.6;

        // Exponential distance fog blend matching FogExp2
        float fogDensity = mix(0.000105, 0.00014, uNightFactor);
        float fogFac = 1.0 - exp(-pow(dist * fogDensity, 2.0));
        col = mix(col, uSkyHorizon * (1.0 - 0.88 * uNightFactor), clamp(fogFac, 0.0, 1.0));

        gl_FragColor = vec4(col, 1.0);
        #include <logdepthbuf_fragment>
      }
    `,
  });

  return {
    clipUniforms: { clipCore, clipColumns, clipSlabs, clipFacade },
    waterUniforms,
    concreteCore,
    concreteSlab,
    concreteFoundation,
    steelColumns,
    steelOutrigger,
    steelBeamClipped,
    steelSpire,
    facadeGlass,
    spireLouverGlass,
    mullionDark,
    bmuRailClipped,
    brushedStainless,
    planetariumMirror,
    podiumTitanium,
    atriumGlass,
    etfeMembrane,
    mfbCurtainWall,
    granitePlaza,
    graniteDark,
    terrazzoFloor,
    woodWarm,
    whiteSculpt,
    lawnGreen,
    craneYellow,
    craneHazard,
    acsBlue,
    boomRed,
    stairBlueLed,
    ledRibbon,
    spireGlow,
    interiorWarmLed,
    portCyanLed,
    exitGreenLed,
    beaconRed,
    watermistRed,
    velvetBurgundy,
    foliageLeaf,
    barkWood,
    gazpromCyan,
    cityHighrise,
    cityCottage,
    roadAsphalt,
    rebarSteel,
    waterMat,
  };
}
