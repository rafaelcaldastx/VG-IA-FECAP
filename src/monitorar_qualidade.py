"""Qualidade pareada e abertura de revisão, com apoio do OpenAI Codex."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone, tzinfo
from decimal import Decimal, localcontext

from src.avaliar_previsoes import Chave, Comparacao, Numero, Previsao, Venda, avaliar_painel
from src.calendario_rossmann import PISO_PERCENTUAL
from src.inferencia_lote import IdentidadeVersao

Composicao = frozenset[tuple[int, int, int]]


def _utc(valor: datetime) -> datetime:
    if not isinstance(valor, datetime) or valor.utcoffset() is None:
        raise ValueError("Informe data e hora com fuso.")
    return valor.astimezone(timezone.utc)


def _inicio(dia: date, zona: tzinfo) -> datetime:
    return _utc(datetime.combine(dia, time.min, tzinfo=zona))


@dataclass(frozen=True)
class JanelaQualidade:
    origem: date
    versao: IdentidadeVersao
    referencia: IdentidadeVersao
    emissao_simulada: datetime
    executada_em: datetime
    corte_rotulos: datetime
    zona_civil: tzinfo

    def __post_init__(self) -> None:
        if type(self.origem) is not date or not isinstance(self.zona_civil, tzinfo):
            raise ValueError("Informe a origem e a zona civil.")
        if not isinstance(self.versao, IdentidadeVersao) or not isinstance(
            self.referencia, IdentidadeVersao
        ):
            raise ValueError("Fixe as identidades da versão e da referência.")
        emissao = _utc(self.emissao_simulada)
        corte = _utc(self.corte_rotulos)
        real = _utc(self.executada_em)
        if emissao.astimezone(self.zona_civil).date() != self.origem:
            raise ValueError("A emissão simulada deve ocorrer no dia da origem civil.")
        if emissao > corte or corte > real:
            raise ValueError("A emissão, o corte e a execução real estão fora de ordem.")


@dataclass(frozen=True)
class RotuloDisponivel:
    chave: Chave
    valor: Numero | None
    confirmado: bool
    disponivel_em: datetime | None


@dataclass(frozen=True)
class DiagnosticoQualidade:
    janela: JanelaQualidade
    comparacao: Comparacao
    composicao_grade: Composicao
    composicao_madura: Composicao
    deterioracao_pp: Decimal | None
    motivos_suspensao: tuple[str, ...]


def _composicao(grade: Iterable[Chave]) -> Composicao:
    return frozenset((chave.loja, chave.data_alvo.weekday(), chave.horizonte) for chave in grade)


def _conferir_rotulo(rotulo: RotuloDisponivel, janela: JanelaQualidade) -> Venda:
    if not isinstance(rotulo, RotuloDisponivel) or not isinstance(rotulo.chave, Chave):
        raise ValueError("Informe rótulo com chave de previsão.")
    if type(rotulo.confirmado) is not bool:
        raise ValueError("A confirmação do rótulo deve ser booleana.")
    if rotulo.disponivel_em is None:
        return Venda(rotulo.chave, None, False)
    disponivel = _utc(rotulo.disponivel_em)
    if not rotulo.confirmado or disponivel > _utc(janela.corte_rotulos):
        return Venda(rotulo.chave, None, False)
    fechamento = _inicio(rotulo.chave.data_alvo + timedelta(days=1), janela.zona_civil)
    if disponivel < fechamento:
        raise ValueError("Venda confirmada antes do fechamento do dia-alvo.")
    return Venda(rotulo.chave, rotulo.valor, True)


def monitorar_qualidade(
    janela: JanelaQualidade,
    grade: Iterable[Chave],
    rotulos: Iterable[RotuloDisponivel],
    previsoes_referencia: Iterable[Previsao],
    previsoes_modelo: Iterable[Previsao],
) -> DiagnosticoQualidade:
    """Mede perda diferencial em pontos percentuais do volume maduro."""
    grade = tuple(grade)
    if not grade or any(not isinstance(chave, Chave) or chave.origem != janela.origem for chave in grade):
        raise ValueError("A grade deve corresponder à origem da janela.")
    primeiro_alvo = _inicio(min(chave.data_alvo for chave in grade), janela.zona_civil)
    if _utc(janela.emissao_simulada) >= primeiro_alvo:
        raise ValueError("A emissão deve anteceder o primeiro alvo.")

    vendas = tuple(_conferir_rotulo(rotulo, janela) for rotulo in rotulos)
    comparacao = avaliar_painel(grade, vendas, previsoes_referencia, previsoes_modelo)
    motivos = []
    if comparacao.rotulos_maduros * 100 < comparacao.tamanho_grade * PISO_PERCENTUAL:
        motivos.append("cobertura_de_vendas_abaixo_de_95_porcento")
    if not comparacao.volume_total:
        motivos.append("volume_maduro_insuficiente_para_perda_normalizada")
    deterioracao = None
    if not motivos:
        with localcontext() as contexto:
            contexto.prec = 40
            deterioracao = 100 * comparacao.variacao_perda / comparacao.volume_total
    return DiagnosticoQualidade(
        janela, comparacao, _composicao(grade),
        _composicao(venda.chave for venda in vendas if venda.madura and venda.valor is not None),
        deterioracao, tuple(motivos),
    )


@dataclass(frozen=True)
class Encaminhamento:
    acao: str
    motivo: str
    origem: date
    versao: IdentidadeVersao
    responsavel: str


def sinalizar_falha_grave(
    janela: JanelaQualidade, motivo: str, *, responsavel: str,
) -> Encaminhamento:
    """Registra proposta de intervenção mesmo quando a métrica não pode ser calculada."""
    if not motivo.strip() or not responsavel.strip():
        raise ValueError("Informe o motivo e o responsável pela intervenção.")
    return Encaminhamento(
        "intervencao_imediata", motivo, janela.origem, janela.versao, responsavel,
    )


def avaliar_gatilho(
    atual: DiagnosticoQualidade,
    anterior: DiagnosticoQualidade | None,
    *,
    limite_pp: Decimal,
    responsavel: str,
    intervalo_dias: int = 7,
) -> Encaminhamento:
    """Abre revisão após duas janelas comparáveis acima do limite experimental."""
    if not isinstance(limite_pp, Decimal) or not limite_pp.is_finite() or limite_pp < 0:
        raise ValueError("Informe limite experimental não negativo e finito em pontos percentuais.")
    if type(intervalo_dias) is not int or intervalo_dias < 1 or not responsavel.strip():
        raise ValueError("Informe a frequência e o responsável pela revisão.")
    janela = atual.janela
    if anterior is not None:
        previa = anterior.janela
        if (
            previa.origem >= janela.origem
            or _utc(previa.corte_rotulos) > _utc(janela.corte_rotulos)
            or _utc(previa.executada_em) > _utc(janela.executada_em)
        ):
            raise ValueError("As janelas e seus cortes de avaliação devem estar em ordem cronológica.")

    def encaminhar(acao: str, motivo: str) -> Encaminhamento:
        return Encaminhamento(acao, motivo, janela.origem, janela.versao, responsavel)

    if atual.deterioracao_pp is None:
        return encaminhar("inconclusivo", "Qualidade sem cobertura ou volume maduro suficientes.")
    if atual.deterioracao_pp <= limite_pp:
        return encaminhar("acompanhar", "Deterioração dentro do limite experimental.")

    comparavel = (
        anterior is not None
        and janela.origem - anterior.janela.origem == timedelta(days=intervalo_dias)
        and janela.versao == anterior.janela.versao
        and janela.referencia == anterior.janela.referencia
        and janela.zona_civil == anterior.janela.zona_civil
        and atual.composicao_grade == anterior.composicao_grade
        and atual.composicao_madura == anterior.composicao_madura
    )
    if comparavel and anterior.deterioracao_pp is not None and anterior.deterioracao_pp > limite_pp:
        return encaminhar("abrir_revisao", "Deterioração em duas janelas maduras consecutivas e comparáveis.")
    return encaminhar("investigar", "Deterioração acima do limite sem persistência demonstrada.")
