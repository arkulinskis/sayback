/* Spoken Miles: the lesson as a road you can touch, drawn in 3D (ND.stage, three.js). One scene for two places:
     - the sales pages (theme/assets/sb-road.js): every sign is a phrase of the free sample, every painted stretch of
       road is a silence you speak in, and the car drives in time with the audio;
     - the library (Pages/Library): every sign is a lesson of the level, the road behind the car is what's done.
     SB.roadScene(el, {length, stops: [{at, text, n, state}], gaps: [[from, to, kind]], at, onPick(index)})
       -> {drive(at, active, speaking), dispose()}      state: '' | 'done' | 'now' | 'locked'; kind: 'say' | 'rep'
   Everything is measured in the caller's own unit (seconds, or lessons). The words and buttons beside the scene do the
   same as clicking a sign, so nothing here is needed to use the page. The element's own HTML stays as the still version
   (no WebGL). Reduced motion: no animation, the car stands at the phrase being played. */
(function () {
  var SB = window.SB = window.SB || {};

  function build(ctx, o) {
    var T = ctx.THREE, scene = ctx.scene, small = ctx.small;
    var dark = document.documentElement.getAttribute('data-theme') === 'dark' ||
      (document.documentElement.getAttribute('data-theme') !== 'light' && matchMedia('(prefers-color-scheme: dark)').matches);
    if (ctx.el.closest('.lpc-root')) dark = false;               // the course pages are always printed on cream
    var C = dark ? { ground: '#33483F', side: '#15110F', road: '#1B1715', line: '#F1E1C6', hillA: '#1F3A35', hillB: '#7E3A2E', sun: '#F1E1C6', tree: '#4F7F74', board: '#F1E1C6', ink: '#2D2926', red: '#E07A63', teal: '#8DB8AE', mustard: '#E3B45A', locked: '#5B6A60', post: '#1B1715', cream: '#FFF8EB' }
      : { ground: '#DDBE8C', side: '#2D2926', road: '#2D2926', line: '#F1E1C6', hillA: '#345C55', hillB: '#B94B3D', sun: '#D9A441', tree: '#345C55', board: '#FFF8EB', ink: '#2D2926', red: '#C24F3F', teal: '#4C827A', mustard: '#D9A441', locked: '#C9A566', post: '#2D2926', cream: '#FFF8EB' };
    var mats = {};
    function mat(c) { return mats[c] || (mats[c] = new T.MeshLambertMaterial({ color: c, flatShading: true })); }
    function add(geo, c, x, y, z, parent) {
      var m = new T.Mesh(geo, typeof c === 'string' ? mat(c) : c);
      m.position.set(x || 0, y || 0, z || 0); m.castShadow = true; m.receiveShadow = true;
      (parent || scene).add(m); return m;
    }
    ctx.renderer.shadowMap.enabled = true;
    ctx.renderer.shadowMap.type = T.PCFSoftShadowMap;
    scene.add(new T.HemisphereLight(dark ? '#DCE4EE' : '#FFF9EC', dark ? '#3A332D' : '#D9BE92', dark ? 2.5 : 2.2));
    var key = new T.DirectionalLight(dark ? '#E6E9F2' : '#FFF3DC', dark ? 1.9 : 2.2);

    /* ---- the road: rows that wind, front to back ---- */
    var aspect = ctx.el.clientWidth / Math.max(1, ctx.el.clientHeight), n = o.stops.length;
    var rows = o.rows || (aspect > 1.5 ? 3 : (aspect > 1.05 ? 4 : (n > 20 ? 6 : 4)));
    var W = o.width || (aspect > 1.5 ? 17 : (aspect > 1.05 ? 12 : 8)), D = 3.3, pts = [], depth = (rows - 1) * D;
    for (var r = 0; r < rows; r++) {
      var dir = r % 2 ? -1 : 1, z = depth / 2 - r * D, steps = 8;
      for (var i = 0; i <= steps; i++) {
        var f = i / steps, x = dir * (-W / 2 + W * f);
        pts.push(new T.Vector3(x, 0, z + 0.42 * Math.sin(f * Math.PI * 4) * (f > 0.05 && f < 0.95 ? 1 : 0)));
      }
      if (r < rows - 1) pts.push(new T.Vector3(dir * (W / 2 + 1.35), 0, z - D / 2));
    }
    var curve = new T.CatmullRomCurve3(pts, false, 'centripetal');
    curve.arcLengthDivisions = 1200;
    var LEN = o.length;
    function u(at) { return Math.min(1, Math.max(0, 0.012 + 0.976 * at / LEN)); }
    function ribbon(u0, u1, half, y, shift) {          // a flat strip along the road
      var count = Math.max(2, Math.ceil((u1 - u0) * 700)), pos = [], idx = [];
      for (var i = 0; i <= count; i++) {
        var v = u0 + (u1 - u0) * i / count, p = curve.getPointAt(v), t = curve.getTangentAt(v), l = Math.hypot(t.x, t.z) || 1;
        var nx = -t.z / l, nz = t.x / l, s = shift || 0;
        pos.push(p.x + nx * (s + half), y, p.z + nz * (s + half), p.x + nx * (s - half), y, p.z + nz * (s - half));
        if (i) { var k = i * 2; idx.push(k - 2, k, k - 1, k, k + 1, k - 1); }
      }
      var g = new T.BufferGeometry();
      g.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
      g.setIndex(idx); g.computeVertexNormals();
      return g;
    }
    function strip(g, c) { var m = new T.Mesh(g, new T.MeshLambertMaterial({ color: c, side: T.DoubleSide })); m.receiveShadow = true; scene.add(m); return m; }

    /* ---- the land: a printed block ---- */
    var gw = W + 4.6, gd = depth + 6.0, gz = -1.05, rad = 0.9, sh = new T.Shape(), x0 = -gw / 2, y0 = -gd / 2;
    sh.moveTo(x0 + rad, y0); sh.lineTo(-x0 - rad, y0); sh.quadraticCurveTo(-x0, y0, -x0, y0 + rad); sh.lineTo(-x0, -y0 - rad);
    sh.quadraticCurveTo(-x0, -y0, -x0 - rad, -y0); sh.lineTo(x0 + rad, -y0); sh.quadraticCurveTo(x0, -y0, x0, -y0 - rad); sh.lineTo(x0, y0 + rad); sh.quadraticCurveTo(x0, y0, x0 + rad, y0);
    var slab = new T.Mesh(new T.ExtrudeGeometry(sh, { depth: 0.55, bevelEnabled: false, curveSegments: 8 }), [mat(C.ground), mat(C.side)]);
    slab.rotation.x = -Math.PI / 2; slab.position.set(0, -0.56, gz); slab.receiveShadow = true; scene.add(slab);

    strip(ribbon(0, 1, 0.62, 0.015), C.road);
    strip(ribbon(0, 1, 0.03, 0.03, 0.52), C.line);
    strip(ribbon(0, 1, 0.03, 0.03, -0.52), C.line);
    var total = curve.getLength(), dashes = Math.floor(total / 0.9);
    for (var q = 0; q < dashes; q++) strip(ribbon((q + 0.2) / dashes, (q + 0.65) / dashes, 0.035, 0.03), C.line);
    var gaps = (o.gaps || []).map(function (g) {       // the stretches you speak in: painted, and filled as the car goes over them
      var c = new T.Color(g[2] === 'rep' ? C.teal : C.red);
      strip(ribbon(u(g[0]), u(g[1]), 0.47, 0.022), c.clone().lerp(new T.Color(C.road), 0.45));
      var over = strip(ribbon(u(g[0]), u(g[1]), 0.47, 0.026), c);
      over.geometry.setDrawRange(0, 0);
      return { a: u(g[0]), b: u(g[1]), over: over, count: over.geometry.index.count };
    });
    var behind = strip(ribbon(0, 1, 0.07, 0.036), C.mustard), behindN = behind.geometry.index.count;
    behind.geometry.setDrawRange(0, 0);

    /* ---- signs ---- */
    var wide = !small && o.stops.some(function (s) { return s.text; });
    function board(s, hot) {
      var c = document.createElement('canvas'), g = c.getContext('2d');
      c.width = wide ? 512 : 192; c.height = wide ? 168 : 144;
      var done = s.state === 'done', off = s.state === 'locked';
      g.fillStyle = C.ink; g.fillRect(0, 0, c.width, c.height);
      g.fillStyle = hot ? C.red : (done ? C.teal : (off ? C.locked : C.board)); g.fillRect(9, 9, c.width - 18, c.height - 18);
      g.fillStyle = hot || done ? (dark ? '#1E0F0B' : '#FFF8EB') : C.ink;
      g.textAlign = 'center'; g.textBaseline = 'middle';
      var t = wide ? s.text : String(s.n), px = wide ? 62 : 92;
      do { g.font = '700 ' + px + 'px "Libre Franklin", "Segoe UI", sans-serif'; px -= 3; } while (g.measureText(t).width > c.width - 50 && px > 22);
      g.fillText(t, c.width / 2, c.height / 2 + 4);
      var tex = new T.CanvasTexture(c); tex.colorSpace = T.SRGBColorSpace; tex.anisotropy = 4;
      return tex;
    }
    var bw = wide ? 2.35 : (n > 20 ? 1.02 : 1.05), bh = wide ? 0.78 : 0.78, postG = new T.CylinderGeometry(0.035, 0.035, 0.62, 6), boardG = new T.BoxGeometry(bw, bh, 0.07);
    var signs = o.stops.map(function (s, i) {
      var g = new T.Group(), v = u(s.at), p = curve.getPointAt(v);
      g.position.set(p.x, 0, p.z - 1.02);
      add(postG, C.post, -bw * 0.28, 0.3, 0, g); add(postG, C.post, bw * 0.28, 0.3, 0, g);
      var face = new T.MeshLambertMaterial({ map: board(s, false) }), b = add(boardG, [mat(C.ink), mat(C.ink), mat(C.ink), mat(C.ink), face, mat(C.ink)], 0, 0.86, 0, g);
      b.rotation.x = -0.32; b.userData.i = i; ctx.pickables.push(b);
      scene.add(g);
      return { g: g, face: face, s: s, hot: false, k: 1 };
    });

    /* ---- the country around it ---- */
    var cone = new T.ConeGeometry(1, 1, 5), ball = new T.IcosahedronGeometry(0.34, 1), trunk = new T.CylinderGeometry(0.05, 0.07, 0.4, 5);
    var back = gz - gd / 2 + 0.55;
    var hills = [[-0.44, 2.0, 2.6, 'hillA'], [-0.3, 1.5, 1.7, 'hillB'], [-0.17, 2.1, 3.1, 'hillA'], [0.0, 1.5, 1.6, 'hillB'], [0.36, 2.2, 2.9, 'hillA'], [0.22, 1.5, 1.8, 'hillB'], [0.47, 1.1, 1.5, 'hillB']];
    hills.forEach(function (h, i) {
      var m = add(cone, C[h[3]], h[0] * gw * 0.94, h[2] / 2, back + (h[3] === 'hillB' ? 0.3 : -0.1));
      m.scale.set(h[1], h[2], 0.95); m.rotation.y = i * 0.7;
      if (h[3] === 'hillA') { var cap = add(cone, C.cream, m.position.x, h[2] * 0.86, m.position.z); cap.scale.set(h[1] * 0.285, h[2] * 0.285, 0.272); cap.rotation.y = m.rotation.y; }
    });
    var sun = new T.Mesh(new T.CircleGeometry(2.1, 48), new T.MeshBasicMaterial({ color: C.sun }));
    sun.position.set(gw * 0.11, 1.75, back - 0.9); scene.add(sun);
    var seed = 7; function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }
    var line = []; for (var lv = 0; lv <= 1; lv += 0.006) line.push(curve.getPointAt(lv));
    function free(x, z) {                                // never in front of the road or of a sign
      return line.every(function (p) { return Math.abs(p.x - x) > 1.15 || (p.z < z ? z - p.z > 1.55 : p.z - z > 1.0); }) &&
        signs.every(function (s) { var dx = Math.abs(s.g.position.x - x), dz = z - s.g.position.z; return dx > bw / 2 + 0.5 || dz < -1.1 || dz > 2.4; });
    }
    for (var a = 0, made = 0; a < 900 && made < (small ? 22 : 44); a++) {
      var tx = (rnd() - 0.5) * (gw - 1.2), tz = gz + (rnd() - 0.42) * (gd - 1.6);
      if (tz > gz + gd / 2 - 0.5 || !free(tx, tz)) continue;
      made++;
      var k = 0.75 + rnd() * 0.6, g = new T.Group(); g.position.set(tx, 0, tz); g.scale.setScalar(k); scene.add(g);
      if (made % 5 === 0) {                              // a cactus
        add(new T.CapsuleGeometry(0.1, 0.62, 3, 7), C.tree, 0, 0.4, 0, g);
        add(new T.CapsuleGeometry(0.06, 0.22, 3, 6), C.tree, 0.21, 0.5, 0, g); add(new T.CapsuleGeometry(0.06, 0.16, 3, 6), C.tree, -0.2, 0.42, 0, g);
      } else { add(trunk, C.post, 0, 0.2, 0, g); add(ball, made % 3 ? C.tree : C.mustard, 0, 0.62, 0, g); }
    }

    /* ---- the car ---- */
    function prism(p, w, bevel) {
      var s = new T.Shape(); p.forEach(function (q, i) { if (i) s.lineTo(q[0], q[1]); else s.moveTo(q[0], q[1]); });
      var g = new T.ExtrudeGeometry(s, { depth: w - bevel * 2, bevelEnabled: bevel > 0, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 2 });
      g.translate(0, 0, -(w - bevel * 2) / 2); return g;
    }
    var car = new T.Group(), shell = new T.Group(), chrome = dark ? '#CDBB9C' : '#F6EEDD', bodyC = dark ? '#D9654F' : '#B94B3D';
    add(prism([[-0.98, 0.2], [-1.04, 0.62], [-0.86, 0.56], [-0.3, 0.55], [0.5, 0.55], [0.92, 0.48], [1.0, 0.36], [0.98, 0.2]], 0.86, 0.05), bodyC, 0, 0, 0, shell);
    add(prism([[-0.52, 0.55], [-0.36, 0.9], [0.18, 0.9], [0.46, 0.55]], 0.72, 0.03), '#23323A', 0, 0, 0, shell);
    add(prism([[-0.42, 0.88], [-0.36, 0.97], [0.17, 0.97], [0.24, 0.88]], 0.78, 0.03), C.cream, 0, 0, 0, shell);
    add(new T.BoxGeometry(1.7, 0.05, 0.9), chrome, -0.02, 0.4, 0, shell);
    [1.05, -1.07].forEach(function (x) { add(new T.BoxGeometry(0.09, 0.11, 0.94), chrome, x, 0.25, 0, shell); });
    var lamp = new T.MeshBasicMaterial({ color: '#FFE7A8' }), tail = new T.MeshBasicMaterial({ color: '#8E1F16' });
    [0.29, -0.29].forEach(function (z) {
      add(new T.SphereGeometry(0.085, 10, 8), lamp, 1.02, 0.42, z, shell); add(new T.SphereGeometry(0.055, 8, 6), tail, -1.06, 0.52, z * 1.2, shell);
    });
    add(new T.BoxGeometry(0.34, 0.15, 0.42), C.mustard, -0.14, 1.07, 0.1, shell); add(new T.BoxGeometry(0.24, 0.12, 0.26), C.teal, 0.05, 1.05, -0.22, shell);
    var wheels = [], tyre = new T.CylinderGeometry(0.2, 0.2, 0.15, 16), hub = new T.CylinderGeometry(0.1, 0.1, 0.16, 8);
    [[0.62, 0.4], [0.62, -0.4], [-0.62, 0.4], [-0.62, -0.4]].forEach(function (w) {
      var g = new T.Group(); g.position.set(w[0], 0.2, w[1]); var t = add(tyre, '#17130F', 0, 0, 0, g), h = add(hub, chrome, 0, 0, 0, g);
      t.rotation.x = h.rotation.x = Math.PI / 2; car.add(g); wheels.push(g);
    });
    car.add(shell); car.scale.setScalar(small ? 1.12 : 1.0); scene.add(car);
    if (dark) { var beam = strip(new T.CircleGeometry(1.5, 20, -0.32, 0.64), '#E3B45A'); beam.material = new T.MeshBasicMaterial({ color: '#E3B45A', transparent: true, opacity: 0.32, side: T.DoubleSide, depthWrite: false }); beam.rotation.x = -Math.PI / 2; beam.position.set(0.95, 0.045, 0); car.add(beam); }

    /* ---- "your turn": a speech bubble over the car ---- */
    var bc = document.createElement('canvas'); bc.width = bc.height = 160;
    var b2 = bc.getContext('2d');
    b2.fillStyle = C.ink; b2.beginPath(); b2.arc(80, 68, 64, 0, 7); b2.fill(); b2.beginPath(); b2.moveTo(56, 118); b2.lineTo(80, 158); b2.lineTo(104, 118); b2.fill();
    b2.fillStyle = '#FFF8EB'; b2.beginPath(); b2.arc(80, 68, 55, 0, 7); b2.fill();
    b2.strokeStyle = b2.fillStyle = '#A8402F'; b2.lineWidth = 9; b2.lineCap = 'round';
    b2.beginPath(); b2.arc(80, 44, 13, 0, 7); b2.arc(80, 62, 13, 0, 7); b2.fill(); b2.beginPath(); b2.arc(80, 62, 27, 0.15, Math.PI - 0.15); b2.moveTo(80, 90); b2.lineTo(80, 102); b2.stroke();
    var bub = new T.Sprite(new T.SpriteMaterial({ map: new T.CanvasTexture(bc), depthTest: false })); bub.material.map.colorSpace = T.SRGBColorSpace;
    bub.scale.setScalar(0.001); scene.add(bub);

    key.position.set(-gw * 0.35, 13, gd * 0.55); key.castShadow = true; key.shadow.mapSize.set(small ? 1024 : 2048, small ? 1024 : 2048); key.shadow.radius = 3; key.shadow.bias = -0.0008; key.shadow.normalBias = 0.03;
    var sc = key.shadow.camera; sc.left = -gw * 0.62; sc.right = gw * 0.62; sc.top = gd * 0.8; sc.bottom = -gd * 0.8; sc.near = 1; sc.far = 40; sc.updateProjectionMatrix();
    scene.add(key);

    /* ---- driving ---- */
    var want = u(o.at || 0), now = want, active = -1, talk = false, bubble = 0, tilt = 0, tiltTo = 0, spin = 0;
    function place() {
      var p = curve.getPointAt(now), t = curve.getTangentAt(now);
      car.position.set(p.x, 0.03, p.z); car.rotation.y = Math.atan2(-t.z, t.x);
      behind.geometry.setDrawRange(0, Math.floor(behindN / 6 * now) * 6);
      gaps.forEach(function (g) { g.over.geometry.setDrawRange(0, Math.floor(g.count / 6 * Math.min(1, Math.max(0, (now - g.a) / (g.b - g.a)))) * 6); });
      bub.position.set(p.x, 2.05, p.z);
    }
    function mark(i) {
      if (i === active) return;
      active = i;
      signs.forEach(function (s, k) {
        var hot = k === i;
        if (hot !== s.hot) { s.hot = hot; var old = s.face.map; s.face.map = board(s.s, hot); s.face.needsUpdate = true; old.dispose(); }
      });
    }
    ctx.drive = function (at, i, speaking) { want = u(at); talk = !!speaking; mark(i == null ? -1 : i); };
    var cam = ctx.camera, box = [];
    [-1, 1].forEach(function (x) { [-1, 1].forEach(function (z) { box.push(new T.Vector3(x * gw / 2, -0.5, gz + z * gd / 2)); }); });
    box.push(new T.Vector3(gw * 0.11, 3.85, back - 0.9), new T.Vector3(-gw * 0.44, 2.6, back), new T.Vector3(gw * 0.36, 2.9, back));
    var dist = 30, dirV = new T.Vector3(0, aspect > 1.05 ? 0.72 : 0.95, 1).normalize(), look = new T.Vector3();
    function aim() {
      cam.position.copy(dirV).applyAxisAngle(new T.Vector3(0, 1, 0), tilt).multiplyScalar(dist).add(look);
      cam.lookAt(look); cam.updateMatrixWorld();
    }
    function fit() {                                     // as close as the whole block still fits
      var lo = 8, hi = 90, v = new T.Vector3();
      for (var i = 0; i < 26; i++) {
        dist = (lo + hi) / 2; var minY = 9, maxY = -9, maxX = 0;
        look.set(0, 0, 0);
        for (var j = 0; j < 2; j++) {
          cam.position.copy(dirV).multiplyScalar(dist).add(look); cam.lookAt(look); cam.updateMatrixWorld(); minY = 9; maxY = -9; maxX = 0;
          box.forEach(function (b) { v.copy(b).project(cam); minY = Math.min(minY, v.y); maxY = Math.max(maxY, v.y); maxX = Math.max(maxX, Math.abs(v.x)); });
          if (!j) look.y += (minY + maxY) / 2 * dist * Math.tan(cam.fov * Math.PI / 360) / dirV.z * 0.9;
        }
        if (maxX > 0.985 || maxY - minY > 1.94) lo = dist; else hi = dist;
      }
      dist = hi; aim();
    }
    function onMove(e) { if (e.pointerType === 'touch') return; var b = ctx.el.getBoundingClientRect(); tiltTo = -((e.clientX - b.left) / b.width - 0.5) * 0.22; }
    function onOut() { tiltTo = 0; }
    ctx.el.addEventListener('pointermove', onMove); ctx.el.addEventListener('pointerleave', onOut);
    ctx.now = function () { return { car: now, want: want, active: active, signs: signs.length, gaps: gaps.length }; };
    return {
      resize: fit,
      frame: function (t, dt) {
        var step = ctx.still ? 1 : 1 - Math.exp(-dt * 7), before = now;
        now += (want - now) * step;
        if (Math.abs(want - now) < 0.00002) now = want;
        place();
        spin -= (now - before) * total / 0.2; wheels.forEach(function (w) { w.rotation.z = spin; });
        var moving = Math.abs(now - before) > 0.000004;
        shell.position.y = ctx.still ? 0 : (moving ? Math.sin(t * 21) * 0.012 : Math.sin(t * 3) * 0.004);
        bubble += ((talk ? 1 : 0) - bubble) * (ctx.still ? 1 : 1 - Math.exp(-dt * 12));
        bub.scale.set(1.25 * bubble + 0.001, 1.25 * bubble + 0.001, 1); bub.visible = bubble > 0.02;
        signs.forEach(function (s) { s.k += ((s.hot ? 1.32 : 1) - s.k) * (ctx.still ? 1 : 1 - Math.exp(-dt * 9)); s.g.scale.setScalar(s.k); });
        tilt += (tiltTo - tilt) * (ctx.still ? 1 : 1 - Math.exp(-dt * 4));
        aim();
      },
      pick: function (obj) { if (o.onPick && obj.userData.i != null) o.onPick(obj.userData.i); },
      dispose: function () { ctx.el.removeEventListener('pointermove', onMove); ctx.el.removeEventListener('pointerleave', onOut); }
    };
  }

  SB.roadScene = function (el, o) {
    if (!el || !window.ND) return null;
    var h = null, last = [o.at || 0, null, false], dead = false;
    function start() {
      h = window.ND.stage(el, { fov: 28, camera: [0, 14, 20], build: function (ctx) { var a = build(ctx, o); ctx.drive.apply(null, last); return a; } });
    }
    function again() { if (!dead) { if (h) h.dispose(); el.classList.remove('nd-on'); start(); } }
    var seen = document.documentElement.getAttribute('data-theme'), mq = matchMedia('(prefers-color-scheme: dark)');
    var mo = new MutationObserver(function () { var v = document.documentElement.getAttribute('data-theme'); if (v !== seen) { seen = v; again(); } });
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    mq.addEventListener('change', again);
    (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(function () { if (!dead) start(); });
    return {
      drive: function (at, i, talk) {
        last = [at, i, talk];
        if (h && h.ctx && h.ctx.drive) { h.ctx.drive(at, i, talk); h.redraw(); }
      },
      state: function () { return h && h.ctx && h.ctx.now ? h.ctx.now() : null; },
      dispose: function () { dead = true; mo.disconnect(); mq.removeEventListener('change', again); if (h) h.dispose(); }
    };
  };
})();
