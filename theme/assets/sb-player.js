/* Spoken Miles lesson player: one <audio>, big controls, a scrubber with the lesson's chapter marks, lock-screen and car
   controls (Media Session), a full-screen car mode, and progress reports for the server.
   Wrapped by client_code/Components/Player. Python passes plain values and callbacks:
     SB.player(el, {src, start, title, album, marks: [firstPhrase, pep1, pep2, outro], labels: {...},
                    trip (minutes, 0 = whole lesson), think (extra seconds after each prompt), cues ("3 base-36 digits
                    per cue, deciseconds"), onTick(position, listenedSeconds, done), onEnd(), onError(wantedToPlay),
                    onNext(), onState(playing), onStop(nextPart)})
   returns {play, pause, toggle, seek, skip, car(on), speed(x), trip(min), think(sec), swap(src, at, play), state(),
            destroy}.
   New Dawn options: line (the lesson's timeline: 10 base-36 characters per phrase, tools/make_timelines.py), pass
                    (passenger mode), wheel ("phrase" / "ten" / "lesson": what the car's next and previous buttons do),
                    rate, lang ("en" / "es" voice clips), onMark(second, "saved" / "again"), onRate(x).
   With a timeline: a trip is any number of minutes and stops between two phrases (or at the pep talk when one is near);
   thinking time (-2 to +6 s) is made INSIDE the recorded silence, by going back or forward in it, so the audio never
   stops and it works with the screen locked; again / next move by phrase; passenger mode says who answers.
   Without one (a lesson saved on the phone before this version): a trip stops at the pep talk that fits, and thinking
   time holds the audio after each cue while a ring fills, screen on only. Both ways keep the place when a trip ends.
   Voice clips are played with Web Audio, never through a second <audio>, so the phone keeps showing the lesson. */
(function () {
  var SB = window.SB = window.SB || {};
  var TICK = 20;                  // seconds of listening between saves
  var ICON = {
    play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13a1 1 0 0 0 1.5.86l10.4-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5z" fill="currentColor"/></svg>',
    pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6.5" y="5" width="4" height="14" rx="1.2" fill="currentColor"/><rect x="13.5" y="5" width="4" height="14" rx="1.2" fill="currentColor"/></svg>',
    back: '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7"/><path d="M3 4v5h5"/></svg>',
    fwd: '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-3-6.7"/><path d="M21 4v5h-5"/></svg>',
    star: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.2l2.7 5.6 6.1.8-4.5 4.2 1.1 6.1-5.4-3-5.4 3 1.1-6.1L3.2 9.6l6.1-.8z" fill="currentColor"/></svg>',
    ring: '<svg class="pl-ring" viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="47" pathLength="100"/></svg>'
  };
  function fmt(s) {
    s = Math.max(0, Math.round(s || 0));
    return Math.floor(s / 60) + ':' + ('0' + (s % 60)).slice(-2);
  }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function decodeCues(s) {
    var out = [];
    s = String(s || '');
    for (var i = 0; i + 3 <= s.length; i += 3) {
      var v = parseInt(s.substr(i, 3), 36);
      if (!isNaN(v)) out.push(v / 10);
    }
    return out;
  }
  SB.decodeCues = decodeCues;

  /* ---- the timeline: where each phrase, its silence and its answer are ---- */
  function decodeLine(s) {
    var out = [];
    s = String(s || '');
    for (var i = 0; i + 10 <= s.length; i += 10) {
      var t = parseInt(s.substr(i, 3), 36) / 10, p = parseInt(s.substr(i + 3, 2), 36) / 10, a = parseInt(s.substr(i + 5, 2), 36) / 10;
      var num = parseInt(s.substr(i + 7, 3), 36), nw = num >= 6000;
      if (isNaN(t + p + a + num)) return [];
      var gs = nw ? t + p + 0.6 + a : t + p, ge = gs + (nw ? a + 1.5 : 3 + a);     // the silence you speak in
      out.push({ i: out.length, t: t, num: num % 6000, nw: nw, gs: gs, ge: ge, end: ge + a });
    }
    return out;
  }
  SB.decodeLine = decodeLine;

  /* ---- short voice clips: "Driver.", "Saved.", the end of a trip ---- */
  var VOICE = 'sm-voice-v1', actx = null, clips = {};
  function voiceCtx() {
    var A = window.AudioContext || window.webkitAudioContext;
    if (!actx && A) { try { actx = new A(); } catch (e) {} }
    if (actx && actx.state === 'suspended') actx.resume().catch(function () {});
    return actx;
  }
  function clip(name, lang) {
    var k = name + '-' + (lang === 'es' ? 'es' : 'en');
    if (clips[k]) return clips[k];
    var url = '_/theme/sm-cue-' + k + '.mp3';
    var got = typeof caches === 'undefined' ? fetch(url) : caches.open(VOICE).then(function (c) {
      return c.match(url).then(function (hit) { return hit || fetch(url).then(function (r) { if (r.ok) c.put(url, r.clone()); return r; }); });
    });
    clips[k] = got.then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
      .then(function (b) { return new Promise(function (ok, no) { var c = voiceCtx(); if (!c) no(new Error('no audio')); else c.decodeAudioData(b, ok, no); }); })
      .catch(function (e) { delete clips[k]; throw e; });
    return clips[k];
  }
  /* plays a clip; resolves when it is over (at once when it can't be played: the lesson never waits for a clip) */
  SB.say = function (name, lang) {
    if (!voiceCtx()) return Promise.resolve(false);
    return clip(name, lang).then(function (buf) {
      return new Promise(function (done) {
        var n = actx.createBufferSource();
        n.buffer = buf; n.connect(actx.destination); n.onended = function () { done(true); }; n.start();
        SB.say.last = { name: name, node: n, at: Date.now() };
        setTimeout(function () { done(true); }, buf.duration * 1000 + 600);
      });
    }).catch(function () { return false; });
  };

  SB.player = function (el, o) {
    o = o || {};
    var L = Object.assign({
      play: 'Play', pause: 'Pause', back: 'Back 10 seconds', fwd: 'Forward 10 seconds', position: 'Position in the lesson',
      intro: 'Intro', part: 'Part {n} of 3', pep: 'Pep talk', outro: 'Wrap-up', car: 'Car mode', exit: 'Exit car mode',
      speed: 'Speed', carHint: 'Tap anywhere big to play or pause. Eyes on the road.', turn: 'Your turn: say it out loud',
      partNext: 'Part {n} next', again: 'Again', nextPhrase: 'Next', save: 'Save this phrase', saved: 'Saved for later',
      repeat: 'Say it after the voice', driver: 'Driver answers', passenger: 'Passenger answers', both: 'Say it together',
      stopped: 'Trip done'
    }, o.labels || {});
    var marks = (o.marks && o.marks.length === 4) ? o.marks : [75, 900, 1800, 2670];
    var line = decodeLine(o.line), has = line.length > 0;
    var dur = +o.seconds || 2700, listened = 0, sinceTick = 0, lastT = null, playing = false, dead = false, rate = +o.rate || 1, ended = false;
    var startAt = +o.start || 0, firstLoad = true, autoPlay = false, wantPlay = false, lastPos = startAt;
    var tripMin = +o.trip || 0, stopAt = null;
    var cues = decodeCues(o.cues), thinkSec = +o.think || 0, holding = false, holdTimer = null, checkT = null, seekAt = 0, poll = null;
    var wake = null, wheel = o.wheel || 'phrase', lang = o.lang === 'es' ? 'es' : 'en';
    var pass = !!o.pass, who = [], gap = null, gapLeft = 0, saidFor = -1, introDone = false, tripStart = 0, flashT = null, posAt = 0;
    var audio = new Audio();
    audio.preload = 'metadata';
    audio.src = o.src || '';
    audio.defaultPlaybackRate = audio.playbackRate = rate;
    (function () { var k = 0; line.forEach(function (p) { who.push(p.nw ? 'both' : (k++ % 2 ? 'passenger' : 'driver')); }); })();

    el.innerHTML =
      '<div class="pl">' +
      '  <div class="pl-main">' +
      '    <button type="button" class="pl-skip" data-act="back" aria-label="' + esc(L.back) + '">' + ICON.back + '<span>10</span></button>' +
      '    <span class="pl-playwrap">' + ICON.ring + '<button type="button" class="pl-play" data-act="toggle" aria-label="' + esc(L.play) + '">' + ICON.play + ICON.pause + '</button></span>' +
      '    <button type="button" class="pl-skip" data-act="fwd" aria-label="' + esc(L.fwd) + '">' + ICON.fwd + '<span>10</span></button>' +
      '  </div>' +
      '  <div class="pl-bar">' +
      '    <div class="pl-track" aria-hidden="true"><i class="pl-fill"></i><i class="pl-stop" hidden></i>' +
      marks.map(function (m, i) { return '<b class="pl-mark pl-mark-' + i + '" style="left:' + (m / dur * 100).toFixed(2) + '%"></b>'; }).join('') +
      '    </div>' +
      '    <input type="range" class="pl-range" min="0" max="' + dur + '" step="1" value="0" aria-label="' + esc(L.position) + '">' +
      '  </div>' +
      '  <div class="pl-times"><span class="pl-now">0:00</span><span class="pl-chapter"></span><span class="pl-left">-45:00</span></div>' +
      (has ? '  <div class="pl-phrase"><button type="button" class="pl-chip" data-act="again">' + ICON.back + esc(L.again) + '</button>' +
        '<button type="button" class="pl-chip pl-save" data-act="mark">' + ICON.star + '<span class="pl-save-t">' + esc(L.save) + '</span></button>' +
        '<button type="button" class="pl-chip" data-act="next">' + esc(L.nextPhrase) + ICON.fwd + '</button></div>' : '') +
      '  <div class="pl-extra">' +
      '    <button type="button" class="pl-chip" data-act="speed" aria-label="' + esc(L.speed) + '">' + label(rate) + '</button>' +
      '    <button type="button" class="pl-chip pl-car-btn" data-act="car">' + esc(L.car) + '</button>' +
      '  </div>' +
      '</div>';
    var root = el.querySelector('.pl'), playBtn = el.querySelector('.pl-play'), range = el.querySelector('.pl-range');
    var fill = el.querySelector('.pl-fill'), nowEl = el.querySelector('.pl-now'), leftEl = el.querySelector('.pl-left');
    var chapEl = el.querySelector('.pl-chapter'), speedBtn = el.querySelector('[data-act="speed"]'), stopEl = el.querySelector('.pl-stop');

    var car = document.createElement('div');
    car.className = 'pl-carmode';
    car.setAttribute('role', 'dialog');
    car.setAttribute('aria-modal', 'true');
    car.setAttribute('aria-label', L.car);
    car.innerHTML =
      '<div class="pl-car-top"><div><div class="pl-car-album">' + esc(o.album || '') + '</div><div class="pl-car-title">' + esc(o.title || '') + '</div></div>' +
      '<button type="button" class="pl-car-exit" data-act="exit">' + esc(L.exit) + '</button></div>' +
      '<span class="pl-car-playwrap">' + ICON.ring + '<button type="button" class="pl-car-play" data-act="toggle" aria-label="' + esc(L.play) + '">' + ICON.play + ICON.pause + '</button></span>' +
      '<div class="pl-car-time" aria-live="off"><span class="pl-car-chap"></span><span class="pl-car-now">0:00</span></div>' +
      (has ?
        '<div class="pl-car-keys"><button type="button" class="pl-car-key" data-act="again">' + ICON.back + '<span>' + esc(L.again) + '</span></button>' +
        '<button type="button" class="pl-car-key" data-act="next">' + ICON.fwd + '<span>' + esc(L.nextPhrase) + '</span></button>' +
        '<button type="button" class="pl-car-key pl-car-save" data-act="mark">' + ICON.star + '<span class="pl-save-t">' + esc(L.save) + '</span></button></div>' :
        '<div class="pl-car-keys"><button type="button" class="pl-car-key pl-car-skip" data-act="back" aria-label="' + esc(L.back) + '">' + ICON.back + '<span>10</span></button>' +
        '<button type="button" class="pl-car-key pl-car-skip" data-act="fwd" aria-label="' + esc(L.fwd) + '">' + ICON.fwd + '<span>10</span></button></div>') +
      '<p class="pl-car-hint">' + esc(L.carHint) + '</p>';
    car.hidden = true;
    document.body.appendChild(car);

    function pos() { var t = audio.currentTime || 0; return t > 0 ? t : lastPos; }
    function label(x) { return (x === 1 ? '1' : String(x)) + '×'; }
    function phraseAt(t) {                 // the phrase being practised at t (null before the first one)
      var lo = 0, hi = line.length;
      while (lo < hi) { var m = (lo + hi) >> 1; if (line[m].t <= t + 0.05) lo = m + 1; else hi = m; }
      return lo ? line[lo - 1] : null;
    }
    function chapter(t) {
      if (holding) return holdTimer ? L.turn : L.intro;
      if (has) {
        var p = phraseAt(t);
        if (p && t < p.end + 1.2) {
          if (pass) return L[who[p.i]];
          if (t >= p.gs && t < p.ge) return p.nw ? L.repeat : L.turn;
        }
      }
      if (t < marks[0]) return L.intro;
      if (t >= marks[3]) return L.outro;
      if ((t >= marks[1] && t < marks[1] + 12) || (t >= marks[2] && t < marks[2] + 12)) return L.pep;
      return L.part.replace('{n}', t < marks[1] ? 1 : (t < marks[2] ? 2 : 3));
    }
    function draw() {
      var t = audio.currentTime || 0;
      if (t > 0) lastPos = t;
      var d = isFinite(audio.duration) && audio.duration > 0 ? audio.duration : dur;
      if (document.activeElement !== range) range.value = Math.round(t);
      range.max = Math.round(d);
      range.setAttribute('aria-valuetext', fmt(t) + ' / ' + fmt(d));
      fill.style.transform = 'scaleX(' + Math.min(1, t / d).toFixed(4) + ')';
      stopEl.hidden = stopAt === null;
      if (stopAt !== null) stopEl.style.left = (stopAt / d * 100).toFixed(2) + '%';
      nowEl.textContent = fmt(t);
      leftEl.textContent = stopAt !== null ? '-' + fmt(realTime(t, stopAt)) : '-' + fmt(d - t);
      var ch = chapter(t);
      chapEl.textContent = ch;
      car.querySelector('.pl-car-now').textContent = stopAt !== null ? '-' + fmt(realTime(t, stopAt)) : fmt(t) + ' / ' + fmt(d);
      car.querySelector('.pl-car-chap').textContent = ch;
    }
    function setMeta(prefix) {
      if (!('mediaSession' in navigator)) return;
      try {
        navigator.mediaSession.metadata = new MediaMetadata({
          title: (prefix ? prefix + ' · ' : '') + (o.title || 'Spoken Miles'), artist: 'Spoken Miles', album: o.album || '',
          artwork: [{ src: '_/theme/icon-512.png', sizes: '512x512', type: 'image/png' }]
        });
      } catch (e) {}
    }
    function setPlaying(p) {
      playing = p;
      root.classList.toggle('is-playing', p);
      car.classList.toggle('is-playing', p);
      [playBtn, car.querySelector('.pl-car-play')].forEach(function (b) { b.setAttribute('aria-label', p ? L.pause : L.play); });
      if ('mediaSession' in navigator) navigator.mediaSession.playbackState = p ? 'playing' : 'paused';
      if (p && !poll) poll = setInterval(checkCue, 100);
      if (!p && poll) { clearInterval(poll); poll = null; }
      placeState(true);
      if (o.onState) o.onState(p);
    }
    function report(done) {
      var heard = Math.round(listened);
      listened = 0;
      sinceTick = 0;
      if (o.onTick) o.onTick(Math.round(pos()), heard, !!done);
    }
    function resume() { var p = audio.play(); if (p && p.catch) p.catch(function () {}); }

    /* ---- lock screen and car display: how far the lesson is ---- */
    function placeState(now) {
      if (!('mediaSession' in navigator) || !navigator.mediaSession.setPositionState || (!now && Date.now() - posAt < 5000)) return;
      posAt = Date.now();
      var d = isFinite(audio.duration) && audio.duration > 0 ? audio.duration : dur;
      try { navigator.mediaSession.setPositionState({ duration: d, playbackRate: rate, position: Math.min(d, Math.max(0, audio.currentTime || 0)) }); } catch (e) {}
    }

    /* ---- trip length ---- */
    function extraIn(p) {                  // real seconds thinking time adds to (or takes from) one phrase
      if (!has) return thinkSec;
      if (p.nw) return 0;
      return thinkSec < 0 ? Math.max(thinkSec / rate, -(p.ge - p.gs - 1.2) / rate) : thinkSec;
    }
    function realTime(a, b) {              // how long a stretch of the lesson takes on this trip's settings
      var s = (b - a) / rate;
      if (has && thinkSec) line.forEach(function (p) { if (p.gs > a && p.gs < b) s += extraIn(p); });
      else if (!has && thinkSec) cues.forEach(function (c) { if (c > a && c < b) s += thinkSec; });
      return Math.max(0, s);
    }
    function lessonEnd() { return isFinite(audio.duration) && audio.duration > 0 ? audio.duration : dur; }
    function planStop() {
      stopAt = null;
      if (tripMin > 0) {
        var start = audio.currentTime || 0, want = tripMin * 60, k;
        if (!has) {
          var target = start + want - 120;
          for (k = 1; k <= 2; k++) if (marks[k] > target && marks[k] > start + 30) { stopAt = marks[k]; break; }
        } else if (realTime(start, lessonEnd()) > want + 60) {
          for (k = 1; k <= 2; k++) {       // a pep talk close to the end of the trip is the best place to stop
            var m = realTime(start, marks[k]);
            if (marks[k] > start + 30 && m > want - 150 && m < want + 75) { stopAt = marks[k]; break; }
          }
          if (stopAt === null) {           // otherwise between two phrases, and not right after one heard for the first time
            var best = null, good = null;
            line.forEach(function (p) {
              if (p.end < start + 20) return;
              var r = realTime(start, p.end);
              if (r > want) return;
              best = p;
              if (!p.nw && r > want - 75) good = p;
            });
            var last = good || best;
            if (last) stopAt = last.end + 0.9;
          }
        }
      }
      draw();
    }
    function doStop() {
      var at = stopAt, pep = 0, k;
      for (k = 1; k <= 2; k++) if (Math.abs(at - marks[k]) < 1) pep = k + 1;
      stopAt = null;
      gap = null;
      audio.pause();                    // the pause event (async) reports the position, set just below
      if (!pep && has) { var n = nextAfter(at - 0.5); if (n) at = Math.max(at, n.t - 0.4); }
      audio.currentTime = at;
      lastT = at;
      lastPos = at;
      setMeta(pep ? L.partNext.replace('{n}', pep) : L.stopped);
      draw();
      SB.say('stop', lang);
      if (o.onStop) o.onStop(pep);
    }

    /* ---- by phrase ---- */
    function nextAfter(t) { for (var i = 0; i < line.length; i++) if (line[i].t > t) return line[i]; return null; }
    function current(lag) {                // the phrase someone means when they press: the last one, for a moment after it ended
      var t = audio.currentTime || 0, p = phraseAt(t);
      return p && t - p.t < lag && p.i > 0 ? line[p.i - 1] : p;
    }
    function toPhrase(p) { if (p) api.seek(Math.max(0, p.t - 0.3)); }
    function mark(kind) {
      var p = current(1.5) || line[0];
      if (!p || !has) return;
      if (o.onMark) o.onMark(p.t + 0.1, kind);
      if (kind !== 'saved') return p;
      if (playing) SB.say('marked', lang);
      [root, car].forEach(function (x) {
        x.classList.add('is-saved');
        x.querySelector('.pl-save-t').textContent = L.saved;
      });
      clearTimeout(flashT);
      flashT = setTimeout(function () {
        [root, car].forEach(function (x) { x.classList.remove('is-saved'); x.querySelector('.pl-save-t').textContent = L.save; });
      }, 2200);
      return p;
    }

    /* ---- thinking time inside the recorded silence (needs the timeline) ---- */
    function stretch(t) {
      var p = phraseAt(t);
      if (!p || t < p.gs || t >= p.ge) {
        if (gap) { gap = null; setThinking(false); }
        return;
      }
      if (gap !== p) {
        gap = p;
        gapLeft = p.nw ? 0 : thinkSec;
        setThinking(true, (p.ge - t) / rate + (p.nw ? 0 : extraIn(p)));
        if (gapLeft < 0) {
          var cut = Math.min(-gapLeft, p.ge - t - 1.2);       // always leaves time to say it
          gapLeft = 0;
          if (cut > 0.3) move(t + cut);
        }
      } else if (gapLeft > 0 && t >= p.ge - 0.95) {
        var back = Math.min(gapLeft * rate, t - p.gs - 0.05);
        gapLeft -= back / rate;
        if (gapLeft < 0.2) gapLeft = 0;
        move(t - back);
      }
    }
    function move(t) { audio.currentTime = t; lastT = t; noteSeek(); }

    /* ---- passenger mode: who answers the phrase that comes next ---- */
    function callName(t) {
      var p = nextAfter(t);
      if (!p || saidFor === p.i || p.t - t > 1.15 * rate || p.t - t < 0.35) return;
      saidFor = p.i;
      SB.say(who[p.i], lang);
    }

    /* ---- thinking time: hold after each prompt ---- */
    function setThinking(on, secs) {
      [root, car].forEach(function (x) {
        x.style.setProperty('--think', (secs || thinkSec).toFixed(1) + 's');
        x.classList.toggle('is-thinking', on);
      });
    }
    function clearHold() {
      if (holdTimer) { clearTimeout(holdTimer); holdTimer = null; }
      if (holding) { holding = false; setThinking(false); }
    }
    function hold() {
      holding = true;
      audio.pause();                    // the pause handler ignores it: to the listener this is still playing
      setThinking(true);
      draw();
      var secs = thinkSec;
      holdTimer = setTimeout(function () {
        holdTimer = null;
        if (!holding || dead) return;
        holding = false;
        setThinking(false);
        listened += secs; sinceTick += secs;   // thinking out loud is practice time too
        checkT = audio.currentTime;
        var p = audio.play();
        if (p && p.catch) p.catch(function () { setPlaying(false); report(false); });
        draw();
      }, secs * 1000);
    }
    function checkCue() {
      var t = audio.currentTime || 0, prev = checkT;
      checkT = t;
      // Screen locked / app in the background: phones won't restart audio from a timer, so no extra hold there
      // (the recorded thinking gap still plays). Holds come back as soon as the screen is on.
      if (has) {
        if (playing && !holding && !audio.paused && !audio.seeking) { stretch(t); if (pass) callName(t); }
        return;
      }
      if (!playing || holding || thinkSec <= 0 || !cues.length || audio.paused || audio.seeking || document.hidden) return;
      if (prev === null || t <= prev || t - prev > 1.5 || Date.now() - seekAt < 700) return;
      var lo = 0, hi = cues.length;       // first cue after prev
      while (lo < hi) { var mid = (lo + hi) >> 1; if (cues[mid] <= prev) lo = mid + 1; else hi = mid; }
      if (lo < cues.length && cues[lo] <= t) hold();
    }
    function noteSeek() { seekAt = Date.now(); checkT = audio.currentTime || 0; }

    function onTime() {
      var t = audio.currentTime;
      if (lastT !== null && playing && !holding) {
        var dt = t - lastT;
        if (dt > 0 && dt < 2.5) { listened += dt / rate; sinceTick += dt / rate; }
      }
      lastT = t;
      if (stopAt !== null && playing && !holding && t >= stopAt) { doStop(); return; }
      checkCue();
      placeState(false);
      if (sinceTick >= TICK) report(false);
      draw();
    }
    audio.addEventListener('timeupdate', onTime);
    audio.addEventListener('loadedmetadata', function () {
      var s = startAt, d = audio.duration || dur;
      if (s > (firstLoad ? 5 : 1) && s < d - (firstLoad ? 30 : 2)) audio.currentTime = s;
      firstLoad = false;
      lastT = audio.currentTime;
      noteSeek();
      draw();
      if (autoPlay) { autoPlay = false; resume(); }
    });
    audio.addEventListener('play', function () { ended = false; setPlaying(true); });
    audio.addEventListener('playing', function () { wantPlay = false; });
    audio.addEventListener('pause', function () { if (holding) return; setPlaying(false); if (!ended && !dead) report(false); });
    audio.addEventListener('seeking', noteSeek);
    audio.addEventListener('ended', function () { clearHold(); ended = true; setPlaying(false); report(true);
      if (o.onEnd) o.onEnd(tripMin > 0 && tripStart ? Math.max(0, tripMin - (Date.now() - tripStart) / 60000) : 0); });
    audio.addEventListener('error', function () {
      if (dead || !audio.src) return;
      var want = playing || wantPlay;
      wantPlay = false;
      clearHold();
      if (playing) setPlaying(false);
      if (o.onError) o.onError(want);
    });

    function act(name) {
      if (name === 'toggle') api.toggle();
      else if (name === 'back') api.skip(-10);
      else if (name === 'fwd') api.skip(10);
      else if (name === 'again') api.again();
      else if (name === 'next') api.next();
      else if (name === 'mark') mark('saved');
      else if (name === 'car') api.car(true);
      else if (name === 'exit') api.car(false);
      else if (name === 'speed') api.speed(rate < 0.95 ? 1 : (rate < 1.05 ? 1.15 : 0.85), true);
    }
    function onClick(e) {
      var b = e.target.closest('[data-act]');
      if (b) { e.preventDefault(); act(b.getAttribute('data-act')); }
    }
    root.addEventListener('click', onClick);
    car.addEventListener('click', onClick);
    range.addEventListener('input', function () { api.seek(+range.value); });
    function onKey(e) { if (e.key === 'Escape' && !car.hidden) api.car(false); }
    document.addEventListener('keydown', onKey);
    function keepScreenOn() {
      // car mode keeps the screen awake, so thinking time and the big buttons work without unlocking the phone
      if (car.hidden || wake || !navigator.wakeLock || document.visibilityState !== 'visible') return;
      navigator.wakeLock.request('screen').then(function (w) {
        wake = w;
        w.addEventListener('release', function () { wake = null; });
      }).catch(function () {});
    }
    document.addEventListener('visibilitychange', keepScreenOn);

    /* The car's (or headphones') next and previous buttons reach a web page as nexttrack / previoustrack. While seek
       buttons are offered too, an iPhone shows those INSTEAD of next and previous, so they are only set for "ten". */
    function wheelButtons() {
      if (!('mediaSession' in navigator)) return;
      var w = has || wheel !== 'phrase' ? wheel : 'ten', ms = navigator.mediaSession;
      var next = w === 'phrase' ? function () { api.next(); } : (w === 'ten' ? function () { api.skip(10); } : (o.onNext ? function () { o.onNext(); } : null));
      var prev = w === 'phrase' ? function () { api.again(); } : (w === 'ten' ? function () { api.skip(-10); } : function () { api.seek(0); });
      [['nexttrack', next], ['previoustrack', prev], ['seekforward', w === 'ten' ? function () { api.skip(10); } : null],
       ['seekbackward', w === 'ten' ? function () { api.skip(-10); } : null]].forEach(function (h) {
        try { ms.setActionHandler(h[0], h[1]); } catch (e) {}
      });
    }
    if ('mediaSession' in navigator) {
      try {
        setMeta('');
        var ms = navigator.mediaSession;
        ms.setActionHandler('play', function () { api.play(); });
        ms.setActionHandler('pause', function () { api.pause(); });
        ms.setActionHandler('seekto', function (e) { if (e.seekTime != null) api.seek(e.seekTime); });
        wheelButtons();
      } catch (e) {}
    }
    draw();

    var api = {
      play: function () {
        if (holding) { clearHold(); resume(); return; }
        wantPlay = true;
        setMeta('');
        voiceCtx();                        // inside the press, so the short voice clips may play later
        if (!tripStart || stopAt === null) { planStop(); tripStart = Date.now(); }
        if (pass || tripMin) ['stop', 'marked'].concat(pass ? ['driver', 'passenger', 'both'] : []).forEach(function (n) { clip(n, lang).catch(function () {}); });
        if (pass && has && !introDone) {   // the rules once, then the lesson
          introDone = true;
          holding = true;
          resume();
          audio.pause();
          setPlaying(true);
          SB.say('pass-intro', lang).then(function () { if (holding && !holdTimer && !dead) { holding = false; resume(); } });
          return;
        }
        resume();
      },
      pause: function () {
        if (holding) { clearHold(); setPlaying(false); report(false); return; }
        audio.pause();
      },
      toggle: function () { if (holding || !audio.paused) api.pause(); else api.play(); },
      seek: function (t) {
        var wasHolding = holding;
        clearHold();
        noteSeek();
        audio.currentTime = Math.max(0, t);
        lastT = audio.currentTime;
        if (stopAt !== null && audio.currentTime >= stopAt - 1) planStop();   // jumped past the stop: aim for the next one
        if (wasHolding) resume();
        draw();
      },
      again: function () { if (!has) return api.skip(-10); toPhrase(mark('again')); },
      next: function () { if (!has) return api.skip(10); toPhrase(nextAfter((audio.currentTime || 0) + 0.35)); },
      mark: function () { mark('saved'); },
      skip: function (d) { api.seek((audio.currentTime || 0) + d); },
      speed: function (x, tell) {
        rate = Math.min(1.5, Math.max(0.5, +x || 1));
        audio.defaultPlaybackRate = audio.playbackRate = rate;
        speedBtn.textContent = label(rate);
        if (stopAt !== null) planStop();
        placeState(true);
        if (tell && o.onRate) o.onRate(rate);
      },
      trip: function (m) { tripMin = +m || 0; if (playing) { planStop(); tripStart = Date.now(); } else { stopAt = null; tripStart = 0; draw(); } },
      think: function (s) { thinkSec = +s || 0; if (thinkSec <= 0 && holding && holdTimer) { clearHold(); resume(); } if (stopAt !== null) planStop(); },
      passenger: function (on) { pass = !!on && has; saidFor = -1; if (pass && playing) introDone = true; draw(); },
      wheel: function (w) { wheel = w; wheelButtons(); },
      swap: function (src, at, play) {
        // a fresh signed link (the old one expired): same place, same speed, playing again if it was
        clearHold();
        startAt = +at || 0;
        lastPos = startAt;
        autoPlay = !!play;
        audio.src = src;
        audio.load();
        audio.defaultPlaybackRate = audio.playbackRate = rate;
      },
      car: function (on) {
        car.hidden = !on;
        document.documentElement.classList.toggle('pl-car-open', !!on);
        if (on) { car.querySelector('.pl-car-play').focus(); keepScreenOn(); }
        else { playBtn.focus(); if (wake) { try { wake.release(); } catch (e) {} wake = null; } }
      },
      state: function () {
        return { playing: playing, position: pos(), duration: audio.duration || dur, car: !car.hidden, rate: rate,
                 src: audio.currentSrc || audio.src, holding: holding, stopAt: stopAt, trip: tripMin, think: thinkSec,
                 cues: cues.length, phrases: line.length,
                 pass: pass, who: who, wheel: wheel, left: stopAt === null ? null : realTime(audio.currentTime || 0, stopAt) };
      },
      destroy: function () {
        if (dead) return;
        if (SB._player === api) SB._player = null;   // tests never drive a closed player
        if (playing) report(false);
        clearHold();
        clearTimeout(flashT);
        if (poll) { clearInterval(poll); poll = null; }
        dead = true;
        audio.pause();
        audio.removeAttribute('src');
        audio.load();
        document.removeEventListener('keydown', onKey);
        document.removeEventListener('visibilitychange', keepScreenOn);
        if (wake) { try { wake.release(); } catch (e) {} wake = null; }
        document.documentElement.classList.remove('pl-car-open');
        if (car.parentNode) car.parentNode.removeChild(car);
        if ('mediaSession' in navigator) {
          ['play', 'pause', 'seekbackward', 'seekforward', 'nexttrack', 'previoustrack', 'seekto'].forEach(function (a) { try { navigator.mediaSession.setActionHandler(a, null); } catch (e) {} });
        }
        el.innerHTML = '';
      },
      _audio: audio,
      _cues: cues,
      _line: line
    };
    SB._player = api;  // tests drive the last player through this
    return api;
  };
})();
