const test = require("node:test");
const assert = require("node:assert/strict");
const { comparar } = require("../site/comparacao.js");

const series = {
  ipca: [["2026-09-01", 9], ["2026-10-01", 1], ["2026-11-01", 2]],
  dolar: [["2026-09-30", 5], ["2026-10-30", 5.2], ["2026-11-30", 5.5], ["2026-12-01", 9]],
  selic_dia: [["2026-09-30", 50], ["2026-10-01", 1], ["2026-11-30", 1], ["2026-12-01", 50]],
};
const perto = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} != ${b}`);

test("usa os mesmos meses para inflação, dólar e Selic", () => {
  const r = comparar(series, 2);
  assert.equal(r.inicio, "2026-10-01");
  assert.equal(r.fim, "2026-11-01");
  perto(r.inflacao, 1000 * 1.01 * 1.02);
  perto(r.dolar, 1100); // de 5,00 (último antes de outubro) a 5,50 (último de novembro)
  perto(r.selic, 1000 * 1.01 * 1.01);
});

test("sem dados anteriores ao período não inventa resultado", () => {
  assert.equal(comparar(series, 3), null);
  assert.equal(comparar({ ...series, selic_dia: [] }, 1), null);
  assert.equal(comparar({ ...series, ipca: [] }, 1), null);
  assert.equal(comparar({ ipca: series.ipca, dolar: series.dolar }, 1), null);
});
