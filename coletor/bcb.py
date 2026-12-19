"""Cliente da API de séries temporais (SGS) do Banco Central."""
import json
import time
from datetime import date, datetime
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import Request, urlopen

URL = ("https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados"
       "?formato=json&dataInicial={inicio:%d/%m/%Y}&dataFinal={fim:%d/%m/%Y}")


def buscar(serie: int, inicio: date, fim: date, abrir=urlopen) -> list[tuple[str, float]]:
    """Devolve [(data ISO, valor)] da série no intervalo, sem datas depois de `fim`."""
    pedido = Request(URL.format(serie=serie, inicio=inicio, fim=fim),
                     headers={"Accept": "application/json", "User-Agent": "painel-indicadores"})
    try:
        with abrir(pedido, timeout=30) as resposta:
            linhas = json.load(resposta)
    except HTTPError as erro:
        # A API responde 404 quando o intervalo não tem dados (ex.: fim de semana).
        if erro.code == 404 and b"Value(s) not found" in erro.read():
            return []
        raise

    pontos = []
    for linha in linhas:
        dia = datetime.strptime(linha["data"], "%d/%m/%Y").date()
        if dia <= fim:  # a série da meta Selic traz datas futuras
            pontos.append((dia.isoformat(), float(linha["valor"])))
    return pontos


def buscar_com_tentativas(serie: int, inicio: date, fim: date, tentativas: int = 4):
    """Repete a busca em falhas passageiras de rede ou do servidor."""
    for tentativa in range(1, tentativas + 1):
        try:
            return buscar(serie, inicio, fim)
        except (OSError, HTTPException, ValueError):  # OSError inclui URLError e timeout
            if tentativa == tentativas:
                raise
            time.sleep(10 * tentativa)
