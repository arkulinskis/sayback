/* Spoken Miles, everything for when the car is parked. Each piece is wrapped by one page:
     SB.clips(el, {items, labels, onShow(i), onEnd()})   Pages/Parked: plays short cuts of the real lesson audio one after
         another. item = {url, from, turn, reveal, to, prompt, answer, lang}: prompt, silence to say it, answer.
         -> {play, pause, go(i), state, destroy}
     SB.minutes.can() -> Promise bool, SB.minutes.listen(lang) -> Promise number or 0     Components/TripSetup: "I have 22
         minutes", spoken. Only where the browser can prove it understands speech ON THE DEVICE; otherwise can() is false.
     SB.rec.start({max, onTick(sec), onDone(base64, type, seconds, url), onFail(why)}) / stop() / cancel()     Pages/Gift
     SB.voice(base64, type) -> object URL
     SB.mileCard(canvas, {minutes, title, sub, distance, name, foot}) / SB.shareCanvas(canvas, name, text) -> Promise text
     SB.keyTest(el, {src, labels, onPress(name)}) -> {destroy}      Pages/Car: which buttons of this car reach the page */
(function () {
  var SB = window.SB = window.SB || {};
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  var PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13a1 1 0 0 0 1.5.86l10.4-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5z" fill="currentColor"/></svg>';
  var PAUSE = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6.5" y="5" width="4" height="14" rx="1.2" fill="currentColor"/><rect x="13.5" y="5" width="4" height="14" rx="1.2" fill="currentColor"/></svg>';

  SB.clips = function (el, o) {
    var items = o.items || [], L = Object.assign({ play: 'Play', pause: 'Pause', listen: 'Listen', turn: 'Your turn: say it out loud', answer: 'The answer', failed: "This phrase's audio didn't load." }, o.labels || {});
    var a = new Audio(), i = 0, dead = false, want = false, raf = 0, skipTo = null, fails = 0;
    a.preload = 'auto';
    el.innerHTML = '<div class="smp-stage"><p class="smp-cue"></p><p class="smp-prompt"></p><p class="smp-answer"></p></div>' +
      '<div class="smp-bar" aria-hidden="true"><i></i></div>' +
      '<div class="smp-keys"><button type="button" class="smp-play" aria-label="' + esc(L.play) + '">' + PLAY + PAUSE + '</button><span class="smp-count"></span></div><p class="smp-fail" role="status"></p>';
    var q = function (s) { return el.querySelector(s); }, btn = q('.smp-play');
    function paint() {
      var it = items[i]; if (!it) return;
      var t = skipTo !== null ? it.from : a.currentTime, shown = t >= it.reveal - 0.05, turn = t >= it.turn && !shown;
      q('.smp-cue').textContent = shown ? L.answer : (turn ? L.turn : L.listen);
      q('.smp-prompt').textContent = it.prompt;
      q('.smp-answer').textContent = shown ? it.answer : '';
      q('.smp-answer').lang = it.lang || '';
      q('.smp-bar i').style.transform = 'scaleX(' + Math.min(1, Math.max(0, (t - it.from) / (it.to - it.from))).toFixed(3) + ')';
      q('.smp-count').textContent = (i + 1) + ' / ' + items.length;
      el.classList.toggle('is-turn', turn);
      el.classList.toggle('is-playing', !a.paused);
      btn.setAttribute('aria-label', a.paused ? L.play : L.pause);
    }
    function load(k, play) {
      i = k; want = play; q('.smp-fail').textContent = '';
      var it = items[i]; if (!it) return;
      skipTo = it.from;
      if (a.getAttribute('data-url') !== it.url) { a.setAttribute('data-url', it.url); a.src = it.url; a.load(); }
      else land();
      if (o.onShow) o.onShow(i);
      paint();
    }
    function land() {
      if (skipTo === null || a.readyState < 1) return;
      a.currentTime = skipTo; skipTo = null;
      if (want) start();
    }
    function start() { var p = a.play(); if (p && p.catch) p.catch(function () { paint(); }); }
    function next() {
      if (i + 1 < items.length) load(i + 1, true);
      else { a.pause(); want = false; paint(); if (o.onEnd) o.onEnd(); }
    }
    function tick() {
      if (dead) return;
      var it = items[i];
      if (it && skipTo === null && !a.paused && a.currentTime >= it.to) next();
      paint();
      if (!a.paused) raf = requestAnimationFrame(tick);
    }
    a.addEventListener('loadedmetadata', land);
    a.addEventListener('play', function () { fails = 0; cancelAnimationFrame(raf); raf = requestAnimationFrame(tick); });
    a.addEventListener('timeupdate', function () { var it = items[i]; if (document.hidden && it && skipTo === null && a.currentTime >= it.to) next(); });
    a.addEventListener('pause', paint);
    a.addEventListener('error', function () { if (dead || !a.getAttribute('src')) return; q('.smp-fail').textContent = L.failed; if (want && ++fails < 3 && i + 1 < items.length) setTimeout(function () { if (!dead) load(i + 1, true); }, 900); });
    btn.addEventListener('click', function () { api.toggle(); });
    var api = {
      toggle: function () { if (a.paused) api.play(); else api.pause(); },
      play: function () { want = true; var it = items[i]; if (!it) return; if (skipTo === null && a.currentTime >= it.to - 0.1) load(i, true); else if (skipTo === null) start(); else load(i, true); },
      pause: function () { want = false; a.pause(); },
      go: function (k, play) { load(Math.max(0, Math.min(items.length - 1, k)), play !== false); },
      state: function () { return { i: i, t: a.currentTime, playing: !a.paused, n: items.length, cue: q('.smp-cue').textContent, answer: q('.smp-answer').textContent }; },
      destroy: function () { dead = true; cancelAnimationFrame(raf); a.pause(); a.removeAttribute('src'); a.load(); el.innerHTML = ''; if (SB._clips === api) SB._clips = null; }
    };
    if (items.length) load(0, false);
    SB._clips = api;
    return api;
  };

  /* ---- minutes by voice, on the device only ---- */
  var WORDS = { en: 'one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(' '),
    es: 'uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve'.split(' ') };
  var TENS = { twenty: 20, thirty: 30, forty: 40, fifty: 50, sixty: 60, seventy: 70, eighty: 80, ninety: 90, veinte: 20, treinta: 30, cuarenta: 40, cincuenta: 50, sesenta: 60, setenta: 70, ochenta: 80, noventa: 90 };
  function number(text) {
    var s = String(text || '').toLowerCase(), m = s.match(/\d+/), sum = 0;
    if (/half an hour|media hora/.test(s)) return 30;
    if (/an hour|una hora/.test(s) && !m) return 60;
    if (m) return +m[0];
    s.replace(/veinti(\S+)/g, 'veinte y $1').split(/[^a-záéíóúñ]+/).forEach(function (w) {
      if (w === 'un' || w === 'una') w = 'uno';
      if (w === 'dós') w = 'dos'; if (w === 'trés') w = 'tres'; if (w === 'séis') w = 'seis';
      if (TENS[w]) sum += TENS[w];
      else ['en', 'es'].forEach(function (l) { var k = WORDS[l].indexOf(w); if (k >= 0) sum += k + 1; });
    });
    return sum;
  }
  SB.minutes = {
    number: number,
    can: function (lang) {
      var R = window.SpeechRecognition;
      if (!R || !R.available || !('processLocally' in R.prototype)) return Promise.resolve(false);
      try { return R.available({ langs: [lang === 'es' ? 'es-ES' : 'en-US'], processLocally: true }).then(function (s) { return s === 'available'; }, function () { return false; }); }
      catch (e) { return Promise.resolve(false); }
    },
    listen: function (lang) {
      return new Promise(function (done) {
        var r = new window.SpeechRecognition(), got = 0;
        r.lang = lang === 'es' ? 'es-ES' : 'en-US'; r.processLocally = true; r.maxAlternatives = 3;
        r.onresult = function (e) { for (var k = 0; k < e.results[0].length && !got; k++) got = number(e.results[0][k].transcript); };
        r.onend = function () { done(got); }; r.onerror = function () { done(0); };
        try { r.start(); } catch (e) { done(0); }
      });
    }
  };

  /* ---- a voice message for a gift: recorded on a click, stopped at the limit, nothing sent from here ---- */
  var job = null;
  SB.rec = {
    can: function () { return !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder); },
    start: function (o) {
      if (job || !SB.rec.can()) { if (o.onFail) o.onFail('unsupported'); return; }
      var type = ['audio/mp4', 'audio/webm;codecs=opus', 'audio/webm', 'audio/ogg'].filter(function (t) { return MediaRecorder.isTypeSupported(t); })[0] || '';
      job = { cancelled: false };
      var me = job;
      navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }).then(function (stream) {
        function off() { stream.getTracks().forEach(function (t) { t.stop(); }); clearInterval(me.timer); if (job === me) job = null; }
        if (me.cancelled) return off();
        var parts = [], t0 = Date.now(), r = new MediaRecorder(stream, Object.assign({ audioBitsPerSecond: 48000 }, type ? { mimeType: type } : {}));
        me.r = r;
        r.ondataavailable = function (e) { if (e.data && e.data.size) parts.push(e.data); };
        r.onstop = function () {
          var secs = Math.min(o.max || 60, (Date.now() - t0) / 1000); off();
          if (me.cancelled) return;
          var blob = new Blob(parts, { type: r.mimeType || type || 'audio/webm' }), fr = new FileReader();
          fr.onload = function () { o.onDone(String(fr.result).split(',')[1] || '', blob.type.split(';')[0], secs, URL.createObjectURL(blob)); };
          fr.readAsDataURL(blob);
        };
        r.start();
        o.onTick(0);
        me.timer = setInterval(function () { var s = (Date.now() - t0) / 1000; o.onTick(s); if (s >= (o.max || 60)) SB.rec.stop(); }, 250);
      }).catch(function (e) { if (job === me) job = null; if (o.onFail) o.onFail(e && e.name === 'NotAllowedError' ? 'denied' : 'failed'); });
    },
    stop: function () { if (job && job.r && job.r.state !== 'inactive') job.r.stop(); else if (job) job.cancelled = true; },
    cancel: function () { if (job) { job.cancelled = true; if (job.r && job.r.state !== 'inactive') job.r.stop(); else job = null; } },
    on: function () { return !!job; }
  };
  SB.voice = function (b64, type) {
    var s = atob(b64), n = new Uint8Array(s.length);
    for (var i = 0; i < s.length; i++) n[i] = s.charCodeAt(i);
    return URL.createObjectURL(new Blob([n], { type: type || 'audio/mp4' }));
  };

  /* ---- the mile log as a picture (1080 x 1080): only what is passed in is on it ---- */
  SB.mileCard = function (cv, d) {
    cv.width = cv.height = 1080;
    var g = cv.getContext('2d'), ink = '#2D2926';
    g.fillStyle = '#F1E1C6'; g.fillRect(0, 0, 1080, 1080);
    g.strokeStyle = '#D9A441'; g.lineWidth = 5; [560, 590, 620].forEach(function (y) { g.beginPath(); g.moveTo(0, y); g.lineTo(1080, y); g.stroke(); });
    g.fillStyle = '#D9A441'; g.beginPath(); g.arc(800, 650, 135, 0, 7); g.fill();
    function hill(p, c) { g.fillStyle = c; g.beginPath(); g.moveTo(0, 1080); p.forEach(function (q) { g.lineTo(q[0], q[1]); }); g.lineTo(1080, 1080); g.fill(); }
    hill([[0, 760], [150, 640], [270, 730], [430, 610], [600, 760], [760, 690], [930, 780], [1080, 680]], '#345C55');
    hill([[0, 830], [220, 760], [420, 820], [640, 770], [860, 830], [1080, 770]], '#B94B3D');
    g.fillStyle = ink; g.beginPath(); g.moveTo(520, 795); g.lineTo(560, 795); g.lineTo(840, 1080); g.lineTo(240, 1080); g.fill();
    g.strokeStyle = '#F1E1C6'; [[812, 6, 18], [850, 9, 30], [905, 13, 46], [985, 18, 70]].forEach(function (q) { g.lineWidth = q[1]; g.beginPath(); g.moveTo(540, q[0]); g.lineTo(540, q[0] + q[2]); g.stroke(); });
    function text(t, y, size, font, colour, max) {
      do { g.font = size + 'px ' + font; size -= 4; } while (g.measureText(t).width > (max || 940) && size > 22);
      g.fillStyle = colour || ink; g.fillText(t, 70, y);
    }
    var slab = '"Alfa Slab One", Rockwell, Georgia, serif', body = '"Libre Franklin", "Segoe UI", sans-serif';
    text(d.title, 225, 150, slab, '#A8402F');
    text(d.sub, 305, 52, body);
    if (d.distance) text(d.distance, 385, 42, body, '#5A4E44');
    if (d.name) text(d.name, 100, 38, '"Courier Prime", "Courier New", monospace', '#345C55');
    g.fillStyle = '#FFF8EB'; g.fillRect(60, 440, 420, 66); g.strokeStyle = ink; g.lineWidth = 4; g.strokeRect(60, 440, 420, 66);
    g.fillStyle = ink; g.font = '700 32px "Courier Prime", "Courier New", monospace'; g.fillText(d.foot || 'spokenmiles.com', 84, 484);
    return cv;
  };
  SB.shareCanvas = function (cv, name, text) {
    return new Promise(function (done) {
      cv.toBlob(function (b) {
        var f = new File([b], name, { type: 'image/png' });
        if (navigator.canShare && navigator.canShare({ files: [f] }) && matchMedia('(pointer: coarse)').matches) {
          navigator.share({ files: [f], text: text }).then(function () { done('shared'); }, function () { done(''); });
          return;
        }
        var a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = name; document.body.appendChild(a); a.click(); a.remove();
        setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000); done('saved');
      }, 'image/png');
    });
  };

  /* ---- which buttons of this car reach the page? (parked, with the public sample) ---- */
  SB.keyTest = function (o) {
    var a = new Audio(o.src), ms = navigator.mediaSession, dead = false;
    a.loop = true;
    function press(n) { if (!dead && o.onPress) o.onPress(n); }
    var H = { play: function () { press('play'); a.play(); }, pause: function () { press('pause'); a.pause(); }, nexttrack: function () { press('next'); }, previoustrack: function () { press('previous'); } };
    if (ms) {
      try { ms.metadata = new MediaMetadata({ title: o.title || 'Button test', artist: 'Spoken Miles', artwork: [{ src: '_/theme/icon-512.png', sizes: '512x512', type: 'image/png' }] }); } catch (e) {}
      Object.keys(H).forEach(function (k) { try { ms.setActionHandler(k, H[k]); } catch (e) {} });
    }
    var p = a.play(); if (p && p.catch) p.catch(function () { press('failed'); });
    var api = { press: function (n) { if (H[n]) H[n](); }, playing: function () { return !a.paused; },
      destroy: function () { dead = true; a.pause(); a.removeAttribute('src'); if (ms) Object.keys(H).forEach(function (k) { try { ms.setActionHandler(k, null); } catch (e) {} }); if (SB._keys === api) SB._keys = null; } };
    SB._keys = api;
    return api;
  };
})();
