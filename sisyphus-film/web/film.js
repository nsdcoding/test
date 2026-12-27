// The Myth of Sisyphus: a one-world three.js film. Every frame is a pure function of t.
import * as THREE from 'three';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
const TL = window.TL, END = TL.END, W = 1920, H = 1080;
// ---------------------------------------------------------------- helpers
const cl = x => Math.max(0, Math.min(1, x)), sm = x => { x = cl(x); return x * x * (3 - 2 * x); };
const seg = (t, a, b) => cl((t - a) / (b - a)), lerp = (a, b, u) => a + (b - a) * u;
const env = (t, a, b, fi = .5, fo = .5) => sm(seg(t, a, a + fi)) * (1 - sm(seg(t, b - fo, b)));
const eout = x => 1 - Math.pow(1 - cl(x), 3), ein = x => Math.pow(cl(x), 2);
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const hash = n => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
function noise2(x, y) {
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi;
  const h = (a, b) => hash(a * 57.0 + b * 131.0);
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  return lerp(lerp(h(xi, yi), h(xi + 1, yi), u), lerp(h(xi, yi + 1), h(xi + 1, yi + 1), u), v) * 2 - 1;
}
const Bt = i => TL.B[i];
const st = i => TL.B[i] + TL.S[i][0][0];
const en = i => TL.B[i] + TL.S[i][TL.S[i].length - 1][1];
function wt(i, s, occ = 0) {
  const L = TL.L[i]; let p = -1;
  for (let k = 0; k <= occ; k++) p = L.indexOf(s, p + 1);
  if (p < 0) throw Error('wt ' + i + ' ' + s);
  const A = TL.A[i];
  for (let k = 0; k < A.length - 1; k++)
    if (p >= A[k][0] && p <= A[k + 1][0]) return TL.B[i] + lerp(A[k][1], A[k + 1][1], (p - A[k][0]) / Math.max(1, A[k + 1][0] - A[k][0]));
  return TL.B[i] + A[A.length - 1][1];
}
// scene starts
const S1 = Bt(5) - .6, S2 = Bt(8) - .6, S3 = Bt(10) - .5, S4 = Bt(13) - .6, S5 = Bt(20) - .8, S6 = Bt(24) - .8, S7 = Bt(28) - .8, S8 = Bt(30) - .8;

// ---------------------------------------------------------------- renderer + canvases
const R = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
R.setSize(W, H); R.setPixelRatio(1);
R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
R.toneMapping = THREE.NoToneMapping;
R.outputColorSpace = THREE.SRGBColorSpace;
const OV = document.createElement('canvas'); OV.width = W; OV.height = H; const g = OV.getContext('2d');
const CV = document.createElement('canvas'); CV.width = W; CV.height = H; const cg = CV.getContext('2d');
document.body.appendChild(CV); window.CV = CV;
const scene = new THREE.Scene();
const rtMain = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4, depthTexture: new THREE.DepthTexture(W, H) });
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), .42, .45, 1.0);
const gradeU = { tC: { value: rtMain.texture }, tD: { value: rtMain.depthTexture }, near: { value: .1 }, far: { value: 2500 }, focus: { value: 20 }, time: { value: 0 },
  res: { value: new THREE.Vector2(W, H) }, expo: { value: 1.3 }, warm: { value: new THREE.Color(1, .55, .3) }, cool: { value: new THREE.Color(.2, .3, .7) }, dof: { value: 1 } };
const gradeQ = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: gradeU, depthTest: false, depthWrite: false,
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }`,
  fragmentShader: `uniform sampler2D tC, tD; uniform float near, far, focus, time, expo, dof; uniform vec2 res; uniform vec3 warm, cool; varying vec2 vUv;
  float lin(float d){ float z = d*2.-1.; return 2.*near*far/(far+near-z*(far-near)); }
  float coc(float z){ return z > 1400. ? 0. : clamp(abs(z-focus)/max(z,1.)*1.6, 0., 1.)*dof; }
  vec3 RRT(vec3 v){ vec3 a = v*(v+.0245786)-.000090537; vec3 b = v*(.983729*v+.4329510)+.238081; return a/b; }
  vec3 aces(vec3 c){ const mat3 I = mat3(vec3(.59719,.07600,.02840), vec3(.35458,.90834,.13383), vec3(.04823,.01566,.83777));
    const mat3 O = mat3(vec3(1.60475,-.10208,-.00327), vec3(-.53108,1.10813,-.07276), vec3(-.07367,-.00605,1.07602)); c *= expo/.6; c = I*c; c = RRT(c); c = O*c; return clamp(c,0.,1.); }
  vec3 srgb(vec3 c){ return mix(c*12.92, 1.055*pow(c, vec3(1./2.4))-.055, step(.0031308, c)); }
  float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)))*43758.5453); }
  void main(){
    float zc = lin(texture2D(tD, vUv).r), cc = coc(zc);
    vec3 acc = texture2D(tC, vUv).rgb; float ws = 1.;
    if (cc > .02) { for (int i = 0; i < 16; i++) { float a = float(i)*2.39996, r = sqrt((float(i)+.5)/16.);
      vec2 o = vec2(cos(a), sin(a))*r*cc*5.5/res; float zs = lin(texture2D(tD, vUv+o).r); float w = zs < zc ? coc(zs) : 1.;
      acc += texture2D(tC, vUv+o).rgb*w; ws += w; } }
    vec3 c = acc/ws;
    vec2 d = vUv-.5; float e = dot(d,d);
    c.r = mix(c.r, texture2D(tC, vUv - d*.004).r, .6); c.b = mix(c.b, texture2D(tC, vUv + d*.004).b, .6);
    c = srgb(aces(c));
    float l = dot(c, vec3(.299,.587,.114));
    c = mix(vec3(l), c, 1.12);
    c += cool*(1.-l)*(1.-l)*.05 + warm*l*l*.04;
    c = (c-.5)*1.06+.5;
    c *= mix(1., smoothstep(.95, .18, e*2.2), .5);
    c += (h(vUv*res + fract(time)*173.) - .5)*.045;
    gl_FragColor = vec4(c, 1.);
  }` }));
const gradeS = new THREE.Scene(); gradeS.add(gradeQ); const gradeC = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const cam = new THREE.PerspectiveCamera(38, W / H, .1, 2500);

// ---------------------------------------------------------------- themes (rich colour fields)
const TH = {
  night:  { top: '#0d0a34', hor: '#3d2c9a', glow: '#7a5af0', ground: '#55507e', mtn: '#4a3f7a', sun: '#c8d0ff', si: 1.6, hs: '#6a64b0', hg: '#1a1030', stars: .9, trail: '#b9a4ff' },
  hook:   { top: '#24187a', hor: '#9a4ad8', glow: '#ff8a5c', ground: '#5a3a90', mtn: '#6a4e9a', sun: '#ffb27a', si: 2.6, hs: '#8f8cff', hg: '#2a1440', stars: .25, trail: '#ffd3a0' },
  myth:   { top: '#3a0618', hor: '#d0382a', glow: '#ffa62e', ground: '#5a1a2a', mtn: '#8a3040', sun: '#ffb060', si: 2.8, hs: '#ff8a6a', hg: '#3a0a18', stars: 0, trail: '#ffc890' },
  war:    { top: '#0e1226', hor: '#46507a', glow: '#ff6a3a', ground: '#3a4060', mtn: '#3a3f52', sun: '#ff8a5a', si: 1.6, hs: '#7a86a8', hg: '#140f14', stars: .1, trail: '#ff9a70' },
  absurd: { top: '#050a3a', hor: '#3040e0', glow: '#b040f0', ground: '#222a78', mtn: '#2a2f7a', sun: '#9fb0ff', si: 1.4, hs: '#5a6cff', hg: '#0a0a28', stars: 1, trail: '#a9b8ff' },
  teal:   { top: '#00283a', hor: '#00a08e', glow: '#2be0c0', ground: '#0b4650', mtn: '#1f6a70', sun: '#c8fff0', si: 2.4, hs: '#5ae0d0', hg: '#032028', stars: .05, trail: '#ffd27a' },
  sunset: { top: '#2e0c58', hor: '#ff5a3a', glow: '#ffc04a', ground: '#5a2448', mtn: '#8a3a5a', sun: '#ffa050', si: 3.0, hs: '#ff8aa0', hg: '#2a0a28', stars: .15, trail: '#ffd090' },
  routine:{ top: '#0c2250', hor: '#1a82c0', glow: '#ff4d86', ground: '#173656', mtn: '#2a5a80', sun: '#d8ecff', si: 2.6, hs: '#7ac0ff', hg: '#0a1830', stars: 0, trail: '#ffd27a' },
  awake:  { top: '#2a1a5a', hor: '#ff7a5a', glow: '#ffd060', ground: '#3a3060', mtn: '#7a4a7a', sun: '#ffd8a0', si: 3.0, hs: '#ffb0a0', hg: '#20142a', stars: 0, trail: '#ffe0a0' },
  revolt: { top: '#4a1458', hor: '#ff8a2b', glow: '#ffd060', ground: '#6a3040', mtn: '#a04a50', sun: '#ffd080', si: 3.2, hs: '#ffb080', hg: '#30101a', stars: 0, trail: '#ffe2a0' },
  dawn:   { top: '#22268a', hor: '#ffae70', glow: '#fff0c0', ground: '#5a4a7a', mtn: '#9a6a8a', sun: '#fff0d0', si: 3.4, hs: '#c0c8ff', hg: '#2a1a3a', stars: 0, trail: '#fff0c0' },
};
for (const k in TH) for (const f in TH[k]) if (typeof TH[k][f] === 'string') TH[k][f] = new THREE.Color(TH[k][f]);
const TK = [[0, 'night'], [Bt(3), 'night'], [Bt(4) + 2, 'hook'], [S1, 'hook'], [S1 + 3, 'myth'], [S2, 'myth'], [S2 + 2.5, 'war'], [S3 + .5, 'war'], [S3 + 4, 'absurd'],
  [S4 + 1, 'absurd'], [S4 + 4, 'teal'], [S5, 'teal'], [S5 + 4, 'sunset'], [S6, 'sunset'], [S6 + 4, 'routine'], [Bt(27), 'routine'], [Bt(27) + 2.5, 'awake'],
  [S7, 'awake'], [S7 + 3, 'revolt'], [S8, 'revolt'], [S8 + 4, 'dawn'], [END, 'dawn']];
const TC = {};
function theme(t) {
  let i = 0; while (i < TK.length - 2 && t > TK[i + 1][0]) i++;
  const [ta, a] = TK[i], [tb, b] = TK[i + 1], u = sm(seg(t, ta, tb)), A = TH[a], B = TH[b];
  for (const f in A) { if (typeof A[f] === 'number') TC[f] = lerp(A[f], B[f], u); else (TC[f] = TC[f] || new THREE.Color()).lerpColors(A[f], B[f], u); }
  return TC;
}

// ---------------------------------------------------------------- sky
const skyU = { top: { value: new THREE.Color() }, hor: { value: new THREE.Color() }, glow: { value: new THREE.Color() }, sunDir: { value: V(0, .2, -1) },
  t: { value: 0 }, stars: { value: 0 }, sunDisc: { value: 0 }, sunCol: { value: new THREE.Color() } };
const sky = new THREE.Mesh(new THREE.SphereGeometry(1800, 48, 24), new THREE.ShaderMaterial({
  uniforms: skyU, side: THREE.BackSide, depthWrite: false, fog: false,
  vertexShader: `varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `uniform vec3 top,hor,glow,sunDir,sunCol; uniform float t,stars,sunDisc; varying vec3 vD;
  float h1(vec3 p){ return fract(sin(dot(p,vec3(12.9898,78.233,45.164)))*43758.5453); }
  void main(){ vec3 d = normalize(vD); float h = d.y;
    vec3 c = mix(hor, top, smoothstep(-.02,.55,h));
    c = mix(c, hor*.55, smoothstep(0.,-.25,h));
    float s = max(dot(d, normalize(sunDir)), 0.);
    c += glow*(pow(s,6.)*.55 + pow(s,40.)*.6);
    vec3 b1 = normalize(vec3(sin(t*.05),.25,cos(t*.05))); vec3 b2 = normalize(vec3(cos(t*.037+2.),.45,sin(t*.037+2.)));
    c += glow*.12*pow(max(dot(d,b1),0.),5.) + top*.5*pow(max(dot(d,b2),0.),4.);
    c += sunCol*sunDisc*(smoothstep(.9992,.9996,s)*1.6 + pow(s,300.)*.6);
    vec3 q = floor(d*420.); float r = h1(q);
    float tw = .6+.4*sin(t*2.+r*60.);
    c += vec3(.95,.95,1.)*stars*step(.993,r)*tw*smoothstep(.02,.2,h)*(.6+1.2*h1(q+3.));
    gl_FragColor = vec4(c,1.);
    #include <colorspace_fragment>
  }`
}));
sky.renderOrder = -1; scene.add(sky);
scene.fog = new THREE.Fog(0x000000, 90, 520);

// ---------------------------------------------------------------- lights
const hemi = new THREE.HemisphereLight(0xffffff, 0x222222, 1.0); scene.add(hemi);
const sun = new THREE.DirectionalLight(0xffffff, 2.5); sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0006; sun.shadow.normalBias = .04;
Object.assign(sun.shadow.camera, { left: -40, right: 40, top: 40, bottom: -40, near: 1, far: 260 });
scene.add(sun); scene.add(sun.target);
const rim = new THREE.DirectionalLight(0xffffff, .6); scene.add(rim);

// ---------------------------------------------------------------- terrain
const MR = 76, MH = 46;
function Hm(x, z) {
  const r = Math.hypot(x, z);
  let y = .35 * noise2(x * .04, z * .04) + .15 * noise2(x * .13, z * .13);
  if (r < MR) {
    const k = 1 - r / MR;
    y += MH * Math.pow(k, 1.5) + 7 * Math.exp(-((x + 22) ** 2 + (z - 18) ** 2) / 260) * k + 5 * Math.exp(-((x - 10) ** 2 + (z + 30) ** 2) / 200) * k
      + (1 - Math.abs(noise2(x * .06 + 9, z * .06))) * 3.2 * k + (noise2(x * .11, z * .11) * 2.4 + noise2(x * .3, z * .3) * .7) * (.2 + .8 * k) * Math.min(1, r / 6 + .3);
  }
  return y;
}
function colorize(geo, f) {
  const p = geo.attributes.position, c = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i += 3) {       // one colour per face (non-indexed)
    const x = (p.getX(i) + p.getX(i + 1) + p.getX(i + 2)) / 3, y = (p.getY(i) + p.getY(i + 1) + p.getY(i + 2)) / 3, z = (p.getZ(i) + p.getZ(i + 1) + p.getZ(i + 2)) / 3;
    const [r, gg, b] = f(x, y, z, i);
    for (let k = 0; k < 3; k++) { c[(i + k) * 3] = r; c[(i + k) * 3 + 1] = gg; c[(i + k) * 3 + 2] = b; }
  }
  geo.setAttribute('color', new THREE.BufferAttribute(c, 3));
}
// mountain: polar grid
let mg = new THREE.BufferGeometry();
{
  const RN = 64, AN = 150, pos = [], idx = [];
  for (let i = 0; i <= RN; i++) for (let j = 0; j < AN; j++) {
    const r = Math.pow(i / RN, 1.15) * (MR + 14), a = j / AN * Math.PI * 2 + (i % 2) * Math.PI / AN;
    const x = r * Math.cos(a), z = r * Math.sin(a); pos.push(x, Hm(x, z) + (r > MR ? .02 : 0), z);
  }
  for (let i = 0; i < RN; i++) for (let j = 0; j < AN; j++) {
    const a = i * AN + j, b = i * AN + (j + 1) % AN, c = (i + 1) * AN + j, d = (i + 1) * AN + (j + 1) % AN;
    idx.push(a, b, c, b, d, c);
  }
  mg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); mg.setIndex(idx);
  mg = mg.toNonIndexed(); mg.computeVertexNormals();
  colorize(mg, (x, y, z, i) => { const k = cl(y / MH), cr = .82 + .18 * cl(.5 + noise2(x * .2, z * .2)), v = (.93 + .55 * Math.pow(k, .8) + .1 * hash(i)) * (k > .02 ? cr : 1); return [v * (1 + .06 * k), v * (1 - .02 * k), v * (1 + .1 * k)]; });
}
const mtnMat = new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: .95, metalness: 0 });
const mtn = new THREE.Mesh(mg, mtnMat); mtn.receiveShadow = true; mtn.castShadow = true; scene.add(mtn);
let gg0 = new THREE.PlaneGeometry(1600, 1600, 110, 110); gg0.rotateX(-Math.PI / 2);
{ const p = gg0.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i); p.setY(i, Math.hypot(x, z) < MR + 6 ? -1.2 : Hm(x, z) - .05); } }
gg0 = gg0.toNonIndexed(); gg0.computeVertexNormals();
colorize(gg0, (x, y, z, i) => { const v = .9 + .12 * hash(i); return [v, v, v]; });
const gndMat = new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 1 });
const gnd = new THREE.Mesh(gg0, gndMat); gnd.receiveShadow = true; scene.add(gnd);
// the worn trail up the mountain
function P(s) {
  const th = .35 - 1.15 * s, r = 66 * (1 - s) + 1.2 * s;
  const x = r * Math.cos(th), z = r * Math.sin(th); return V(x, Hm(x, z), z);
}
const trailMat = new THREE.MeshStandardMaterial({ color: 0xffd0a0, roughness: .8, transparent: true, opacity: .38, polygonOffset: true, polygonOffsetFactor: -2, emissive: 0x000000 });
{
  const N = 260, pos = [], idx = [];
  for (let i = 0; i <= N; i++) {
    const s = i / N, a = P(s), b = P(Math.min(1, s + .002)), d = b.clone().sub(a).setY(0).normalize(), n = V(-d.z, 0, d.x).multiplyScalar(.6 * (1 - .4 * s));
    for (const sg of [-1, 1]) { const q = a.clone().addScaledVector(n, sg); q.y = Hm(q.x, q.z) + .09; pos.push(q.x, q.y, q.z); }
  }
  for (let i = 0; i < N; i++) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
  const tg = new THREE.BufferGeometry(); tg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); tg.setIndex(idx); tg.computeVertexNormals();
  const tm = new THREE.Mesh(tg, trailMat); tm.receiveShadow = true; scene.add(tm);
}
// a light pulse that runs up the trail (pointless work, forever)
const pulse = new THREE.Mesh(new THREE.SphereGeometry(.9, 16, 12), new THREE.MeshBasicMaterial({ color: 0xffd27a, transparent: true, opacity: 0, fog: false }));
scene.add(pulse);

const C1 = V(100, 0, 66), WS = V(160, 0, 34), XS = V(222, 0, -6), RS = V(-130, 0, 92);
for (const p of [C1, WS, XS, RS]) p.y = Hm(p.x, p.z);
const RN2 = 1400, rockI = new THREE.InstancedMesh(new THREE.DodecahedronGeometry(1, 0), new THREE.MeshStandardMaterial({ color: 0xffffff, flatShading: true, roughness: .95 }), RN2);
{ let n = 0; const D2 = new THREE.Object3D();
  for (let i = 0; n < RN2 && i < 20000; i++) {
    const x = (hash(i * 1.13) - .5) * 520 + 40, z = (hash(i * 2.71) - .5) * 420 + 20, r = Math.hypot(x, z);
    let ok = true; for (let k = 0; k <= 40; k++) { const q = P(k / 40); if (Math.hypot(q.x - x, q.z - z) < 4) { ok = false; break; } }
    for (const c of [C1, WS, XS, RS]) if (Math.hypot(c.x - x, c.z - z) < (c === RS ? 18 : 12)) ok = false;
    if (!ok) continue; const sz = .25 + Math.pow(hash(i * 3.3), 3) * 2.2 * (r < MR ? .6 : 1);
    D2.position.set(x, Hm(x, z) + sz * .25, z); D2.rotation.set(hash(i) * 3, hash(i + 1) * 3, hash(i + 2) * 3); D2.scale.set(sz * (1 + hash(i + 5) * .6), sz * .7, sz); D2.updateMatrix();
    rockI.setMatrixAt(n, D2.matrix); const v = .55 + .3 * hash(i * 7); rockI.setColorAt(n, new THREE.Color(v, v, v * 1.05)); n++; }
  rockI.count = n; }
rockI.castShadow = rockI.receiveShadow = true; scene.add(rockI);
// ---------------------------------------------------------------- the boulder
const BR = 1.5;
let bgeo = new THREE.IcosahedronGeometry(BR, 5);
{ const p = bgeo.attributes.position; for (let i = 0; i < p.count; i++) { const v = V(p.getX(i), p.getY(i), p.getZ(i)).normalize();
  const n = noise2(v.x * 2.3 + 5, v.y * 2.3 + v.z * 1.7) * .16 + noise2(v.y * 9 + 1, v.z * 9 - v.x * 3) * .025 + noise2(v.z * 5.1, v.x * 5.1 + v.y) * .05; v.multiplyScalar(BR * (1 + n)); p.setXYZ(i, v.x, v.y, v.z); } }
bgeo.computeVertexNormals();
colorize(bgeo, (x, y, z, i) => { const v = .55 + .2 * hash(i * 3.1) + .1 * noise2(x * 2, z * 2); return [v * 1.05, v, v * .92]; });
const boulder = new THREE.Mesh(bgeo, new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: .85, color: 0xc8b8a8 }));
boulder.castShadow = true; boulder.receiveShadow = true; scene.add(boulder);

// ---------------------------------------------------------------- the figure (faceless, clay-like)
const figMat = new THREE.MeshPhysicalMaterial({ color: 0xd9a77e, roughness: .5, sheen: .8, sheenRoughness: .5, sheenColor: new THREE.Color(0xffd0a8), clearcoat: .12, clearcoatRoughness: .6, transparent: true, opacity: 1, emissive: 0x000000 });
function cap(r, len) { const m = new THREE.Mesh(new THREE.CapsuleGeometry(r, len, 6, 12), figMat); m.castShadow = true; m.position.y = -len / 2 - r * .3; return m; }
function joint(parent, x, y, z) { const j = new THREE.Group(); j.position.set(x, y, z); parent.add(j); return j; }
const fig = new THREE.Group(); scene.add(fig);
const pelvis = joint(fig, 0, 1.12, 0);
{ const m = new THREE.Mesh(new THREE.SphereGeometry(.2, 16, 12), figMat); m.scale.set(1.25, .8, .9); m.castShadow = true; pelvis.add(m); }
const spine = joint(pelvis, 0, .05, 0);
{ const t1 = new THREE.Mesh(new THREE.CapsuleGeometry(.22, .4, 6, 14), figMat); t1.position.y = .4; t1.scale.set(1.15, 1, .78); t1.castShadow = true; spine.add(t1); }
const neck = joint(spine, 0, .8, 0);
{ const hd = new THREE.Mesh(new THREE.SphereGeometry(.17, 20, 16), figMat); hd.position.y = .2; hd.scale.set(.9, 1.08, 1); hd.castShadow = true; neck.add(hd);
  const nk = new THREE.Mesh(new THREE.CylinderGeometry(.06, .07, .12, 10), figMat); nk.position.y = .03; neck.add(nk); }
const crown = new THREE.Group(); neck.add(crown); crown.position.y = .36;
{ const gm = new THREE.MeshStandardMaterial({ color: 0xffc040, metalness: .9, roughness: .25, emissive: 0x402000, transparent: true, opacity: 0 });
  const ring = new THREE.Mesh(new THREE.TorusGeometry(.13, .025, 8, 24), gm); ring.rotation.x = Math.PI / 2; crown.add(ring);
  for (let k = 0; k < 7; k++) { const c = new THREE.Mesh(new THREE.ConeGeometry(.028, .09, 6), gm); const a = k / 7 * Math.PI * 2; c.position.set(.13 * Math.cos(a), .05, .13 * Math.sin(a)); crown.add(c); }
  crown.userData.m = gm; }
const sh = [], el = [], hip = [], kn = [];
for (const sx of [-1, 1]) {
  const s = joint(spine, .3 * sx, .66, 0); s.add(cap(.075, .26)); sh.push(s);
  const e = joint(s, 0, -.38, 0); e.add(cap(.065, .25)); el.push(e);
  const hnd = new THREE.Mesh(new THREE.SphereGeometry(.07, 10, 8), figMat); hnd.position.y = -.38; e.add(hnd);
  const h = joint(pelvis, .13 * sx, -.06, 0); h.add(cap(.1, .36)); hip.push(h);
  const k = joint(h, 0, -.5, 0); k.add(cap(.085, .36)); kn.push(k);
  const ft = new THREE.Mesh(new THREE.BoxGeometry(.13, .07, .26), figMat); ft.position.set(0, -.5, .06); ft.castShadow = true; k.add(ft);
}
function pose(kind, ph, amt = 1) {
  // kind: 'walk' | 'push' | 'stand' ; joints rotate about local x (negative = forward swing)
  const s = Math.sin(ph), c = Math.cos(ph);
  let lean = 0, arm = [0, 0], elb = [0, 0], th = [0, 0], knee = [0, 0], bob = 0;
  if (kind === 'walk') {
    lean = .06; arm = [.38 * s, -.38 * s]; elb = [-.25, -.25]; th = [-.5 * s, .5 * s];
    knee = [.7 * Math.max(0, Math.sin(ph + 1.2)), .7 * Math.max(0, Math.sin(ph + 1.2 + Math.PI))]; bob = .03 * Math.abs(c);
  } else if (kind === 'push') {
    lean = .82; arm = [-2.35 + .06 * s, -2.35 - .06 * s]; elb = [-.25, -.25];
    th = [-.55 - .45 * s, -.55 + .45 * s]; knee = [.55 + .4 * Math.max(0, s), .55 + .4 * Math.max(0, -s)]; bob = -.12 + .02 * c;
  } else { lean = .02; arm = [.05, .05]; elb = [-.1, -.1]; th = [0, 0]; knee = [.02, .02]; }
  spine.rotation.x = lean * amt; pelvis.position.y = 1.12 + bob;
  for (let k = 0; k < 2; k++) {
    sh[k].rotation.x = arm[k]; sh[k].rotation.z = (k ? -1 : 1) * .06; el[k].rotation.x = elb[k];
    hip[k].rotation.x = th[k] + (kind === 'push' ? lean * .0 : 0); kn[k].rotation.x = knee[k];
  }
  neck.rotation.x = kind === 'push' ? -.55 : 0;
}

// ---------------------------------------------------------------- stage builders
const marble = new THREE.MeshStandardMaterial({ color: 0xf2e6d8, roughness: .6, transparent: true, opacity: 1 });
// temple of Corinth
const temple = new THREE.Group(); scene.add(temple); temple.position.copy(C1).add(V(4, 0, 18));
const cols = [];
{
  for (let k = 0; k < 3; k++) { const b = new THREE.Mesh(new THREE.BoxGeometry(16 - k * .8, .4, 7 - k * .8), marble); b.position.y = .2 + k * .4; b.castShadow = b.receiveShadow = true; temple.add(b); }
  for (let k = 0; k < 6; k++) for (const zz of [-2.4, 2.4]) {
    const c = new THREE.Mesh(new THREE.CylinderGeometry(.42, .5, 6, 16), marble); c.position.set(-6 + k * 2.4, 4.2, zz); c.castShadow = true; temple.add(c); cols.push(c);
  }
  const ar = new THREE.Mesh(new THREE.BoxGeometry(15.4, .8, 6.6), marble); ar.position.y = 7.6; ar.castShadow = true; temple.add(ar); cols.push(ar);
  const sh3 = new THREE.Shape(); sh3.moveTo(-7.8, 0); sh3.lineTo(7.8, 0); sh3.lineTo(0, 2.2); sh3.lineTo(-7.8, 0);
  const pd = new THREE.Mesh(new THREE.ExtrudeGeometry(sh3, { depth: 6.6, bevelEnabled: false }), marble); pd.position.set(0, 8, -3.3); pd.castShadow = true; temple.add(pd); cols.push(pd);
}
// Death's hourglass, bound in chains
const hg = new THREE.Group(); scene.add(hg); hg.position.copy(C1).add(V(-11, 0, 9));
const glass = new THREE.MeshPhysicalMaterial({ color: 0xbfe6ff, roughness: .05, transmission: 0, transparent: true, opacity: .28, metalness: 0 });
const bronze = new THREE.MeshStandardMaterial({ color: 0x6a4a2a, metalness: .6, roughness: .35, transparent: true, opacity: 1 });
const sandM = new THREE.MeshStandardMaterial({ color: 0xffc070, roughness: .9, emissive: 0x442200, transparent: true, opacity: 1 });
const sandTop = new THREE.Mesh(new THREE.ConeGeometry(.9, 1.4, 20), sandM), sandBot = new THREE.Mesh(new THREE.ConeGeometry(1.05, 1.0, 20), sandM), stream = new THREE.Mesh(new THREE.CylinderGeometry(.04, .04, 1.8, 6), sandM);
{
  const pts = []; for (let i = 0; i <= 24; i++) { const y = i / 24 * 4.4; const w = .12 + 1.15 * Math.pow(Math.abs(y - 2.2) / 2.2, .7); pts.push(new THREE.Vector2(w, y)); }
  const gl = new THREE.Mesh(new THREE.LatheGeometry(pts, 32), glass); gl.position.y = .4; hg.add(gl);
  for (const y of [.2, 4.95]) { const d = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 1.6, .35, 32), bronze); d.position.y = y; d.castShadow = true; hg.add(d); }
  for (let k = 0; k < 3; k++) { const a = k / 3 * Math.PI * 2; const p = new THREE.Mesh(new THREE.CylinderGeometry(.09, .09, 4.6, 8), bronze); p.position.set(1.4 * Math.cos(a), 2.6, 1.4 * Math.sin(a)); p.castShadow = true; hg.add(p); }
  sandTop.rotation.x = Math.PI; sandTop.position.y = 3.35; sandBot.position.y = .95; stream.position.y = 2.0; hg.add(sandTop, sandBot, stream);
}
const steel = new THREE.MeshStandardMaterial({ color: 0x9aa0aa, metalness: .85, roughness: .3, transparent: true, opacity: 1 });
const linkGeo = new THREE.TorusGeometry(.2, .055, 8, 16);
const hgLinks = [];
for (let k = 0; k < 44; k++) { const m = new THREE.Mesh(linkGeo, steel); m.castShadow = true; hg.add(m); hgLinks.push(m); }
// the gap (1942)
const slabMat = new THREE.MeshStandardMaterial({ color: 0x30344a, flatShading: true, roughness: 1 }); slabMat.userData.g = 1;
const slabs = [];
for (const sx of [-1, 1]) { const g2 = new THREE.BoxGeometry(18, 1.2, 14, 6, 1, 4); const m = new THREE.Mesh(g2, slabMat); m.castShadow = m.receiveShadow = true; scene.add(m); slabs.push(m); }
const FZ = 28, fisG = new THREE.BufferGeometry(), fisP = new Float32Array((FZ + 1) * 2 * 3), fisI = [];
for (let i = 0; i < FZ; i++) fisI.push(i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 1, i * 2 + 2, i * 2 + 3);
fisG.setAttribute('position', new THREE.BufferAttribute(fisP, 3)); fisG.setIndex(fisI);
const fissure = new THREE.Mesh(fisG, new THREE.MeshBasicMaterial({ color: 0xff5a2a, side: THREE.DoubleSide, toneMapped: false })); scene.add(fissure);
const fisGlow = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: null, color: 0xff4a1a, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
fisGlow.rotation.x = -Math.PI / 2; scene.add(fisGlow);
const ruin = new THREE.Mesh(new THREE.CylinderGeometry(.5, .55, 5, 16), marble); ruin.castShadow = true; scene.add(ruin);
ruin.position.copy(WS).add(V(-9, .5, 10)); ruin.rotation.set(0, .5, Math.PI / 2);
// ash
const ashN = 700, ashG = new THREE.BufferGeometry(), ashP = new Float32Array(ashN * 3);
ashG.setAttribute('position', new THREE.BufferAttribute(ashP, 3));
const ash = new THREE.Points(ashG, new THREE.PointsMaterial({ color: 0xffd0b0, size: .12, transparent: true, opacity: 0, depthWrite: false })); scene.add(ash);
const glowTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'); const r = x.createRadialGradient(64, 64, 0, 64, 64, 64);
  r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(.25, 'rgba(255,255,255,.55)'); r.addColorStop(.6, 'rgba(255,255,255,.12)'); r.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = r; x.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
const glowS = c => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: c, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false })); scene.add(s); return s; };
// the absurd: question rings, us and the world
const rings = [];
for (let k = 0; k < 4; k++) { const m = new THREE.Mesh(new THREE.TorusGeometry(1, .03, 8, 64), new THREE.MeshBasicMaterial({ color: 0xffd27a, transparent: true, opacity: 0, fog: false })); m.rotation.x = Math.PI / 2; scene.add(m); rings.push(m); }
const usOrb = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), new THREE.MeshBasicMaterial({ color: 0xffb05a, transparent: true, opacity: 0, fog: false })); scene.add(usOrb);
const usHalo = glowS(0xff8a3a);
const worldOrb = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 3), new THREE.MeshBasicMaterial({ color: 0x8aa8ff, wireframe: true, transparent: true, opacity: 0, fog: false })); scene.add(worldOrb);
const worldCore = new THREE.Mesh(new THREE.SphereGeometry(.98, 32, 24), new THREE.MeshBasicMaterial({ color: 0x0c1450, transparent: true, opacity: 0, fog: false })); scene.add(worldCore);
const meet = glowS(0xffffff);
const moon = new THREE.Mesh(new THREE.SphereGeometry(6, 32, 24), new THREE.MeshStandardMaterial({ color: 0xe8e4f0, roughness: 1, emissive: 0x303048, fog: false })); scene.add(moon);
// three ways
function ribbon(pts, w, mat, y = .07) {
  const pos = [], idx = [];
  for (let i = 0; i < pts.length; i++) {
    const a = pts[i], b = pts[Math.min(pts.length - 1, i + 1)], c0 = pts[Math.max(0, i - 1)], d = b.clone().sub(c0).setY(0).normalize(), n = V(-d.z, 0, d.x).multiplyScalar(w);
    for (const sg of [-1, 1]) { const q = a.clone().addScaledVector(n, sg); pos.push(q.x, (a.yy !== undefined ? a.y : Hm(q.x, q.z)) + y, q.z); }
  }
  for (let i = 0; i < pts.length - 1; i++) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
  const gm = new THREE.BufferGeometry(); gm.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); gm.setIndex(idx); gm.computeVertexNormals();
  const m = new THREE.Mesh(gm, mat); m.receiveShadow = true; scene.add(m); return m;
}
const wayMat = [0, 1, 2].map(k => new THREE.MeshStandardMaterial({ color: [0x9aa8b8, 0xfff0c8, 0xffc24a][k], emissive: [0x000000, 0x3a3020, 0x5a3000][k], roughness: .7, transparent: true, opacity: 0, polygonOffset: true, polygonOffsetFactor: -3 }));
const WAY = [[], [], []];
for (let i = 0; i <= 60; i++) {
  const u = i / 60;
  WAY[0].push(XS.clone().add(V(-6 - 34 * u, 0, 6 + 30 * u)));                         // into the dark, ends at an edge
  WAY[1].push(XS.clone().add(V(2 * u, 0, 10 + 26 * u)));                              // toward the stairs
  const th = u * 1.2; WAY[2].push(XS.clone().add(V(-70 * Math.sin(th) * .9 - 2 * u, 0, -40 * (1 - Math.cos(th)) + 4 * u))); // back toward the mountain
}
const ways = WAY.map((p, k) => ribbon(p, k === 2 ? 1.1 : .9, wayMat[k]));
const edge = new THREE.Mesh(new THREE.CircleGeometry(14, 48), new THREE.MeshBasicMaterial({ map: glowTex, color: 0x000000, transparent: true, opacity: 0, depthWrite: false })); edge.rotation.x = -Math.PI / 2; scene.add(edge);
const stairs = [];
for (let k = 0; k < 16; k++) { const m = new THREE.Mesh(new THREE.BoxGeometry(2.6, .3, 1.4), new THREE.MeshStandardMaterial({ color: 0xfff2d8, emissive: 0x6a5030, roughness: .5, transparent: true, opacity: 0 })); m.castShadow = true; scene.add(m); stairs.push(m); }
const heaven = glowS(0xfff0c0);
// the routine ring
const ringG = new THREE.Group(); scene.add(ringG); ringG.position.copy(RS);
const RR = 11;
{
  const tr = new THREE.Mesh(new THREE.RingGeometry(RR - 1.6, RR + 1.6, 96, 1), new THREE.MeshStandardMaterial({ color: 0x1a2440, roughness: .6, side: THREE.DoubleSide }));
  tr.rotation.x = -Math.PI / 2; tr.position.y = .12; tr.receiveShadow = true; ringG.add(tr);
  for (let k = 0; k < 48; k++) { const d = new THREE.Mesh(new THREE.BoxGeometry(.7, .03, .14), new THREE.MeshBasicMaterial({ color: 0xffd27a })); const a = k / 48 * Math.PI * 2; d.position.set(RR * Math.cos(a), .15, RR * Math.sin(a)); d.rotation.y = -a; ringG.add(d); }
  for (let k = 0; k < 12; k++) { const m = new THREE.Mesh(new THREE.BoxGeometry(k % 3 ? .25 : .45, .05, k % 3 ? 1.0 : 1.6), new THREE.MeshBasicMaterial({ color: 0xffe6b0 })); const a = k / 12 * Math.PI * 2; m.position.set((RR - 3.4) * Math.cos(a), .3, (RR - 3.4) * Math.sin(a)); m.rotation.y = -a + Math.PI / 2; ringG.add(m); }
  const hub = new THREE.Mesh(new THREE.CylinderGeometry(RR - 1.7, RR - 1.7, .3, 64), new THREE.MeshStandardMaterial({ color: 0x223a60, roughness: .9 })); hub.position.y = .1; hub.receiveShadow = true; ringG.add(hub);
}
function std(c, e = 0) { return new THREE.MeshStandardMaterial({ color: c, roughness: .45, metalness: .1, emissive: e }); }
function mk(parts) { const g2 = new THREE.Group(); for (const [geo, mat, p, r, s] of parts) { const m = new THREE.Mesh(geo, mat); if (p) m.position.set(...p); if (r) m.rotation.set(...r); if (s) m.scale.set(...s); m.castShadow = true; g2.add(m); } return g2; }
const hands = [[6.2, .35], [4.2, .55]].map(([l, w]) => { const g3 = new THREE.Group(); const m = new THREE.Mesh(new THREE.BoxGeometry(w, .12, l), new THREE.MeshStandardMaterial({ color: 0xffd27a, emissive: 0x3a2000 })); m.position.z = l / 2 - .5; m.castShadow = true; g3.add(m); g3.position.y = .35; ringG.add(g3); return g3; });
const OBJ = {
  clock: mk([[new THREE.CylinderGeometry(.75, .75, .35, 32), std(0xff5a6a), [0, .95, 0], [Math.PI / 2, 0, 0]], [new THREE.CylinderGeometry(.62, .62, .37, 32), std(0xfff6ea), [0, .95, .01], [Math.PI / 2, 0, 0]],
    [new THREE.SphereGeometry(.26, 16, 10), std(0xffd27a), [-.45, 1.65, 0]], [new THREE.SphereGeometry(.26, 16, 10), std(0xffd27a), [.45, 1.65, 0]], [new THREE.BoxGeometry(.06, .45, .05), std(0x222222), [0, 1.12, .2]], [new THREE.BoxGeometry(.35, .06, .05), std(0x222222), [.15, .95, .2]],
    [new THREE.CylinderGeometry(.05, .05, .4, 8), std(0x333333), [-.45, .3, 0], [0, 0, .4]], [new THREE.CylinderGeometry(.05, .05, .4, 8), std(0x333333), [.45, .3, 0], [0, 0, -.4]]]),
  bus: mk([[new THREE.BoxGeometry(2.6, 1.1, 1.1), std(0xffb83a), [0, .85, 0]], [new THREE.BoxGeometry(2.3, .4, 1.12), std(0x2a3a5a, 0x102040), [0, 1.05, 0]],
    ...[-.8, .8].map(x => [new THREE.CylinderGeometry(.25, .25, 1.16, 16), std(0x222222), [x, .3, 0], [Math.PI / 2, 0, 0]])]),
  laptop: mk([[new THREE.BoxGeometry(1.8, .08, 1.2), std(0xcfd6e0), [0, .45, 0]], [new THREE.BoxGeometry(1.8, 1.15, .06), std(0xcfd6e0), [0, 1.0, -.6], [-.25, 0, 0]],
    [new THREE.BoxGeometry(1.6, .98, .02), new THREE.MeshBasicMaterial({ color: 0x5ab8ff }), [0, 1.0, -.56], [-.25, 0, 0]], [new THREE.BoxGeometry(.5, .5, .5), std(0x5a6a80), [0, .2, 0]]]),
  meal: mk([[new THREE.CylinderGeometry(.9, .7, .1, 32), std(0xfafafa), [0, .5, 0]], [new THREE.SphereGeometry(.35, 16, 10), std(0x6ac46a), [-.2, .62, .1], 0, [1, .45, 1]], [new THREE.SphereGeometry(.28, 16, 10), std(0xff8a4a), [.3, .6, -.1], 0, [1, .5, 1]],
    [new THREE.CylinderGeometry(.32, .27, .7, 20), std(0x4a8aff), [1.2, .8, 0]], [new THREE.CylinderGeometry(.06, .06, .3, 8), std(0x888888), [0, .25, 0]]]),
  bed: mk([[new THREE.BoxGeometry(2.2, .4, 1.4), std(0x6a7ad0), [0, .45, 0]], [new THREE.BoxGeometry(.7, .3, 1.1), std(0xf4f0ff), [-.65, .78, 0]], [new THREE.BoxGeometry(1.3, .12, 1.42), std(0x8a5ad0), [.4, .7, 0]],
    [new THREE.SphereGeometry(.12, 10, 8), std(0xfff2b0, 0x806020), [.6, 1.4, 0]]]),
  mail: mk([...[0, 1, 2, 3].map(k => [new THREE.BoxGeometry(1.4, .12, .95), std(k % 2 ? 0xfff6e8 : 0xf0e4d0), [.05 * k, .3 + k * .14, -.04 * k], [0, .08 * k, 0]]), [new THREE.ConeGeometry(.6, .3, 3), std(0xffa0a8), [.15, .9, 0], [0, 0, Math.PI], [1.15, 1, .1]]]),
  dishes: mk([...[0, 1, 2, 3, 4].map(k => [new THREE.CylinderGeometry(.8, .6, .1, 28), std(0xffffff), [0, .3 + k * .13, 0]]), [new THREE.CylinderGeometry(.3, .25, .6, 16), std(0xff8aa0), [1.1, .55, .2]]]),
  laundry: mk([[new THREE.CylinderGeometry(.85, .7, 1.1, 20, 1, true), std(0xd8b07a), [0, .7, 0]], [new THREE.SphereGeometry(.42, 12, 8), std(0xff6a8a), [-.2, 1.2, .1]], [new THREE.SphereGeometry(.38, 12, 8), std(0x6ac0ff), [.25, 1.25, -.1]], [new THREE.SphereGeometry(.34, 12, 8), std(0xffe07a), [0, 1.35, .3]]]),
  bills: mk([[new THREE.BoxGeometry(1.0, 1.4, .04), std(0xf6f0e0), [0, 1.0, 0]], [new THREE.BoxGeometry(.7, .08, .05), std(0x6a7080), [0, 1.35, .01]], [new THREE.BoxGeometry(.5, .06, .05), std(0x6a7080), [-.1, 1.15, .01]], [new THREE.BoxGeometry(.4, .14, .05), std(0x3ab87a), [.15, .55, .01]]]),
};
const OBJS = [['clock', 24, 'Wake up'], ['bus', 24, 'Commute'], ['laptop', 24, 'Work'], ['meal', 24, 'Eat'], ['bed', 24, 'Sleep'], ['mail', 25, 'Emails'], ['dishes', 25, 'Dishes'], ['laundry', 25, 'laundry'], ['bills', 25, 'bills']];
OBJS.forEach(([k]) => { ringG.add(OBJ[k]); OBJ[k].scale.setScalar(.001); });
const why = new THREE.Mesh(new THREE.SphereGeometry(.35, 16, 12), new THREE.MeshBasicMaterial({ color: 0xfff0c0, transparent: true, opacity: 0, fog: false })); scene.add(why);
const whyHalo = glowS(0xffc070); whyHalo.scale.setScalar(3);
// freedom: chain around the boulder ; passion: flowers up the slope
const bLinks = [];
for (let k = 0; k < 36; k++) { const m = new THREE.Mesh(linkGeo, steel); m.castShadow = true; m.scale.setScalar(1.3); scene.add(m); bLinks.push(m); }
const FN = 900;
const flowerG = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(.32, 1), new THREE.MeshStandardMaterial({ roughness: .5, emissive: 0x220a00 }), FN);
const stemG = new THREE.InstancedMesh(new THREE.CylinderGeometry(.04, .05, 1, 5), new THREE.MeshStandardMaterial({ color: 0x3a8a4a, roughness: .8 }), FN);
const FL = [];
{ const pal = [0xff4d6a, 0xffc040, 0xb070ff, 0xff8a3a, 0xfff0e0, 0xff6ab0].map(c => new THREE.Color(c));
  for (let i = 0; i < FN; i++) { const s = cl(Math.pow(hash(i * 1.7), 1.2) * .86), side = (hash(i * 3.3) * 2 - 1) * (2.5 + 9 * hash(i * 5.1)); const p = P(s), q = P(Math.min(1, s + .003)), d = q.clone().sub(p).setY(0).normalize();
    const x = p.x - d.z * side, z = p.z + d.x * side; FL.push({ p: V(x, Hm(x, z), z), s, h: .5 + .9 * hash(i * 7.7), t0: hash(i * 9.1) });
    flowerG.setColorAt(i, pal[i % pal.length]); } }
flowerG.castShadow = true; scene.add(flowerG, stemG);
const DM = new THREE.Object3D();

// ---------------------------------------------------------------- boulder path (piecewise, with rolling)
const bS = [];          // [t0, t1, f(u)->Vector3 of ground contact point, ease]
const mtnSeg = (t0, t1, s0, s1, ease = sm) => bS.push([t0, t1, u => P(lerp(s0, s1, ease(u))), 0]);
const gndSeg = (t0, t1, a, b, ease = sm, via) => bS.push([t0, t1, u => { const e = ease(u); let p; if (via) { const q1 = a.clone().lerp(via, e), q2 = via.clone().lerp(b, e); p = q1.lerp(q2, e); } else p = a.clone().lerp(b, e); p.y = Hm(p.x, p.z); return p; }]);
const pathSeg = (t0, t1, pts, ease = sm) => bS.push([t0, t1, u => { const f = ease(u) * (pts.length - 1), i = Math.min(pts.length - 2, Math.floor(f)); const p = pts[i].clone().lerp(pts[i + 1], f - i); p.y = Hm(p.x, p.z); return p; }]);
// hook
const tTop = wt(2, 'top'), tRoll = wt(2, 'And the stone');
mtnSeg(-1, tTop, .78, 1, x => x);
mtnSeg(tRoll - .15, tRoll + 3.6, 1, 0, x => ein(x) * .6 + x * .4);
// to Corinth, then the gap, then the crossroads
const C1b = C1.clone().add(V(-1, 0, 0)), WSb = WS.clone().add(V(-5.5, 0, 2)), XSb = XS.clone();
gndSeg(S1 - .4, S1 + 4.2, P(0), C1b, sm, P(0).clone().lerp(C1b, .5).add(V(0, 0, 14)));
gndSeg(S2 - .2, S2 + 3.6, C1b, WSb);
gndSeg(S4 - .2, S4 + 4.0, WSb, XSb, sm, WSb.clone().lerp(XSb, .5).add(V(0, 0, -10)));
pathSeg(wt(19, 'revolt') - .3, S5 + 2.8, WAY[2].slice(0, 40), x => ein(x) * .5 + x * .5);
// walk-down scene: the stone rests at the foot of the mountain ; routine ring ; back at the foot ; the final climb
bS.push([S5 + 2.8, S5 + 2.81, () => P(0), 0]);
const ringPt = (t) => { const a = .55 * (t - S6) - 1.6; return RS.clone().add(V(RR * Math.cos(a), 0, RR * Math.sin(a))); };
bS.push([S6 + 1.4, S7 - 1.6, u => ringPt(lerp(S6 + 1.4, S7 - 1.6, u)), 0]);
bS.push([S7 - 1.6, S7 - 1.59, () => P(.0), 0]);
mtnSeg(S7 + 1, Bt(29) + 4.5, 0, .1);
bS.push([S8 - 1.6, S8 - 1.59, () => P(.82), 0]);
const tSummit = en(31) + .2, tRoll2 = wt(33, 'rolls') - .2;
mtnSeg(S8 - 1, tSummit, .82, 1, x => x);
mtnSeg(tRoll2, tRoll2 + 4.0, 1, 0, x => ein(x) * .6 + x * .4);
bS.sort((a, b) => a[0] - b[0]);
function bGround(t) {
  let p = bS[0][2](0);
  for (const [t0, t1, f] of bS) { if (t < t0) break; p = f(Math.min(1, (t - t0) / Math.max(1e-3, t1 - t0))); }
  return p;
}
const bPos = t => { const p = bGround(t); return p.add(V(0, BR * .92, 0)); };
const QC = [new THREE.Quaternion()], PC = [bPos(0)], DT = 1 / 30;
const _ax = V(0, 0, 0), _q = new THREE.Quaternion();
function bQuat(t) {
  const n = Math.max(0, Math.floor(t / DT));
  while (QC.length <= n) {
    const k = QC.length, p = bPos(k * DT), m = p.clone().sub(PC[k - 1]).setY(0), d = m.length();
    const q = QC[k - 1].clone();
    if (d > 1e-5 && d < 6) { _ax.set(m.z, 0, -m.x).normalize(); _q.setFromAxisAngle(_ax, d / BR); q.premultiply(_q); }
    QC.push(q); PC.push(p);
  }
  return QC[n];
}
const bDir = t => { const a = bGround(t - .25), b = bGround(t + .25), d = b.sub(a).setY(0); return d.length() > 1e-3 ? d.normalize() : null; };

// ---------------------------------------------------------------- figure placement
// returns {p, dir, kind, ph, vis}
function figState(t) {
  const B0 = bPos(t), gp = bGround(t);
  const pushAt = (s0dir) => { const d = s0dir || V(-1, 0, 0); const p = gp.clone().addScaledVector(d, -(BR + .78)); p.y = Hm(p.x, p.z); return { p, dir: d, kind: 'push', ph: t * 3.2, vis: 1 }; };
  const mtnWalk = (s, down) => { const p = P(s), q = P(Math.min(1, s + .004)), d = q.clone().sub(p).setY(0).normalize(); if (down) d.negate(); return { p: p.clone().add(V(0, 0, 0)), dir: d, kind: 'walk', ph: t * 4.2, vis: 1 }; };
  const upDir = s => { const p = P(s), q = P(Math.min(1, s + .004)); return q.sub(p).setY(0).normalize(); };
  // hook
  if (t < tTop) return pushAt(upDir(lerp(.78, 1, cl((t + 1) / (tTop + 1)))));
  if (t < wt(3, 'walks')) { const s = P(.995), d = upDir(.99); const p = s.clone().addScaledVector(d, -1.2); p.y = Hm(p.x, p.z); return { p, dir: t < tRoll + .6 ? d : d.clone().negate(), kind: 'stand', ph: 0, vis: 1 }; }
  if (t < S1 - .5) return mtnWalk(lerp(.985, .62, seg(t, wt(3, 'walks'), S1 - .5)), true);
  // Corinth: a king before his temple
  if (t < S2 - .3) { const p = C1.clone().add(V(3.2, 0, 3.0)); p.y = Hm(p.x, p.z); const d = V(-.55, 0, -1).normalize(); return { p, dir: d, kind: 'stand', ph: 0, vis: env(t, S1 + 2.2, S2 - .3, .8, .6) }; }
  // the absurd: standing at the edge of the gap, looking up
  if (t < S4 - .3) { const p = WS.clone().add(V(-3.2, 0, -1.5)); p.y = Hm(p.x, p.z); return { p, dir: V(1, 0, .15).normalize(), kind: 'stand', ph: 0, vis: env(t, S3 - .3, S4 - .3, .8, .6) }; }
  // crossroads: behind the stone
  if (t < S5) { const d = bDir(t) || V(0, 0, 1); const r = pushAt(t > wt(19, 'revolt') - .3 ? d : V(0, 0, 1)); r.vis = env(t, S4 + 3.0, S5 - .2, .8, .6); if (t < wt(19, 'revolt')) { r.kind = 'stand'; } return r; }
  // the walk down
  if (t < S6) {
    if (t < wt(21, 'walk')) { const s = P(.993), d = upDir(.99).negate(); const p = s.clone(); return { p, dir: d, kind: 'stand', ph: 0, vis: env(t, S5 + 1.5, S6, .8, .6) }; }
    const r = mtnWalk(lerp(.99, .55, seg(t, wt(21, 'walk'), S6)), true); r.vis = env(t, S5 + 1.5, S6, .8, .6); return r;
  }
  // routine
  if (t < S7 - 1) { const a = .55 * (t - S6) - 1.6; const d = V(-Math.sin(a), 0, Math.cos(a)); const r = pushAt(d); r.vis = env(t, S6 + 1.6, S7 - 1, .8, .5); return r; }
  // freedom
  if (t < S8 - 1) { const d = upDir(0); const r = pushAt(d); r.vis = env(t, S7 - .6, S8 - 1, .8, .5); if (t < S7 + 1) r.kind = 'stand'; return r; }
  // ending
  if (t < tSummit) { const s = lerp(.82, 1, seg(t, S8 - 1, tSummit)); const r = pushAt(upDir(Math.min(.99, s))); r.vis = sm(seg(t, S8 - .9, S8)); return r; }
  if (t < wt(33, 'walk')) { const s = P(.995), d = upDir(.99); const p = s.clone().addScaledVector(d, -1.2); p.y = Hm(p.x, p.z); return { p, dir: t < tRoll2 + .8 ? d : d.clone().negate(), kind: 'stand', ph: 0, vis: 1 }; }
  return mtnWalk(lerp(.985, .8, seg(t, wt(33, 'walk'), END)), true);
}

// ---------------------------------------------------------------- camera
const CK = [];   // [t, posFn, lookFn]
const K = (t, p, l) => CK.push([t, typeof p === 'function' ? p : () => p.clone(), typeof l === 'function' ? l : () => l.clone()]);
const BP = t => bPos(t);
function frameB(t) { const p = bPos(t); const r = V(p.x, 0, p.z); const out = r.length() > 1 ? r.normalize() : V(1, 0, 0); let d = bDir(t); if (!d) { const s = .9; d = P(s + .01).sub(P(s)).setY(0).normalize(); } const n = V(-d.z, 0, d.x); if (n.dot(out) < 0) n.negate(); return [p, d, n]; }
const rel = (o, look = V(0, .6, 0)) => [t => { const [p, d, out] = frameB(t); return p.clone().addScaledVector(out, o.x).addScaledVector(d, o.z).add(V(0, o.y, 0)); },
  t => { const [p, d, out] = frameB(t); return p.clone().addScaledVector(out, look.x).addScaledVector(d, look.z).add(V(0, look.y, 0)); }];
const relF = (o, look) => { const fr = t => { const f = figState(t), r = V(f.p.x, 0, f.p.z).normalize(), d = f.dir.clone(), n = V(-d.z, 0, d.x); if (n.dot(r) < 0) n.negate(); return [f.p, d, n]; };
  return [t => { const [p, d, n] = fr(t); return p.clone().addScaledVector(n, o.x).addScaledVector(d, o.z).add(V(0, o.y, 0)); }, t => { const [p, d, n] = fr(t); return p.clone().addScaledVector(n, look.x).addScaledVector(d, look.z).add(V(0, look.y, 0)); }]; };
{
  const sum = P(1).add(V(0, 2, 0)), base = P(0);
  const dS = P(1).sub(P(.97)).setY(0).normalize(), nS = V(-dS.z, 0, dS.x); if (nS.dot(V(P(.97).x, 0, P(.97).z)) < 0) nS.negate();
  const atS = (n, d, y) => sum.clone().addScaledVector(nS, n).addScaledVector(dS, d).add(V(0, y, 0));
  K(0, ...rel(V(3.4, 1.2, 1.2), V(0, .2, -.3)));
  K(4.5, ...rel(V(6.5, 2.8, -1.4), V(0, .6, -1.3)));
  K(Bt(1) + 1.5, ...rel(V(12, 6, -3), V(0, 1.2, 0)));
  K(tTop - .6, atS(11, -3, 1.5), sum.clone().add(V(0, -.5, 0)));
  K(tRoll + .4, atS(13, -4, 3), t => bPos(t));
  K(tRoll + 3.0, V(80, 22, 62), t => bPos(t).add(V(0, 1, 0)));
  K(Bt(3) + 1.5, V(150, 52, 150), V(8, 20, 4));
  K(S1 - .4, V(170, 50, 170), V(14, 18, 10));
  K(S1 + 2.5, ...rel(V(-14, 6, -16), V(0, 2, 6)));
  K(S1 + 4.6, C1.clone().add(V(-12, 5, -16)), C1.clone().add(V(0, 3.5, 8)));
  K(Bt(6) + 1, C1.clone().add(V(-14, 4.5, -10)), C1.clone().add(V(-5, 2.8, 6)));
  K(Bt(6) + 4, C1.clone().add(V(-12, 4, -6)), hg.position.clone().add(V(0, 2.6, 0)));
  K(Bt(7) + 1, C1.clone().add(V(-6, 9, -26)), C1.clone().add(V(0, 5, 16)));
  K(wt(7, 'Pointless'), C1.clone().add(V(-4, 14, -34)), V(10, 22, 0));
  K(S2 - .2, C1.clone().add(V(-6, 16, -38)), V(14, 20, 4));
  K(S2 + 3.2, WS.clone().add(V(-22, 8, -18)), WS.clone().add(V(-2, 1, 0)));
  K(Bt(9) + .5, WS.clone().add(V(-15, 11, -13)), WS.clone().add(V(0, 0, 0)));
  K(S3 + .2, WS.clone().add(V(-12, 3, -10)), WS.clone().add(V(-2, 2.5, 0)));
  K(Bt(10) + 3.5, WS.clone().add(V(-11, 1.8, -7)), WS.clone().add(V(0, 7, 1)));
  K(Bt(11) + 1, WS.clone().add(V(-13, 1.6, -9)), WS.clone().add(V(6, 13, 4)));
  K(Bt(12) - .4, WS.clone().add(V(-12, 2.2, -8)), WS.clone().add(V(8, 20, 2)));
  K(S4 + .5, WS.clone().add(V(-12, 2.2, -8)), WS.clone().add(V(8, 20, 2)));
  K(S4 + 4.5, XS.clone().add(V(-4, 9, -18)), XS.clone().add(V(0, 1, 4)));
  K(Bt(14) + 1, XS.clone().add(V(4, 22, -26)), XS.clone().add(V(-6, 0, 14)));
  K(Bt(16) + 1, XS.clone().add(V(10, 20, -24)), XS.clone().add(V(-2, 3, 16)));
  K(Bt(18), XS.clone().add(V(16, 18, -10)), XS.clone().add(V(-16, 2, -6)));
  K(wt(19, 'revolt'), XS.clone().add(V(14, 12, -8)), XS.clone().add(V(-22, 2, -10)));
  K(S5 + .5, t => bPos(t).add(V(10, 7, 6)), t => bPos(t).add(V(-6, 1, -4)));
  K(S5 + 2.2, V(40, 70, 90), V(0, 50, 0));
  K(Bt(20) + 1.6, atS(9, -2, -.5), sum.clone().add(V(0, .5, 0)));
  K(wt(21, 'walk'), atS(8, 1, 0), sum.clone().add(V(0, -.5, 0)));
  K(Bt(22) + 2, ...relF(V(8, 2.5, 3), V(0, 1.2, 0)));
  K(Bt(23) + 1, ...relF(V(13, 4, 4), V(0, 1.6, 0)));
  K(S6 - 2.2, ...relF(V(16, 5, 6), V(0, 1.8, 0)));
  K(S6 - .2, ...relF(V(34, 30, 4), V(-10, 34, 0)));
  K(S6 + 2.4, RS.clone().add(V(0, 15, -21)), RS.clone().add(V(0, 0, 3)));
  K(Bt(25), RS.clone().add(V(11, 9, -15)), RS.clone().add(V(1, 1, 2)));
  K(Bt(26), RS.clone().add(V(15, 7, -6)), RS.clone().add(V(0, 1.5, 2)));
  K(Bt(27), t => figState(t).p.clone().add(V(-7, 5, -7)), t => figState(t).p.clone().add(V(0, 2.4, 0)));
  K(S7 - .8, RS.clone().add(V(0, 40, -40)), RS.clone().add(V(0, 10, 0)));
  K(S7 + 1.2, base.clone().add(V(10, 3, 9)), base.clone().add(V(-1, 1.6, 0)));
  K(wt(28, 'passion'), base.clone().add(V(14, 4.5, 12)), base.clone().add(V(-6, 3, -2)));
  K(Bt(29), t => bPos(t).add(V(9, 2.4, 7)), V(0, 30, 0));
  K(S8 - 1.0, t => bPos(t).add(V(7, 2, 8)), V(0, 34, 0));
  K(S8 + .4, ...rel(V(11, 3, -2), V(0, 1, 1)));
  K(Bt(31) + 1, ...rel(V(8, 1.6, -1), V(0, 1.4, 0)));
  K(Bt(32) + .5, atS(12.5, -1.2, .6), sum.clone().addScaledVector(dS, -1.2).add(V(0, 0, 0)));
  K(tRoll2 + .3, atS(12, -4, 1.5), sum.clone().add(V(0, -1, 0)));
  K(END - 5, V(170, 70, 190), V(4, 26, 0));
  K(END + 1, V(200, 80, 230), V(4, 28, 0));
}
CK.sort((a, b) => a[0] - b[0]);
const _p = V(0, 0, 0), _l = V(0, 0, 0);
function camAt(t) {
  let i = 0; while (i < CK.length - 2 && t > CK[i + 1][0]) i++;
  const [ta, pa, la] = CK[i], [tb, pb, lb] = CK[i + 1];
  const u = sm(seg(t, ta, tb));
  _p.copy(pa(t)).lerp(pb(t), u); _l.copy(la(t)).lerp(lb(t), u);
  // keep the camera above the ground
  const gy = Hm(_p.x, _p.z) + .8; if (_p.y < gy) _p.y = gy;
  return [_p, _l];
}

// ---------------------------------------------------------------- 2D overlay: calm type
const ACC = '#ffc75a';
function txt(s, x, y, size, col = '#fff', o = {}) {
  g.save(); g.font = `${o.it ? '' : ''}${o.w || 600} ${size}px ${o.it ? 'IDI' : 'ID'}`; g.letterSpacing = (o.ls ?? -.02) * size + 'px';
  g.textAlign = o.a || 'center'; g.textBaseline = 'middle'; g.globalAlpha = o.al ?? 1;
  if (o.sh !== 0) { g.shadowColor = 'rgba(0,0,0,.6)'; g.shadowBlur = size * .3; g.shadowOffsetY = size * .04; }
  g.fillStyle = col; g.fillText(s, x, y); g.restore();
}
function backing(x, y, w, h, a) {
  if (a <= 0) return; g.save(); g.globalAlpha = a; g.translate(x, y); g.scale(w / 2, h / 2);
  const r = g.createRadialGradient(0, 0, 0, 0, 0, 1); r.addColorStop(0, 'rgba(6,4,18,.42)'); r.addColorStop(.6, 'rgba(6,4,18,.22)'); r.addColorStop(1, 'rgba(6,4,18,0)');
  g.fillStyle = r; g.beginPath(); g.arc(0, 0, 1, 0, Math.PI * 2); g.fill(); g.restore();
}
function head(t, t0, t1, lines, x, y, size, o = {}) {
  if (t < t0 - .1 || t > t1 + .1) return;
  { const a = sm(seg(t, t0, t0 + .7)) * (1 - sm(seg(t, t1 - .6, t1))); let mw = 0; g.save(); g.font = `${o.w || 600} ${size}px ID`;
    for (const ln of lines) { const ps = Array.isArray(ln) ? ln : [[ln]]; mw = Math.max(mw, ps.reduce((q, [p]) => q + g.measureText(p).width, 0)); } g.restore();
    backing(o.a === 'left' ? x + mw / 2 : x, y + (lines.length - 1) * size * .56, mw * 1.5 + 160, size * (lines.length * 1.12 + 1.6), a); }
  lines.forEach((ln, k) => {
    const d = t0 + k * (o.stag ?? .25), a = sm(seg(t, d, d + .7)) * (1 - sm(seg(t, t1 - .6, t1)));
    if (a <= 0) return; const rise = (1 - eout(seg(t, d, d + .9))) * 22;
    const parts = Array.isArray(ln) ? ln : [[ln, o.col || '#fff']];
    g.save(); g.font = `${o.w || 600} ${size}px ID`; g.letterSpacing = -.022 * size + 'px';
    const wsum = parts.reduce((s, [p]) => s + g.measureText(p).width, 0); g.restore();
    let xx = o.a === 'left' ? x : x - wsum / 2;
    for (const [p, c] of parts) { txt(p, xx, y + k * size * 1.12 + rise, size, c, { a: 'left', w: o.w, al: a }); g.save(); g.font = `${o.w || 600} ${size}px ID`; g.letterSpacing = -.022 * size + 'px'; xx += g.measureText(p).width; g.restore(); }
  });
}
function kick(t, t0, t1, s, x, y, o = {}) {
  const a = env(t, t0, t1, .6, .7); if (a <= 0) return; backing(x, y, s.length * (o.size || 24) * .9 + 120, 90, a * .8);
  txt(s.toUpperCase(), x, y, o.size || 24, o.col || ACC, { w: 600, ls: .22, a: o.a || 'center', al: a });
}
const _v = V(0, 0, 0);
function proj(p) { _v.copy(p).project(cam); return [(_v.x * .5 + .5) * W, (-_v.y * .5 + .5) * H, _v.z < 1]; }
function label(t, t0, t1, s, p3, dx = 0, dy = -40, o = {}) {
  const a = env(t, t0, t1, .5, .5); if (a <= 0) return; const [x, y, ok] = proj(p3); if (!ok) return;
  if (o.plate) { g.save(); g.font = `600 ${o.size || 30}px ID`; const w = g.measureText(s).width + 36; g.globalAlpha = a * .8; g.fillStyle = 'rgba(8,6,20,.75)'; rrect(x + dx - w / 2, y + dy - 26, w, 52, 26); g.fill(); g.restore(); }
  txt(s, x + dx, y + dy, o.size || 30, o.col || '#fff', { w: 600, al: a });
}
function rrect(x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }
// captions
function captions(t) {
  for (let k = 0; k < TL.caps.length; k++) {
    const [a, b0, s] = TL.caps[k], na = k + 1 < TL.caps.length ? TL.caps[k + 1][0] : 1e9, b = Math.min(b0 + .3, na - .02), a0 = k ? Math.max(a - .15, Math.min(TL.caps[k - 1][1] + .3, a) ) : a - .15;
    if (t < a0 || t > b) continue;
    const al = sm(seg(t, a0, a0 + .14)) * (1 - sm(seg(t, b - .14, b)));
    g.save(); g.font = '500 37px ID'; g.letterSpacing = '-0.3px'; const w = g.measureText(s).width;
    g.globalAlpha = al * .55; g.fillStyle = 'rgba(6,4,16,1)'; rrect(960 - w / 2 - 26, 975, w + 52, 58, 29); g.fill(); g.restore();
    txt(s, 960, 1004, 37, '#f6f2ea', { w: 500, al, sh: 0, ls: -.008 });
  }
}
// grain and vignette
const grains = [0, 1, 2, 3].map(k => { const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'), im = x.createImageData(256, 256);
  for (let i = 0; i < 256 * 256; i++) { const v = 128 + (hash(i * 1.37 + k * 999) - .5) * 160; im.data[i * 4] = im.data[i * 4 + 1] = im.data[i * 4 + 2] = v; im.data[i * 4 + 3] = 255; } x.putImageData(im, 0, 0); return c; });
const vig = (() => { const c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d'); const r = x.createRadialGradient(960, 540, 380, 960, 540, 1150); r.addColorStop(0, 'rgba(0,0,0,0)'); r.addColorStop(1, 'rgba(0,0,0,.55)'); x.fillStyle = r; x.fillRect(0, 0, W, H); return c; })();
function overlay(t) {
  g.clearRect(0, 0, W, H);
  // hook
  head(t, Bt(4) + .2, S1 - .2, [['The myth of ', '#fff'], ['Sisyphus', ACC]].map(x => x).length ? [[['The myth of ', '#fff'], ['Sisyphus', ACC]]] : [], 960, 200, 104, { w: 700 });
  kick(t, wt(4, 'Albert'), S1 - .2, 'Albert Camus  ·  1942', 960, 290);
  // Corinth
  kick(t, S1 + 3.4, Bt(6) + 1, 'Corinth', 960, 120);
  head(t, wt(5, 'Clever'), Bt(6) + .6, ['Clever, and proud.'], 960, 175, 76);
  label(t, wt(6, 'Death') - .1, Bt(7), 'Death, in chains', hg.position.clone().add(V(0, 5.6, 0)), 0, -40, { plate: 1 });
  head(t, wt(7, 'Not pain'), wt(7, 'Not fire') + .2, ['Not pain.'], 960, 190, 84);
  head(t, wt(7, 'Not fire'), wt(7, 'Pointless') - .1, ['Not fire.'], 960, 190, 84);
  head(t, wt(7, 'Pointless'), S2 - .1, [['Pointless work, ', '#fff'], ['without end.', ACC]], 960, 190, 84);
  // 1942
  head(t, wt(8, 'nineteen'), Bt(9) + .4, [[['1942', ACC]]], 960, 230, 150, { w: 700 });
  kick(t, wt(8, 'middle'), Bt(9) + .4, 'In the middle of a world war', 960, 335);
  head(t, wt(9, 'A gap'), S3 + .2, ['A gap every human falls into.'], 960, 180, 70);
  // the absurd
  const why3 = [wt(10, 'why'), wt(10, 'Why am'), wt(10, 'What is')];
  ['why?', 'Why am I here?', 'What is it all for?'].forEach((s, k) => { const a = env(t, why3[k], why3[k] + 2.6, .3, 1.2); if (a > 0) txt(s, [420, 600, 470][k], 560 - k * 120 - 50 * seg(t, why3[k], why3[k] + 2.6), [44, 52, 58][k], '#fff', { w: 500, al: a * .9 }); });
  head(t, wt(10, 'We need'), Bt(11) + .3, ['We need our lives to mean something.'], 960, 150, 60);
  head(t, wt(11, 'Silence'), Bt(12) + .2, ['Silence.'], 960, 150, 76);
  label(t, wt(12, 'Not the world') + .4, S4 + .4, 'the human need for meaning', usOrb.position, -60, -120, { size: 30, col: '#ffd8a8', plate: 1 });
  label(t, wt(12, 'Not the world'), S4 + .4, 'the silent world', worldOrb.position, 60, 250, { size: 30, col: '#c8d4ff', plate: 1 });
  head(t, wt(12, 'The absurd'), S4 + .3, [['The ', '#fff'], ['absurd', ACC]].length ? [[['The ', '#fff'], ['absurd', ACC]]] : [], 960, 150, 96, { w: 700 });
  // the question
  head(t, wt(13, 'If nothing'), Bt(14) + .3, ['If nothing out there gives life meaning,', [['is it still ', '#fff'], ['worth living?', ACC]]], 960, 165, 70, { stag: 1.6 });
  const wy = [[15, 'give up', 'Give up', WAY[0][34]], [16, 'hope', 'Hope beyond', WAY[1][60]], [18, 'third', 'Revolt', WAY[2][16]]];
  for (const [i, w, s, p] of wy) label(t, wt(i, w), S5 - .4, s, p.clone().add(V(0, 3, 0)), 0, -30, { plate: 1, col: i === 18 ? ACC : '#fff' });
  head(t, wt(17, 'leap'), Bt(18), ['A leap that looks away.'], 960, 165, 70);
  head(t, wt(18, 'Stay'), Bt(19), ['Stay.  Look.  Live anyway.'], 960, 165, 74);
  head(t, Bt(19) + .2, S5 + 1.2, [[['Revolt', ACC]]], 960, 180, 140, { w: 700 });
  // the walk down
  head(t, wt(21, 'The walk'), Bt(22) + .6, [['The walk ', '#fff'], ['back down', ACC]].length ? [[['The walk ', '#fff'], ['back down', ACC]]] : [], 960, 170, 96, { w: 700 });
  head(t, wt(22, 'No illusions'), Bt(23) + .2, ['No illusions.  No false hope.'], 960, 170, 66);
  head(t, wt(23, 'stronger'), S6 - .2, [['Stronger than ', '#fff'], ['his rock.', ACC]].length ? [[['Stronger than ', '#fff'], ['his rock.', ACC]]] : [], 960, 170, 96, { w: 700 });
  // routine
  const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
  days.forEach((d, k) => { const a = (k / 7) * Math.PI * 2 + .3; const p = RS.clone().add(V((RR + 3.4) * Math.cos(a), .3, (RR + 3.4) * Math.sin(a)));
    const hl = k === 0 ? env(t, wt(24, 'Monday') - .1, Bt(25) + 1, .3, .8) : 0;
    label(t, S6 + 2.6 + k * .15, Bt(27), d, p, 0, 0, { size: 26 + 10 * hl, col: hl > .1 ? ACC : 'rgba(255,255,255,.75)' }); });
  OBJS.forEach(([k, li, w]) => { const t0 = wt(li, w); label(t, t0, t0 + 1.8, w.charAt(0).toUpperCase() + w.slice(1), OBJ[k].getWorldPosition(V(0, 0, 0)).add(V(0, 2.4, 0)), 0, -10, { size: 30, plate: 1 }); });
  head(t, wt(25, 'Every one'), Bt(26) - .2, ['Everyone is pushing some kind of stone.'], 960, 150, 64);
  { const a = env(t, wt(26, 'why'), Bt(27) + .4, .6, .8); if (a > 0) { const [x, y, ok] = proj(why.position); if (ok) txt('why?', x, y - 70, 46, '#fff4d8', { w: 500, it: 1, al: a }); } }
  head(t, wt(27, 'It means'), S7 - .3, [['Live it ', '#fff'], ['awake.', ACC]].length ? [[['Live it ', '#fff'], ['awake.', ACC]]] : [], 960, 160, 104, { w: 700 });
  // freedom and passion
  head(t, wt(28, 'Freedom'), wt(28, 'passion') - .1, [[['Freedom', ACC]]], 960, 170, 110, { w: 700 });
  head(t, wt(28, 'passion'), Bt(29) + .3, [[['Passion', ACC]]], 960, 170, 110, { w: 700 });
  head(t, wt(29, 'But it'), S8 - .4, [['Your stone. ', '#fff'], ['Your mountain.', ACC]].length ? [[['Your stone. ', '#fff'], ['Your mountain.', ACC]]] : [], 960, 170, 92, { w: 700 });
  // the end
  head(t, Bt(31), Bt(32) - .1, ['“The struggle itself toward the heights', 'is enough to fill a man’s heart.”'], 960, 150, 64, { w: 500, stag: .6 });
  head(t, Bt(32) + .1, wt(33, 'So the') + .4, [[['One must imagine Sisyphus ', '#fff'], ['happy.', ACC]]], 960, 165, 84, { w: 700 });
  kick(t, Bt(32) + 1.2, wt(33, 'So the') + .4, 'Albert Camus, The Myth of Sisyphus', 960, 250, { col: '#fff3d8' });
  head(t, END - 5.2, END - .4, [[['The myth of ', '#fff'], ['Sisyphus', ACC]]], 960, 470, 104, { w: 700 });
  kick(t, END - 4.6, END - .4, 'Albert Camus  ·  1942', 960, 560, { col: '#fff3d8' });
  captions(t);
}

// ---------------------------------------------------------------- world detail: far ranges, clouds, grass, dust
const WC = V(40, 0, 20);
const ridges = [640, 780, 940].map((rr, L) => {
  const N = 360, pos = [], idx = [];
  for (let i = 0; i <= N; i++) { const a = i / N * Math.PI * 2, x = WC.x + rr * Math.cos(a), z = WC.z + rr * Math.sin(a);
    const hh = (22 + L * 16) * (.45 + .55 * (1 - Math.abs(noise2(a * (5 + L * 2) + L * 9, L)))) + 14 * Math.max(0, noise2(a * 13 + L * 3, 2 + L)) + 30 * Math.pow(Math.max(0, noise2(a * 2.2 + L * 5, 7)), 2) * (1 + L * .5);
    pos.push(x, -6, z, x, hh, z); }
  for (let i = 0; i < N; i++) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
  const g2 = new THREE.BufferGeometry(); g2.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g2.setIndex(idx);
  const m = new THREE.Mesh(g2, new THREE.MeshBasicMaterial({ color: 0x334455, fog: false, side: THREE.DoubleSide })); m.renderOrder = -0.5 - L; scene.add(m); return m; });
const cloudTex = (() => { const c = document.createElement('canvas'); c.width = 512; c.height = 256; const x = c.getContext('2d');
  for (let i = 0; i < 70; i++) { const px = 60 + hash(i * 3.1) * 392, py = 150 - Math.pow(hash(i * 5.7), 1.5) * 90 * Math.sin(Math.PI * (px - 40) / 432), r = 18 + hash(i * 9.3) * 46;
    const gr = x.createRadialGradient(px, py, 0, px, py, r); gr.addColorStop(0, 'rgba(255,255,255,.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = gr; x.fillRect(0, 0, 512, 256); }
  const t2 = new THREE.CanvasTexture(c); t2.colorSpace = THREE.SRGBColorSpace; return t2; })();
const clouds = [];
for (let i = 0; i < 46; i++) { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: cloudTex, color: 0xffffff, transparent: true, opacity: .5, depthWrite: false, fog: false }));
  const a = hash(i * 7.7) * Math.PI * 2, rr = 330 + hash(i * 3.9) * 420; sp.userData = { a, rr, y: 70 + hash(i * 1.3) * 150, w: 160 + hash(i * 2.2) * 220, sp: .002 + hash(i) * .003 };
  sp.renderOrder = -0.9; scene.add(sp); clouds.push(sp); }
const GN = 9000, grass = new THREE.InstancedMesh(new THREE.ConeGeometry(.07, .7, 3), new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1 }), GN);
{ let n = 0; const D2 = new THREE.Object3D();
  for (let i = 0; n < GN && i < 60000; i++) {
    const x = (hash(i * 4.13 + .5) - .5) * 520 + 40, z = (hash(i * 6.71 + .2) - .5) * 400 + 20, r = Math.hypot(x, z);
    if (r < MR * .9 && hash(i * 8.1) < .55) continue;
    if (Math.hypot(x - RS.x, z - RS.z) < 14) continue;
    const cl0 = Math.floor(i / 6), cx = x + (hash(cl0 + 1.7) - .5) * 0, sz = .6 + hash(i * 9.9) * .9;
    D2.position.set(cx, Hm(cx, z) + .25 * sz, z); D2.rotation.set((hash(i + 3) - .5) * .5, hash(i + 4) * 3, (hash(i + 5) - .5) * .5); D2.scale.set(sz, sz * (.8 + hash(i + 6) * .8), sz); D2.updateMatrix();
    grass.setMatrixAt(n, D2.matrix); const v = .75 + .45 * hash(i * 2.9); grass.setColorAt(n, new THREE.Color(v * .95, v * 1.08, v * .9)); n++; }
  grass.count = n; }
grass.receiveShadow = true; scene.add(grass);
const DN = 900, dustG = new THREE.BufferGeometry(), dustP = new Float32Array(DN * 3); dustG.setAttribute('position', new THREE.BufferAttribute(dustP, 3));
const dust = new THREE.Points(dustG, new THREE.PointsMaterial({ map: glowTex, size: .22, transparent: true, opacity: .55, depthWrite: false, blending: THREE.AdditiveBlending, color: 0xffe0b0, fog: false }));
scene.add(dust); dust.frustumCulled = false;
function detail(t, th, cl2) {
  const c0 = th.hor.clone().lerp(th.ground, .45).multiplyScalar(.85), c1 = th.hor.clone().lerp(th.top, .15).multiplyScalar(.92), c2 = th.hor.clone().lerp(th.glow, .12);
  ridges[0].material.color.copy(c0); ridges[1].material.color.copy(c1); ridges[2].material.color.copy(c2);
  const night = th.stars;
  for (const c of clouds) { const u = c.userData, a = u.a + t * u.sp * .2; c.position.set(WC.x + u.rr * Math.cos(a), u.y, WC.z + u.rr * Math.sin(a)); c.scale.set(u.w, u.w * .42, 1);
    c.material.color.copy(th.hor).lerp(th.glow, .45).lerp(new THREE.Color(1, 1, 1), .25); c.material.opacity = .55 * (1 - .65 * night); }
  grass.material.color.copy(th.ground).multiplyScalar(1.55);
  dust.material.color.copy(th.glow).lerp(new THREE.Color(1, 1, 1), .4);
  const B2 = 26;
  for (let i = 0; i < DN; i++) { const bx = hash(i * 1.1) * B2, by = hash(i * 2.3) * B2 * .5, bz = hash(i * 3.7) * B2;
    const wx = ((bx + t * (.25 + .3 * hash(i)) - cl2.x) % B2 + B2) % B2, wy = ((by + t * .12 * hash(i + 9) - cl2.y) % (B2 * .5) + B2 * .5) % (B2 * .5), wz = ((bz + Math.sin(t * .3 + i) * .6 - cl2.z) % B2 + B2) % B2;
    dustP[i * 3] = cl2.x + wx - B2 / 2; dustP[i * 3 + 1] = cl2.y + wy - B2 * .2; dustP[i * 3 + 2] = cl2.z + wz - B2 / 2; }
  dustG.attributes.position.needsUpdate = true;
}
// ---------------------------------------------------------------- frame
const tmpQ = new THREE.Quaternion();
window.frame = function (t) {
  const th = theme(t);
  skyU.top.value.copy(th.top); skyU.hor.value.copy(th.hor); skyU.glow.value.copy(th.glow); skyU.t.value = t; skyU.stars.value = th.stars;
  scene.fog.color.copy(th.hor).multiplyScalar(.85);
  gndMat.color.copy(th.ground); rockI.material.color.copy(th.ground).multiplyScalar(1.5); mtnMat.color.copy(th.ground); trailMat.color.copy(th.trail);
  hemi.color.copy(th.hs); hemi.groundColor.copy(th.hg); hemi.intensity = 1.15;
  sun.color.copy(th.sun); sun.intensity = th.si * 1.35;
  // camera
  const [cp, cl2] = camAt(t); cam.position.copy(cp); cam.lookAt(cl2);
  sky.position.copy(cam.position);
  detail(t, th, cl2);
  // light: key from the camera side, glow on the far side
  const rise = sm(seg(t, Bt(32) - 1, Bt(32) + 4));
  const cf = V(0, 0, 0); cam.getWorldDirection(cf); cf.y = 0; cf.normalize();
  const gd = cf.clone().add(V(cf.z * .5, 0, -cf.x * .5)).normalize(); gd.y = t > S8 ? lerp(.02, .16, rise) : .14; gd.normalize();
  const sd = V(-gd.x * .55 + gd.z * .6, .62, -gd.z * .55 - gd.x * .6).normalize();
  skyU.sunDir.value.copy(gd); skyU.sunDisc.value = t > S8 ? rise : (t > S5 && t < S6 ? .8 : .0); skyU.sunCol.value.copy(th.glow);
  // boulder + figure
  const bp = bPos(t); boulder.position.copy(bp); boulder.quaternion.copy(bQuat(t));
  const f = figState(t); fig.position.copy(f.p); fig.rotation.y = Math.atan2(f.dir.x, f.dir.z); pose(f.kind, f.ph);
  figMat.opacity = f.vis; fig.visible = f.vis > .02; figMat.transparent = f.vis < .999;
  if (f.kind === 'stand' && t > Bt(11) - .5 && t < S4) neck.rotation.x = -.7 * sm(seg(t, Bt(11) - .5, Bt(11) + 1));
  crown.userData.m.opacity = env(t, wt(5, 'king') - .2, S2 - .3, .6, .6) * f.vis;
  const hero = env(t, wt(23, 'stronger') - .3, S6 + .5, .8, .8) + .6 * env(t, Bt(32) - .5, END, 1.2, 2);
  figMat.emissive.setRGB(.55 * hero, .32 * hero, .12 * hero);
  // shadow frustum follows the point of interest
  sun.target.position.copy(cl2); sun.position.copy(cl2).addScaledVector(sd, 120); sun.target.updateMatrixWorld();
  const span = Math.min(150, 22 + cam.position.distanceTo(cl2) * .55); Object.assign(sun.shadow.camera, { left: -span, right: span, top: span, bottom: -span }); sun.shadow.camera.updateProjectionMatrix();
  rim.position.copy(cl2).addScaledVector(gd, 80).add(V(0, 20, 0)); rim.target = sun.target; rim.color.copy(th.glow); rim.intensity = 1.6;
  // pulse up the trail during "pointless work, without end"
  { const a = env(t, wt(7, 'Pointless') - .2, S2 + .5, .4, .8); const u = ((t - wt(7, 'Pointless')) / 1.6) % 1; pulse.position.copy(P(cl(u))).add(V(0, 1, 0)); pulse.material.opacity = a * .9 * Math.sin(Math.PI * cl(u)); trailMat.emissive.copy(th.trail).multiplyScalar(a * .5); }
  // temple, hourglass and chains
  temple.visible = hg.visible = t > S1 - 3 && t < S2 + 6;
  if (temple.visible) {
    cols.forEach((c, k) => { const u = eout(seg(t, wt(5, 'king') - .8 + k * .07, wt(5, 'king') + .5 + k * .07)); c.scale.set(1, Math.max(.001, u), 1); c.visible = u > .01; });
    const hv = sm(seg(t, Bt(6) - .2, Bt(6) + .8)); hg.scale.setScalar(Math.max(.001, hv));
    const chain = seg(t, wt(6, 'Death') - .1, wt(6, 'chains') + .9);
    hgLinks.forEach((m, k) => { const u = k / hgLinks.length, a = u * Math.PI * 2 * 3.2, y = .8 + u * 3.6; const w = .12 + 1.15 * Math.pow(Math.abs(y - .4 - 2.2) / 2.2, .7) + .12;
      m.position.set(w * Math.cos(a), y, w * Math.sin(a)); m.rotation.set(Math.PI / 2 + (k % 2) * Math.PI / 2, -a, .3); m.visible = u < chain; });
    const flow = 1 - sm(seg(t, wt(6, 'no one'), wt(6, 'die') + .4)); stream.visible = flow > .05; stream.scale.set(1, Math.max(.01, flow), 1);
    const lev = (t - Bt(6)) * .03; sandTop.scale.set(1, cl(1 - lev), 1); sandBot.scale.set(1, cl(.4 + lev), 1);
  }
  // the gap
  const gv = t > S2 - 3 && t < S4 + 6; slabs.forEach(m => m.visible = false); fissure.visible = gv; ruin.visible = gv;
  if (gv) { const op = eout(seg(t, wt(9, 'A gap'), wt(9, 'sooner') + 1)) * 2.4 + .05;
    slabs[0].position.copy(WS).add(V(-9 - op / 2, -.45, 0)); slabs[1].position.copy(WS).add(V(9 + op / 2, -.45, 0));
    for (let i = 0; i <= FZ; i++) { const u = i / FZ, z = (u - .5) * 13.4, w = (op + .25) * (.35 + .65 * Math.sin(Math.PI * u)) / 2, j = noise2(u * 9, 3) * .5;
      const y0 = Hm(WS.x + j, WS.z + z) + .12; fisP.set([WS.x + j - w * (1 + .3 * noise2(u * 23, 1)), y0, WS.z + z, WS.x + j + w * (1 + .3 * noise2(u * 19, 7)), y0, WS.z + z], i * 6); }
    fisG.attributes.position.needsUpdate = true; fisG.computeBoundingSphere();
    fissure.material.color.setRGB(4.5, 1.1 + .3 * Math.sin(t * 3), .2); slabMat.color.copy(th.ground);
    fisGlow.position.copy(WS).add(V(0, .25, 0)); fisGlow.scale.set(op * 3 + 1, 16, 1); fisGlow.material.opacity = 0; }
  fisGlow.visible = false;
  // ash
  { const a = env(t, S2 + .5, S3 + 6, 1.5, 2); ash.material.opacity = a * .7; ash.visible = a > 0; if (a > 0) for (let i = 0; i < ashN; i++) {
    const x = (hash(i) - .5) * 80, z = (hash(i + 3) - .5) * 80, y = ((hash(i + 7) * 30 + t * (.4 + hash(i + 9) * .6)) % 30); ashP[i * 3] = WS.x + x + Math.sin(t * .3 + i) * 1.5; ashP[i * 3 + 1] = WS.y + y; ashP[i * 3 + 2] = WS.z + z; } ashG.attributes.position.needsUpdate = true; }
  // question rings
  const why3 = [wt(10, 'why'), wt(10, 'Why am'), wt(10, 'What is'), wt(11, 'answer') - .6];
  const fp = WS.clone().add(V(-3.2, 2.4, -1.5));
  rings.forEach((m, k) => { const u = seg(t, why3[k], why3[k] + 5.5); m.visible = u > 0 && u < 1; if (!m.visible) return;
    m.position.copy(fp).add(V(u * 16, u * 26, u * 14)); m.scale.setScalar(.6 + u * 6); m.material.opacity = Math.sin(Math.PI * u) * .7 * (1 - .6 * u); });
  // us and the world
  { const a = env(t, wt(12, 'collision') - .6, S4 + 1.5, .8, 1.2), m = eout(seg(t, wt(12, 'Not the world'), wt(12, 'The absurd')));
    const c0 = WS.clone().add(V(8, 20, 2));
    usOrb.position.copy(c0).add(V(lerp(-9, -2.6, m), -2, 0)); usOrb.scale.setScalar(1.4); usOrb.material.opacity = a;
    usHalo.position.copy(usOrb.position); usHalo.scale.setScalar(9 + .6 * Math.sin(t * 2)); usHalo.material.opacity = a * .8;
    worldOrb.position.copy(c0).add(V(lerp(12, 4.8, m), 1, 0)); worldOrb.scale.setScalar(5.5); worldOrb.rotation.y = t * .1; worldOrb.material.opacity = a * .5;
    worldCore.position.copy(worldOrb.position); worldCore.scale.setScalar(5.4); worldCore.material.opacity = a * .85;
    const mm = env(t, wt(12, 'The absurd') - .5, S4 + 1.5, .6, 1.2) * a; meet.position.copy(c0).add(V(-1.1, -1.2, 0)); meet.scale.setScalar(7 + .6 * Math.sin(t * 3)); meet.material.opacity = mm;
    [usOrb, usHalo, worldOrb, worldCore, meet].forEach(o => o.visible = o.material.opacity > .005); }
  { const a = env(t, Bt(11) - .5, S4 + 2, 1.5, 1.5); moon.visible = a > .01; const u = seg(t, Bt(11) - .5, S4 + 2); moon.position.copy(WS).add(V(50 + 16 * u, 40 + 8 * u, 52 - 24 * u)); moon.material.opacity = a; moon.material.transparent = a < 1; }
  // three ways
  const wv = t > S4 && t < S6;
  ways.forEach(m => m.visible = wv); edge.visible = wv; stairs.forEach(s => s.visible = wv);
  if (wv) {
    const show = k => sm(seg(t, Bt(14) + .4 + k * .5, Bt(14) + 1.4 + k * .5));
    wayMat[0].opacity = show(0) * (1 - sm(seg(t, wt(15, 'rejected'), wt(15, 'rejected') + 1.6))) * .9;
    edge.position.copy(WAY[0][60]).add(V(-3, Hm(WAY[0][60].x, WAY[0][60].z) + .2, 3)); edge.position.y = Hm(edge.position.x, edge.position.z) + .25; edge.material.opacity = wayMat[0].opacity * 1.1;
    wayMat[1].opacity = show(1) * (1 - sm(seg(t, wt(17, 'looks'), wt(17, 'looks') + 1.8))) * .85;
    wayMat[2].opacity = show(2) * (.55 + .45 * sm(seg(t, wt(18, 'third'), wt(18, 'third') + 1)));
    wayMat[2].emissive.setRGB(.5, .28, 0).multiplyScalar(.4 + 1.2 * env(t, wt(18, 'third'), S5 + 3, .6, 1));
    const sv = sm(seg(t, wt(16, 'hope'), wt(16, 'perfect'))) * (1 - sm(seg(t, wt(17, 'leap'), wt(17, 'looks') + 1.8)));
    const top = WAY[1][60];
    stairs.forEach((s, k) => { const u = k / stairs.length; s.position.set(top.x + 1, Hm(top.x, top.z) + .3 + u * 14 + Math.sin(t + k) * .05, top.z + u * 16);
      s.material.opacity = sv * cl(sv * 16 - k) * .95; s.visible = s.material.opacity > .01; });
    heaven.position.set(top.x + 1, Hm(top.x, top.z) + 18, top.z + 20); heaven.scale.setScalar(26 + Math.sin(t) * .6); heaven.material.opacity = sv * .9; heaven.visible = sv > .01;
  } else heaven.visible = false;
  // routine ring objects
  const rv = t > S6 - 1 && t < S7 + 1; ringG.visible = rv;
  const awake = sm(seg(t, Bt(27) + .5, Bt(27) + 2.5));
  hands[0].rotation.y = -(t - S6) * 1.4; hands[1].rotation.y = -(t - S6) * .12;
  if (rv) OBJS.forEach(([k, li, w], i) => { const o = OBJ[k], t0 = wt(li, w), u = eout(seg(t, t0 - .3, t0 + .5));
    const a = .55 * (t - S6) - 1.6 + .55 + i * (Math.PI * 2 / 10); o.position.set(RR * Math.cos(a), .2 + .15 * Math.max(0, Math.sin(t * 6 + i)), RR * Math.sin(a)); o.rotation.y = -a + Math.PI / 2;
    o.scale.setScalar(Math.max(.001, u * (1 + .25 * awake))); o.visible = u > .01;
    o.traverse(m => { if (m.material && m.material.emissive && !m.userData.e0) m.userData.e0 = m.material.emissive.clone(); if (m.userData.e0) m.material.emissive.copy(m.userData.e0).lerp(new THREE.Color(0x5a3010), awake * .8); }); });
  { const u = seg(t, wt(26, 'why') - .2, Bt(27) + 2); const a = env(t, wt(26, 'why') - .2, Bt(27) + 2, .4, 1); const p = fig.position.clone().add(V(0, 2.8 + u * 6, 0));
    why.position.copy(p); whyHalo.position.copy(p); why.material.opacity = a; whyHalo.material.opacity = a * .9; why.visible = whyHalo.visible = a > .01; }
  // freedom: the chain falls from the stone
  { const vis = t > S7 - .5 && t < S8 - 1; const tf = wt(28, 'Freedom');
    bLinks.forEach((m, k) => { m.visible = vis && t < S8 - 1; if (!m.visible) return; const a = k / bLinks.length * Math.PI * 2, ring2 = k % 2;
      const loc = V(Math.cos(a) * (BR + .12), Math.sin(a) * (BR + .12), 0); if (ring2) loc.set(0, Math.sin(a) * (BR + .12), Math.cos(a) * (BR + .12));
      const p = bp.clone().add(loc); const fall = cl((t - tf - hash(k) * .3) / 1.4);
      if (fall > 0) { const out = loc.clone().normalize(); p.addScaledVector(out, fall * (2 + 3 * hash(k + 1))); p.y = lerp(p.y, Hm(p.x, p.z) + .15, ein(fall)); }
      const gone = sm(seg(t, Bt(29) - 1.2, Bt(29) - .2)); m.scale.setScalar(Math.max(.001, 1.3 * (1 - gone))); m.visible = m.visible && gone < .99;
      m.position.copy(p); m.rotation.set(a + fall * 4 * hash(k + 4), ring2 ? Math.PI / 2 : 0, fall * 6 * hash(k + 2)); });
  }
  // passion: flowers bloom up the slope
  { const t0 = wt(28, 'passion') - .4; const vis = t > t0 - .1; flowerG.visible = stemG.visible = vis;
    if (vis) { for (let i = 0; i < FN; i++) { const F = FL[i], u = eout(seg(t, t0 + F.s * 3.5 + F.t0 * .6, t0 + F.s * 3.5 + F.t0 * .6 + 1.1)), h = F.h * u;
      DM.position.copy(F.p).add(V(0, h, 0)); DM.rotation.set(0, i, 0); DM.scale.setScalar(Math.max(.001, u * (.8 + .4 * F.t0))); DM.updateMatrix(); flowerG.setMatrixAt(i, DM.matrix);
      DM.position.copy(F.p).add(V(0, h / 2, 0)); DM.scale.set(1, Math.max(.001, h), 1); DM.updateMatrix(); stemG.setMatrixAt(i, DM.matrix); }
      flowerG.instanceMatrix.needsUpdate = true; stemG.instanceMatrix.needsUpdate = true; } }
  R.setRenderTarget(rtMain); R.render(scene, cam);
  bloom.render(R, null, rtMain, 0, false);
  gradeU.focus.value = cam.position.distanceTo(cl2); gradeU.time.value = t;
  R.setRenderTarget(null); R.render(gradeS, gradeC);
  // compose
  overlay(t);
  cg.drawImage(R.domElement, 0, 0); cg.drawImage(OV, 0, 0);
  const fade = sm(seg(t, 0, 1.2)) * (1 - sm(seg(t, END - 1.2, END)));
  if (fade < 1) { cg.fillStyle = `rgba(0,0,0,${1 - fade})`; cg.fillRect(0, 0, W, H); }
};
Promise.all(['500 40px ID','600 40px ID','700 40px ID','500 40px IDI'].map(f => document.fonts.load(f))).then(() => document.fonts.ready).then(() => { window.READY = true; });
