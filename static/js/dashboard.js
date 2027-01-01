const el = id => document.getElementById(id);
el('jobs')?.addEventListener('change', e => location.assign(e.target.value));
el('choose')?.addEventListener('click', () => document.querySelector('dialog').showModal());

const clean = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

function filter() {
  const term = clean(el('search').value.trim());
  const state = el('filter').value;
  document.querySelectorAll('.item').forEach(row => {
    row.hidden = Boolean((state && state !== row.dataset.state) ||
      !clean(row.textContent).includes(term));
  });
  el('empty').hidden = !!document.querySelector('.item:not([hidden])');
}
el('search')?.addEventListener('input', filter);
el('filter')?.addEventListener('change', filter);
el('reset')?.addEventListener('click', () => {
  el('search').value = '';
  el('filter').value = '';
  filter();
  el('search').focus();
});
