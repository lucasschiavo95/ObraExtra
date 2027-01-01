const el = id => document.getElementById(id);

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
el('id_labor').addEventListener('input', update);
el('id_materials').addEventListener('input', update);
update();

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
