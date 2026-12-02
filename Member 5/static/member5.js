/* Member 5: Testing tab for Stego Studio.
   Seven parts, one at a time, like the Learn tab: Overview / Run the tests / Damage test /
   Birthday attack / Detect it / Fix it / Results.
   "Run the tests" is a game: every test file is a level, in three worlds (does it work, can it be
   broken, can it be fixed). While the tests run, the level being played lights up with what it
   proves and a small diagram, and turns green when all its tests pass.
   Details (each test, its code, each detector's numbers) stay folded until clicked. */
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const root = $('[data-m5]');
  if (!root) return;

  async function call(url, options) {
    let res;
    try { res = await fetch(url, options); } catch { return { ok: false, error: 'Cannot reach the server.' }; }
    let data;
    try { data = await res.json(); } catch { data = { ok: false, error: res.status === 413 ? 'Too large.' : 'Server error.' }; }
    // Signed out (for example the session ended): go back to the sign-in screen, like the rest of the site.
    if (res.status === 401 && data.code === 'auth') $('[data-logout]')?.click();
    return data;
  }
  const sleep = (ms) => new Promise(r => setTimeout(r, ms));
  const human = (name) => { const s = name.replace(/^test_?/, '').replace(/_/g, ' '); return s.charAt(0).toUpperCase() + s.slice(1); };
  const classTitle = (name) => human(name.replace(/Tests?$/, '').replace(/([a-z])([A-Z])/g, '$1 $2').toLowerCase());
  const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;
  const motion = () => (matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth');
  const STATUS = {
    waiting: { icon: '○', label: 'waiting', cls: 'wait' },
    'not run': { icon: '–', label: 'not run', cls: 'skip' },
    pass: { icon: '✓', label: 'passed', cls: 'pass' },
    fail: { icon: '✗', label: 'failed', cls: 'fail' },
    error: { icon: '✗', label: 'crashed', cls: 'fail' },
    skip: { icon: '–', label: 'skipped', cls: 'skip' },
    'expected failure': { icon: '!', label: 'known issue', cls: 'known' },
    'unexpected success': { icon: '✓', label: 'known issue now fixed', cls: 'known' },
  };

  /* ================= PARTS (like the Learn tab) ================= */
  const store = {   // remembers the open part and the visited parts in this browser (skipped if storage is blocked)
    get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* ignore */ } },
  };
  const PARTS = $$('[data-m5-part]', root).map(p => {
    const btn = $(`[data-m5-subnav] [data-m5-go="${p.dataset.m5Part}"]`, root);
    return { id: p.dataset.m5Part, title: btn ? btn.textContent.replace(/^\d+/, '').trim() : p.dataset.m5Part };
  });
  const seen = new Set((store.get('m5_testing_seen', []) || []).filter(id => PARTS.some(p => p.id === id)));

  function showPart(id, scroll = true) {
    const i = Math.max(0, PARTS.findIndex(p => p.id === id));
    id = PARTS[i].id;
    $$('[data-m5-part]', root).forEach(p => { p.hidden = p.dataset.m5Part !== id; });
    $$('[data-m5-subnav] [data-m5-go]', root).forEach(b => {
      const on = b.dataset.m5Go === id;
      b.classList.toggle('active', on);
      b.setAttribute('aria-selected', String(on));
      b.tabIndex = on ? 0 : -1;
      b.classList.toggle('done', seen.has(b.dataset.m5Go) && !on);
    });
    seen.add(id);
    store.set('m5_testing_seen', [...seen]);
    store.set('m5_testing_part', id);
    const n = seen.size, total = PARTS.length;
    $('[data-m5-visited-bar]', root).style.width = `${(n / total) * 100}%`;
    $('[data-m5-visited-text]', root).textContent = n === total ? `All ${total} parts visited` : `${n} of ${total} parts visited`;
    const prev = PARTS[i - 1], next = PARTS[i + 1];
    $('[data-m5-partnav]', root).innerHTML =
      (prev ? `<button type="button" class="btn secondary" data-m5-go="${prev.id}">← ${i}. ${esc(prev.title)}</button>` : '<span></span>') +
      (next ? `<button type="button" class="btn primary" data-m5-go="${next.id}">${i + 2}. ${esc(next.title)} →</button>` : '<span></span>');
    $('[data-m5-subnav] .active', root)?.scrollIntoView({ block: 'nearest', inline: 'center' });
    if (scroll) root.scrollIntoView({ behavior: motion(), block: 'start' });
  }
  // Any button with data-m5-go (part buttons, Back/Next, links inside the parts) opens that part.
  root.addEventListener('click', (e) => {
    const go = e.target.closest('[data-m5-go]');
    if (go) { e.preventDefault(); showPart(go.dataset.m5Go); }
  });
  // Arrow keys, Home and End move between part buttons, as in any tab list.
  $('[data-m5-subnav]', root).addEventListener('keydown', (e) => {
    if (!['ArrowRight', 'ArrowLeft', 'Home', 'End'].includes(e.key)) return;
    const btns = $$('[data-m5-subnav] [data-m5-go]', root);
    const i = btns.indexOf(document.activeElement); if (i < 0) return;
    e.preventDefault();
    const j = e.key === 'Home' ? 0 : e.key === 'End' ? btns.length - 1 : (i + (e.key === 'ArrowRight' ? 1 : btns.length - 1)) % btns.length;
    btns[j].focus(); showPart(btns[j].dataset.m5Go, false);
  });
  showPart(store.get('m5_testing_part', 'overview'), false);

  /* tab title (Member 3's app.js sets the title from its own list) */
  $$('[data-nav="testing"]').forEach(b => b.addEventListener('click', () => {
    const title = $('[data-title]');
    if (title) title.textContent = 'Testing';
    open();
  }));

  function chips(box, items, current, onPick) {
    box.innerHTML = items.map(i => `<button type="button" class="m5-chip${i.value === current ? ' active' : ''}" aria-pressed="${i.value === current}" data-value="${esc(i.value)}">${esc(i.label)}</button>`).join('');
    $$('button', box).forEach(b => b.addEventListener('click', () => {
      $$('button', box).forEach(x => { x.classList.toggle('active', x === b); x.setAttribute('aria-pressed', String(x === b)); });
      onPick(b.dataset.value);
    }));
  }

  /* ================= FIRST OPEN: levels, numbers, charts ================= */
  let suites = null;
  let opened = false;
  let selected = '';            // '' = all levels, otherwise one test file
  let levels = [];              // one per test file, in the order they are played
  let worlds = [];
  const levelOf = new Map();    // file -> level
  async function open() {
    if (opened) return;
    opened = true;
    const [s, r] = await Promise.all([call('/api/testing/suites'), call('/api/testing/results')]);
    if (s.ok) {
      suites = s;
      worlds = s.worlds || [];
      levels = s.files.map((f, k) => ({ ...f, n: k + 1 }));
      levelOf.clear();
      levels.forEach(l => levelOf.set(l.file, l));
      $('[data-m5-run-tldr]', root).textContent = `${s.total} automated tests in ${levels.length} levels.`;
      renderGroups(s.files.flatMap(f => f.classes.flatMap(c => c.tests.map(t => ({ file: f.file, cls: c.cls, test: t })))));
      if (!running) { $('[data-m5-banner]', root).hidden = true; resetGame(); }
      drawMap();
      showBrief(true);
      updatePlayLabel();
      $('[data-m5-run]', root).disabled = running;
    } else {
      opened = false;
      showBanner('fail', s.error || 'The test list could not be loaded.');
    }
    if (r.ok) renderResults(r);
  }

  /* ================= RESULTS, KEY NUMBERS AND THE FIX ================= */
  const tile = (t) => `<div class="m5-tile"><b>${esc(t.value)}</b><span>${esc(t.label)}</span>${t.note ? `<small>${esc(t.note)}</small>` : ''}</div>`;
  function renderResults(r) {
    const tests = { value: String(r.tests), label: 'automated tests', note: 'on the team\'s real code, the real website and the experiments' };
    $('[data-m5-tiles-all]', root).innerHTML = [tests, ...r.numbers].map(tile).join('');
    const key = ['psnr', 'hardening', 'birthday'];
    $('[data-m5-tiles-key]', root).innerHTML = [tests, ...key.map(k => r.numbers.find(n => n.key === k)).filter(Boolean)].map(tile).join('');
    const show = (file) => {
      const c = r.charts.find(x => x.file === file);
      $('[data-m5-chart]', root).innerHTML = c ? `<figcaption>${esc(c.caption)}</figcaption><a href="/member5/results/${esc(c.file)}" target="_blank" rel="noopener"><img src="/member5/results/${esc(c.file)}" alt="${esc(c.caption)}"></a>` : '';
    };
    if (r.charts.length) {
      chips($('[data-m5-chart-choice]', root), r.charts.map(c => ({ value: c.file, label: c.short || c.caption })), r.charts[0].file, show);
      show(r.charts[0].file);
    }
    renderFix(r.hardening);
  }

  function renderFix(h) {
    const bars = $('[data-m5-fixbars]', root);
    if (!h) { bars.innerHTML = '<p class="m5-muted">Run <code>python hardening.py</code> in the Member 5 folder to measure it.</p>'; return; }
    const bar = (cls, label, v) => `<div class="m5-barrow ${cls}"><span class="m5-barlabel">${label}</span>` +
      `<div class="m5-bartrack"><i style="width:${Math.max(0, Math.min(1, v)) * 100}%"></i><b class="m5-guess" aria-hidden="true"></b></div><em>${v.toFixed(2)}</em></div>`;
    bars.innerHTML = `<div class="m5-legend"><span class="flip">Flips (before the fix)</span><span class="safe">Safe ±1</span><span class="guess">0.5 = guessing</span></div>` +
      h.detectors.map(d => `<div class="m5-bargroup" role="img" aria-label="${esc(d.name)}: ${d.flips.toFixed(2)} with flips, ${d.safe.toFixed(2)} with safe ±1">` +
        `<span class="m5-barname">${esc(d.name)}</span>${bar('flip', 'Flips', d.flips)}${bar('safe', 'Safe ±1', d.safe)}</div>`).join('');
    const share = `${(h.turned_back * 100).toFixed(1)}%`;
    $('[data-m5-fix-share]', root).textContent = `(about ${share} of the changes on the test photos)`;
    $('[data-m5-fixtiles]', root).innerHTML = [
      { value: `${h.refused_safe} of ${h.pictures}`, label: 'photos whose message could not be read back with safe ±1', note: `simple ±1, without step 3: ${h.refused_simple} of ${h.pictures}` },
      { value: share, label: 'of the changes turned back into flips (test photos)', note: 'step 3, so every tile is found again' },
      { value: 'Unchanged', label: 'reader and file format', note: 'pictures made before the fix still open' },
    ].map(tile).join('');
  }

  /* ================= THE GAME: one level per test file ================= */
  let state = new Map();        // file -> { total, done, pass, bad, known, skipped, finished, inRun }
  let live = '';                // the level being played now
  let levelSince = 0;           // when it started to be shown
  const MIN_LEVEL_MS = 1500;    // every level stays on screen at least this long, so its bullets can be read
  let running = false;
  let lastSeconds = null;

  function resetGame() {
    state = new Map(levels.map(l => [l.file, { total: l.count, done: 0, pass: 0, bad: 0, known: 0, skipped: 0, finished: false, inRun: false }]));
    live = '';
    $('[data-m5-feed]', root).innerHTML = '';
    updateScore();
  }

  function drawMap() {
    const map = $('[data-m5-map]', root);
    const total = levels.reduce((n, l) => n + l.count, 0);
    const byWorld = worlds.map((w, k) => ({ w, k, list: levels.filter(l => l.world === w.id) }));
    const lost = levels.filter(l => !worlds.some(w => w.id === l.world));
    if (lost.length) byWorld.push({ w: { title: 'More tests', role: '' }, k: byWorld.length, list: lost });
    map.innerHTML = `<button type="button" class="m5-all" data-level="" aria-pressed="false">All ${levels.length} levels <small>${total} tests</small></button>` +
      byWorld.filter(x => x.list.length).map(({ w, k, list }) =>
        `<div class="m5-world"><div class="m5-world-head"><b>World ${k + 1}</b><span>${esc(w.title)}</span>${w.role ? `<em>${esc(w.role)}</em>` : ''}</div>` +
        `<div class="m5-levels">${list.map(l => `<button type="button" class="m5-level" data-level="${esc(l.file)}" aria-pressed="false" title="${esc(l.title)}">` +
          `<span class="m5-lnum">${l.n}</span><span class="m5-lname">${esc(l.short)}</span><span class="m5-lstate"></span></button>`).join('')}</div></div>`).join('');
    $$('[data-level]', map).forEach(b => b.addEventListener('click', () => pick(b.dataset.level)));
    levels.forEach(l => { l.el = map.querySelector(`[data-level="${CSS.escape(l.file)}"]`); });
    paintMap();
  }

  function paintLevel(l) {
    if (!l.el) return;
    const st = state.get(l.file);
    let cls = '', text = plural(l.count, 'test');
    if (st && st.inRun) {
      if (st.finished) {
        if (st.bad) { cls = 'failed'; text = `✗ ${st.bad} failed`; }
        else if (st.known) { cls = 'cleared known'; text = `★ ${plural(st.known, 'known issue')}`; }
        else if (st.done < st.total) { cls = 'skipped'; text = st.done ? `stopped at ${st.done} / ${st.total}` : 'not run'; }
        else if (st.skipped && !st.pass) { cls = 'skipped'; text = 'not run'; }
        else { cls = 'cleared'; text = `★ ${st.pass} / ${st.total}`; }
      } else if (l.file === live && running) { cls = 'playing'; text = `${st.done} / ${st.total}`; }
      else if (running) { cls = 'queued'; text = 'waiting'; }
    }
    l.el.className = `m5-level ${cls}${selected === l.file ? ' selected' : ''}`;
    l.el.setAttribute('aria-pressed', String(selected === l.file));
    l.el.querySelector('.m5-lstate').textContent = text;
    l.el.disabled = running;
  }
  function paintMap() {
    levels.forEach(paintLevel);
    const all = $('[data-m5-map] .m5-all', root);
    if (all) { all.classList.toggle('selected', !selected); all.setAttribute('aria-pressed', String(!selected)); all.disabled = running; }
  }

  function pick(file) {
    if (running) return;
    selected = file;
    paintMap();
    showBrief();
    updatePlayLabel();
  }

  function updatePlayLabel() {
    const btn = $('[data-m5-run]', root);
    if (running) return;
    const l = selected && levelOf.get(selected);
    btn.textContent = l ? `▶ Play level ${l.n}: ${l.short}` : `▶ Play all ${levels.length} levels`;
  }

  // The card under the map: the level picked or being played, in three bullets and a small diagram.
  let briefShown = null;
  function showBrief(force = false) {
    const file = (running && live) || selected;
    const key = `${file}|${running && live === file}`;
    if (!force && key === briefShown) { paintBriefStatus(); return; }
    briefShown = key;
    const brief = $('[data-m5-brief]', root);
    const l = file && levelOf.get(file);
    if (!l) {
      brief.innerHTML = `<div class="m5-brief-head"><span class="m5-tag">${plural(levels.length, 'level')} in ${plural(worlds.length, 'world')}</span></div>` +
        `<div class="m5-worlds">${worlds.map((w, k) => `<div><span class="m5-role">World ${k + 1} · ${esc(w.role)}</span><b>${esc(w.title)}</b>` +
        `<p class="m5-muted">${esc(w.summary)}</p></div>`).join('')}</div>` +
        `<p class="m5-muted m5-small">Pick a level to see what it proves, or play them all.</p>`;
      return;
    }
    const w = worlds.findIndex(x => x.id === l.world);
    const playing = running && live === l.file;
    brief.innerHTML = `<div class="m5-brief-head"><span class="m5-tag">Level ${l.n} of ${levels.length}</span>` +
      (w >= 0 ? `<span class="m5-tag soft">World ${w + 1}: ${esc(worlds[w].title)}</span>` : '') + '<span data-m5-brief-status></span></div>' +
      `<h3>${esc(l.title)}</h3>` +
      (l.bullets?.length ? `<p class="m5-muted m5-small">What this level proves:</p><ul class="m5-bullets">${l.bullets.map(b => `<li>${esc(b)}</li>`).join('')}</ul>`
        : `<p class="m5-muted">${esc(l.summary)}</p>`) +
      (l.flow?.length ? `<ol class="m5-flow${playing ? ' live' : ''}" aria-label="What the tests do">${l.flow.map((s, i) => `<li style="--i:${i}">${esc(s)}</li>`).join('')}</ol>` : '') +
      `<p class="m5-muted m5-small">${plural(l.count, 'test')} · <button type="button" class="m5-linkbtn" data-m5-see="${esc(l.file)}">see them</button></p>`;
    $('[data-m5-see]', brief).addEventListener('click', () => seeLevel(l.file));
    paintBriefStatus();
  }
  function paintBriefStatus() {
    const box = $('[data-m5-brief-status]', root);
    if (!box) return;
    const file = (running && live) || selected;
    const st = state.get(file);
    let html = '';
    if (running && live === file) html = `<span class="m5-tag now">Now playing · ${st ? `${st.done} / ${st.total}` : ''}</span>`;
    else if (st && st.inRun && st.finished) {
      html = st.bad ? `<span class="m5-tag bad">✗ ${st.bad} failed</span>`
        : st.done < st.total ? `<span class="m5-tag soft">Stopped at ${st.done} / ${st.total}</span>`
        : `<span class="m5-tag good">★ Cleared${st.known ? `, ${plural(st.known, 'known issue')}` : ''}</span>`;
    }
    box.innerHTML = html;
  }

  function feed(html, cls = '') {
    const list = $('[data-m5-feed]', root);
    const li = document.createElement('li');
    li.className = `${cls} enter`;
    li.innerHTML = html;
    list.prepend(li);
    setTimeout(() => li.classList.remove('enter'), 400);
    while (list.children.length > 6) list.lastElementChild.remove();
  }

  function updateScore() {
    const inRun = [...state.values()].filter(s => s.inRun);
    const passed = counts.pass || 0;
    const cleared = inRun.filter(s => s.finished && !s.bad && s.pass && s.done >= s.total).length;
    $('[data-m5-s-passed]', root).textContent = expected ? `${passed} / ${expected}` : String(passed);
    $('[data-m5-s-levels]', root).textContent = inRun.length ? `${cleared} / ${inRun.length}` : '0';
    if (!running) $('[data-m5-s-time]', root).textContent = lastSeconds === null ? '–' : `${lastSeconds} s`;
  }

  // A level is finished when all its tests have reported: cheer, or show what failed.
  function levelProgress(file, status) {
    const l = levelOf.get(file);
    const st = state.get(file);
    if (!l || !st) return;
    st.done += 1;
    if (status === 'pass') st.pass += 1;
    else if (['fail', 'error'].includes(status)) st.bad += 1;
    else if (['expected failure', 'unexpected success'].includes(status)) st.known += 1;
    else st.skipped += 1;
    if (st.done >= st.total && !st.finished) {
      st.finished = true;
      if (st.bad) feed(`<span class="m5-fi bad">✗</span><span><b>Level ${l.n}: ${esc(l.short)}</b> · ${plural(st.bad, 'test')} failed</span>`, 'level bad');
      else if (st.pass || st.known) {
        feed(`<span class="m5-fi star">★</span><span><b>Level ${l.n} cleared: ${esc(l.short)}</b> · ${st.pass} of ${st.total} passed` +
          `${st.known ? `, ${plural(st.known, 'known issue')}` : ''}</span>`, 'level good');
        l.el?.classList.add('pop');
        setTimeout(() => l.el?.classList.remove('pop'), 700);
      }
    }
    paintLevel(l);
  }

  /* ---------- every test, level by level: one card per test file, the tests folded inside ---------- */
  let rows = new Map();          // "file.cls.test" -> row element
  let groups = new Map();        // file -> { el, total, done, bad, known, skipped, list }

  function setEvery(open) {
    const list = $('[data-m5-list]', root);
    const btn = $('[data-m5-every]', root);
    list.hidden = !open;
    btn.setAttribute('aria-expanded', String(open));
    btn.textContent = open ? 'Hide them' : 'Show them';
  }
  $('[data-m5-every]', root).addEventListener('click', () => setEvery($('[data-m5-list]', root).hidden));

  function seeLevel(file) {
    setEvery(true);
    let g = groups.get(file);
    if (!g && !running && suites) {           // after a one-level run the list holds only that level
      renderGroups(suites.files.flatMap(f => f.classes.flatMap(c => c.tests.map(t => ({ file: f.file, cls: c.cls, test: t })))));
      g = groups.get(file);
    }
    if (!g) return;
    if (g.list.hidden) $('[data-toggle]', g.el).click();
    g.el.style.scrollMarginTop = `${$('[data-m5-subnav]', root).offsetHeight + 8}px`;
    g.el.scrollIntoView({ behavior: motion(), block: 'start' });
  }

  function groupCard(file, total) {
    const l = levelOf.get(file);
    const box = document.createElement('section');
    box.className = 'm5-card m5-group';
    box.innerHTML = `<header><div><span class="m5-partnum">${l ? `Level ${l.n}` : 'Not a level'}</span><h3>${esc(l ? l.title : file)}</h3><p class="m5-muted">${esc(l ? l.summary : '')}</p></div>` +
      `<span class="m5-pill" data-pill>${plural(total, 'test')}</span></header>` +
      `<button type="button" class="m5-linkbtn" aria-expanded="false" data-toggle>Show the ${plural(total, 'test')}</button><div class="m5-group-list" data-list hidden></div>`;
    const list = $('[data-list]', box);
    $('[data-toggle]', box).addEventListener('click', (ev) => {
      list.hidden = !list.hidden;
      ev.currentTarget.setAttribute('aria-expanded', String(!list.hidden));
      ev.currentTarget.textContent = `${list.hidden ? 'Show' : 'Hide'} the ${plural(total, 'test')}`;
    });
    return { box, list };
  }

  function testRow(t) {
    const li = document.createElement('li');
    li.className = 'm5-test wait';
    li.innerHTML = `<button type="button" aria-expanded="false"><span class="m5-ic">○</span><span class="m5-name">${esc(human(t.test))}</span><span class="m5-ms"></span></button><div class="m5-more" hidden></div>`;
    li.querySelector('button').addEventListener('click', () => toggleDetails(li, t));
    rows.set(`${t.file}.${t.cls}.${t.test}`, li);
    return li;
  }

  function renderGroups(tests) {
    rows = new Map(); groups = new Map();
    const byFile = new Map();
    for (const t of tests) {
      if (!byFile.has(t.file)) byFile.set(t.file, new Map());
      const byClass = byFile.get(t.file);
      if (!byClass.has(t.cls)) byClass.set(t.cls, []);
      byClass.get(t.cls).push(t);
    }
    const listEl = $('[data-m5-list]', root);
    listEl.innerHTML = '';
    const rank = (file) => (levelOf.has(file) ? levelOf.get(file).n : levels.length + 1);
    const files = [...byFile].sort((a, b) => rank(a[0]) - rank(b[0]));
    for (const [file, byClass] of files) {
      const total = [...byClass.values()].reduce((n, a) => n + a.length, 0);
      const { box, list } = groupCard(file, total);
      for (const [cls, tests] of byClass) {
        if (cls) { const h = document.createElement('h4'); h.textContent = classTitle(cls); list.appendChild(h); }
        const ul = document.createElement('ul');
        ul.className = 'm5-tests';
        tests.forEach(t => ul.appendChild(testRow(t)));
        list.appendChild(ul);
      }
      listEl.appendChild(box);
      groups.set(file, { el: box, total, done: 0, bad: 0, known: 0, skipped: 0, list });
    }
  }

  const sources = new Map();
  async function toggleDetails(li, t) {
    const more = li.querySelector('.m5-more');
    const button = li.querySelector('button');
    if (!more.hidden) { more.hidden = true; button.setAttribute('aria-expanded', 'false'); return; }
    const key = `${t.file}.${t.cls}.${t.test}`;
    let code = sources.get(key);
    if (code === undefined && t.cls && t.test.startsWith('test')) {
      const r = await call(`/api/testing/source?file=${encodeURIComponent(t.file)}&cls=${encodeURIComponent(t.cls)}&test=${encodeURIComponent(t.test)}`);
      if (r.ok) { code = r.code; sources.set(key, code); } else { code = null; }
    }
    const detail = li.dataset.detail ? `<p class="m5-muted">${li.classList.contains('known') ? 'Known issue (expected failure):' : 'Details:'}</p><pre class="m5-code m5-err">${esc(li.dataset.detail)}</pre>` : '';
    const source = code ? `<p class="m5-muted">The test's code, <code>${esc(t.cls)}.${esc(t.test)}</code>:</p><pre class="m5-code">${esc(code)}</pre>` : '';
    more.innerHTML = detail + source || '<p class="m5-muted">No details for this item.</p>';
    more.hidden = false;
    button.setAttribute('aria-expanded', 'true');
  }

  function showBanner(kind, html, isText = true) {
    const banner = $('[data-m5-banner]', root);
    banner.className = `m5-banner ${kind}`;
    if (isText) banner.textContent = html; else banner.innerHTML = html;
    banner.hidden = false;
  }

  function addRow(e) {
    // A result that was not in the plan (for example a clean-up step that failed): show it too.
    let g = groups.get(e.file);
    if (!g) {
      const { box, list } = groupCard(e.file, 0);
      $('[data-m5-list]', root).appendChild(box);
      g = { el: box, total: 0, done: 0, bad: 0, known: 0, skipped: 0, list };
      groups.set(e.file, g);
    }
    const ul = document.createElement('ul');
    ul.className = 'm5-tests';
    const li = testRow(e);
    if (e.cls) li.querySelector('.m5-name').insertAdjacentHTML('beforeend', ` <span class="m5-muted">(${esc(classTitle(e.cls))})</span>`);
    ul.appendChild(li);
    g.list.appendChild(ul);
    g.total += 1;
    return li;
  }

  let counts = {};
  let expected = 0;
  function updateCounts() {
    const done = Object.values(counts).reduce((a, b) => a + b, 0);
    $('[data-m5-bar]', root).style.width = expected ? `${Math.round(done / expected * 100)}%` : '0';
    const parts = [['fail', 'failed', 'failed'], ['error', 'crashed', 'crashed'], ['expected failure', 'known issue', 'known issues'],
      ['skip', 'skipped', 'skipped'], ['unexpected success', 'fixed known issue', 'fixed known issues']];
    $('[data-m5-counts]', root).innerHTML = parts.filter(([k]) => counts[k])
      .map(([k, one, many]) => `<span class="${STATUS[k].cls}"><b>${counts[k]}</b> ${counts[k] === 1 ? one : many}</span>`).join('');
    updateScore();
  }

  function applyEvent(e) {
    if (e.type === 'plan') {
      expected = e.tests.length;
      renderGroups(e.tests);
      resetGame();
      const totals = new Map();
      e.tests.forEach(t => totals.set(t.file, (totals.get(t.file) || 0) + 1));
      for (const [file, n] of totals) { const st = state.get(file); if (st) { st.total = n; st.inRun = true; } }
      counts = {};
      updateCounts();
      paintMap();
      return;
    }
    if (e.type === 'test') {
      const li = rows.get(`${e.file}.${e.cls}.${e.test}`) || addRow(e);
      counts[e.status] = (counts[e.status] || 0) + 1;
      const s = STATUS[e.status] || STATUS.error;
      li.className = `m5-test ${s.cls}`;
      li.querySelector('.m5-ic').textContent = s.icon;
      li.querySelector('.m5-ms').textContent = e.status === 'pass' ? `${e.ms < 1 ? '<1' : Math.round(e.ms)} ms` : s.label;
      if (e.detail) li.dataset.detail = e.detail;
      // The level being played follows the tests: light it up and explain it.
      if (levelOf.has(e.file) && e.file !== live) {
        const before = live;
        live = e.file;
        levelSince = performance.now();
        if (before) paintLevel(levelOf.get(before));
        showBrief();
      }
      const l = levelOf.get(e.file);
      feed(`<span class="m5-fi ${s.cls}">${s.icon}</span><span>${esc(human(e.test))}</span><small>${l ? `Level ${l.n}` : esc(e.file)}</small>`, s.cls);
      levelProgress(e.file, e.status);
      paintBriefStatus();
      updateCounts();
      const g = groups.get(e.file);
      if (g) {
        g.done += 1;
        const bad = ['fail', 'error'].includes(e.status);
        if (bad) {
          g.bad += 1;
          setEvery(true);
          if (g.list.hidden) $('[data-toggle]', g.el).click();      // open the level so the red test shows
        }
        if (['expected failure', 'unexpected success'].includes(e.status)) g.known += 1;
        if (['skip', 'not run'].includes(e.status)) g.skipped += 1;
        const passed = g.total - g.bad - g.known - g.skipped;
        const extra = [g.known ? plural(g.known, 'known issue') : '', g.skipped ? `${g.skipped} skipped` : ''].filter(Boolean).join(', ');
        const pill = g.el.querySelector('[data-pill]');
        pill.textContent = g.done < g.total ? `${g.done} / ${g.total}`
          : g.bad ? `✗ ${g.bad} failed` : extra ? `✓ ${passed} passed, ${extra}` : `✓ ${g.total} of ${g.total} passed`;
        pill.className = `m5-pill ${g.done === g.total ? (g.bad ? 'fail' : 'pass') : 'busy'}`;
      }
      return;
    }
    if (e.type === 'done') {
      // Anything still waiting did not run (for example the run was stopped).
      let notRun = 0;
      for (const li of rows.values()) {
        if (li.classList.contains('wait')) {
          notRun += 1;
          li.className = 'm5-test skip';
          li.querySelector('.m5-ic').textContent = STATUS['not run'].icon;
          li.querySelector('.m5-ms').textContent = STATUS['not run'].label;
        }
      }
      for (const st of state.values()) if (st.inRun && !st.finished) { st.finished = true; }
      if (e.seconds !== undefined && !e.crashed) lastSeconds = e.seconds;
      if (e.crashed) { showBanner('fail', e.detail || 'The test run stopped unexpectedly.'); return; }
      const inRun = levels.filter(l => state.get(l.file)?.inRun);
      const badLevels = inRun.filter(l => state.get(l.file).bad);
      const bad = (e.fail || 0) + (e.error || 0);
      const passed = e.pass || 0;
      const known = e['expected failure'] || 0;
      const extra = [known ? plural(known, 'known issue') + ' (expected failure, explained in the README)' : '', e.skip ? `${e.skip} skipped` : '',
        e['unexpected success'] ? `${e['unexpected success']} known issues now fixed (remove their expected-failure mark)` : '',
        notRun ? `${notRun} not run` : ''].filter(Boolean).join(', ');
      const when = `in ${e.seconds} s${extra ? `, ${esc(extra)}` : ''}.`;
      const what = inRun.length === 1 ? `Level ${inRun[0].n} cleared` : `All ${inRun.length} levels cleared`;
      if (bad) {
        showBanner('fail', `<b>${bad} of ${e.total} tests failed</b> ${when} ` + (badLevels.length
          ? `Red level${badLevels.length === 1 ? '' : 's'}: ${badLevels.map(l => `${l.n}. ${esc(l.short)}`).join(', ')}. Their tests are open below.`
          : 'The failing steps are open below.'), false);
      } else if (passed + known === e.total && !notRun) {
        showBanner('pass', `<span class="m5-stars" aria-hidden="true">★★★</span><b>${what}!</b> ${passed} of ${e.total} tests passed ${when}`, false);
      } else {
        showBanner('pass', `<b>${passed} of ${e.total} tests passed</b> and none failed ${when}`, false);
      }
    }
  }

  let runToken = 0;              // a new run, or signing out, makes the old run stop showing anything
  $('[data-m5-run]', root).addEventListener('click', async (ev) => {
    if (running || !levels.length) return;
    const btn = ev.currentTarget;
    const token = ++runToken;
    const hadFocus = document.activeElement === btn;
    running = true; btn.disabled = true; btn.textContent = 'Playing…';
    $('[data-m5-banner]', root).hidden = true;
    counts = {}; expected = 0; lastSeconds = null;
    resetGame();
    paintMap();
    updateCounts();
    const started = performance.now();
    const clock = setInterval(() => { $('[data-m5-s-time]', root).textContent = `${((performance.now() - started) / 1000).toFixed(1)} s`; }, 100);
    const body = new FormData(); body.append('file', selected);
    const start = await call('/api/testing/run', { method: 'POST', body });
    const finish = () => {
      clearInterval(clock);
      running = false; live = ''; btn.disabled = !levels.length;
      updatePlayLabel(); paintMap(); updateScore(); showBrief(true);
      if (hadFocus && token === runToken) btn.focus();
    };
    if (token !== runToken) { finish(); return; }
    if (!start.ok) { finish(); showBanner('fail', start.error || 'The tests could not be started.'); return; }
    if (start.joined) showBanner('pass', `A run of ${start.file ? (levelOf.get(start.file)?.title || start.file) : 'all levels'} was already going (started from another tab or by another user). Showing it.`);
    // Events are shown one after another (not all at once), so the run can be followed step by step.
    const queue = [];
    let since = 0, finished = false;
    const poller = (async () => {
      while (!finished && token === runToken) {
        const r = await call(`/api/testing/run/${start.run}?since=${since}`);
        if (token !== runToken) break;
        if (!r.ok) { queue.push({ type: 'done', crashed: true, detail: `Lost contact with the test run (${r.error}). Click Play again to see it.` }); break; }
        queue.push(...r.events); since = r.next;
        if (r.done) break;
        await sleep(250);
      }
      finished = true;
    })();
    const switches = (e, level) => e.type === 'test' && levelOf.has(e.file) && e.file !== level;
    while ((!finished || queue.length) && token === runToken) {
      if (!queue.length) { await sleep(40); continue; }
      if (live && switches(queue[0], live) && performance.now() - levelSince < MIN_LEVEL_MS) { await sleep(60); continue; }
      const limit = Math.max(1, Math.ceil(queue.length / 25));
      const level = switches(queue[0], live) ? queue[0].file : live;
      let n = 0;
      while (n < limit && n < queue.length && !(n > 0 && switches(queue[n], level))) n += 1;
      queue.splice(0, n).forEach(applyEvent);
      await sleep(18);
    }
    await poller;
    finish();
  });

  /* ================= DAMAGE TEST AND BIRTHDAY ATTACK: steps shown one by one ================= */
  const OUTCOME = {
    same: ['ok', 'Same message ✓'],
    rejected: ['info', 'Rejected with an error ✓'],
    wrong: ['bad', 'WRONG message ✗'],
    accepted: ['bad', 'Accepted: the attack worked'],
    unavailable: ['info', 'Not tested on this computer'],
  };
  async function showSteps(list, steps) {
    list.innerHTML = '';
    let n = 0;
    for (const s of steps) {
      const li = document.createElement('li');
      let badge = '';
      if (s.outcome) {
        let [cls, text] = OUTCOME[s.outcome] || ['info', s.outcome];
        if (s.kind === 'defence' && s.outcome === 'rejected') { cls = 'ok'; text = 'Rejected: the attack failed ✓'; }
        if (s.kind === 'verdict') { cls = s.outcome === 'wrong' ? 'bad' : 'ok'; text = s.outcome === 'wrong' ? 'Failed ✗' : 'Passed ✓'; }
        badge = `<span class="m5-badge ${cls}">${esc(text)}</span>`;
      }
      li.className = `m5-step ${s.kind} enter`;
      setTimeout(() => li.classList.remove('enter'), 400);  // play once, not again when the part is shown again
      li.innerHTML = `<span class="m5-n">${s.kind === 'verdict' ? '★' : ++n}</span><div><div class="m5-step-head"><b>${esc(s.title)}</b>${badge}</div>` +
        `${s.what ? `<p class="m5-muted">${esc(s.what)}</p>` : ''}${s.detail ? `<p class="m5-detail">${esc(s.detail)}</p>` : ''}</div>`;
      list.appendChild(li);
      await sleep(s.kind === 'setup' || s.kind === 'found' ? 650 : 420);
    }
  }

  let carrier = 'image';
  $$('[data-m5-carrier] button', root).forEach(b => b.addEventListener('click', () => {
    carrier = b.dataset.value;
    $$('[data-m5-carrier] button', root).forEach(x => { x.classList.toggle('active', x === b); x.setAttribute('aria-pressed', String(x === b)); });
  }));

  const damageForm = $('[data-m5-damage]', root);
  damageForm.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const status = $('[data-m5-damage-status]', root);
    const btn = damageForm.querySelector('[type=submit]');
    if (!damageForm.message.value.trim()) { status.className = 'status error'; status.textContent = 'Write a message first.'; return; }
    status.className = 'status'; status.textContent = '';
    btn.disabled = true;
    const body = new FormData(damageForm); body.append('carrier', carrier);
    const r = await call('/api/testing/demo/damage', { method: 'POST', body });
    if (!r.ok) { status.className = 'status error'; status.textContent = r.error; btn.disabled = false; return; }
    await showSteps($('[data-m5-damage-out]', root), r.steps);
    btn.disabled = false;
  });

  $('[data-m5-birthday]', root).addEventListener('click', async (ev) => {
    const btn = ev.currentTarget;
    btn.disabled = true; btn.textContent = 'Searching for a collision…';
    const r = await call('/api/testing/demo/birthday', { method: 'POST' });
    btn.textContent = 'Run the birthday attack again';
    if (!r.ok) { $('[data-m5-birthday-out]', root).innerHTML = `<li class="status error">${esc(r.error)}</li>`; btn.disabled = false; return; }
    await showSteps($('[data-m5-birthday-out]', root), r.steps);
    btn.disabled = false;
  });

  /* ================= DETECT IT: verdict first, each check one line, details on click ================= */
  const LEVEL = { strong: ['bad', 'Strong sign'], weak: ['warn', 'Weak sign'], none: ['ok', 'No sign'] };
  const KNOWN = { found: ['bad', 'Found'], none: ['ok', 'Not found'], gone: ['ok', 'Message gone'], unclear: ['info', 'Cannot tell'], unavailable: ['info', 'Not checked here'] };
  const VERDICT = { found: 'fail', likely: 'fail', possible: 'warn', none: 'pass' };

  function curveSvg(curve) {
    // Probability of hidden data over the first 2%, 4%, ... 100% of the picture.
    const w = 320, h = 90, step = w / (curve.length - 1);
    const points = curve.map((p, i) => `${(i * step).toFixed(1)},${(h - 6 - p * (h - 12)).toFixed(1)}`).join(' ');
    return `<svg class="m5-curve" viewBox="0 0 ${w} ${h}" role="img" aria-label="Chi-square probability along the picture">` +
      `<line x1="0" y1="6" x2="${w}" y2="6" class="m5-curve-ref"></line><line x1="0" y1="${h - 6}" x2="${w}" y2="${h - 6}" class="m5-curve-ref"></line>` +
      `<polyline points="${points}"></polyline><text x="2" y="16">1</text><text x="2" y="${h - 9}">0</text>` +
      `<text x="${w - 2}" y="${h - 9}" text-anchor="end">whole picture</text></svg>`;
  }

  function renderChecks(list, steps) {
    list.innerHTML = '';
    for (const s of steps) {
      let badge = '';
      if (s.kind === 'detector') { const [cls, text] = LEVEL[s.level] || LEVEL.none; badge = `<span class="m5-badge ${cls}">${text}${s.value !== undefined ? ` · ${s.value}` : ''}</span>`; }
      if (s.kind === 'known') { const [cls, text] = KNOWN[s.outcome] || KNOWN.none; badge = `<span class="m5-badge ${cls}">${text}</span>`; }
      if (s.kind === 'visual') badge = '<span class="m5-badge info">Picture</span>';
      if (s.kind === 'estimate') badge = `<span class="m5-badge info">${esc(s.value || 'No estimate')}</span>`;
      const alt = s.alt || (s.kind === 'visual' ? 'The last bit of every value' : 'Map of the changed values, in red');
      const li = document.createElement('li');
      li.className = `m5-check ${s.kind}`;
      li.innerHTML = `<button type="button" aria-expanded="false"><span class="m5-check-title">${esc(s.title)}</span>${badge}</button>` +
        `<div class="m5-check-more" hidden>${s.detail ? `<p class="m5-muted">${esc(s.detail)}</p>` : ''}` +
        `${s.image ? `<img class="m5-lsb" src="${esc(s.image)}" alt="${esc(alt)}">` : ''}${s.curve ? curveSvg(s.curve) : ''}</div>`;
      const button = li.querySelector('button');
      button.addEventListener('click', () => {
        const more = li.querySelector('.m5-check-more');
        more.hidden = !more.hidden;
        button.setAttribute('aria-expanded', String(!more.hidden));
      });
      list.appendChild(li);
    }
  }

  // The results on screen always belong to the last check: older replies (or replies after sign-out) are ignored.
  let generation = 0;
  let lastChecked = null;      // { body, kind } of the last check, for the wipe button
  function clearDetection() {
    $('[data-m5-detect-verdict]', root).hidden = true;
    $('[data-m5-detect-hint]', root).hidden = true;
    $('[data-m5-detect-out]', root).innerHTML = '';
    $('[data-m5-wipe]', root).hidden = true;
    $('[data-m5-wipe-out]', root).innerHTML = '';
    $('[data-m5-wiped]', root).innerHTML = '';
    lastChecked = null;
  }
  function showDetection(r, body, kind) {
    const verdict = $('[data-m5-detect-verdict]', root);
    verdict.className = `m5-banner ${VERDICT[r.verdict.outcome] || 'pass'}`;
    verdict.innerHTML = `<b>${esc(r.verdict.title)}.</b> ${esc(r.verdict.detail)}`;
    verdict.hidden = false;
    $('[data-m5-detect-hint]', root).hidden = false;
    renderChecks($('[data-m5-detect-out]', root), r.steps);
    lastChecked = { body, kind };
    $('[data-m5-wipe]', root).hidden = false;
  }

  /* the censor's answer: wipe any hidden message */
  $('[data-m5-wipe-go]', root).addEventListener('click', async (ev) => {
    if (!lastChecked) return;
    const btn = ev.currentTarget;
    const mine = generation;
    btn.disabled = true;
    const url = lastChecked.kind === 'picture' ? '/api/testing/wipe/picture' : '/api/testing/wipe/text';
    const r = await call(url, { method: 'POST', body: lastChecked.body });   // the item whose results are shown
    btn.disabled = false;
    if (mine !== generation) return;
    const out = $('[data-m5-wiped]', root);
    $('[data-m5-wipe-out]', root).innerHTML = '';
    if (!r.ok) { out.innerHTML = `<p class="status error">${esc(r.error)}</p>`; return; }
    renderChecks($('[data-m5-wipe-out]', root), r.steps);
    if (r.image) {
      out.innerHTML = `<img class="m5-lsb" src="${esc(r.image)}" alt="The wiped picture"><p><a class="btn secondary" href="${esc(r.image)}" download="wiped.png">Download the wiped picture</a></p>`;
    } else {
      out.innerHTML = `<label class="m5-field">The wiped text<textarea rows="3" readonly></textarea></label><p><button type="button" class="btn secondary" data-m5-copy>Copy it</button></p>`;
      const area = out.querySelector('textarea');
      area.value = r.text;
      const copy = out.querySelector('[data-m5-copy]');
      copy.addEventListener('click', async () => {
        try { await navigator.clipboard.writeText(r.text); copy.textContent = 'Copied'; }
        catch { area.select(); }
      });
    }
  });

  async function runDetection(form, url) {
    const status = $('[data-m5-detect-status]', root);
    const btn = form.querySelector('[type=submit]');
    status.className = 'status'; status.textContent = '';
    btn.disabled = true;
    const mine = ++generation;
    clearDetection();
    const r = await call(url, { method: 'POST', body: new FormData(form) });
    btn.disabled = false;
    if (mine !== generation) return;
    if (!r.ok) { status.className = 'status error'; status.textContent = r.error || 'The check failed.'; return; }
    const body = new FormData(form);
    body.delete('original');                       // the wipe needs only the picture or text that was checked
    showDetection(r, body, url.endsWith('picture') ? 'picture' : 'text');
  }
  const needInput = (text) => { const st = $('[data-m5-detect-status]', root); st.className = 'status error'; st.textContent = text; };
  $('[data-m5-detect-picture]', root).addEventListener('submit', (ev) => {
    ev.preventDefault();
    if (!ev.currentTarget.image.files.length) return needInput('Choose a picture first.');
    runDetection(ev.currentTarget, '/api/testing/detect/picture');
  });
  $('[data-m5-detect-text]', root).addEventListener('submit', (ev) => {
    ev.preventDefault();
    if (!ev.currentTarget.text.value) return needInput('Paste a text first.');
    runDetection(ev.currentTarget, '/api/testing/detect/text');
  });

  /* ================= signing out clears the tab, like the rest of the site ================= */
  $$('[data-logout]').forEach(b => b.addEventListener('click', () => {
    damageForm.reset();
    $('[data-m5-damage-status]', root).className = 'status';
    $('[data-m5-damage-status]', root).textContent = '';
    $('[data-m5-damage-out]', root).innerHTML = '';
    $('[data-m5-birthday-out]', root).innerHTML = '';
    $('[data-m5-banner]', root).hidden = true;
    $('[data-m5-detect-picture]', root).reset();
    $('[data-m5-detect-text]', root).reset();
    $('[data-m5-detect-status]', root).textContent = '';
    generation += 1;
    runToken += 1;
    clearDetection();
    counts = {}; expected = 0; lastSeconds = null;
    $('[data-m5-bar]', root).style.width = '0';
    $('[data-m5-counts]', root).innerHTML = '';
    resetGame();
    paintMap();
    opened = false;
  }));
})();
