// Motion layer: twenty micro-interactions on top of the static pages. Pure progressive enhancement; nothing here is needed to use the site.
(() => {
  const doc = document, html = doc.documentElement;
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const FINE = matchMedia('(hover: hover) and (pointer: fine)').matches;
  const $$ = (s, r) => Array.from((r || doc).querySelectorAll(s));
  const el = (tag, cls, inner) => { const e = doc.createElement(tag); if (cls) e.className = cls; if (inner != null) e.innerHTML = inner; return e; };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const store = { get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} } };
  html.classList.add('fx');
  const main = doc.querySelector('main') || doc.body;
  const below = (e) => e.getBoundingClientRect().top > innerHeight * 0.92;

  const ICON = {
    check: '<svg class="fx-chk" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
    x: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>',
    heart: '<svg class="fx-hrt" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5s-7.5-4.6-7.5-10.4A4.3 4.3 0 0 1 12 7.4a4.3 4.3 0 0 1 7.5 2.7c0 5.8-7.5 10.4-7.5 10.4z"/></svg>',
    tick: '<svg viewBox="0 0 16 16"><path d="M3.5 8.5l3 3 6-7"/></svg>',
  };

  // In-view helper
  const io = 'IntersectionObserver' in window ? new IntersectionObserver((ents) => ents.forEach((en) => {
    if (!en.isIntersecting) return;
    io.unobserve(en.target); en.target.classList.add('fx-in'); if (en.target._fxIn) en.target._fxIn();
  }), { rootMargin: '0px 0px -6% 0px', threshold: 0.15 }) : null;
  const onView = (e, fn) => { e._fxIn = fn; if (io) io.observe(e); else { e.classList.add('fx-in'); if (fn) fn(); } };

  // Gooey filter, shared
  doc.body.appendChild(el('div', '', '<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><filter id="fx-goo"><feGaussianBlur in="SourceGraphic" stdDeviation="3.2" result="b"/><feColorMatrix in="b" mode="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 20 -8" result="g"/><feComposite in="SourceGraphic" in2="g" operator="atop"/></filter></svg>').firstChild);

  // 17. Toasts
  let tw = null;
  const closeToast = (t) => { if (!t || t._c) return; t._c = 1; t.classList.remove('on'); t.classList.add('off'); setTimeout(() => t.remove(), 380); };
  const toast = (msg, o) => {
    o = o || {};
    if (!tw) { tw = el('div', 'fx-toasts'); tw.setAttribute('role', 'status'); tw.setAttribute('aria-live', 'polite'); doc.body.appendChild(tw); }
    const ms = o.ms || 4200;
    const t = el('div', 'fx-toast', `<span class="fx-t-ic">${o.icon || ICON.check}</span><span class="fx-t-m">${esc(msg)}</span>${o.href ? `<a class="fx-t-a" href="${esc(o.href)}">${esc(o.label || 'Open')}</a>` : ''}<button type="button" class="fx-t-x" aria-label="Close">${ICON.x}</button><i class="fx-t-bar"></i>`);
    t.style.setProperty('--ms', ms + 'ms');
    tw.appendChild(t);
    while (tw.children.length > 3) { const f = tw.firstElementChild; f._c = 1; f.remove(); }
    requestAnimationFrame(() => requestAnimationFrame(() => t.classList.add('on')));
    let tm = setTimeout(() => closeToast(t), ms);
    t.addEventListener('mouseenter', () => { clearTimeout(tm); t.querySelector('.fx-t-bar').style.animationPlayState = 'paused'; });
    t.addEventListener('mouseleave', () => { t.querySelector('.fx-t-bar').style.animationPlayState = ''; tm = setTimeout(() => closeToast(t), 1600); });
    t.querySelector('.fx-t-x').addEventListener('click', () => closeToast(t));
    return t;
  };

  // 4. Confetti
  const confetti = (from) => {
    if (RM) return;
    const c = el('canvas', 'fx-confetti'); c.setAttribute('aria-hidden', 'true');
    const dpr = Math.min(2, devicePixelRatio || 1); c.width = innerWidth * dpr; c.height = innerHeight * dpr;
    doc.body.appendChild(c);
    const x = c.getContext('2d'); x.scale(dpr, dpr);
    const r = from && from.getBoundingClientRect ? from.getBoundingClientRect() : { left: innerWidth / 2, width: 0, top: innerHeight / 2 };
    const ox = r.left + r.width / 2, oy = Math.max(40, Math.min(innerHeight - 80, r.top + 60));
    const cols = ['#9b6237', '#d9a882', '#c9a45c', '#f0cfae', '#1a1612', '#fffaf2'];
    const P = Array.from({ length: 90 }, () => {
      const a = -Math.PI / 2 + (Math.random() - 0.5) * 2.1, v = 7 + Math.random() * 9;
      return { x: ox, y: oy, vx: Math.cos(a) * v, vy: Math.sin(a) * v, w: 5 + Math.random() * 6, h: 3 + Math.random() * 5, r: Math.random() * 6, vr: (Math.random() - 0.5) * 0.4, c: cols[(Math.random() * cols.length) | 0], s: Math.random() < 0.3 };
    });
    const t0 = performance.now();
    const step = (now) => {
      const k = (now - t0) / 1700;
      x.clearRect(0, 0, innerWidth, innerHeight);
      P.forEach((p) => {
        p.vx *= 0.985; p.vy = p.vy * 0.985 + 0.32; p.x += p.vx; p.y += p.vy; p.r += p.vr;
        x.save(); x.globalAlpha = Math.max(0, 1 - k * k); x.translate(p.x, p.y); x.rotate(p.r); x.fillStyle = p.c;
        if (p.s) { x.beginPath(); x.arc(0, 0, p.h / 1.6, 0, 7); x.fill(); } else x.fillRect(-p.w / 2, -p.h / 2, p.w, p.h * Math.abs(Math.cos(p.r * 2)));
        x.restore();
      });
      if (k < 1) requestAnimationFrame(step); else c.remove();
    };
    requestAnimationFrame(step);
  };

  // 7. Success check
  const okSvg = '<svg class="fx-ok" viewBox="0 0 54 54" aria-hidden="true"><circle class="fx-ok-f" cx="27" cy="27" r="24"/><circle cx="27" cy="27" r="24"/><path d="M17 28l7 7 13-15"/></svg>';
  const addCheck = (box) => { if (box && !box.querySelector('.fx-ok')) box.insertAdjacentHTML('afterbegin', okSvg); };

  // 10. Error shake
  const shake = (e) => {
    if (!e) return;
    const t = e.querySelector && (e.querySelector('.lf-body') || e);
    [t, e.querySelector && e.querySelector('.lf-err')].forEach((n) => { if (!n) return; n.classList.remove('fx-shake'); void n.offsetWidth; n.classList.add('fx-shake'); });
    setTimeout(() => $$('.fx-shake', e.parentNode || doc).forEach((n) => n.classList.remove('fx-shake')), 700);
    try { if (navigator.vibrate) navigator.vibrate([18, 40, 18]); } catch (er) {}
  };

  // 3. Text state swap
  const swap = (b, text) => {
    if (!b) return;
    if (RM || text.length > 40) { b.textContent = text; return; }
    b.textContent = '';
    const w = el('fx-v', 'fx-sw'); w.setAttribute('aria-hidden', 'true');
    Array.from(text).forEach((ch, n) => { const s = el('fx-c'); s.textContent = ch; s.style.setProperty('--i', n); w.appendChild(s); });
    const sr = el('fx-s', 'sr-only'); sr.textContent = text;
    b.appendChild(sr); b.appendChild(w);
  };

  const sent = (root, msg) => {
    confetti(root);
    toast(msg || 'Sent.');
    setTimeout(() => {
      const d = root.querySelector && (root.querySelector('.lf-done') || root.querySelector('.lead-msg, .msg, [role=status]'));
      if (d && d.classList.contains('lf-done')) addCheck(d);
    }, 40);
  };
  window.NGfx = { toast, confetti, shake, swap, sent };

  // 1. 3D tilt
  if (FINE && !RM) {
    const tilt = (t) => {
      if (t._fxT) return; t._fxT = 1;
      if (getComputedStyle(t).position === 'static') t.style.position = 'relative';
      t.classList.add('fx-tilt'); t.appendChild(el('fx-gl', 'fx-glare'));
      let raf = 0, ev = null;
      const run = () => {
        raf = 0; const r = t.getBoundingClientRect();
        const px = (ev.clientX - r.left) / r.width, py = (ev.clientY - r.top) / r.height;
        t.style.setProperty('--ry', ((px - 0.5) * 9).toFixed(2) + 'deg');
        t.style.setProperty('--rx', ((0.5 - py) * 7).toFixed(2) + 'deg');
        t.style.setProperty('--gx', (px * 100).toFixed(1) + '%'); t.style.setProperty('--gy', (py * 100).toFixed(1) + '%');
      };
      t.addEventListener('pointerenter', () => { t.classList.remove('fx-off'); t.classList.add('fx-on'); });
      t.addEventListener('pointermove', (e) => { ev = e; if (!raf) raf = requestAnimationFrame(run); });
      t.addEventListener('pointerleave', () => { t.classList.remove('fx-on'); t.classList.add('fx-off'); t.style.setProperty('--rx', '0deg'); t.style.setProperty('--ry', '0deg'); });
    };
    setTimeout(() => $$('.pf-c, .tile, .pc, .why-c, .mth-c, .pk-card, .fx-cw, .grid > a.card').forEach(tilt), 0);
  }

  // 2. Number pop-in
  const NUM = /\$?\d[\d,.]*(?:\s?[MKk%+])*\+?/;
  const popNum = (host) => {
    if (host._fxN) return; host._fxN = 1;
    const tw2 = doc.createTreeWalker(host, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = tw2.nextNode())) {
      const m = n.nodeValue.match(NUM);
      if (!m) continue;
      const after = n.splitText(m.index); after.splitText(m[0].length);
      const w = el('fx-n', 'fx-num'), sr = el('fx-s', 'sr-only'), vis = el('fx-v', '');
      sr.textContent = m[0]; vis.setAttribute('aria-hidden', 'true'); vis.style.display = 'inline-flex';
      Array.from(m[0]).forEach((ch, i) => { const d = el('fx-d', 'fx-d'); d.textContent = ch === ' ' ? ' ' : ch; d.style.setProperty('--i', i); vis.appendChild(d); });
      w.appendChild(sr); w.appendChild(vis); after.replaceWith(w);
      onView(w, () => w.classList.add('fx-go'));
      return;
    }
  };
  if (!RM) $$('.rv-score b, .trust-i, .grid .card .price, .fh-st, .dyk-n, .how > li > span, .pf-t b, main dd:not(.hm-stats dd), .mt-k b, .stat b').forEach(popNum);

  // 3b. Rotating place names in the landing-page eyebrow
  const AREAS = ['Los Angeles', 'Beverly Hills', 'Brentwood', 'Santa Monica', 'Venice', 'Mar Vista', 'Silver Lake', 'Los Feliz', 'Sherman Oaks'];
  $$('.lp-hero .kick').forEach((k) => {
    if (RM || k.textContent.trim() !== 'Los Angeles') return;
    const s = el('fx-v', 'fx-rot'); s.textContent = AREAS[0]; k.textContent = ''; k.appendChild(s); k.setAttribute('aria-label', 'Los Angeles');
    let i = 0;
    setInterval(() => {
      if (doc.hidden) return;
      s.classList.add('fx-out');
      setTimeout(() => { i = (i + 1) % AREAS.length; s.textContent = AREAS[i]; s.classList.remove('fx-out'); s.classList.add('fx-pre'); void s.offsetWidth; s.classList.remove('fx-pre'); }, 380);
    }, 2600);
  });

  // 5. Gooey plus on FAQs
  $$('.faq-i summary').forEach((s) => s.insertAdjacentHTML('beforeend', '<fx-p class="fx-plus" aria-hidden="true"><fx-g class="fx-goo"><fx-b></fx-b><fx-b></fx-b></fx-g><fx-l></fx-l><fx-l></fx-l></fx-p>'));

  // 6. Icon swap on film sound buttons
  $$('.film-snd').forEach((b) => { b.innerHTML = '<fx-v class="fx-ic" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M11 5 6 9H2v6h4l5 4V5z"/><path d="m23 9-6 6M17 9l6 6"/></svg><svg viewBox="0 0 24 24"><path d="M11 5 6 9H2v6h4l5 4V5z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M19 5a10 10 0 0 1 0 14"/></svg></fx-v>'; });

  // 8. Avatar group from the reviews on the page
  const people = $$('.rv-card figcaption').map((f) => ({ i: ((f.querySelector('.rv-av') || {}).textContent || '').trim(), n: ((f.querySelector('b') || {}).textContent || '').trim() })).filter((p) => p.i && p.n);
  const seenP = new Set(); const uniq = people.filter((p) => !seenP.has(p.n) && seenP.add(p.n));
  if (uniq.length) {
    const group = () => { const g = el('fx-g', 'fx-avs'); g.setAttribute('aria-hidden', 'true'); uniq.slice(0, 5).forEach((p, i) => { const a = el('fx-av', 'fx-av'); a.textContent = p.i; a.dataset.n = p.n.split(' ')[0]; a.style.setProperty('--i', i); g.appendChild(a); }); return g; };
    $$('.rv-score').forEach((s) => s.appendChild(group()));
  }

  // 9. Card stack: fan the photo stack once when it comes into view on touch screens; tap to fan again
  $$('.lb-me').forEach((m) => {
    if (!m.querySelector('.lb-stack')) return;
    if (!FINE && !RM) onView(m, () => { setTimeout(() => m.classList.add('fx-fan'), 300); setTimeout(() => m.classList.remove('fx-fan'), 2100); });
    m.addEventListener('click', (e) => { if (e.target.closest('a')) return; m.classList.toggle('fx-fan'); });
  });

  // 11. Clear inputs with a dissolve
  const XSEL = '#cmdk-q, #fh-a, input.lf-in[name=address], input.lf-as, input.lf-in[name=typed]';
  const placeX = (inp) => {
    const b = inp._fxX; if (!b) return;
    b.style.left = (inp.offsetLeft + inp.offsetWidth - 38) + 'px';
    b.style.top = (inp.offsetTop + (inp.offsetHeight - 28) / 2) + 'px';
  };
  const dissolve = (inp) => {
    const v = inp.value; if (!v) return;
    if (!RM) {
      const cs = getComputedStyle(inp), o = el('fx-v', 'fx-dis');
      o.setAttribute('aria-hidden', 'true');
      o.style.font = cs.font; o.style.letterSpacing = cs.letterSpacing; o.style.color = cs.color;
      o.style.left = (inp.offsetLeft + parseFloat(cs.paddingLeft) + parseFloat(cs.borderLeftWidth)) + 'px';
      o.style.top = inp.offsetTop + 'px'; o.style.height = inp.offsetHeight + 'px';
      o.style.display = 'flex'; o.style.alignItems = 'center';
      const chars = Array.from(v.slice(0, 80));
      chars.forEach((ch, i) => { const s = el('fx-c'); s.textContent = ch; s.style.setProperty('--i', chars.length - i); s.style.setProperty('--dx', ((Math.random() - 0.3) * 40).toFixed(1) + 'px'); s.style.setProperty('--dy', (-8 - Math.random() * 26).toFixed(1) + 'px'); s.style.setProperty('--r', ((Math.random() - 0.5) * 70).toFixed(0) + 'deg'); o.appendChild(s); });
      inp.parentNode.insertBefore(o, inp.nextSibling);
      setTimeout(() => o.remove(), 900 + chars.length * 14);
    }
    inp.value = '';
    inp.dispatchEvent(new Event('input', { bubbles: true }));
    inp.focus();
  };
  const attachX = (inp) => {
    if (inp._fxX || !inp.parentNode) return;
    if (!inp.placeholder) inp.placeholder = ' ';
    const b = el('button', 'fx-x', ICON.x); b.type = 'button'; b.setAttribute('aria-label', 'Clear'); b.tabIndex = -1;
    inp._fxX = b; inp.classList.add('fx-hasx');
    inp.insertAdjacentElement('afterend', b);
    b.addEventListener('mousedown', (e) => e.preventDefault());
    b.addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); dissolve(inp); });
    placeX(inp);
    if ('ResizeObserver' in window) new ResizeObserver(() => placeX(inp)).observe(inp);
  };
  const scanX = (r) => $$(XSEL, r).forEach(attachX);
  scanX(doc);
  addEventListener('resize', () => $$(XSEL).forEach(placeX));
  doc.addEventListener('input', (e) => { if (e.target._fxX) placeX(e.target); });
  doc.addEventListener('focusin', (e) => { if (e.target.matches && e.target.matches(XSEL)) { attachX(e.target); placeX(e.target); } });

  // 12. Skeletons behind lazy images
  $$('.pf-c img, .grid .card .ph img, .tile img, .pc img, .nb-gal img, .pk-card img').forEach((im) => {
    if (im.complete && im.naturalWidth) return;
    const box = im.parentElement; if (!box) return;
    im.classList.add('fx-im', 'fx-ld'); box.classList.add('fx-sk');
    const done = () => { im.classList.remove('fx-ld'); box.classList.remove('fx-sk'); };
    im.addEventListener('load', done, { once: true }); im.addEventListener('error', done, { once: true });
    setTimeout(done, 9000);
  });

  // 13. Text reveal on section headings
  if (!RM) $$('h2', main).forEach((h) => {
    if (!below(h) || h.closest('.lflow, .lp-card, .pf-c, .card, .tile, .faq-i, dialog, .fx-toast, [hidden]')) return;
    const nodes = []; const w = doc.createTreeWalker(h, NodeFilter.SHOW_TEXT); let n; while ((n = w.nextNode())) nodes.push(n);
    let i = 0;
    nodes.forEach((t) => {
      const parts = t.nodeValue.split(/(\s+)/); if (parts.length < 1) return;
      const f = doc.createDocumentFragment();
      parts.forEach((p) => { if (!p) return; if (/^\s+$/.test(p)) { f.appendChild(doc.createTextNode(p)); return; } const s = el('fx-w', 'fx-w'); s.textContent = p; s.style.setProperty('--i', i++); f.appendChild(s); });
      t.replaceWith(f);
    });
    onView(h);
  });

  // 14. Shimmer text
  const cta = doc.querySelector('.nav a[href="/home-value"]'); if (cta && !RM) cta.classList.add('fx-shim', 'fx-loop');
  if (!RM) $$('.kick, .lf-kick').forEach((k) => { if (!below(k)) return; k.classList.add('fx-shim'); onView(k); });

  // 15. Organic shimmer backgrounds
  if (!RM) $$('.lead-band, .lp-hero, .lp-end, .mt-tease').forEach((s) => { s.classList.add('fx-orgh'); s.insertBefore(el('fx-o', 'fx-org', '<fx-b></fx-b><fx-b></fx-b><fx-b></fx-b>'), s.firstChild); s.firstChild.setAttribute('aria-hidden', 'true'); });

  // 16. Dropdown morph with a sliding highlight
  $$('.nav-dd .dd').forEach((dd) => {
    const pill = el('fx-p', 'fx-pill'); pill.setAttribute('aria-hidden', 'true'); dd.insertBefore(pill, dd.firstChild);
    $$('a', dd).forEach((a, i) => {
      a.style.setProperty('--i', i);
      const go = () => { pill.style.height = a.offsetHeight + 'px'; pill.style.setProperty('--py', a.offsetTop + 'px'); dd.classList.add('fx-hov'); };
      a.addEventListener('mouseenter', go); a.addEventListener('focus', go);
    });
    dd.addEventListener('mouseleave', () => dd.classList.remove('fx-hov'));
  });

  // 18. Like button on listing cards
  const SKEY = 'ng-saved';
  let saved = store.get(SKEY, []);
  $$('.grid:not(.sold) > a.card').forEach((card) => {
    const w = el('div', 'fx-cw'); card.parentNode.insertBefore(w, card); w.appendChild(card);
    const id = card.getAttribute('href') || '';
    const addr = ((card.querySelector('.addr') || {}).textContent || '').trim() || id;
    const b = el('button', 'fx-like', ICON.heart + Array.from({ length: 7 }, (_, i) => `<fx-b style="--a:${(i * 360) / 7}deg"></fx-b>`).join(''));
    b.type = 'button';
    const set = (on) => { b.setAttribute('aria-pressed', String(on)); b.setAttribute('aria-label', (on ? 'Remove ' : 'Save ') + addr + (on ? ' from saved homes' : ' to saved homes')); };
    set(saved.includes(id));
    b.addEventListener('click', (e) => {
      e.preventDefault(); e.stopPropagation();
      const on = !saved.includes(id);
      saved = on ? saved.concat(id) : saved.filter((x) => x !== id); store.set(SKEY, saved); set(on);
      b.classList.remove('fx-pop'); void b.offsetWidth; if (on) b.classList.add('fx-pop');
      if (window.NG) window.NG.answer('Saved homes', saved.length ? saved.join(', ') : 'None');
      if (window.gtag) window.gtag('event', on ? 'save_home' : 'unsave_home', { home: addr });
      if (on) toast(`Saved ${addr}. Want more like it?`, { icon: ICON.heart, href: '/buy', label: 'Send me similar' });
      else toast('Removed from saved homes', { icon: ICON.x, ms: 2400 });
    });
    w.appendChild(b);
  });

  // 19. Learn more hover: arrow links
  const ARR = /\s*(\u2192|\u2197)\s*$/;
  const arrows = [];
  const aw = doc.createTreeWalker(doc.body, NodeFilter.SHOW_TEXT, { acceptNode: (n) => (ARR.test(n.nodeValue) && n.parentElement && n.parentElement.closest('a') && !n.parentElement.closest('.fx-toast, .lflow, script, style') ? 1 : 3) });
  let an; while ((an = aw.nextNode())) arrows.push(an);
  arrows.forEach((t) => {
    const p = t.parentElement, m = t.nodeValue.match(ARR);
    t.nodeValue = t.nodeValue.replace(ARR, '') + '\u00a0';
    const s = el('fx-a', 'fx-arr', `<fx-c>${m[1]}</fx-c><fx-c>${m[1]}</fx-c>`); s.setAttribute('aria-hidden', 'true');
    p.insertBefore(s, t.nextSibling);
    if (!p.closest('.btn')) p.classList.add('fx-more');
  });

  // 20. Checkbox ticks in the lead flows, plus a pop on the one just tapped
  let lastTap = null;
  doc.addEventListener('click', (e) => { const b = e.target.closest && e.target.closest('.lflow button'); if (b) lastTap = b.dataset.h || b.dataset.any || b.dataset.v || null; }, true);
  const ticks = (root) => {
    $$('.lf-many .lf-opt, .lf-h, .lf-any', root).forEach((b) => {
      if (b.querySelector('.fx-cb')) return;
      b.insertAdjacentHTML('afterbegin', `<fx-cb class="fx-cb" aria-hidden="true">${ICON.tick}</fx-cb>`);
      if (lastTap && (b.dataset.h === lastTap || b.dataset.any === lastTap) && b.classList.contains('on')) { b.classList.add('fx-pop'); setTimeout(() => b.classList.remove('fx-pop'), 500); }
    });
  };
  doc.addEventListener('click', (e) => {
    const b = e.target.closest && e.target.closest('.lf-many .lf-opt');
    if (b) setTimeout(() => { if (b.classList.contains('on')) { b.classList.add('fx-pop'); setTimeout(() => b.classList.remove('fx-pop'), 500); } }, 0);
  });

  // Lead flows re-render their steps: re-apply the per-step effects each time
  $$('.lflow').forEach((root) => {
    const apply = () => { ticks(root); scanX(root); $$('.lf-kick', root).forEach((k) => { if (!k._fxS && !RM) { k._fxS = 1; k.classList.add('fx-shim', 'fx-in'); } }); if (root.querySelector('.lf-done:not(.lf-mini)')) addCheck(root.querySelector('.lf-done:not(.lf-mini)')); };
    apply();
    new MutationObserver(apply).observe(root, { childList: true });
  });
  // Search palette results render late too
  const cq = doc.getElementById('cmdk-q'); if (cq) attachX(cq);
})();
