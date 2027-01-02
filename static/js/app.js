const el = id => document.getElementById(id);
el('print')?.addEventListener('click', () => window.print());
function copyField(id, field) {
  el(id)?.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(el(field).value);
      el(id + '-feedback').textContent = field === 'pix' ? 'Código Pix copiado.' : 'Link copiado.';
    } catch {
      el(field).select();
      el(id + '-feedback').textContent = 'Copie o texto selecionado.';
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

// O botão é opcional. Sem JavaScript, as senhas continuam ocultas.
document.querySelectorAll('[data-password-toggle]').forEach(form => {
  const fields = Array.from(form.querySelectorAll('input[type=password]'));
  if (!fields.length) return;
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'show-password plain';
  button.setAttribute('aria-controls', fields.map(field => field.id).join(' '));
  const update = visible => {
    fields.forEach(field => field.type = visible ? 'text' : 'password');
    button.textContent = visible ? 'Ocultar senha' : 'Mostrar senha';
  };
  update(false);
  button.addEventListener('click', () => update(fields[0].type === 'password'));
  fields.at(-1).after(button);
});

// Mostra o nome escolhido também em navegadores com controles nativos em outro idioma.
document.querySelectorAll('input[type=file]').forEach(input => {
  const wrapper = document.createElement('div');
  wrapper.className = 'upload';
  const text = document.createElement('span');
  text.setAttribute('aria-live', 'polite');
  text.id = input.id + '-selection';
  input.setAttribute('aria-describedby', [input.getAttribute('aria-describedby'), text.id].filter(Boolean).join(' '));
  const update = () => {
    text.textContent = input.files.length ? Array.from(input.files, file => file.name).join(', ')
      : input.multiple ? 'Selecionar fotos' : 'Selecionar logotipo';
  };
  input.after(wrapper);
  wrapper.append(input, text);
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
