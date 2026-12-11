"""Microcasos fictícios do contrato de avaliação, com apoio do OpenAI Codex."""

from datetime import date, timedelta
from decimal import Decimal
import unittest

from src.avaliar_previsoes import Chave, Previsao, Venda, avaliar_painel

ORIGEM = date(2024, 2, 28)


def chave(loja, horizonte=1, origem=ORIGEM):
    return Chave(loja, origem, origem + timedelta(days=horizonte), horizonte)


def previsoes(grade, valores):
    return [Previsao(k, p) for k, p in zip(grade, valores, strict=True)]


class TestAvaliarPainel(unittest.TestCase):
    def test_metricas_pareadas_preservam_venda_zero(self):
        grade = [chave(1), chave(2)]
        vendas = [Venda(grade[1], 10, True), Venda(grade[0], 0, True)]
        referencia = previsoes(grade, [2, 8])
        candidato = previsoes(grade, [0, 8])
        r = avaliar_painel(grade, vendas, referencia, reversed(candidato))
        self.assertEqual((r.vendas_positivas, r.vendas_zero, r.volume_total), (1, 1, 10))
        m = r.referencia
        self.assertEqual((m.erro_absoluto_total, m.mae, m.rmse), (4, 2, 2))
        self.assertEqual((m.wmape, m.mape, m.rmspe), (40, 20, 20))
        self.assertEqual((m.vies_valor, m.vies_percentual, m.perda_direcional), (0, 0, 5))
        self.assertEqual((r.ganho_erro_absoluto, r.variacao_wmape_pp, r.reducao_rmspe_pp), (50, -20, 0))
        self.assertEqual(r.variacao_perda, -2)
        self.assertEqual((r.candidato.vies_valor, r.candidato.vies_percentual), (-1, -20))
        self.assertEqual(r.motivos_suspensao, ())

    def test_piso_de_95_inclui_fronteira_e_respeita_maturidade(self):
        grade = [chave(i) for i in range(1, 21)]
        p = previsoes(grade, [8] * 20)
        vendas = [Venda(k, 10, True) for k in grade[:19]]
        # Alterar a venda imatura não altera o painel pontuado.
        r = avaliar_painel(grade, vendas + [Venda(grade[-1], 999, False)], p, p)
        self.assertEqual((r.tamanho_grade, r.rotulos_maduros, r.rotulos_excluidos), (20, 19, 1))
        self.assertEqual(r.volume_total, 190)
        self.assertEqual(r.motivos_suspensao, ())
        abaixo = avaliar_painel(grade, vendas[:18] + [Venda(grade[18], None, True)], p, p)
        self.assertEqual((abaixo.rotulos_maduros, abaixo.rotulos_excluidos), (18, 2))
        self.assertIn("cobertura_de_vendas_abaixo_de_95_porcento", abaixo.motivos_suspensao)

    def test_venda_imatura_e_previsoes_fora_da_mascara_nao_afetam_metricas(self):
        grade = [chave(1), chave(2), chave(3)]
        vendas = [Venda(grade[0], 10, True), Venda(grade[1], 20, False)]
        ref = previsoes(grade, [8, 50, 60])
        a = avaliar_painel(grade, vendas, ref, previsoes(grade, [9, 50, 60]))
        b = avaliar_painel(grade, vendas, ref, previsoes(grade, [9, 100, 120]))
        self.assertEqual(a, b)

    def test_mesma_loja_e_alvo_de_origens_distintas_sao_avaliados_separadamente(self):
        primeira = chave(1, 2)
        segunda = chave(1, 1, ORIGEM + timedelta(days=1))
        for k, valor in ((primeira, 8), (segunda, 12)):
            p = [Previsao(k, valor)]
            r = avaliar_painel([k], [Venda(k, 10, True)], p, p)
            self.assertEqual((r.rotulos_maduros, r.referencia.mae), (1, 2))
        with self.assertRaisesRegex(ValueError, "cada origem"):
            avaliar_painel([primeira, segunda], [], [], [])

    def test_bloqueia_agregacao_que_ocultaria_origem_sem_vendas_maduras(self):
        primeira_grade = [chave(i) for i in range(1, 20)]
        segunda_grade = [chave(1, origem=ORIGEM + timedelta(days=1))]
        grade = primeira_grade + segunda_grade
        vendas = [Venda(k, 10, True) for k in primeira_grade]
        p = previsoes(grade, [8] * 20)
        with self.assertRaisesRegex(ValueError, "cada origem"):
            avaliar_painel(grade, vendas, p, p)
        r = avaliar_painel(segunda_grade, [], p[-1:], p[-1:])
        self.assertIn("cobertura_de_vendas_abaixo_de_95_porcento", r.motivos_suspensao)

    def test_percentuais_indefinidos_com_vendas_zero_e_negativos_limitados(self):
        grade = [chave(1), chave(2)]
        vendas = [Venda(k, 0, True) for k in grade]
        ref = previsoes(grade, [-3, 4])
        cand = previsoes(grade, [0, -1])
        r = avaliar_painel(grade, vendas, ref, cand)
        self.assertEqual((r.ajustes_referencia, r.ajustes_candidato, r.vendas_zero), (1, 1, 2))
        m = r.referencia
        self.assertEqual((m.erro_absoluto_total, m.mae, m.perda_direcional), (4, 2, 4))
        self.assertIsNone(m.mape)
        self.assertIsNone(m.rmspe)
        self.assertIsNone(m.wmape)
        self.assertIsNone(m.vies_percentual)
        self.assertIn("metricas_percentuais_indefinidas", r.motivos_suspensao)

    def test_referencia_perfeita_nao_produz_ganho_percentual(self):
        grade = [chave(1)]
        vendas = [Venda(grade[0], 10, True)]
        r = avaliar_painel(grade, vendas, previsoes(grade, [10]), previsoes(grade, [9]))
        self.assertIsNone(r.ganho_erro_absoluto)
        self.assertEqual(r.variacao_perda, Decimal("1.5"))
        self.assertIn("referencia_com_erro_absoluto_zero", r.motivos_suspensao)

    def test_sem_rotulos_maduros_mantem_cobertura_e_suspende_metricas(self):
        grade = [chave(1)]
        p = previsoes(grade, [10])
        r = avaliar_painel(grade, [], p, p)
        self.assertEqual((r.tamanho_grade, r.rotulos_maduros, r.rotulos_excluidos), (1, 0, 1))
        self.assertIsNone(r.referencia)
        self.assertIsNone(r.candidato)
        self.assertEqual(len(r.motivos_suspensao), 2)

    def test_previsao_faltante_mesmo_sem_rotulo_bloqueia_ambos_os_metodos(self):
        grade = [chave(1), chave(2)]
        p = previsoes(grade, [8, 9])
        vendas = [Venda(grade[0], 10, True)]
        for ref, cand in ((p[:1], p), (p, p[:1])):
            with self.subTest(ref=ref, cand=cand), self.assertRaisesRegex(ValueError, "Faltam previsões"):
                avaliar_painel(grade, vendas, ref, cand)

    def test_rejeita_duplicatas_e_chaves_excedentes_em_todos_os_insumos(self):
        grade = [chave(1)]
        fora = chave(2)
        p = previsoes(grade, [8])
        venda = Venda(grade[0], 10, True)
        for vendas, ref, cand, erro in (
            ([venda, venda], p, p, "duplicada"),
            ([Venda(fora, 10, False)], p, p, "fora da grade"),
            ([venda], p + p, p, "duplicada"),
            ([venda], p, p + [Previsao(fora, 8)], "fora da grade"),
        ):
            with self.subTest(vendas=vendas, ref=ref, cand=cand), self.assertRaisesRegex(ValueError, erro):
                avaliar_painel(grade, vendas, ref, cand)

    def test_rejeita_grade_vazia_duplicada_e_horizonte_inconsistente(self):
        k = chave(1)
        for grade in ([], [k, k]):
            with self.subTest(grade=grade), self.assertRaisesRegex(ValueError, "grade"):
                avaliar_painel(grade, [], [], [])
        for horizonte in (0, 2, 49):
            with self.subTest(horizonte=horizonte), self.assertRaisesRegex(ValueError, "Horizonte"):
                Chave(1, ORIGEM, ORIGEM + timedelta(days=1), horizonte)

    def test_rejeita_numeros_invalidos_e_maturidade_nao_booleana(self):
        grade = [chave(1)]
        k = grade[0]
        p = previsoes(grade, [8])
        for invalido in (True, "9", Decimal("NaN"), float("inf"), -float("inf")):
            with self.subTest(invalido=invalido), self.assertRaisesRegex(ValueError, "finito"):
                avaliar_painel(grade, [Venda(k, invalido, True)], p, p)
            with self.subTest(invalido=invalido), self.assertRaisesRegex(ValueError, "finito"):
                avaliar_painel(grade, [], p, [Previsao(k, invalido)])
        with self.assertRaisesRegex(ValueError, "negativa"):
            avaliar_painel(grade, [Venda(k, -1, True)], p, p)
        with self.assertRaisesRegex(ValueError, "booleano"):
            avaliar_painel(grade, [Venda(k, 8, 1)], p, p)


if __name__ == "__main__":
    unittest.main()
