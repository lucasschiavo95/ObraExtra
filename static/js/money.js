// A soma é feita em centavos. O servidor valida os valores ao salvar.
const brl = (() => {
  const formatter = new Intl.NumberFormat('pt-BR', {style: 'currency', currency: 'BRL'});

  function cents(value) {
    let text = value.trim().replace(/^R\$\s*/, '');
    if (/^\d{1,3}(\.\d{3})+,\d{1,2}$/.test(text)) text = text.replaceAll('.', '');
    const match = text.match(/^(\d{1,10})(?:[.,](\d{1,2}))?$/);
    if (!match) return NaN;
    return Number(match[1]) * 100 + Number((match[2] || '').padEnd(2, '0'));
  }

  return {cents, format: value => formatter.format(value / 100)};
})();
