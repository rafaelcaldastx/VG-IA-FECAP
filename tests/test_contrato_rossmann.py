"""Microcasos fictícios. A execução independe da base Rossmann."""

import csv
import json
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from src.contrato_rossmann import CABECALHOS, verificar


class ContratoRossmann(unittest.TestCase):
    def setUp(self):
        temporario = TemporaryDirectory()
        self.addCleanup(temporario.cleanup)
        self.pasta = Path(temporario.name)
        self.base = {
            "store.csv": ["7", "d", "a", "NA", "", "", "0", "", "", ""],
            "train.csv": ["7", "4", "2024-02-29", "0", "0", "1", "0", "a", "0"],
            "test.csv": ["42", "7", "5", "2024-03-01", "NA", "0", "0", "1"],
            "sample_submission.csv": ["42", "1234567"],
        }
        for nome in self.base:
            self.gravar(nome)

    def gravar(self, nome, *linhas, cabecalho=None):
        with (self.pasta / nome).open("w", encoding="utf-8", newline="") as arquivo:
            escritor = csv.writer(arquivo)
            escritor.writerow(CABECALHOS[nome] if cabecalho is None else cabecalho)
            escritor.writerows(linhas or [self.base[nome]])

    def alterar(self, nome, **campos):
        linha = self.base[nome].copy()
        for campo, valor in campos.items():
            linha[CABECALHOS[nome].index(campo)] = valor
        return linha

    def test_zero_preserva_chave_e_amostra_nao_fornece_alvo(self):
        resumo, historico, grade = verificar(self.pasta)
        self.assertEqual(historico, {7: {date(2024, 2, 29)}})
        self.assertEqual(grade, {7: {date(2024, 3, 1)}})
        self.assertEqual(resumo["linhas"], dict.fromkeys(self.base, 1))
        self.assertEqual(resumo["ids_em_comum"], 1)
        self.assertEqual(resumo["nulos"]["test.csv"]["Open"], 1)
        self.assertEqual(resumo["nulos"]["store.csv"]["PromoInterval"], 1)
        self.assertEqual(resumo["abertura"]["test.csv"]["desconhecida"], 1)
        self.assertEqual(resumo["anomalias"]["train.csv"]["aberta_com_venda_zero"], 1)
        self.assertNotIn("1234567", json.dumps(resumo))
        for nome in ("train.csv", "test.csv"):
            self.assertEqual(resumo["cardinalidade"][nome], {"lojas": 1, "antes": 1, "depois": 1})

    def test_fechamento_e_conflito_com_venda(self):
        nome = "train.csv"
        self.gravar(nome, self.alterar(nome, Open="0"))
        resumo, _, _ = verificar(self.pasta)
        self.assertEqual(resumo["abertura"][nome]["fechada"], 1)
        self.assertEqual(resumo["anomalias"][nome]["aberta_com_venda_zero"], 0)
        self.gravar(nome, self.alterar(nome, Open="0", Sales="1"))
        with self.assertRaisesRegex(ValueError, "Open e Sales"):
            verificar(self.pasta)

    def test_cabecalhos_exigem_sales_so_no_historico_e_na_amostra(self):
        for nome in self.base:
            with self.subTest(nome=nome):
                campos = CABECALHOS[nome].copy()
                if "Sales" in campos:
                    campos.remove("Sales")
                else:
                    campos.append("Sales")
                self.gravar(nome, cabecalho=campos)
                with self.assertRaisesRegex(ValueError, "cabeçalho"):
                    verificar(self.pasta)
                self.gravar(nome)

    def test_largura_e_arquivo_sem_registros(self):
        nome = "test.csv"
        for linha in (self.base[nome][1:], self.base[nome] + ["extra"], []):
            with self.subTest(largura=len(linha)):
                self.gravar(nome, linha)
                with self.assertRaisesRegex(ValueError, "largura"):
                    verificar(self.pasta)
        (self.pasta / nome).write_text(",".join(CABECALHOS[nome]), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "sem registros"):
            verificar(self.pasta)

    def test_erros_de_leitura_sem_conteudo_ou_caminho_privado(self):
        nome = "train.csv"
        caminho = self.pasta / nome
        for conteudo in (b'"SIGILOSO', b"SIGILOSO\xff", None):
            if conteudo is None:
                caminho.unlink()
            else:
                caminho.write_bytes(conteudo)
            with self.assertRaisesRegex(ValueError, "ilegível") as erro:
                verificar(self.pasta)
            self.assertNotIn("SIGILOSO", str(erro.exception))
            self.assertNotIn(str(self.pasta), str(erro.exception))

    def test_data_civil_formato_e_dia_da_semana(self):
        nome = "train.csv"
        for campos, erro in (
            ({"Date": "2023-02-29"}, "Date inválida"),
            ({"Date": "20240229"}, "formato"),
            ({"DayOfWeek": "5"}, "DayOfWeek"),
            ({"DayOfWeek": "0"}, "DayOfWeek"),
        ):
            with self.subTest(campos=campos):
                self.gravar(nome, self.alterar(nome, **campos))
                with self.assertRaisesRegex(ValueError, erro):
                    verificar(self.pasta)

    def test_dominios_e_nulos_obrigatorios(self):
        casos = {
            "store.csv": {
                "Store": "0", "StoreType": "e", "Assortment": "d",
                "CompetitionDistance": "-1", "CompetitionOpenSinceMonth": "13",
                "CompetitionOpenSinceYear": "0", "Promo2": "2", "Promo2SinceWeek": "54",
                "Promo2SinceYear": "10000", "PromoInterval": "Jan,Fev,Mar",
            },
            "train.csv": {
                "Store": "", "Date": "NA", "Sales": "-1", "Customers": "1.0",
                "Open": "NA", "Promo": "2", "StateHoliday": "A", "SchoolHoliday": "3",
            },
            "test.csv": {"Id": "-1", "Open": "2", "StateHoliday": "0.0"},
            "sample_submission.csv": {"Id": "0", "Sales": "NaN"},
        }
        for nome, campos in casos.items():
            for campo, valor in campos.items():
                with self.subTest(nome=nome, campo=campo):
                    self.gravar(nome, self.alterar(nome, **{campo: valor}))
                    with self.assertRaisesRegex(ValueError, campo):
                        verificar(self.pasta)
            self.gravar(nome)
        for valor in ("NA", "", "SIGILOSO", "1_0", "０", "9" * 5000):
            self.gravar("train.csv", self.alterar("train.csv", Sales=valor))
            with self.assertRaisesRegex(ValueError, "Sales") as erro:
                verificar(self.pasta)
            self.assertNotIn("SIGILOSO", str(erro.exception))

    def test_duplicatas_inclusive_multiplicacao_do_cadastro(self):
        for nome, campo, mudancas in (
            ("store.csv", "Store", {"StoreType": "a"}),
            ("train.csv", "Store e Date", {"Sales": "1"}),
            ("test.csv", "Store e Date", {"Id": "43"}),
            ("test.csv", "Id", {"Date": "2024-03-02", "DayOfWeek": "6"}),
            ("sample_submission.csv", "Id", {"Sales": "0"}),
        ):
            with self.subTest(nome=nome, campo=campo):
                self.gravar(nome, self.base[nome], self.alterar(nome, **mudancas))
                with self.assertRaisesRegex(ValueError, campo + " duplicad"):
                    verificar(self.pasta)
                self.gravar(nome)

    def test_loja_sem_cadastro(self):
        for nome in ("train.csv", "test.csv"):
            with self.subTest(nome=nome):
                self.gravar(nome, self.alterar(nome, Store="8"))
                with self.assertRaisesRegex(ValueError, "sem cadastro"):
                    verificar(self.pasta)
                self.gravar(nome)

    def test_ids_divergentes_nos_dois_sentidos_e_mesmo_tamanho(self):
        nome = "sample_submission.csv"
        extra = self.alterar(nome, Id="43")
        for linhas in ([extra], [self.base[nome], extra]):
            self.gravar(nome, *linhas)
            with self.assertRaisesRegex(ValueError, "Id divergentes"):
                verificar(self.pasta)
        self.gravar(nome)
        nome = "test.csv"
        self.gravar(nome, self.base[nome], self.alterar(nome, Id="43", Date="2024-03-02", DayOfWeek="6"))
        with self.assertRaisesRegex(ValueError, "Id divergentes"):
            verificar(self.pasta)

    def test_opcionais_parciais_e_intervalos_com_virgulas(self):
        nome = "store.csv"
        for intervalo in ("Jan,Apr,Jul,Oct", "Feb,May,Aug,Nov", "Mar,Jun,Sept,Dec"):
            linha = self.alterar(nome, PromoInterval=intervalo, Promo2SinceWeek="1",
                                 Promo2="1", CompetitionOpenSinceMonth="12")
            self.gravar(nome, linha)
            resumo, _, _ = verificar(self.pasta)
            anomalias = resumo["anomalias"][nome]
            self.assertEqual(anomalias["mes_ano_incompletos"], 1)
            self.assertEqual(anomalias["semana_ano_incompletos"], 1)
            self.assertEqual(anomalias["promo2_sem_detalhes_completos"], 1)
        self.gravar(nome, self.alterar(nome, Promo2SinceYear="2024"))
        resumo, _, _ = verificar(self.pasta)
        self.assertEqual(resumo["anomalias"][nome]["detalhes_sem_promo2"], 1)

    def test_variacao_regional_e_feriados_estaduais_distintos(self):
        nome = "store.csv"
        self.gravar(nome, self.base[nome], self.alterar(nome, Store="8"))
        nome = "train.csv"
        for codigo, esperado in (("0", 0), ("a", 0), ("c", 1)):
            outra = self.alterar(nome, Store="8", StateHoliday=codigo, SchoolHoliday="1")
            self.gravar(nome, self.base[nome], outra)
            resumo, _, _ = verificar(self.pasta)
            anomalias = resumo["anomalias"][nome]
            self.assertEqual(anomalias["datas_com_feriados_estaduais_distintos"], esperado)
