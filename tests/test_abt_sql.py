"""Exercita a consulta SQL em SQLite com equivalentes das funções civis Spark."""

import json
import sqlite3
import unittest
from unittest.mock import patch
from contextlib import closing
from dataclasses import astuple
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from src.abt_sql import EPOCA_UTC, MICROSSEGUNDO, _delta, _dia_civil_publicacao, _digest_grade, carregar_origens
from src.regras_temporais import HORIZONTE, Venda, construir_entradas

SQL = (Path(__file__).resolve().parents[1] / "sql/01_abt_rossmann.sql").read_text(encoding="utf-8")
DIA = timedelta(days=1)
ORIGEM = date(2024, 2, 28)


def data(texto):
    return date.fromisoformat(texto)


def microssegundos(instante):
    return (instante - EPOCA_UTC) // MICROSSEGUNDO


def executar_sql(lojas, origens, vendas, *, atraso, recuo=0, decisoes=None):
    """Usa o SQL versionado sem reescrever os joins ou as regras de disponibilidade."""
    with closing(sqlite3.connect(":memory:")) as banco:
        banco.create_function("date_add", 2, lambda d, n: (data(d) + n * DIA).isoformat())
        banco.create_function("dayofweek", 1, lambda d: data(d).isoweekday() % 7 + 1)
        banco.create_function("month", 1, lambda d: data(d).month)
        banco.executescript(
            """
            CREATE TABLE abt_lojas (loja INTEGER PRIMARY KEY);
            CREATE TABLE abt_origens (
                origem TEXT PRIMARY KEY, atraso INTEGER, recuo INTEGER, decisao_us INTEGER
            );
            CREATE TABLE abt_horizontes (horizonte INTEGER PRIMARY KEY);
            CREATE TABLE abt_vendas (
                loja INTEGER, dia TEXT, valor INTEGER, publicado_dia TEXT, publicado_us INTEGER
            );
            """
        )
        banco.executemany("INSERT INTO abt_lojas VALUES (?)", [(loja,) for loja in lojas])
        banco.executemany(
            "INSERT INTO abt_origens VALUES (?, ?, ?, ?)",
            [(d.isoformat(), atraso, recuo, microssegundos(decisoes[d]) if decisoes else None)
             for d in origens],
        )
        banco.executemany("INSERT INTO abt_horizontes VALUES (?)", [(h,) for h in range(1, HORIZONTE + 1)])
        fuso = next(iter(decisoes.values())).tzinfo if decisoes else None
        banco.executemany(
            "INSERT INTO abt_vendas VALUES (?, ?, ?, ?, ?)",
            [
                (v.loja, v.data.isoformat(), v.valor,
                 v.disponivel_em.astimezone(fuso).date().isoformat() if v.disponivel_em else None,
                 microssegundos(v.disponivel_em) if v.disponivel_em else None)
                for v in vendas
            ],
        )
        return sorted(
            (loja, data(origem), data(alvo), *resto)
            for loja, origem, alvo, *resto in banco.execute(SQL)
        )


def executar_python(lojas, origens, vendas, **opcoes):
    return sorted(astuple(entrada) for entrada in construir_entradas(lojas, origens, vendas, **opcoes))


class ABTSQL(unittest.TestCase):
    def test_dia_civil_deriva_do_instante_e_da_zona(self):
        fuso = timezone(timedelta(hours=-3))
        instante = datetime(2024, 2, 28, 2, 59, 59, 999999, tzinfo=timezone.utc)
        antes = microssegundos(instante)
        self.assertEqual(_dia_civil_publicacao(antes, fuso), date(2024, 2, 27))
        self.assertEqual(_dia_civil_publicacao(antes + 1, fuso), ORIGEM)
        self.assertIsNone(_dia_civil_publicacao(2**63 - 1, fuso))

    def test_digest_grade_altera_quando_muda_loja_id_ou_data(self):
        chaves = [(1, 7, ORIGEM), (2, 8, ORIGEM)]
        digest = _digest_grade(chaves)
        for substituta in ((3, 8, ORIGEM), (2, 9, ORIGEM), (2, 8, ORIGEM + DIA)):
            self.assertNotEqual(_digest_grade([chaves[0], substituta]), digest)

    def test_join_preserva_grade_e_paridade_com_ausencias_zero_e_ano_bissexto(self):
        vendas = [
            Venda(1, ORIGEM - DIA, 0),
            Venda(1, ORIGEM - 3 * DIA, 20),
            Venda(1, ORIGEM, 10),
            Venda(2, ORIGEM - DIA, 70),
        ]
        lojas, origens = [2, 1], [ORIGEM + DIA, ORIGEM]
        for atraso, recuo in [(0, 0), (1, 0), (2, 0), (1, 1)]:
            with self.subTest(atraso=atraso, recuo=recuo):
                opcoes = {"atraso": atraso, "recuo": recuo}
                linhas = executar_sql(lojas, origens, vendas, **opcoes)
                self.assertEqual(linhas, executar_python(lojas, origens, vendas, **opcoes))
                chaves = {(l[0], l[1], l[2]) for l in linhas}
                self.assertEqual(len(chaves), len(linhas))
                self.assertEqual(len(linhas), 2 * 2 * 48)
                self.assertEqual(linhas[0][2:6], (date(2024, 2, 29), 1, 4, 2))
        linhas = executar_sql(lojas, origens, vendas, atraso=0)
        self.assertEqual(linhas[41][6], 10)
        self.assertIsNone(linhas[42][6])
        self.assertEqual(linhas[47][7], 0)
        self.assertEqual(linhas[2 * 48 + 47][7], 70)

    def test_mutacoes_do_futuro_e_imaturas_nao_alteram_resultado(self):
        lojas, origens = [1], [ORIGEM]
        vendas = [Venda(1, ORIGEM - DIA, 5)]
        demais = [Venda(1, ORIGEM, 10), Venda(1, ORIGEM + DIA, 10)]
        antes = executar_sql(lojas, origens, vendas + demais, atraso=1)
        alterado = [Venda(v.loja, v.data, 12345) for v in demais]
        self.assertEqual(executar_sql(lojas, origens, vendas + alterado, atraso=1), antes)

    def test_horario_seleciona_revisao_conhecida_e_bloqueia_publicacao_impossivel(self):
        fuso = timezone(timedelta(hours=-3))
        decisao = datetime(2024, 2, 28, 9, tzinfo=fuso)
        origens, lojas = [ORIGEM], [1]
        opcoes = {"atraso": 0, "decisoes": {ORIGEM: decisao}}
        vendas = [
            Venda(1, ORIGEM - DIA, 25, decisao + timedelta(microseconds=1)),
            Venda(1, ORIGEM - DIA, 0, decisao),
            Venda(1, ORIGEM - DIA, 12, decisao - timedelta(minutes=1)),
            Venda(1, ORIGEM, 19, datetime(2024, 2, 28, 2, tzinfo=timezone.utc)),
            Venda(1, ORIGEM - 42 * DIA, 14),
        ]
        linhas = executar_sql(lojas, origens, vendas, **opcoes)
        self.assertEqual(linhas, executar_python(lojas, origens, vendas, **opcoes))
        self.assertEqual(linhas[47][7], 0)
        self.assertIsNone(linhas[41][6])
        self.assertIsNone(linhas[6][7])
        com_recuo = executar_sql(lojas, origens, vendas, **opcoes, recuo=1)
        self.assertEqual(com_recuo, executar_python(lojas, origens, vendas, **opcoes, recuo=1))
        self.assertIsNone(com_recuo[47][7])

    def test_chave_de_loja_duplicada_e_barrada_na_entrada_do_sql(self):
        with self.assertRaises(sqlite3.IntegrityError):
            executar_sql([1, 1], [ORIGEM], [], atraso=0)

    def test_leitura_delta_exige_identificador_seguro_e_versao_explicita(self):
        class SparkDeTeste:
            def sql(self, consulta):
                return consulta

        spark = SparkDeTeste()
        self.assertEqual(
            _delta(spark, "catalogo.dados.tabela", "007"),
            "SELECT * FROM `catalogo`.`dados`.`tabela` VERSION AS OF 7",
        )
        for nome, versao in (
            ("tabela", "7"), ("catalogo.dados.tabela extra", "7"),
            ("catalogo.dados.tabela", ""), ("catalogo.dados.tabela", "-1"),
            ("catalogo.dados.tabela", str(2**63)),
        ):
            with self.subTest(nome=nome, versao=versao), self.assertRaises(ValueError):
                _delta(spark, nome, versao)

    def test_parametros_recusam_origem_duplicada_modo_misto_e_hora_sem_fuso(self):
        origem = {"origem": "2024-02-28", "atraso": 0, "recuo": 1}
        com_hora = origem | {"decisao": "2024-02-29T01:00:00+00:00"}
        outra = origem | {"origem": "2024-03-06"}
        # O ensaio não depende da instalação da base IANA no Windows.
        fuso = timezone(timedelta(hours=-3))
        with patch("src.abt_sql.ZoneInfo", return_value=fuso):
            self.assertIsNotNone(
                carregar_origens(json.dumps([com_hora]), "America/Sao_Paulo")[0].decisao_us
            )
            casos_invalidos = (
                [origem, origem], [com_hora, outra], [com_hora | {"decisao": None}],
                [com_hora | {"decisao": "2024-02-28T00:00:00"}], [origem | {"atraso": -1}],
                [origem | {"origem": "20240228"}],
            )
            for dado in casos_invalidos:
                with self.subTest(dado=dado), self.assertRaises(ValueError):
                    carregar_origens(json.dumps(dado), "America/Sao_Paulo")


if __name__ == "__main__":
    unittest.main()
