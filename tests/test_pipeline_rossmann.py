"""Microcasos fictícios de ajuste, inferência e recarga da transformação."""

import json
import unittest
from dataclasses import FrozenInstanceError, replace
from datetime import date, timedelta

from src.pipeline_rossmann import PipelineRossmann, ajustar_pipeline
from src.regras_temporais import Entrada

ORIGEM = date(2024, 2, 28)


def entrada(loja=1, lag42=None, lag49=None, horizonte=1):
    alvo = ORIGEM + timedelta(days=horizonte)
    return Entrada(loja, ORIGEM, alvo, horizonte, alvo.isoweekday(), alvo.month, lag42, lag49)


class TestPipelineRossmann(unittest.TestCase):
    def test_ordem_esparsa_e_esquema_sem_chaves_de_auditoria(self):
        estado = ajustar_pipeline([entrada(4, 12, 24), entrada(2, 8, 12)])
        (linha,) = estado.transformar([entrada(2, 9, 15)])
        self.assertEqual(
            estado.colunas,
            (
                "horizonte", "dia_semana", "mes", "venda_lag_42", "venda_lag_42_ausente",
                "venda_lag_49", "venda_lag_49_ausente", "loja_2", "loja_4", "loja_desconhecida",
            ),
        )
        self.assertEqual(tuple(linha), tuple(nome for nome in estado.colunas if nome in linha))
        self.assertEqual(tuple(linha.get(nome, 0) for nome in estado.colunas), (1, 4, 2, 9, 0, 15, 0, 1, 0, 0))
        self.assertTrue({"origem", "data_alvo", "loja", "Sales"}.isdisjoint(linha))

    def test_mediana_sinal_de_falta_e_zero_observado(self):
        estado = ajustar_pipeline([entrada(lag42=0, lag49=5), entrada(lag42=9, lag49=20)])
        (linha,) = estado.transformar([entrada(lag42=None, lag49=0)])
        self.assertEqual(linha["venda_lag_42"], 4.5)
        self.assertEqual(linha["venda_lag_42_ausente"], 1)
        self.assertEqual(linha["venda_lag_49"], 0)
        self.assertEqual(linha["venda_lag_49_ausente"], 0)

    def test_coluna_toda_nula_no_treino_continua_desativada(self):
        estado = ajustar_pipeline([entrada(lag49=0)])
        (a, b) = estado.transformar([entrada(lag49=3), entrada(lag42=80, lag49=3)])
        self.assertEqual(a, b)
        self.assertEqual((a["venda_lag_42"], a["venda_lag_42_ausente"]), (0, 1))

    def test_validacao_variavel_categoria_nova_e_sem_escala_ou_truncamento(self):
        estado = ajustar_pipeline([entrada(7, 10, 15), entrada(4, 20, 25)])
        original = estado.para_json()
        (primeira, segunda) = estado.transformar([entrada(15, None, 7000), entrada(15, 1, 80)])
        self.assertEqual((primeira["loja_desconhecida"], segunda["loja_desconhecida"]), (1, 1))
        self.assertNotIn("loja_15", primeira)
        self.assertEqual(primeira["venda_lag_42"], 15)
        self.assertEqual(primeira["venda_lag_49"], 7000)
        self.assertEqual(estado.para_json(), original)
        with self.assertRaises(FrozenInstanceError):
            estado.lojas = (15,)

    def test_recarga_preserva_colunas_e_inferencia(self):
        estado = ajustar_pipeline([entrada(2, 11, None), entrada(1, 14, None)])
        linhas = [entrada(2), entrada(123, 8, 3), entrada(1, 0, 1)]
        estado_recarregado = PipelineRossmann.de_json(estado.para_json())
        self.assertEqual(estado_recarregado.colunas, estado.colunas)
        self.assertEqual(estado_recarregado.para_json(), estado.para_json())
        self.assertEqual(list(estado_recarregado.transformar(linhas)), list(estado.transformar(linhas)))

    def test_mediana_na_fronteira_do_inteiro_sql(self):
        maximo = 2**63 - 1
        estado = ajustar_pipeline([entrada(lag42=maximo, lag49=maximo - 1), entrada(lag42=maximo, lag49=maximo)])
        self.assertEqual(estado.medianas[0], maximo)
        self.assertLessEqual(estado.medianas[1], maximo)
        self.assertEqual(PipelineRossmann.de_json(estado.para_json()), estado)

    def test_recarga_rejeita_estado_invalido_ou_nao_versionado(self):
        for campos in (
            {"versao": True}, {"versao": 2}, {"lojas": [2, 1]}, {"lojas": [1, 1]},
            {"lojas": [True]}, {"medianas": [None]}, {"medianas": [float("nan"), None]},
            {"medianas": [False, None]}, {"medianas": [-2, None]}, {"extras": []},
        ):
            with self.subTest(campos=campos), self.assertRaises(ValueError):
                PipelineRossmann.de_json(json.dumps({"versao": 1, "lojas": [1], "medianas": [3, None]} | campos))
        with self.assertRaisesRegex(ValueError, "duplicados"):
            PipelineRossmann.de_json('{"versao":1,"versao":1,"lojas":[1],"medianas":[3,null]}')

    def test_entrada_invalida_rejeitada_antes_de_ajustar_ou_transformar(self):
        estado = ajustar_pipeline([entrada()])
        linhas = [
            {"venda_lag_42": 3, "Sales": 4}, entrada(loja=0), entrada(lag42=-1),
            entrada(lag49=True), entrada(lag49=1.5), replace(entrada(), mes=13),
            replace(entrada(), horizonte=49), replace(entrada(), dia_semana=0),
        ]
        with self.assertRaisesRegex(ValueError, "treino"):
            ajustar_pipeline([])
        for linha in linhas:
            with self.subTest(linha=linha):
                with self.assertRaises(ValueError):
                    ajustar_pipeline([linha])
                with self.assertRaises(ValueError):
                    list(estado.transformar([linha]))


if __name__ == "__main__":
    unittest.main()
