const el = id => document.getElementById(id);

function preview(name) {
  const value = el('id_' + name).value.trim();
  const amount = value ? brl.cents(value) : 0;
  el(name + '-preview').textContent = Number.isFinite(amount) ? brl.format(amount) : 'Confira o valor';
  return amount;
}

function update() {
  const total = preview('labor') + preview('materials');
  el('sum').querySelector('b').textContent = Number.isFinite(total) ? brl.format(total) : 'Confira os valores';
}
el('id_labor').addEventListener('input', update);
el('id_materials').addEventListener('input', update);
update();
document.querySelector('.estimate').hidden = false;

const models = {
  Pintura: ['Pintura de parede', 'Preparar a superfície e aplicar duas demãos de tinta.', 'Lixamento leve e proteção do piso', 'Tratamento de infiltrações'],
  Elétrica: ['Novo ponto de tomada', 'Instalar tomada adicional e testar o funcionamento.', 'Cabeamento, tomada e espelho', 'Mudanças no quadro de distribuição'],
  Hidráulica: ['Novo ponto de água', 'Estender a tubulação de água fria e testar a vedação.', 'Conexões e fechamento do rasgo', 'Metais e acabamento final'],
  Alvenaria: ['Divisória de alvenaria', 'Executar parede de vedação no local combinado.', 'Assentamento e reboco', 'Pintura e instalações elétricas'],
  Revestimentos: ['Instalação de revestimento', 'Assentar e rejuntar placas na área definida.', 'Cortes e limpeza final', 'Retirada do piso antigo e nivelamento']
};
const model = el('model');
model.addEventListener('change', event => {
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
model.disabled = false;
