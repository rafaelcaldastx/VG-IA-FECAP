"""Microcasos de governança, com identidades e evidências fictícias de teste."""

import hashlib
import json
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from src.governanca_modelo import (
    APROVADOR_AUTORIZADO,
    CampoAssinatura,
    DecisaoHumana,
    ManifestoModelo,
    ParecerTecnico,
    VersaoDelta,
    verificar_promocao,
)


class GovernancaModeloTest(unittest.TestCase):
    def setUp(self):
        self.inicio = datetime(2025, 4, 2, 10, tzinfo=timezone.utc)
        self.manifesto = ManifestoModelo(
            nome_qualificado="teste.curado.previsao",
            versao=3,
            run_id="a" * 32,
            entradas=(
                CampoAssinatura("horizonte", "long", False),
                CampoAssinatura("venda_lag_49", "long", True),
            ),
            saidas=(CampoAssinatura("valor_previsto", "double", False),),
            fontes=(VersaoDelta("teste.curado.abt", 0), VersaoDelta("teste.curado.treino", 2)),
            commit="b" * 40,
            ambiente="Runtime fictício • Python 3.12",
            dependencias_sha256="c" * 64,
            artefato_caminho="modelo",
            artefato_sha256="d" * 64,
            desenvolvedores=("github:desenvolvedor-teste", "github:colaborador-teste"),
            avaliado_em=self.hora(1),
            registrado_em=self.hora(2),
            evidencia_avaliacao="avaliacao-ficticia-03",
        )
        self.parecer = ParecerTecnico(
            self.manifesto.digest(), "github:revisor-teste", True, "parecer-ficticio-03", self.hora(3)
        )
        self.decisao = DecisaoHumana(
            self.manifesto.digest(), APROVADOR_AUTORIZADO, "aprovado", "decisao-ficticia-03", self.hora(4)
        )

    def hora(self, horas):
        return self.inicio + timedelta(hours=horas)

    def consultar(self, **alteracoes):
        argumentos = {
            "manifesto": self.manifesto,
            "parecer": self.parecer,
            "decisao": self.decisao,
            "publicacao_em": self.hora(5),
            "emissao_em": self.hora(6),
            "inicio_alvo": self.hora(8),
        }
        return verificar_promocao(**(argumentos | alteracoes))

    def confirmar_bloqueio(self, trecho, **alteracoes):
        resultado = self.consultar(**alteracoes)
        self.assertFalse(resultado.permite)
        self.assertTrue(any(trecho in motivo for motivo in resultado.motivos), resultado)

    def test_manifesto_serializa_com_digest_estavel_e_fonte_delta_zero(self):
        payload = self.manifesto.json_canonico()
        self.assertEqual(hashlib.sha256(payload.encode("utf-8")).hexdigest(), self.manifesto.digest())
        dados = json.loads(payload)
        self.assertEqual(dados["fontes"][0], {"tabela": "teste.curado.abt", "versao": 0})
        variante = replace(
            self.manifesto,
            fontes=self.manifesto.fontes[::-1],
            desenvolvedores=tuple(pessoa.upper() for pessoa in self.manifesto.desenvolvedores[::-1]),
            registrado_em=self.manifesto.registrado_em.astimezone(timezone(timedelta(hours=-3))),
        )
        self.assertEqual(variante.json_canonico(), payload)
        self.assertNotEqual(
            replace(self.manifesto, entradas=self.manifesto.entradas[::-1]).digest(),
            self.manifesto.digest(),
        )

    def test_manifestos_incompletos_ou_com_identidade_mutavel_falham(self):
        casos = (
            {"nome_qualificado": "teste.curado"},
            {"versao": "champion"},
            {"versao": True},
            {"versao": 0},
            {"run_id": ""},
            {"entradas": ()},
            {"saidas": ()},
            {"saidas": (CampoAssinatura("previsto", "", False),)},
            {"entradas": self.manifesto.entradas * 2},
            {"fontes": ()},
            {"fontes": (VersaoDelta("teste.curado.abt", None),)},
            {"fontes": (VersaoDelta("teste.curado.abt", -1),)},
            {"fontes": self.manifesto.fontes * 2},
            {"commit": "abcdef0"},
            {"ambiente": " "},
            {"dependencias_sha256": ""},
            {"artefato_sha256": ""},
            {"artefato_caminho": ""},
            {"desenvolvedores": ()},
            {"desenvolvedores": ("desenvolvedor-teste",)},
            {"evidencia_avaliacao": ""},
        )
        for campos in casos:
            with self.subTest(campos=campos), self.assertRaises(ValueError):
                replace(self.manifesto, **campos).digest()

    def test_resultado_favoravel_so_para_documentos_coerentes(self):
        resultado = self.consultar(
            decisao=replace(self.decisao, aprovador=APROVADOR_AUTORIZADO.upper()),
            publicacao_em=self.hora(5).astimezone(timezone(timedelta(hours=-3))),
        )
        self.assertTrue(resultado.permite)
        self.assertEqual(resultado.motivos, ())

    def test_ausencia_de_manifesto_parecer_ou_decisao_bloqueia(self):
        self.confirmar_bloqueio("manifesto válido", manifesto=None)
        self.confirmar_bloqueio("manifesto válido", manifesto={})
        self.confirmar_bloqueio("parecer técnico", parecer=None)
        self.confirmar_bloqueio("decisão humana", decisao=None)

    def test_qualquer_alteracao_de_versao_run_ou_conteudo_exige_novos_vinculos(self):
        for campos in ({"versao": 4}, {"run_id": "f" * 32}, {"ambiente": "Ambiente atualizado"}):
            with self.subTest(campos=campos):
                outro = replace(self.manifesto, **campos)
                self.confirmar_bloqueio("parecer é de outro manifesto", manifesto=outro)
                self.confirmar_bloqueio(
                    "decisão é de outro manifesto",
                    manifesto=outro,
                    parecer=replace(self.parecer, manifesto_sha256=outro.digest()),
                )

    def test_reprovacao_adiamento_e_evidencias_vazias_bloqueiam(self):
        self.confirmar_bloqueio("favorável", parecer=replace(self.parecer, favoravel=False))
        self.confirmar_bloqueio("favorável", parecer=replace(self.parecer, favoravel=1))
        self.confirmar_bloqueio("evidência", parecer=replace(self.parecer, evidencia=" "))
        self.confirmar_bloqueio("evidência", decisao=replace(self.decisao, evidencia=""))
        for resultado in ("rejeitado", "adiado", ""):
            with self.subTest(resultado=resultado):
                self.confirmar_bloqueio(
                    "aprovar", decisao=replace(self.decisao, resultado=resultado)
                )

    def test_papeis_inapropriados_e_autoaprovacao_bloqueiam(self):
        self.confirmar_bloqueio(
            "independente",
            parecer=replace(self.parecer, revisor="GITHUB:COLABORADOR-TESTE"),
        )
        self.confirmar_bloqueio(
            "aprovador autorizado", decisao=replace(self.decisao, aprovador="github:outra-pessoa")
        )
        autor = replace(
            self.manifesto, desenvolvedores=(APROVADOR_AUTORIZADO.upper(), "github:colaborador-teste")
        )
        self.confirmar_bloqueio(
            "autoaprovação",
            manifesto=autor,
            parecer=replace(self.parecer, manifesto_sha256=autor.digest()),
            decisao=replace(self.decisao, manifesto_sha256=autor.digest()),
        )

    def test_cronologia_bloqueia_parecer_antecipado_e_decisao_tardia(self):
        self.confirmar_bloqueio(
            "cronologia", parecer=replace(self.parecer, emitido_em=self.hora(2))
        )
        self.confirmar_bloqueio("cronologia", decisao=replace(self.decisao, decidida_em=self.hora(3)))
        self.confirmar_bloqueio("cronologia", decisao=replace(self.decisao, decidida_em=self.hora(7)))
        self.confirmar_bloqueio("cronologia", publicacao_em=self.hora(4))
        self.confirmar_bloqueio("cronologia", emissao_em=self.hora(4))
        self.confirmar_bloqueio("cronologia", emissao_em=self.hora(5))
        self.confirmar_bloqueio("cronologia", inicio_alvo=self.hora(6))
        self.confirmar_bloqueio("cronologia", inicio_alvo=self.hora(5))
        # A aparência local é posterior ao parecer, mas o instante UTC é anterior.
        offset = timezone(timedelta(hours=3))
        self.confirmar_bloqueio(
            "cronologia", decisao=replace(self.decisao, decidida_em=self.hora(4).replace(tzinfo=offset))
        )

    def test_registro_exige_avaliacao_anterior_mesmo_com_digest_reemitido(self):
        for horario in (self.hora(0), self.manifesto.avaliado_em):
            with self.subTest(horario=horario):
                modelo = replace(self.manifesto, registrado_em=horario)
                digest = modelo.digest()
                self.confirmar_bloqueio(
                    "cronologia", manifesto=modelo,
                    parecer=replace(self.parecer, manifesto_sha256=digest),
                    decisao=replace(self.decisao, manifesto_sha256=digest),
                )

    def test_horarios_sem_fuso_bloqueiam_em_cada_referencia(self):
        sem_fuso = self.inicio.replace(tzinfo=None)
        for campo in ("avaliado_em", "registrado_em"):
            with self.subTest(campo=campo):
                self.confirmar_bloqueio(
                    "fuso", manifesto=replace(self.manifesto, **{campo: sem_fuso})
                )
        self.confirmar_bloqueio("fuso", parecer=replace(self.parecer, emitido_em=sem_fuso))
        self.confirmar_bloqueio("fuso", decisao=replace(self.decisao, decidida_em=sem_fuso))
        self.confirmar_bloqueio("fuso", publicacao_em=sem_fuso)
        self.confirmar_bloqueio("fuso", emissao_em=sem_fuso)
        self.confirmar_bloqueio("fuso", inicio_alvo=sem_fuso)
