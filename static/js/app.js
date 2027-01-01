const el = id => document.getElementById(id);
el('print')?.addEventListener('click', () => window.print());
function copyField(id, field) {
  el(id)?.addEventListener('click', async e => {
    const button = e.currentTarget;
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
