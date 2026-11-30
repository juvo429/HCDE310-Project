/* Shared logic for every page: storage, placeholder recipes, dates, nav. */

/* ---------- Storage (localStorage, fails safely) ---------- */
const store = {
  get(key, fallback) {
    try {
      const v = localStorage.getItem('mealapp.' + key);
      return v === null ? fallback : JSON.parse(v);
    } catch { return fallback; }
  },
  set(key, value) {
    try { localStorage.setItem('mealapp.' + key, JSON.stringify(value)); } catch {}
  }
};

/* ---------- Placeholder recipes ----------
   Everything about a recipe is derived from its id, so any page can
   rebuild the same recipe from just "?id=..." */
function hash(str) {
  let h = 2166136261;
  for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); }
  return h >>> 0;
}

function recipe(id) {
  id = String(id);
  const h = hash(id);
  return {
    id,
    name: `meal_name #${(h % 900) + 100}`,
    category: 'category',
    area: 'area',
    price: (((h >>> 10) % 4800) + 150) / 100   // $1.50 – $49.49
  };
}
const idFor = seed => hash(seed).toString(36);
const fmtPrice = p => '$' + p.toFixed(2);
const recipeUrl = id => 'recipe-info.html?id=' + encodeURIComponent(id);

/* ---------- Dates (local time, Monday-start weeks) ---------- */
const pad = n => String(n).padStart(2, '0');
const dateKey = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const fromKey = k => { const [y, m, d] = k.split('-').map(Number); return new Date(y, m - 1, d); };
const addDays = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
const today = () => { const d = new Date(); return new Date(d.getFullYear(), d.getMonth(), d.getDate()); };
const startOfWeek = d => addDays(d, -((d.getDay() + 6) % 7));
const sameDay = (a, b) => dateKey(a) === dateKey(b);

/* ---------- Saved recipes + meal plan ---------- */
const SEED_POOL = ['seed-a', 'seed-b', 'seed-c', 'seed-d', 'seed-e', 'seed-f'].map(idFor);
const newUid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);

function getSaved() {
  let s = store.get('saved', null);
  if (s === null) { s = SEED_POOL.slice(0, 4); store.set('saved', s); }
  return s;
}
const isSaved = id => getSaved().includes(id);
function toggleSaved(id) {
  const s = getSaved();
  const i = s.indexOf(id);
  i >= 0 ? s.splice(i, 1) : s.push(id);
  store.set('saved', s);
  return i < 0;
}

// plan = { "YYYY-MM-DD": [ { uid, rid }, ... ] }  (array order = order in the day)
function getPlan() {
  let plan = store.get('plan', null);
  if (plan === null) {
    // First visit: fill this week like the P2 sketch so the pages aren't empty
    plan = {};
    const monday = startOfWeek(today());
    const counts = [2, 1, 1, 1, 2, 2, 0];
    let n = 0;
    counts.forEach((c, i) => {
      const d = addDays(monday, i);
      if (sameDay(d, today()) && c === 0) c = 1;
      if (!c) return;
      plan[dateKey(d)] = Array.from({ length: c }, () => ({ uid: newUid(), rid: SEED_POOL[n++ % SEED_POOL.length] }));
    });
    plan[dateKey(addDays(monday, 9))] = [{ uid: newUid(), rid: SEED_POOL[5] }];
    store.set('plan', plan);
  }
  return plan;
}
function setPlan(plan) {
  for (const k in plan) if (!plan[k].length) delete plan[k];
  store.set('plan', plan);
}

/* ---------- Price range (shared across pages) ---------- */
const PRICE_MIN = 0, PRICE_MAX = 50;
function getRange() {
  const r = store.get('price', [PRICE_MIN, PRICE_MAX]);
  return Array.isArray(r) && r.length === 2 ? r : [PRICE_MIN, PRICE_MAX];
}
function setRange(min, max) {
  store.set('price', [min, max]);
  document.dispatchEvent(new CustomEvent('pricechange', { detail: { min, max } }));
}

/* ---------- Shared markup ---------- */
const X_IMG = `<svg viewBox="0 0 160 120" preserveAspectRatio="none" aria-hidden="true">
  <line x1="0" y1="0" x2="160" y2="120" stroke="#9DAE8F" stroke-width="0.6" vector-effect="non-scaling-stroke"/>
  <line x1="160" y1="0" x2="0" y2="120" stroke="#9DAE8F" stroke-width="0.6" vector-effect="non-scaling-stroke"/>
</svg>`;
const BOOKMARK = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M6 3h12v18l-6-5-6 5z"/></svg>`;

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

// Full-size recipe card with save button
function cardHtml(r) {
  const saved = isSaved(r.id);
  return `<article class="card" data-id="${r.id}">
    <div class="card-img">${X_IMG}
      <button class="save${saved ? ' saved' : ''}" aria-label="Save" aria-pressed="${saved}">${BOOKMARK}</button>
    </div>
    <div class="card-body">
      <div><h3>${escapeHtml(r.name)}</h3><p>${r.category} - ${r.area}</p></div>
      <span class="pill">${fmtPrice(r.price)}</span>
    </div>
  </article>`;
}

// Click handling for a container of .card elements (save toggle / open recipe)
function wireCards(container) {
  container.addEventListener('click', e => {
    const card = e.target.closest('.card');
    if (!card) return;
    const btn = e.target.closest('.save');
    if (btn) {
      const on = toggleSaved(card.dataset.id);
      btn.classList.toggle('saved', on);
      btn.setAttribute('aria-pressed', on);
      return;
    }
    location.href = recipeUrl(card.dataset.id);
  });
}

/* ---------- Nav ---------- */
function renderNav() {
  const nav = document.getElementById('nav');
  if (!nav) return;
  const page = location.pathname.split('/').pop() || 'index.html';
  const q = new URLSearchParams(location.search).get('q') || '';
  nav.className = 'nav';
  nav.innerHTML = `
    <a class="logo" href="index.html" aria-label="Home">APP LOGO</a>

    <form class="search-bar" action="search.html" method="get" role="search">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><line x1="16.5" y1="16.5" x2="21" y2="21"/></svg>
      <input type="search" name="q" placeholder="Search recipes" aria-label="Search recipes" autocomplete="off">
    </form>

    <div class="price-range" title="Meal price range">
      <label class="price-num">$<input type="number" id="price-min" min="${PRICE_MIN}" max="${PRICE_MAX}" step="1" aria-label="Minimum price"></label>
      <div class="dual">
        <div class="bar"><div class="fill"></div></div>
        <input type="range" id="range-min" min="${PRICE_MIN}" max="${PRICE_MAX}" step="1" aria-label="Minimum price">
        <input type="range" id="range-max" min="${PRICE_MIN}" max="${PRICE_MAX}" step="1" aria-label="Maximum price">
      </div>
      <label class="price-num">$<input type="number" id="price-max" min="${PRICE_MIN}" max="${PRICE_MAX}" step="1" aria-label="Maximum price"></label>
    </div>

    <div class="nav-icons">
      <a class="icon-btn${page === 'meal-plan.html' ? ' active' : ''}" aria-label="Meal plan" title="Meal plan" href="meal-plan.html">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><rect x="3" y="4" width="18" height="17" rx="2"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="9" y1="9" x2="9" y2="21"/><line x1="15" y1="9" x2="15" y2="21"/><line x1="3" y1="15" x2="21" y2="15"/></svg>
      </a>
      <button class="icon-btn" aria-label="Profile" title="Profile">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="10" r="3.5"/><path d="M5.5 19c1.5-3 4-4 6.5-4s5 1 6.5 4"/></svg>
      </button>
    </div>`;

  nav.querySelector('.search-bar input').value = q;
  wirePriceRange(nav);
}

function wirePriceRange(nav) {
  const rMin = nav.querySelector('#range-min'), rMax = nav.querySelector('#range-max');
  const nMin = nav.querySelector('#price-min'), nMax = nav.querySelector('#price-max');
  const fill = nav.querySelector('.dual .fill');
  const span = PRICE_MAX - PRICE_MIN;

  function show(min, max) {
    rMin.value = nMin.value = min;
    rMax.value = nMax.value = max;
    // Thumbs are 16px wide, so their centers travel within (100% - 16px)
    const a = (min - PRICE_MIN) / span, b = (max - PRICE_MIN) / span;
    fill.style.left = `calc(8px + (100% - 16px) * ${a})`;
    fill.style.right = `calc(8px + (100% - 16px) * ${1 - b})`;
    // Keep the min thumb grabbable when both sit at the far right
    rMin.style.zIndex = min >= PRICE_MAX - 1 ? 3 : 1;
  }
  const clamp = v => Math.min(PRICE_MAX, Math.max(PRICE_MIN, Math.round(Number(v) || 0)));

  let [min, max] = getRange();
  show(min, max);

  rMin.addEventListener('input', () => { min = Math.min(clamp(rMin.value), max); show(min, max); setRange(min, max); });
  rMax.addEventListener('input', () => { max = Math.max(clamp(rMax.value), min); show(min, max); setRange(min, max); });

  // Typed numbers apply on Enter / leaving the box; if they cross, swap them
  function fromBoxes() {
    let a = nMin.value === '' ? PRICE_MIN : clamp(nMin.value);
    let b = nMax.value === '' ? PRICE_MAX : clamp(nMax.value);
    if (a > b) [a, b] = [b, a];
    min = a; max = b;
    show(min, max);
    setRange(min, max);
  }
  [nMin, nMax].forEach(inp => {
    inp.addEventListener('change', fromBoxes);
    inp.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); inp.blur(); } });
  });
}

document.addEventListener('DOMContentLoaded', renderNav);
