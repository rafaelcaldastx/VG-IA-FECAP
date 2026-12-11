"""Preparação congelada de entradas da ABT, com apoio do OpenAI Codex."""

import json
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from math import isfinite

from src.regras_temporais import HORIZONTE, Entrada

_VERSAO = 1
_CALENDARIO = ("horizonte", "dia_semana", "mes")
_LAGS = ("venda_lag_42", "venda_lag_49")
_DESCONHECIDA = "loja_desconhecida"
_LIMITE_VENDA = 2**63 - 1


def _loja_valida(loja: int) -> bool:
    return type(loja) is int and loja > 0


def _validar_entrada(entrada: Entrada) -> None:
    if type(entrada) is not Entrada:
        raise ValueError("Use o esquema de Entrada da ABT, sem alvo ou colunas adicionais.")
    if not _loja_valida(entrada.loja):
        raise ValueError("A loja deve ter identificador inteiro positivo.")
    for coluna, limite in zip(_CALENDARIO, (HORIZONTE, 7, 12), strict=True):
        valor = getattr(entrada, coluna)
        if type(valor) is not int or not 1 <= valor <= limite:
            raise ValueError(f"{coluna} fora do domínio do calendário.")
    for coluna in _LAGS:
        valor = getattr(entrada, coluna)
        if valor is not None and (type(valor) is not int or not 0 <= valor <= _LIMITE_VENDA):
            raise ValueError(f"{coluna} deve conter venda inteira não negativa ou nulo.")


def _objeto_json(pares: list[tuple[str, object]]) -> dict:
    objeto = dict(pares)
    if len(objeto) != len(pares):
        raise ValueError("O estado do pipeline contém campos duplicados.")
    return objeto


@dataclass(frozen=True, slots=True)
class PipelineRossmann:
    """Estado da transformação ajustado a um corte de treino."""

    lojas: tuple[int, ...]
    medianas: tuple[int | float | None, ...]

    def __post_init__(self) -> None:
        if (
            type(self.lojas) is not tuple
            or not self.lojas
            or any(not _loja_valida(loja) for loja in self.lojas)
            or self.lojas != tuple(sorted(set(self.lojas)))
        ):
            raise ValueError("O vocabulário de treino deve conter lojas únicas e ordenadas.")
        if type(self.medianas) is not tuple or len(self.medianas) != len(_LAGS):
            raise ValueError("O estado deve registrar a mediana de cada lag.")
        for valor in self.medianas:
            if valor is not None and (
                type(valor) not in (int, float)
                or not 0 <= valor <= _LIMITE_VENDA
                or not isfinite(valor)
            ):
                raise ValueError("Mediana de treino inválida.")

    @property
    def colunas(self) -> tuple[str, ...]:
        """Esquema canônico das saídas, inclusive as categorias inativas."""
        lags = tuple(nome for lag in _LAGS for nome in (lag, f"{lag}_ausente"))
        return (*_CALENDARIO, *lags, *(f"loja_{loja}" for loja in self.lojas), _DESCONHECIDA)

    def transformar(self, entradas: Iterable[Entrada]) -> Iterator[dict[str, int | float]]:
        """Emite uma linha por entrada, com zero implícito nas categorias inativas."""
        lojas = frozenset(self.lojas)
        for entrada in entradas:
            _validar_entrada(entrada)
            linha = {nome: getattr(entrada, nome) for nome in _CALENDARIO}
            for nome, mediana in zip(_LAGS, self.medianas, strict=True):
                observado = getattr(entrada, nome)
                # Uma coluna inteira nula no treino permanece desativada no corte.
                if mediana is None:
                    linha[nome] = 0
                    linha[f"{nome}_ausente"] = 1
                else:
                    linha[nome] = observado if observado is not None else mediana
                    linha[f"{nome}_ausente"] = int(observado is None)
            categoria = f"loja_{entrada.loja}" if entrada.loja in lojas else _DESCONHECIDA
            linha[categoria] = 1
            yield linha

    def para_json(self) -> str:
        """Serializa apenas o estado congelado da transformação."""
        return json.dumps(
            {"versao": _VERSAO, "lojas": self.lojas, "medianas": self.medianas},
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        )

    @classmethod
    def de_json(cls, texto: str) -> "PipelineRossmann":
        """Valida o esquema e recarrega um estado da versão suportada."""
        dados = json.loads(texto, object_pairs_hook=_objeto_json)
        if (
            type(dados) is not dict
            or set(dados) != {"versao", "lojas", "medianas"}
            or type(dados["versao"]) is not int
            or dados["versao"] != _VERSAO
            or type(dados["lojas"]) is not list
            or type(dados["medianas"]) is not list
        ):
            raise ValueError("Formato ou versão do pipeline não reconhecido.")
        return cls(tuple(dados["lojas"]), tuple(dados["medianas"]))


def _mediana_treino(valores: list[int]) -> int | float | None:
    if not valores:
        return None
    valores.sort()
    centro, impar = divmod(len(valores), 2)
    superior = valores[centro]
    if impar:
        return superior
    inferior = valores[centro - 1]
    soma = inferior + superior
    if soma % 2 == 0:
        return soma // 2
    # No limite de precisão do float, mantenha a mediana no intervalo central.
    return min(superior, max(inferior, soma / 2))


def ajustar_pipeline(treino: Iterable[Entrada]) -> PipelineRossmann:
    """Calcula vocabulário e medianas exclusivamente nas linhas de treino recebidas."""
    lojas = set()
    amostras = {nome: [] for nome in _LAGS}
    for entrada in treino:
        _validar_entrada(entrada)
        lojas.add(entrada.loja)
        for nome, valores in amostras.items():
            valor = getattr(entrada, nome)
            if valor is not None:
                valores.append(valor)
    if not lojas:
        raise ValueError("O ajuste exige ao menos uma linha de treino elegível.")
    medianas = tuple(_mediana_treino(valores) for valores in amostras.values())
    return PipelineRossmann(tuple(sorted(lojas)), medianas)
