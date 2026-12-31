const el = id => document.getElementById(id);
el('jobs')?.addEventListener('change', e => location.assign(e.target.value));
el('choose')?.addEventListener('click', () => document.querySelector('dialog').showModal());
el('print')?.addEventListener('click', () => window.print());
function copyField(id, field) {
  el(id)?.addEventListener('click', async e => {
    const button = e.target;
    try {
      await navigator.clipboard.writeText(el(field).value);
      button.textContent = 'Copiado!';
    } catch {
      el(field).select();
      button.textContent = 'Copie o texto selecionado';
    }
  });
}
copyField('copy', 'url');
copyField('copy-pix', 'pix');
document.addEventListener('submit', e => {
  const prompt = e.submitter?.dataset.confirm;
  if (prompt && !confirm(prompt)) e.preventDefault();
});
function filter() {
  const clean = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  const state = el('filter').value;
  document.querySelectorAll('.item').forEach(row => {
    row.hidden = Boolean((state && state !== row.dataset.state) ||
      !clean(row.textContent).includes(clean(el('search').value.trim())));
  });
  el('empty').hidden = !!document.querySelector('.item:not([hidden])');
}
el('search')?.addEventListener('input', filter);
el('filter')?.addEventListener('change', filter);
if (el('sum')) {
  function update() {
    const value = id => {
      let text = el(id).value.trim().replace(/^R\$\s*/, '');
      if (/^\d{1,3}(\.\d{3})+,\d{1,2}$/.test(text)) text = text.replaceAll('.', '');
      if (!text) return 0;
      return /^\d+([.,]\d{1,2})?$/.test(text) ? Number(text.replace(',', '.')) : NaN;
    };
    const total = value('id_labor') + value('id_materials');
    el('sum').textContent = Number.isFinite(total) ? 'Total ' +
      total.toLocaleString('pt-BR',{style:'currency',currency:'BRL'}) : 'Confira os valores';
  }
  document.addEventListener('input',update);
  update();
}
el('reset')?.addEventListener('click', () => {
  el('search').value = '';
  el('filter').value = '';
  filter();
  el('search').focus();
});
