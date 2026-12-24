// Motion: hero intro, scroll reveals, parallax, count-ups, magnetic buttons, a "View" cursor on homes,
// a scroll progress line and a header that steps aside while you read. Page-to-page fades live in CSS (view transitions).
(() => {
  const d = document, root = d.documentElement;
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const FINE = matchMedia('(hover: hover) and (pointer: fine)').matches;
  const $$ = (s, r) => Array.from((r || d).querySelectorAll(s));
  if (RM) { root.classList.add('mo-go'); return; }

  // ---------- hero intro ----------
  const go = () => requestAnimationFrame(() => requestAnimationFrame(() => root.classList.add('mo-go')));
  go();

  // ---------- count-up on the hero stats ----------
  const ease = (t) => 1 - Math.pow(1 - t, 4);
  const countUp = (dd, delay) => {
    const raw = dd.textContent.trim(), m = raw.match(/^([^\d]*)([\d.]+)(.*)$/);
    if (!m) return;
    const [, pre, num, post] = m, to = parseFloat(num), dec = (num.split('.')[1] || '').length;
    dd.setAttribute('aria-label', raw); dd.textContent = pre + (0).toFixed(dec) + post;
    setTimeout(() => {
      const t0 = performance.now(), dur = 1700;
      const step = (now) => {
        const k = Math.min(1, (now - t0) / dur);
        dd.textContent = pre + (to * ease(k)).toFixed(dec) + post;
        if (k < 1) requestAnimationFrame(step); else dd.textContent = raw;
      };
      requestAnimationFrame(step);
    }, delay);
  };
  $$('.hm-stats dd').forEach((dd, i) => countUp(dd, 1250 + i * 140));

  // ---------- scroll reveals ----------
  const io = new IntersectionObserver((ents) => ents.forEach((en) => {
    if (!en.isIntersecting) return;
    en.target.classList.add('mo-in'); io.unobserve(en.target);
  }), { rootMargin: '0px 0px -8% 0px', threshold: 0.12 });
  const reveal = (sel, cls, step) => $$(sel).forEach((el, i) => {
    el.classList.add('mo-r', cls);
    if (step) el.style.setProperty('--d', (i * step) + 'ms');
    io.observe(el);
  });
  reveal('.hm-me', 'mo-wipe');
  reveal('.hm-rv-r > .kick, .hm-head > .kick, .hm-rv-links, .hm-head .hm-more, .hm-nw .hm-more, .hm-qnav, .hm-gal-head', 'mo-up');
  reveal('.hm-nw li', 'mo-left', 90);
  reveal('main .lx-card', 'mo-card', 0);
  $$('main .lx-grid, main .lx-sold').forEach((g) => $$('.lx-card', g).forEach((c, i) => c.style.setProperty('--d', (i % 3) * 120 + 'ms')));

  // ---------- hero parallax, header behaviour, progress line ----------
  const hero = d.querySelector('.hm-hero'), vid = hero && hero.querySelector('.hm-vid'), inner = hero && hero.querySelector('.hm-in');
  const top = d.querySelector('.top');
  const bar = d.createElement('div'); bar.className = 'mo-bar'; bar.setAttribute('aria-hidden', 'true'); d.body.appendChild(bar);
  let lastY = scrollY, ticking = false;
  const frame = () => {
    ticking = false;
    const y = scrollY, h = innerHeight, max = Math.max(1, root.scrollHeight - h);
    bar.style.transform = 'scaleX(' + Math.min(1, y / max).toFixed(4) + ')';
    if (hero && y < h * 1.2) {
      vid.style.transform = 'translate3d(0,' + (y * 0.38).toFixed(1) + 'px,0)';
      const k = Math.min(1, y / (h * 0.75));
      inner.style.transform = 'translate3d(0,' + (-y * 0.12).toFixed(1) + 'px,0)';
      inner.style.opacity = (1 - k * 0.9).toFixed(3);
      hero.style.setProperty('--dim', (k * 0.55).toFixed(3));
    }
    if (top && !root.classList.contains('mn-open')) {
      const down = y > lastY + 4, up = y < lastY - 4;
      if (down && y > h * 0.9) top.classList.add('mo-hide');
      else if (up || y < 120) top.classList.remove('mo-hide');
    }
    lastY = y;
  };
  addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(frame); } }, { passive: true });
  frame();

  if (!FINE) return;

  // ---------- magnetic buttons ----------
  $$('.hd-tel, .hm-form button[type=submit], .hm-more, .hm-btns .btn, .hm-alt').forEach((b) => {
    b.classList.add('mo-mag');
    b.addEventListener('pointermove', (e) => {
      const r = b.getBoundingClientRect();
      const x = (e.clientX - r.left - r.width / 2) * 0.22, y = (e.clientY - r.top - r.height / 2) * 0.32;
      b.style.transform = 'translate3d(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px,0)';
    });
    b.addEventListener('pointerleave', () => { b.style.transform = ''; });
  });

  // ---------- "View" cursor over homes ----------
  const cards = $$('.hm-slide:not(.hm-end), main .lx-ph');
  if (!cards.length) return;
  const cur = d.createElement('div'); cur.className = 'mo-cur'; cur.setAttribute('aria-hidden', 'true'); cur.innerHTML = '<span>View</span>';
  d.body.appendChild(cur);
  let tx = 0, ty = 0, cx = 0, cy = 0, live = false, raf = 0;
  const follow = () => {
    cx += (tx - cx) * 0.2; cy += (ty - cy) * 0.2;
    cur.style.transform = 'translate3d(' + cx.toFixed(1) + 'px,' + cy.toFixed(1) + 'px,0)';
    raf = live || Math.abs(tx - cx) + Math.abs(ty - cy) > 0.5 ? requestAnimationFrame(follow) : 0;
  };
  addEventListener('pointermove', (e) => { tx = e.clientX; ty = e.clientY; if (!raf) raf = requestAnimationFrame(follow); }, { passive: true });
  cards.forEach((c) => {
    c.classList.add('mo-nocur');
    c.addEventListener('pointerenter', (e) => { if (!live) { cx = tx = e.clientX; cy = ty = e.clientY; } live = true; cur.classList.add('on'); if (!raf) raf = requestAnimationFrame(follow); });
    c.addEventListener('pointerleave', () => { live = false; cur.classList.remove('on'); });
  });
})();

// ---------- v33: quote showcase, kinetic type, sideways gallery, image band ----------
(() => {
  const d = document, RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (RM) return;
  const $$ = (s, r) => Array.from((r || d).querySelectorAll(s));

  // quotes rotate every 6.5s; tap a bar to jump; hover pauses
  const qs = d.querySelector('[data-qs]');
  if (qs) {
    const items = $$('.hm-q', qs), bars = $$('.hm-qb'), DUR = 6500;
    let k = 0, timer = 0, left = DUR, started = 0;
    const show = (n) => {
      k = (n + items.length) % items.length;
      items.forEach((q, i) => q.classList.toggle('is-on', i === k));
      bars.forEach((b, i) => { b.classList.remove('is-on'); b.classList.toggle('is-done', i < k); void b.offsetWidth; if (i === k) b.classList.add('is-on'); });
      left = DUR; arm();
    };
    const arm = () => { clearTimeout(timer); started = performance.now(); timer = setTimeout(() => show(k + 1), left); };
    bars.forEach((b, i) => b.addEventListener('click', () => show(i)));
    qs.addEventListener('pointerenter', () => { clearTimeout(timer); left -= performance.now() - started; qs.classList.add('paused'); });
    qs.addEventListener('pointerleave', () => { qs.classList.remove('paused'); arm(); });
    const seen = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { show(0); seen.disconnect(); } }), { threshold: 0.4 });
    seen.observe(qs);
  }

  // big band headline letters
  const bt = d.querySelector('.hm-band-t');
  if (bt) {
    let n = 0;
    bt.setAttribute('aria-label', bt.textContent);
    bt.innerHTML = bt.textContent.split(' ').map((w) => '<span class="mw" aria-hidden="true">' + Array.from(w).map((c) => '<span class="mc" style="--i:' + (n++) + '">' + c + '</span>').join('') + '</span>').join(' ');
    const band = bt.closest('.hm-band');
    new IntersectionObserver((es, o) => es.forEach((e) => { if (e.isIntersecting) { band.classList.add('mo-in'); o.disconnect(); } }), { threshold: 0.35 }).observe(band);
  }

  // scroll-linked pieces
  const r1 = d.querySelector('.hm-mq-row.r1'), r2 = d.querySelector('.hm-mq-row.r2'), mq = d.querySelector('.hm-mq');
  const gal = d.querySelector('.hm-gal'), track = gal && gal.querySelector('.hm-gal-track'), prog = gal && gal.querySelector('.hm-gal-prog i');
  const count = gal && gal.querySelector('.hm-gal-count b');
  const slides = gal ? $$('.hm-slide:not(.hm-end)', gal) : [];
  const band = d.querySelector('.hm-band'), bimg = band && band.querySelector('.hm-band-img');
  const wide = matchMedia('(min-width:861px)');
  let dist = 0;
  const layout = () => {
    if (!gal) return;
    if (wide.matches) {
      gal.classList.add('pin');
      dist = Math.max(0, track.scrollWidth - innerWidth);
      gal.style.height = (innerHeight + dist) + 'px';
    } else {
      gal.classList.remove('pin'); gal.style.height = ''; track.style.transform = ''; dist = 0;
    }
  };
  const vp = gal && gal.querySelector('.hm-gal-vp');
  const tick = () => {
    const h = innerHeight;
    if (mq) {
      const r = mq.getBoundingClientRect();
      if (r.bottom > 0 && r.top < h) {
        const t = (h - r.top) * 0.45;
        r1.style.transform = 'translate3d(' + (-t).toFixed(1) + 'px,0,0)';
        r2.style.transform = 'translate3d(' + (t - r2.scrollWidth / 3).toFixed(1) + 'px,0,0)';
      }
    }
    if (gal) {
      const r = gal.getBoundingClientRect();
      let p;
      if (gal.classList.contains('pin')) {
        p = Math.min(1, Math.max(0, -r.top / Math.max(1, dist)));
        track.style.transform = 'translate3d(' + (-p * dist).toFixed(1) + 'px,0,0)';
      } else {
        p = vp.scrollWidth > vp.clientWidth ? vp.scrollLeft / (vp.scrollWidth - vp.clientWidth) : 0;
      }
      prog.style.transform = 'scaleX(' + (0.12 + p * 0.88).toFixed(4) + ')';
      if (count) count.textContent = String(Math.min(slides.length, 1 + Math.floor(p * slides.length * 0.999))).padStart(2, '0');
      slides.forEach((s) => {
        const sr = s.getBoundingClientRect(), c = (sr.left + sr.width / 2 - innerWidth / 2) / innerWidth;
        s.style.setProperty('--px', (-c * 3).toFixed(2) + '%');
      });
    }
    if (band) {
      const r = band.getBoundingClientRect();
      if (r.bottom > 0 && r.top < h) {
        const c = (r.top + r.height / 2 - h / 2) / h;
        bimg.style.transform = 'translate3d(0,' + (c * 12).toFixed(2) + '%,0)';
      }
    }
  };
  let ticking = false;
  const req = () => { if (!ticking) { ticking = true; requestAnimationFrame(() => { ticking = false; tick(); }); } };
  layout(); tick();
  addEventListener('scroll', req, { passive: true });
  addEventListener('resize', () => { layout(); req(); });
  wide.addEventListener('change', () => { layout(); req(); });
  if (vp) vp.addEventListener('scroll', req, { passive: true });
  addEventListener('load', () => { layout(); req(); });
})();
