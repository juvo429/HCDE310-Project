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

/* Filter and sort menus (search results, Saved page) apply as soon as one is changed */
document.addEventListener('change', e => {
  const form = e.target.closest('form[data-autosubmit]');
  if (form && e.target.matches('select')) form.requestSubmit();
});

/* Max price boxes (the nav, plus the home page hero) stay in sync and remember the last
   price typed. Blank means no price limit, and a blank box isn't sent with the search. */
(function () {
  const boxes = [...document.querySelectorAll('input[name="max_cost"]')];
  if (!boxes.length) return;
  const KEY = 'mealbudget.maxPrice';
  const nav = document.getElementById('nav-search');
  const onSearch = nav && nav.dataset.onSearch === 'true';

  // The search page shows the price it searched with; other pages show the last one typed
  if (!onSearch) {
    let saved = '';
    try { saved = localStorage.getItem(KEY) || ''; } catch {}
    boxes.forEach(b => { b.value = saved; });
  }

  boxes.forEach(box => {
    box.addEventListener('input', () => {
      boxes.forEach(b => { if (b !== box) b.value = box.value; });
      try { localStorage.setItem(KEY, box.value.trim()); } catch {}
    });
  });

  document.addEventListener('submit', e => {
    const box = e.target.querySelector('input[name="max_cost"]');
    if (box && box.value.trim() === '') box.disabled = true;
  });
  // Coming back with the browser's back button: turn blank boxes back on
  window.addEventListener('pageshow', () => boxes.forEach(b => { b.disabled = false; }));
})();
