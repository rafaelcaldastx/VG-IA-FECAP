"""Ensaio em memória de inferência com versão fixa, sem acesso ao catálogo."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime, time, timezone, tzinfo
from decimal import Decimal

from src.avaliar_previsoes import Chave, Previsao
from src.governanca_modelo import (
    APROVADOR_AUTORIZADO,
    DecisaoHumana,
    ManifestoModelo,
    ParecerTecnico,
    verificar_promocao,
)


@dataclass(frozen=True)
class IdentidadeVersao:
    nome_qualificado: str
    versao: int
    manifesto_sha256: str

    def __post_init__(self) -> None:
        if type(self.versao) is not int or self.versao < 1:
            raise ValueError("O número da versão fixada deve ser um inteiro positivo.")


@dataclass(frozen=True)
class VersaoEnsaio:
    manifesto: ManifestoModelo
    parecer: ParecerTecnico | None
    decisao: DecisaoHumana | None
    publicada_em: datetime


@dataclass(frozen=True)
class ModeloEnsaio:
    identidade: IdentidadeVersao
    prever: Callable[[tuple[Chave, ...]], Iterable[Previsao]]


@dataclass(frozen=True)
class LoteEnsaio:
    alias_consultado: str
    identidade: IdentidadeVersao
    emissao_utc: datetime
    previsoes: tuple[Previsao, ...]
    ajustes: int


def _validar_grade(grade: tuple[Chave, ...]) -> None:
    if not grade or any(not isinstance(chave, Chave) for chave in grade):
        raise ValueError("O lote deve ter uma grade não vazia de chaves válidas.")
    if len(grade) != len(set(grade)):
        raise ValueError("O lote contém chaves duplicadas.")
    if any(chave.origem != grade[0].origem for chave in grade):
        raise ValueError("Emita cada origem em um lote separado.")


def _valor_previsao(previsao: Previsao) -> Decimal:
    valor = previsao.valor
    if isinstance(valor, bool) or not isinstance(valor, (int, float, Decimal)):
        raise ValueError("A previsão deve ser um número finito.")
    numero = Decimal(str(valor))
    if not numero.is_finite():
        raise ValueError("A previsão deve ser um número finito.")
    return numero


def _conferir_previsoes(
    grade: tuple[Chave, ...], previsoes: Iterable[Previsao],
) -> tuple[tuple[Previsao, ...], int]:
    esperadas = set(grade)
    valores = {}
    zero = Decimal(0)
    ajustes = 0
    for previsao in previsoes:
        if not isinstance(previsao, Previsao) or not isinstance(previsao.chave, Chave):
            raise ValueError("O preditor deve devolver previsões com chaves válidas.")
        if previsao.chave not in esperadas:
            raise ValueError("O preditor devolveu uma chave fora da grade.")
        if previsao.chave in valores:
            raise ValueError("O preditor devolveu uma chave duplicada.")
        valor = _valor_previsao(previsao)
        ajustes += valor < zero
        valores[previsao.chave] = max(zero, valor)
    if len(valores) != len(grade):
        raise ValueError("Faltam previsões para a grade do lote.")
    return tuple(Previsao(chave, valores[chave]) for chave in grade), ajustes


def executar_lote_ensaio(
    grade: Iterable[Chave],
    *,
    alias: str,
    emissao_em: datetime,
    zona_civil: tzinfo,
    resolver_alias: Callable[[str], VersaoEnsaio | None],
    carregar_versao: Callable[[IdentidadeVersao], ModeloEnsaio],
) -> LoteEnsaio:
    """Confere provas fictícias e carrega a versão uma vez, pelo número e digest.

    O chamador controla os estados do apontador em memória. A função não altera
    o alias e só devolve o lote após conferir todas as previsões.
    """
    chaves = tuple(grade)
    _validar_grade(chaves)
    if not isinstance(alias, str) or not alias or alias.strip() != alias or not alias.isprintable():
        raise ValueError("Informe o alias do ensaio.")
    if not isinstance(emissao_em, datetime) or emissao_em.utcoffset() is None:
        raise ValueError("A emissão deve incluir data, hora e fuso.")
    if not isinstance(zona_civil, tzinfo):
        raise ValueError("Informe explicitamente o fuso civil do lote.")
    emissao_utc = emissao_em.astimezone(timezone.utc)
    primeiro_alvo = min(chave.data_alvo for chave in chaves)
    inicio_alvo = datetime.combine(primeiro_alvo, time.min, tzinfo=zona_civil)
    if inicio_alvo.utcoffset() is None:
        raise ValueError("O fuso civil deve identificar o horário do primeiro alvo.")
    if emissao_utc >= inicio_alvo.astimezone(timezone.utc):
        raise ValueError("A emissão deve ocorrer antes do início do primeiro alvo.")
    if emissao_utc.astimezone(zona_civil).date() != chaves[0].origem:
        raise ValueError("Emita o lote no dia da origem na zona civil informada.")

    resolvida = resolver_alias(alias)
    if resolvida is None:
        raise ValueError("Alias ausente no ensaio.")
    if not isinstance(resolvida, VersaoEnsaio):
        raise ValueError("O alias não resolveu uma versão válida para o ensaio.")
    politica = verificar_promocao(
        resolvida.manifesto, resolvida.parecer, resolvida.decisao,
        publicacao_em=resolvida.publicada_em, emissao_em=emissao_utc, inicio_alvo=inicio_alvo,
    )
    if not politica.permite:
        raise ValueError("Versão inelegível no ensaio. " + " ".join(politica.motivos))
    manifesto = resolvida.manifesto
    identidade = IdentidadeVersao(
        manifesto.nome_qualificado.strip().lower(), manifesto.versao, manifesto.digest(),
    )
    modelo = carregar_versao(identidade)
    if not isinstance(modelo, ModeloEnsaio) or modelo.identidade != identidade or not callable(modelo.prever):
        raise ValueError("O modelo carregado é incompatível com a versão fixada.")
    previsoes, ajustes = _conferir_previsoes(chaves, modelo.prever(chaves))
    return LoteEnsaio(alias, identidade, emissao_utc, previsoes, ajustes)


@dataclass(frozen=True)
class AutorizacaoRetorno:
    alias: str
    atual: IdentidadeVersao
    destino: IdentidadeVersao
    responsavel: str
    evidencia: str
    autorizada_em: datetime


def executar_retorno_ensaio(
    anterior: LoteEnsaio,
    atual: LoteEnsaio,
    autorizacao: AutorizacaoRetorno | None,
    *,
    emissao_em: datetime,
    zona_civil: tzinfo,
    resolver_alias: Callable[[str], VersaoEnsaio | None],
    carregar_versao: Callable[[IdentidadeVersao], ModeloEnsaio],
) -> LoteEnsaio:
    """Valida autorização da transição e confere o retorno determinístico em memória."""
    if not isinstance(autorizacao, AutorizacaoRetorno):
        raise ValueError("Falta autorização específica do retorno no ensaio.")
    if not (
        anterior.alias_consultado == atual.alias_consultado == autorizacao.alias
        and anterior.identidade == autorizacao.destino
        and atual.identidade == autorizacao.atual
        and anterior.identidade.nome_qualificado == atual.identidade.nome_qualificado
        and anterior.identidade.versao != atual.identidade.versao
    ):
        raise ValueError("A autorização não corresponde ao alias e às versões do retorno.")
    if (
        not isinstance(autorizacao.responsavel, str)
        or autorizacao.responsavel.strip().lower() != APROVADOR_AUTORIZADO
        or not isinstance(autorizacao.evidencia, str)
        or not autorizacao.evidencia.strip()
    ):
        raise ValueError("Identifique o aprovador autorizado e a evidência do retorno.")
    instante = autorizacao.autorizada_em
    if not isinstance(instante, datetime) or instante.utcoffset() is None:
        raise ValueError("A autorização do retorno deve incluir data, hora e fuso.")
    instante_utc = instante.astimezone(timezone.utc)
    if not anterior.emissao_utc < atual.emissao_utc < instante_utc:
        raise ValueError("A autorização do retorno deve suceder os lotes anteriores.")
    grade = tuple(p.chave for p in anterior.previsoes)
    if grade != tuple(p.chave for p in atual.previsoes):
        raise ValueError("Os lotes de referência devem usar a mesma grade na mesma ordem.")

    def resolver_retorno(alias: str) -> VersaoEnsaio:
        versao = resolver_alias(alias)
        if not isinstance(versao, VersaoEnsaio):
            raise ValueError("Alias sem uma versão válida no retorno.")
        manifesto = versao.manifesto
        identidade = IdentidadeVersao(
            manifesto.nome_qualificado.strip().lower(), manifesto.versao, manifesto.digest(),
        )
        if identidade != autorizacao.destino:
            raise ValueError("O alias não aponta para a versão autorizada de retorno.")
        publicada = versao.publicada_em
        if not isinstance(publicada, datetime) or publicada.utcoffset() is None:
            raise ValueError("A publicação do retorno deve incluir data, hora e fuso.")
        if instante_utc >= publicada.astimezone(timezone.utc):
            raise ValueError("A autorização do retorno deve preceder a publicação.")
        return versao

    lote = executar_lote_ensaio(
        grade, alias=autorizacao.alias, emissao_em=emissao_em, zona_civil=zona_civil,
        resolver_alias=resolver_retorno, carregar_versao=carregar_versao,
    )
    if lote.previsoes != anterior.previsoes:
        raise ValueError("O retorno não reproduziu as previsões de referência do ensaio.")
    return lote
