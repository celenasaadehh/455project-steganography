/* Member 5: Testing tab for Stego Studio.
   Choice bar: Does it work? (the automated tests, grouped) / Damage test / Birthday attack /
   Can it be detected? (every detector on one picture or text) / Results (one chart at a time).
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

  /* ---------- tab title (Member 3's app.js sets the title from its own list) ---------- */
  $$('[data-nav="testing"]').forEach(b => b.addEventListener('click', () => {
    const title = $('[data-title]');
    if (title) title.textContent = 'Testing';
    open();
  }));

  /* ---------- choice bar ---------- */
  $$('[data-m5-tab]', root).forEach(t => t.addEventListener('click', () => {
    $$('[data-m5-tab]', root).forEach(x => { x.classList.toggle('active', x === t); x.setAttribute('aria-selected', String(x === t)); });
    $$('[data-m5-panel]', root).forEach(p => { p.hidden = p.dataset.m5Panel !== t.dataset.m5Tab; });
  }));

  function chips(box, items, current, onPick) {
    box.innerHTML = items.map(i => `<button type="button" class="m5-chip${i.value === current ? ' active' : ''}" aria-pressed="${i.value === current}" data-value="${esc(i.value)}">${esc(i.label)}</button>`).join('');
    $$('button', box).forEach(b => b.addEventListener('click', () => {
      $$('button', box).forEach(x => { x.classList.toggle('active', x === b); x.setAttribute('aria-pressed', String(x === b)); });
      onPick(b.dataset.value);
    }));
  }

  /* ---------- first open: test groups, headline numbers, charts ---------- */
  let suites = null;
  let opened = false;
  let selected = '';            // '' = all test files, otherwise one file
  async function open() {
    if (opened) return;
    opened = true;
    const [s, r] = await Promise.all([call('/api/testing/suites'), call('/api/testing/results')]);
    if (s.ok) {
      suites = s;
      chips($('[data-m5-groups]', root), [{ value: '', label: `All (${s.total})` }, ...s.files.map(f => ({ value: f.file, label: `${f.short} (${f.count})` }))],
        selected, (value) => { selected = value; showGroups(); updateRunLabel(); });
      renderGroups(s.files.flatMap(f => f.classes.flatMap(c => c.tests.map(t => ({ file: f.file, cls: c.cls, test: t })))));
      updateRunLabel();
    } else {
      opened = false;
      showBanner('fail', s.error || 'The test list could not be loaded.');
    }
    if (r.ok) renderResults(r);
  }

  const fileInfo = (file) => (suites?.files || []).find(f => f.file === file) || { title: file, summary: '', short: file };

  function updateRunLabel() {
    const btn = $('[data-m5-run]', root);
    if (running) return;
    const f = selected && fileInfo(selected);
    btn.textContent = f ? `Run the ${f.count} ${f.short.toLowerCase()} tests` : `Run all ${suites ? suites.total : ''} tests`;
  }

  function showGroups() {
    for (const [file, g] of groups) g.el.hidden = Boolean(selected) && file !== selected;
  }

  function renderResults(r) {
    const tiles = [{ value: String(r.tests), label: 'automated tests', note: 'on the team\'s real code, the real website and the experiments' }, ...r.numbers];
    $('[data-m5-tiles]', root).innerHTML = tiles.map(t =>
      `<div class="m5-tile"><b>${esc(t.value)}</b><span>${esc(t.label)}</span>${t.note ? `<small>${esc(t.note)}</small>` : ''}</div>`).join('');
    const show = (file) => {
      const c = r.charts.find(x => x.file === file);
      $('[data-m5-chart]', root).innerHTML = c ? `<figcaption>${esc(c.caption)}</figcaption><a href="/member5/results/${esc(c.file)}" target="_blank" rel="noopener"><img src="/member5/results/${esc(c.file)}" alt="${esc(c.caption)}"></a>` : '';
    };
    if (r.charts.length) {
      chips($('[data-m5-chart-choice]', root), r.charts.map(c => ({ value: c.file, label: c.short || c.caption })), r.charts[0].file, show);
      show(r.charts[0].file);
    }
  }

  /* ---------- test groups: one card per test file, the tests folded inside ---------- */
  let rows = new Map();          // "file.cls.test" -> row element
  let groups = new Map();        // file -> { el, total, done, bad, list }

  function groupCard(file, total) {
    const f = fileInfo(file);
    const box = document.createElement('section');
    box.className = 'm5-card m5-group';
    box.innerHTML = `<header><div><h3>${esc(f.title)}</h3><p class="m5-muted">${esc(f.summary)}</p></div>` +
      `<span class="m5-pill" data-pill>${total} tests</span></header>` +
      `<button type="button" class="m5-link" aria-expanded="false" data-toggle>Show the ${total} tests</button><div class="m5-group-list" data-list hidden></div>`;
    const list = $('[data-list]', box);
    $('[data-toggle]', box).addEventListener('click', (ev) => {
      list.hidden = !list.hidden;
      ev.currentTarget.setAttribute('aria-expanded', String(!list.hidden));
      ev.currentTarget.textContent = `${list.hidden ? 'Show' : 'Hide'} the ${total} tests`;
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
    // Same order as the choice bar (the runner reports files in alphabetical order).
    const order = (suites?.files || []).map(f => f.file);
    const rank = (file) => (order.includes(file) ? order.indexOf(file) : order.length);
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
    showGroups();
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
    const parts = [['pass', 'passed'], ['fail', 'failed'], ['error', 'crashed'], ['expected failure', 'known issues'], ['skip', 'skipped'], ['unexpected success', 'fixed known issues']];
    $('[data-m5-counts]', root).innerHTML = expected ? `<span><b>${done}</b> / ${expected} run</span>` +
      parts.filter(([k]) => counts[k]).map(([k, label]) => `<span class="${STATUS[k].cls}"><b>${counts[k]}</b> ${label}</span>`).join('') : '';
  }

  function applyEvent(e) {
    if (e.type === 'plan') {
      expected = e.tests.length;
      renderGroups(e.tests);
      counts = {};
      updateCounts();
      return;
    }
    if (e.type === 'test') {
      const li = rows.get(`${e.file}.${e.cls}.${e.test}`) || addRow(e);
      counts[e.status] = (counts[e.status] || 0) + 1;
      updateCounts();
      const s = STATUS[e.status] || STATUS.error;
      li.className = `m5-test ${s.cls}`;
      li.querySelector('.m5-ic').textContent = s.icon;
      li.querySelector('.m5-ms').textContent = e.status === 'pass' ? `${e.ms < 1 ? '<1' : Math.round(e.ms)} ms` : s.label;
      if (e.detail) li.dataset.detail = e.detail;
      const g = groups.get(e.file);
      if (g) {
        g.done += 1;
        const bad = ['fail', 'error'].includes(e.status);
        if (bad) {
          g.bad += 1;
          if (g.list.hidden) $('[data-toggle]', g.el).click();      // open the group so the red test shows
        }
        if (['expected failure', 'unexpected success'].includes(e.status)) g.known += 1;
        if (['skip', 'not run'].includes(e.status)) g.skipped += 1;
        const passed = g.total - g.bad - g.known - g.skipped;
        const extra = [g.known ? `${g.known} known issue${g.known > 1 ? 's' : ''}` : '', g.skipped ? `${g.skipped} skipped` : ''].filter(Boolean).join(', ');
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
      if (e.crashed) { showBanner('fail', e.detail || 'The test run stopped unexpectedly.'); return; }
      const bad = (e.fail || 0) + (e.error || 0);
      const passed = e.pass || 0;
      const extra = [e['expected failure'] ? `${e['expected failure']} known issue${e['expected failure'] > 1 ? 's' : ''}` : '', e.skip ? `${e.skip} skipped` : '',
        e['unexpected success'] ? `${e['unexpected success']} known issues now fixed (remove their expected-failure mark)` : '',
        notRun ? `${notRun} not run` : ''].filter(Boolean).join(', ');
      const when = `in ${e.seconds} s${extra ? ` (${esc(extra)})` : ''}.`;
      if (bad) showBanner('fail', `<b>${bad} of ${e.total} tests failed</b> ${when} The red group shows which.`, false);
      else if (passed === e.total) showBanner('pass', `<b>All ${e.total} tests passed</b> ${when}`, false);
      else showBanner('pass', `<b>${passed} of ${e.total} tests passed</b> and none failed ${when}`, false);
    }
  }

  let running = false;
  $('[data-m5-run]', root).addEventListener('click', async (ev) => {
    if (running) return;
    const btn = ev.currentTarget;
    running = true; btn.disabled = true; btn.textContent = 'Running…';
    $('[data-m5-banner]', root).hidden = true;
    counts = {}; expected = 0; updateCounts();
    const started = performance.now();
    const clock = setInterval(() => { $('[data-m5-elapsed]', root).textContent = `${((performance.now() - started) / 1000).toFixed(1)} s`; }, 100);
    const body = new FormData(); body.append('file', selected);
    const start = await call('/api/testing/run', { method: 'POST', body });
    const finish = () => { clearInterval(clock); $('[data-m5-elapsed]', root).textContent = ''; running = false; btn.disabled = false; updateRunLabel(); };
    if (!start.ok) { finish(); showBanner('fail', start.error || 'The tests could not be started.'); return; }
    if (start.joined) showBanner('pass', `A run of ${start.file ? fileInfo(start.file).title : 'all test files'} was already going (started from another tab or by another user). Showing it.`);
    // Events are shown one after another (not all at once), so the run can be followed step by step.
    const queue = [];
    let since = 0, finished = false;
    const poller = (async () => {
      while (!finished) {
        const r = await call(`/api/testing/run/${start.run}?since=${since}`);
        if (!r.ok) { queue.push({ type: 'done', crashed: true, detail: `Lost contact with the test run (${r.error}). Click Run again to see it.` }); break; }
        queue.push(...r.events); since = r.next;
        if (r.done) break;
        await sleep(250);
      }
      finished = true;
    })();
    while (!finished || queue.length) {
      if (!queue.length) { await sleep(40); continue; }
      queue.splice(0, Math.max(1, Math.ceil(queue.length / 25))).forEach(applyEvent);
      await sleep(18);
    }
    await poller;
    finish();
  });

  /* ---------- damage test and birthday attack: steps shown one by one ---------- */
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
      setTimeout(() => li.classList.remove('enter'), 400);  // play once, not again when the panel is shown again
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

  /* ---------- "Can it be detected?": verdict first, each check one line, details on click ---------- */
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
        `${s.image ? `<img class="m5-lsb" src="${esc(s.image)}" alt="${alt}">` : ''}${s.curve ? curveSvg(s.curve) : ''}</div>`;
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
    renderChecks($('[data-m5-detect-out]', root), r.steps);
    lastChecked = { body, kind };
    $('[data-m5-wipe]', root).hidden = false;
  }

  /* ---------- the censor's answer: wipe any hidden message ---------- */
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

  /* ---------- signing out clears the tab, like the rest of the site ---------- */
  $$('[data-logout]').forEach(b => b.addEventListener('click', () => {
    damageForm.reset();
    $('[data-m5-damage-status]', root).className = 'status';
    $('[data-m5-damage-status]', root).textContent = '';
    $('[data-m5-damage-out]', root).innerHTML = '';
    $('[data-m5-birthday-out]', root).innerHTML = '';
    $('[data-m5-banner]', root).hidden = true;
    $('[data-m5-detect-picture]', root).reset();
    $('[data-m5-detect-text]', root).reset();
    $('[data-m5-detect-out]', root).innerHTML = '';
    $('[data-m5-detect-verdict]', root).hidden = true;
    $('[data-m5-detect-status]', root).textContent = '';
    generation += 1;
    clearDetection();
    opened = false;
  }));
})();
