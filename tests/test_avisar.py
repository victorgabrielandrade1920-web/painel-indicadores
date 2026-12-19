import json
import unittest
from types import SimpleNamespace

from coletor import avisar


def pontos(*valores):
    return [[f"2026-12-{dia:02d}", v] for dia, v in enumerate(valores, start=1)]


class GitHubFalso:
    def __init__(self, titulos=()):
        self.titulos = list(titulos)
        self.criados = []

    def __call__(self, comando, **opcoes):
        if comando[2] == "list":
            return SimpleNamespace(stdout=json.dumps([{"title": t} for t in self.titulos]))
        self.criados.append((comando[comando.index("--title") + 1], comando[comando.index("--body") + 1]))
        return SimpleNamespace(stdout="")


class TesteAlertas(unittest.TestCase):
    def test_alta_acima_de_dois_por_cento_gera_alerta(self):
        [(titulo, texto)] = avisar.alertas(pontos(5.0, 5.15))
        self.assertEqual(titulo, "Alerta do dólar: alta em 02/12/2026")
        self.assertIn("3,00%", texto)
        self.assertIn("R$ 5,1500", texto)

    def test_dois_por_cento_exatos_queda_ou_alta_pequena_nao_avisam(self):
        for valores in [(5.0, 5.1), (5.0, 4.5), (5.0, 5.05), (5.0,), ()]:
            self.assertEqual(avisar.alertas(pontos(*valores)), [], valores)

    def test_olha_so_os_ultimos_cinco_dias(self):
        self.assertEqual(avisar.alertas(pontos(5, 6, 6, 6, 6, 6, 6)), [])
        self.assertEqual(len(avisar.alertas(pontos(5, 5, 6, 6, 6, 6, 6))), 1)


class TestePublicar(unittest.TestCase):
    def test_cria_o_aviso_mencionando_o_dono(self):
        github = GitHubFalso()
        avisar.publicar([("Titulo", "Texto")], "fulano", github)
        self.assertEqual(github.criados, [("Titulo", "Texto\n\n@fulano")])

    def test_nao_repete_aviso_ja_criado(self):
        github = GitHubFalso(["Titulo"])
        avisar.publicar([("Titulo", "Texto")], "fulano", github)
        self.assertEqual(github.criados, [])

    def test_aviso_de_teste_usa_a_ultima_cotacao_e_se_identifica(self):
        titulo, texto = avisar.aviso_de_teste(pontos(5.0, 5.2), "7")
        self.assertEqual(titulo, "TESTE do alerta do dólar (execução 7)")
        self.assertIn("R$ 5,2000", texto)
        self.assertIn("não houve", texto)


if __name__ == "__main__":
    unittest.main()
