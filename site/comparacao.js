"use strict";

// Quanto R$ 1.000 viraram nos últimos `meses` com IPCA publicado.
// Os três cálculos usam exatamente os mesmos meses.
function comparar(series, meses) {
  const { ipca = [], dolar = [], selic_dia: selic = [] } = series;
  if (ipca.length < meses || !selic.length) return null;

  const janela = ipca.slice(-meses);
  const inicio = janela[0][0];
  const fim = janela.at(-1)[0];
  const ultimoMes = fim.slice(0, 7);
  const noPeriodo = ([data]) => data >= inicio && data.slice(0, 7) <= ultimoMes;

  const compra = dolar.findLast(([data]) => data < inicio);
  const venda = dolar.findLast(([data]) => data.slice(0, 7) <= ultimoMes);
  // Sem um ponto antes do início não dá para saber se o período está completo.
  if (!compra || !venda || selic[0][0] >= inicio) return null;

  const render = (pontos) => pontos.reduce((total, [, taxa]) => total * (1 + taxa / 100), 1000);
  return {
    inicio,
    fim,
    inflacao: render(janela),
    dolar: 1000 * venda[1] / compra[1],
    selic: render(selic.filter(noPeriodo)),
  };
}

if (typeof module !== "undefined") module.exports = { comparar };
