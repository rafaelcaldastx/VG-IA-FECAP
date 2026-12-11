"""Avaliação pareada de uma janela, implementada com apoio do OpenAI Codex."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, localcontext

from src.calendario_rossmann import PISO_PERCENTUAL
from src.regras_temporais import HORIZONTE

Numero = int | float | Decimal
ZERO = Decimal(0)
CEM = Decimal(100)
PESO_SUBPREVISAO = Decimal("1.5")


@dataclass(frozen=True)
class Chave:
    loja: int
    origem: date
    data_alvo: date
    horizonte: int

    def __post_init__(self) -> None:
        if type(self.loja) is not int or self.loja < 1:
            raise ValueError("Loja deve ser um inteiro positivo.")
        if type(self.origem) is not date or type(self.data_alvo) is not date:
            raise ValueError("Origem e alvo devem ser datas civis.")
        if (
            type(self.horizonte) is not int
            or not 1 <= self.horizonte <= HORIZONTE
            or (self.data_alvo - self.origem).days != self.horizonte
        ):
            raise ValueError("Horizonte deve ser a distância de 1 a 48 dias entre origem e alvo.")


@dataclass(frozen=True)
class Venda:
    chave: Chave
    valor: Numero | None
    madura: bool


@dataclass(frozen=True)
class Previsao:
    chave: Chave
    valor: Numero


@dataclass(frozen=True)
class Metricas:
    erro_absoluto_total: Decimal
    mae: Decimal
    rmse: Decimal
    mape: Decimal | None
    rmspe: Decimal | None
    wmape: Decimal | None
    vies_valor: Decimal
    vies_percentual: Decimal | None
    perda_direcional: Decimal


@dataclass(frozen=True)
class Comparacao:
    tamanho_grade: int
    rotulos_maduros: int
    rotulos_excluidos: int
    vendas_positivas: int
    vendas_zero: int
    volume_total: Decimal
    ajustes_referencia: int
    ajustes_candidato: int
    referencia: Metricas | None
    candidato: Metricas | None
    ganho_erro_absoluto: Decimal | None
    variacao_wmape_pp: Decimal | None
    reducao_rmspe_pp: Decimal | None
    variacao_perda: Decimal | None
    motivos_suspensao: tuple[str, ...]


def _numero(valor: Numero, fonte: str) -> Decimal:
    if not isinstance(valor, (int, float, Decimal)) or isinstance(valor, bool):
        raise ValueError(f"{fonte} deve ser um número finito.")
    convertido = Decimal(str(valor))
    if not convertido.is_finite():
        raise ValueError(f"{fonte} deve ser um número finito.")
    return convertido


def _registrar(chave: Chave, grade: set[Chave], indice: dict, fonte: str) -> None:
    if chave not in grade:
        raise ValueError(f"Chave em {fonte} fora da grade prevista.")
    if chave in indice:
        raise ValueError(f"Chave duplicada em {fonte}.")


def _vendas(vendas: Iterable[Venda], grade: set[Chave]) -> dict[Chave, Decimal | None]:
    indice = {}
    for venda in vendas:
        _registrar(venda.chave, grade, indice, "vendas")
        if type(venda.madura) is not bool:
            raise ValueError("Maturidade deve ser informada como booleano.")
        valor = None if venda.valor is None else _numero(venda.valor, "Venda")
        if valor is not None and valor < ZERO:
            raise ValueError("Venda negativa deve ser investigada antes da comparação.")
        indice[venda.chave] = valor if venda.madura else None
    return indice


def _previsoes(
    previsoes: Iterable[Previsao], grade: set[Chave], fonte: str,
) -> tuple[dict[Chave, Decimal], int]:
    indice = {}
    ajustes = 0
    for previsao in previsoes:
        _registrar(previsao.chave, grade, indice, fonte)
        valor = _numero(previsao.valor, "Previsão")
        ajustes += valor < ZERO
        indice[previsao.chave] = max(ZERO, valor)
    if len(indice) != len(grade):
        raise ValueError(f"Faltam previsões de {fonte} na grade prevista.")
    return indice, ajustes


def _metricas(
    valores: dict[Chave, Decimal], previsoes: dict[Chave, Decimal], volume: Decimal,
) -> Metricas:
    erros = {chave: previsoes[chave] - valor for chave, valor in valores.items()}
    relativos = [abs(erros[chave] / valor) for chave, valor in valores.items() if valor > ZERO]
    n = len(erros)
    erro_total = sum(map(abs, erros.values()), ZERO)
    soma_erros = sum(erros.values(), ZERO)
    return Metricas(
        erro_absoluto_total=erro_total,
        mae=erro_total / n,
        rmse=(sum((erro**2 for erro in erros.values()), ZERO) / n).sqrt(),
        mape=CEM * sum(relativos, ZERO) / len(relativos) if relativos else None,
        rmspe=CEM * (sum((erro**2 for erro in relativos), ZERO) / len(relativos)).sqrt()
        if relativos else None,
        wmape=CEM * erro_total / volume if volume else None,
        vies_valor=soma_erros / n,
        vies_percentual=CEM * soma_erros / volume if volume else None,
        perda_direcional=sum(
            (PESO_SUBPREVISAO * max(-erro, ZERO) + max(erro, ZERO) for erro in erros.values()),
            ZERO,
        ),
    )


def avaliar_painel(
    grade_esperada: Iterable[Chave],
    vendas: Iterable[Venda],
    referencia: Iterable[Previsao],
    candidato: Iterable[Previsao],
) -> Comparacao:
    """Compara dois métodos na grade declarada de uma origem. Recebe maturidade aferida a montante.

    Chaves de venda ausentes são permitidas. Ambos os métodos devem prever a grade
    completa. O retorno contém diagnósticos e métricas para análise, sem seleção.
    """
    grade = tuple(grade_esperada)
    if any(not isinstance(chave, Chave) for chave in grade):
        raise ValueError("Cada posição deve usar uma chave completa do painel.")
    chaves = set(grade)
    if not grade or len(chaves) != len(grade):
        raise ValueError("A grade deve ter chaves únicas e pelo menos uma posição.")
    if any(chave.origem != grade[0].origem for chave in grade):
        raise ValueError("Avalie cada origem em uma chamada separada.")

    rotulos = _vendas(vendas, chaves)
    pred_ref, ajustes_ref = _previsoes(referencia, chaves, "referência")
    pred_cand, ajustes_cand = _previsoes(candidato, chaves, "candidato")
    valores = {chave: rotulos[chave] for chave in grade if rotulos.get(chave) is not None}
    n_grade, n_maduros = len(grade), len(valores)
    motivos = []
    if n_maduros * 100 < n_grade * PISO_PERCENTUAL:
        motivos.append("cobertura_de_vendas_abaixo_de_95_porcento")

    with localcontext() as contexto:
        contexto.prec = 40
        volume = sum(valores.values(), ZERO)
        if not volume:
            motivos.append("metricas_percentuais_indefinidas")
        ref = _metricas(valores, pred_ref, volume) if valores else None
        cand = _metricas(valores, pred_cand, volume) if valores else None
        ganho = variacao_wmape = reducao_rmspe = variacao_perda = None
        if ref is not None and cand is not None:
            if ref.erro_absoluto_total:
                ganho = CEM * (
                    ref.erro_absoluto_total - cand.erro_absoluto_total
                ) / ref.erro_absoluto_total
            else:
                motivos.append("referencia_com_erro_absoluto_zero")
            variacao_perda = cand.perda_direcional - ref.perda_direcional
            if volume:
                variacao_wmape = cand.wmape - ref.wmape
                reducao_rmspe = ref.rmspe - cand.rmspe

    positivos = sum(valor > ZERO for valor in valores.values())
    return Comparacao(
        tamanho_grade=n_grade,
        rotulos_maduros=n_maduros,
        rotulos_excluidos=n_grade - n_maduros,
        vendas_positivas=positivos,
        vendas_zero=n_maduros - positivos,
        volume_total=volume,
        ajustes_referencia=ajustes_ref,
        ajustes_candidato=ajustes_cand,
        referencia=ref,
        candidato=cand,
        ganho_erro_absoluto=ganho,
        variacao_wmape_pp=variacao_wmape,
        reducao_rmspe_pp=reducao_rmspe,
        variacao_perda=variacao_perda,
        motivos_suspensao=tuple(motivos),
    )
