{
  // Google Analytics events for calls, texts, emails and listing clicks
  document.addEventListener('click', (ev) => {
    if (!window.gtag) return;
    const a = ev.target.closest('a'); if (!a) return;
    const h = a.getAttribute('href') || '';
    const ev_ = h.startsWith('tel:') ? 'click_to_call' : h.startsWith('sms:') ? 'click_to_text' : h.startsWith('mailto:') ? 'click_to_email' : /compass\.com\/homedetails|3721evans\.com/.test(h) ? 'listing_click' : '';
    if (ev_) window.gtag('event', ev_, { link_url: h.slice(0, 100), page_path: location.pathname });
  }, true);

  // Lead forms: send to Nathaniel through FormSubmit. Show a call/text fallback if sending fails.
  document.querySelectorAll('form.lead').forEach((form) => {
    const msg = form.querySelector('.formmsg');
    const say = (t) => { msg.textContent = t; msg.classList.add('on'); };
    form.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      const d = new FormData(form);
      const name = (d.get('name') || '').trim();
      const email = (d.get('email') || '').trim();
      if (!name || !/^\S+@\S+\.\S+$/.test(email)) { say('Add your name and a valid email so Nathaniel can reply.'); if (window.NGfx) window.NGfx.shake(form); return; }
      const looking = d.getAll('looking').join(', ') || 'Not specified';
      const payload = { name, email, phone: d.get('phone') || '', looking, message: d.get('message') || '',
        page: location.pathname + location.search, _subject: (form.dataset.subject || 'Website lead') + ': ' + looking + ' (' + name + ')', _template: 'table',
        ...(window.NG ? window.NG.journey() : {}) };
      if (d.get('lender')) payload.lender_intro = 'Yes';
      const btn = form.querySelector('button[type=submit]');
      const label = btn.textContent;
      btn.disabled = true; if (window.NGfx) window.NGfx.swap(btn, 'Sending...'); else btn.textContent = 'Sending...';
      try {
        const r = await fetch('https://formsubmit.co/ajax/' + form.dataset.to, {
          method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(payload) });
        const j = await r.json().catch(() => ({}));
        if (!r.ok || j.success === 'false' || j.success === false) throw new Error('not sent');
        form.reset();
        if (window.NG) window.NG.submitted();
        if (window.gtag) window.gtag('event', 'generate_lead', { form: form.dataset.subject || 'message' });
        say(form.dataset.ok ? form.dataset.ok.replace('{name}', name.split(' ')[0]) : 'Got it, ' + name.split(' ')[0] + '. Nathaniel will get back to you within a day.');
        if (window.NGfx) window.NGfx.sent(form, 'Message sent. Nathaniel will get back to you within a day.');
      } catch (err) {
        say('This message could not be sent from here. Call or text 310-269-5541, or email nate.grivas@compass.com.');
      } finally { btn.disabled = false; if (window.NGfx) window.NGfx.swap(btn, label); else btn.textContent = label; }
    });
  });

  // Weekly newsletter signup. The daily CRM import adds each one to Compass tagged ALL.
  document.querySelectorAll('form.nl').forEach((form) => {
    const msg = form.querySelector('.nl-msg');
    const say = (t) => { msg.textContent = t; msg.classList.add('on'); };
    form.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      const d = new FormData(form);
      const name = (d.get('name') || '').trim();
      const email = (d.get('email') || '').trim();
      if (!/^\S+@\S+\.\S+$/.test(email)) { say('Add a valid email.'); if (window.NGfx) window.NGfx.shake(form); return; }
      const btn = form.querySelector('button[type=submit]');
      btn.disabled = true;
      try {
        const r = await fetch('https://formsubmit.co/ajax/' + form.dataset.to, {
          method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
          body: JSON.stringify({ name: name || '(not given)', email, signup: 'Weekly newsletter', page: location.pathname,
            _subject: 'Newsletter signup: ' + email + (name ? ' (' + name + ')' : ''), _template: 'table', _captcha: 'false' }) });
        const j = await r.json().catch(() => ({}));
        if (!r.ok || j.success === 'false' || j.success === false) throw new Error('not sent');
        form.reset();
        if (window.gtag) window.gtag('event', 'sign_up', { method: 'newsletter' });
        say("You're on the list" + (name ? ', ' + name.split(' ')[0] : '') + '.');
        if (window.NGfx) window.NGfx.sent(form, "You're on the list. First email arrives this week.");
      } catch (err) {
        say('That did not go through. Email nate.grivas@compass.com and he will add you.');
      } finally { btn.disabled = false; }
    });
  });

  // Guide filters
  const list = document.getElementById('postlist');
  const btns = document.querySelectorAll('.filters button');
  if (list && btns.length) {
    const apply = (f) => {
      btns.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.f === f)));
      list.querySelectorAll('.post').forEach((p) => { p.style.display = (f === 'all' || p.dataset.cat === f) ? '' : 'none'; });
    };
    btns.forEach((b) => b.addEventListener('click', () => { apply(b.dataset.f); if (b.dataset.f !== 'all') location.hash = b.dataset.f; else history.replaceState(null, '', location.pathname); }));
    const h = location.hash.slice(1);
    if (h && [...btns].some((b) => b.dataset.f === h)) apply(h);
  }

  // Neighborhood hero map: on narrow screens, center the neighborhood instead of setting it right of the title
  const hm = document.querySelector('.heromap');
  if (hm) {
    const fit = () => {
      const v = hm.viewBox.baseVal, cx = +hm.dataset.cx, cy = +hm.dataset.cy;
      const r = hm.getBoundingClientRect();
      const narrow = r.width < 760;
      const x = narrow ? cx - v.width / 2 : cx - v.width * 0.62;
      hm.setAttribute('viewBox', Math.max(-v.width * 0.35, Math.min(1000 - v.width * 0.65, x)).toFixed(1) + ' ' + (narrow ? cy - v.height * 0.13 : v.y).toFixed(1) + ' ' + v.width + ' ' + v.height);
    };
    fit(); addEventListener('resize', fit);
  }

  // Horizontal shelves: drag to scroll on desktop
  document.querySelectorAll('.row').forEach((row) => {
    let down = false, sx = 0, sl = 0, moved = false;
    row.addEventListener('pointerdown', (e) => { if (e.pointerType !== 'mouse') return; down = true; moved = false; sx = e.clientX; sl = row.scrollLeft; });
    window.addEventListener('pointerup', () => { down = false; });
    row.addEventListener('pointermove', (e) => { if (!down) return; const dx = e.clientX - sx; if (Math.abs(dx) > 4) moved = true; row.scrollLeft = sl - dx; });
    row.addEventListener('click', (e) => { if (moved) { e.preventDefault(); moved = false; } }, true);
  });

  // Tabs: any [data-tabs] block with [data-tab] buttons and [data-panel] panels
  document.querySelectorAll('[data-tabs]').forEach((box) => {
    const btns = [...box.querySelectorAll('[data-tab]')];
    btns.forEach((b) => b.addEventListener('click', () => {
      btns.forEach((x) => x.setAttribute('aria-selected', String(x === b)));
      box.querySelectorAll('[data-panel]').forEach((p) => { p.hidden = p.dataset.panel !== b.dataset.tab; });
    }));
  });

  // Ads can open a lead-card tab directly, e.g. /lease/?tab=l opens "What will my place lease for?"
  (function () {
    const t = new URLSearchParams(location.search).get('tab');
    const card = document.getElementById('lead');
    if (!t || !card) return;
    const b = card.querySelector('[data-tab="' + t.replace(/[^a-z]/gi, '') + '"]');
    if (b) b.click();
  })();

  // Buttons that open a tab in the lead card: [data-tabgo="v"] (home value) or "b" (find a home)
  document.querySelectorAll('[data-tabgo]').forEach((a) => a.addEventListener('click', (ev) => {
    const card = document.getElementById('lead');
    if (!card) return;
    ev.preventDefault();
    const b = card.querySelector('[data-tab="' + a.dataset.tabgo + '"]');
    if (b) b.click();
    card.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }));

  // "What's my home worth" style shortcuts pre-check the right box in the contact form
  document.querySelectorAll('[data-preset]').forEach((a) => a.addEventListener('click', () => {
    const box = document.querySelector('#contact input[value="' + a.dataset.preset[0].toUpperCase() + a.dataset.preset.slice(1) + '"]');
    if (box) box.checked = true;
  }));

  // On-page section nav: highlight the section in view
  const sub = document.querySelector('.subnav');
  if (sub && 'IntersectionObserver' in window) {
    const links = [...sub.querySelectorAll('a[href^="#"]')];
    const map = new Map(links.map((a) => [a.getAttribute('href').slice(1), a]));
    const io = new IntersectionObserver((ents) => {
      ents.forEach((en) => { if (en.isIntersecting) { links.forEach((l) => l.classList.remove('on')); const a = map.get(en.target.id); if (a) { a.classList.add('on'); a.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } } });
    }, { rootMargin: '-30% 0px -60% 0px' });
    map.forEach((_, id) => { const el = document.getElementById(id); if (el) io.observe(el); });
  }

  // Search palette: Cmd/Ctrl+K or "/" anywhere, or any [data-cmdk] button
  const dlg = document.getElementById('cmdk');
  if (dlg) {
    const input = document.getElementById('cmdk-q');
    const list = document.getElementById('cmdk-list');
    let data = null, items = [], sel = 0, lastFocus = null;
    const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const load = () => data ? Promise.resolve(data) : fetch('/assets/search.json?v=' + (document.querySelector('meta[name=ng-v]')||{}).content||'').then((r) => r.json()).then((d) => (data = d)).catch(() => (data = []));
    const QUICK = ["What's my home worth?", 'Find me a home', 'LA News', 'Contact'];
    const score = (it, words) => {
      const t = it.t.toLowerCase(), hay = (it.t + ' ' + it.s + ' ' + it.k).toLowerCase();
      let sc = 0;
      for (const w of words) { if (!hay.includes(w)) return -1; sc += t.startsWith(w) ? 5 : t.includes(w) ? 3 : 1; }
      return sc + (it.g === 'Neighborhoods' ? 2 : it.g === 'Best of LA' ? 2 : it.g === 'Places' ? 0 : 1);
    };
    const render = () => {
      const q = input.value.trim().toLowerCase();
      let res;
      if (!q) {
        res = QUICK.map((t) => (data || []).find((x) => x.t === t)).filter(Boolean).map((x) => Object.assign({}, x, { g: 'Start here' }));
      } else {
        const words = q.split(/\s+/);
        res = (data || []).map((x) => [score(x, words), x]).filter((x) => x[0] >= 0).sort((a, b) => b[0] - a[0]).slice(0, 14).map((x) => x[1]);
        const go = []; res.forEach((x) => { if (!go.includes(x.g)) go.push(x.g); });
        res = go.flatMap((g) => res.filter((x) => x.g === g));
      }
      items = res; sel = 0;
      if (!res.length) { list.innerHTML = '<li class="cmdk-empty">Nothing found. Try a neighborhood, a ZIP like 90049, a place, or a word like "tacos".</li>'; return; }
      let g = '', html = '';
      res.forEach((x, i) => {
        if (x.g !== g) { g = x.g; html += '<li class="grp">' + esc(g) + '</li>'; }
        html += '<li><a href="' + esc(x.u) + '" role="option" data-i="' + i + '" aria-selected="' + (i === 0) + '"' + (x.u.startsWith('http') ? ' target="_blank" rel="noopener"' : '') + '><span><b>' + esc(x.t) + '</b><small>' + esc(x.s || '') + '</small></span><i aria-hidden="true">&rarr;</i></a></li>';
      });
      list.innerHTML = html;
    };
    const move = (d) => {
      const as = [...list.querySelectorAll('a')]; if (!as.length) return;
      sel = (sel + d + as.length) % as.length;
      as.forEach((a, i) => a.setAttribute('aria-selected', String(i === sel)));
      as[sel].scrollIntoView({ block: 'nearest' });
    };
    const open = () => { lastFocus = document.activeElement; dlg.hidden = false; document.body.style.overflow = 'hidden'; input.value = ''; load().then(render); render(); setTimeout(() => input.focus(), 10); };
    const close = () => { dlg.hidden = true; document.body.style.overflow = ''; if (lastFocus) lastFocus.focus(); };
    document.querySelectorAll('[data-cmdk]').forEach((b) => b.addEventListener('click', open));
    dlg.addEventListener('click', (e) => { if (e.target === dlg || e.target.closest('[data-close]')) close(); });
    list.addEventListener('click', (e) => { if (e.target.closest('a')) close(); });
    input.addEventListener('input', render);
    input.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown') { e.preventDefault(); move(1); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); move(-1); }
      else if (e.key === 'Enter') { const a = list.querySelector('a[aria-selected="true"]'); if (a) { e.preventDefault(); a.click(); } }
    });
    document.addEventListener('keydown', (e) => {
      const typing = /INPUT|TEXTAREA|SELECT/.test((document.activeElement || {}).tagName || '');
      if ((e.key === 'k' || e.key === 'K') && (e.metaKey || e.ctrlKey)) { e.preventDefault(); dlg.hidden ? open() : close(); }
      else if (e.key === '/' && !typing && dlg.hidden) { e.preventDefault(); open(); }
      else if (e.key === 'Escape' && !dlg.hidden) close();
    });
  }
}

// Photo gallery lightbox
{
  const box = document.querySelector('.lightbox');
  const gal = document.querySelector('[data-gallery]');
  if (box && gal) {
    const all = [...gal.querySelectorAll('.gall i')].map((i) => ({ src: i.dataset.full, alt: i.dataset.alt }));
    const img = box.querySelector('img'), cap = box.querySelector('.lb-c');
    let at = 0;
    const show = (k) => { at = (k + all.length) % all.length; img.src = all[at].src; img.alt = all[at].alt; cap.textContent = all[at].alt + '  (' + (at + 1) + ' of ' + all.length + ')'; };
    const open = (src) => { const k = all.findIndex((a) => a.src === src); show(k < 0 ? 0 : k); box.hidden = false; document.body.style.overflow = 'hidden'; box.querySelector('.lb-x').focus(); };
    const close = () => { box.hidden = true; document.body.style.overflow = ''; };
    gal.querySelectorAll('.g').forEach((b) => b.addEventListener('click', () => open(b.dataset.full)));
    box.querySelector('.lb-x').addEventListener('click', close);
    box.querySelector('.lb-p').addEventListener('click', () => show(at - 1));
    box.querySelector('.lb-n').addEventListener('click', () => show(at + 1));
    box.addEventListener('click', (ev) => { if (ev.target === box) close(); });
    document.addEventListener('keydown', (ev) => { if (box.hidden) return; if (ev.key === 'Escape') close(); if (ev.key === 'ArrowLeft') show(at - 1); if (ev.key === 'ArrowRight') show(at + 1); });
  }
}

// Phone menu
(() => {
  const btn = document.querySelector('.hd-menu'), panel = document.getElementById('mnav');
  if (!btn || !panel) return;
  const set = (open) => {
    panel.hidden = !open; btn.setAttribute('aria-expanded', String(open));
    document.documentElement.classList.toggle('mn-open', open);
  };
  btn.addEventListener('click', () => set(panel.hidden));
  panel.addEventListener('click', (e) => { if (e.target.closest('a,[data-cmdk]')) set(false); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !panel.hidden) set(false); });
  window.matchMedia('(min-width:941px)').addEventListener('change', (m) => { if (m.matches) set(false); });
})();

// Header over the hero: solid once scrolled
(() => {
  const top = document.querySelector('.top.over');
  if (!top) return;
  const on = () => top.classList.toggle('scrolled', window.scrollY > 30);
  on();
  window.addEventListener('scroll', on, { passive: true });
})();

// Hero slideshow
(() => {
  const hero = document.querySelector('.lux-hero');
  if (!hero) return;
  const figs = [...hero.querySelectorAll('.lh-slides figure')];
  const dots = [...hero.querySelectorAll('.lh-dots button')];
  const cap = hero.querySelector('.lh-cap');
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let i = 0, timer = null, ready = false;
  const load = (f) => {
    const im = f && f.querySelector('img[data-src]');
    if (!im) return;
    im.srcset = im.dataset.srcset; im.src = im.dataset.src;
    im.removeAttribute('data-src'); im.removeAttribute('data-srcset');
  };
  const show = (n) => {
    i = (n + figs.length) % figs.length;
    load(figs[i]);
    figs.forEach((f, k) => f.classList.toggle('on', k === i));
    dots.forEach((d, k) => d.setAttribute('aria-current', k === i ? 'true' : 'false'));
    const f = figs[i], c = f.dataset.cap, h = f.dataset.href;
    if (c) { cap.hidden = false; cap.textContent = c; if (h) cap.setAttribute('href', h); else cap.removeAttribute('href'); }
    else cap.hidden = true;
    if (ready) load(figs[(i + 1) % figs.length]);
  };
  const play = () => {
    clearInterval(timer);
    if (reduce) return;
    timer = setInterval(() => { if (!document.hidden) show(i + 1); }, 6500);
  };
  dots.forEach((d, k) => d.addEventListener('click', () => { show(k); play(); }));
  show(0);
  const start = () => { ready = true; load(figs[1]); play(); };
  if (document.readyState === 'complete') start(); else window.addEventListener('load', start);
})();

// Call, text and message popups. Call/Text still open the phone app; on a computer the popup also shows the number and a QR code.
(() => {
  const reach = document.getElementById('ngd-reach');
  const msg = document.getElementById('ngd-msg');
  if (!reach || !msg || typeof reach.showModal !== 'function') return;
  const phoneUI = window.matchMedia('(pointer: coarse) and (max-width: 820px)');
  const kick = reach.querySelector('.kick'), num = reach.querySelector('.ngd-num');
  const qr = reach.querySelector('.ngd-qr img'), alt = reach.querySelector('[data-alt]');
  const tel = num.getAttribute('href').replace(/^(tel|sms):/, '');
  const setMode = (m) => {
    const text = m === 'text';
    kick.textContent = text ? 'Text Nathaniel' : 'Call Nathaniel';
    num.setAttribute('href', (text ? 'sms:' : 'tel:') + tel);
    qr.src = text ? qr.dataset.text : qr.dataset.call;
    qr.alt = 'QR code to ' + (text ? 'text ' : 'call ') + num.textContent;
    alt.setAttribute('href', (text ? 'tel:' : 'sms:') + tel);
    alt.textContent = text ? 'Call instead' : 'Text instead';
  };
  const open = (d) => {
    [reach, msg].forEach((x) => { if (x !== d && x.open) x.close(); });
    if (!d.open) d.showModal();
  };
  document.addEventListener('click', (ev) => {
    const a = ev.target.closest('a[href^="tel:"], a[href^="sms:"], a[href^="mailto:"], [data-msg]');
    if (!a) return;
    const href = a.getAttribute('href') || '';
    if (a.hasAttribute('data-msg') || (href.startsWith('mailto:') && !a.closest('dialog'))) {
      ev.preventDefault();
      open(msg);
      return;
    }
    if (href.startsWith('mailto:')) return;
    const m = href.startsWith('sms:') ? 'text' : 'call';
    if (a.closest('#ngd-reach')) { setMode(m); return; }
    if (phoneUI.matches) return;
    setMode(m);
    setTimeout(() => open(reach), 60);
  });
  [reach, msg].forEach((d) => d.addEventListener('click', (ev) => {
    if (ev.target === d || ev.target.closest('[data-close]')) d.close();
  }));
  const copy = reach.querySelector('[data-copy]');
  copy.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(copy.dataset.copy); if (window.NGfx) { window.NGfx.swap(copy, 'Copied'); window.NGfx.toast('Number copied'); } else copy.textContent = 'Copied'; }
    catch (e) { copy.textContent = copy.dataset.copy; }
    setTimeout(() => { if (window.NGfx) window.NGfx.swap(copy, 'Copy number'); else copy.textContent = 'Copy number'; }, 1800);
  });
})();

// Listing films: every film plays on its own, muted, whenever it is on screen. No buttons needed.
(() => {
  const seen = (box, on, off) => {
    if (!('IntersectionObserver' in window)) { on(); return; }
    new IntersectionObserver((ents) => ents.forEach((en) => (en.isIntersecting ? on() : off && off())), { threshold: 0.2, rootMargin: '200px 0px' }).observe(box);
  };
  document.querySelectorAll('[data-film]').forEach((box) => {
    const v = box.querySelector('video'), snd = box.querySelector('.film-snd');
    v.muted = true;
    // Phones in portrait get the vertical cut when there is one, so a tall hero stays sharp.
    if (v.dataset.srcM && window.matchMedia('(max-width:860px) and (orientation:portrait)').matches) {
      v.dataset.src = v.dataset.srcM; if (v.dataset.posterM) v.poster = v.dataset.posterM;
    }
    const go = () => { if (!v.getAttribute('src')) { v.src = v.dataset.src; v.preload = 'auto'; } const pr = v.play(); if (pr) pr.catch(() => {}); };
    seen(box, go, () => v.pause());
    if (snd) snd.addEventListener('click', () => {
      if (v.muted && box.dataset.full && v.getAttribute('src') !== box.dataset.full) { v.src = box.dataset.full; v.loop = false; v.currentTime = 0; }
      v.muted = !v.muted; snd.setAttribute('aria-pressed', String(!v.muted)); snd.setAttribute('aria-label', v.muted ? 'Turn sound on' : 'Turn sound off');
      box.classList.toggle('sound', !v.muted); go();
      if (!v.muted && window.NG) window.NG.answer('Watched film', document.title);
    });
  });
  document.querySelectorAll('[data-vimeo]').forEach((box) => {
    let done = false;
    seen(box, () => {
      if (done) return; done = true;
      const f = document.createElement('iframe');
      f.src = 'https://player.vimeo.com/video/' + box.dataset.vimeo + '?autoplay=1&muted=1&loop=1&autopause=0&playsinline=1&background=1&dnt=1&title=0&byline=0&portrait=0&quality=1080p';
      f.allow = 'autoplay; fullscreen; picture-in-picture'; f.title = 'Video tour'; f.setAttribute('loading', 'eager');
      box.appendChild(f); box.classList.add('playing');
    });
  });
})();

// Satellite maps: the Google satellite view loads when the map scrolls near the screen; until then a real aerial photo holds its place.
(() => {
  const boxes = document.querySelectorAll('.sat[data-sat]');
  if (!boxes.length) return;
  const load = (box) => {
    if (box.dataset.on) return;
    box.dataset.on = '1';
    const f = document.createElement('iframe');
    f.src = box.dataset.sat; f.title = 'Satellite map'; f.loading = 'lazy'; f.allowFullscreen = true;
    f.referrerPolicy = 'no-referrer-when-downgrade';
    f.addEventListener('load', () => box.classList.add('live'));
    box.appendChild(f);
  };
  if (!('IntersectionObserver' in window)) { boxes.forEach(load); return; }
  const io = new IntersectionObserver((ents) => ents.forEach((en) => {
    if (en.isIntersecting) { load(en.target); io.unobserve(en.target); }
  }), { rootMargin: '500px 0px' });
  boxes.forEach((b) => io.observe(b));
})();

// Neighborhood page: highlight the section you're reading in the sticky bar.
(() => {
  const bar = document.querySelector('.nb-sub');
  if (!bar || !('IntersectionObserver' in window)) return;
  const links = [...bar.querySelectorAll('a[href^="#"]')];
  const map = new Map(links.map((a) => [a.getAttribute('href').slice(1), a]));
  const io = new IntersectionObserver((ents) => ents.forEach((en) => {
    if (!en.isIntersecting) return;
    links.forEach((a) => a.removeAttribute('aria-current'));
    const a = map.get(en.target.id);
    if (a) { a.setAttribute('aria-current', 'true'); a.scrollIntoView({ block: 'nearest', inline: 'nearest' }); }
  }), { rootMargin: '-45% 0px -50% 0px' });
  map.forEach((_, id) => { const s = document.getElementById(id); if (s) io.observe(s); });
})();
