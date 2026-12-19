# Painel de indicadores — plano

**Goal:** coletar dólar, Selic e IPCA do Banco Central todo dia e mostrar num painel público.
**Architecture:** script Python grava em SQLite e exporta `site/dados.json`; página estática lê o JSON; GitHub Actions agenda e publica.
**Tech Stack:** Python 3.13 (só biblioteca padrão, `unittest`), HTML/CSS/JS sem dependências.
**Spec:** docs/superpowers/specs/2026-12-19-painel-indicadores-design.md
Execução: nesta sessão.

## Review Focus
- 404 "Value(s) not found" (intervalo sem dados) é lista vazia, não erro.
- Série 432 traz datas futuras: nada depois de hoje é gravado.
- Falha em uma série não altera banco nem JSON.
- Rodar duas vezes não duplica; valor revisado é atualizado.
- Painel com JSON ausente mostra mensagem de erro.

## Tarefas
1. `coletor/bcb.py`: `buscar(serie:int, inicio:date, fim:date, abrir=urlopen) -> list[tuple[str,float]]`. Testes: conversão de data/valor, 404 vazio, erro 500 e resposta não-JSON sobem exceção, datas futuras descartadas.
2. `coletor/atualizar.py`: `atualizar(banco:Path, saida:Path, hoje:date, buscar=bcb.buscar)`. Testes: carga de 5 anos, incremental a partir da última data, sem duplicar, falha não grava nada.
3. `site/index.html`, `app.js`, `estilo.css`: três cartões, filtro 30d/1a/5a, data de atualização.
4. `.github/workflows/atualizar.yml`, `README.md`, `.gitignore`.
