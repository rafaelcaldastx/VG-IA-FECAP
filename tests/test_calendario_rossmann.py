"""Microcasos fictícios. Só importam as chaves de calendário."""

import unittest
from datetime import date, timedelta

from src.calendario_rossmann import calendario, janela, periodo


class TestCalendario(unittest.TestCase):
    def test_lacuna_nao_desloca_busca_e_outra_loja_nao_completa_chave(self):
        inicio = date(2015, 1, 21)
        dias = periodo(inicio, inicio + timedelta(days=2))
        antes = inicio - timedelta(days=49)
        hist = {1: {dias[0], dias[2], antes, antes + timedelta(days=1)},
                2: {antes + timedelta(days=2)}}
        r = janela(hist, {1}, dias)
        self.assertEqual((r["esperadas"], r["observadas"], r["ausentes"]), (3, 2, 1))
        self.assertEqual(r["sem_chave_49"], 1)
        self.assertEqual(r["excecoes_por_horizonte"], [
            {"h": 2, "data": "2015-01-22", "ausentes": 1, "sem_chave_49": 0},
            {"h": 3, "data": "2015-01-23", "ausentes": 0, "sem_chave_49": 1},
        ])

    def test_piso_inclusivo_nao_certifica_maturidade(self):
        dias = periodo(date(2015, 1, 1), date(2015, 1, 20))
        for n, possivel in [(18, False), (19, True), (20, True)]:
            with self.subTest(n=n):
                r = janela({1: set(dias[:n])}, {1}, dias)
                self.assertEqual(r["piso_possivel"], possivel)
                self.assertEqual(r["sem_chave_49"], n)

    def test_feriado_ou_ano_bissexto_nao_interrompe_grade(self):
        fim = date(2016, 2, 28)
        futuro = set(periodo(date(2016, 2, 29), date(2016, 3, 1)))
        r = calendario({1: {fim}}, {1: futuro})
        self.assertEqual(r["grade"]["ultimo_h"], 2)
        self.assertEqual(r["grade"]["primeiro_h"], 1)

    def test_grade_deve_comecar_apos_historico_e_ser_completa_para_cada_loja(self):
        fim = date(2015, 7, 31)
        a, b, c = periodo(date(2015, 8, 1), date(2015, 8, 3))
        for datas in ({a, c}, {b, c}, {a, b}, {fim, a, b, c}, set()):
            with self.subTest(dias=datas), self.assertRaises(ValueError):
                calendario({1: {fim}, 2: {fim}}, {1: {a, b, c}, 2: datas})

    def test_intervalos_e_paineis(self):
        inicio, fim = date(2014, 6, 30), date(2015, 1, 1)
        hist = {1: {inicio, fim}, 2: set(periodo(inicio, fim))}
        r = calendario(hist, {2: {fim + timedelta(days=1)}})
        self.assertEqual(r["historico"]["pares_ausentes"], 184)
        self.assertEqual(r["historico"]["lojas_sem_segundo_semestre_2014"], 1)
        self.assertEqual(r["historico"]["dessas_na_grade"], 0)
        self.assertEqual(len(r["historico"]["intervalos"]), 1)
        v = r["janelas_ilustrativas"]["validacao"]
        self.assertEqual(v["rede"]["observadas"] - v["painel_externo"]["observadas"], 1)

    def test_entradas_invalidas(self):
        dia = date(2015, 1, 1)
        with self.assertRaises(ValueError):
            calendario({1: {dia}}, {2: {dia + timedelta(days=1)}})
        with self.assertRaises(ValueError):
            janela({1: {dia}}, {1}, [dia, dia])
        with self.assertRaises(ValueError):
            janela({1: {dia}}, set(), [dia])
