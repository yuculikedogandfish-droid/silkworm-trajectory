/* 块运动核心：只平移。浏览器沙盒与 Python 录制共用同一套规则。 */
(function (root) {
  const TILE = 72;
  const GAP = 8;
  const SEAM_HOME = TILE + GAP;
  const COL = ['#5eb6a8', '#5eb6a8', '#5eb6a8', '#e8a04c', '#e8a04c', '#6b7fd7', '#6b7fd7', '#c47bb0', '#c47bb0'];
  const G1 = [0, 1, 2];
  const SEAM = [3, 4];

  function gridPose() {
    const o = -(3 * TILE + 2 * GAP) / 2 + TILE / 2;
    const p = [];
    for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) {
      p.push({ x: o + c * (TILE + GAP), y: o + r * (TILE + GAP) });
    }
    return p;
  }
  const HOME = gridPose();
  /* 终点：1–3 整体上移保持间距；4 左上、5 右下（缝被拉开）；其余散开。不旋转。 */
  const END = [
    { x: -160, y: -170 }, { x: -80, y: -170 }, { x: 50, y: -90 },
    { x: -200, y: -40 }, { x: 180, y: 80 },
    { x: 160, y: -110 }, { x: -40, y: 140 }, { x: 160, y: 160 }, { x: -150, y: 90 }
  ];
  const KEY_A = [
    { t: 0, pose: HOME },
    { t: 2.2, pose: HOME.map((p, i) => ({ x: p.x + (i % 3) * 20, y: p.y - 30 })) },
    { t: 5, pose: END }
  ];

  function lerp(a, b, u) { return a + (b - a) * u; }
  function ease(u, kind) {
    u = Math.max(0, Math.min(1, u));
    return kind === 'linear' ? u : u * u * (3 - 2 * u);
  }
  function centroid(idxs, pose) {
    let x = 0, y = 0;
    idxs.forEach(i => { x += pose[i].x; y += pose[i].y; });
    return { x: x / idxs.length, y: y / idxs.length };
  }
  function copy(pose) { return pose.map(p => ({ x: p.x, y: p.y })); }

  function applyRigidKeep(base, fromPose, toPose, idxs, u) {
    const c0 = centroid(idxs, fromPose);
    const c1 = centroid(idxs, toPose);
    const cx = lerp(c0.x, c1.x, u);
    const cy = lerp(c0.y, c1.y, u);
    idxs.forEach(i => {
      base[i] = { x: cx + (fromPose[i].x - c0.x), y: cy + (fromPose[i].y - c0.y) };
    });
  }
  function applyPer(base, fromPose, toPose, idxs, u) {
    idxs.forEach(i => {
      base[i] = { x: lerp(fromPose[i].x, toPose[i].x, u), y: lerp(fromPose[i].y, toPose[i].y, u) };
    });
  }

  function interpPair(fromPose, toPose, u, mode, land) {
    const out = copy(fromPose);
    const rest = [0, 1, 2, 3, 4, 5, 6, 7, 8];
    const used = new Set();
    function take(idxs) { idxs.forEach(i => used.add(i)); }
    if (mode === 'perBlock') {
      applyPer(out, fromPose, toPose, rest, u);
      return out;
    }
    if (mode === 'groupRigid' || mode === 'groupAndSeam') {
      if (land === 'honorEnd') applyPer(out, fromPose, toPose, G1, u);
      else applyRigidKeep(out, fromPose, toPose, G1, u);
      take(G1);
    }
    if (mode === 'seamRigid' || mode === 'groupAndSeam') {
      if (land === 'honorEnd') applyPer(out, fromPose, toPose, SEAM, u);
      else applyRigidKeep(out, fromPose, toPose, SEAM, u);
      take(SEAM);
    }
    rest.filter(i => !used.has(i)).forEach(i => {
      applyPer(out, fromPose, toPose, [i], u);
    });
    return out;
  }

  function sampleC(t, mode, land, easeKind) {
    const u = ease(t / 5, easeKind);
    return interpPair(HOME, END, u, mode, land);
  }
  function sampleA(t, mode, land, easeKind) {
    let a = KEY_A[0], b = KEY_A[KEY_A.length - 1];
    for (let i = 0; i < KEY_A.length - 1; i++) {
      if (t >= KEY_A[i].t && t <= KEY_A[i + 1].t) { a = KEY_A[i]; b = KEY_A[i + 1]; break; }
    }
    const u = ease((t - a.t) / Math.max(1e-6, b.t - a.t), easeKind);
    return interpPair(a.pose, b.pose, u, mode, land);
  }
  function sample(t, o) {
    o = o || {};
    const mode = o.mode || 'perBlock';
    const land = o.land || 'keepGlue';
    const easeKind = o.ease || 'smooth';
    t = Math.max(0, Math.min(5, t));
    return (o.gen === 'A') ? sampleA(t, mode, land, easeKind) : sampleC(t, mode, land, easeKind);
  }
  function overlap(pose) {
    let n = 0, area = 0;
    for (let i = 0; i < 9; i++) for (let j = i + 1; j < 9; j++) {
      const ax0 = pose[i].x - TILE / 2, ay0 = pose[i].y - TILE / 2;
      const bx0 = pose[j].x - TILE / 2, by0 = pose[j].y - TILE / 2;
      const ix = Math.max(0, Math.min(ax0 + TILE, bx0 + TILE) - Math.max(ax0, bx0));
      const iy = Math.max(0, Math.min(ay0 + TILE, by0 + TILE) - Math.max(ay0, by0));
      const a = ix * iy;
      if (a > 1) { n++; area += a; }
    }
    return { n, area: Math.round(area) };
  }
  function seamGap(pose) {
    return Math.round(Math.hypot(pose[3].x - pose[4].x, pose[3].y - pose[4].y) * 10) / 10;
  }
  function bbox(pose) {
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    pose.forEach(p => {
      x0 = Math.min(x0, p.x - TILE / 2); y0 = Math.min(y0, p.y - TILE / 2);
      x1 = Math.max(x1, p.x + TILE / 2); y1 = Math.max(y1, p.y + TILE / 2);
    });
    return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
  }

  root.BlockMotion = {
    TILE, GAP, SEAM_HOME, COL, G1, SEAM, HOME, END, sample, overlap, seamGap, bbox, DUR: 5
  };
})(typeof window !== 'undefined' ? window : globalThis);
