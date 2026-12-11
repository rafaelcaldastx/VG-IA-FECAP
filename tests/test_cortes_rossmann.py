from datetime import date, timedelta
import unittest

from src.cortes_rossmann import DIA, Janela, diagnosticar_lags, origens_treino, propor_janelas


class CortesRossmannTest(unittest.TestCase):
    def test_ancora_semanal_folga_e_teto_de_cobertura(self):
        externa = date(2024, 8, 2)
        datas = {externa - n * DIA for n in range(1, 280)}
        # A lacuna no trecho recente obriga o diagnóstico a recuar semanas inteiras.
        faltas = {externa - n * DIA for n in range(4, 30)}
        janelas = propor_janelas(
            {1: datas - faltas, 2: datas}, {1, 2}, externa,
            externa - 200 * DIA, ("validacao", "teste", "oot"),
        )
        self.assertEqual(janelas[-1].origem, externa - 77 * DIA)
        self.assertTrue(all(j.origem.weekday() == externa.weekday() for j in janelas))
        self.assertEqual([j.presentes for j in janelas], [96, 96, 95])
        self.assertTrue(all(j.esperadas == 96 for j in janelas))
        for anterior, proxima in zip(janelas, janelas[1:]):
            self.assertGreaterEqual((proxima.origem - anterior.fim).days, 4)

    def test_sem_calendario_viavel_falha_sem_encurtar_horizonte(self):
        origem = date(2024, 3, 1)
        with self.assertRaisesRegex(ValueError, "Sem janela"):
            propor_janelas({1: set()}, {1}, origem, origem - timedelta(days=200), ("teste",))

    def test_lags_contam_fronteira_e_falta_de_chave_separadamente(self):
        origem = date(2024, 2, 29)
        historico = {origem - n * DIA for n in range(49)} - {origem - DIA}
        janela = Janela("teste", origem, 48, 48)
        r = diagnosticar_lags({1: historico}, {1}, janela, atraso=1, recuo=1)
        self.assertEqual(r[49], {"disponiveis_na_hipotese": 47, "sem_chave": 0, "bloqueadas_por_tempo": 1})
        self.assertEqual(r[42]["bloqueadas_por_tempo"], 8)

    def test_treino_so_com_horizontes_inteiros_e_folga(self):
        origem = date(2024, 5, 10)
        primeira = origem - 110 * DIA
        treino = origens_treino(primeira, origem, atraso=2)
        self.assertEqual(treino[-1], origem - 56 * DIA)
        self.assertEqual(origens_treino(primeira, origem, atraso=0)[-1], origem - 56 * DIA)
        self.assertTrue(all(d.weekday() == origem.weekday() for d in treino))


if __name__ == "__main__":
    unittest.main()
