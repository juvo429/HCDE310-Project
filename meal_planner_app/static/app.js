/* Save buttons: toggle in the background so the page doesn't reload.
   On the Saved page an unsaved card stays until the page is refreshed. */
document.addEventListener('submit', async e => {
  const form = e.target;
  const btn = form.querySelector('button.save');
  if (!btn || !form.action.includes('/favorite/')) return;
  e.preventDefault();
  if (btn.disabled) return;
  btn.disabled = true;
  try {
    const res = await fetch(form.action, { method: 'POST', headers: { Accept: 'application/json' } });
    if (!res.ok) throw new Error(res.status);
    const { saved } = await res.json();
    btn.classList.toggle('saved', saved);
    btn.setAttribute('aria-pressed', saved);
    const label = saved ? 'Remove saved recipe' : 'Save recipe';
    if (btn.hasAttribute('aria-label')) btn.setAttribute('aria-label', label);
    if (btn.hasAttribute('title')) btn.title = label;
    const text = btn.querySelector('.save-text');   // recipe page "Save" / "Saved"
    if (text) text.textContent = saved ? 'Saved' : 'Save';
  } catch {
    form.submit();   // fall back to a normal save if the background request fails
  } finally {
    btn.disabled = false;
  }
});

/* Max price sliders ($0–$25): the nav, plus the home page hero.
   All sliders on a page stay in sync. Each sends its value as max_cost; at $25 it shows "Any"
   and sends nothing, which means no price limit. */
(function () {
  const sliders = [...document.querySelectorAll('.price-slider')];
  if (!sliders.length) return;
  const MIN = 0, MAX = 25;
  const nav = document.getElementById('nav-search');
  const onSearch = nav && nav.dataset.onSearch === 'true';

  const clamp = v => Math.min(MAX, Math.max(MIN, Math.round(Number(v) || 0)));
  const remember = v => { try { localStorage.setItem('mealbudget.maxPrice', String(v)); } catch {} };
  const recall = () => {
    try { const v = localStorage.getItem('mealbudget.maxPrice'); if (v !== null) return clamp(v); } catch {}
    return MAX;
  };

  // The search page's URL wins; other pages use the last value picked
  const urlValue = nav ? nav.querySelector('input[name="max_cost"]').value : '';
  let max = onSearch ? (urlValue === '' ? MAX : clamp(urlValue)) : recall();

  // `typing` = the price box being typed in; it isn't rewritten mid-typing
  function show(typing) {
    sliders.forEach(s => {
      const range = s.querySelector('input[type="range"]');
      const hidden = s.querySelector('input[type="hidden"]');
      range.value = max;
      range.style.setProperty('--pct', ((max - MIN) / (MAX - MIN)) * 100 + '%');
      range.setAttribute('aria-valuetext', max === MAX ? 'Any price' : `$${max}`);
      const text = s.querySelector('.price-value');
      if (text) text.textContent = max === MAX ? 'Any' : `$${max}`;
      const box = s.querySelector('.price-box input');
      if (box && box !== typing) box.value = max === MAX ? '' : max;   // blank box = "Any"
      hidden.value = max;
      hidden.disabled = max === MAX;
    });
  }
  show();
  remember(max);

  sliders.forEach(s => {
    const range = s.querySelector('input[type="range"]');
    range.addEventListener('input', () => { max = clamp(range.value); show(); remember(max); });
    // On the search page, letting go of the nav slider re-runs the search
    range.addEventListener('change', () => { if (onSearch && s.closest('form') === nav) nav.requestSubmit(); });

    // Typed price: moves the slider as you type; blank or $25+ means no limit
    const box = s.querySelector('.price-box input');
    if (box) {
      box.addEventListener('input', () => {
        max = box.value === '' ? MAX : clamp(box.value);
        show(box);
        remember(max);
      });
      box.addEventListener('change', () => show());   // tidy the box (e.g. 12.7 -> 13, 30 -> Any)
    }
  });
})();
