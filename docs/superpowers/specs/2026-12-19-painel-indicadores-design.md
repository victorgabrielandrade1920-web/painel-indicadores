# Painel de indicadores — design

## Intenção
Projeto de portfólio: mostrar ao recrutador consumo de API externa, execução agendada e visualização de dados.

## Objetivos
- Coletar dólar (SGS 1), meta Selic (SGS 432) e IPCA mensal (SGS 433) da API do Banco Central.
- Primeira execução carrega 5 anos; as seguintes só o que falta, sem duplicar.
- Gravar em SQLite dentro do repositório.
- Painel estático: três cartões (valor atual, variação, gráfico), filtro 30 dias / 1 ano / 5 anos, data da última atualização.
- GitHub Actions diário; GitHub Pages; testes automatizados; README.

- Comparação "quanto viraram R$ 1.000?" (parado, dólar, Selic efetiva SGS 11) contra o IPCA, na mesma janela de meses; histórico de 6 anos.
- Alerta: alta do dólar acima de 2% num dia abre uma issue (chega por e-mail), sem repetir; botão de teste.

## Fora do escopo
Cesta básica (sem API oficial conhecida), servidor próprio, login.

## Restrições
- Falha da API marca a execução como erro e preserva os dados publicados.
- Sem dados inventados no painel.

## Abordagens
1. **SQLite + página estática + GitHub Actions (escolhida):** sem servidor, sem contas extras.
2. PostgreSQL na nuvem + Streamlit: mais tecnologias, mas contas extras e plano gratuito que hiberna.

## A critério de quem constrói
Organização do código, visual, biblioteca de gráficos.
