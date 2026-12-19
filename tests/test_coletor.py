import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import date
from http.client import IncompleteRead, RemoteDisconnected
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError

from coletor import atualizar, bcb

HOJE = date(2026, 12, 19)


def resposta(corpo):
    return lambda pedido, timeout: io.BytesIO(corpo.encode())


def erro_http(codigo, corpo):
    def abrir(pedido, timeout):
        raise HTTPError("url", codigo, "erro", {}, io.BytesIO(corpo.encode()))
    return abrir


class TesteBuscar(unittest.TestCase):
    def test_converte_datas_e_valores(self):
        abrir = resposta('[{"data":"18/12/2026","valor":"5.6807"}]')
        self.assertEqual(bcb.buscar(1, HOJE, HOJE, abrir), [("2026-12-18", 5.6807)])

    def test_intervalo_sem_dados_vira_lista_vazia(self):
        abrir = erro_http(404, '{"erro":{"detail":"SGSNegocioException: Value(s) not found"}}')
        self.assertEqual(bcb.buscar(1, HOJE, HOJE, abrir), [])

    def test_outro_404_e_erro(self):
        with self.assertRaises(HTTPError):
            bcb.buscar(1, HOJE, HOJE, erro_http(404, "pagina nao encontrada"))

    def test_erro_do_servidor_sobe(self):
        with self.assertRaises(HTTPError):
            bcb.buscar(1, HOJE, HOJE, erro_http(500, "falhou"))

    def test_resposta_que_nao_e_json_sobe(self):
        with self.assertRaises(ValueError):
            bcb.buscar(1, HOJE, HOJE, resposta("<html>manutencao</html>"))

    def test_descarta_datas_futuras(self):
        abrir = resposta('[{"data":"19/12/2026","valor":"13.75"},{"data":"20/12/2026","valor":"13.75"}]')
        self.assertEqual(bcb.buscar(432, HOJE, HOJE, abrir), [("2026-12-19", 13.75)])


class TesteTentativas(unittest.TestCase):
    def test_repete_quando_a_conexao_cai(self):
        for falha in (RemoteDisconnected("caiu"), ConnectionResetError(), IncompleteRead(b"")):
            with mock.patch("time.sleep"), mock.patch.object(bcb, "buscar", side_effect=[falha, []]):
                self.assertEqual(bcb.buscar_com_tentativas(1, HOJE, HOJE), [])

    def test_desiste_depois_de_quatro_tentativas(self):
        with mock.patch("time.sleep"), mock.patch.object(bcb, "buscar", side_effect=OSError) as buscar:
            with self.assertRaises(OSError):
                bcb.buscar_com_tentativas(1, HOJE, HOJE)
        self.assertEqual(buscar.call_count, 4)


class TesteAtualizar(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.banco = Path(pasta.name) / "dados" / "i.db"
        self.saida = Path(pasta.name) / "site" / "dados.json"
        self.pedidos = []

    def fonte(self, valor=5.0, dia="2026-12-18"):
        def buscar(serie, inicio, fim):
            self.pedidos.append((serie, inicio, fim))
            return [(dia, valor)]
        return buscar

    def linhas(self):
        with closing(sqlite3.connect(self.banco)) as con:
            return con.execute("SELECT serie, data, valor FROM medicoes ORDER BY serie, data").fetchall()

    def test_primeira_execucao_pede_seis_anos(self):
        atualizar.atualizar(self.banco, self.saida, HOJE, self.fonte())
        self.assertEqual({p[1] for p in self.pedidos}, {date(2020, 12, 19)})
        self.assertEqual([p[0] for p in self.pedidos], [1, 432, 433, 11])
        dados = json.loads(self.saida.read_text(encoding="utf-8"))
        self.assertEqual(dados["series"]["dolar"], [["2026-12-18", 5.0]])
        self.assertIn("atualizado_em", dados)

    def test_segunda_execucao_continua_da_ultima_data_sem_duplicar(self):
        atualizar.atualizar(self.banco, self.saida, HOJE, self.fonte(5.0))
        self.pedidos.clear()
        atualizar.atualizar(self.banco, self.saida, HOJE, self.fonte(5.5))
        self.assertEqual({p[1] for p in self.pedidos}, {date(2026, 12, 18)})
        self.assertEqual(self.linhas(), [(s, "2026-12-18", 5.5) for s in ("dolar", "ipca", "selic", "selic_dia")])

    def test_falha_em_uma_serie_nao_altera_nada(self):
        atualizar.atualizar(self.banco, self.saida, HOJE, self.fonte(5.0))
        antes = (self.linhas(), self.saida.read_bytes())

        def falha(serie, inicio, fim):
            if serie == 433:
                raise OSError("fora do ar")
            return [("2026-12-19", 9.9)]

        with self.assertRaises(OSError):
            atualizar.atualizar(self.banco, self.saida, HOJE, falha)
        self.assertEqual((self.linhas(), self.saida.read_bytes()), antes)

    def test_carga_inicial_vazia_e_erro(self):
        with self.assertRaises(RuntimeError):
            atualizar.atualizar(self.banco, self.saida, HOJE, lambda s, i, f: [])
        self.assertFalse(self.saida.exists())


if __name__ == "__main__":
    unittest.main()
