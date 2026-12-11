"""Microcasos fictícios para grade, disponibilidade e cronologia."""

from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
import unittest

from src.regras_temporais import (
    Venda,
    ausencias_lag,
    construir_entradas,
    cobertura_cenario,
    verificar_folga,
    verificar_horarios,
    verificar_janelas,
)


DIA = timedelta(days=1)
ORIGEM = date(2024, 2, 28)


class RegrasDeEntrada(unittest.TestCase):
    def test_grade_inclusiva_em_ano_bissexto_com_duas_lojas_e_duas_origens(self):
        linhas = construir_entradas([2, 1], [ORIGEM + DIA, ORIGEM], [], atraso=0)
        self.assertEqual(len(linhas), 192)
        self.assertEqual(len({(r.loja, r.origem, r.data_alvo) for r in linhas}), 192)
        self.assertEqual((linhas[0].loja, linhas[0].data_alvo), (1, date(2024, 2, 29)))
        self.assertEqual((linhas[0].dia_semana, linhas[0].mes), (4, 2))
        self.assertEqual(linhas[47].data_alvo, date(2024, 4, 16))

    def test_duplicatas_e_paineis_vazios_falham(self):
        vendas = [Venda(1, ORIGEM, 12)] * 2
        for lojas, origens, historico in (([1, 1], [ORIGEM], []),
                                           ([1], [ORIGEM, ORIGEM], []),
                                           ([1], [ORIGEM], vendas),
                                           ([], [ORIGEM], [])):
            with self.subTest(lojas=lojas, origens=origens):
                with self.assertRaises(ValueError):
                    construir_entradas(lojas, origens, historico, atraso=0)

    def test_lags_nos_limites_do_horizonte_e_da_maturacao(self):
        vendas = [Venda(1, ORIGEM - i * DIA, 10 + i) for i in (0, 1, 41, 48)]
        d0 = construir_entradas([1], [ORIGEM], vendas, atraso=0)
        d1 = construir_entradas([1], [ORIGEM], vendas, atraso=1)
        d2 = construir_entradas([1], [ORIGEM], vendas, atraso=2)
        recuo = construir_entradas([1], [ORIGEM], vendas, atraso=1, recuo=1)
        self.assertEqual((d0[0].venda_lag_42, d0[0].venda_lag_49), (51, 58))
        self.assertEqual(d0[41].venda_lag_42, 10)
        self.assertIsNone(d1[41].venda_lag_42)
        self.assertTrue(all(bloco[42].venda_lag_42 is None for bloco in (d0, d1, d2)))
        self.assertEqual(d1[47].venda_lag_49, 11)
        self.assertIsNone(d2[47].venda_lag_49)
        self.assertIsNone(recuo[47].venda_lag_49)

    def test_lacuna_respeita_dia_e_loja_e_zero_permanece(self):
        vendas = [Venda(1, ORIGEM - 2 * DIA, 9), Venda(2, ORIGEM - DIA, 0)]
        linhas = construir_entradas([1, 2], [ORIGEM], vendas, atraso=1)
        self.assertEqual(len(linhas), 96)
        self.assertIsNone(linhas[47].venda_lag_49)
        self.assertEqual(linhas[-1].venda_lag_49, 0)
        lacunas = ausencias_lag(linhas)
        self.assertEqual(lacunas["venda_lag_49", 1, 48], 1)
        self.assertEqual(lacunas["venda_lag_49", 2, 48], 0)

    def test_mutacao_de_futuro_imaturos_e_clientes_preserva_grade_e_mascara(self):
        registros = [
            {"loja": 1, "data": ORIGEM - DIA, "valor": 0, "Customers": 0},
            {"loja": 1, "data": ORIGEM, "valor": 10, "Customers": 5},
            {"loja": 1, "data": ORIGEM + DIA, "valor": 11, "Customers": 5},
        ]

        def preparar(linhas):
            vendas = [Venda(r["loja"], r["data"], r["valor"]) for r in linhas]
            return construir_entradas([1], [ORIGEM], vendas, atraso=1)

        inicial = preparar(registros)
        registros[0]["Customers"] = 999
        registros[1]["valor"] = 999
        registros[2]["valor"] = 999
        self.assertEqual(preparar(registros), inicial)
        self.assertEqual(ausencias_lag(preparar(registros)), ausencias_lag(inicial))
        self.assertEqual(preparar(registros[:1]), inicial)

    def test_revisao_considera_instante_igual_e_ignora_publicacao_depois_da_decisao(self):
        decisao = datetime(2024, 2, 28, 9, tzinfo=timezone(timedelta(hours=-3)))
        anterior = Venda(1, ORIGEM - DIA, 12, decisao - timedelta(minutes=10))
        posterior = replace(anterior, valor=33, disponivel_em=decisao + timedelta(seconds=1))
        limite = replace(anterior, valor=16, disponivel_em=decisao.astimezone(timezone.utc))

        def dados(vendas, recuo=0):
            return construir_entradas(
                [1], [ORIGEM], vendas, atraso=0, recuo=recuo, decisoes={ORIGEM: decisao},
            )

        self.assertEqual(dados([anterior, posterior]), dados([anterior]))
        self.assertEqual(dados([posterior, limite, anterior])[-1].venda_lag_49, 16)
        self.assertIsNone(dados([posterior])[-1].venda_lag_49)
        self.assertIsNone(dados([anterior], recuo=1)[-1].venda_lag_49)
        self.assertIsNone(dados([replace(anterior, disponivel_em=None)])[-1].venda_lag_49)

    def test_recusa_cenario_com_horario_faltante(self):
        with self.assertRaisesRegex(ValueError, "cada origem"):
            construir_entradas([1], [ORIGEM], [], atraso=0, decisoes={})

    def test_horario_explicito_nulo_ou_invalido_interrompe_em_vez_de_usar_hipotese(self):
        venda = Venda(1, ORIGEM, 7)
        for horario in (None, "2024-02-28T09:00:00-03:00"):
            with self.subTest(horario=horario):
                with self.assertRaisesRegex(ValueError, "data e hora com fuso"):
                    construir_entradas([1], [ORIGEM], [venda], atraso=0, decisoes={ORIGEM: horario})

    def test_publicacao_nao_pode_anteceder_a_venda_no_fuso_da_decisao(self):
        fuso = timezone(timedelta(hours=-3))
        decisao = datetime(2024, 2, 28, 9, tzinfo=fuso)
        publicacao = datetime(2024, 2, 28, 2, tzinfo=timezone.utc)
        anterior = Venda(1, ORIGEM, 7, publicacao)
        valida = replace(anterior, valor=12, disponivel_em=publicacao + timedelta(hours=1))
        parametros = {"atraso": 0, "decisoes": {ORIGEM: decisao}}
        self.assertIsNone(construir_entradas([1], [ORIGEM], [anterior], **parametros)[41].venda_lag_42)
        self.assertEqual(construir_entradas([1], [ORIGEM], [anterior, valida], **parametros)[41].venda_lag_42, 12)

    def test_recusa_duas_versoes_no_mesmo_instante_em_fusos_distintos(self):
        instante = datetime(2024, 2, 28, 9, tzinfo=timezone.utc)
        venda = Venda(1, ORIGEM - DIA, 12, instante)
        duplicata = replace(venda, disponivel_em=instante.astimezone(timezone(timedelta(hours=-3))))
        with self.assertRaises(ValueError):
            construir_entradas([1], [ORIGEM], [venda, duplicata], atraso=0, decisoes={ORIGEM: instante})


class CronologiaDoCorte(unittest.TestCase):
    def test_sensibilidade_cobre_rotulo_zero_e_exclui_imaturos_sem_mudar_denominador(self):
        ajuste = ORIGEM + 17 * DIA
        dias = [ajuste - i * DIA for i in range(20)]
        chaves = [(1, dia) for dia in dias]
        vendas = [Venda(loja, dia, 0) for loja, dia in chaves]
        cenarios = [cobertura_cenario(chaves, vendas, ajuste, atraso=d) for d in range(3)]
        self.assertEqual([c.esperadas for c in cenarios], [20, 20, 20])
        self.assertEqual([c.maduras for c in cenarios], [20, 19, 18])
        self.assertEqual([c.atende_piso for c in cenarios], [True, True, False])
        self.assertEqual(cobertura_cenario(chaves, vendas, ajuste, atraso=0, recuo=2), cenarios[2])

    def test_cobertura_nao_conta_valor_invalido_ou_ausente(self):
        chaves = [(1, ORIGEM)]
        nulo = cobertura_cenario(chaves, [Venda(1, ORIGEM, None)], ORIGEM, atraso=0)
        self.assertEqual(nulo.maduras, 0)
        self.assertFalse(nulo.atende_piso)
        for invalido in (-1, 1.5, True):
            with self.subTest(invalido=invalido):
                with self.assertRaisesRegex(ValueError, "inteiro não negativo"):
                    cobertura_cenario(chaves, [Venda(1, ORIGEM, invalido)], ORIGEM, atraso=0)

    def test_janelas_separam_datas_alvo_e_rejeitam_intersecao(self):
        janelas = [(ORIGEM + i * 4 * DIA, ORIGEM + (i * 4 + 2) * DIA) for i in range(4)]
        verificar_janelas(janelas)
        janelas[1] = (janelas[0][1], janelas[1][1])
        with self.assertRaises(ValueError):
            verificar_janelas(janelas)

    def test_folga_de_um_dia_civil_mesmo_com_atraso_zero(self):
        verificar_folga(ORIGEM, ORIGEM + 2 * DIA)
        with self.assertRaises(ValueError):
            verificar_folga(ORIGEM, ORIGEM + DIA)
        with self.assertRaises(ValueError):
            verificar_folga(ORIGEM + DIA, ORIGEM + 2 * DIA)

    def test_cronologia_exige_disponibilidade_antes_do_ajuste_e_emissao_antes_do_alvo(self):
        inicio = datetime(2024, 2, 28, 8, tzinfo=timezone.utc)
        nomes = [
            "treino_disponivel", "inicio_treino", "fim_treino", "verdade_avaliacao",
            "fim_avaliacao", "decisao", "publicacao", "emissao", "inicio_alvo",
        ]
        horarios = {nome: inicio + timedelta(hours=i) for i, nome in enumerate(nomes)}
        verificar_horarios(**horarios)
        for nome, instante in (
            ("treino_disponivel", horarios["fim_treino"]),
            ("verdade_avaliacao", horarios["decisao"]),
            ("decisao", horarios["emissao"]),
            ("publicacao", horarios["inicio_alvo"]),
            ("emissao", horarios["inicio_alvo"] + timedelta(minutes=1)),
            ("emissao", horarios["inicio_alvo"]),
            ("emissao", horarios["emissao"].replace(tzinfo=None)),
        ):
            with self.subTest(nome=nome, instante=instante):
                with self.assertRaises(ValueError):
                    verificar_horarios(**(horarios | {nome: instante}))


if __name__ == "__main__":
    unittest.main()
