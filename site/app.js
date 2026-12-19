"use strict";

const numero = (v, casas) => v.toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });
const sinal = (v, casas) => (v > 0 ? "+" : "") + numero(v, casas);
const dataBR = (iso) => iso.split("-").reverse().join("/");
const mesBR = (iso) => dataBR(iso).slice(3);
const acumulado = (pontos) => (pontos.reduce((total, [, v]) => total * (1 + v / 100), 1) - 1) * 100;

const INDICADORES = [
  {
    chave: "dolar", titulo: "Dólar comercial (venda)", tipo: "linha", data: dataBR,
    valor: (v) => "R$ " + numero(v, 4),
    resumo: (p) => `${sinal((p.at(-1)[1] / p[0][1] - 1) * 100, 2)}% desde ${dataBR(p[0][0])}`,
  },
  {
    chave: "selic", titulo: "Meta Selic", tipo: "degrau", data: dataBR,
    valor: (v) => numero(v, 2) + "% ao ano",
    resumo: (p) => `${sinal(p.at(-1)[1] - p[0][1], 2)} ponto percentual desde ${dataBR(p[0][0])}`,
  },
  {
    chave: "ipca", titulo: "IPCA (inflação do mês)", tipo: "barras", data: mesBR,
    valor: (v) => numero(v, 2) + "%",
    resumo: (p, todos) => `Referente a ${mesBR(p.at(-1)[0])} · acumulado em 12 meses: ${numero(acumulado(todos.slice(-12)), 2)}%`,
  },
];

function recortar(pontos, dias) {
  const limite = new Date(Date.now() - dias * 86400000).toISOString().slice(0, 10);
  const recorte = pontos.filter(([d]) => d >= limite);
  return recorte.length >= 2 ? recorte : pontos.slice(-2);
}

function svg(nome, atributos, pai) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", nome);
  for (const [chave, v] of Object.entries(atributos)) el.setAttribute(chave, v);
  pai?.append(el);
  return el;
}

function desenhar(caixa, indicador, pontos) {
  const largura = caixa.clientWidth, altura = 200;
  const m = { esq: 44, dir: 8, topo: 8, base: 22 };
  const valores = pontos.map((p) => p[1]);
  const barras = indicador.tipo === "barras";
  let min = Math.min(...valores), max = Math.max(...valores);
  if (barras) { min = Math.min(min, 0); max = Math.max(max, 0); }
  const folga = (max - min) * 0.08 || 0.5;
  if (!barras || min < 0) min -= folga;
  max += folga;

  const passo = (largura - m.esq - m.dir) / (barras ? pontos.length : pontos.length - 1);
  const x = (i) => m.esq + passo * (barras ? i + 0.5 : i);
  const y = (v) => m.topo + (max - v) / (max - min) * (altura - m.topo - m.base);
  const raiz = svg("svg", { viewBox: `0 0 ${largura} ${altura}`, role: "img", "aria-label": `Gráfico: ${indicador.titulo}` });

  for (let i = 0; i <= 3; i++) {
    const v = min + (max - min) * i / 3;
    svg("line", { class: "grade", x1: m.esq, x2: largura - m.dir, y1: y(v), y2: y(v) }, raiz);
    svg("text", { x: m.esq - 8, y: y(v) + 4, "text-anchor": "end" }, raiz).textContent = numero(v, 2);
  }
  for (const [i, ancora] of [[0, "start"], [pontos.length - 1, "end"]]) {
    const px = i === 0 ? m.esq : largura - m.dir;
    svg("text", { x: px, y: altura - 4, "text-anchor": ancora }, raiz).textContent = indicador.data(pontos[i][0]);
  }

  if (barras) {
    const w = Math.max(1, Math.min(24, passo - 2));
    pontos.forEach(([, v], i) => {
      const h = Math.abs(y(v) - y(0));
      const r = Math.min(4, w / 2, h);
      const d = v >= 0
        ? `M${x(i) - w / 2},${y(0)}v${r - h}q0,${-r} ${r},${-r}h${w - 2 * r}q${r},0 ${r},${r}v${h - r}z`
        : `M${x(i) - w / 2},${y(0)}v${h - r}q0,${r} ${r},${r}h${w - 2 * r}q${r},0 ${r},${-r}v${r - h}z`;
      svg("path", { class: "barra", d }, raiz);
    });
    svg("line", { class: "eixo", x1: m.esq, x2: largura - m.dir, y1: y(0), y2: y(0) }, raiz);
  } else {
    const d = pontos.map(([, v], i) => {
      if (i === 0) return `M${x(0)},${y(v)}`;
      return indicador.tipo === "degrau" ? `H${x(i)}V${y(v)}` : `L${x(i)},${y(v)}`;
    }).join("");
    svg("path", { class: "linha", d }, raiz);
  }

  const mira = svg("line", { class: "mira", y1: m.topo, y2: altura - m.base, visibility: "hidden" }, raiz);
  const ponto = svg("circle", { class: "ponto", r: 4, visibility: "hidden" }, raiz);
  const dica = document.createElement("div");
  dica.className = "dica";
  dica.hidden = true;

  const mostrar = (evento) => {
    const px = evento.clientX - raiz.getBoundingClientRect().left;
    const bruto = (px - m.esq) / passo - (barras ? 0.5 : 0);
    const i = Math.max(0, Math.min(pontos.length - 1, Math.round(bruto)));
    const [data, v] = pontos[i];
    mira.setAttribute("x1", x(i));
    mira.setAttribute("x2", x(i));
    mira.setAttribute("visibility", barras ? "hidden" : "visible");
    ponto.setAttribute("cx", x(i));
    ponto.setAttribute("cy", y(v));
    ponto.setAttribute("visibility", "visible");
    const forte = document.createElement("strong");
    forte.textContent = indicador.valor(v);
    const quando = document.createElement("span");
    quando.textContent = indicador.data(data);
    dica.replaceChildren(forte, quando);
    dica.hidden = false;
    const esquerda = x(i) + 12 + dica.offsetWidth > largura ? x(i) - 12 - dica.offsetWidth : x(i) + 12;
    dica.style.left = esquerda + "px";
  };
  raiz.addEventListener("pointermove", mostrar);
  raiz.addEventListener("pointerdown", mostrar);
  raiz.addEventListener("pointerleave", () => {
    dica.hidden = true;
    mira.setAttribute("visibility", "hidden");
    ponto.setAttribute("visibility", "hidden");
  });

  caixa.replaceChildren(raiz, dica);
}

function preencherTabela(corpo, indicador, pontos) {
  corpo.replaceChildren(...pontos.toReversed().map(([data, v]) => {
    const linha = document.createElement("tr");
    for (const texto of [indicador.data(data), indicador.valor(v)]) linha.insertCell().textContent = texto;
    return linha;
  }));
}

const reais = (v) => v.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });

function mostrarComparacao(series, dias) {
  const meses = dias <= 30 ? 1 : dias <= 365 ? 12 : 60;
  const r = comparar(series, meses);
  const periodo = document.querySelector("#comparacao .periodo");
  const lista = document.querySelector("#comparacao .comparativo");
  if (!r) {
    periodo.textContent = "Ainda não há histórico suficiente para este período.";
    lista.replaceChildren();
    return;
  }
  periodo.textContent = (meses === 1 ? `Em ${mesBR(r.fim)}` : `De ${mesBR(r.inicio)} a ${mesBR(r.fim)}`) +
    `. Para comprar o mesmo que R$ 1.000 compravam no início, no fim eram precisos ${reais(r.inflacao)}.`;

  const opcoes = [["Dinheiro parado", 1000], ["Em dólar", r.dolar], ["Rendendo a Selic", r.selic]];
  const maior = Math.max(r.inflacao, ...opcoes.map(([, v]) => v));
  lista.replaceChildren(...opcoes.map(([nome, valor]) => {
    const real = (valor / r.inflacao - 1) * 100;
    const item = document.createElement("li");
    item.innerHTML = `<div><span></span><strong></strong></div>
      <div class="trilho"><i class="preenchido"></i><i class="meta" title="Inflação"></i></div><small></small>`;
    item.querySelector("span").textContent = nome;
    item.querySelector("strong").textContent = reais(valor);
    item.querySelector(".preenchido").style.width = `${valor / maior * 100}%`;
    item.querySelector(".meta").style.left = `${r.inflacao / maior * 100}%`;
    item.querySelector("small").textContent = Math.abs(real) < 0.005
      ? "Empatou com a inflação"
      : `${real > 0 ? "▲ Ganhou" : "▼ Perdeu"} ${numero(Math.abs(real), 2)}% em poder de compra`;
    return item;
  }));
}

function mostrarPainel(dados) {
  const area = document.getElementById("cartoes");
  const cartoes = INDICADORES.map((indicador) => {
    const cartao = document.createElement("section");
    cartao.className = "cartao";
    cartao.innerHTML = `<h2></h2><p class="valor"></p><p class="variacao"></p><div class="grafico"></div>
      <details><summary>Ver tabela</summary><div class="tabela"><table>
      <thead><tr><th>Data</th><th>Valor</th></tr></thead><tbody></tbody></table></div></details>`;
    cartao.querySelector("h2").textContent = indicador.titulo;
    area.append(cartao);
    return [indicador, cartao];
  });

  const atualizar = () => {
    const dias = Number(document.querySelector('[aria-pressed="true"]').dataset.dias);
    mostrarComparacao(dados.series, dias);
    for (const [indicador, cartao] of cartoes) {
      const todos = dados.series[indicador.chave];
      const pontos = recortar(todos, dias);
      cartao.querySelector(".valor").textContent = indicador.valor(todos.at(-1)[1]);
      cartao.querySelector(".variacao").textContent = indicador.resumo(pontos, todos);
      desenhar(cartao.querySelector(".grafico"), indicador, pontos);
      preencherTabela(cartao.querySelector("tbody"), indicador, pontos);
    }
  };

  for (const botao of document.querySelectorAll("button[data-dias]")) {
    botao.addEventListener("click", () => {
      document.querySelectorAll("button[data-dias]").forEach((b) => b.setAttribute("aria-pressed", b === botao));
      atualizar();
    });
  }
  window.addEventListener("resize", atualizar);

  const quando = new Date(dados.atualizado_em).toLocaleString("pt-BR", { timeZone: "America/Sao_Paulo" });
  document.getElementById("atualizacao").textContent = `Última coleta: ${quando} (horário de Brasília)`;
  atualizar();
}

fetch("dados.json", { cache: "no-cache" })
  .then((r) => {
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  })
  .then(mostrarPainel)
  .catch(() => {
    document.getElementById("atualizacao").textContent =
      "Não foi possível carregar os dados. Tente recarregar a página em alguns minutos.";
  });
