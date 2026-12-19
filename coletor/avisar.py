"""Abre uma issue no GitHub (que chega por e-mail) quando o dólar sobe mais de 2% num dia.

Uso, dentro do GitHub Actions: python -m coletor.avisar [--teste]
"""
import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

LIMITE = 2.0  # em %
ULTIMOS_DIAS = 5  # cobre execuções que falharam ou foram puladas
DADOS = Path(__file__).resolve().parent.parent / "site" / "dados.json"


def _reais(valor: float) -> str:
    return f"R$ {valor:.4f}".replace(".", ",")


def _dia(iso: str) -> str:
    return f"{date.fromisoformat(iso):%d/%m/%Y}"


def alertas(pontos: list) -> list[tuple[str, str]]:
    """Devolve [(título, texto)] para as altas acima do limite nos últimos dias."""
    recentes = pontos[-(ULTIMOS_DIAS + 1):]
    avisos = []
    for (_, antes), (dia, agora) in zip(recentes, recentes[1:]):
        alta = (agora / antes - 1) * 100
        if round(alta, 6) > LIMITE:  # evita que 2% exatos passem por arredondamento
            percentual = f"{alta:.2f}".replace(".", ",")
            avisos.append((
                f"Alerta do dólar: alta em {_dia(dia)}",
                f"O dólar subiu {percentual}% em {_dia(dia)}: de {_reais(antes)} para {_reais(agora)}.",
            ))
    return avisos


def aviso_de_teste(pontos: list, execucao: str) -> tuple[str, str]:
    dia, valor = pontos[-1]
    return (f"TESTE do alerta do dólar (execução {execucao})",
            f"Isto é um teste: não houve alta. Última cotação: {_reais(valor)} em {_dia(dia)}.")


def publicar(avisos: list, dono: str, rodar=subprocess.run) -> None:
    """Cria uma issue por aviso, pulando os que já existem."""
    if not avisos:
        return
    saida = rodar(["gh", "issue", "list", "--state", "all", "--limit", "500", "--json", "title"],
                  check=True, capture_output=True, encoding="utf-8").stdout
    existentes = {issue["title"] for issue in json.loads(saida)}
    for titulo, texto in avisos:
        if titulo not in existentes:
            # A menção ao dono é o que garante a notificação por e-mail.
            rodar(["gh", "issue", "create", "--title", titulo, "--body", f"{texto}\n\n@{dono}"], check=True)


if __name__ == "__main__":
    dolar = json.loads(DADOS.read_text(encoding="utf-8"))["series"]["dolar"]
    if "--teste" in sys.argv:
        avisos = [aviso_de_teste(dolar, os.environ["GITHUB_RUN_NUMBER"])]
    else:
        avisos = alertas(dolar)
    publicar(avisos, os.environ["GITHUB_REPOSITORY_OWNER"])
    print(f"{len(avisos)} aviso(s) verificado(s).")
