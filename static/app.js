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

const models = {
  Pintura: ['Pintura de parede', 'Preparar a superfície e aplicar duas demãos de tinta.', 'Lixamento leve e proteção do piso', 'Tratamento de infiltrações'],
  Elétrica: ['Novo ponto de tomada', 'Instalar tomada adicional e testar o funcionamento.', 'Cabeamento, tomada e espelho', 'Mudanças no quadro de distribuição'],
  Hidráulica: ['Novo ponto de água', 'Estender a tubulação de água fria e testar a vedação.', 'Conexões e fechamento do rasgo', 'Metais e acabamento final'],
  Alvenaria: ['Divisória de alvenaria', 'Executar parede de vedação no local combinado.', 'Assentamento e reboco', 'Pintura e instalações elétricas'],
  Revestimentos: ['Instalação de revestimento', 'Assentar e rejuntar placas na área definida.', 'Cortes e limpeza final', 'Retirada do piso antigo e nivelamento']
};
el('model')?.addEventListener('change', event => {
  const choice = models[event.target.value];
  if (!choice) return;
  const fields = ['title', 'description', 'included', 'excluded'].map(name => el('id_' + name));
  if (fields.some(input => input.value) && !confirm('Substituir serviço, descrição e itens pelo modelo?')) {
    event.target.value = '';
    return;
  }
  fields.forEach((input, i) => input.value = choice[i]);
  el('scope').open = true;
  el('id_title').focus();
});

// Sem JavaScript os destinos continuam acessíveis no cabeçalho.
const menu = el('menu');
if (menu) {
  const nav = menu.closest('nav');
  const expanded = () => menu.getAttribute('aria-expanded') === 'true';
  const closeMenu = () => menu.setAttribute('aria-expanded', 'false');
  menu.hidden = false;
  menu.addEventListener('click', () => menu.setAttribute('aria-expanded', String(!expanded())));
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && expanded()) {
      closeMenu();
      menu.focus();
    }
  });
  document.addEventListener('click', event => {
    if (!nav.contains(event.target) || event.target.closest('a')) closeMenu();
  });
  nav.addEventListener('focusout', event => {
    if (event.relatedTarget && !nav.contains(event.relatedTarget)) closeMenu();
  });
  matchMedia('(max-width: 760px)').addEventListener('change', closeMenu);
}

// Mostra o nome escolhido também em navegadores com controles nativos em outro idioma.
document.querySelectorAll('input[type=file]').forEach(input => {
  const label = document.createElement('label');
  label.className = 'upload';
  label.htmlFor = input.id;
  const text = document.createElement('span');
  text.setAttribute('aria-live', 'polite');
  const update = () => {
    text.textContent = input.files.length ? Array.from(input.files, file => file.name).join(', ')
      : input.multiple ? 'Selecionar fotos' : 'Selecionar logotipo';
  };
  input.after(label);
  label.append(input, text);
  input.addEventListener('change', update);
  update();
});

// Leva o teclado e a leitura ao primeiro erro depois do envio, mesmo em uma seção recolhida.
const firstError = document.querySelector('form .errorlist');
if (firstError) {
  const group = firstError.closest('details');
  if (group) group.open = true;
  firstError.tabIndex = -1;
  firstError.focus();
}
