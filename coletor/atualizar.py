"""Coleta as séries, grava no SQLite e exporta o JSON usado pelo painel.

Uso: python -m coletor.atualizar
"""
import json
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from coletor import bcb

SERIES = {"dolar": 1, "selic": 432, "ipca": 433, "selic_dia": 11}
ANOS_DE_HISTORICO = 6  # a comparação de 5 anos precisa de um ponto anterior
RAIZ = Path(__file__).resolve().parent.parent
BRASILIA = timezone(timedelta(hours=-3))


def atualizar(banco: Path, saida: Path, hoje: date, buscar=bcb.buscar_com_tentativas) -> int:
    """Atualiza banco e JSON; devolve quantos pontos foram recebidos.

    Tudo ou nada: se qualquer série falhar, nada é alterado.
    """
    banco.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(banco)) as con:
        con.execute("CREATE TABLE IF NOT EXISTS medicoes ("
                    "serie TEXT, data TEXT, valor REAL, PRIMARY KEY (serie, data))")
        novos = []
        for nome, codigo in SERIES.items():
            ultima = con.execute("SELECT MAX(data) FROM medicoes WHERE serie = ?", (nome,)).fetchone()[0]
            # Rebusca a última data gravada para pegar revisões.
            inicio = date.fromisoformat(ultima) if ultima else _anos_atras(hoje, ANOS_DE_HISTORICO)
            pontos = buscar(codigo, inicio, hoje)
            if not ultima and not pontos:
                raise RuntimeError(f"A série {nome} veio vazia na carga inicial.")
            novos += [(nome, dia, valor) for dia, valor in pontos]

        with con:  # uma única transação
            con.executemany("INSERT INTO medicoes VALUES (?, ?, ?) "
                            "ON CONFLICT (serie, data) DO UPDATE SET valor = excluded.valor", novos)
        _exportar(con, saida)
    return len(novos)


def _anos_atras(dia: date, anos: int) -> date:
    try:
        return dia.replace(year=dia.year - anos)
    except ValueError:  # 29 de fevereiro
        return dia.replace(year=dia.year - anos, day=28)


def _exportar(con: sqlite3.Connection, saida: Path) -> None:
    dados = {
        "atualizado_em": datetime.now(BRASILIA).isoformat(timespec="seconds"),
        "series": {
            nome: con.execute("SELECT data, valor FROM medicoes WHERE serie = ? ORDER BY data", (nome,)).fetchall()
            for nome in SERIES
        },
    }
    saida.parent.mkdir(parents=True, exist_ok=True)
    temporario = saida.with_suffix(".tmp")
    temporario.write_text(json.dumps(dados, separators=(",", ":")), encoding="utf-8")
    temporario.replace(saida)


if __name__ == "__main__":
    total = atualizar(RAIZ / "dados" / "indicadores.db", RAIZ / "site" / "dados.json",
                      datetime.now(BRASILIA).date())
    print(f"{total} pontos recebidos do Banco Central.")
