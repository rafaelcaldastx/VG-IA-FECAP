"""Regras de ponto no tempo para ensaios em memória, com calendário civil diário."""

from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timezone

from src.calendario_rossmann import DIA, PISO_PERCENTUAL

HORIZONTE = 48
LAGS = (42, 49)


@dataclass(frozen=True)
class Venda:
    loja: int
    data: date
    valor: int | None
    disponivel_em: datetime | None = None


@dataclass(frozen=True)
class Entrada:
    loja: int
    origem: date
    data_alvo: date
    horizonte: int
    dia_semana: int
    mes: int
    venda_lag_42: int | None
    venda_lag_49: int | None


def _dias_nao_negativos(**valores: int) -> None:
    for nome, valor in valores.items():
        if type(valor) is not int or valor < 0:
            raise ValueError(f"{nome} deve ser inteiro não negativo.")


def _com_fuso(instante: datetime) -> None:
    if not isinstance(instante, datetime) or instante.utcoffset() is None:
        raise ValueError("Informe a data e hora com fuso.")


def _indexar(vendas: Iterable[Venda]) -> dict[tuple[int, date], list[Venda]]:
    por_chave = defaultdict(list)
    for venda in vendas:
        if venda.valor is not None and (type(venda.valor) is not int or venda.valor < 0):
            raise ValueError("O valor da venda deve ser um inteiro não negativo ou ausente.")
        if venda.disponivel_em is not None:
            _com_fuso(venda.disponivel_em)
        por_chave[venda.loja, venda.data].append(venda)
    for versoes in por_chave.values():
        instantes = [
            v.disponivel_em.astimezone(timezone.utc)
            for v in versoes if v.disponivel_em is not None
        ]
        if len(versoes) > 1 and len(set(instantes)) != len(versoes):
            raise ValueError("Versões duplicadas ou sem ordem comprovada na mesma chave.")
    return por_chave


def _valor(versoes: Sequence[Venda], limite_dia: date, limite_hora: datetime | None) -> int | None:
    """Seleciona a última versão conhecida ou o registro único de um cenário hipotético."""
    if not versoes:
        return None
    if versoes[0].disponivel_em is None:
        return versoes[0].valor if limite_hora is None else None
    if limite_hora is None:
        raise ValueError("Defina o horário de decisão com fuso para avaliar versões publicadas.")
    candidatas = [
        v for v in versoes
        if v.data <= v.disponivel_em.astimezone(limite_hora.tzinfo).date() <= limite_dia
        and v.disponivel_em.astimezone(timezone.utc) <= limite_hora.astimezone(timezone.utc)
    ]
    if not candidatas:
        return None
    return max(candidatas, key=lambda v: v.disponivel_em.astimezone(timezone.utc)).valor


def construir_entradas(
    lojas: Iterable[int],
    origens: Iterable[date],
    vendas: Iterable[Venda],
    *,
    atraso: int,
    recuo: int = 0,
    decisoes: Mapping[date, datetime] | None = None,
) -> list[Entrada]:
    """Monta a grade fixa. Sem horário, assume disponibilidade ao fim da data + atraso."""
    _dias_nao_negativos(atraso=atraso, recuo=recuo)
    painel, emissao = sorted(lojas), sorted(origens)
    if not painel or not emissao or len(set(painel)) != len(painel) or len(set(emissao)) != len(emissao):
        raise ValueError("Informe lojas e origens sem duplicatas.")
    if decisoes is not None and set(decisoes) != set(emissao):
        raise ValueError("Informe o horário de decisão de cada origem e somente dessas origens.")
    por_chave = _indexar(vendas)
    saida = []
    for origem in emissao:
        decisao = None
        if decisoes is not None:
            decisao = decisoes[origem]
            _com_fuso(decisao)
            if decisao.date() != origem:
                raise ValueError("O dia civil da decisão deve corresponder à origem.")
        limite = origem - recuo * DIA
        for loja in painel:
            for horizonte in range(1, HORIZONTE + 1):
                alvo = origem + horizonte * DIA
                valores = []
                for lag in LAGS:
                    valor = None
                    if lag >= horizonte + atraso + recuo:
                        versoes = por_chave.get((loja, alvo - lag * DIA), ())
                        valor = _valor(versoes, limite, decisao)
                    valores.append(valor)
                saida.append(Entrada(loja, origem, alvo, horizonte, alvo.isoweekday(), alvo.month, *valores))
    return saida


def ausencias_lag(entradas: Iterable[Entrada]) -> Counter[tuple[str, int, int]]:
    """Conta lacunas por variável, loja e horizonte, preservando os zeros observados."""
    return Counter(
        (nome, linha.loja, linha.horizonte)
        for linha in entradas
        for nome in ("venda_lag_42", "venda_lag_49")
        if getattr(linha, nome) is None
    )


@dataclass(frozen=True)
class Cobertura:
    esperadas: int
    maduras: int

    @property
    def atende_piso(self) -> bool:
        return self.maduras * 100 >= self.esperadas * PISO_PERCENTUAL


def cobertura_cenario(
    chaves: Iterable[tuple[int, date]],
    vendas: Iterable[Venda],
    ajuste: date,
    *,
    atraso: int,
    recuo: int = 0,
) -> Cobertura:
    """Conta rótulos disponíveis em hipótese diária, inclusive o valor zero."""
    _dias_nao_negativos(atraso=atraso, recuo=recuo)
    painel = tuple(chaves)
    if not painel or len(painel) != len(set(painel)):
        raise ValueError("Informe as chaves esperadas sem duplicatas.")
    indice = _indexar(vendas)
    if any(v.disponivel_em is not None for vs in indice.values() for v in vs):
        raise ValueError("Este cenário pressupõe registros sem horário de publicação.")
    maduras = sum(
        dia + (atraso + recuo) * DIA <= ajuste
        and _valor(indice.get((loja, dia), ()), ajuste, None) is not None
        for loja, dia in painel
    )
    return Cobertura(len(painel), maduras)


def verificar_janelas(janelas: Sequence[tuple[date, date]]) -> None:
    """Confere treino, validação, teste e OOT em ordem e sem alvos compartilhados."""
    if len(janelas) != 4 or any(inicio > fim for inicio, fim in janelas):
        raise ValueError("Informe quatro janelas cronológicas com início e fim válidos.")
    if any(fim >= seguinte[0] for (_, fim), seguinte in zip(janelas, janelas[1:])):
        raise ValueError("Os períodos-alvo estão fora de ordem ou se sobrepõem.")


def verificar_folga(ultima_disponibilidade: date, proximo_inicio: date) -> None:
    """Exige um dia civil inteiro entre a disponibilidade e a próxima janela."""
    if proximo_inicio <= ultima_disponibilidade + DIA:
        raise ValueError("Reserve pelo menos um dia civil inteiro de folga ou informe os horários.")


def verificar_horarios(
    *,
    treino_disponivel: datetime,
    inicio_treino: datetime,
    fim_treino: datetime,
    verdade_avaliacao: datetime,
    fim_avaliacao: datetime,
    decisao: datetime,
    publicacao: datetime,
    emissao: datetime,
    inicio_alvo: datetime,
) -> None:
    """Valida a sequência explícita de um ciclo de preparação e emissão."""
    instantes = (
        treino_disponivel, inicio_treino, fim_treino, fim_avaliacao,
        decisao, publicacao, emissao, inicio_alvo,
    )
    for instante in (*instantes, verdade_avaliacao):
        _com_fuso(instante)
    ordenados = [instante.astimezone(timezone.utc) for instante in instantes]
    if (
        ordenados != sorted(ordenados)
        or verdade_avaliacao.astimezone(timezone.utc) > ordenados[3]
        or ordenados[-2] >= ordenados[-1]
    ):
        raise ValueError("Treino, avaliação, decisão, publicação e emissão fora de ordem.")
