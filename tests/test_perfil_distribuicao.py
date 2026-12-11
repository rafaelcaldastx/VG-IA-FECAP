"""Microcasos fictícios para o PSI e o KS descritivos."""

from dataclasses import FrozenInstanceError
from decimal import Decimal
from math import log, nextafter
import unittest

from src.perfil_distribuicao import (
    PISO_PROPORCAO,
    ajustar_referencia_categorica,
    ajustar_referencia_numerica,
    comparar_distribuicao,
    semaforo_psi,
)

SEGMENTO = "painel-ficticio|seg|h1"


def comparar(referencia, amostra, minimo=1):
    return comparar_distribuicao(
        referencia, amostra, segmento=SEGMENTO, minimo_validos=minimo,
    )


class PerfilDistribuicaoTest(unittest.TestCase):
    def test_distribuicao_e_ks_iguais_com_tamanhos_diferentes(self):
        amostra = [0, 1, None]
        referencia = ajustar_referencia_numerica(amostra, segmento=SEGMENTO)
        perfil = comparar(referencia, amostra * 3)
        self.assertEqual((perfil.psi, perfil.ks, perfil.semaforo), (0.0, 0.0, "verde"))
        self.assertEqual((perfil.total_referencia, perfil.total_atual), (3, 9))
        self.assertEqual((perfil.ausentes_referencia, perfil.ausentes_atual), (1, 3))

    def test_mudanca_plantada_com_faixa_vazia_e_calculo_independente(self):
        referencia = ajustar_referencia_numerica(
            [0, 0, 3, 3, None], segmento=SEGMENTO, cortes=[1, 2],
        )
        perfil = comparar(referencia, [0, 3, 3, 3, None])
        self.assertAlmostEqual(perfil.psi, 0.2 * log(3) / (1 + PISO_PROPORCAO))
        self.assertEqual(perfil.ks, 0.25)
        self.assertEqual(perfil.semaforo, "amarelo")
        self.assertEqual(
            [(f.referencia, f.atual) for f in perfil.faixas],
            [(2, 1), (0, 0), (2, 3), (1, 1)],
        )

    def test_cortes_da_referencia_fixos_com_empates_e_limites_inclusivos(self):
        referencia = ajustar_referencia_numerica(
            [0, 0, 0, 1], segmento=SEGMENTO, quantis=4,
        )
        perfil = comparar(referencia, [-2, 0, 2, 3])
        self.assertEqual(referencia.cortes, (Decimal(0),))
        self.assertEqual([f.rotulo for f in perfil.faixas], ["(-inf, 0]", "(0, +inf)", "ausente"])
        self.assertEqual([(f.referencia, f.atual) for f in perfil.faixas], [(3, 2), (1, 2), (0, 0)])
        self.assertEqual(perfil.ks, 0.5)
        with self.assertRaises(FrozenInstanceError):
            referencia.cortes = ()
        self.assertEqual(comparar(referencia, [0, 0, 0, 1]).psi, 0.0)

    def test_referencia_constante_detecta_mudanca_abaixo_e_acima(self):
        referencia = ajustar_referencia_numerica([5, 5, None], segmento=SEGMENTO)
        for amostra, contagens in (
            ([4, 4, None], [2, 0, 0, 1]),
            ([6, 6, None], [0, 0, 2, 1]),
        ):
            with self.subTest(amostra=amostra):
                perfil = comparar(referencia, amostra)
                self.assertEqual((perfil.ks, perfil.semaforo), (1.0, "vermelho"))
                self.assertEqual([f.atual for f in perfil.faixas], contagens)
        self.assertEqual(comparar(referencia, [5, 5, None]).psi, 0.0)

    def test_ks_avalia_empates_e_nao_converte_chaves_numericas_para_float(self):
        referencia = ajustar_referencia_numerica(
            [2**54, 2**54, 2**54 + 2], segmento=SEGMENTO,
        )
        atual = [2**54, 2**54 + 1, 2**54 + 2]
        self.assertAlmostEqual(comparar(referencia, atual).ks, 1 / 3)

    def test_nulos_alteram_psi_mas_nao_a_distribuicao_valida_no_ks(self):
        referencia = ajustar_referencia_numerica([1, 2, 3], segmento=SEGMENTO, cortes=[2])
        perfil = comparar(referencia, [1, 2, 3, None, None, None])
        self.assertEqual((perfil.ausentes_referencia, perfil.ausentes_atual, perfil.ks), (0, 3, 0.0))
        self.assertEqual(perfil.semaforo, "vermelho")

    def test_categorias_ineditas_e_ausentes_permanecem_separadas(self):
        referencia = ajustar_referencia_categorica(["inédita", "ausente", None], segmento=SEGMENTO)
        perfil = comparar(referencia, ["inédita", None, "outra"])
        self.assertIsNone(perfil.ks)
        self.assertEqual(perfil.semaforo, "vermelho")
        self.assertEqual(
            [(f.tipo, f.rotulo, f.referencia, f.atual) for f in perfil.faixas],
            [
                ("categoria", "ausente", 1, 0),
                ("categoria", "inédita", 1, 1),
                ("inedita", "inédita", 0, 1),
                ("ausente", "ausente", 1, 1),
            ],
        )

    def test_volume_minimo_conta_validos_nas_duas_amostras(self):
        for ajustar, amostra in (
            (ajustar_referencia_numerica, [1, None]),
            (ajustar_referencia_categorica, ["a", None]),
        ):
            with self.subTest(ajustar=ajustar):
                referencia = ajustar(amostra, segmento=SEGMENTO)
                insuficiente = comparar(referencia, amostra * 3, minimo=2)
                self.assertEqual(
                    (insuficiente.psi, insuficiente.ks, insuficiente.semaforo, insuficiente.motivo),
                    (None, None, "inconclusivo", "amostra_insuficiente"),
                )
                self.assertEqual((insuficiente.total_atual, insuficiente.ausentes_atual), (6, 3))
                for atual in ([], [None] * 10):
                    self.assertIsNone(comparar(referencia, atual).psi)
                self.assertEqual(comparar(referencia, amostra, minimo=1).psi, 0.0)

    def test_fronteiras_do_semaforo_sem_arredondamento(self):
        for psi, cor in (
            (None, "inconclusivo"),
            (nextafter(0.1, 0), "verde"),
            (Decimal("0.10"), "amarelo"),
            (0.25, "amarelo"),
            (nextafter(0.25, 1), "vermelho"),
        ):
            with self.subTest(psi=psi):
                self.assertEqual(semaforo_psi(psi), cor)

    def test_dados_malformados_e_comparabilidade_falham_explicitamente(self):
        referencia = ajustar_referencia_numerica([0, 1], segmento=SEGMENTO)
        for invalidos in ([float("nan")], [float("inf")], [True], ["1"]):
            with self.subTest(invalidos=invalidos), self.assertRaisesRegex(ValueError, "finitos"):
                comparar(referencia, invalidos)
        categorias = ajustar_referencia_categorica(["a"], segmento=SEGMENTO)
        for invalidas in ([3], [""], [" "]):
            with self.subTest(invalidas=invalidas), self.assertRaisesRegex(ValueError, "categorias"):
                comparar(categorias, invalidas)
        with self.assertRaisesRegex(ValueError, "crescentes"):
            ajustar_referencia_numerica([0, 1], segmento=SEGMENTO, cortes=[1, 1])
        with self.assertRaisesRegex(ValueError, "segmento comparável"):
            comparar_distribuicao(referencia, [0], segmento="outro", minimo_validos=1)
        with self.assertRaisesRegex(ValueError, "mínimo positivo"):
            comparar(referencia, [0], minimo=False)
        with self.assertRaisesRegex(ValueError, "não negativo"):
            semaforo_psi(-0.1)


if __name__ == "__main__":
    unittest.main()
