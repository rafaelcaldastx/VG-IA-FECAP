"""PSI e KS descritivos com referência congelada e amostras comparáveis."""

from bisect import bisect_left, bisect_right
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from math import fsum, log

Numero = int | float | Decimal
PISO_PROPORCAO = 1e-6


@dataclass(frozen=True)
class FaixaPerfil:
    tipo: str
    rotulo: str
    referencia: int
    atual: int


@dataclass(frozen=True)
class PerfilDistribuicao:
    psi: float | None
    ks: float | None
    semaforo: str
    motivo: str | None
    total_referencia: int
    total_atual: int
    ausentes_referencia: int
    ausentes_atual: int
    faixas: tuple[FaixaPerfil, ...]


@dataclass(frozen=True)
class _ReferenciaNumerica:
    segmento: str
    cortes: tuple[Decimal, ...]
    constante: Decimal | None
    validos: tuple[Decimal, ...]
    contagens: tuple[int, ...]


@dataclass(frozen=True)
class _ReferenciaCategorica:
    segmento: str
    categorias: tuple[str, ...]
    contagens: tuple[int, ...]


ReferenciaDistribuicao = _ReferenciaNumerica | _ReferenciaCategorica


def _registro_segmento(segmento: str) -> str:
    if not isinstance(segmento, str) or not segmento.strip():
        raise ValueError("Identifique explicitamente o segmento comparável.")
    return segmento


def _numero(valor: Numero) -> Decimal:
    if not isinstance(valor, (int, float, Decimal)) or isinstance(valor, bool):
        raise ValueError("Informe apenas números finitos ou None para ausência.")
    numero = Decimal(str(valor))
    if not numero.is_finite():
        raise ValueError("Informe apenas números finitos ou None para ausência.")
    return numero


def _numericos(valores: Iterable[Numero | None]) -> tuple[tuple[Decimal, ...], int]:
    validos = []
    ausentes = 0
    for valor in valores:
        if valor is None:
            ausentes += 1
        else:
            validos.append(_numero(valor))
    return tuple(sorted(validos)), ausentes


def _quantis(validos: tuple[Decimal, ...], quantis: int) -> tuple[Decimal, ...]:
    total = len(validos)
    if total == 0:
        return ()
    if quantis > total:
        return tuple(dict.fromkeys(validos))
    # Índices pelo posto inteiro superior. Faixas com o mesmo corte são fundidas.
    postos = ((q * total + quantis - 1) // quantis for q in range(1, quantis))
    return tuple(sorted({validos[posto - 1] for posto in postos}))


def _contar_numericos(
    validos: tuple[Decimal, ...],
    ausentes: int,
    cortes: tuple[Decimal, ...],
    constante: Decimal | None,
) -> tuple[int, ...]:
    if constante is not None:
        esquerda = bisect_left(validos, constante)
        direita = bisect_right(validos, constante)
        return esquerda, direita - esquerda, len(validos) - direita, ausentes
    contagens = [0] * (len(cortes) + 1)
    for valor in validos:
        contagens[bisect_left(cortes, valor)] += 1
    return (*contagens, ausentes)


def ajustar_referencia_numerica(
    valores: Iterable[Numero | None],
    *,
    segmento: str,
    cortes: Iterable[Numero] | None = None,
    quantis: int = 10,
) -> _ReferenciaNumerica:
    """Congela faixas com caudas abertas. O valor de corte pertence à faixa à esquerda.

    A referência constante automática tem, além da ausência, três faixas.
    Valores abaixo, iguais ou acima da constante permanecem distintos.
    """
    segmento = _registro_segmento(segmento)
    if cortes is None and (type(quantis) is not int or quantis < 2):
        raise ValueError("Use pelo menos duas faixas de quantis.")
    validos, ausentes = _numericos(valores)
    constante = None
    if cortes is not None:
        limites = tuple(_numero(valor) for valor in cortes)
        if any(a >= b for a, b in zip(limites, limites[1:])):
            raise ValueError("Os cortes devem ser estritamente crescentes.")
    elif validos and validos[0] == validos[-1]:
        limites = ()
        constante = validos[0]
    else:
        limites = _quantis(validos, quantis)
    contagens = _contar_numericos(validos, ausentes, limites, constante)
    return _ReferenciaNumerica(segmento, limites, constante, validos, contagens)


def _categoricos(valores: Iterable[str | None]) -> Counter[str | None]:
    contagens: Counter[str | None] = Counter()
    for valor in valores:
        if valor is not None and (not isinstance(valor, str) or not valor.strip()):
            raise ValueError("Informe apenas categorias textuais não vazias ou None.")
        contagens[valor] += 1
    return contagens


def ajustar_referencia_categorica(
    valores: Iterable[str | None], *, segmento: str,
) -> _ReferenciaCategorica:
    """Congela o vocabulário. Ausência e categoria inédita têm faixas próprias."""
    segmento = _registro_segmento(segmento)
    contagens = _categoricos(valores)
    categorias = tuple(sorted(valor for valor in contagens if valor is not None))
    return _ReferenciaCategorica(
        segmento, categorias, (*(contagens[categoria] for categoria in categorias), 0, contagens[None]),
    )


def _rotulos_numericos(referencia: _ReferenciaNumerica) -> tuple[tuple[str, str], ...]:
    if referencia.constante is not None:
        valor = referencia.constante
        return tuple(("numerica", f"{operador} {valor}") for operador in ("<", "=", ">"))
    limites = referencia.cortes
    if not limites:
        return (("numerica", "(-inf, +inf)"),)
    inferiores = ("-inf", *(str(valor) for valor in limites))
    superiores = (*(f"{valor}]" for valor in limites), "+inf)")
    return tuple(("numerica", f"({a}, {b}") for a, b in zip(inferiores, superiores, strict=True))


def _proporcoes(contagens: tuple[int, ...], total: int) -> tuple[float, ...]:
    ajustadas = [max(contagem / total, PISO_PROPORCAO) for contagem in contagens]
    soma = fsum(ajustadas)
    return tuple(p / soma for p in ajustadas)


def _ks(referencia: tuple[Decimal, ...], atual: tuple[Decimal, ...]) -> float:
    """Máximo da diferença entre as CDFs empíricas no mesmo valor, incluindo empates."""
    contagem_ref = Counter(referencia)
    contagem_atual = Counter(atual)
    n_ref, n_atual = len(referencia), len(atual)
    acumulado_ref = acumulado_atual = diferenca_maxima = 0
    for valor in sorted(contagem_ref.keys() | contagem_atual.keys()):
        acumulado_ref += contagem_ref[valor]
        acumulado_atual += contagem_atual[valor]
        diferenca_maxima = max(
            diferenca_maxima, abs(acumulado_ref * n_atual - acumulado_atual * n_ref),
        )
    return diferenca_maxima / (n_ref * n_atual)


def semaforo_psi(psi: Numero | None) -> str:
    """Classifica PSI sem arredondar, com ambos os limites na faixa amarela."""
    if psi is None:
        return "inconclusivo"
    valor = _numero(psi)
    if valor < 0:
        raise ValueError("O PSI deve ser não negativo.")
    if valor < Decimal("0.10"):
        return "verde"
    if valor <= Decimal("0.25"):
        return "amarelo"
    return "vermelho"


def comparar_distribuicao(
    referencia: ReferenciaDistribuicao,
    valores: Iterable[Numero | str | None],
    *,
    segmento: str,
    minimo_validos: int,
) -> PerfilDistribuicao:
    """Apura PSI e KS para o segmento já pareado pelo chamador.

    Cada proporção tem piso simétrico de 1e-6 antes da renormalização. O mínimo
    de observações válidas vale para as duas amostras. Ausências entram no PSI
    quando há volume suficiente, enquanto o KS avalia só os valores numéricos.
    """
    if not isinstance(referencia, (_ReferenciaNumerica, _ReferenciaCategorica)):
        raise ValueError("Forneça uma distribuição de referência congelada.")
    if _registro_segmento(segmento) != referencia.segmento:
        raise ValueError("A amostra e a referência devem usar o mesmo segmento comparável.")
    if type(minimo_validos) is not int or minimo_validos < 1:
        raise ValueError("Informe um mínimo positivo de observações válidas.")

    if isinstance(referencia, _ReferenciaNumerica):
        numericos, ausentes = _numericos(valores)
        atual = _contar_numericos(numericos, ausentes, referencia.cortes, referencia.constante)
        rotulos = _rotulos_numericos(referencia)
    else:
        categorias_atual = _categoricos(valores)
        vocabulario = set(referencia.categorias)
        ineditas = sum(
            quantidade for valor, quantidade in categorias_atual.items()
            if valor is not None and valor not in vocabulario
        )
        atual = (*(categorias_atual[categoria] for categoria in referencia.categorias),
                 ineditas, categorias_atual[None])
        rotulos = (*(("categoria", nome) for nome in referencia.categorias), ("inedita", "inédita"))
    rotulos = (*rotulos, ("ausente", "ausente"))
    congelada = referencia.contagens
    faixas = tuple(
        FaixaPerfil(tipo, rotulo, n_ref, n_atual)
        for (tipo, rotulo), n_ref, n_atual in zip(rotulos, congelada, atual, strict=True)
    )
    total_ref, total_atual = sum(congelada), sum(atual)
    suficiente = min(total_ref - congelada[-1], total_atual - atual[-1]) >= minimo_validos
    psi = ks = None
    if suficiente:
        ref_props = _proporcoes(congelada, total_ref)
        atual_props = _proporcoes(atual, total_atual)
        psi = fsum(
            (a - r) * (log(a) - log(r)) for r, a in zip(ref_props, atual_props, strict=True)
        )
        if isinstance(referencia, _ReferenciaNumerica):
            ks = _ks(referencia.validos, numericos)
    return PerfilDistribuicao(
        psi=psi, ks=ks, semaforo=semaforo_psi(psi),
        motivo=None if suficiente else "amostra_insuficiente",
        total_referencia=total_ref, total_atual=total_atual,
        ausentes_referencia=congelada[-1], ausentes_atual=atual[-1], faixas=faixas,
    )
