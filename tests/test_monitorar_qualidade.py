"""Microcasos fictícios de qualidade madura e encaminhamento humano."""

import unittest
from dataclasses import replace
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from src.avaliar_previsoes import Chave, Previsao
from src.inferencia_lote import IdentidadeVersao
from src.monitorar_qualidade import (
    JanelaQualidade,
    RotuloDisponivel,
    avaliar_gatilho,
    monitorar_qualidade,
    sinalizar_falha_grave,
)

DIA = timedelta(days=1)
ORIGEM = date(2025, 2, 3)
ZONA = timezone(timedelta(hours=-3))
MODELO = IdentidadeVersao("teste.curado.modelex", 1, "a" * 64)
REFERENCIA = IdentidadeVersao("teste.curado.sazonal", 1, "b" * 64)


def janela_ficticia(origem=ORIGEM):
    emissao = datetime.combine(origem, time(18), tzinfo=ZONA)
    return JanelaQualidade(
        origem, MODELO, REFERENCIA, emissao, emissao + 60 * DIA, emissao + 8 * DIA, ZONA,
    )


def dados_ficticios(janela, tamanho=20, valor=100):
    grade = tuple(Chave(i, janela.origem, janela.origem + DIA, 1) for i in range(1, tamanho + 1))
    fechamento = datetime.combine(janela.origem + 2 * DIA, time.min, tzinfo=ZONA)
    rotulos = [RotuloDisponivel(chave, valor, True, fechamento) for chave in grade]
    referencia = [Previsao(chave, valor) for chave in grade]
    modelo = [Previsao(chave, max(valor - 20, 0)) for chave in grade]
    return grade, rotulos, referencia, modelo


def diagnostico(janela, *, valor=100):
    return monitorar_qualidade(janela, *dados_ficticios(janela, valor=valor))


def gatilho(atual, anterior):
    return avaliar_gatilho(atual, anterior, limite_pp=Decimal(25), responsavel="Dono")


class MonitorarQualidadeTest(unittest.TestCase):
    def test_mascara_futura_ignora_valor_e_preserva_venda_zero(self):
        janela = janela_ficticia()
        grade, verdade, ref, modelo = dados_ficticios(janela)
        verdade[0] = replace(verdade[0], valor=0, disponivel_em=janela.corte_rotulos)
        verdade[-1] = replace(
            verdade[-1], valor=object(), disponivel_em=janela.corte_rotulos + timedelta(microseconds=1),
        )
        medicao = monitorar_qualidade(janela, grade, verdade, ref, modelo)
        comparacao = medicao.comparacao
        self.assertEqual((comparacao.rotulos_maduros, comparacao.vendas_zero), (19, 1))
        self.assertEqual(comparacao.referencia.perda_direcional, 100)
        self.assertEqual(comparacao.candidato.perda_direcional, 620)
        self.assertEqual(
            medicao.deterioracao_pp,
            Decimal("28.88888888888888888888888888888888888889"),
        )
        self.assertEqual(medicao.janela.executada_em, janela.executada_em)
        self.assertEqual(medicao.janela.emissao_simulada, janela.emissao_simulada)

    def test_rotulos_desconhecidos_ou_nao_confirmados_sao_inconclusivos(self):
        janela = janela_ficticia()
        grade, verdade, ref, modelo = dados_ficticios(janela)
        verdade[0] = replace(verdade[0], valor=object(), confirmado=False)
        verdade[1] = replace(verdade[1], valor=object(), disponivel_em=None)
        medicao = monitorar_qualidade(janela, grade, verdade, ref, modelo)
        self.assertEqual(medicao.comparacao.rotulos_maduros, 18)
        self.assertIsNone(medicao.deterioracao_pp)
        self.assertIn("cobertura_de_vendas_abaixo_de_95_porcento", medicao.motivos_suspensao)
        self.assertEqual(gatilho(medicao, None).acao, "inconclusivo")

    def test_denominador_zero_permanece_indefinido(self):
        medicao = diagnostico(janela_ficticia(), valor=0)
        self.assertEqual(medicao.comparacao.vendas_zero, 20)
        self.assertEqual(medicao.comparacao.rotulos_maduros, 20)
        self.assertIsNone(medicao.deterioracao_pp)
        self.assertIsNone(medicao.comparacao.candidato.wmape)
        self.assertEqual(gatilho(medicao, None).acao, "inconclusivo")

    def test_referencia_perfeita_ainda_permite_comparar_perda_por_volume(self):
        medicao = diagnostico(janela_ficticia())
        self.assertIsNone(medicao.comparacao.ganho_erro_absoluto)
        self.assertEqual(medicao.deterioracao_pp, 30)
        self.assertEqual(gatilho(medicao, None).acao, "investigar")
        no_limite = avaliar_gatilho(
            medicao, None, limite_pp=Decimal(30), responsavel="Dono",
        )
        self.assertEqual(no_limite.acao, "acompanhar")

    def test_relogios_e_confirmacao_precoce_falham(self):
        janela = janela_ficticia()
        for campos in (
            {"corte_rotulos": janela.corte_rotulos.replace(tzinfo=None)},
            {"executada_em": janela.corte_rotulos - DIA},
            {"emissao_simulada": janela.emissao_simulada + DIA},
        ):
            with self.subTest(campos=campos), self.assertRaises(ValueError):
                replace(janela, **campos)
        grade, verdade, ref, modelo = dados_ficticios(janela)
        verdade[0] = replace(verdade[0], disponivel_em=verdade[0].disponivel_em - timedelta(microseconds=1))
        with self.assertRaisesRegex(ValueError, "antes do fechamento"):
            monitorar_qualidade(janela, grade, verdade, ref, modelo)

    def test_rejeita_chaves_incompativeis_em_rotulo_previsao_e_grade(self):
        janela = janela_ficticia()
        grade, verdade, ref, modelo = dados_ficticios(janela)
        aliena = Chave(100, janela.origem, janela.origem + DIA, 1)
        outro_dia = Chave(1, janela.origem + DIA, janela.origem + 2 * DIA, 1)
        for entradas in (
            (grade, [*verdade, replace(verdade[0], chave=aliena)], ref, modelo),
            (grade, [*verdade, verdade[0]], ref, modelo),
            (grade, verdade, ref[:-1], modelo),
            (grade, verdade, ref, [replace(modelo[0], chave=aliena), *modelo[1:]]),
            ((*grade, outro_dia), verdade, ref, modelo),
        ):
            with self.subTest(entradas=entradas), self.assertRaises(ValueError):
                monitorar_qualidade(janela, *entradas)

    def test_abre_revisao_apenas_em_janelas_maduras_consecutivas_comparaveis(self):
        primeira = diagnostico(janela_ficticia())
        segunda = diagnostico(janela_ficticia(ORIGEM + 7 * DIA))
        revisao = gatilho(segunda, primeira)
        self.assertEqual(revisao.acao, "abrir_revisao")
        self.assertEqual((revisao.origem, revisao.versao, revisao.responsavel), (ORIGEM + 7 * DIA, MODELO, "Dono"))
        for alteracao in (
            {"versao": IdentidadeVersao("teste.curado.modelex", 2, "c" * 64)},
            {"referencia": IdentidadeVersao("teste.curado.sazonal", 2, "d" * 64)},
        ):
            com_mudanca = diagnostico(replace(segunda.janela, **alteracao))
            self.assertEqual(gatilho(com_mudanca, primeira).acao, "investigar")
        terceira = diagnostico(janela_ficticia(ORIGEM + 14 * DIA))
        self.assertEqual(gatilho(terceira, primeira).acao, "investigar")
        for atual, anterior in ((primeira, primeira), (primeira, segunda)):
            with self.assertRaisesRegex(ValueError, "cronológica"):
                gatilho(atual, anterior)

    def test_rejeita_resultado_anterior_avaliado_no_futuro(self):
        segunda = diagnostico(janela_ficticia(ORIGEM + 7 * DIA))
        for campos in (
            {"executada_em": segunda.janela.executada_em + DIA},
            {"corte_rotulos": segunda.janela.corte_rotulos + DIA},
        ):
            with self.subTest(campos=campos), self.assertRaisesRegex(ValueError, "cronológica"):
                anterior = diagnostico(replace(janela_ficticia(), **campos))
                gatilho(segunda, anterior)

    def test_inconclusivo_e_composicao_distinta_quebram_persistencia(self):
        janela = janela_ficticia()
        grade, verdade, ref, modelo = dados_ficticios(janela)
        segunda = diagnostico(janela_ficticia(ORIGEM + 7 * DIA))
        for ultimo in (18, 19):
            primeira = monitorar_qualidade(janela, grade, verdade[:ultimo], ref, modelo)
            self.assertEqual(gatilho(segunda, primeira).acao, "investigar")

    def test_falha_grave_registra_intervencao_independente_do_gatilho(self):
        janela = janela_ficticia()
        alerta = sinalizar_falha_grave(janela, "Duplicata na previsão", responsavel="Dono")
        self.assertEqual(alerta.acao, "intervencao_imediata")
        self.assertEqual((alerta.origem, alerta.versao, alerta.responsavel), (ORIGEM, MODELO, "Dono"))
        self.assertEqual(alerta.motivo, "Duplicata na previsão")
        with self.assertRaises(ValueError):
            sinalizar_falha_grave(janela, "", responsavel="Dono")


if __name__ == "__main__":
    unittest.main()
