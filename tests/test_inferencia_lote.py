"""Microcasos fictícios de lote, mudança de apontador e retorno de versão."""

import unittest
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import Mock

from src.avaliar_previsoes import Chave, Previsao
from src.governanca_modelo import (
    APROVADOR_AUTORIZADO,
    CampoAssinatura,
    DecisaoHumana,
    ManifestoModelo,
    ParecerTecnico,
    VersaoDelta,
)
from src.inferencia_lote import (
    AutorizacaoRetorno,
    IdentidadeVersao,
    ModeloEnsaio,
    VersaoEnsaio,
    executar_lote_ensaio,
    executar_retorno_ensaio,
)

ORIGEM = date(2025, 4, 2)
DIA = timedelta(days=1)
ZONA_CIVIL = timezone(timedelta(hours=-3))
ALIAS = "ensaio"


def horario(hora):
    return datetime(2025, 4, 2, hora, tzinfo=timezone.utc)


def versao_ficticia(numero, decisao_hora, publicacao_hora):
    manifesto = ManifestoModelo(
        nome_qualificado="teste.curado.previsao",
        versao=numero,
        run_id=f"{numero:032x}",
        entradas=(CampoAssinatura("horizonte", "long", False),),
        saidas=(CampoAssinatura("valor_previsto", "double", False),),
        fontes=(VersaoDelta("teste.curado.abt", 1),),
        commit="b" * 40,
        ambiente="Ambiente fictício",
        dependencias_sha256="c" * 64,
        artefato_caminho="modelo-de-ensaio",
        artefato_sha256=f"{numero:064x}",
        desenvolvedores=("github:desenvolvedor-teste",),
        avaliado_em=horario(8),
        registrado_em=horario(9),
        evidencia_avaliacao="avaliacao-ficticia",
    )
    digest = manifesto.digest()
    return VersaoEnsaio(
        manifesto,
        ParecerTecnico(digest, "github:revisor-teste", True, "parecer-ficticio", horario(10)),
        DecisaoHumana(digest, APROVADOR_AUTORIZADO, "aprovado", "decisao-ficticia", horario(decisao_hora)),
        horario(publicacao_hora),
    )


class InferenciaLoteTest(unittest.TestCase):
    def setUp(self):
        self.grade = (Chave(1, ORIGEM, ORIGEM + DIA, 1), Chave(2, ORIGEM, ORIGEM + 2 * DIA, 2))
        self.a = versao_ficticia(1, 11, 12)
        self.b = versao_ficticia(2, 14, 15)
        self.resolver = Mock(return_value=self.a)
        self.carregar = Mock(side_effect=self.carregador_ficticio)

    @staticmethod
    def carregador_ficticio(identidade):
        return ModeloEnsaio(
            identidade, lambda grade: (
                Previsao(chave, identidade.versao * 10 + chave.horizonte)
                for chave in reversed(grade)
            ),
        )

    def executar(self, **alteracoes):
        parametros = {
            "grade": self.grade,
            "alias": ALIAS,
            "emissao_em": horario(13),
            "zona_civil": ZONA_CIVIL,
            "resolver_alias": self.resolver,
            "carregar_versao": self.carregar,
        }
        return executar_lote_ensaio(**(parametros | alteracoes))

    def test_alteracao_do_alias_durante_carregamento_nao_muda_a_versao(self):
        def carregar_e_trocar(identidade):
            self.resolver.return_value = self.b
            return self.carregador_ficticio(identidade)

        self.carregar.side_effect = carregar_e_trocar
        resultado = self.executar()
        fixada = IdentidadeVersao(self.a.manifesto.nome_qualificado, 1, self.a.manifesto.digest())
        self.resolver.assert_called_once_with(ALIAS)
        self.carregar.assert_called_once_with(fixada)
        self.assertEqual(resultado.identidade, fixada)
        self.assertEqual(resultado.alias_consultado, ALIAS)
        self.assertEqual(resultado.emissao_utc, horario(13))
        self.assertEqual(resultado.previsoes, tuple(
            Previsao(chave, Decimal(valor)) for chave, valor in zip(self.grade, (11, 12))
        ))

    def test_retorno_a_b_a_reproduz_as_previsoes_da_versao_anterior(self):
        primeiro = self.executar()
        self.resolver.return_value = self.b
        segundo = self.executar(emissao_em=horario(16))
        # A aprovação de A permanece, com autorização separada para B → A.
        self.resolver.return_value = replace(self.a, publicada_em=horario(18))
        autorizacao = AutorizacaoRetorno(
            ALIAS, segundo.identidade, primeiro.identidade,
            APROVADOR_AUTORIZADO, "autorizacao-ficticia-de-retorno", horario(17),
        )
        terceiro = executar_retorno_ensaio(
            primeiro, segundo, autorizacao, emissao_em=horario(19),
            zona_civil=ZONA_CIVIL, resolver_alias=self.resolver, carregar_versao=self.carregar,
        )
        self.assertEqual([lote.identidade.versao for lote in (primeiro, segundo, terceiro)], [1, 2, 1])
        self.assertNotEqual(primeiro.previsoes, segundo.previsoes)
        self.assertEqual(primeiro.previsoes, terceiro.previsoes)
        self.assertEqual(primeiro.identidade, terceiro.identidade)
        self.assertEqual(self.resolver.call_count, 3)
        self.assertEqual(self.carregar.call_count, 3)

    def test_retorno_exige_autorizacao_propria_e_compativel(self):
        primeiro = self.executar()
        self.resolver.return_value = self.b
        segundo = self.executar(emissao_em=horario(16))
        self.resolver.return_value = replace(self.a, publicada_em=horario(18))
        autorizacao = AutorizacaoRetorno(
            ALIAS, segundo.identidade, primeiro.identidade,
            APROVADOR_AUTORIZADO, "autorizacao-ficticia-de-retorno", horario(17),
        )
        for prova, erro in (
            (None, "autorização específica"),
            (replace(autorizacao, destino=segundo.identidade), "versões"),
            (replace(autorizacao, alias="outro"), "alias"),
            (replace(autorizacao, autorizada_em=horario(18)), "preceder a publicação"),
            (replace(autorizacao, evidencia=" "), "evidência"),
        ):
            with self.subTest(prova=prova), self.assertRaisesRegex(ValueError, erro):
                executar_retorno_ensaio(
                    primeiro, segundo, prova, emissao_em=horario(19), zona_civil=ZONA_CIVIL,
                    resolver_alias=self.resolver, carregar_versao=self.carregar,
                )
        self.assertEqual(self.carregar.call_count, 2)

    def test_alias_ausente_nao_carrega_modelo(self):
        self.resolver.return_value = None
        with self.assertRaisesRegex(ValueError, "Alias ausente"):
            self.executar()
        self.carregar.assert_not_called()

    def test_retorno_sem_prova_ou_para_digest_de_outra_versao_bloqueia(self):
        provas = (
            (replace(self.a, decisao=None), "Falta decisão"),
            (replace(self.a, decisao=self.b.decisao), "outro manifesto"),
            (replace(self.a, parecer=None), "Falta parecer"),
            (replace(self.a, decisao=replace(self.a.decisao, resultado="rejeitado")), "explicitamente"),
        )
        for versao, mensagem in provas:
            with self.subTest(mensagem=mensagem):
                self.resolver.return_value = versao
                with self.assertRaisesRegex(ValueError, mensagem):
                    self.executar()
        self.carregar.assert_not_called()

    def test_decisao_tardia_bloqueia_mesmo_se_a_publicacao_foi_informada(self):
        self.resolver.return_value = replace(
            self.a, decisao=replace(self.a.decisao, decidida_em=horario(14)),
        )
        with self.assertRaisesRegex(ValueError, "cronologia"):
            self.executar()
        self.carregar.assert_not_called()

    def test_fuso_civil_e_fronteira_do_primeiro_alvo(self):
        ultimo = datetime(2025, 4, 3, 2, 59, 59, 999999, tzinfo=timezone.utc)
        self.assertEqual(self.executar(emissao_em=ultimo).emissao_utc, ultimo)
        casos = (
            ({"emissao_em": ultimo + timedelta(microseconds=1)}, "antes do início"),
            ({"emissao_em": ultimo + timedelta(seconds=1)}, "antes do início"),
            ({"emissao_em": horario(1)}, "dia da origem"),
            ({"emissao_em": horario(13).replace(tzinfo=None)}, "fuso"),
            ({"zona_civil": None}, "fuso civil"),
        )
        for mudancas, mensagem in casos:
            with self.subTest(mensagem=mensagem), self.assertRaisesRegex(ValueError, mensagem):
                self.executar(**mudancas)
        self.resolver.assert_called_once()

    def test_grade_vazia_duplicada_ou_com_origens_misturadas_bloqueia(self):
        outra_origem = Chave(1, ORIGEM + DIA, ORIGEM + 2 * DIA, 1)
        for grade, mensagem in (
            ((), "não vazia"),
            ((self.grade[0],) * 2, "duplicadas"),
            ((self.grade[0], outra_origem), "origem"),
        ):
            with self.subTest(mensagem=mensagem), self.assertRaisesRegex(ValueError, mensagem):
                self.executar(grade=grade)
        self.resolver.assert_not_called()

    def test_identidade_nao_aceita_booleano_como_numero_de_versao(self):
        for numero in (True, 1.0, 0):
            with self.subTest(numero=numero), self.assertRaisesRegex(ValueError, "inteiro positivo"):
                IdentidadeVersao(self.a.manifesto.nome_qualificado, numero, self.a.manifesto.digest())

    def test_carregamento_incompativel_ou_com_erro_nao_tenta_outro_modelo(self):
        identidade_b = IdentidadeVersao(self.b.manifesto.nome_qualificado, 2, self.b.manifesto.digest())
        self.carregar.side_effect = None
        self.carregar.return_value = self.carregador_ficticio(identidade_b)
        with self.assertRaisesRegex(ValueError, "incompatível"):
            self.executar()
        self.carregar.assert_called_once()
        self.carregar.reset_mock()
        self.carregar.side_effect = RuntimeError("versão indisponível")
        with self.assertRaisesRegex(RuntimeError, "indisponível"):
            self.executar()
        self.carregar.assert_called_once()

    def test_validacao_da_grade_prevista_e_clip_de_negativos(self):
        def usar_previsoes(previsoes):
            self.carregar.side_effect = lambda identidade: ModeloEnsaio(
                identidade, lambda _: iter(previsoes),
            )

        primeira, segunda = self.grade
        usar_previsoes([Previsao(segunda, 5), Previsao(primeira, -3)])
        resultado = self.executar()
        self.assertEqual(resultado.previsoes, (Previsao(primeira, 0), Previsao(segunda, 5)))
        self.assertEqual(resultado.ajustes, 1)
        casos = (
            ([Previsao(primeira, 1)], "Faltam"),
            ([Previsao(primeira, 1)] * 2, "duplicada"),
            ([Previsao(primeira, 1), Previsao(Chave(3, ORIGEM, ORIGEM + DIA, 1), 2)], "fora da grade"),
        )
        for previsoes, mensagem in casos:
            usar_previsoes(previsoes)
            with self.subTest(mensagem=mensagem), self.assertRaisesRegex(ValueError, mensagem):
                self.executar()
        for valor in (True, float("inf"), Decimal("NaN"), "2"):
            usar_previsoes([Previsao(primeira, 1), Previsao(segunda, valor)])
            with self.subTest(valor=valor), self.assertRaisesRegex(ValueError, "finito"):
                self.executar()


if __name__ == "__main__":
    unittest.main()
