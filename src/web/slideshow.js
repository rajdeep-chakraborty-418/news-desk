/* Slideshow module: a big panel on a section page that shows the section's articles one after another.
   Self-contained: it adds its own button to the "Show articles" bar and its own panel above the article grid, and touches nothing else.
   The page only does two things (see index.html):
     Slideshow.mount({ section, label, seconds, descUrl })  once, when a section page whose sections.json entry has "slideshow" is built
     Slideshow.update(articles, { title, ago, first })     after every render(), with the articles the filters AND the From/To range leave
                                                          (first = the number of the first one in the section's list)
   The descriptions are not in the section's data file: they are fetched from descUrl ({story link: text}) the first time the panel opens.
   A slide is a story card: picture, headline, newspaper, age and "Open original". The panel plays the articles in list order and
   starts over at the end; the filters and the From/To range are never changed by it. Changing a filter or the range restarts it at the
   first article of the new set.   Needs slideshow.css. */
const Slideshow = (() => {
  const SECONDS = [5, 10, 15, 30, 60];
  const KEY = "sojo_slide_seconds";
  let descs = null, descState = "", cfg = null, root = null, queue = [], queueKeys = [], opts = {}, at = 0, playing = false, timer = 0, startedAt = 0, spent = 0, seconds = 10, open = false;
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
  const $q = (sel) => root.querySelector(sel);
  const store = {
    get() { try { return parseInt(localStorage.getItem(KEY), 10) || 0; } catch (e) { return 0; } },
    set(v) { try { localStorage.setItem(KEY, String(v)); } catch (e) {} },
  };

  function mount(config) {
    if (root) return;
    cfg = config;
    seconds = store.get() || cfg.seconds || 10;
    const bar = document.getElementById("rangebar"), grid = document.getElementById("grid");
    if (!bar || !grid) return;
    const btn = el("button", "ssbtn", "▶ Slideshow"); btn.type = "button"; btn.id = "ssopen";
    btn.title = "Play the articles one after another, using the current filters";
    btn.onclick = () => (open ? close() : show());
    bar.insertBefore(btn, document.getElementById("rcount"));
    root = el("section", "sshow"); root.id = "sshow"; root.hidden = true; root.setAttribute("aria-label", "Slideshow");
    const head = el("div", "sshead");
    head.append(el("strong", "sstitle", "Slideshow · " + (cfg.label || "")), el("span", "sscount"));
    const ctl = el("div", "ssctl");
    const mk = (cls, text, title, fn) => { const b = el("button", cls, text); b.type = "button"; b.title = title; b.onclick = fn; return b; };
    const sel = el("select", "ssecs"); sel.setAttribute("aria-label", "Seconds per article");
    const all = [...new Set(SECONDS.concat([cfg.seconds || 10, seconds]))].sort((a, b) => a - b);
    for (const s of all) sel.append(new Option(s + " s", s));
    sel.value = String(seconds);
    sel.onchange = () => { seconds = parseInt(sel.value, 10); store.set(seconds); if (playing) schedule(true); };
    ctl.append(mk("ssprev", "⏮", "Previous article (←)", () => go(-1)), mk("ssplay", "⏸", "Pause / play (space)", toggle),
      mk("ssnext", "⏭", "Next article (→)", () => go(1)), sel,
      mk("ssfull", "⛶", "Full screen", () => { if (root.requestFullscreen) root.requestFullscreen().catch(() => {}); }),
      mk("ssclose", "✕", "Close the slideshow (Esc)", close));
    head.append(ctl);
    const stage = el("div", "ssstage"); stage.setAttribute("aria-live", "off");
    const prog = el("div", "ssprog"); prog.append(el("div", "ssbar"));
    root.append(head, stage, prog);
    root.addEventListener("mouseenter", () => { if (playing) hold(); });
    root.addEventListener("mouseleave", () => { if (playing) schedule(false); });
    grid.parentNode.insertBefore(root, grid);
    document.addEventListener("keydown", (e) => {
      if (!open || /^(INPUT|SELECT|TEXTAREA)$/.test((e.target.tagName || ""))) return;
      if (e.key === "ArrowRight") { e.preventDefault(); go(1); }
      else if (e.key === "ArrowLeft") { e.preventDefault(); go(-1); }
      else if (e.key === " ") { e.preventDefault(); toggle(); }
      else if (e.key === "Escape" && !document.fullscreenElement) close();
    });
  }

  function update(list, options) {
    opts = options || {};
    const next = list || [];
    const key = (a) => a.link + "|" + (options && options.title ? options.title(a) : a.title);     // the English toggle changes the headline only
    const keys = next.map(key);
    const same = keys.length === queueKeys.length && keys.every((k, n) => k === queueKeys[n]);
    queue = next; queueKeys = keys;
    if (same) return;                                    // a re-render with the same articles (clock tick, view change): carry on
    at = 0;                                              // a different set (filter, range, newspaper ...): start at its first article
    if (open) { paint(); if (playing) schedule(true); }
  }

  function loadDescriptions() {                         // once, when the panel is first opened; a missing file just means slides without text
    if (descState || !cfg.descUrl) return;
    descState = "loading";
    fetch(cfg.descUrl, { cache: "no-cache" }).then((r) => (r.ok ? r.json() : {})).catch(() => ({}))
      .then((m) => { descs = m || {}; descState = "done"; if (open) paint(); });
  }
  function show() { if (!root) return; loadDescriptions(); open = true; root.hidden = false; document.getElementById("ssopen").setAttribute("aria-pressed", "true"); playing = true; paint(); schedule(true); root.scrollIntoView({ block: "nearest" }); }
  function close() {
    open = false; playing = false; clearTimeout(timer);
    root.hidden = true; document.getElementById("ssopen").setAttribute("aria-pressed", "false");
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
  }
  function toggle() { playing = !playing; if (playing) schedule(true); else hold(); paintControls(); }
  function go(step) {
    if (!queue.length) return;
    at = (at + step + queue.length) % queue.length;
    paint(); if (playing) schedule(true);
  }
  // the timer: schedule(true) starts the countdown for the article on show afresh, schedule(false) continues after a hover
  function schedule(fresh) {
    clearTimeout(timer);
    if (fresh) spent = 0;
    if (!queue.length) return;
    startedAt = Date.now();
    const left = Math.max(0, seconds * 1000 - spent);
    const bar = $q(".ssbar");
    bar.style.transition = "none"; bar.style.width = (100 * spent / (seconds * 1000)) + "%";
    void bar.offsetWidth;
    bar.style.transition = `width ${left}ms linear`; bar.style.width = "100%";
    timer = setTimeout(() => go(1), left);
  }
  function hold() {
    clearTimeout(timer);
    spent += Date.now() - startedAt;
    const bar = $q(".ssbar"), w = getComputedStyle(bar).width;
    bar.style.transition = "none"; bar.style.width = w;
  }

  function paintControls() {
    $q(".ssplay").textContent = playing ? "⏸" : "▶";
    $q(".sscount").textContent = queue.length ? `${at + 1} of ${queue.length}` + (opts.first > 1 ? ` · article #${opts.first + at}` : "") : "0 articles";
  }
  function paint() {
    paintControls();
    const stage = $q(".ssstage"); stage.replaceChildren();
    const a = queue[at];
    if (!a) { stage.append(el("div", "ssempty", "No articles match the current filters.")); return; }
    const pic = el("div", "sspic"); pic.append(el("div", "ssph", (a.source || "?").charAt(0)));
    if (a.image && a.image.startsWith("https://")) {
      const img = new Image(); img.alt = ""; img.referrerPolicy = "no-referrer"; img.loading = "eager";
      img.onload = () => pic.append(img); img.src = a.image;
    }
    const text = el("div", "sstext");
    const meta = el("div", "ssmeta", [a.source, a.state || a.continent, opts.ago ? opts.ago(a.published) : ""].filter(Boolean).join(" · "));
    const h = el("h2", "ssheadline", opts.title ? opts.title(a) : a.title);
    text.append(meta, h);
    const body = a.summary || (descs && descs[a.link]);
    if (body) text.append(el("p", "sssummary", body));
    else if (descState === "loading") text.append(el("p", "sssummary ssloading", "Loading the description…"));
    if (opts.title && opts.title(a) !== a.title) text.append(el("div", "ssorig", a.title));
    const link = el("a", "ssopenlink", "Open original article ↗"); link.href = a.link; link.target = "_blank"; link.rel = "noopener noreferrer";
    text.append(link);
    stage.append(pic, text);
  }
  return { mount, update };
})();
