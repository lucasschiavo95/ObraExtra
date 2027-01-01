(() => {
  const byId = id => document.getElementById(id);
  const money = cents => (cents / 100).toLocaleString('pt-BR', {style:'currency', currency:'BRL'});
  function read(id) {
    const input = byId(id).value.trim();
    if (!/^\d{1,8}([.,]\d{1,2})?$/.test(input)) return NaN;
    return Math.round(Number(input.replace(',', '.')) * 100);
  }
  let total = 0;
  let paid = 0;

  function show(panel, status) {
    const panels = ['quote','client-view','receive','finished'];
    panels.forEach(id => byId(id).hidden = id !== panel);
    const approved = ['receive','finished'].includes(panel) ? total : 0;
    byId('step').textContent = '0' + Math.min(panels.indexOf(panel) + 1, 3) + ' / 03';
    byId('demo-state').textContent = status;
    byId('approved').textContent = money(approved);
    byId('paid').textContent = money(paid);
    byId('bar').max = approved || 1;
    byId('bar').value = paid;
    byId('outstanding').textContent = money(approved - paid);
    byId('demo-error').textContent = '';
  }
  byId('quote').onsubmit = event => {
    event.preventDefault();
    const labor = read('work');
    const materials = read('supplies');
    total = labor + materials;
    if (!total) {
      byId('demo-error').textContent = 'Informe valores como 200,50 e total maior que zero.';
      return;
    }
    byId('service-name').textContent = byId('service').value;
    byId('labor-cost').textContent = money(labor);
    byId('materials-cost').textContent = money(materials);
    byId('quote-total').textContent = money(total);
    show('client-view','Aguardando aprovação');
  };
  byId('review').onclick = () => show('quote', 'Revisão solicitada');
  byId('approve').onclick = () => {
    byId('amount').value = (Math.ceil(total / 2) / 100).toFixed(2).replace('.', ',');
    show('receive','Proposta aprovada');
  };
  byId('receive').onsubmit = event => {
    event.preventDefault();
    const amount = read('amount');
    if (!amount || amount > total - paid) {
      byId('demo-error').textContent = 'Informe um valor entre R$ 0,01 e ' + money(total - paid) + '.';
      return;
    }
    paid += amount;
    byId('amount').value = ((total - paid) / 100).toFixed(2).replace('.', ',');
    if (paid === total) show('finished', 'Pagamento concluído');
    else show('receive', 'Recebimento parcial');
  };
  byId('restart').onclick = () => {
    paid = total = 0;
    byId('quote').reset();
    show('quote', 'Em elaboração');
  };
  byId('restart').click();
})();
