# Painel de indicadores do Brasil

Coleta todo dia o dólar, a meta Selic e o IPCA na API do Banco Central, guarda o histórico em SQLite e publica um painel com gráficos. O painel também responde: **quanto viraram R$ 1.000** parados, em dólar ou rendendo a Selic, comparados com a inflação?

**Painel no ar:** https://victorgabrielandrade1920-web.github.io/painel-indicadores/

## Como funciona

Um programa em Python (o "robô") roda sozinho no GitHub todo dia, mesmo com o meu computador desligado. A cada vez, ele:

1. Pergunta ao Banco Central quanto estão o dólar, a Selic e a inflação.
2. Anota no banco de dados o que há de novo.
3. Atualiza o painel.
4. Avisa se o dólar tiver subido mais de 2% num dia.

É como alguém que entra no site do Banco Central todo dia, copia os números numa planilha e refaz os gráficos, só que sem ninguém precisar fazer isso.

## Arquitetura

```
API SGS (Banco Central)
        │  coletor/bcb.py        busca e valida
        ▼
coletor/atualizar.py  ──►  dados/indicadores.db   (histórico)
        │
        ▼
site/dados.json  ──►  site/ (HTML, CSS e JavaScript puro)  ──►  GitHub Pages
```

O GitHub Actions ([.github/workflows/atualizar.yml](.github/workflows/atualizar.yml)) roda tudo diariamente às 19h de Brasília.

## Alerta do dólar

Se o dólar subir mais de 2% de um dia útil para o outro, o robô abre uma issue neste repositório e o GitHub avisa o dono por e-mail. O aviso sai junto com a coleta diária e não se repete.

Para testar: **Actions → Atualizar painel → Run workflow**, marque *Enviar um aviso de teste do dólar*. O e-mail depende das notificações por e-mail estarem ligadas em **Settings → Notifications** da sua conta.

## Decisões

- **Comparação justa:** os três cenários usam os mesmos meses, limitados ao último IPCA publicado. A Selic usa a taxa diária efetiva (série 11). Valores brutos, sem impostos nem taxas de câmbio.
- **Sem dependências externas:** só a biblioteca padrão do Python e gráficos em SVG escritos à mão.
- **Coleta incremental:** a primeira execução traz 6 anos; as seguintes partem da última data gravada, sem duplicar e aceitando revisões.
- **Tudo ou nada:** se uma série falhar, nada é gravado, a execução fica vermelha e o painel continua com os dados anteriores.
- **SQLite no repositório:** dispensa servidor de banco. Serve bem para este volume (poucos milhares de linhas).
- **Detalhes da API:** um intervalo sem dados responde 404, e a série da Selic traz datas futuras. O coletor trata os dois casos.

## Rodar no seu computador

Requer Python 3.13 (e Node.js, só para o teste da comparação).

```powershell
python -m unittest
```

```powershell
node --test tests/comparacao.test.js
```

```powershell
python -m coletor.atualizar
```

```powershell
python -m http.server 8000 --directory site
```

Depois abra <http://localhost:8000>.

## Publicar

1. Crie um repositório **público** no GitHub e envie este projeto para o branch `main`.
2. Em **Settings → Pages → Source**, escolha **GitHub Actions**.
3. Na aba **Actions**, abra *Atualizar painel* e clique em **Run workflow**.

O GitHub pode desativar agendamentos de repositórios sem atividade por 60 dias. Se acontecer, reative na aba **Actions**.
