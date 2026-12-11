"""Confere a documentação de uma versão e a política local de promoção."""

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone

APROVADOR_AUTORIZADO = "github:rafaelcaldastx"

_NOME_QUALIFICADO = re.compile(r"[a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]*){2}")
_IDENTIDADE = re.compile(r"github:[a-z0-9]+(?:-[a-z0-9]+)*")
_SHA256 = re.compile(r"[a-f0-9]{64}")
_COMMIT = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")
_RUN_ID = re.compile(r"[a-f0-9]{32}")


def _texto(valor: str, campo: str) -> str:
    if not isinstance(valor, str) or not valor.strip() or any(
        not caractere.isprintable() for caractere in valor
    ):
        raise ValueError(f"{campo} deve conter texto válido.")
    return valor.strip()


def _formato(valor: str, padrao: re.Pattern[str], campo: str) -> str:
    normalizado = _texto(valor, campo).lower()
    if not padrao.fullmatch(normalizado):
        raise ValueError(f"Formato inválido para {campo}.")
    return normalizado


def _identidade(valor: str) -> str:
    identidade = _formato(valor, _IDENTIDADE, "identidade GitHub")
    if len(identidade.removeprefix("github:")) > 39:
        raise ValueError("Identidade GitHub excede o tamanho de login.")
    return identidade


def _utc(valor: datetime, campo: str) -> datetime:
    if not isinstance(valor, datetime) or valor.utcoffset() is None:
        raise ValueError(f"{campo} deve incluir data, hora e fuso.")
    try:
        return valor.astimezone(timezone.utc)
    except (OverflowError, ValueError) as erro:
        raise ValueError(f"{campo} está fora do intervalo representável em UTC.") from erro


@dataclass(frozen=True)
class CampoAssinatura:
    nome: str
    tipo: str
    anulavel: bool


@dataclass(frozen=True)
class VersaoDelta:
    tabela: str
    versao: int


def _assinatura(
    campos: tuple[CampoAssinatura, ...], lado: str,
) -> list[dict[str, str | bool]]:
    if not isinstance(campos, tuple) or not campos:
        raise ValueError(f"A assinatura deve declarar os campos de {lado}.")
    resultado = []
    nomes = set()
    for campo in campos:
        if not isinstance(campo, CampoAssinatura) or type(campo.anulavel) is not bool:
            raise ValueError(f"Campo inválido na assinatura de {lado}.")
        nome = _texto(campo.nome, f"nome do campo de {lado}")
        if nome in nomes:
            raise ValueError(f"Campo repetido na assinatura de {lado}.")
        nomes.add(nome)
        resultado.append({
            "nome": nome,
            "tipo": _texto(campo.tipo, f"tipo do campo de {lado}"),
            "anulavel": campo.anulavel,
        })
    return resultado


def _fontes(fontes: tuple[VersaoDelta, ...]) -> list[dict[str, str | int]]:
    if not isinstance(fontes, tuple) or not fontes:
        raise ValueError("Informe os conjuntos de origem com suas versões Delta.")
    pares = set()
    for fonte in fontes:
        if not isinstance(fonte, VersaoDelta) or type(fonte.versao) is not int or fonte.versao < 0:
            raise ValueError("A versão Delta deve ser um inteiro não negativo.")
        chave = (_formato(fonte.tabela, _NOME_QUALIFICADO, "tabela Delta"), fonte.versao)
        if chave in pares:
            raise ValueError("Referência Delta repetida.")
        pares.add(chave)
    return [{"tabela": tabela, "versao": versao} for tabela, versao in sorted(pares)]


@dataclass(frozen=True)
class ManifestoModelo:
    nome_qualificado: str
    versao: int
    run_id: str
    entradas: tuple[CampoAssinatura, ...]
    saidas: tuple[CampoAssinatura, ...]
    fontes: tuple[VersaoDelta, ...]
    commit: str
    ambiente: str
    dependencias_sha256: str
    artefato_caminho: str
    artefato_sha256: str
    desenvolvedores: tuple[str, ...]
    avaliado_em: datetime
    registrado_em: datetime
    evidencia_avaliacao: str

    def json_canonico(self) -> str:
        """Valida e serializa os campos usados como vínculo documental."""
        if type(self.versao) is not int or self.versao < 1:
            raise ValueError("A versão registrada deve ser um inteiro positivo.")
        if not isinstance(self.desenvolvedores, tuple) or not self.desenvolvedores:
            raise ValueError("Identifique os desenvolvedores da versão.")
        desenvolvedores = sorted(_identidade(pessoa) for pessoa in self.desenvolvedores)
        if len(set(desenvolvedores)) != len(desenvolvedores):
            raise ValueError("Identidade de desenvolvedor repetida.")
        dados = {
            "schema": 1,
            "nome_qualificado": _formato(self.nome_qualificado, _NOME_QUALIFICADO, "nome do modelo"),
            "versao": self.versao,
            "run_id": _formato(self.run_id, _RUN_ID, "run_id"),
            "entradas": _assinatura(self.entradas, "entrada"),
            "saidas": _assinatura(self.saidas, "saída"),
            "fontes": _fontes(self.fontes),
            "commit": _formato(self.commit, _COMMIT, "commit completo"),
            "ambiente": _texto(self.ambiente, "ambiente"),
            "dependencias_sha256": _formato(self.dependencias_sha256, _SHA256, "SHA das dependências"),
            "artefato_caminho": _texto(self.artefato_caminho, "caminho do artefato"),
            "artefato_sha256": _formato(self.artefato_sha256, _SHA256, "SHA do artefato"),
            "desenvolvedores": desenvolvedores,
            "avaliado_em": _utc(self.avaliado_em, "avaliação").isoformat(),
            "registrado_em": _utc(self.registrado_em, "registro").isoformat(),
            "evidencia_avaliacao": _texto(self.evidencia_avaliacao, "evidência da avaliação"),
        }
        return json.dumps(dados, sort_keys=True, ensure_ascii=False, separators=(",", ":"))

    def digest(self) -> str:
        return hashlib.sha256(self.json_canonico().encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ParecerTecnico:
    manifesto_sha256: str
    revisor: str
    favoravel: bool
    evidencia: str
    emitido_em: datetime


@dataclass(frozen=True)
class DecisaoHumana:
    manifesto_sha256: str
    aprovador: str
    resultado: str
    evidencia: str
    decidida_em: datetime


@dataclass(frozen=True)
class ResultadoPolitica:
    permite: bool
    motivos: tuple[str, ...]


def _validar_parecer(
    parecer: ParecerTecnico, digest: str, desenvolvedores: set[str],
) -> datetime:
    if _formato(parecer.manifesto_sha256, _SHA256, "digest do parecer") != digest:
        raise ValueError("O parecer é de outro manifesto.")
    if _identidade(parecer.revisor) in desenvolvedores:
        raise ValueError("O parecer técnico deve ser independente do desenvolvimento.")
    if parecer.favoravel is not True:
        raise ValueError("O parecer técnico precisa ser favorável.")
    _texto(parecer.evidencia, "evidência do parecer")
    return _utc(parecer.emitido_em, "parecer")


def _validar_decisao(
    decisao: DecisaoHumana, digest: str, desenvolvedores: set[str],
) -> datetime:
    if _formato(decisao.manifesto_sha256, _SHA256, "digest da decisão") != digest:
        raise ValueError("A decisão é de outro manifesto.")
    aprovador = _identidade(decisao.aprovador)
    if aprovador in desenvolvedores:
        raise ValueError("A autoaprovação é proibida.")
    if aprovador != APROVADOR_AUTORIZADO:
        raise ValueError("A promoção exige decisão do aprovador autorizado.")
    if decisao.resultado != "aprovado":
        raise ValueError("A decisão humana deve aprovar a promoção explicitamente.")
    _texto(decisao.evidencia, "evidência da decisão")
    return _utc(decisao.decidida_em, "decisão")


def verificar_promocao(
    manifesto: ManifestoModelo | None,
    parecer: ParecerTecnico | None,
    decisao: DecisaoHumana | None,
    *,
    publicacao_em: datetime,
    emissao_em: datetime,
    inicio_alvo: datetime,
) -> ResultadoPolitica:
    """Avalia coerência documental. Não autentica evidências ou altera aliases."""
    try:
        if not isinstance(manifesto, ManifestoModelo):
            raise ValueError("Falta um manifesto válido.")
        digest = manifesto.digest()
        desenvolvedores = {_identidade(pessoa) for pessoa in manifesto.desenvolvedores}
        if not isinstance(parecer, ParecerTecnico):
            raise ValueError("Falta parecer técnico.")
        instante_parecer = _validar_parecer(parecer, digest, desenvolvedores)
        if not isinstance(decisao, DecisaoHumana):
            raise ValueError("Falta decisão humana.")
        instante_decisao = _validar_decisao(decisao, digest, desenvolvedores)
        instante_publicacao = _utc(publicacao_em, "publicação")
        instante_emissao = _utc(emissao_em, "emissão")
        instante_alvo = _utc(inicio_alvo, "início do alvo")
        instante_avaliacao = _utc(manifesto.avaliado_em, "avaliação")
        instante_registro = _utc(manifesto.registrado_em, "registro")
        if not (
            instante_avaliacao < instante_registro < instante_parecer < instante_decisao
            < instante_publicacao < instante_emissao < instante_alvo
        ):
            raise ValueError("A cronologia de registro, avaliação e promoção é inválida.")
    except ValueError as erro:
        return ResultadoPolitica(False, (str(erro),))
    return ResultadoPolitica(True, ())
