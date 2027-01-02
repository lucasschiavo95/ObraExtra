const el = id => document.getElementById(id);
if (el('jobs')) {
  el('jobs').addEventListener('change', e => location.assign(e.target.value));
  el('jobs').parentElement.hidden = false;
}
if (el('choose')) {
  el('choose').addEventListener('click', () => document.querySelector('dialog').showModal());
  el('choose').hidden = false;
}

const clean = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const search = el('search');
const filter = el('filter');

if (search && filter) {
  const rows = Array.from(document.querySelectorAll('.item'), row => ({
    row, text: clean(row.querySelector('.service').textContent)
  }));
  const feedback = document.querySelector('.filter-feedback');
  const matches = (row, state) => {
    if (state === 'Em atraso') return row.hasAttribute('data-late');
    if (state === 'Ajuste pendente') return row.hasAttribute('data-adjusting');
    return !state || row.dataset.state === state;
  };

  function update() {
    const term = clean(search.value.trim());
    let count = 0;
    for (const {row, text} of rows) {
      row.hidden = !matches(row, filter.value) || !text.includes(term);
      if (!row.hidden) count++;
    }
    filter.classList.toggle('active', !!filter.value);
    feedback.hidden = !term && !filter.value;
    el('result-count').textContent = count ? count + ' de ' + rows.length +
      (rows.length === 1 ? ' adicional' : ' adicionais') : 'Nenhum resultado';
    el('empty').hidden = count > 0;
    document.querySelector('.columns').hidden = count === 0;
  }

  document.querySelector('.filters').hidden = false;
  search.addEventListener('input', update);
  filter.addEventListener('change', update);
  el('reset').addEventListener('click', () => {
    search.value = filter.value = '';
    update();
    search.focus();
  });
  window.addEventListener('pageshow', update);
  update();
}
