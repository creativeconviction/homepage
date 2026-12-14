// Creative Conviction — the landing page opening (see opening.css for the beats); it runs by itself on the first load of a visit. Uses the CC / PORTS / IMGS / REFS data the page carries.
(() => {
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches, body = document.body;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const shuffle = a => { for (let i = a.length - 1; i > 0; i--) { const j = Math.random() * (i + 1) | 0; [a[i], a[j]] = [a[j], a[i]]; } return a; };
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const $ = id => document.getElementById(id);
  const intro = $("intro"), stage = $("stage"), board = $("board"), main = $("main"), cue = $("cue"), peek = $("peek");
  const bySlug = Object.fromEntries(CC.interviews.map(x => [x.slug, x]));
  const refOf = n => { const r = REFS[n]; if (!r) return null; const x = bySlug[r.slug]; return x ? { x, q: r.q, cap: !!r.cap } : null; };
  const quoted = (q, cap) => cap ? esc(q) : "&ldquo;" + esc(q) + "&rdquo;";

  // The wordmark, letter by letter, each starting somewhere else on the screen
  intro.querySelectorAll(".line").forEach(l => { l.innerHTML = [...l.dataset.text].map(c => `<span class="ch">${c}</span>`).join(""); });
  [...intro.querySelectorAll(".ch")].forEach((c, i) => {
    c.style.setProperty("--dl", (Math.random() * 220 + i * 16 | 0) + "ms");
    c.style.transform = `translate(${(Math.random() - .5) * innerWidth * .9}px, ${(Math.random() - .5) * innerHeight * .8}px) rotate(${(Math.random() - .5) * 80}deg) scale(${.4 + Math.random() * 1.3})`;
  });

  // The list, one row per guest in their print colour (counted as in topline.js, so the number matches the portrait): on a wide screen a magazine contents page (big coloured numbers, titles, faces);
  // on a phone stacked colour bands. Each face from the opening lands in its row.
  // Above the list: what it is, and chips to narrow it by kind of guest or topic (plus a search for a name or company)
  const TAGS = ["Founders", "Design", "Product", "AI", "Tools", "Hardware", "Brand", "Craft", "Consumer"].filter(t => CC.interviews.some(x => (x.tags || []).includes(t)));
  main.innerHTML = `<section class="interviews" id="interviews">
    <header class="ix-head">
      <div class="ix-intro"><h2>Interviews</h2><p>Long conversations with the founders and designers shaping creativity, capital and AI. <span class="ix-n">${CC.interviews.length} issues</span></p></div>
      <div class="ix-filter" role="group" aria-label="Filter interviews">
        <button type="button" class="ix-chip on" data-tag="" aria-pressed="true">All</button>${TAGS.map(t => `<button type="button" class="ix-chip" data-tag="${t}" aria-pressed="false">${t}</button>`).join("")}
        <label class="ix-search"><span class="vh">Search people or companies</span><input type="search" id="ix-q" placeholder="Search people" autocomplete="off" /></label>
      </div>
    </header>
    <p class="ix-empty" id="ix-empty" hidden>No interviews match. <button type="button" id="ix-reset">Show all</button></p>
    <ul class="list spines v-contents" id="list">${CC.interviews.map((x, i) => `
    <li class="row" data-tags="${esc((x.tags || []).join("|"))}" data-q="${esc((x.name + " " + x.company + " " + x.role + " " + x.headline).toLowerCase())}" style="--i:${i};${(g => `--g:var(--cc-${g})${g === "yellow" ? ";--gt:#A98B00" : g === "sky" ? ";--gt:#3B88B8" : `;--gt:var(--cc-${g})`}`)(["pink", "yellow", "blue-print", "orange-print", "green", "lilac", "red", "sky"][((i + 15 - CC.interviews.length) % 8 + 8) % 8])}"><a${x.soon ? ' class="soon" aria-disabled="true" tabindex="-1"' : ` href="${x.url}"`}>
      <img class="ph" src="${PORTS[x.slug]}" alt="" width="56" height="56" data-slug="${x.slug}" />
      <span class="sp-label" aria-hidden="true"><b>${String(CC.interviews.length - i).padStart(2, "0")}</b>${esc(x.name)}</span>
      <span class="sp-open">
        <span class="t">${esc(x.headline)}</span>
        <span class="sp-q">&ldquo;${esc(x.quote)}&rdquo;</span>
        <span class="w"><b>${esc(x.name)}</b><br />${esc(x.role)}, <em>${esc(x.company)}</em></span>
        <span class="d">${esc(x.date)}</span>
        <span class="sp-go">Read the interview</span>
      </span>
    </a></li>`).join("")}</ul></section>`;
  const list = $("list");
  {
    const chips = [...main.querySelectorAll(".ix-chip")], q = $("ix-q"), empty = $("ix-empty"), rows = [...list.querySelectorAll(".row")];
    let tag = "";
    const apply = () => {
      const s = q.value.trim().toLowerCase(); let n = 0;
      rows.forEach(r => { const ok = (!tag || r.dataset.tags.split("|").includes(tag)) && (!s || r.dataset.q.includes(s)); r.hidden = !ok; if (ok) n++; });
      chips.forEach(c => { const on = c.dataset.tag === tag; c.classList.toggle("on", on); c.setAttribute("aria-pressed", on); });
      empty.hidden = n > 0;
    };
    chips.forEach(c => c.addEventListener("click", () => { tag = c.dataset.tag === tag ? "" : c.dataset.tag; apply(); }));
    q.addEventListener("input", apply);
    $("ix-reset").addEventListener("click", () => { tag = ""; q.value = ""; apply(); });
  }

  // The board: every face, plus as many pictures as fill the rows exactly (the rest wait for another day). It is laid out for the window
  // it's in and laid out again whenever the window changes size, so it always fills the width with whole rows and sits above the fold.
  const faces = CC.interviews.map(x => ({ face: x.slug, u: PORTS[x.slug] })), pics = shuffle(IMGS.filter(i => REFS[i.n]).map(i => ({ n: i.n, u: i.u }))), total = faces.length + pics.length;
  const seats = shuffle([...Array(total).keys()]);
  function buildBoard() {
    const pad = innerWidth < 560 ? 12 : 32, gap = innerWidth < 560 ? 3 : 5, availH = innerHeight - 56 - pad * 2;
    let cols = innerWidth < 560 ? 6 : 10, cell, rows;
    for (;; cols++) { cell = Math.floor((innerWidth - pad * 2 - gap * (cols - 1)) / cols); rows = Math.floor(total / cols); if (rows * cell + (rows - 1) * gap <= availH || cols > 20) break; }
    board.style.setProperty("--cols", cols); board.style.setProperty("--cell", cell + "px"); board.style.setProperty("--gap", gap + "px");
    const want = rows * cols, chosen = [...faces, ...pics.slice(0, want - faces.length)];
    const slots = seats.filter(i => i < want).map(i => chosen[i]);
    board.innerHTML = slots.map(it => `<div class="tile ${it.face ? "face" : "pic"}" ${it.face ? `data-face="${it.face}"` : `data-n="${it.n}"`} style="--dl:${Math.random() * 240 | 0}ms"><img src="${it.u}" alt="" /></div>`).join("");
  }
  buildBoard();
  let phase = 0, busy = false, rsz = 0, again = false;
  addEventListener("resize", () => { clearTimeout(rsz); rsz = setTimeout(() => { if (phase === 3) return; if (busy) { again = true; return; } buildBoard(); }, 120); });

  // While the board is in focus, a picture under the pointer (or a tapped one) shows its passage beside it
  const canHover = matchMedia("(hover: hover)").matches;
  const peekFor = t => {
    const o = t.dataset.face ? { x: bySlug[t.dataset.face], q: bySlug[t.dataset.face].quote } : refOf(t.dataset.n); if (!o) return;
    peek.innerHTML = `<img src="${t.querySelector("img").src}" alt="" /><div class="cap">${quoted(o.q, o.cap)}<small>${esc(o.x.name)}, <em>${esc(o.x.company)}</em></small></div>`;
    const b = t.getBoundingClientRect(), left = b.left + b.width / 2 < innerWidth / 2;
    if (canHover) { peek.style.left = left ? (b.right + 14) + "px" : ""; peek.style.right = left ? "" : (innerWidth - b.left + 14) + "px"; peek.style.top = Math.max(72, Math.min(innerHeight - 520, b.top)) + "px"; }
    else { peek.style.left = peek.style.right = peek.style.top = ""; }
    peek.classList.add("on");
  };
  const live = () => stage.classList.contains("live") && !stage.classList.contains("colour");
  board.addEventListener("pointerover", e => { if (!live() || !canHover) return; const t = e.target.closest(".tile"); if (t) peekFor(t); });
  board.addEventListener("pointerout", e => { if (canHover && !(e.relatedTarget && e.relatedTarget.closest && e.relatedTarget.closest(".tile"))) peek.classList.remove("on"); });
  board.addEventListener("click", e => { if (!live() || canHover) return; const t = e.target.closest(".tile"); if (!t) return; const k = t.dataset.face || t.dataset.n;
    if (peek.classList.contains("on") && peek.dataset.k === k) peek.classList.remove("on"); else { peekFor(t); peek.dataset.k = k; } });

  // The beats
  const land = () => { phase = 3; body.classList.remove("opening"); body.classList.add("docked"); intro.remove(); stage.classList.add("gone"); cue.classList.remove("on"); peek.classList.remove("on"); list.classList.add("show"); };
  async function beat1() {
    busy = true; cue.classList.remove("on");
    board.classList.add("in"); $("grain").classList.add("on");
    await wait(500); intro.classList.add("out"); body.classList.add("docked");
    await wait(800); phase = 2; busy = false; stage.classList.add("live");
    if (again) { again = false; buildBoard(); }
  }
  async function beat2() {
    busy = true; cue.classList.remove("on"); peek.classList.remove("on"); stage.classList.remove("live");
    stage.classList.add("colour");
    await wait(450);
    const tiles = [...board.querySelectorAll(".tile.face")], order = CC.interviews.map(x => x.slug);
    tiles.sort((a, b) => order.indexOf(a.dataset.face) - order.indexOf(b.dataset.face));
    tiles.forEach((t, k) => {
      const ph = list.querySelector(`.ph[data-slug="${t.dataset.face}"]`);
      // a face with no seat in the list (it is hidden) fades where it is instead of travelling
      if (!ph || !ph.offsetWidth) { t.style.transition = "opacity .5s ease"; t.style.opacity = 0; return; }
      const a = t.getBoundingClientRect(), b = ph.getBoundingClientRect();
      const dx = (b.left + b.width / 2) - (a.left + a.width / 2), dy = (b.top + b.height / 2) - (a.top + a.height / 2), s = b.width / a.width;
      t.style.setProperty("--dl", (k * 30) + "ms"); t.classList.add("fly"); void t.offsetWidth;
      t.style.transform = `translate(${dx}px, ${dy}px) scale(${s})`;
    });
    stage.classList.add("leaving");
    await wait(900 + tiles.length * 30 + 100);
    land();
  }
  const onScrollIntent = () => { if (busy || phase === 3) return; if (phase === 1) beat1(); else if (phase === 2) beat2(); };
  addEventListener("wheel", e => { if (e.deltaY > 2) onScrollIntent(); }, { passive: true });
  let ty = null; addEventListener("touchstart", e => { ty = e.touches[0].clientY; }, { passive: true });
  addEventListener("touchmove", e => { if (ty !== null && ty - e.touches[0].clientY > 12) { ty = null; onScrollIntent(); } }, { passive: true });
  addEventListener("keydown", e => { if (["ArrowDown", "PageDown", " "].includes(e.key)) onScrollIntent(); });

  // A link to #interviews or #library (the Index menu, the old /interviews/ and /library/ addresses) skips the opening and goes straight there
  const target = () => ["#interviews", "#library"].includes(location.hash) ? location.hash.slice(1) : null;
  const go = () => { const id = target(); if (id) requestAnimationFrame(() => document.getElementById(id).scrollIntoView()); };
  addEventListener("hashchange", () => { if (!target()) return; if (phase !== 3) land(); go(); });

  // Once per visit the wordmark assembles from scattered letters and the tagline follows, then it fades straight into the list.
  // TITLE_ONLY skips the Library board and the travelling faces; set it to false to bring the full opening back.
  const OPENING = true, TITLE_ONLY = true;
  let seen = false; try { seen = sessionStorage.getItem("cc-opened") === "1"; sessionStorage.setItem("cc-opened", "1"); } catch (e) {}
  let skip = null;
  const finishTitle = () => { if (phase === 3) return; intro.classList.add("out"); body.classList.add("docked"); setTimeout(land, 650); phase = 3; };
  if (TITLE_ONLY) {
    // scrolling, a swipe or a key skips the title
    const skipNow = () => { if (phase !== 3 && intro.classList.contains("go")) { clearTimeout(skip); finishTitle(); } };
    addEventListener("wheel", e => { if (e.deltaY > 2) skipNow(); }, { passive: true });
    addEventListener("touchmove", skipNow, { passive: true });
    addEventListener("keydown", e => { if (["ArrowDown", "PageDown", " "].includes(e.key)) skipNow(); });
  }
  (async () => {
    body.classList.add("opening"); scrollTo(0, 0);
    const stripes = $("stripes");
    if (!OPENING || reduce || seen || target()) { if (stripes) stripes.remove(); await wait(50); land(); return go(); }
    if (TITLE_ONLY && stripes) {
      // the stripes sweep in, the wordmark is set behind them, and they wipe off to leave it there
      await wait(40); stripes.classList.add("in");
      await wait(1050); intro.classList.add("set", "go"); stripes.classList.add("out");
      setTimeout(() => stripes.remove(), 1000);
      skip = setTimeout(finishTitle, 2400); return;
    }
    if (TITLE_ONLY) { await wait(40); intro.classList.add("go"); skip = setTimeout(finishTitle, 2600); return; }
    [...board.querySelectorAll("img")].forEach(im => im.decode().catch(() => {}));
    await wait(40); intro.classList.add("go");
    await wait(2200); phase = 1;
    if (!busy) await beat1();
    await wait(250);
    if (phase === 2 && !busy) beat2();
  })();
})();
