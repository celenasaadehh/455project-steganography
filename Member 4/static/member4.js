/* Member 4: Learn tab (10 parts, walkthroughs, labs, quiz, Ask) + History tab for Stego Studio. */
(() => {
  // Folder this script was loaded from, used to load the Ask assistant's answers (member4-ask.js) when needed.
  const M4_STATIC = (document.currentScript?.src || '/member4/static/member4.js').replace(/[^/]*$/, '');
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = (n, d = 0) => Number(n).toLocaleString(undefined, { maximumFractionDigits: d });

  async function post(url, form) {
    try {
      const res = await fetch(url, { method: 'POST', body: form });
      return await res.json();
    } catch { return { ok: false, error: 'Cannot reach the server.' }; }
  }
  function setStatus(el, text, kind = 'error') { el.className = `status ${text ? kind : ''}`; el.textContent = text || ''; }
  function busy(btn, on) {
    if (on) { btn.dataset.label = btn.innerHTML; btn.disabled = true; btn.innerHTML = '<span class="spin"></span>Working…'; }
    else { btn.disabled = false; btn.innerHTML = btn.dataset.label; }
  }
  function toast(text) {
    const t = $('[data-toast]'); if (!t) return;
    t.textContent = text; t.hidden = false;
    clearTimeout(toast.t); toast.t = setTimeout(() => { t.hidden = true; }, 2400);
  }

  /* ---------- shared pieces ---------- */
  function bitsHtml(parts) {
    let out = '', n = 0;
    for (const p of parts) for (const b of p.bits) {
      out += `<span class="${p.cls}">${b}</span>`;
      if (++n % 8 === 0) out += '<span class="gap"></span>';
    }
    return `<div class="m4-bits">${out}</div>`;
  }
  function charTable(rows) {
    return `<div class="m4-table-wrap"><table class="m4-table"><thead><tr><th>Character</th><th>Unicode</th><th>Byte value(s)</th><th>Bits</th></tr></thead><tbody>${
      rows.map(r => `<tr><td style="font-size:16px">${r.char === ' ' ? '<span class="m4-muted">(space)</span>' : esc(r.char)}</td><td class="m4-mono">${r.code}</td><td class="m4-mono">${r.bytes.join(', ')}</td><td class="m4-mono">${r.bits.join(' ')}</td></tr>`).join('')
    }</tbody></table></div>`;
  }
  const stat = (v, k) => `<div class="m4-stat"><b>${v}</b><span>${k}</span></div>`;

  // Walkthrough player: numbered steps, Back/Next, Play/Pause with a speed setting, and optional
  // "Predict first" questions (step.predict = { q, opts, c, why }) that hide the step until answered.
  const SPEEDS = { slow: 14000, normal: 9000, fast: 5000 };
  let stopOtherPlayer = null;   // only one walkthrough plays at a time
  function stepper(root, steps) {
    let cur = 0, playing = false, timer = null;
    const seen = new Set(), picked = {};
    let speed = (() => { try { return localStorage.getItem('m4_walk_speed') || 'normal'; } catch { return 'normal'; } })();
    if (!SPEEDS[speed]) speed = 'normal';
    const stop = () => { playing = false; clearTimeout(timer); timer = null; };
    const halt = () => { if (playing) { stop(); draw(); } };   // used when another walkthrough starts or the part is left
    function go(i, byUser) {
      if (byUser) stop();
      cur = Math.max(0, Math.min(steps.length - 1, i));
      draw();
      root.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    function draw() {
      seen.add(cur);
      const st = steps[cur], p = st.predict, waiting = p && !(cur in picked) && !playing;
      const last = cur === steps.length - 1;
      root.innerHTML = `<div class="m4-dots">${steps.map((x, i) => `<button class="m4-dot ${i === cur ? 'active' : seen.has(i) ? 'done' : ''}" data-i="${i}">${i + 1}. ${esc(x.title)}</button>`).join('')}</div>
        <div class="m4-play">
          <button type="button" class="btn ${playing ? 'secondary' : 'primary'} m4-small-btn" data-play aria-pressed="${playing}">${playing ? '❚❚ Pause' : (last ? '↺ Play from the start' : '▶ Play')}</button>
          <label class="m4-speed">Speed <select data-speed>${Object.keys(SPEEDS).map(k => `<option value="${k}" ${k === speed ? 'selected' : ''}>${k[0].toUpperCase() + k.slice(1)}</option>`).join('')}</select></label>
          ${playing ? `<span class="m4-playbar" aria-hidden="true"><i style="animation-duration:${SPEEDS[speed]}ms"></i></span>` : ''}
        </div>
        <h3 class="m4-stephead">Step ${cur + 1} of ${steps.length}: ${esc(st.title)}</h3>
        ${p ? `<div class="m4-predict" data-predict></div>` : ''}
        <div class="m4-stepbody" ${waiting ? 'hidden' : ''}></div>
        <div class="m4-nav"><button class="btn ghost" data-prev ${cur === 0 ? 'disabled' : ''}>← Back</button><button class="btn primary" data-next ${last ? 'disabled' : ''}>Next →</button></div>`;
      const body = $('.m4-stepbody', root);
      st.render(body);
      if (p) drawPredict($('[data-predict]', root), p, body);
      $$('.m4-dot', root).forEach(b => b.onclick = () => go(+b.dataset.i, true));
      $('[data-prev]', root).onclick = () => go(cur - 1, true);
      $('[data-next]', root).onclick = () => go(cur + 1, true);
      $('[data-play]', root).onclick = () => {
        if (playing) { stop(); draw(); return; }
        if (stopOtherPlayer && stopOtherPlayer !== halt) stopOtherPlayer();
        stopOtherPlayer = halt;
        playing = true;
        if (last) go(0); else draw();
        tick();
      };
      $('[data-speed]', root).onchange = (e) => {
        speed = e.target.value;
        try { localStorage.setItem('m4_walk_speed', speed); } catch { /* ignore */ }
        if (playing) { draw(); tick(); }
      };
    }
    function tick() {
      clearTimeout(timer);
      if (!playing) return;
      timer = setTimeout(() => {
        if (!playing || !root.isConnected) { stop(); return; }
        if (root.closest('[hidden]')) { stop(); draw(); return; }   // the part was left: stop and show ▶ Play again
        if (cur >= steps.length - 1) { stop(); draw(); return; }
        go(cur + 1); tick();
      }, SPEEDS[speed]);
    }
    function drawPredict(box, p, body) {
      const show = (i) => {
        const ok = i === p.c;
        box.innerHTML = `<p class="m4-qtext"><span class="m4-predtag">Predict first</span> ${esc(p.q)}</p>
          <div class="m4-qopts">${p.opts.map((o, j) => `<button type="button" class="m4-qopt ${j === p.c ? 'right' : j === i ? 'wrong' : ''}" disabled>${esc(o)}</button>`).join('')}</div>
          <p class="m4-qwhy">${i === -1 ? '<b>Answer:</b>' : `<b class="${ok ? 'm4-ok' : 'm4-bad'}">${ok ? 'Correct.' : 'Not quite.'}</b>`} ${esc(p.why)}</p>`;
        body.hidden = false;
      };
      if (cur in picked) return show(picked[cur]);
      if (playing) return show(-1);   // while playing, show the answer straight away
      box.innerHTML = `<p class="m4-qtext"><span class="m4-predtag">Predict first</span> ${esc(p.q)}</p>
        <div class="m4-qopts">${p.opts.map((o, j) => `<button type="button" class="m4-qopt" data-o="${j}">${esc(o)}</button>`).join('')}</div>
        <button type="button" class="m4-linkbtn" data-skip>Skip, just show me</button>`;
      box.onclick = (e) => {
        const b = e.target.closest('[data-o]'), skip = e.target.closest('[data-skip]');
        if (!b && !skip) return;
        picked[cur] = b ? +b.dataset.o : -1;
        box.onclick = null;
        show(picked[cur]);
      };
    }
    root.hidden = false; draw();
    root.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  // Shuffles the options of a "Predict first" question, keeping track of the right one.
  function predict(q, right, wrong, why) {
    const opts = [...new Set([right, ...wrong])].filter(o => o !== undefined);
    for (let i = opts.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [opts[i], opts[j]] = [opts[j], opts[i]]; }
    return { q, opts, c: opts.indexOf(right), why };
  }

  /* ---------- tabs ---------- */
  $$('[data-m4-tab]').forEach(t => t.addEventListener('click', () => {
    $$('[data-m4-tab]').forEach(x => x.classList.toggle('active', x === t));
    $$('[data-m4-panel]').forEach(p => { p.hidden = p.dataset.m4Panel !== t.dataset.m4Tab; });
  }));

  /* ================= LEARN: 10 PARTS ================= */
  const learn = $('[data-m4-learn]');
  const store = {   // remembers the open part and visited parts in this browser (silently skipped if storage is blocked)
    get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* ignore */ } },
  };
  // Back/Next use the same short names as the part buttons ("Extra options", not the longer heading).
  const PARTS = learn ? $$('[data-m4-part]', learn).map(p => {
    const btn = $(`[data-m4-subnav] [data-m4-go="${p.dataset.m4Part}"]`, learn);
    return { id: p.dataset.m4Part, title: btn ? btn.textContent.replace(/^\d+/, '').trim() : p.dataset.m4Part };
  }) : [];
  const seen = new Set(store.get('m4_learn_seen', []).filter(id => PARTS.some(p => p.id === id)));

  function showPart(id, scroll = true) {
    if (!learn) return;
    const i = Math.max(0, PARTS.findIndex(p => p.id === id));
    id = PARTS[i].id;
    $$('[data-m4-part]', learn).forEach(p => { p.hidden = p.dataset.m4Part !== id; });
    $$('[data-m4-subnav] [data-m4-go]', learn).forEach(b => {
      const on = b.dataset.m4Go === id;
      b.classList.toggle('active', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
      b.classList.toggle('done', seen.has(b.dataset.m4Go) && !on);
    });
    seen.add(id);
    store.set('m4_learn_seen', [...seen]);
    store.set('m4_learn_part', id);
    const n = seen.size, total = PARTS.length;
    $('[data-m4-progress-bar]', learn).style.width = `${(n / total) * 100}%`;
    $('[data-m4-progress-text]', learn).textContent = n === total ? `All ${total} parts visited` : `${n} of ${total} parts visited`;
    const prev = PARTS[i - 1], next = PARTS[i + 1];
    $('[data-m4-partnav]', learn).innerHTML =
      (prev ? `<button class="btn secondary" data-m4-go="${prev.id}">← ${i}. ${esc(prev.title)}</button>` : '<span></span>') +
      (next ? `<button class="btn primary" data-m4-go="${next.id}">${i + 2}. ${esc(next.title)} →</button>` : '<span></span>');
    $('[data-m4-subnav] .active', learn)?.scrollIntoView({ block: 'nearest', inline: 'center' });
    if (id !== 'walk' && stopOtherPlayer) stopOtherPlayer();
    if (id === 'walk' || id === 'labs') loadPickers();
    if (id === 'quiz') drawQuiz();
    if (id === 'ask') openAsk();
    if (scroll) learn.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
  // Any button with data-m4-go (part buttons, Back/Next, links inside answers) opens that part.
  learn?.addEventListener('click', (e) => {
    const go = e.target.closest('[data-m4-go]');
    if (go) { e.preventDefault(); showPart(go.dataset.m4Go); }
  });
  // Left/right arrow keys move between part buttons, as in any tab list.
  $('[data-m4-subnav]', learn || document)?.addEventListener('keydown', (e) => {
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    const btns = $$('[data-m4-subnav] [data-m4-go]', learn);
    const i = btns.indexOf(document.activeElement); if (i < 0) return;
    const j = (i + (e.key === 'ArrowRight' ? 1 : btns.length - 1)) % btns.length;
    btns[j].focus(); showPart(btns[j].dataset.m4Go, false);
  });

  /* lab tabs inside part 7 */
  $$('[data-m4-labtab]').forEach(t => t.addEventListener('click', () => {
    $$('[data-m4-labtab]').forEach(x => x.classList.toggle('active', x === t));
    $$('[data-m4-labpanel]').forEach(p => { p.hidden = p.dataset.m4Labpanel !== t.dataset.m4Labtab; });
  }));

  /* ================= QUIZ ================= */
  // A bank of 22 questions: each try shows 5 of them, in a random order, with the answers shuffled too.
  // c = index of the right answer in a; part = the Learn part that explains it.
  const QUIZ = [
    { q: 'What does steganography hide?', a: ['What a message says', 'That a message exists at all', 'Who sent the message'], c: 1,
      why: 'Encryption hides what a message says; steganography hides that there is a message at all.', part: 'basics' },
    { q: 'Changing the last bit of a colour value changes it by…', a: ['At most 1 (out of 255)', 'About 10', 'Half its value'], c: 0,
      why: 'The last bit is worth 1, so the value moves by at most 1 out of 255, which no eye can see.', part: 'pictures' },
    { q: 'Why does PNG mode hide only in the busy parts of a picture?', a: ['They hold more bits', 'Tiny changes blend into texture there', 'Busy parts make smaller files'], c: 1,
      why: 'In texture like leaves or waves, a change of 1 disappears; in a smooth sky it could stand out to detectors.', part: 'pictures' },
    { q: 'With matrix embedding, how many of the 7 values change to hide 3 bits?', a: ['At most 1', 'Exactly 3', 'All 7'], c: 0,
      why: 'The XOR trick means at most one value changes by 1, about 41% fewer changes than plain LSB.', part: 'pictures' },
    { q: 'You want to send a stego picture as a normal WhatsApp photo. Which format do you pick?', a: ['PNG', 'JPEG · WhatsApp-safe', 'BMP'], c: 1,
      why: 'Chat apps re-compress photos as JPEG, which erases a PNG secret. JPEG · WhatsApp-safe is built to survive that. PNG and BMP must be sent as files.', part: 'pictures' },
    { q: 'Why should you use your own photo instead of a gallery picture for a real secret?', a: ['Gallery pictures hold less', 'Gallery pictures are public, so comparing shows every change', 'Gallery pictures cannot be locked'], c: 1,
      why: 'Anyone can download the original gallery picture and compare it with yours to see exactly what changed.', part: 'pictures' },
    { q: 'In English text, how many bits does one invisible character carry?', a: ['1', '2', '8'], c: 1,
      why: 'Four different invisible characters means each one stands for 2 bits (00, 01, 10 or 11).', part: 'text' },
    { q: 'If the sentence has Arabic letters, how many bits does one invisible character carry?', a: ['1', '2', '4'], c: 0,
      why: 'Only two characters are used with Arabic text, so each carries 1 bit and they never break how letters join.', part: 'text' },
    { q: 'Where do the invisible characters go in your sentence?', a: ['Spread out after the spaces', 'They replace some letters', 'In a separate hidden file'], c: 0,
      why: 'They are shared out, in order, a few after each space, so the visible words do not change.', part: 'text' },
    { q: 'After hiding a secret in a sentence, the text…', a: ['Gets shorter', 'Stays exactly the same length', 'Gets longer, though it looks the same'], c: 2,
      why: 'Each secret byte adds 4 invisible characters. They take no space on screen, but a character counter would notice.', part: 'text' },
    { q: 'What happens if someone types the wrong password?', a: ['They see scrambled text', 'Reveal refuses to show anything', 'They see half the secret'], c: 1,
      why: 'AES-GCM checks a 16-byte seal; with a wrong password the seal fails and Reveal refuses.', part: 'lock' },
    { q: 'What does scrypt do?', a: ['Turns the password into a key, slowly on purpose', 'Compresses the picture', 'Chooses the busy areas'], c: 0,
      why: 'scrypt is deliberately slow, so guessing millions of passwords becomes very expensive.', part: 'lock' },
    { q: 'Without the lock, what checks that a hidden secret was not changed?', a: ['AES-GCM', 'Only a CRC, which an attacker can fool', 'Nothing at all'], c: 1,
      why: 'A CRC catches accidents, but the birthday attack finds a fake secret with the same CRC in about 80,000 tries.', part: 'lock' },
    { q: 'In automatic mode, who can reveal the secret?', a: ['Anyone who gets the picture', 'Any signed-in user', 'Only the chosen receiver, signed in'], c: 2,
      why: 'The server keeps the key for that receiver\'s account only. Anyone else gets nothing.', part: 'lock' },
    { q: 'Is automatic mode end-to-end encryption?', a: ['Yes', 'No: the server holds the keys', 'Only for pictures'], c: 1,
      why: 'It is a trusted-server design: the server could unlock the secret. For full privacy, share a password another way.', part: 'lock' },
    { q: 'Why does self-destruct need the password lock?', a: ['Without encryption, anyone could edit the date', 'The date is too long to hide otherwise', 'It doesn\'t, it works without one'], c: 0,
      why: 'Inside the encrypted part, changing the date breaks the seal. Without the lock, the date could be edited and the CRC recomputed.', part: 'extras' },
    { q: 'You intercept only one of the two "split" pictures. What can you learn?', a: ['Half the secret', 'The first letters', 'Nothing: it is random noise'], c: 2,
      why: 'Each half alone is like a one-time pad: random noise. Only both together give the secret.', part: 'extras' },
    { q: 'Your secret is too long for one picture. What can you do?', a: ['Add more pictures (up to 10)', 'Nothing, it must be shortened', 'Use a longer password'], c: 0,
      why: 'The secret is cut into numbered pieces, one per picture, and Reveal puts them back in order.', part: 'extras' },
    { q: 'You send a stego PNG through a chat app that resizes photos. What happens?', a: ['The secret survives', 'The secret is lost', 'The secret gets shorter'], c: 1,
      why: 'Resizing and JPEG conversion recalculate the pixels, which erases the tiny changes. Send a PNG as a file, or hide it as JPEG · WhatsApp-safe.', part: 'labs' },
    { q: 'Which picture format is harder for detection software to find?', a: ['PNG', 'JPEG · WhatsApp-safe', 'They are the same'], c: 0,
      why: 'To survive chat apps, JPEG mode changes the picture far more (about 34–40 dB against 60–90 dB in PNG), which makes it much easier to detect.', part: 'compare' },
    { q: 'A censor randomises the last bit of every value in your PNG stego picture. What happens?', a: ['The secret survives', 'The secret is destroyed, without the censor ever finding it', 'The censor can now read the secret'], c: 1,
      why: 'Wiping last bits destroys any last-bit secret, found or not. Only the JPEG mode survives it.', part: 'compare' },
    { q: 'Even with a password, what can someone with our code still tell about a stego picture?', a: ['The secret message', 'The password', 'That it holds a secret, and how long it is'], c: 2,
      why: 'The header is public by design, so the fact and size of the secret show. The password protects only its content.', part: 'compare' },
  ];
  const QUIZ_SIZE = 5;
  const shuffled = (list) => { const a = [...list]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  let quizDrawn = false;
  function drawQuiz(reset = false) {
    const box = $('[data-m4-quiz]'); if (!box || (quizDrawn && !reset)) return;
    quizDrawn = true;
    // pick 10 questions and shuffle each one's answers (remembering which one is right)
    const round = shuffled(QUIZ).slice(0, QUIZ_SIZE).map(x => ({ ...x, opts: shuffled(x.a.map((text, j) => ({ text, right: j === x.c }))) }));
    const answered = {};
    box.innerHTML = `<div class="m4-quizscore" data-m4-quizscore>0 of ${round.length} answered</div>` + round.map((x, i) => `
      <div class="m4-qcard" data-q="${i}">
        <p class="m4-qtext"><b>${i + 1}.</b> ${esc(x.q)}</p>
        <div class="m4-qopts">${x.opts.map((o, j) => `<button type="button" class="m4-qopt" data-o="${j}">${esc(o.text)}</button>`).join('')}</div>
        <div class="m4-qwhy" hidden></div>
      </div>`).join('') + `<div class="m4-row" style="justify-content:flex-end"><button type="button" class="btn secondary" data-m4-quizreset>New questions</button></div>`;
    box.onclick = (e) => {
      if (e.target.closest('[data-m4-quizreset]')) { drawQuiz(true); box.scrollIntoView({ behavior: 'smooth', block: 'start' }); return; }
      const b = e.target.closest('.m4-qopt'); if (!b) return;
      const card = b.closest('[data-q]'), i = +card.dataset.q, x = round[i];
      if (i in answered) return;
      const ok = x.opts[+b.dataset.o].right;
      answered[i] = ok;
      $$('.m4-qopt', card).forEach(o => {
        o.disabled = true;
        if (x.opts[+o.dataset.o].right) o.classList.add('right');
        else if (o === b) o.classList.add('wrong');
      });
      const why = $('.m4-qwhy', card);
      why.hidden = false;
      why.innerHTML = `<b class="${ok ? 'm4-ok' : 'm4-bad'}">${ok ? 'Correct.' : 'Not quite.'}</b> ${esc(x.why)} <button type="button" class="m4-linkbtn" data-m4-go="${x.part}">Read more</button>`;
      const n = Object.keys(answered).length, right = Object.values(answered).filter(Boolean).length;
      $('[data-m4-quizscore]', box).innerHTML = n < round.length
        ? `${n} of ${round.length} answered · ${right} correct`
        : `<b>Done: ${right} of ${round.length} correct.</b> ${right === round.length ? 'Perfect score!' : right >= 4 ? 'Well done.' : 'Check the "Read more" links and try again.'} Press "New questions" for another round.`;
    };
  }

  /* ================= ASK (answers live in member4-ask.js, loaded the first time) ================= */
  let askLoading = null;
  function openAsk() {
    if (window.M4Ask) { window.M4Ask.init($('[data-m4-ask]')); return; }
    if (askLoading) return;
    askLoading = new Promise((resolve, reject) => {
      const sc = document.createElement('script');
      sc.src = M4_STATIC + 'member4-ask.js';
      sc.onload = resolve; sc.onerror = reject;
      document.head.appendChild(sc);
    }).then(() => window.M4Ask?.init($('[data-m4-ask]')))
      .catch(() => { const c = $('[data-m4-chat]'); if (c) c.innerHTML = '<p class="status error">The question assistant could not load. Refresh the page and try again.</p>'; askLoading = null; });
  }

  if (learn) showPart(store.get('m4_learn_part', 'basics'), false);

  /* ---------- picture pickers (Member 3's gallery), one per [data-m4-lab] ---------- */
  const pickers = {};            // lab name -> { gallery, file }
  let galleryItems = null;
  async function loadPickers() {
    if (!galleryItems) {
      let data;
      try { data = await (await fetch('/api/gallery')).json(); } catch { data = null; }
      if (!data?.ok) {
        $$('[data-m4-picker]').forEach(box => { box.innerHTML = '<span class="m4-muted">Could not load the gallery. You can still upload a picture.</span>'; });
        return;
      }
      galleryItems = data.items;
    }
    $$('[data-m4-lab]').forEach(lab => {
      const box = $('[data-m4-picker]', lab); if (!box || box.dataset.ready) return;
      const name = lab.dataset.m4Lab, state = pickers[name] = { gallery: null, file: null };
      box.dataset.ready = '1';
      box.innerHTML = galleryItems.map(g => `<button type="button" class="m4-pick" data-id="${esc(g.id)}" title="${esc(g.name)}"><img src="${esc(g.thumb_url)}" alt="" loading="lazy">${esc(g.name)}</button>`).join('');
      const up = $('[data-m4-upload]', lab);
      const choose = (id) => {
        state.gallery = id; state.file = null; if (up) up.value = '';
        $$('.m4-pick', box).forEach(b => b.classList.toggle('active', b.dataset.id === id));
      };
      $$('.m4-pick', box).forEach(b => b.onclick = () => choose(b.dataset.id));
      up?.addEventListener('change', (e) => {
        const f = e.target.files[0]; if (!f) return;
        state.file = f; state.gallery = null;
        $$('.m4-pick', box).forEach(b => b.classList.remove('active'));
      });
      const want = galleryItems.find(g => String(g.id) === box.dataset.default) || galleryItems[0];
      if (want) choose(String(want.id));
    });
  }
  /** Adds the chosen picture of a lab to a form; returns false if nothing is chosen. */
  function addPicture(name, form) {
    const p = pickers[name];
    if (!p || (!p.gallery && !p.file)) return false;
    if (p.file) form.append('image', p.file); else form.append('gallery', p.gallery);
    return true;
  }

  /* ================= PICTURE WALKTHROUGH ================= */
  function groupCard(g, i) {
    const ones = g.values.map((v, k) => (v.before & 1) ? k + 1 : null).filter(Boolean);
    const rows = g.values.map((v, k) => {
      const pos = k + 1, flip = pos === g.flip;
      const b = v.before.toString(2).padStart(8, '0'), a = v.after.toString(2).padStart(8, '0');
      return `<tr><td>${pos}</td><td>${v.channel} (${v.x},${v.y})</td><td>${v.before} = ${b.slice(0, 7)}<span class="lsb">${b[7]}</span></td><td class="${flip ? 'flip' : ''}">${v.after} = ${a.slice(0, 7)}<span class="lsb">${a[7]}</span></td></tr>`;
    }).join('');
    const result = g.flip
      ? `They give <b>${g.syndrome_before}</b> but we need <b>${g.target}</b>. ${g.syndrome_before} XOR ${g.target} = ${g.flip.toString(2).padStart(3, '0')} = <b>${g.flip}</b>, so only value <b>#${g.flip}</b> changes by 1.`
      : `They already give <b>${g.target}</b>: <b>nothing changes</b>.`;
    return `<div class="m4-group">
      <div><span class="tag ${g.part}">${g.part === 'header' ? 'header' : 'message'}</span> Group ${i + 1} hides the bits <b class="m4-mono">${g.target}</b></div>
      <table><thead><tr><th>#</th><th>Colour (x,y)</th><th>Before</th><th>After</th></tr></thead><tbody>${rows}</tbody></table>
      <p class="result m4-muted">Values whose last bit is 1: ${ones.length ? ones.map(p => '#' + p).join(', ') : 'none'} → XOR = <b>${g.syndrome_before}</b>.<br>${result}</p>
    </div>`;
  }

  function imageSteps(t) {
    const s = t.stats;
    const hdrBits = t.header.bits, bodyBits = t.body.bits;
    const psnr = s.psnr == null ? '∞ (identical)' : fmt(s.psnr, 1) + ' dB';
    // "Predict first" questions use this run's real numbers.
    const nChars = t.table.length, nBits = t.message_bytes * 8;
    const gi = Math.max(0, t.groups.findIndex(g => g.flip && g.part !== 'header')), g = t.groups[gi] || t.groups[0];
    const groupQ = g && g.flip
      ? predict(`Group ${gi + 1} below "says" ${g.syndrome_before}, but it must hide ${g.target}. Which value has to change?`,
          `Value #${g.flip}`, [1, 2, 3, 4, 5, 6, 7].filter(k => k !== g.flip).sort(() => Math.random() - 0.5).slice(0, 2).map(k => `Value #${k}`).concat(['Three values, one per bit']),
          `${g.syndrome_before} XOR ${g.target} = ${g.flip.toString(2).padStart(3, '0')} = ${g.flip}, so only value #${g.flip} changes, by 1.`)
      : null;
    return [
      { title: 'Message → bits', predict: predict(`Your message has ${nChars} character${nChars === 1 ? '' : 's'}. How many bits will it become?`,
          fmt(nBits), [fmt(nChars), fmt(nChars * 2), fmt(nBits * 2)],
          `Every byte is 8 bits. ${t.message_bytes === nChars ? 'Each of these characters is 1 byte' : 'Some characters (like Arabic letters or emoji) take 2 to 4 bytes'}, so ${t.message_bytes} bytes × 8 = ${fmt(nBits)} bits.`),
        render: el => {
        el.innerHTML = `<p>Computers store text as numbers. Each character becomes one or more <b>bytes</b> (UTF-8), and each byte is <b>8 bits</b>.</p>${charTable(t.table)}
          <p>Your message is <b>${t.message_bytes} bytes = ${t.message_bytes * 8} bits</b>.</p>`;
      } },
      { title: 'Build what gets hidden', render: el => {
        el.innerHTML = `<p>The app hides more than your message. First comes a <b>${t.header.bytes}-byte header</b>, read out of this exact picture:</p>
          <div class="m4-table-wrap"><table class="m4-table"><thead><tr><th>Field</th><th>Size</th><th>Value in your picture</th><th>Why</th></tr></thead><tbody>
          ${t.header.fields.map(f => `<tr><td><b>${esc(f.name)}</b></td><td>${f.size} B</td><td class="m4-mono">${esc(f.value)}</td><td class="m4-muted">${esc(f.why)}</td></tr>`).join('')}</tbody></table></div>
          <p>Then the message itself (${t.body.bytes} bytes):</p>
          ${t.encrypted
            ? `<div class="m4-note warn"><b>Locked.</b> The message was encrypted with your password, so what gets hidden looks like random noise:<div class="m4-hex">${esc(t.body.hex)}…</div>That is ${t.message_bytes} bytes of message + 16 bytes of authentication tag.</div>`
            : `<div class="m4-note">Not locked: your message bytes are hidden as they are, followed by a 4-byte CRC check that detects damage. <b>Anyone with our app could reveal it.</b></div>`}
          <div class="m4-legend"><span><i style="background:#a21caf"></i>header bits</span><span><i style="background:${t.encrypted ? '#b45309' : '#15803d'}"></i>${t.encrypted ? 'encrypted message' : 'message + CRC'} bits</span></div>
          ${bitsHtml([{ bits: hdrBits, cls: 'h' }, { bits: bodyBits.slice(0, 160), cls: t.encrypted ? 'e' : 'm' }])}
          <p class="m4-muted">Total: ${fmt((t.header.bytes + t.body.bytes) * 8)} bits to hide${bodyBits.length > 160 ? ' (only part shown)' : ''}.</p>`;
      } },
      { title: 'Find the busy areas', predict: predict('Which parts of the picture will hold the secret?', 'The busy, detailed parts', ['The smooth parts, like the sky', 'The top rows, from left to right', 'Every pixel equally'],
          'Tiny changes blend into texture, so only the busier half of the 8×8 tiles is used.'),
        render: el => {
        el.innerHTML = `<p>The picture (${t.width}×${t.height}) is cut into <b>${fmt(s.tiles_total)}</b> tiles of 8×8 pixels. Each tile is scored by how much neighbouring pixels differ. Only the <b>busier half (${fmt(s.tiles_used)} tiles)</b> may hold data; smooth areas are left completely alone.</p>
          <div class="m4-pics"><figure><img src="${t.images.cover}" alt=""><figcaption>Your picture</figcaption></figure>
          <figure><img class="px" src="${t.images.texture}" alt=""><figcaption><b style="color:#4682ff">Blue</b> = busy areas that can hold data</figcaption></figure></div>
          <p>Their colour values are split into <b>groups of 7</b>. This picture has ${fmt(s.groups_total)} groups, enough for <b>${fmt(s.capacity_bytes)} bytes</b> ${t.encrypted ? 'of locked message' : 'of message'}. Your message needs only <b>${fmt(s.groups_used)}</b> of them.</p>`;
      } },
      { title: 'Hide 3 bits in each group of 7', predict: groupQ, render: el => {
        el.innerHTML = `<p>Here are the <b>real groups</b> from your picture. Number the 7 values 1–7, take the numbers of the values whose last bit is <b>1</b>, and XOR them together. The 3-bit result is what the group "says". To make it say our bits, change <b>at most one</b> value by 1.</p>
          <div class="m4-groups">${t.groups.map(groupCard).join('')}</div>
          <p class="m4-muted">The header groups always come first, in a fixed public order. The message groups are picked in a random order from the salt${t.encrypted ? ' and your password' : ''}, which is why the positions jump around.</p>`;
      } },
      { title: 'Compare the pictures', predict: predict('Will you be able to see any difference between the two pictures?', 'No, they look identical', ['Yes, the colours are a bit off', 'Yes, there is a faint pattern'],
          'Each changed value moves by only 1 out of 255, which no eye can see.'),
        render: el => {
        el.innerHTML = `<p>Can you see a difference? The map on the right marks every pixel that changed in <b style="color:#ff00c8">magenta</b>.</p>
          <div class="m4-pics"><figure><img src="${t.images.cover}" alt=""><figcaption>Before</figcaption></figure>
          <figure><img src="${t.images.stego}" alt=""><figcaption>After (message inside)</figcaption></figure>
          <figure><img class="px" src="${t.images.diff}" alt=""><figcaption>Changed pixels (dots made bigger so you can see them)</figcaption></figure></div>
          <div class="m4-note">The changes are <b>scattered</b> over the busy areas and not packed at the top, as they would be with plain LSB. That makes them much harder for detection tools to find.</div>`;
      } },
      { title: 'Measure the result', predict: predict('Compared with plain LSB, does our method change more or fewer colour values for the same secret?', 'Fewer', ['More', 'The same number'],
          'Matrix embedding changes at most 1 value in each group of 7, while plain LSB changes about half of the values it uses.'),
        render: el => {
        const plain = Math.max(s.plain_lsb_changes, 1), ours = s.channels_changed;
        el.innerHTML = `<div class="m4-stats">
            ${stat(fmt(ours), 'colour values changed (each by exactly 1)')}
            ${stat(fmt(s.pixels_changed) + ' / ' + fmt(s.pixels_total), 'pixels touched')}
            ${stat(psnr, 'PSNR (picture quality)')}
            ${stat(fmt(s.capacity_bytes), 'bytes this picture could hold')}
          </div>
          <p><b>Fewer changes than plain LSB.</b> Hiding the same ${fmt(s.groups_used * 3)} bits with plain LSB would change about <b>${fmt(plain)}</b> values (half of them, on average). Matrix embedding changed <b>${fmt(ours)}</b>:</p>
          <div class="m4-compare-bars">
            <div>Plain LSB ≈ ${fmt(plain)}<div class="m4-bar"><i style="width:100%"></i></div></div>
            <div>Our app = ${fmt(ours)}<div class="m4-bar"><i style="width:${Math.max(2, ours / plain * 100)}%"></i></div></div>
          </div>
          <p><b>PSNR</b> (Peak Signal-to-Noise Ratio) measures how close the new picture is to the original. Above 40 dB the human eye can't see any difference. Ours: <b>${psnr}</b>.</p>
          <p class="m4-muted">A high PSNR means invisible to people, not invisible to detection software.</p>`;
      } },
      { title: 'Reveal the message', render: el => {
        el.innerHTML = `<p>Reveal reverses everything, using only the picture${t.encrypted ? ' and the password' : ''}:</p>
          <ol class="m4-ol"><li>Rebuild the busy-area map (it ignores last bits, so it's identical).</li>
          <li>Read the header groups in the public order, XOR each group → ${t.header.bytes} bytes. Check the tag <code>ILAB</code> and the CRC.</li>
          <li>Use the salt${t.encrypted ? ' + password' : ''} to find the message groups in the same random order and read them.</li>
          <li>${t.encrypted ? 'Decrypt with AES-256-GCM. A wrong password breaks the seal and is refused.' : 'Check the CRC to make sure nothing was damaged.'}</li></ol>
          <div class="m4-secret">${esc(t.recovered)}</div>
          ${t.ok ? '<div class="m4-note ok">✓ Recovered exactly, by the same code the Reveal page uses.</div>' : '<div class="status error">The recovered text does not match.</div>'}
          <div class="m4-row"><a class="btn secondary" download="stego-learn.png" href="data:image/png;base64,${t.png_base64}">Download this picture</a>
          <span class="m4-muted">Never resize, crop or convert it, or the message is lost.</span></div>`;
      } },
    ];
  }

  $('[data-m4-img-go]')?.addEventListener('click', async (e) => {
    const btn = e.currentTarget, st = $('[data-m4-img-status]');
    setStatus(st, '');
    const msg = $('[data-m4-img-msg]').value;
    if (!msg.trim()) return setStatus(st, 'Type a secret message first.');
    const f = new FormData();
    if (!addPicture('walk', f)) return setStatus(st, 'Pick a picture first.');
    f.append('message', msg);
    const pw = $('[data-m4-img-pw]').value; if (pw) f.append('password', pw);
    busy(btn, true);
    const res = await post('/api/learn/image', f);
    busy(btn, false);
    if (!res.ok) return setStatus(st, res.error || 'Something went wrong.');
    stepper($('[data-m4-img-walk]'), imageSteps(res.trace));
  });

  /* ================= TEXT WALKTHROUGH ================= */
  // Member 2's alphabets: English uses 4 characters (2 bits each), Arabic text uses 2 (1 bit each).
  const ZW_EN = { '\u200b': ['00', 'z0'], '\u200c': ['01', 'z1'], '\u2060': ['10', 'z2'], '\u2063': ['11', 'z3'] };
  const ZW_AR = { '\u200b': ['0', 'z0'], '\u2060': ['1', 'z2'] };
  let ZW = ZW_EN;
  const reveal = (s) => [...s].map(c => ZW[c] ? `<span class="m4-zw ${ZW[c][1]}">${ZW[c][0]}</span>` : esc(c)).join('');
  function revealLimited(s, limit = 260) {
    const hidden = [...s].filter(c => ZW[c]).length;
    if (hidden <= limit) return reveal(s);
    let n = 0, out = '';
    for (const c of s) {
      if (ZW[c]) { if (n++ < limit) out += reveal(c); else if (n === limit + 1) out += `<span class="m4-muted"> … ${hidden - limit} more invisible characters … </span>`; }
      else out += esc(c);
    }
    return out;
  }

  function checkBox(el) {
    el.insertAdjacentHTML('beforeend', `<h3 style="margin-top:22px">Try it yourself</h3>
      <p class="m4-muted">Copy the text from step 4, paste it into a chat or a note, then copy it back here.</p>
      <label class="m4-label">Paste text<textarea data-m4-paste placeholder="Paste here…"></textarea></label>
      <label class="m4-label">Password (if it was locked)<input type="text" data-m4-paste-pw autocomplete="off"></label>
      <button class="btn secondary" data-m4-check>Look for a hidden message</button><div data-m4-check-out></div>`);
    $('[data-m4-check]', el).onclick = async () => {
      const f = new FormData(); f.append('text', $('[data-m4-paste]', el).value);
      const pw = $('[data-m4-paste-pw]', el).value; if (pw) f.append('password', pw);
      const res = await post('/api/learn/check-text', f), out = $('[data-m4-check-out]', el);
      if (!res.ok) { out.innerHTML = `<div class="status error">${esc(res.error)}</div>`; return; }
      const r = res.result;
      out.innerHTML = r.found
        ? `<p class="m4-muted" style="margin-top:10px">Found ${r.hidden_chars} invisible characters. Hidden message:</p><div class="m4-secret">${esc(r.message)}</div>`
        : `<div class="status error" style="margin-top:10px">${esc(r.reason)}${r.hidden_chars ? ` (${r.hidden_chars} invisible characters found)` : ''}</div>`;
    };
  }

  function textSteps(t) {
    ZW = t.bits_per_symbol === 1 ? ZW_AR : ZW_EN;
    const two = t.bits_per_symbol === 2;
    const hidden = [...t.stego].filter(c => ZW[c]).join('');
    return [
      { title: 'Message → bits', render: el => {
        el.innerHTML = `<p>Just like with pictures, the secret is first turned into bytes and bits.</p>${charTable(t.table)}
          ${bitsHtml([{ bits: t.message_bits, cls: 'm' }])}`;
      } },
      { title: 'Build what gets hidden', render: el => {
        el.innerHTML = `<p>The app wraps your message in a small package of <b>${t.payload_bytes} bytes</b>. ${two ? 'Each byte is cut into four 2-bit pairs:' : 'Your cover has Arabic letters, so each byte is cut into its 8 single bits (safer between joined letters):'}</p>
          <div class="m4-table-wrap"><table class="m4-table"><thead><tr><th>#</th><th>Part</th><th>Byte</th><th>Bits</th><th>${two ? 'Pairs' : 'Bits one by one'}</th></tr></thead><tbody>
          ${t.payload_rows.map(r => `<tr><td>${r.index}</td><td>${esc(r.field)}</td><td class="m4-mono">${r.value}</td><td class="m4-mono">${r.bits}</td><td class="m4-mono">${r.pairs.join(' ')}</td></tr>`).join('')}
          </tbody></table></div>${t.payload_bytes > t.payload_rows.length ? `<p class="m4-muted">Showing the first ${t.payload_rows.length} of ${t.payload_bytes} bytes.</p>` : ''}
          ${t.locked ? '<div class="m4-note warn"><b>Locked:</b> the salt, nonce and encrypted bytes look random, and the 16-byte tag at the end detects a wrong password or any edit.</div>'
                     : '<div class="m4-note">Not locked: after the 4-byte header (the <code>${esc(t.tag)}</code> tag and the message length) come your message bytes and a 4-byte CRC check.</div>'}`;
      } },
      { title: 'Bits → invisible characters', predict: predict(`The package is ${t.payload_bytes} bytes. How many invisible characters will it become?`,
          fmt(t.symbols), [fmt(t.payload_bytes), fmt(t.payload_bytes * 2), fmt(t.symbols * 2)],
          two ? `Each character holds 2 bits, so each byte needs 4: ${t.payload_bytes} × 4 = ${fmt(t.symbols)}.` : `With Arabic text each character holds 1 bit, so each byte needs 8: ${t.payload_bytes} × 8 = ${fmt(t.symbols)}.`),
        render: el => {
        el.innerHTML = `<p>${two ? 'Each 2-bit pair' : 'Each bit'} becomes one invisible character:</p>
          <div class="m4-symbols">${t.symbol_table.map((s, i) => `<div><span class="m4-zw z${two ? i : i * 2}">${s.bits}</span> ${s.code} ${esc(s.name)}</div>`).join('')}</div>
          <p>Your ${t.payload_bytes} bytes become <b>${t.symbols} invisible characters</b> (shown here as coloured boxes; on a real screen you see nothing):</p>
          <div class="m4-textbox">${revealLimited(hidden)}</div>`;
      } },
      { title: 'Hide them in the sentence', predict: predict('After hiding, will the sentence look different on screen?', 'No, it looks exactly the same', ['Yes, there are extra spaces', 'Yes, some letters change'],
          'The characters are invisible and take no space. Only the length of the text changes.'),
        render: el => {
        const where = t.placement !== 'distributed' ? 'They are inserted right after the first word, in one run.'
          : /\s/.test(t.cover) ? 'They are spread out, a few after each space of the sentence, in order.'
          : 'This sentence has no spaces, so they all go at the end.';
        el.innerHTML = `<p>${where}</p>
          <div class="m4-two"><div><h3>What everyone sees</h3><div class="m4-textbox">${esc(t.stego)}</div></div>
          <div><h3>What is really there</h3><div class="m4-textbox">${revealLimited(t.stego)}</div></div></div>
          <div class="m4-stats">${stat(fmt(t.stats.cover_chars), 'characters you typed')}${stat(fmt(t.stats.stego_chars), 'characters actually sent')}${stat('0', 'visible difference')}</div>
          <div class="m4-note warn">Identical on screen, but <b>${fmt(t.stats.hidden_chars)} characters longer</b>. A character counter would notice.</div>
          <div class="m4-row"><button class="btn secondary" data-m4-copy>Copy the text with the hidden message</button></div>`;
        $('[data-m4-copy]', el).onclick = () => navigator.clipboard.writeText(t.stego).then(() => toast('Copied. The secret is inside.'), () => toast('Your browser blocked copying.'));
      } },
      { title: 'Reveal the message', render: el => {
        el.innerHTML = `<ol class="m4-ol"><li>Extract the invisible characters in reading order and turn each back into bits.</li>
          <li>Join the bits into bytes and check the tag (<code>${esc(t.tag)}</code>).</li>
          <li>${t.locked ? 'Decrypt with the password (AES-256-GCM).' : 'Check the length and the CRC.'}</li></ol>
          <div class="m4-secret">${esc(t.recovered)}</div>
          ${t.ok ? '<div class="m4-note ok">✓ Recovered exactly, by the same code the Reveal page uses.</div>' : ''}`;
        checkBox(el);
      } },
    ];
  }

  $('[data-m4-txt-go]')?.addEventListener('click', async (e) => {
    const btn = e.currentTarget, st = $('[data-m4-txt-status]');
    setStatus(st, '');
    const f = new FormData();
    f.append('cover', $('[data-m4-txt-cover]').value);
    f.append('message', $('[data-m4-txt-msg]').value);
    const pw = $('[data-m4-txt-pw]').value; if (pw) f.append('password', pw);
    busy(btn, true);
    const res = await post('/api/learn/text', f);
    busy(btn, false);
    if (!res.ok) return setStatus(st, res.error || 'Something went wrong.');
    stepper($('[data-m4-txt-walk]'), textSteps(res.trace));
  });

  /* ================= ONE-CLICK EXAMPLES (step by step) ================= */
  const EXAMPLES = {
    img: {
      short: { msg: 'Hi!', pw: '' },
      password: { msg: 'Meet me at 5pm', pw: 'library42' },
      arabic: { msg: 'نلتقي عند البوابة B الساعة 5', pw: '' },
      long: { msg: 'Meet me at the main gate at 5pm. Bring the red notebook and the USB stick, and do not tell anyone else. If I am late, wait by the library steps and text me the word "sunset". '.repeat(2).trim(), pw: '' },
    },
    txt: {
      english: { cover: "See you at the library tomorrow, don't be late!", msg: 'gate B, 5pm', pw: '' },
      arabic: { cover: 'نراك غدا في المكتبة، لا تتأخر!', msg: 'gate B, 5pm', pw: '' },
      password: { cover: "See you at the library tomorrow, don't be late!", msg: 'gate B, 5pm', pw: 'library42' },
      nospace: { cover: 'Hello!', msg: 'hi', pw: '' },
    },
  };
  $$('[data-m4-examples]').forEach(bar => bar.addEventListener('click', (e) => {
    const b = e.target.closest('[data-ex]'); if (!b) return;
    const kind = bar.dataset.m4Examples, ex = EXAMPLES[kind][b.dataset.ex]; if (!ex) return;
    $$('[data-ex]', bar).forEach(x => x.classList.toggle('active', x === b));
    if (kind === 'img') {
      $('[data-m4-img-msg]').value = ex.msg; $('[data-m4-img-pw]').value = ex.pw;
      $('[data-m4-img-go]').click();
    } else {
      $('[data-m4-txt-cover]').value = ex.cover; $('[data-m4-txt-msg]').value = ex.msg; $('[data-m4-txt-pw]').value = ex.pw;
      $('[data-m4-txt-go]').click();
    }
  }));

  /* ================= PUZZLE: matrix embedding by hand (part 2) ================= */
  function matrixPuzzle() {
    const box = $('[data-m4-matrix]'); if (!box) return;
    let vals, start, target;
    const xorOf = (v) => v.reduce((x, n, k) => (n & 1) ? x ^ (k + 1) : x, 0);
    const b3 = (n) => n.toString(2).padStart(3, '0');
    function fresh() {
      do {
        vals = Array.from({ length: 7 }, () => 20 + Math.floor(Math.random() * 216));
        target = Math.floor(Math.random() * 8);
      } while (xorOf(vals) === target);   // always needs one change
      start = [...vals];
      draw();
    }
    function draw() {
      const now = xorOf(vals), changed = vals.map((v, k) => v !== start[k]), n = changed.filter(Boolean).length;
      const ones = vals.map((v, k) => (v & 1) ? k + 1 : null).filter(Boolean);
      const done = now === target;
      box.innerHTML = `<div class="m4-matrixhead"><b>Try it yourself.</b> Make this group of 7 colour values hide <b class="m4-mono">${b3(target)}</b>. Click a value to change it by 1 (its last bit flips). Use as few changes as you can.</div>
        <div class="m4-cells">${vals.map((v, k) => `<button type="button" class="m4-cell ${changed[k] ? 'changed' : ''}" data-k="${k}" aria-label="Value ${k + 1}: ${v}, last bit ${v & 1}">
          <small>#${k + 1}</small><b>${v}</b><span class="m4-mono">…${(v & 1)}</span></button>`).join('')}</div>
        <p class="m4-matrixnow">Values whose last bit is 1: ${ones.length ? ones.map(o => '#' + o).join(', ') : 'none'} → XOR = <b class="m4-mono">${b3(now)}</b> ${done ? '✓' : `(need <b class="m4-mono">${b3(target)}</b>)`}</p>
        <div class="m4-matrixmsg" aria-live="polite">${done
          ? (n <= 1 ? `<span class="m4-ok"><b>Done with ${n} change.</b></span> That is the trick: at most one value ever changes.`
                    : `<span class="m4-bad"><b>It works, but you used ${n} changes.</b></span> One is always enough: XOR what the group says (${b3(xorOf(start))}) with what you need (${b3(target)}) = ${b3(xorOf(start) ^ target)} = ${xorOf(start) ^ target}, so change only #${xorOf(start) ^ target}.`)
          : (n ? `${n} change${n > 1 ? 's' : ''} so far.` : '')}</div>
        <div class="m4-row" style="margin-top:6px"><button type="button" class="btn secondary m4-small-btn" data-new>New puzzle</button>
        <button type="button" class="btn ghost m4-small-btn" data-reset ${n ? '' : 'disabled'}>Undo changes</button>
        <button type="button" class="m4-linkbtn" data-hint ${done ? 'hidden' : ''}>Show me how</button></div>`;
    }
    box.addEventListener('click', (e) => {
      const c = e.target.closest('[data-k]');
      if (c) { const k = +c.dataset.k; vals[k] = vals[k] === start[k] ? (vals[k] & 1 ? vals[k] - 1 : vals[k] + 1) : start[k]; draw(); return; }
      if (e.target.closest('[data-new]')) return fresh();
      if (e.target.closest('[data-reset]')) { vals = [...start]; return draw(); }
      if (e.target.closest('[data-hint]')) {
        const s0 = xorOf(start), k = s0 ^ target;
        $('.m4-matrixmsg', box).innerHTML = `The group says <b class="m4-mono">${b3(s0)}</b>. XOR it with what you need: ${b3(s0)} XOR ${b3(target)} = <b class="m4-mono">${b3(k)}</b> = <b>${k}</b>. So click value <b>#${k}</b>, and only that one.`;
      }
    });
    fresh();
  }
  matrixPuzzle();

  /* ================= "SEE IT IN 5 SECONDS" (part 1) ================= */
  function heroDemo() {
    const grid = $('[data-m4-pxgrid]'); if (!grid) return;
    const part = grid.closest('[data-m4-part]');
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    // 16 pixels in warm sunset colours; the red value of one of them changes by 1 at a time.
    const px = Array.from({ length: 16 }, (_, i) => [180 + ((i * 37) % 60), 70 + ((i * 53) % 90), 40 + ((i * 29) % 70)]);
    grid.innerHTML = px.map((p, i) => `<div class="m4-px" data-i="${i}" style="background:rgb(${p})"><span>${p[0]}</span></div>`).join('');
    function step() {
      const i = Math.floor(Math.random() * 16), p = px[i];
      p[0] += (p[0] & 1) ? -1 : 1;
      const cell = grid.children[i];
      cell.style.background = `rgb(${p})`;
      cell.firstChild.textContent = p[0];
      cell.classList.remove('flash'); void cell.offsetWidth; cell.classList.add('flash');
    }
    $('[data-m4-pxstep]')?.addEventListener('click', step);
    if (!reduce) setInterval(() => { if (part && !part.hidden && document.visibilityState === 'visible') step(); }, 1100);

    // The word "Hi" as invisible characters (2 bits each), spread after the spaces, as the app does.
    const sentence = 'See you at the library tomorrow', hidden = [];
    for (const ch of 'Hi') { const b = ch.charCodeAt(0).toString(2).padStart(8, '0'); for (let k = 0; k < 8; k += 2) hidden.push(b.slice(k, k + 2)); }
    const words = sentence.split(' '), per = Math.ceil(hidden.length / (words.length - 1));
    let n = 0;
    const html = words.map((w, i) => esc(w) + (i < words.length - 1 ? ' ' + hidden.slice(n, n += per).map(bits => `<span class="m4-zw z${parseInt(bits, 2)}" hidden>${bits}</span>`).join('') : '')).join('');
    const box = $('[data-m4-herotext]'); box.innerHTML = html;
    const count = $('[data-m4-herocount]');
    count.textContent = `On screen: ${sentence.length} characters. Really there: ${sentence.length + hidden.length}. It hides the word "Hi" (the real app also adds a small header).`;
    const btn = $('[data-m4-herotoggle]');
    btn.addEventListener('click', () => {
      const on = btn.getAttribute('aria-pressed') !== 'true';
      btn.setAttribute('aria-pressed', on);
      btn.textContent = on ? 'Hide them again' : 'Show the hidden characters';
      $$('.m4-zw', box).forEach(z => { z.hidden = !on; });
    });
  }
  heroDemo();

  /* ================= WELCOME: a new account starts in Learn (recommended, can be skipped) ================= */
  function welcome() {
    const app = $('#app'), banner = $('[data-m4-welcome]');
    if (!app || !banner) return;
    let checked = false;
    async function check() {
      if (app.hidden) { checked = false; banner.hidden = true; return; }   // signed out: check again at the next sign-in
      if (checked) return;
      checked = true;
      try {
        const res = await (await fetch('/api/learn/welcome')).json();
        if (!res.ok || !res.first_time) return;
        fetch('/api/learn/welcome', { method: 'POST' });   // shown once per account
        $('.nav [data-nav="tutorial"]')?.click();
        banner.closest('[data-view]')?.prepend(banner);   // first thing on the page, above the "how to use" steps
        banner.hidden = false;
        showPart('basics', false);
        banner.scrollIntoView({ block: 'start' });
      } catch { /* the welcome is optional */ }
    }
    new MutationObserver(check).observe(app, { attributes: true, attributeFilter: ['hidden'] });
    check();
    $('[data-m4-welcome-start]')?.addEventListener('click', () => { banner.hidden = true; showPart('basics'); });
    $('[data-m4-welcome-skip]')?.addEventListener('click', () => { banner.hidden = true; $('.nav [data-nav="hide"]')?.click(); });
    // Leaving Learn any other way also closes the welcome (it is shown once, never in the way).
    $$('[data-nav]').forEach(n => n.addEventListener('click', () => { if (n.dataset.nav !== 'tutorial') banner.hidden = true; }));
  }
  welcome();

  /* ================= PART 3: a word as invisible characters ================= */
  function zwDemo() {
    const box = $('[data-m4-zwdemo]'); if (!box) return;
    const input = $('[data-m4-zw-in]', box), ar = $('[data-m4-zw-ar]', box), out = $('[data-m4-zw-out]', box);
    const enc = new TextEncoder();
    function draw() {
      const word = input.value, one = ar.checked;
      if (!word) { out.innerHTML = '<p class="m4-muted">Type a word above.</p>'; return; }
      let total = 0;
      const rows = [...word].map(ch => {
        const bytes = [...enc.encode(ch)], bits = bytes.map(b => b.toString(2).padStart(8, '0')).join('');
        const parts = one ? bits.split('') : bits.match(/../g);
        total += parts.length;
        const chips = parts.map(x => `<span class="m4-zw z${one ? (x === '1' ? 2 : 0) : parseInt(x, 2)}">${x}</span>`).join('');
        return `<tr><td style="font-size:16px">${ch === ' ' ? '<span class="m4-muted">(space)</span>' : esc(ch)}</td><td class="m4-mono">${bytes.join(', ')}</td><td class="m4-mono">${bits.match(/.{8}/g).join(' ')}</td><td>${chips}</td></tr>`;
      }).join('');
      const nBytes = enc.encode(word).length;
      out.innerHTML = `<div class="m4-table-wrap"><table class="m4-table"><thead><tr><th>Letter</th><th>Byte(s)</th><th>Bits</th><th>Invisible characters (${one ? '1 bit' : '2 bits'} each)</th></tr></thead><tbody>${rows}</tbody></table></div>
        <p><b>${[...word].length}</b> letter${[...word].length === 1 ? '' : 's'} → <b>${nBytes}</b> byte${nBytes === 1 ? '' : 's'} → <b>${total}</b> invisible characters.
        <span class="m4-muted">The real app adds ${one ? 64 : 32} more for the header and the CRC check (more with a password), then spreads them after the spaces.</span></p>`;
    }
    input.addEventListener('input', draw); ar.addEventListener('change', draw);
    draw();
  }
  zwDemo();

  /* ================= PART 4: lock a secret, then try passwords ================= */
  function lockDemo() {
    const box = $('[data-m4-lockdemo]'); if (!box) return;
    const COVER = "See you at the library tomorrow, don't be late!";
    const st = $('[data-m4-lk-status]', box), log = $('[data-m4-lk-log]', box), step2 = $('[data-m4-lk-step2]', box);
    let stego = '', pw = '', zw = [];
    $('[data-m4-lk-go]', box).addEventListener('click', async (e) => {
      const btn = e.currentTarget, msg = $('[data-m4-lk-msg]', box).value.trim();
      pw = $('[data-m4-lk-pw]', box).value;
      setStatus(st, '');
      if (!msg) return setStatus(st, 'Type a secret first.');
      if (pw.length < 6) return setStatus(st, 'Use a password of at least 6 characters, like on the Hide page.');
      const f = new FormData(); f.append('cover', COVER); f.append('message', msg); f.append('password', pw);
      busy(btn, true);
      const res = await post('/api/learn/text', f);
      busy(btn, false);
      if (!res.ok) return setStatus(st, res.error || 'Something went wrong.');
      stego = res.trace.stego;
      zw = [...stego].map((c, i) => (c in ZW_EN ? i : -1)).filter(i => i >= 0);
      $('[data-m4-lk-info]', box).innerHTML = `Locked. The sentence looks the same, but now carries <b>${zw.length}</b> invisible characters: salt, nonce, your secret encrypted with AES-256-GCM, and a 16-byte seal.`;
      log.innerHTML = ''; step2.hidden = false;
      $('[data-m4-lk-guess]', box).value = ''; $('[data-m4-lk-guess]', box).focus();
    });
    async function attempt(text, guess, label) {
      const f = new FormData(); f.append('text', text); if (guess) f.append('password', guess);
      const res = await post('/api/learn/check-text', f);
      const r = res.ok ? res.result : { found: false, reason: res.error || 'Something went wrong.' };
      log.insertAdjacentHTML('beforeend', r.found
        ? `<li class="ok"><b>${esc(label)}</b> → opened: <span class="m4-secret-inline">${esc(r.message)}</span></li>`
        : `<li class="bad"><b>${esc(label)}</b> → refused: ${esc(r.reason)}</li>`);
    }
    $('[data-m4-lk-try]', box).addEventListener('click', () => {
      const g = $('[data-m4-lk-guess]', box).value;
      attempt(stego, g, g ? `Password "${g}"` : 'No password');
    });
    $('[data-m4-lk-guess]', box).addEventListener('keydown', (e) => { if (e.key === 'Enter') $('[data-m4-lk-try]', box).click(); });
    $('[data-m4-lk-tamper]', box).addEventListener('click', async () => {
      if (!zw.length) return;
      const i = zw[Math.min(zw.length - 1, 4 * 35)];   // a character inside the encrypted part
      const other = Object.keys(ZW_EN).find(c => c !== stego[i]);
      await attempt(stego.slice(0, i) + other + stego.slice(i + 1), pw, `One hidden character changed, right password "${pw}"`);
      log.insertAdjacentHTML('beforeend', '<li class="note">Even the right password is refused: the 16-byte seal no longer matches, so the app shows nothing rather than a damaged secret.</li>');
    });
  }
  lockDemo();

  /* ================= PART 8: which format should I use? ================= */
  function formatPicker() {
    const box = $('[data-m4-formatpick]'); if (!box) return;
    const pick = {};
    const REC = {
      chat: { hidden: ['JPEG · WhatsApp-safe, but think twice', 'It is the only format that survives a chat app sending it as a photo, but it is easy to detect. If not being detected matters most, send a PNG as a file (in WhatsApp: as a Document) instead.'],
              long: ['JPEG · WhatsApp-safe, with more pictures', 'It survives chat apps but holds only about 1.3 KB per picture. For a longer secret, use "Add another picture" (up to 10), or send a PNG as a file.'],
              short: ['JPEG · WhatsApp-safe', 'It survives chat apps re-compressing the photo and easily holds a short note (about 1.3 KB). Keep the password on.'] },
      file: { hidden: ['PNG', 'It changes the picture the least and is the hardest to detect. Use your own detailed photo, not a gallery picture, and keep the password on.'],
              long: ['PNG', 'It holds the most: about 55 KB in a 960 × 720 picture, almost 1 MB in a phone photo. Send it as a file, never as a photo.'],
              short: ['PNG', 'It holds far more than you need and is the hardest to detect. Send it as a file, never as a photo.'] },
    };
    box.addEventListener('click', (e) => {
      const b = e.target.closest('[data-v]'); if (!b) return;
      const q = b.closest('[data-q]');
      pick[q.dataset.q] = b.dataset.v;
      $$('[data-v]', q).forEach(x => x.classList.toggle('active', x === b));
      const out = $('[data-m4-formatpick-out]', box);
      if (!pick.send || !pick.need) { out.innerHTML = ''; return; }
      const [name, why] = REC[pick.send][pick.need];
      out.innerHTML = `<div class="m4-note ok"><b>Use: ${esc(name)}.</b> ${esc(why)}</div>`;
    });
  }
  formatPicker();

  /* ================= SPLIT DEMO: XOR halves ================= */
  function xorDemo() {
    const out = $('[data-m4-xor-out]'); if (!out) return;
    const text = $('[data-m4-xor-in]').value || 'Hi!';
    const m = new TextEncoder().encode(text).slice(0, 8);
    const r = crypto.getRandomValues(new Uint8Array(m.length));
    const half2 = m.map((b, i) => b ^ r[i]);
    const back = r.map((b, i) => b ^ half2[i]);
    const bin = arr => [...arr].map(b => b.toString(2).padStart(8, '0')).join(' ');
    const asText = arr => { try { return new TextDecoder('utf-8', { fatal: true }).decode(arr); } catch { return '(not readable)'; } };
    const row = (label, arr, note, cls = '') => `<tr class="${cls}"><td><b>${label}</b></td><td class="m4-mono">${bin(arr)}</td><td>${note}</td></tr>`;
    out.innerHTML = `<div class="m4-table-wrap"><table class="m4-table">
      <thead><tr><th></th><th>Bits</th><th>Reads as</th></tr></thead><tbody>
      ${row('Message M', m, esc(text))}
      ${row('Picture 1 holds R', r, '<span class="m4-muted">random noise</span>')}
      ${row('Picture 2 holds M XOR R', half2, '<span class="m4-muted">random noise</span>')}
      ${row('Reveal: R XOR picture 2', back, `<b>${esc(asText(back))}</b> ✓`, 'm4-ours')}
      </tbody></table></div>
      <p class="m4-muted">Press <b>Split it</b> again: both halves change completely every time, yet together they always give back the same message.</p>`;
  }
  $('[data-m4-xor-go]')?.addEventListener('click', xorDemo);
  $('[data-m4-xor-in]')?.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); xorDemo(); } });

  /* ================= LAB 1: DETECTION ================= */
  const LINE = { clean: '#94a3b8', plain: '#dc2626', ours: '#2563eb' };
  const LEVEL = {
    none: ['ok', 'Not detected'], weak: ['warn', 'Weak signal'], strong: ['fail', 'Detected'],
  };
  function chiChart(x, rows) {
    const W = 640, H = 230, L = 62, R = 26, T = 12, B = 36;
    const sx = v => L + Math.sqrt(v / 100) * (W - L - R);      // square-root scale: more room for the top of the picture
    const sy = p => T + (1 - p) * (H - T - B);
    const grid = [0, 0.5, 1].map(p => `<line x1="${L}" x2="${W - R}" y1="${sy(p)}" y2="${sy(p)}" class="m4-grid"/><text x="${L - 6}" y="${sy(p) + 4}" text-anchor="end">${p * 100}%</text>`).join('');
    const ticks = [1, 5, 25, 50, 100].map(v => `<text x="${sx(v)}" y="${H - B + 16}" text-anchor="middle">${v}%</text>`).join('');
    const lines = rows.map(r => `<polyline fill="none" stroke="${LINE[r.key]}" stroke-width="${r.key === 'clean' ? 2 : 2.5}" ${r.key === 'clean' ? 'stroke-dasharray="5 4"' : ''} points="${r.chi.map((p, i) => `${sx(x[i]).toFixed(1)},${sy(p).toFixed(1)}`).join(' ')}"/>`).join('');
    return `<svg class="m4-chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Chi-square attack results">${grid}${ticks}${lines}
      <text x="${(L + W - R) / 2}" y="${H - 4}" text-anchor="middle">how much of the picture the attack has read (top → bottom)</text>
      <text x="14" y="${(T + H - B) / 2}" transform="rotate(-90 14 ${(T + H - B) / 2})" text-anchor="middle">chance data is hidden</text></svg>`;
  }
  function renderDetect(out, lab) {
    const [clean, plain, ours] = lab.rows;
    const fewer = plain.changed ? Math.round((1 - ours.changed / plain.changed) * 100) : 0;
    const card = r => {
      const [cls, label] = r.key === 'clean' ? (r.false_alarm ? ['warn', 'False alarm at the top'] : ['ok', 'Nothing found']) : LEVEL[r.level];
      return `<div class="m4-verdict" style="--c:${LINE[r.key]}"><b>${esc(r.name)}</b>
        <span class="m4-badge ${cls}">${label}</span>
        <small>${r.key === 'clean' ? 'reference: nothing hidden' : `${fmt(r.changed)} colour values changed (${r.changed_pct}%)`}</small></div>`;
    };
    out.innerHTML = `<p>Hidden: <b>${fmt(lab.bytes)} bytes</b> of random data (looks like an encrypted message) in a ${lab.width}×${lab.height} picture. Plain LSB packs it into the first <b>${lab.plain_fill_pct}%</b> of the picture.</p>
      <div class="m4-verdicts">${lab.rows.map(card).join('')}</div>
      <h3>Chi-square attack</h3>
      ${chiChart(lab.x, lab.rows)}
      <div class="m4-legend"><span><i style="background:${LINE.clean}"></i>clean picture (reference)</span><span><i style="background:${LINE.plain}"></i>plain LSB</span><span><i style="background:${LINE.ours}"></i>our app</span></div>
      <p>The <b style="color:${LINE.plain}">red line</b> jumps to 100% exactly where plain LSB wrote its data: the attack finds it. The <b style="color:${LINE.ours}">blue line</b> follows the grey reference, so our app looks like a picture with nothing hidden.${clean.false_alarm ? ' (The grey line also rises at the very top: smooth areas like a sky can cause false alarms, which is why we compare against the clean picture.)' : ''}</p>
      <h3>Where did each method change the picture?</h3>
      <div class="m4-pics">${lab.rows.slice(1).map(r => `<figure><img class="px" src="${r.map}" alt=""><figcaption>${esc(r.name)}: changed pixels in magenta</figcaption></figure>`).join('')}</div>
      <p>Plain LSB packs every change into one band at the top, which is exactly the pattern the attack looks for. Our app scatters fewer changes over the busy areas of the whole picture. (An attacker can't draw this map without the original picture; we can, because we made it.)</p>
      <div class="m4-note ok"><b>Result:</b> our app changed <b>${fewer}% fewer</b> colour values than plain LSB for the same message${ours.level === 'none' ? ', and the attack could not tell it apart from the clean picture.' : `, and the attack gave only a ${ours.level === 'weak' ? 'weak' : 'clear'} signal (plain LSB: ${plain.extra_alarms} alarm points, ours: ${ours.extra_alarms}).`}</div>
      <p class="m4-muted">Try <b>Large</b>: the more you hide, the easier any method is to detect. Stronger detectors (RS analysis, machine learning) exist; no method is undetectable, but ours makes the attacker's job much harder.</p>`;
  }
  $$('[data-m4-size] button').forEach(b => b.addEventListener('click', () => {
    $$('[data-m4-size] button').forEach(x => x.classList.toggle('active', x === b));
  }));
  $('[data-m4-detect-go]')?.addEventListener('click', async (e) => {
    const btn = e.currentTarget, st = $('[data-m4-detect-status]'), out = $('[data-m4-detect-out]');
    setStatus(st, '');
    const f = new FormData();
    if (!addPicture('detect', f)) return setStatus(st, 'Pick a picture first.');
    f.append('size', $('[data-m4-size] .active')?.dataset.v || 'medium');
    busy(btn, true);
    const res = await post('/api/learn/detect', f);
    busy(btn, false);
    if (!res.ok) return setStatus(st, res.error || 'Something went wrong.');
    out.hidden = false; renderDetect(out, res.lab);
    out.scrollIntoView({ behavior: 'smooth', block: 'start' });
  });

  /* ================= LAB 2: ROBUSTNESS ================= */
  $$('[data-m4-rtab]').forEach(t => t.addEventListener('click', () => {
    $$('[data-m4-rtab]').forEach(x => x.classList.toggle('active', x === t));
    $$('[data-m4-rpanel]').forEach(p => { p.hidden = p.dataset.m4Rpanel !== t.dataset.m4Rtab; });
  }));
  const mark = ok => ok ? '<span class="m4-badge ok">✓ survives</span>' : '<span class="m4-badge fail">✗ lost</span>';
  function robustTable(cols, rows) {
    return `<div class="m4-table-wrap"><table class="m4-table"><thead><tr><th>What happened to it</th>${cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>
      ${rows.map(r => `<tr><td>${esc(r.name)}</td>${r.cells.map(c => `<td>${mark(c.ok)}${c.ok ? '' : `<small class="m4-muted" style="display:block">${esc(c.result)}</small>`}</td>`).join('')}</tr>`).join('')}
      </tbody></table></div>`;
  }
  $('[data-m4-rimg-go]')?.addEventListener('click', async (e) => {
    const btn = e.currentTarget, st = $('[data-m4-rimg-status]'), out = $('[data-m4-rimg-out]');
    setStatus(st, '');
    const f = new FormData();
    if (!addPicture('robust', f)) return setStatus(st, 'Pick a picture first.');
    f.append('message', $('[data-m4-rimg-msg]').value);
    const pw = $('[data-m4-rimg-pw]').value; if (pw) f.append('password', pw);
    busy(btn, true);
    const res = await post('/api/learn/robust-image', f);
    busy(btn, false);
    if (!res.ok) return setStatus(st, res.error || 'Something went wrong.');
    const modes = res.lab.modes;
    const rows = modes[0].rows.map((r, i) => ({ name: r.name, cells: modes.map(m => m.rows[i]) }));
    const survived = modes[0].rows.filter(r => r.ok).length;
    out.hidden = false;
    out.innerHTML = robustTable(modes.map(m => m.label), rows) +
      `<p>PNG mode survived <b>${survived} of ${modes[0].rows.length}</b> changes. It hides in the exact last bit of each value, so anything that recalculates the pixels (brightness, resizing, JPEG) erases the message. Cropping or rotating also breaks it, because every pixel moves to a new position.</p>` +
      (res.lab.jpeg_available ? '<p>JPEG mode is built differently: it hides in the picture\'s JPEG frequency values with error correction, so it survives being re-saved as JPEG, at the cost of much less space. It still does not survive resizing or cropping.</p>'
        : '<div class="m4-note">The app also has a <b>JPEG (WhatsApp-safe)</b> mode designed to survive JPEG re-saving. When it is available on the server, a second column appears here.</div>') +
      '<div class="m4-note warn"><b>Lesson:</b> to send a picture as a normal photo in a chat app, hide it as <b>JPEG · WhatsApp-safe</b>. A PNG or BMP must be sent as a <b>file</b> (in WhatsApp: as a Document), because chat apps convert photos to JPEG, which erases a PNG message.</div>';
  });
  $('[data-m4-rtxt-go]')?.addEventListener('click', async (e) => {
    const btn = e.currentTarget, st = $('[data-m4-rtxt-status]'), out = $('[data-m4-rtxt-out]');
    setStatus(st, '');
    const f = new FormData();
    f.append('cover', $('[data-m4-rtxt-cover]').value);
    f.append('message', $('[data-m4-rtxt-msg]').value);
    busy(btn, true);
    const res = await post('/api/learn/robust-text', f);
    busy(btn, false);
    if (!res.ok) return setStatus(st, res.error || 'Something went wrong.');
    const rows = res.lab.rows.map(r => ({ name: r.name, cells: [r] }));
    const survived = res.lab.rows.filter(r => r.ok).length;
    out.hidden = false;
    out.innerHTML = robustTable(['Zero-width text'], rows) +
      `<p>The text survived <b>${survived} of ${res.lab.rows.length}</b> changes. Visible edits are usually fine, as long as every invisible character is kept. But anything that deletes invisible characters erases the message${res.lab.rows.find(r => r.key === 'emoji' && !r.ok) ? ', and so does adding a joined emoji, because emoji use one of the same invisible characters' : ''}.</p>`;
  });

  /* ================= HISTORY ================= */
  const hist = { items: [] };
  function utc(s) { return new Date(s.replace(' ', 'T') + 'Z'); }
  function drawHistory() {
    const f = Object.fromEntries($$('[data-m4-f]').map(s => [s.dataset.m4F, s.value]));
    const list = hist.items.filter(r => (!f.action || r.action === f.action) && (!f.carrier || r.carrier === f.carrier) &&
      (!f.success || String(+r.success) === f.success));
    const all = hist.items, hides = all.filter(r => r.action === 'hide').length, fails = all.filter(r => !r.success).length;
    $('[data-m4-hist-stats]').innerHTML = all.length ? [
      `<span class="m4-chip"><b>${all.length}</b> total</span>`, `<span class="m4-chip"><b>${hides}</b> hidden</span>`,
      `<span class="m4-chip"><b>${all.length - hides}</b> revealed</span>`, `<span class="m4-chip"><b>${fails}</b> failed</span>`,
      list.length !== all.length ? `<span class="m4-chip">showing <b>${list.length}</b></span>` : ''].join('') : '';
    $('[data-m4-hist-empty]').hidden = list.length > 0;
    $('.m4-hist').hidden = list.length === 0;
    $('[data-m4-clear]').disabled = all.length === 0;
    $('[data-m4-hist-rows]').innerHTML = list.map(r => {
      const d = utc(r.created);
      return `<tr>
        <td>${esc(d.toLocaleDateString([], { month: 'short', day: 'numeric', year: 'numeric' }))}<small>${esc(d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }))}</small></td>
        <td><span class="m4-badge ${r.action}">${r.action === 'hide' ? 'Hide' : 'Reveal'}</span></td>
        <td>${r.carrier === 'image' ? 'Picture' : 'Text'}<small>${esc(r.method)}</small>${r.details ? `<small class="m4-details">${esc(r.details)}</small>` : ''}</td>
        <td class="m4-files">${r.other ? r.other.split(', ').map(n => `<span>${esc(n)}</span>`).join('') : '—'}</td>
        <td>${r.message_chars == null ? '—' : r.message_chars + ' chars'}</td>
        <td>${r.locked ? '🔒' : '—'}</td>
        <td><span class="m4-badge ${r.success ? 'ok' : 'fail'}">${r.success ? 'Success' : 'Failed'}</span>${r.error ? `<small>${esc(r.error)}</small>` : ''}</td>
        <td><button class="m4-x" data-m4-del="${r.id}" title="Delete entry" aria-label="Delete entry">×</button></td></tr>`;
    }).join('');
  }
  async function loadHistory() {
    let data;
    try { data = await (await fetch('/api/history')).json(); } catch { data = null; }
    if (!data?.ok) return;
    hist.items = data.items; drawHistory();
  }
  $$('[data-m4-f]').forEach(s => s.addEventListener('change', drawHistory));
  $('[data-m4-hist-rows]')?.addEventListener('click', async (e) => {
    const b = e.target.closest('[data-m4-del]'); if (!b) return;
    await fetch(`/api/history/${b.dataset.m4Del}`, { method: 'DELETE' });
    hist.items = hist.items.filter(r => String(r.id) !== b.dataset.m4Del); drawHistory();
  });
  $('[data-m4-clear]')?.addEventListener('click', async () => {
    if (!confirm('Delete your whole history? This cannot be undone.')) return;
    await fetch('/api/history', { method: 'DELETE' });
    hist.items = []; drawHistory(); toast('History cleared.');
  });

  /* load data when the tabs are opened */
  document.addEventListener('click', (e) => {
    const nav = e.target.closest('[data-nav]'); if (!nav) return;
    if (nav.dataset.nav === 'tutorial') loadPickers();
    if (nav.dataset.nav === 'history') loadHistory();
  });
})();
