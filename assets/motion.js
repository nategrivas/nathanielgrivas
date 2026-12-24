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
  reveal('.hm-rv-r > .kick, .hm-head > .kick, .hm-rv-links, .hm-head .hm-more, .hm-nw .hm-more', 'mo-up');
  reveal('.hm-quotes figure', 'mo-up', 120);
  reveal('.hm-card', 'mo-card', 140);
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
  const cards = $$('.hm-card, main .lx-ph');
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
