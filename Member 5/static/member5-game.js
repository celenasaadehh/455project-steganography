/* Member 5: the game view of the Testing tab: Alice, Bob and Wendy (the prisoners' problem).
   One screen at a time: title (Play, Settings, How to play) -> mission map -> a mission.
   Every mission plays on one animated stage, one step at a time (play by itself, or Back / Next):
     1 Check the mail (the automated tests)      2 Past the warden (the detectors)
     3 Wendy's scissors (damage test, wipe)      4 The forged letter (birthday attack)
     5 Alice's trick (safe ±1, rematch)          6 Final score (who wins, numbers, charts)
   Everything shown comes from the team's real code through the Testing tab's own API.
   The switch between the classic view and this one is here too. */
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const classic = $('[data-m5]');
  const game = $('[data-m5g]');
  const modebar = $('[data-m5-modebar]');
  if (!classic || !game || !modebar) return;

  let took = 0;                  // how long the last server call took, in seconds
  async function call(url, options) {
    const started = performance.now();
    const answer = await request(url, options);
    took = (performance.now() - started) / 1000;
    return answer;
  }
  async function request(url, options) {
    let res;
    try { res = await fetch(url, options); } catch { return { ok: false, error: 'Cannot reach the server.' }; }
    let data;
    try { data = await res.json(); } catch { data = { ok: false, error: res.status === 413 ? 'Too large.' : 'Server error.' }; }
    if (res.status === 401 && data.code === 'auth') $('[data-logout]')?.click();
    return data;
  }
  const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;
  const human = (name) => { const s = name.replace(/^test_?/, '').replace(/_/g, ' '); return s.charAt(0).toUpperCase() + s.slice(1); };
  const pct = (x) => (x > 0 && x < 0.005 ? 'under 1%' : `${Math.round(x * 100)}%`);
  const clip = (s, n = 46) => { s = String(s || ''); return s.length > n ? `${s.slice(0, n - 1)}…` : s; };
  const firstSentence = (s) => { const m = String(s || '').match(/^.*?[.!?](\s|$)/); return m ? m[0].trim() : String(s || ''); };
  const store = {
    get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* ignore */ } },
  };

  /* ================= STATE ================= */
  let epoch = 0;                 // signing out bumps it: replies and stories from before are dropped
  const kept = store.get('m5g_score', {}) || {};
  const score = { ab: Number(kept.ab) || 0, w: Number(kept.w) || 0, n: Number(kept.n) || 0 };   // n: rounds played
  const done = new Set(store.get('m5g_done', []) || []);
  const badges = new Set(store.get('m5g_badges', []) || []);
  const BADGES = [
    ['mail', 'Postmaster', 'Every check of the mail passed'],
    ['passed', 'Invisible ink', 'A letter got past Wendy unnoticed'],
    ['caught', 'Caught red-handed', 'Wendy held or suspected a letter'],
    ['header', 'Kerckhoffs was right', 'Wendy read the public header with the team\'s code'],
    ['draw', 'Never fooled', 'Wendy changed letters, and Bob never read a wrong one'],
    ['wiped', 'Blank page', 'Wendy wiped a letter clean'],
    ['forged', 'Forger at work', 'Bob accepted a fake letter without a password'],
    ['locked', 'Sealed', 'A password stopped Wendy\'s fake'],
    ['rematch', 'The trick works', 'The same full letter got through with safe ±1'],
  ];
  let lastRound = null;          // the last round of mission 2: for the rematch comparison
  const settings = Object.assign({ speed: 'normal', auto: 'on', wendy: 'normal', motion: 'on' }, store.get('m5g_settings', {}) || {});
  const SPEED = { slow: 1.6, normal: 1, fast: 0.55 };
  const calm = () => settings.motion === 'off' || matchMedia('(prefers-reduced-motion: reduce)').matches;
  const pace = (ms) => ms * (SPEED[settings.speed] || 1);
  const sleep = (ms) => new Promise(r => setTimeout(r, pace(ms)));
  let screen = 'title', before = 'title', current = '';      // the screen shown, the one before settings, the mission
  let suites = null, results = null, photosShown = false, opened = false;
  let shared = '';               // your letter: what you write in one mission is waiting in the others
  let lastLetter = null;         // the last letter sent in mission 2, for the wipe

  /* ================= CLASSIC OR GAME ================= */
  let mode = store.get('m5_view', 'classic') === 'game' ? 'game' : 'classic';
  function paintMode() {
    classic.hidden = mode === 'game';
    game.hidden = mode !== 'game';
    $$('[data-m5-mode]', modebar).forEach(b => { const on = b.dataset.m5Mode === mode; b.classList.toggle('active', on); b.setAttribute('aria-pressed', String(on)); });
  }
  $$('[data-m5-mode]', modebar).forEach(b => b.addEventListener('click', () => {
    mode = b.dataset.m5Mode; store.set('m5_view', mode); paintMode();
    if (mode === 'game') openGame(); else stopPlayer();
  }));
  $$('[data-nav="testing"]').forEach(b => b.addEventListener('click', () => { if (mode === 'game') openGame(); }));

  /* ================= SETTINGS ================= */
  function applySettings() {
    game.classList.toggle('calm', calm());
    game.style.setProperty('--m5g-k', String(SPEED[settings.speed] || 1));
    $$('[data-m5g-set]', game).forEach(box => $$('button', box).forEach(b => {
      const on = settings[box.dataset.m5gSet] === b.dataset.value;
      b.classList.toggle('active', on); b.setAttribute('aria-pressed', String(on));
    }));
  }
  $$('[data-m5g-set]', game).forEach(box => $$('button', box).forEach(b => b.addEventListener('click', () => {
    settings[box.dataset.m5gSet] = b.dataset.value;
    store.set('m5g_settings', settings);
    applySettings();
  })));
  $('[data-m5g-settings-done]', game).addEventListener('click', () => {
    if (before === 'mission' && current === 'mail') unseen = false;      // the result was drawn while Settings was open
    show(before === 'settings' ? 'title' : before);
  });
  $('[data-m5g-reset]', game).addEventListener('click', () => { resetGame(); show('title'); });

  /* ================= SCREENS ================= */
  let lastFocus = null;
  game.addEventListener('focusin', (e) => { lastFocus = e.target; });
  const leftBrief = () => {             // the focus was in a brief that is about to be hidden (or already lost)
    const el = document.activeElement;
    return Boolean(el?.closest?.('[data-m5g-brief]') || ((!el || el === document.body) && lastFocus?.closest?.('[data-m5g-brief]')));
  };
  const onMission = () => screen === 'mission' && !game.hidden && game.offsetParent !== null;
  const HEAD = { title: '.m5g-logo', settings: '.m5g-settings h2', map: '.m5g-maphead h2', mission: '[data-m5g-mtitle]' };
  function show(name) {
    const inside = game.contains(document.activeElement);
    if (name === 'settings' && screen !== 'settings') before = screen;
    if (screen === 'mission' && name !== 'mission') stopPlayer();
    screen = name;
    $$('[data-m5g-screen]', game).forEach(s => { s.hidden = s.dataset.m5gScreen !== name; });
    $('[data-m5g-hud-map]', game).hidden = name !== 'mission';
    $('[data-m5g-hud-home]', game).hidden = name !== 'map';
    const m = MISSIONS.find(x => x.id === current);
    $('[data-m5g-hud-title]', game).textContent = name === 'map' ? 'Missions' : name === 'settings' ? 'Settings'
      : name === 'mission' ? (current === 'how' ? 'How to play' : m ? `Mission ${m.n}: ${m.title}` : '') : 'The prisoners\' problem';
    if (name === 'map') drawMap();
    if (name === 'title') {
      $('[data-m5g-play]', game).textContent = done.size ? 'Continue' : 'Play';
      const progress = $('[data-m5g-title-progress]', game);
      progress.hidden = !done.size && !badges.size;
      progress.textContent = `${done.size} of ${MISSIONS.length} missions done · ${badges.size} of ${BADGES.length} badges`;
    }
    store.set('m5g_screen', name === 'settings' ? before : name);
    if (inside) $(HEAD[name], game)?.focus({ preventScroll: true });
  }
  game.addEventListener('click', (e) => {
    const to = e.target.closest('[data-m5g-to]');
    if (to) { e.preventDefault(); show(to.dataset.m5gTo); }
  });
  $('[data-m5g-play]', game).addEventListener('click', () => show('map'));
  $('[data-m5g-how]', game).addEventListener('click', () => openMission('how'));

  /* ================= SCORE AND MISSIONS ================= */
  function point(who) {
    score.n += 1;
    if (who !== 'draw') score[who === 'wendy' ? 'w' : 'ab'] += 1;
    store.set('m5g_score', { ab: score.ab, w: score.w, n: score.n });
    if (who === 'draw') return;
    const el = $(who === 'wendy' ? '[data-m5g-score-w]' : '[data-m5g-score-ab]', game);
    el.textContent = String(who === 'wendy' ? score.w : score.ab);
    el.classList.remove('bump'); void el.offsetWidth; el.classList.add('bump');
    const plus = $('[data-m5g-plus]', game);
    plus.className = `m5g-plus ${who === 'wendy' ? 'wendy' : 'ab'}`; plus.hidden = false;
    void plus.offsetWidth; plus.classList.add('show');
    clearTimeout(point.timer); point.timer = setTimeout(() => { plus.hidden = true; }, 1400);
  }
  function finish(id) { done.add(id); store.set('m5g_done', [...done]); }
  function badge(id) {
    if (badges.has(id)) return;
    badges.add(id); store.set('m5g_badges', [...badges]);
    const b = BADGES.find(x => x[0] === id);
    if (b) toast(`Badge: ${b[1]}`);
  }
  function toast(text) {
    const el = $('[data-m5g-toast]', game);
    el.textContent = text; el.hidden = false;
    el.classList.remove('show'); void el.offsetWidth; el.classList.add('show');
    clearTimeout(toast.timer); toast.timer = setTimeout(() => { el.hidden = true; }, 3200);
  }
  const ICON = {
    mail: '<path d="M4 7h16v11H4z"/><path d="M4 8l8 6 8-6"/>',
    watch: '<path d="M2.5 12s3.5-6.5 9.5-6.5S21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="2.8"/>',
    change: '<circle cx="6.5" cy="7" r="2.5"/><circle cx="6.5" cy="17" r="2.5"/><path d="M8.6 8.4L20 17M8.6 15.6L20 7"/>',
    forge: '<path d="M4 20l1-4L16.5 4.5a2.1 2.1 0 013 3L8 19z"/><path d="M14.5 6.5l3 3"/>',
    trick: '<path d="M12 3l1.9 5.3L19 10l-5.1 1.7L12 17l-1.9-5.3L5 10l5.1-1.7z"/><path d="M18.5 15.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8z"/>',
    final: '<path d="M7 4h10v5a5 5 0 01-10 0z"/><path d="M7 6H4a3 3 0 003 4M17 6h3a3 3 0 01-3 4M12 14v4M8.5 20h7"/>',
  };
  const MISSIONS = [
    { id: 'mail', title: 'Check the mail', sub: 'Does the team\'s code work at all?' },
    { id: 'watch', title: 'Past the warden', sub: 'Wendy watches every letter' },
    { id: 'change', title: 'Wendy\'s scissors', sub: 'She changes your letter' },
    { id: 'forge', title: 'The forged letter', sub: 'She swaps it for a fake' },
    { id: 'trick', title: 'Alice\'s trick', sub: 'Safe ±1, and the rematch' },
    { id: 'final', title: 'Final score', sub: 'Who wins, from the measurements' },
  ].map((m, k) => ({ ...m, n: k + 1 }));
  function drawMap() {
    const next = MISSIONS.find(m => !done.has(m.id));
    $('[data-m5g-map]', game).innerHTML = MISSIONS.map(m =>
      `<li><button type="button" class="m5g-node${done.has(m.id) ? ' done' : ''}${next && next.id === m.id ? ' next' : ''}" data-m5g-mission="${m.id}">` +
      `<span class="m5g-nodeicon"><svg viewBox="0 0 24 24" aria-hidden="true">${ICON[m.id]}</svg></span>` +
      `<span class="m5-partnum">Mission ${m.n}</span><b>${esc(m.title)}</b><small>${esc(m.sub)}</small>` +
      `<em>${done.has(m.id) ? '★ Done' : next && next.id === m.id ? 'Play next' : 'Play'}</em></button></li>`).join('');
    $$('[data-m5g-mission]', game).forEach(b => b.addEventListener('click', () => openMission(b.dataset.m5gMission)));
    $('[data-m5g-badges]', game).innerHTML = BADGES.map(([id, name, how]) =>
      `<li class="${badges.has(id) ? 'got' : ''}" title="${esc(how)}"><span aria-hidden="true">${badges.has(id) ? '★' : '☆'}</span>${esc(name)}<small>${esc(how)}</small></li>`).join('');
    $('[data-m5g-badgecount]', game).textContent = `${badges.size} of ${BADGES.length}`;
    $('[data-m5g-map-progress]', game).textContent = done.size === MISSIONS.length ? 'All six missions done. Play any of them again.'
      : done.size ? `${done.size} of ${MISSIONS.length} missions done. Next: mission ${next.n}.` : 'Start with mission 1, or jump to any mission.';
  }
  const nextMission = (id) => MISSIONS[MISSIONS.findIndex(m => m.id === id) + 1];

  /* ================= THE STAGE ================= */
  const stageEl = $('[data-m5g-stage]', game);
  const actor = Object.fromEntries(['alice', 'wendy', 'bob'].map(w => [w, $(`[data-actor="${w}"]`, stageEl)]));
  const bubble = Object.fromEntries(['alice', 'wendy', 'bob'].map(w => [w, $(`[data-say="${w}"]`, stageEl)]));
  const envEl = $('[data-env]', stageEl), stampEl = $('[data-stamp]', stageEl), fxEl = $('[data-fx]', stageEl);
  const picEl = $('[data-pic]', stageEl), overEl = $('[data-over]', stageEl), picBox = $('[data-pic-box]', stageEl);
  const sentenceEl = $('[data-sentence]', stageEl), capEl = $('[data-pic-cap]', stageEl), gaugesEl = $('[data-gauges]', stageEl), sideEl = $('[data-side]', stageEl);
  let gaugeKey = '', sideKey = '';
  const counters = new WeakMap();
  function countTo(el, target, ms = 900, fmt = (v) => Math.round(v).toLocaleString()) {
    const from = Number(el.dataset.v || 0);
    cancelAnimationFrame(counters.get(el));
    el.dataset.v = String(target);
    if (calm() || from === target) { el.textContent = fmt(target); return; }
    const start = performance.now(), len = pace(ms);
    const tick = (now) => {
      const k = Math.min(1, (now - start) / len), e = 1 - (1 - k) ** 3;
      el.textContent = fmt(from + (target - from) * e);
      if (k < 1) counters.set(el, requestAnimationFrame(tick));
    };
    counters.set(el, requestAnimationFrame(tick));
  }
  function fx(kind) {
    if (!kind || calm()) return;
    if (kind === 'confetti') {
      const colours = ['#6d28d9', '#0f766e', '#f59e0b', '#2563eb', '#16a34a', '#db2777'];
      fxEl.innerHTML = Array.from({ length: 34 }, (_, k) =>
        `<i style="left:${(k * 37) % 100}%;background:${colours[k % colours.length]};animation-delay:${(k % 9) * 55}ms;--r:${(k * 47) % 360}deg;--x:${((k * 29) % 60) - 30}px"></i>`).join('');
      setTimeout(() => { fxEl.innerHTML = ''; }, 2600);
    } else {
      stageEl.classList.remove('shake', 'flash'); void stageEl.offsetWidth; stageEl.classList.add(kind);
      setTimeout(() => stageEl.classList.remove(kind), 700);
    }
  }
  function setStage(s) {
    s = Object.assign({ board: 'none', env: 'none', envOpen: false, say: {}, mood: {}, focus: '', pic: null, gauges: null, scale: null,
      side: null, stamp: null, fx: '', letters: null, line: null, tally: null }, s || {});
    stageEl.dataset.board = s.board;
    for (const who of ['alice', 'wendy', 'bob']) {
      actor[who].dataset.mood = s.mood[who] || 'idle';
      actor[who].classList.toggle('dim', Boolean(s.focus) && s.focus !== who && !s.say[who]);
      actor[who].classList.toggle('on', s.focus === who);
      const text = s.say[who] || '';
      if (bubble[who].textContent !== text) {
        bubble[who].textContent = text;
        bubble[who].classList.remove('pop');
        if (text) { void bubble[who].offsetWidth; bubble[who].classList.add('pop'); }
      }
      bubble[who].hidden = !text;
    }
    envEl.hidden = s.env === 'none';
    if (s.env !== 'none') envEl.dataset.at = s.env;
    envEl.classList.toggle('open', Boolean(s.envOpen));
    const stampKey = s.stamp ? `${s.stamp.kind}|${s.stamp.text}` : '';
    if (stampEl.dataset.key !== stampKey) {
      stampEl.dataset.key = stampKey;
      stampEl.textContent = s.stamp ? s.stamp.text : '';
      stampEl.className = s.stamp ? `on ${s.stamp.kind}` : '';
    }
    // the photo board
    const p = s.pic || {};
    if (p.src && picEl.getAttribute('src') !== p.src) picEl.src = p.src;
    picEl.hidden = !p.src;
    if (p.over && overEl.getAttribute('src') !== p.over) overEl.src = p.over;
    overEl.className = `m5g-over${p.over ? ` on ${p.overMode || 'show'}` : ''}`;
    picBox.classList.toggle('beam', Boolean(p.beam));
    picBox.dataset.tool = p.tool || '';
    sentenceEl.hidden = !p.sentence;
    if (p.sentence) sentenceEl.innerHTML = `${esc(p.sentence.text)}<span class="m5g-hiddencount${p.sentence.hidden ? '' : ' none'}">${p.sentence.hidden ? `${p.sentence.hidden} invisible characters inside` : 'no invisible characters left'}</span>`;
    capEl.textContent = p.cap || '';
    picBox.hidden = !(p.src || p.sentence);
    const g = s.gauges || [];
    const key = g.map(x => x.name).join('|');
    if (key !== gaugeKey) {
      gaugeKey = key;
      gaugesEl.innerHTML = g.map((x, k) => x.flag !== undefined
        ? `<div class="m5g-gauge flag" data-g="${k}"><span>${esc(x.name)}</span><em></em></div>`
        : `<div class="m5g-gauge" data-g="${k}"><span>${esc(x.name)}</span><div class="m5g-gtrack"><i></i>` +
          (s.scale ? `<u style="left:${Math.min(100, s.scale.weak / s.scale.top * 100)}%"></u>${s.scale.strong !== s.scale.weak ? `<u class="strong" style="left:${Math.min(100, s.scale.strong / s.scale.top * 100)}%"></u>` : ''}` : '') +
          '</div><em></em></div>').join('');
    }
    g.forEach((x, k) => {
      const row = $(`[data-g="${k}"]`, gaugesEl);
      row.className = `m5g-gauge${x.flag !== undefined ? ' flag' : ''}${x.shown ? ` shown ${x.level || 'none'}` : ''}${x.now ? ' now' : ''}`;
      if (x.flag !== undefined) { row.querySelector('em').textContent = x.shown ? x.flag : ''; return; }
      row.querySelector('i').style.width = x.shown && s.scale ? `${Math.max(2, Math.min(100, x.value / s.scale.top * 100))}%` : '0%';
      row.querySelector('em').textContent = x.shown ? String(x.value) : '';
    });
    gaugesEl.hidden = !g.length;
    gaugesEl.classList.toggle('list', g.length > 0 && g.every(x => x.flag !== undefined));
    // beside the photo when Wendy's gauges are not there: your letter, the numbers, or the photo before
    const side = g.length ? null : s.side;
    const key2 = side ? [side.paper && side.paper.text, side.before && side.before.cap, ...(side.facts || []).map(f => `${f.label}=${f.value}`)].join('|') : '';
    if (key2 !== sideKey) {
      sideKey = key2;
      sideEl.innerHTML = !side ? '' :
        (side.paper ? `<div class="m5g-note"><span class="m5-role">${esc(side.paper.label)}</span><p>${esc(side.paper.text)}</p>${side.paper.note ? `<small>${esc(side.paper.note)}</small>` : ''}</div>` : '') +
        (side.before ? `<figure class="m5g-before"><img src="${esc(side.before.src)}" alt=""><figcaption><b>${esc(side.before.title)}</b>${esc(side.before.cap)}</figcaption></figure>` : '') +
        (side.facts ? `<div class="m5g-facts">${side.facts.map((f, k) => `<div class="m5g-fact" style="--i:${k}"><b data-fact="${k}"></b><span>${esc(f.label)}</span>` +
          `${f.bar === undefined ? '' : `<div class="m5g-meter"><i style="width:${Math.max(1, Math.min(100, f.bar * 100))}%"></i></div>`}</div>`).join('')}</div>` : '');
      ((side && side.facts) || []).forEach((f, k) => {
        const el = $(`[data-fact="${k}"]`, sideEl);
        if (typeof f.value === 'number') countTo(el, f.value, 900, f.fmt); else el.textContent = f.value;
      });
    }
    sideEl.hidden = !side;
    // the two letters of the forgery
    if (s.letters) {
      const L = s.letters, board = $('[data-board-el="letters"]', stageEl);
      $('[data-paper-text="yours"]', board).textContent = L.yours || '';
      $('[data-paper-text="fake"]', board).textContent = L.fake || '';
      $('[data-paper-crc="yours"]', board).textContent = L.crc ? `CRC-32 ${L.crc}` : 'CRC-32 ?';
      $('[data-paper-crc="fake"]', board).textContent = L.crc ? `CRC-32 ${L.crc}` : 'CRC-32 ?';
      board.classList.toggle('match', Boolean(L.crc));
      board.classList.toggle('swapped', Boolean(L.swapped));
      board.classList.toggle('locked', Boolean(L.locked));
      countTo($('[data-forge-count]', board), L.count || 0, 1400);
    }
    // the number line and the bars of the trick
    if (s.line) {
      const board = $('[data-board-el="line"]', stageEl);
      board.dataset.mode = s.line.mode || 'still';
      board.dataset.bars = s.line.bars || '';
      $$('.m5-barrow.safe i', board).forEach(i => { i.style.width = s.line.bars === 'safe' ? i.dataset.w : '0%'; });
      $$('.m5-barrow.flip i', board).forEach(i => { i.style.width = s.line.bars ? i.dataset.w : '0%'; });
    }
    // who wins
    if (s.tally) {
      const top = Math.max(1, s.tally.top || 1);
      for (const side of ['ab', 'w']) {
        $(`[data-tally="${side}"]`, stageEl).style.width = `${(s.tally[side] || 0) / top * 100}%`;
        $(`[data-tally-n="${side}"]`, stageEl).textContent = String(s.tally[side] || 0);
      }
      const list = $('[data-tally-list]', stageEl), rows = s.tally.rows || [];
      const key3 = rows.map(r => r.label).join('|');
      if (list.dataset.key !== key3) {
        list.dataset.key = key3;
        list.innerHTML = rows.map(r => `<li><span>${esc(r.label)}</span><span class="m5-badge ${r.who === 'alice' ? 'ok' : r.who === 'wendy' ? 'bad' : 'info'}">${esc(r.text)}</span></li>`).join('');
      }
      rows.forEach((r, k) => { list.children[k].className = `${k <= s.tally.upTo ? 'shown' : ''}${k === s.tally.now ? ' now' : ''}`; });
    }
    fx(s.fx);
  }

  /* ================= THE PLAYER: one step at a time ================= */
  const playBox = $('[data-m5g-play-box]', game), cardEl = $('[data-m5g-card]', game), dotsEl = $('[data-m5g-dots]', game);
  const btnBack = $('[data-m5g-back]', game), btnNext = $('[data-m5g-next]', game), btnPause = $('[data-m5g-pause]', game), btnSkip = $('[data-m5g-skip]', game);
  const player = { steps: [], i: -1, playing: false, timer: 0, live: false };
  const BADGE = {
    strong: ['bad', 'Strong sign'], weak: ['warn', 'Weak sign'], none: ['ok', 'No sign'],
    found: ['bad', 'Found'], gone: ['ok', 'Message gone'], unclear: ['info', 'Cannot tell'], unavailable: ['info', 'Not checked here'],
    same: ['ok', 'Bob reads the same letter'], rejected: ['info', 'Bob gets a clear error'], wrong: ['bad', 'Bob reads a WRONG letter'],
  };
  const WHO = { alice: 'A', bob: 'B', wendy: 'W' };
  function stopPlayer() { clearTimeout(player.timer); player.playing = false; player.timer = 0; btnPause.textContent = 'Play'; }
  function showBrief(id) {
    $$('[data-m5g-brief]', game).forEach(b => { b.hidden = b.dataset.m5gBrief !== id; });
    playBox.hidden = true;
  }
  function renderCard(s) {
    cardEl.className = `m5-card m5g-card ${s.who || 'note'} ${s.cls || ''}`;
    cardEl.innerHTML = `<div class="m5g-cardhead">${WHO[s.who] ? `<span class="m5g-chip ${s.who}" aria-hidden="true">${WHO[s.who]}</span>` : ''}` +
      `<h3>${esc(s.title)}</h3>${s.badge ? `<span class="m5-badge ${s.badge[0]}">${esc(s.badge[1])}</span>` : ''}</div>` +
      `${s.text ? `<p>${s.text}</p>` : ''}${s.media || ''}` +
      `${s.why ? `<details class="m5g-more"><summary>Why</summary><p>${esc(s.why)}</p></details>` : ''}` +
      `${s.actions ? `<div class="m5g-menu left">${s.actions.map((a, k) => `<button type="button" class="btn ${a.primary ? 'primary' : 'secondary'}" data-act="${k}">${esc(a.label)}</button>`).join('')}</div>` : ''}`;
    (s.actions || []).forEach((a, k) => $(`[data-act="${k}"]`, cardEl).addEventListener('click', a.run));
    if (!calm()) { cardEl.classList.remove('swap'); void cardEl.offsetWidth; cardEl.classList.add('swap'); }
  }
  function paintControls() {
    const last = player.i >= player.steps.length - 1;
    $('[data-m5g-controls]', game).hidden = player.live;
    dotsEl.hidden = player.live;
    btnBack.disabled = player.i <= 0;
    btnNext.hidden = last;
    btnSkip.hidden = last;
    btnPause.hidden = last;
    btnPause.textContent = player.playing ? 'Pause' : 'Play';
    $('[data-m5g-stepno]', game).textContent = `Step ${player.i + 1} of ${player.steps.length}`;
    $$('button', dotsEl).forEach((d, k) => { d.className = k === player.i ? 'now' : k < player.i ? 'past' : ''; d.setAttribute('aria-current', String(k === player.i)); });
  }
  function go(i) {
    clearTimeout(player.timer);
    if (!player.steps.length) return;
    i = Math.max(0, Math.min(player.steps.length - 1, i));
    player.i = i;
    const s = player.steps[i];
    for (let k = 0; k <= i; k += 1) {                      // a skipped step still counts (points, done missions)
      const x = player.steps[k];
      if (x.enter && !x.entered) { x.entered = true; x.enter(); }
    }
    setStage(s.stage);
    renderCard(s);
    if (i >= player.steps.length - 1) player.playing = false;
    const onControl = [btnNext, btnSkip, btnPause].includes(document.activeElement);
    paintControls();
    if (onControl && i >= player.steps.length - 1) ($('button', cardEl) || btnBack).focus({ preventScroll: true });
    if (player.playing) player.timer = setTimeout(() => go(player.i + 1), pace(s.ms || 3200));
  }
  function play(steps, { auto, real } = {}) {
    stopPlayer();
    const fromBrief = leftBrief();
    $('[data-m5g-real]', game).textContent = real === undefined ? '' : `A real result from the team's code, answered in ${real < 0.095 ? real.toFixed(2) : real.toFixed(1)} s and shown one step at a time.`;
    player.steps = steps; player.i = -1; player.live = false;
    player.playing = auto === undefined ? settings.auto === 'on' : auto;
    $$('[data-m5g-brief]', game).forEach(b => { b.hidden = true; });
    playBox.hidden = false;
    $('[data-m5g-t-feed]', game).hidden = true;
    dotsEl.innerHTML = steps.map((s, k) => `<button type="button" aria-label="Step ${k + 1}: ${esc(s.title)}" title="${esc(s.title)}"></button>`).join('');
    $$('button', dotsEl).forEach((d, k) => d.addEventListener('click', () => { player.playing = false; go(k); }));
    go(0);
    if (fromBrief) (btnPause.hidden ? ($('button', cardEl) || btnBack) : btnPause).focus({ preventScroll: true });
    $('.m5g-mhead', game).scrollIntoView({ behavior: calm() ? 'auto' : 'smooth', block: 'start' });
  }
  btnBack.addEventListener('click', () => { player.playing = false; go(player.i - 1); });
  btnNext.addEventListener('click', () => { player.playing = false; go(player.i + 1); });
  btnSkip.addEventListener('click', () => { player.playing = false; go(player.steps.length - 1); });
  btnPause.addEventListener('click', () => {
    player.playing = !player.playing;
    if (player.playing) go(Math.min(player.i + 1, player.steps.length - 1)); else { clearTimeout(player.timer); paintControls(); }
  });
  document.addEventListener('keydown', (e) => {
    if (game.hidden || screen !== 'mission' || playBox.hidden || player.live || e.altKey || e.ctrlKey || e.metaKey) return;
    if (/^(INPUT|TEXTAREA|SELECT|BUTTON|SUMMARY|A)$/.test(e.target.tagName)) return;
    if (!game.offsetParent) return;                         // the Testing tab is not the one on screen
    if (e.key === 'ArrowRight') { e.preventDefault(); if (!btnNext.hidden) btnNext.click(); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); btnBack.click(); }
    else if (e.key === ' ') { e.preventDefault(); if (!btnPause.hidden) btnPause.click(); }
  });
  // The last step of every mission: what happened, and where to go next.
  function resultStep(id, { who = 'note', title, text, badge, cls, stage, media = '', again, extra = [] }) {
    const next = nextMission(id);
    return { who, title, text, badge, media, cls: `result ${cls || ''}`, stage,
      enter: () => finish(id),
      actions: [...(next ? [{ label: `Next: mission ${next.n}`, primary: true, run: () => openMission(next.id) }] : []),
        ...extra, { label: again || 'Play it again', run: () => openMission(id) }, { label: 'Missions', run: () => show('map') }] };
  }

  /* ================= OPENING A MISSION ================= */
  const IDLE = {
    mail: { board: 'track', say: { alice: 'Does the mail even work?' }, focus: 'alice' },
    watch: { board: 'none', env: 'alice', say: { wendy: 'I read every letter.' }, focus: 'wendy', mood: { wendy: 'busy' } },
    change: { board: 'none', env: 'alice', say: { wendy: 'I may change your letter a little.' }, focus: 'wendy', mood: { wendy: 'busy' } },
    forge: { board: 'none', env: 'alice', say: { wendy: 'No password? Then I can write to Bob too.' }, focus: 'wendy', mood: { wendy: 'happy' } },
    trick: { board: 'none', say: { alice: 'I have an idea.' }, focus: 'alice', mood: { alice: 'happy' } },
    final: { board: 'none', say: { alice: 'So, who wins?' }, mood: { alice: 'busy', bob: 'busy' } },
  };
  function openMission(id) {
    stopPlayer();
    current = id;
    const m = MISSIONS.find(x => x.id === id);
    $('[data-m5g-mnum]', game).textContent = m ? `Mission ${m.n} of ${MISSIONS.length}` : 'Before you play';
    $('[data-m5g-mtitle]', game).textContent = m ? m.title : 'How to play';
    $('[data-m5g-evidence]', game).hidden = true;
    $('[data-m5g-alltests]', game).hidden = true;
    show('mission');
    if (id === 'how') { howToPlay(); return; }
    showBrief(id);
    setStage(IDLE[id]);
    if (id === 'mail') mailOpened();
    $('.m5g-mhead', game).scrollIntoView({ behavior: 'auto', block: 'start' });
  }

  /* ================= HOW TO PLAY ================= */
  function howToPlay() {
    play([
      { who: 'alice', title: 'You are Alice', text: 'You are in prison, and you have a secret for Bob: the escape plan.',
        stage: { focus: 'alice', say: { alice: 'I must tell Bob.' }, mood: { alice: 'busy' } } },
      { who: 'bob', title: 'Bob is in another cell', text: 'You may write to each other. Bob opens every letter you send, with the team\'s Reveal.',
        stage: { focus: 'bob', env: 'bob', envOpen: true, say: { bob: 'I wait for her letters.' }, mood: { bob: 'happy' } } },
      { who: 'wendy', title: 'Wendy the warden reads every letter', text: 'If she even suspects a hidden message, she wins: she separates you for good.',
        stage: { focus: 'wendy', env: 'wendy', say: { wendy: 'Nothing gets past my desk.' }, mood: { wendy: 'alert' } } },
      { who: 'alice', title: 'So you hide the secret inside an ordinary photo', text: 'That is steganography: hiding that there is a message at all. This is how the research defines it (Simmons, 1983), and every mission here runs the team\'s real code.',
        stage: { env: 'w-b', say: { alice: 'It looks like a holiday photo.' }, mood: { alice: 'happy', wendy: 'busy' } } },
      { title: 'Wendy has three ways to play', text: '<b>She watches</b> (mission 2): she runs the detectors from the research. <b>She changes</b> (mission 3): she re-saves, crops or wipes letters. <b>She forges</b> (mission 4): she swaps a letter for a fake one.',
        stage: { focus: 'wendy', env: 'wendy', say: { wendy: 'Watch. Change. Forge.' }, mood: { wendy: 'happy' } } },
      { title: 'How to win', text: 'You and Bob score when a letter arrives and Wendy noticed nothing, or when she tries to fool Bob and fails. Wendy scores when she holds or suspects a letter, wipes it, or makes Bob accept a fake.',
        stage: { env: 'bob', envOpen: true, say: { bob: 'Got it!' }, mood: { bob: 'happy', alice: 'happy' }, fx: 'confetti' },
        actions: [{ label: 'Play', primary: true, run: () => show('map') }, { label: 'Menu', run: () => show('title') }] },
    ]);
  }

  /* ================= FIRST OPEN ================= */
  async function openGame() {
    if (opened) return;
    opened = true;
    const mine = epoch;
    const [s, r, p] = await Promise.all([suites ? { ok: true } : call('/api/testing/suites'), call('/api/testing/results'),
      photosShown ? { ok: true } : call('/api/testing/game/photos')]);
    if (mine !== epoch) return;
    if (s.ok && !suites && s.files) { suites = s; buildStations(); }
    if (r.ok) { results = r; drawEvidence(); drawTrickBars(); }
    if (p.ok && p.photos) { photosShown = true; drawPhotos(p.photos); }
    else if (!p.ok) $('[data-m5g-photos]', game).innerHTML = `<span class="status error">${esc(p.error || 'The photos could not be loaded.')}</span>`;
    if (!suites || !r.ok || !photosShown) opened = false;      // try the missing parts again next time the tab opens
  }

  /* ================= YOUR LETTER (the player is Alice) ================= */
  $$('[data-m5g-letter]', game).forEach(input => input.addEventListener('input', () => {
    const was = shared;
    shared = input.value;
    $$('[data-m5g-letter]', game).forEach(other => {
      if (other !== input && (!other.value || other.value === was)) other.value = shared.slice(0, other.maxLength > 0 ? other.maxLength : undefined);
    });
  }));
  function seg(box) {
    $$('button', box).forEach(b => b.addEventListener('click', () => {
      $$('button', box).forEach(x => { const on = x === b; x.classList.toggle('active', on); x.setAttribute('aria-pressed', String(on)); });
    }));
    return () => $('button.active', box)?.dataset.value;
  }
  const pick = (box, value) => $(`button[data-value="${value}"]`, $(box, game))?.click();
  const say = (box, text, bad = false) => { const el = $(box, game); el.className = `status${bad ? ' error' : ''}`; el.textContent = text; };

  /* ================= MISSION 1: CHECK THE MAIL (the automated tests, live) ================= */
  let stations = [];
  const stationOf = new Map();
  let st = new Map();            // file -> { total, done, pass, bad, known, skipped, inRun }
  let rows = new Map();          // "file.cls.test" -> { file, cls, test, status }
  let liveStation = '', picked = '', running = false, since = 0;
  let counts = {}, expected = 0, runToken = 0, clock = null, lastDone = null, unseen = false;
  function buildStations() {
    stations = suites.files.map((f, k) => ({ ...f, n: k + 1 }));
    stationOf.clear(); stations.forEach(s => stationOf.set(s.file, s));
    $('[data-m5g-mail-tldr]', game).textContent = `${suites.total} automated tests in ${stations.length} checks.`;
    $('[data-m5g-track]', game).innerHTML = '<i class="m5g-trackline"></i>' +
      stations.map((s, k) => `<span class="m5g-stop" style="left:${(k / Math.max(1, stations.length - 1)) * 100}%" data-stop="${esc(s.file)}" title="${esc(s.short)}">${s.n}</span>`).join('') +
      '<span class="m5g-env small" data-m5g-track-env style="left:0%"><i></i></span>';
    $('[data-m5g-stations]', game).innerHTML = `<button type="button" class="m5g-check all" data-station="">All ${stations.length} checks</button>` +
      stations.map(s => `<button type="button" class="m5g-check" data-station="${esc(s.file)}" title="${esc(s.title)}"><b>${s.n}</b><span>${esc(s.short)}</span></button>`).join('');
    $$('[data-station]', game).forEach(b => b.addEventListener('click', () => { if (!running) { picked = b.dataset.station; paintStations(); } }));
    st = new Map(stations.map(s => [s.file, { total: s.count, done: 0, pass: 0, bad: 0, known: 0, skipped: 0, inRun: false }]));
    rows = new Map(suites.files.flatMap(f => f.classes.flatMap(c => c.tests.map(t => [`${f.file}.${c.cls}.${t}`, { file: f.file, cls: c.cls, test: t, status: 'wait' }]))));
    paintStations(); tScore();
    $('[data-m5g-run]', game).disabled = false;
  }
  function stationState(s) {
    const x = st.get(s.file);
    if (!x || !x.inRun) return '';
    if (x.done >= x.total) return x.bad ? 'failed' : 'cleared';
    if (!running) return 'stopped';
    return s.file === liveStation ? 'playing' : 'queued';
  }
  function paintStations() {
    stations.forEach(s => {
      const state = stationState(s);
      const b = $(`[data-station="${CSS.escape(s.file)}"]`, game), stop = $(`[data-stop="${CSS.escape(s.file)}"]`, game);
      if (b) { b.className = `m5g-check ${state}${picked === s.file ? ' picked' : ''}`; b.disabled = running; b.setAttribute('aria-pressed', String(picked === s.file)); }
      if (stop) stop.className = `m5g-stop ${state}`;
    });
    const all = $('[data-station=""]', game);
    if (all) { all.className = `m5g-check all${picked ? '' : ' picked'}`; all.disabled = running; all.setAttribute('aria-pressed', String(!picked)); }
    const one = picked && stationOf.get(picked);
    if (!running) $('[data-m5g-run]', game).textContent = one ? `Run check ${one.n}: ${one.short}` : `Run all ${stations.length} checks`;
  }
  function tScore() {
    const inRun = [...st.values()].filter(x => x.inRun);
    $('[data-m5g-t-passed]', game).textContent = expected ? `${counts.pass || 0} / ${expected}` : String(counts.pass || 0);
    $('[data-m5g-t-checks]', game).textContent = inRun.length ? `${inRun.filter(x => x.done >= x.total && !x.bad && x.pass).length} / ${inRun.length}` : '0';
  }
  function stationCard() {                  // the card of the check the letter is at
    const s = stationOf.get(liveStation);
    if (!s || current !== 'mail') return;
    const x = st.get(s.file);
    cardEl.className = 'm5-card m5g-card note';
    cardEl.innerHTML = `<div class="m5g-cardhead"><span class="m5-tag">Check ${s.n} of ${stations.length}</span><h3>${esc(s.title)}</h3>` +
      `<span class="m5-badge info" data-m5g-live aria-live="off">${x.done} / ${x.total}</span></div>` +
      `<ul class="m5-bullets">${(s.bullets || []).map(b => `<li>${esc(b)}</li>`).join('')}</ul>` +
      (s.flow?.length ? `<ol class="m5-flow live">${s.flow.map((f, i) => `<li style="--i:${i}">${esc(f)}</li>`).join('')}</ol>` : '');
    if (!calm()) { cardEl.classList.remove('swap'); void cardEl.offsetWidth; cardEl.classList.add('swap'); }
  }
  function feedLine(html, cls = '') {
    const list = $('[data-m5g-t-feed]', game);
    const li = document.createElement('li');
    li.className = `${cls} enter`; li.innerHTML = html; list.prepend(li);
    setTimeout(() => li.classList.remove('enter'), 400);
    while (list.children.length > 4) list.lastElementChild.remove();
  }
  function trackEnvelope(file) {
    const k = stations.findIndex(s => s.file === file), env = $('[data-m5g-track-env]', game);
    if (env && k >= 0) env.style.left = `${(k / Math.max(1, stations.length - 1)) * 100}%`;
  }
  function testList() {
    const icon = { pass: '✓', fail: '✗', error: '✗', skip: '–', 'expected failure': '!', 'unexpected success': '✓', wait: '○' };
    $('[data-m5g-testlist]', game).innerHTML = stations.filter(s => st.get(s.file)?.inRun).map(s =>
      `<h4>Check ${s.n}: ${esc(s.short)}</h4><ul class="m5g-tests">` + [...rows.values()].filter(t => t.file === s.file).map(t =>
        `<li class="${esc(t.status.replace(/ /g, '-'))}"><span>${icon[t.status] || '○'}</span>${esc(human(t.test))}</li>`).join('') + '</ul>').join('');
  }
  function mailResult(e) {
    lastDone = e;
    if (!e.crashed && !((e.fail || 0) + (e.error || 0))) { finish('mail'); if (st.size && [...st.values()].every(x => x.inRun)) badge('mail'); }
    unseen = current !== 'mail' || screen !== 'mission';
    if (current !== 'mail') return;
    $('[data-m5g-t-feed]', game).hidden = true;
    const inRun = stations.filter(s => st.get(s.file)?.inRun);
    if (e.crashed) {
      renderCard({ title: 'The run stopped', text: esc(e.detail || 'The test run stopped unexpectedly.'), badge: ['bad', 'Stopped'], cls: 'result lose',
        actions: [{ label: 'Run again', primary: true, run: () => openMission('mail') }, { label: 'Missions', run: () => show('map') }] });
      setStage({ board: 'track', mood: { alice: 'sad' }, say: { alice: 'Something broke.' } });
      return;
    }
    const bad = (e.fail || 0) + (e.error || 0), known = e['expected failure'] || 0;
    const red = inRun.filter(s => st.get(s.file).bad);
    testList();
    $('[data-m5g-alltests]', game).hidden = false;
    setStage({ board: 'track', mood: bad ? { alice: 'sad' } : { alice: 'happy', bob: 'happy' }, say: bad ? { alice: 'The mail is broken.' } : { alice: 'The mail works!', bob: 'Ready for your letter.' }, fx: bad ? 'shake' : 'confetti' });
    const step = resultStep('mail', { title: bad ? `${bad} of ${e.total} tests failed` : 'The mail works',
      badge: bad ? ['bad', 'Broken'] : ['ok', `${e.pass} of ${e.total} passed`], cls: bad ? 'lose' : 'win',
      text: bad ? `Red checks: ${red.map(s => `${s.n}. ${esc(s.short)}`).join(', ')}. The list below shows which tests.`
        : `${plural(inRun.length, 'check')} cleared in ${e.seconds} s${known ? `, with ${plural(known, 'known issue')} (an expected failure, explained in the README)` : ''}. Now Wendy can play.`,
      again: 'Run again' });
    if (bad) step.actions = step.actions.filter(a => !a.primary);
    renderCard(step);
  }
  function tEvent(e) {
    if (e.type === 'plan') {
      expected = e.tests.length; counts = {};
      st.forEach(x => Object.assign(x, { done: 0, pass: 0, bad: 0, known: 0, skipped: 0, inRun: false }));
      rows.forEach(r => { r.status = 'wait'; });
      e.tests.forEach(t => { const x = st.get(t.file); if (x) { if (!x.inRun) { x.inRun = true; x.total = 0; } x.total += 1; } });
      paintStations(); tScore();
      return;
    }
    if (e.type === 'test') {
      counts[e.status] = (counts[e.status] || 0) + 1;
      const r = rows.get(`${e.file}.${e.cls}.${e.test}`); if (r) r.status = e.status;
      const s = stationOf.get(e.file), x = st.get(e.file);
      if (s && e.file !== liveStation) { liveStation = e.file; since = performance.now(); trackEnvelope(e.file); stationCard(); }
      const bad = ['fail', 'error'].includes(e.status);
      feedLine(`<span class="m5-fi ${bad ? 'fail' : e.status === 'pass' ? 'pass' : 'known'}">${bad ? '✗' : e.status === 'pass' ? '✓' : '!'}</span><span>${esc(human(e.test))}</span><small>${s ? `Check ${s.n}` : esc(e.file)}</small>`);
      if (x) {
        x.done += 1;
        if (e.status === 'pass') x.pass += 1; else if (bad) x.bad += 1; else if (['expected failure', 'unexpected success'].includes(e.status)) x.known += 1; else x.skipped += 1;
      }
      paintStations(); tScore();
      const live = $('[data-m5g-live]', cardEl); if (live && x && current === 'mail') live.textContent = `${x.done} / ${x.total}`;
      return;
    }
    if (e.type === 'done') { clearInterval(clock); if (!e.crashed) $('[data-m5g-t-time]', game).textContent = `${e.seconds} s`; mailResult(e); }
  }
  function mailOpened() {                    // coming back to mission 1 while a run is going, or after one
    paintStations(); tScore();
    if (running) { showLive(); stationCard(); }
    else if (lastDone && unseen) { unseen = false; showLive(); mailResult(lastDone); }
  }
  function showLive() {
    $$('[data-m5g-brief]', game).forEach(b => { b.hidden = true; });
    playBox.hidden = false; player.live = true; player.steps = []; paintControls();
    $('[data-m5g-real]', game).textContent = '';
    if (leftBrief()) cardEl.focus({ preventScroll: true });          // its button just disappeared
    $('[data-m5g-t-feed]', game).hidden = false;
    setStage({ board: 'track', focus: 'alice', say: { alice: 'Checking every part of the mail…' }, mood: { alice: 'busy' } });
  }
  $('[data-m5g-run]', game).addEventListener('click', async (ev) => {
    if (running || !stations.length) return;
    const btn = ev.currentTarget, token = ++runToken;
    running = true; btn.disabled = true; lastDone = null;
    $('[data-m5g-t-feed]', game).innerHTML = '';
    liveStation = ''; expected = 0; counts = {}; tScore(); paintStations();
    showLive();
    renderCard({ title: 'Starting the checks…', text: 'The tests run in their own process, on the team\'s real code.' });
    const started = performance.now();
    clearInterval(clock);
    clock = setInterval(() => { $('[data-m5g-t-time]', game).textContent = `${((performance.now() - started) / 1000).toFixed(1)} s`; }, 100);
    const body = new FormData(); body.append('file', picked);
    const start = await call('/api/testing/run', { method: 'POST', body });
    const end = () => { clearInterval(clock); running = false; liveStation = ''; btn.disabled = false; paintStations(); tScore(); };
    if (token !== runToken) { end(); return; }
    if (!start.ok) { end(); tEvent({ type: 'done', crashed: true, detail: start.error || 'The tests could not be started.' }); return; }
    if (start.joined) feedLine(`<span class="m5-fi known">!</span><span>A run of ${start.file ? esc(stationOf.get(start.file)?.short || start.file) : 'all the checks'} was already going (maybe from the Classic view). Showing it.</span>`);
    const queue = []; let from = 0, finished = false;
    const poller = (async () => {
      while (!finished && token === runToken) {
        const r = await call(`/api/testing/run/${start.run}?since=${from}`);
        if (token !== runToken) break;
        if (!r.ok) { queue.push({ type: 'done', crashed: true, detail: `Lost contact with the test run (${r.error}). Run it again.` }); break; }
        queue.push(...r.events); from = r.next;
        if (r.done) break;
        await new Promise(res => setTimeout(res, 250));
      }
      finished = true;
    })();
    const switches = (e) => e.type === 'test' && stationOf.has(e.file) && e.file !== liveStation;
    while ((!finished || queue.length) && token === runToken) {
      if (!queue.length) { await new Promise(res => setTimeout(res, 40)); continue; }
      if (liveStation && switches(queue[0]) && performance.now() - since < pace(1500) && !calm()) { await new Promise(res => setTimeout(res, 60)); continue; }
      const limit = Math.max(1, Math.ceil(queue.length / 25));
      let n = 0;
      while (n < limit && n < queue.length && !(n > 0 && (switches(queue[n]) || queue[n].type === 'done'))) n += 1;
      const batch = queue.splice(0, n);
      running = !(batch.length === 1 && batch[0].type === 'done');     // the result card is drawn with the run over
      if (!running) end();
      batch.forEach(tEvent);
      await new Promise(res => setTimeout(res, 18));
    }
    await poller;
    if (running) end();
  });

  /* ================= MISSION 2: PAST THE WARDEN (one round) ================= */
  let photo = '';
  function drawPhotos(list) {
    const box = $('[data-m5g-photos]', game);
    if (!list.some(p => p.id === photo)) photo = (list.find(p => p.id === 'astronaut') || list[0] || {}).id || '';
    box.innerHTML = list.map(p => `<button type="button" class="m5g-photo${p.id === photo ? ' active' : ''}" aria-pressed="${p.id === photo}" data-photo="${esc(p.id)}">` +
      `<img src="${esc(p.image)}" alt=""><span>${esc(p.name)}</span></button>`).join('');
    $$('[data-photo]', box).forEach(b => b.addEventListener('click', () => {
      photo = b.dataset.photo;
      $$('[data-photo]', box).forEach(x => { const on = x === b; x.classList.toggle('active', on); x.setAttribute('aria-pressed', String(on)); });
    }));
  }
  const modeOf = seg($('[data-m5g-mode]', game)), fillOf = seg($('[data-m5g-fill]', game)), carrierOf = seg($('[data-m5g-carrier]', game));
  const sendForm = $('[data-m5g-send]', game);
  let busy = false;              // a request for a mission is on its way
  sendForm.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    if (busy) return;
    if (!sendForm.secret.value.trim()) { say('[data-m5g-send-status]', 'Write your secret letter first: you are Alice.', true); sendForm.secret.focus(); return; }
    if (!photo) { say('[data-m5g-send-status]', 'The photos are still loading.', true); return; }
    busy = true;
    say('[data-m5g-send-status]', 'Hiding your letter with the team\'s real code…');
    const btn = sendForm.querySelector('[type=submit]'); btn.disabled = true;
    const mine = epoch;
    const body = new FormData();
    body.append('photo', photo); body.append('mode', modeOf()); body.append('fill', fillOf());
    body.append('secret', sendForm.secret.value); body.append('password', sendForm.password.value);
    const fair = fairRematch; fairRematch = false;          // the rematch is against the same Wendy as round 1
    body.append('knows', settings.wendy === 'hard' && !fair ? '1' : '0');
    const r = await call('/api/testing/game/send', { method: 'POST', body });
    busy = false; btn.disabled = false;
    if (mine !== epoch || current !== 'watch' || !onMission()) { say('[data-m5g-send-status]', ''); return; }
    if (!r.ok) { say('[data-m5g-send-status]', r.error || 'The letter could not be sent.', true); return; }
    say('[data-m5g-send-status]', '');
    play(roundSteps(r), { real: took });
  });
  let fairRematch = false;
  $$('[data-m5g-example]', game).forEach(b => b.addEventListener('click', () => {
    const input = b.closest('form').querySelector('[data-m5g-letter]');
    input.value = 'Friday, 5pm, by the laundry door';
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.focus();
  }));

  const levelSay = { strong: 'There it is!', weak: 'Hmm…', none: 'Nothing here.' };
  function roundSteps(r) {
    const a = r.alice, w = r.wendy, b = r.bob, d = w.decision;
    const steps = [];
    const news = a.letter_bytes > new TextEncoder().encode(a.secret).length;
    const quality = a.psnr === null ? 'identical' : `${a.psnr} dB`;
    steps.push({ who: 'alice', title: 'You write your letter', ms: 3400,
      text: `Your secret: <q>${esc(a.secret)}</q>. ${news ? 'With ordinary prison news around it, the' : 'The'} letter is ${a.letter_bytes.toLocaleString()} bytes, ${pct(a.share)} of what this photo can hold${a.locked ? ', locked with your password' : ''}.`,
      stage: { board: 'photo', focus: 'alice', mood: { alice: 'busy' }, say: { alice: 'Dear Bob…' }, pic: { src: a.cover, cap: `Your ${a.photo.toLowerCase()} photo, before` },
        side: { paper: { label: 'Your letter to Bob', text: a.secret, note: news ? 'with ordinary prison news around it, to fill the photo' : '' },
          facts: [{ value: a.letter_bytes, label: 'bytes to hide' },
            { value: a.share > 0 && a.share < 0.005 ? 'under 1%' : Math.round(a.share * 100), fmt: (v) => `${Math.round(v)}%`, label: 'of what this photo can hold', bar: a.share }] } } });
    steps.push({ who: 'alice', title: 'You hide it in the photo', ms: 4200,
      text: a.format === 'JPEG'
        ? `JPEG mode re-compresses the photo and moves the frequency values that carry your letter (up to 4 in each 8 x 8 block) onto a grid, by up to 48: ${a.changed.toLocaleString()} of ${a.values.toLocaleString()} colour values differ from the original. Picture quality ${quality}.`
        : `${a.changed.toLocaleString()} of ${a.values.toLocaleString()} colour values changed, none by more than ${a.largest_change}. Picture quality ${quality}: above 40 dB nobody can see a difference.`,
      stage: { board: 'photo', focus: 'alice', mood: { alice: 'busy' }, say: { alice: 'Into the pixels it goes.' }, pic: { src: a.cover, over: a.changes, overMode: 'pulse', cap: a.changes_note },
        side: { facts: [{ value: a.changed, label: `of ${a.values.toLocaleString()} colour values changed` },
          ...(a.format === 'JPEG' ? [] : [{ value: a.largest_change, label: 'the largest change to any value' }]),
          ...(a.psnr === null ? [] : [{ value: a.psnr, fmt: (v) => v.toFixed(1), label: `dB picture quality${a.psnr >= 40 ? ' (above 40, nobody sees it)' : ''}` }])] } } });
    steps.push({ who: 'alice', title: 'It looks like an ordinary photo', ms: 3000,
      text: 'This is what you send. The letter is inside, and the photo looks the same.',
      stage: { board: 'photo', env: 'alice', focus: 'alice', mood: { alice: 'happy' }, say: { alice: 'Just a photo, officer.' }, pic: { src: a.stego, cap: 'After: your letter is inside' },
        side: { before: { src: a.cover, title: 'Before', cap: 'The original photo, to compare. Wendy does not have it.' } } } });
    steps.push({ who: 'wendy', title: w.knows_code ? 'Wendy inspects it, with the team\'s code in hand' : 'Wendy inspects it', ms: 3000,
      text: w.knows_code ? 'She can run the team\'s own reader on every letter (hard mode).' : 'She does not have the team\'s code: only the detectors published in the research.',
      stage: { board: 'photo', env: 'wendy', focus: 'wendy', mood: { wendy: 'busy' }, say: { wendy: w.knows_code ? 'I have their code.' : 'Every letter passes my desk.' }, pic: { src: a.stego, beam: true, cap: 'On Wendy\'s desk' } } });
    const inspect = steps.length;
    const meters = w.checks.filter(c => c.kind !== 'visual');
    const gauges = (upTo, now) => meters.map((c, k) => ({ name: c.title.replace(/ \(.*$/, '').replace(', read from the top-left', '').replace('Wendy has the team\'s code: she reads the public header', 'The team\'s header'),
      value: c.value ?? 0, level: c.level || (c.outcome === 'found' ? 'strong' : 'none'), flag: c.kind === 'detector' && c.value !== undefined ? undefined : (c.kind === 'detector' ? ({ strong: 'Strong sign', weak: 'Weak sign', none: 'No sign' }[c.level] || '') : (c.outcome === 'found' ? 'Found' : 'Not found')),
      shown: k <= upTo, now: k === now }));
    steps[inspect - 1].stage.gauges = gauges(-1, -1); steps[inspect - 1].stage.scale = w.scale;     // her instruments, still silent
    let m = -1;
    for (const c of w.checks) {
      if (c.kind === 'visual') {
        steps.push({ who: 'wendy', title: c.title.replace(/:.*$/, ''), badge: ['info', 'X-ray'], ms: 3600, text: esc(firstSentence(c.detail)), why: c.detail,
          stage: { board: 'photo', env: 'wendy', focus: 'wendy', mood: { wendy: 'busy' }, say: { wendy: 'Let me look closer.' }, gauges: gauges(m, -1), scale: w.scale,
            pic: { src: a.stego, over: c.image, overMode: 'show', cap: c.title } } });
      } else {
        m += 1;
        const level = c.level || (c.outcome === 'found' ? 'strong' : 'none');
        const badge = c.kind === 'known' ? (c.outcome === 'found' ? ['bad', 'Found'] : ['ok', 'Not found']) : [BADGE[level][0], `${BADGE[level][1]}${c.value !== undefined ? ` · ${c.value}` : ''}`];
        steps.push({ who: 'wendy', title: c.title, badge, ms: 3000, text: esc(firstSentence(c.detail)), why: c.detail,
          stage: { board: 'photo', env: 'wendy', focus: 'wendy', mood: { wendy: level === 'strong' ? 'alert' : 'busy' }, say: { wendy: levelSay[level] }, gauges: gauges(m, m), scale: w.scale,
            pic: { src: a.stego, beam: true, cap: 'On Wendy\'s desk' } } });
      }
    }
    const stamp = { held: { kind: 'held', text: 'Held' }, suspicious: { kind: 'maybe', text: 'Suspicious' }, passed: { kind: 'passed', text: 'Passed' } }[d.outcome];
    const all = gauges(meters.length, -1);
    steps.push({ who: 'wendy', title: `Wendy decides: ${d.title.toLowerCase()}`, ms: 3400, cls: `decision ${d.outcome}`,
      badge: [d.outcome === 'held' ? 'bad' : d.outcome === 'suspicious' ? 'warn' : 'ok', stamp.text], text: esc(d.detail),
      stage: { board: 'photo', env: 'wendy', stamp, focus: 'wendy', gauges: all, scale: w.scale, fx: d.outcome === 'held' ? 'shake' : '',
        mood: { wendy: d.outcome === 'held' ? 'happy' : d.outcome === 'suspicious' ? 'alert' : 'idle', alice: d.outcome === 'held' ? 'sad' : 'idle' },
        say: { wendy: d.outcome === 'held' ? 'This one stays here.' : d.outcome === 'suspicious' ? 'I am watching you two.' : 'Fine. Deliver it.' }, pic: { src: a.stego, cap: 'On Wendy\'s desk' } } });
    if (b.outcome === 'never') {
      steps.push({ who: 'bob', title: 'Bob waits for a letter that never comes', badge: ['bad', 'Not delivered'], ms: 3000, text: esc(b.detail),
        stage: { board: 'photo', env: 'wendy', stamp, focus: 'bob', mood: { bob: 'sad', wendy: 'happy', alice: 'sad' }, say: { bob: 'No letter today…' }, gauges: all, scale: w.scale, pic: { src: a.stego, cap: 'Still on Wendy\'s desk' } } });
    } else {
      steps.push({ who: 'bob', title: b.outcome === 'read' ? 'Bob opens the letter and reads your secret' : 'Bob opens the letter', ms: 3400,
        badge: b.outcome === 'read' ? ['ok', 'Read'] : ['bad', 'Not read'],
        text: b.outcome === 'read' ? `<q>${esc(b.secret)}</q>. ${b.secret === a.secret ? 'Exactly what you wrote.' : esc(b.detail)}` : esc(b.detail),
        stage: { board: 'photo', env: 'bob', envOpen: true, stamp, focus: 'bob', mood: { bob: b.outcome === 'read' ? 'happy' : 'sad' }, say: { bob: b.outcome === 'read' ? clip(b.secret, 38) : 'I cannot read this.' }, gauges: all, scale: w.scale, pic: { src: a.stego, cap: 'Bob\'s copy' } } });
    }
    const won = r.winner === 'alice';
    const label = `${a.photo}, ${a.format === 'JPEG' ? 'JPEG' : a.mode_id === 'safe' ? 'safe ±1' : 'flips'}, ${pct(a.share)} full`;
    const readings = meters.filter(c => c.kind === 'detector' && c.value !== undefined).map(c => [c.title.replace(/ analysis.*$/, '').replace('Sample pair', 'SPA').replace('Weighted stego', 'WS'), c.value]);
    const round = { photo: a.photo, share: a.share, secret: a.secret, mode: a.mode_id, readings, outcome: stamp.text, hard: w.knows_code };
    // The rematch: the same photo, the same letter, as full, against the same Wendy, but hidden with the trick.
    const before1 = lastRound && lastRound.mode === 'flips' && a.mode_id === 'safe' && lastRound.photo === a.photo && lastRound.secret === a.secret
      && Math.abs(lastRound.share - a.share) < 0.02 && lastRound.hard === w.knows_code ? lastRound : null;
    const compare = before1 ? '<table class="m5g-compare"><tr><th></th>' + readings.map(([n]) => `<th>${esc(n)}</th>`).join('') + '<th>Wendy</th></tr>' +
      `<tr><td>Round 1, flips</td>${before1.readings.map(([, v]) => `<td>${v}</td>`).join('')}<td><b>${esc(before1.outcome)}</b></td></tr>` +
      `<tr><td>Rematch, safe ±1</td>${readings.map(([, v]) => `<td>${v}</td>`).join('')}<td><b>${esc(stamp.text)}</b></td></tr></table>` : '';
    const tip = won ? null : a.mode_id === 'flips' && !w.knows_code ? { label: 'Try again with safe ±1', primary: true, run: () => rematch() } : null;
    const res = resultStep('watch', { title: won ? 'Point for you and Bob' : 'Point for Wendy', cls: won ? 'win' : 'lose', badge: won ? ['ok', '+1 Alice & Bob'] : ['bad', '+1 Wendy'],
      text: won ? 'The letter got through: nothing Wendy saw was enough to suspect it.'
        : d.outcome === 'suspicious' ? 'Bob got the letter, but Wendy is now suspicious, and in the prisoners\' problem that is enough: she can separate you.'
        : w.knows_code ? 'With the team\'s code, Wendy reads the public header: every letter is caught, even when locked. Hiding must not depend on keeping the method secret.'
        : a.format === 'JPEG' ? 'The JPEG mode survives chat apps, but it changes the picture too much: easy to catch.' : 'Wendy\'s detectors saw the hiding.',
      again: 'Send another letter', extra: tip ? [tip] : [], media: compare,
      stage: { board: 'photo', env: b.outcome === 'never' ? 'wendy' : 'bob', envOpen: b.outcome !== 'never', stamp, gauges: all, scale: w.scale, fx: won ? 'confetti' : '',
        mood: won ? { alice: 'happy', bob: 'happy', wendy: 'sad' } : { alice: 'sad', bob: 'sad', wendy: 'happy' },
        say: won ? { alice: 'Yes!', bob: clip(b.secret || '', 30) } : { wendy: 'I win this round.' }, pic: { src: a.stego, cap: label } } });
    if (tip) res.actions = [tip, ...res.actions.filter(x => x !== tip).map(x => ({ ...x, primary: false }))];
    const base = res.enter;
    res.enter = () => {
      point(won ? 'alice' : 'wendy');
      lastLetter = { file: a.file, thumb: a.stego, format: a.format, held: d.outcome === 'held', wiped: false };
      if (won) { base(); badge('passed'); if (before1 && before1.outcome !== 'Passed' && a.share > 0.9) badge('rematch'); }
      else badge(w.knows_code && d.outcome === 'held' ? 'header' : 'caught');
      lastRound = round;
    };
    steps.push(res);
    return steps;
  }
  function rematch() {                        // the same letter again, hidden with the trick, as full as it gets
    openMission('watch');
    pick('[data-m5g-mode]', 'safe'); pick('[data-m5g-fill]', 'full');
    fairRematch = Boolean(lastRound && !lastRound.hard);
    if (sendForm.secret.value.trim()) sendForm.requestSubmit();
    else { say('[data-m5g-send-status]', 'Write your secret letter first: you are Alice.', true); sendForm.secret.focus(); }
  }

  /* a picture or a text of your own: every check of the classic "Detect it" part, as Wendy's steps */
  let ownUrl = '';               // the address of the player's own picture, while it is on the stage
  const dropOwn = () => { if (ownUrl) { URL.revokeObjectURL(ownUrl); ownUrl = ''; } };
  async function ownCheck(kind) {
    if (busy) return;
    const body = new FormData();
    let src = '', text = '';
    if (kind === 'picture') {
      const file = $('[data-m5g-own-image]', game).files[0];
      if (!file) { say('[data-m5g-own-status]', 'Choose a picture first.', true); return; }
      body.append('image', file);
      const original = $('[data-m5g-own-original]', game).files[0];
      if (original) body.append('original', original);
      dropOwn();
      ownUrl = src = URL.createObjectURL(file);
    } else {
      text = $('[data-m5g-own-textarea]', game).value;
      if (!text) { say('[data-m5g-own-status]', 'Paste a text first.', true); return; }
      body.append('text', text);
    }
    busy = true; say('[data-m5g-own-status]', 'Wendy is looking at it…');
    const mine = epoch;
    const r = await call(kind === 'picture' ? '/api/testing/detect/picture' : '/api/testing/detect/text', { method: 'POST', body });
    busy = false;
    if (mine !== epoch || current !== 'watch' || !onMission()) { say('[data-m5g-own-status]', ''); dropOwn(); return; }
    if (!r.ok) { say('[data-m5g-own-status]', r.error || 'The check failed.', true); dropOwn(); return; }
    say('[data-m5g-own-status]', '');
    const base = kind === 'picture' ? { src } : { sentence: { text: clip(text.replace(/[​-‏⁠-⁤﻿]/g, ''), 180), hidden: 0 } };
    if (kind === 'text') base.sentence.hidden = text.length - text.replace(/[​-‏⁠-⁤﻿]/g, '').length;
    const steps = r.steps.map(s => {
      const badge = s.kind === 'detector' ? [BADGE[s.level][0], `${BADGE[s.level][1]}${s.value !== undefined ? ` · ${s.value}` : ''}`] : s.kind === 'known' ? BADGE[s.outcome]
        : s.kind === 'visual' ? ['info', 'X-ray'] : s.kind === 'estimate' ? ['info', s.value || 'No estimate'] : null;
      const hit = s.level === 'strong' || s.outcome === 'found';
      return { who: s.kind === 'info' ? 'note' : 'wendy', title: s.title, badge, ms: 3000, text: esc(firstSentence(s.detail)), why: s.detail,
        stage: { board: 'photo', env: 'wendy', focus: 'wendy', mood: { wendy: hit ? 'alert' : 'busy' }, say: { wendy: hit ? 'There it is!' : s.level === 'weak' ? 'Hmm…' : 'Let me see.' },
          pic: { ...base, ...(s.image && kind === 'picture' ? { over: s.image, overMode: 'show' } : { beam: kind === 'picture' }), cap: s.title } } };
    });
    const v = r.verdict, bad = ['found', 'likely'].includes(v.outcome), stamp = bad ? { kind: 'held', text: 'Held' } : v.outcome === 'possible' ? { kind: 'maybe', text: 'Suspicious' } : { kind: 'passed', text: 'Passed' };
    steps.push({ who: 'wendy', title: `Wendy decides: ${v.title}`, badge: [bad ? 'bad' : v.outcome === 'possible' ? 'warn' : 'ok', stamp.text], text: esc(v.detail), cls: 'result',
      stage: { board: 'photo', env: 'wendy', stamp, focus: 'wendy', mood: { wendy: bad ? 'happy' : 'idle' }, say: { wendy: bad ? 'This one stays here.' : 'Nothing I can hold.' }, pic: { ...base, cap: 'Your own letter' }, fx: bad ? 'shake' : '' },
      actions: [{ label: 'Back to the mission', primary: true, run: () => openMission('watch') }, { label: 'Missions', run: () => show('map') }] });
    play(steps);
  }
  $('[data-m5g-own-picture]', game).addEventListener('click', () => ownCheck('picture'));
  $('[data-m5g-own-text]', game).addEventListener('click', () => ownCheck('text'));

  /* ================= MISSION 3: WENDY'S SCISSORS (damage test, and the wipe) ================= */
  const damageForm = $('[data-m5g-damage]', game);
  const TOOLS = ['', 'save', 'undo', 'bright', 'crop', 'rotate', 'shrink', 'jpeg'];
  damageForm.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    if (busy) return;
    if (!damageForm.message.value.trim()) { say('[data-m5g-damage-status]', 'Write your secret letter first: you are Alice.', true); damageForm.message.focus(); return; }
    busy = true; say('[data-m5g-damage-status]', 'You hide your letter, then Wendy gets to work…');
    const btn = damageForm.querySelector('[type=submit]'); btn.disabled = true;
    const mine = epoch;
    const body = new FormData(damageForm); body.append('carrier', carrierOf()); body.append('pictures', '1');
    const r = await call('/api/testing/demo/damage', { method: 'POST', body });
    busy = false; btn.disabled = false;
    if (mine !== epoch || current !== 'change' || !onMission()) { say('[data-m5g-damage-status]', ''); return; }
    if (!r.ok) { say('[data-m5g-damage-status]', r.error, true); return; }
    say('[data-m5g-damage-status]', '');
    const secret = damageForm.message.value.trim();
    const steps = [];
    let wrong = 0, blocked = 0, k = 0;
    const view = (s, extra = {}) => (s.image ? { src: s.image, ...extra } : { sentence: { text: s.text || '', hidden: s.hidden || 0 }, ...extra });
    const tools = r.steps.filter(s => s.kind === 'damage'), first = r.steps.find(s => s.kind === 'setup');
    const list = (upTo) => tools.map((t, i) => ({ name: t.title, shown: i <= upTo, now: i === upTo,
      flag: { same: 'Bob reads it', rejected: 'Bob refuses it', wrong: 'WRONG letter' }[t.outcome] || t.outcome,
      level: { same: 'none', rejected: 'weak', wrong: 'strong' }[t.outcome] || 'none' }));
    for (const s of r.steps) {
      if (s.kind === 'setup') {
        steps.push({ who: 'alice', title: 'You hide your letter', ms: 3400, text: esc(s.detail || ''),
          stage: { board: 'photo', env: 'alice', focus: 'alice', mood: { alice: 'busy' }, say: { alice: clip(secret, 38) }, pic: view(s, { cap: s.image ? 'The Ocean picture, with your letter inside' : 'The sentence, with your letter inside' }),
            side: { paper: { label: 'Your letter to Bob', text: secret, note: damageForm.password.value ? 'locked with your password' : 'no password' } } } });
        steps.push({ who: 'wendy', title: 'Wendy takes out her tools', ms: 2600, text: 'She will change the letter in several ways and send each copy on to Bob.',
          stage: { board: 'photo', env: 'wendy', focus: 'wendy', mood: { wendy: 'happy' }, say: { wendy: 'Let me improve this.' }, pic: view(s, { cap: 'On Wendy\'s desk' }), gauges: list(-1) } });
      } else if (s.kind === 'damage') {
        if (s.outcome === 'wrong') wrong += 1;
        if (s.outcome === 'rejected') blocked += 1;
        const mood = s.outcome === 'same' ? 'happy' : s.outcome === 'wrong' ? 'sad' : 'alert';
        steps.push({ who: 'wendy', title: `Wendy: ${s.title.charAt(0).toLowerCase()}${s.title.slice(1)}`, badge: BADGE[s.outcome] || ['info', s.outcome], ms: 3000,
          text: `${esc(s.what || '')} ${s.outcome === 'same' ? 'Bob still reads your letter.' : s.outcome === 'rejected' ? 'Bob gets a clear error, not a wrong letter.' : s.outcome === 'wrong' ? 'Bob reads something else!' : ''}`, why: s.detail,
          stage: { board: 'photo', env: 'bob', envOpen: s.outcome === 'same', focus: 'bob', mood: { bob: mood, wendy: 'busy' }, fx: s.outcome === 'wrong' ? 'shake' : '',
            say: { wendy: clip(s.title, 34), bob: s.outcome === 'same' ? clip(secret, 30) : s.outcome === 'rejected' ? 'Damaged. I refuse it.' : s.outcome === 'wrong' ? 'What does this mean?' : '…' },
            pic: view(s, { cap: s.title, tool: s.image ? TOOLS[k] || '' : 'type' }), gauges: list(k) } });
        k += 1;
      } else if (s.kind === 'verdict') {
        const draw = !wrong && blocked > 0;
        const res = resultStep('change', { who: 'bob', cls: wrong ? 'lose' : draw ? '' : 'win', badge: wrong ? ['bad', '+1 Wendy'] : draw ? ['info', 'Draw'] : ['ok', '+1 Alice & Bob'],
          title: wrong ? 'Wendy fooled Bob' : draw ? `Draw: Wendy stopped ${plural(blocked, 'letter')}, but never fooled Bob` : 'Bob read every changed letter',
          text: esc(s.detail || s.title), again: 'Try another letter',
          stage: { board: 'photo', env: 'bob', focus: 'bob', mood: { bob: wrong ? 'sad' : 'happy', wendy: wrong ? 'happy' : 'sad', alice: wrong ? 'sad' : 'happy' }, say: { bob: wrong ? 'She fooled me.' : 'She cannot fool me.' }, fx: wrong ? 'shake' : 'confetti',
            pic: first ? view(first, { cap: 'Your letter, and everything Wendy tried' }) : null, gauges: list(tools.length) } });
        const base = res.enter;
        res.enter = () => { point(wrong ? 'wendy' : blocked ? 'draw' : 'alice'); if (!wrong) { base(); badge('draw'); } };
        steps.push(res);
      }
    }
    play(steps, { real: took });
  });

  $('[data-m5g-wipe]', game).addEventListener('click', async () => {
    if (busy) return;
    if (!lastLetter) { say('[data-m5g-damage-status]', 'Send a letter in mission 2 first, then Wendy can wipe it.', true); return; }
    busy = true; say('[data-m5g-damage-status]', 'Wendy wipes every last bit…');
    const letter = lastLetter, mine = epoch;
    const blob = await (await fetch(letter.file)).blob();
    const body = new FormData(); body.append('image', blob, letter.format === 'JPEG' ? 'letter.jpg' : 'letter.png');
    const r = await call('/api/testing/wipe/picture', { method: 'POST', body });
    busy = false;
    if (mine !== epoch || current !== 'change' || !onMission()) { say('[data-m5g-damage-status]', ''); return; }
    if (!r.ok) { say('[data-m5g-damage-status]', r.error, true); return; }
    say('[data-m5g-damage-status]', '');
    const [info, reader, price] = r.steps;
    const gone = reader.outcome === 'gone', whatIf = letter.held || letter.wiped;
    play([
      { who: 'wendy', title: letter.held ? 'What if Wendy could not tell? She would wipe every last bit' : 'Wendy cannot tell, so she wipes every last bit', ms: 3400,
        text: 'She gives every colour value of your last letter a random last bit. Nobody can see the change.',
        stage: { board: 'photo', env: 'wendy', focus: 'wendy', mood: { wendy: 'busy' }, say: { wendy: 'Just in case.' }, pic: { src: letter.thumb || letter.file, beam: true, cap: 'Your last letter, on Wendy\'s desk' } } },
      { who: 'wendy', title: info.title, ms: 3600, text: esc(info.detail),
        stage: { board: 'photo', env: 'w-b', focus: 'wendy', mood: { wendy: 'happy' }, say: { wendy: 'Clean now.' }, pic: { src: r.image, cap: 'The wiped letter: it looks the same' },
          side: { before: { src: letter.thumb || letter.file, title: 'Before the wipe', cap: 'Your letter was inside.' } } } },
      { who: 'bob', title: gone ? 'Bob opens it: the letter is empty' : 'Bob opens it: the letter survived', badge: whatIf ? ['info', 'No point: already played'] : gone ? ['bad', '+1 Wendy'] : ['ok', '+1 Alice & Bob'],
        text: esc(reader.detail), why: price ? price.detail : '', cls: `result ${gone ? 'lose' : 'win'}`,
        stage: { board: 'photo', env: 'bob', envOpen: true, focus: 'bob', mood: { bob: gone ? 'sad' : 'happy', wendy: gone ? 'happy' : 'sad' }, say: { bob: gone ? 'It is empty…' : 'Still here!' }, pic: { src: r.image, cap: 'Bob\'s copy' }, fx: gone ? 'shake' : 'confetti' },
        enter: () => { if (gone) badge('wiped'); if (!whatIf && ['gone', 'found'].includes(reader.outcome)) { letter.wiped = true; point(gone ? 'wendy' : 'alice'); } },
        actions: [{ label: 'Back to the mission', primary: true, run: () => openMission('change') }, { label: 'Missions', run: () => show('map') }] },
    ]);
  });

  /* ================= MISSION 4: THE FORGED LETTER (the birthday attack on your letter) ================= */
  const forgeForm = $('[data-m5g-forge-form]', game);
  forgeForm.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    if (busy) return;
    if (!forgeForm.message.value.trim()) { say('[data-m5g-forge-status]', 'Write your letter first: you are Alice.', true); forgeForm.message.focus(); return; }
    busy = true; say('[data-m5g-forge-status]', 'Wendy is searching for a fake with the same check value…');
    const btn = $('[data-m5g-forge]', game); btn.disabled = true;
    const mine = epoch;
    const r = await call('/api/testing/demo/birthday', { method: 'POST', body: new FormData(forgeForm) });
    busy = false; btn.disabled = false;
    if (mine !== epoch || current !== 'forge' || !onMission()) { say('[data-m5g-forge-status]', ''); return; }
    if (!r.ok) { say('[data-m5g-forge-status]', r.error || 'The attack could not run.', true); return; }
    say('[data-m5g-forge-status]', '');
    const [two, storeStep, found, text, picture, locked, verdict] = r.steps;
    const L = (x) => ({ yours: r.letter, fake: r.fake, count: 0, ...x });
    const fooled = [text, picture].filter(s => s.outcome === 'accepted').length, defended = locked.outcome === 'rejected';
    const steps = [
      { who: 'wendy', title: 'Wendy writes a fake letter, exactly as long as yours', ms: 3600, text: 'Each letter then gets a random 8-character reference code at the end, so there are billions of versions of each.',
        stage: { board: 'letters', env: 'wendy', focus: 'wendy', mood: { wendy: 'busy' }, say: { wendy: 'Same length. Nobody will notice.' }, letters: L({}) } },
      { who: 'wendy', title: storeStep.title.replace('the harmless message', 'your letter'), ms: 3800, text: 'Then she tries versions of her fake until one lands on a check value she has stored.', why: storeStep.detail,
        stage: { board: 'letters', env: 'wendy', focus: 'wendy', mood: { wendy: 'busy' }, say: { wendy: 'Counting…' }, letters: L({ count: 131072 }) } },
      { who: 'wendy', title: found.title, badge: ['warn', 'Collision'], ms: 4000, text: `Two different letters with the same CRC-32, after ${r.tries.toLocaleString()} checksums instead of 4.3 billion.`, media: `<p class="m5-detail">${esc(found.detail)}</p>`,
        stage: { board: 'letters', env: 'wendy', focus: 'wendy', mood: { wendy: 'happy' }, say: { wendy: 'Got one!' }, letters: L({ count: r.tries, crc: r.crc32 }), fx: 'flash' } },
      { who: 'bob', title: 'In a sentence, without a password: Wendy swaps your letter for her fake', badge: text.outcome === 'accepted' ? ['bad', 'Bob accepts the fake'] : ['ok', 'Bob refuses it'], ms: 4200,
        text: esc(text.what || ''), media: `<p class="m5-detail">${esc(text.detail)}</p>`,
        stage: { board: 'letters', env: 'bob', envOpen: true, focus: 'bob', mood: { bob: text.outcome === 'accepted' ? 'sad' : 'happy', wendy: 'happy' }, say: { bob: text.outcome === 'accepted' ? clip(r.fake, 34) : 'This was changed.' }, letters: L({ count: r.tries, crc: r.crc32, swapped: true }), fx: text.outcome === 'accepted' ? 'shake' : '' } },
      { who: 'bob', title: 'In a picture, without a password: the same swap', badge: picture.outcome === 'accepted' ? ['bad', 'Bob accepts the fake'] : ['ok', 'Bob refuses it'], ms: 3800,
        text: esc(picture.what || ''), media: `<p class="m5-detail">${esc(picture.detail)}</p>`,
        stage: { board: 'letters', env: 'bob', envOpen: true, focus: 'bob', mood: { bob: picture.outcome === 'accepted' ? 'sad' : 'happy', wendy: 'happy' }, say: { bob: picture.outcome === 'accepted' ? clip(r.fake, 34) : 'This was changed.' }, letters: L({ count: r.tries, crc: r.crc32, swapped: true }) } },
      { who: 'bob', title: 'With a password, Wendy changes one character', badge: defended ? ['ok', 'Bob refuses it'] : ['bad', 'Bob accepts the fake'], ms: 4000,
        text: esc(locked.what || ''), media: `<p class="m5-detail">${esc(locked.detail)}</p>`,
        stage: { board: 'letters', env: 'bob', focus: 'bob', mood: { bob: defended ? 'happy' : 'sad', wendy: defended ? 'sad' : 'happy' }, say: { bob: defended ? 'Changed! I refuse it.' : '…' }, letters: L({ count: r.tries, crc: r.crc32, locked: true }) } },
    ];
    const res = resultStep('forge', { title: 'Always lock your letters with a password', cls: fooled && defended ? '' : fooled ? 'lose' : 'win',
      badge: fooled || defended ? ['info', `${fooled ? '+1 Wendy' : ''}${fooled && defended ? ' · ' : ''}${defended ? '+1 Alice & Bob' : ''}`] : null,
      text: `${esc(verdict.title)}. ${esc(verdict.detail)}`, again: 'Forge another letter',
      stage: { board: 'letters', env: 'bob', mood: { alice: 'busy', bob: 'busy', wendy: 'busy' }, say: { alice: 'Next time: a password.' }, letters: L({ count: r.tries, crc: r.crc32, locked: true }) } });
    const base = res.enter;
    res.enter = () => {
      if (fooled) { point('wendy'); badge('forged'); }
      if (defended) { point('alice'); badge('locked'); }
      base();
    };
    play([...steps, res], { real: took });
  });

  /* ================= MISSION 5: ALICE'S TRICK (safe ±1) ================= */
  function drawTrickBars() {
    const h = results.hardening, box = $('[data-m5g-trick-bars]', game);
    if (!h) { box.innerHTML = ''; return; }
    const bar = (cls, label, v) => `<div class="m5-barrow ${cls}"><span class="m5-barlabel">${label}</span><div class="m5-bartrack"><i data-w="${Math.max(0, Math.min(1, v)) * 100}%" style="width:0%"></i><b class="m5-guess" aria-hidden="true"></b></div><em>${v.toFixed(2)}</em></div>`;
    box.innerHTML = h.detectors.map(d => `<div class="m5-bargroup"><span class="m5-barname">Wendy's ${esc(d.name)}</span>${bar('flip', 'Flips', d.flips)}${bar('safe', 'Safe ±1', d.safe)}</div>`).join('');
  }
  $('[data-m5g-trick-start]', game).addEventListener('click', () => {
    const h = results && results.hardening;
    const best = (k) => (h ? Math.max(...h.detectors.map(d => d[k])).toFixed(2) : '');
    const steps = [
      { who: 'wendy', title: 'What Wendy looks for', ms: 4200, text: 'Flipping the last bit moves a value only inside its pair: 100 ↔ 101, never 101 → 102. RS, SPA and WS measure exactly that.',
        stage: { board: 'line', focus: 'wendy', mood: { wendy: 'busy' }, say: { wendy: 'Values that only hop inside pairs…' }, line: { mode: 'flip' } } },
      { who: 'alice', title: 'The trick: add or subtract 1 at random', ms: 4200, text: 'The last bit still changes, so Bob reads the same letter and the picture quality is the same. But the pairs are gone.',
        stage: { board: 'line', focus: 'alice', mood: { alice: 'happy' }, say: { alice: 'Sometimes up, sometimes down.' }, line: { mode: 'pm' } } },
      { who: 'bob', title: 'One catch: Bob must still find the letter', ms: 4600,
        text: `Bob's reader picks the busy 8 × 8 tiles from the top 7 bits, and a ±1 that is not a flip changes them. So before sending, the few changes that would move a tile are turned back into flips${h ? ` (about ${(h.turned_back * 100).toFixed(1)}% of the changes on the test photos)` : ''}.`,
        stage: { board: 'line', focus: 'bob', mood: { bob: 'happy' }, say: { bob: 'Same reader, same tiles.' }, line: { mode: 'pm' } } },
      { who: 'wendy', title: 'Wendy\'s detectors before the trick', ms: 3800, text: `Detection on real photos with a nearly full letter (1.0 = always caught, 0.5 = guessing): up to ${best('flips')} with flips.`,
        stage: { board: 'line', focus: 'wendy', mood: { wendy: 'happy' }, say: { wendy: 'I catch most of them.' }, line: { mode: 'still', bars: 'flips' } } },
      { who: 'alice', title: 'And after the trick: guessing', badge: ['ok', `${best('flips')} → ${best('safe')}`], ms: 4200,
        text: `With safe ±1 her best classic detector reads ${best('safe')}${h ? `, and Bob still reads every letter: ${h.refused_safe} of ${h.pictures} test photos failed` : ''}.` +
          (h && h.rich_model ? ` It does not beat everything: a learned rich model still reaches ${h.rich_model.auc.toFixed(2)}.` : ''),
        stage: { board: 'line', focus: 'alice', mood: { alice: 'happy', wendy: 'sad' }, say: { wendy: 'I am only guessing now.' }, line: { mode: 'still', bars: 'safe' }, fx: 'confetti' } },
    ];
    steps.push(resultStep('trick', { who: 'alice', title: 'Now win the rematch', cls: 'win', text: 'Send your letter again, as full as it gets, hidden with the trick.',
      extra: [{ label: 'Rematch with the trick', primary: true, run: () => rematch() }], again: 'Show the trick again',
      stage: { board: 'line', mood: { alice: 'happy', bob: 'happy' }, say: { alice: 'Let me try that on Wendy.' }, line: { mode: 'pm', bars: 'safe' } } }));
    const last = steps[steps.length - 1];
    last.actions = [last.actions.find(a => a.label === 'Rematch with the trick'), ...last.actions.filter(a => a.label !== 'Rematch with the trick').map(a => ({ ...a, primary: false }))];
    play(steps);
  });

  /* ================= MISSION 6: FINAL SCORE (who wins, the numbers, the charts) ================= */
  function drawEvidence() {
    const tile = (t) => `<div class="m5-tile"><b>${esc(t.value)}</b><span>${esc(t.label)}</span>${t.note ? `<small>${esc(t.note)}</small>` : ''}</div>`;
    $('[data-m5g-tiles]', game).innerHTML = [{ value: String(results.tests), label: 'automated tests', note: 'on the team\'s real code, the real website and the experiments' }, ...results.numbers].map(tile).join('');
    const box = $('[data-m5g-chart-choice]', game);
    const showChart = (file) => {
      const c = results.charts.find(x => x.file === file);
      $('[data-m5g-chart]', game).innerHTML = c ? `<figcaption>${esc(c.caption)}</figcaption><a href="/member5/results/${esc(c.file)}" target="_blank" rel="noopener"><img src="/member5/results/${esc(c.file)}" alt="${esc(c.caption)}" loading="lazy"></a>` : '';
    };
    box.innerHTML = results.charts.map((c, i) => `<button type="button" class="m5-chip${i ? '' : ' active'}" aria-pressed="${!i}" data-value="${esc(c.file)}">${esc(c.short || c.caption)}</button>`).join('');
    $$('button', box).forEach(b => b.addEventListener('click', () => {
      $$('button', box).forEach(x => { const on = x === b; x.classList.toggle('active', on); x.setAttribute('aria-pressed', String(on)); });
      showChart(b.dataset.value);
    }));
    if (results.charts.length) showChart(results.charts[0].file);
  }
  $('[data-m5g-final-start]', game).addEventListener('click', () => {
    if (!results) return;
    const n = Object.fromEntries((results.numbers || []).map(x => [x.key, x]));
    const h = results.hardening;
    const best = (k) => (h ? Math.max(...h.detectors.map(d => d[k])).toFixed(2) : null);
    const rowsW = [
      ['Wendy watches; you flip the last bit (PNG, nearly full)', 'wendy', 'Wendy, partly', 'Watches · PNG, flips',
        n.caught ? `With few false alarms she catches ${n.caught.value} of the photos${best('flips') ? `; shown one clean and one hiding photo, she picks the right one ${Math.round(best('flips') * 100)}% of the time` : ''}.` : ''],
      ['Wendy watches; you use safe ±1', 'alice', 'You and Bob, mostly', 'Watches · PNG, safe ±1', best('safe') ? `RS, SPA and WS score ${best('safe')} at best, which is guessing` +
        (h.rich_model ? `; a learned rich model does better (${h.rich_model.auc.toFixed(2)}): if Wendy accepts suspecting 5% of clean photos by mistake, it catches about ${pct(h.rich_model.caught)} of the letters.` : '.') : ''],
      ['Wendy watches; you use the JPEG WhatsApp-safe mode', 'wendy', 'Wendy', 'Watches · JPEG mode', n.jpeg ? `${n.jpeg.value} caught with a 10-byte letter (JPEG against PNG).` : ''],
      ['Wendy has the team\'s code', 'wendy', 'Wendy', 'Has the team\'s code', n.header ? `${n.header.value} letters given away by the public header, even locked.` : ''],
      ['Wendy changes the letter (re-save, crop, resize, retype)', 'draw', 'Draw', 'Changes the letter', 'She can stop a letter, but Bob never reads a wrong one.'],
      ['Wendy wipes every last bit', 'wendy', 'Wendy', 'Wipes every last bit', 'Every PNG letter is destroyed, invisibly; the JPEG mode survives it.'],
      ['Wendy forges a letter; no password', 'wendy', 'Wendy', 'Forges · no password', n.swap ? `The fake is ${n.swap.value.toLowerCase()} with no error (the birthday attack on the 32-bit CRC).` : ''],
      ['Wendy forges a letter; password on', 'alice', 'You and Bob', 'Forges · password on', 'AES-GCM refuses any changed letter.'],
    ];
    const board = rowsW.map(([, side, who, short]) => ({ label: short, who: side, text: who }));
    const tally = { ab: 0, w: 0, top: rowsW.length, rows: board };
    const steps = rowsW.map(([what, side, who, , why], k) => {
      if (side === 'alice') tally.ab += 1; else if (side === 'wendy') tally.w += 1;
      return { who: side === 'alice' ? 'alice' : side === 'wendy' ? 'wendy' : 'note', title: what, badge: [side === 'alice' ? 'ok' : side === 'wendy' ? 'bad' : 'info', who], text: esc(why), ms: 3000,
        stage: { board: 'tally', tally: { ...tally, upTo: k, now: k }, focus: side === 'draw' ? '' : side, mood: { [side === 'alice' ? 'alice' : 'wendy']: 'happy', ...(side === 'alice' ? { bob: 'happy' } : {}) },
          say: side === 'alice' ? { alice: 'Ours.' } : side === 'wendy' ? { wendy: k === 0 ? 'Mine, mostly.' : 'Mine.' } : { bob: 'A draw.' } } };
    });
    const mine = score.n ? `Your own game: you and Bob ${score.ab}, Wendy ${score.w}.` : 'Play missions 2 to 4 to add your own score.';
    steps.push(resultStep('final', { title: `Wendy wins ${tally.w} of ${rowsW.length} situations, you and Bob ${tally.ab}`, cls: '',
      text: `${esc(mine)} The lesson: lock every letter with a password, use safe ±1, and send PNG as a file. The numbers and charts behind every row are below.`,
      again: 'Show it again', stage: { board: 'tally', tally: { ...tally, upTo: rowsW.length, now: -1 }, mood: { alice: 'busy', bob: 'busy', wendy: 'happy' }, say: { alice: 'Password. Safe ±1. PNG as a file.' } } }));
    const last = steps[steps.length - 1], base = last.enter;
    last.enter = () => { base(); $('[data-m5g-evidence]', game).hidden = false; };
    play(steps);
  });

  /* ================= START, RESET, SIGN OUT ================= */
  function resetGame() {
    stopPlayer(); epoch += 1; runToken += 1;
    score.ab = 0; score.w = 0; score.n = 0; store.set('m5g_score', {});
    $('[data-m5g-score-ab]', game).textContent = '0'; $('[data-m5g-score-w]', game).textContent = '0';
    done.clear(); store.set('m5g_done', []);
    badges.clear(); store.set('m5g_badges', []); lastRound = null; fairRematch = false;
    $$('form', game).forEach(f => f.reset());
    $('[data-m5g-own-textarea]', game).value = '';
    ['[data-m5g-send-status]', '[data-m5g-own-status]', '[data-m5g-damage-status]', '[data-m5g-forge-status]', '[data-m5g-run-status]'].forEach(s => { $(s, game).textContent = ''; });
    $$('[data-m5g-send] [type=submit], [data-m5g-damage] [type=submit], [data-m5g-forge]', game).forEach(b => { b.disabled = false; });
    lastLetter = null; shared = ''; busy = false; current = ''; unseen = false; dropOwn();
    clearInterval(clock); counts = {}; expected = 0; picked = ''; liveStation = ''; running = false; lastDone = null;
    $('[data-m5g-t-time]', game).textContent = '–';
    if (stations.length) { st.forEach(x => Object.assign(x, { done: 0, pass: 0, bad: 0, known: 0, skipped: 0, inRun: false })); paintStations(); tScore(); $('[data-m5g-run]', game).disabled = false; }
    pick('[data-m5g-mode]', 'flips'); pick('[data-m5g-fill]', 'full'); pick('[data-m5g-carrier]', 'image');
  }
  $$('[data-logout]').forEach(b => b.addEventListener('click', () => {
    resetGame();
    opened = false; suites = null; photosShown = false; photo = ''; stations = [];
    $('[data-m5g-photos]', game).innerHTML = '<span class="m5-muted">Loading the photos…</span>';
    $('[data-m5g-run]', game).disabled = true;
    show('title');
  }));

  paintMode();
  applySettings();
  $('[data-m5g-score-ab]', game).textContent = String(score.ab); $('[data-m5g-score-w]', game).textContent = String(score.w);
  show(['title', 'map'].includes(store.get('m5g_screen', 'title')) ? store.get('m5g_screen', 'title') : 'title');
  if (mode === 'game' && !$('[data-view="testing"]')?.hidden) openGame();
})();
