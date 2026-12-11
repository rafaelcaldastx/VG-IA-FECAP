"""Diagnóstico de cortes por chaves e datas, sem consultar valores de venda."""

import csv
import json
from collections.abc import Iterator, Mapping, Set
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from src.calendario_rossmann import PISO_PERCENTUAL
from src.regras_temporais import HORIZONTE, LAGS

DIA = timedelta(days=1)
SEMANA = 7 * DIA
ATRASOS = (0, 1, 2)


@dataclass(frozen=True)
class Janela:
    nome: str
    origem: date
    presentes: int
    esperadas: int

    @property
    def inicio(self) -> date:
        return self.origem + DIA

    @property
    def fim(self) -> date:
        return self.origem + HORIZONTE * DIA


def _datas_alvo(origem: date) -> Iterator[date]:
    return (origem + h * DIA for h in range(1, HORIZONTE + 1))


def _origens_anteriores(origem: date, primeira: date) -> Iterator[date]:
    while origem >= primeira:
        yield origem
        origem -= SEMANA


def propor_janelas(
    chaves: Mapping[int, Set[date]],
    lojas: Set[int],
    origem_externa: date,
    primeira_origem: date,
    nomes: tuple[str, ...],
    *,
    atraso_maximo: int = 2,
) -> tuple[Janela, ...]:
    """Escolhe as últimas janelas semanais viáveis usando só presença de chaves.

    A âncora semanal é a origem da grade externa. Um dia civil inteiro fica
    livre entre a maturidade hipotética da janela anterior e a emissão.
    """
    if not lojas or not lojas <= chaves.keys() or not nomes or len(nomes) != len(set(nomes)):
        raise ValueError("Informe lojas históricas e janelas com nomes distintos.")
    if type(atraso_maximo) is not int or atraso_maximo < 0:
        raise ValueError("O atraso deve ser um inteiro não negativo.")
    esperadas = HORIZONTE * len(lojas)
    seguinte = origem_externa
    resultado = []
    for nome in reversed(nomes):
        ultima = seguinte - (HORIZONTE + atraso_maximo + 2) * DIA
        ultima -= ((ultima - origem_externa).days % SEMANA.days) * DIA
        for data in _origens_anteriores(ultima, primeira_origem):
            presentes = sum(dia in chaves[loja] for dia in _datas_alvo(data) for loja in lojas)
            if 100 * presentes >= PISO_PERCENTUAL * esperadas:
                resultado.append(Janela(nome, data, presentes, esperadas))
                seguinte = data
                break
        else:
            raise ValueError(f"Sem janela de calendário viável para {nome}.")
    return tuple(reversed(resultado))


def diagnosticar_lags(
    chaves: Mapping[int, Set[date]], lojas: Set[int], janela: Janela, atraso: int, recuo: int,
) -> dict[int, dict[str, int]]:
    """Conta indisponibilidade por fronteira temporal e por ausência de chave."""
    if any(type(x) is not int or x < 0 for x in (atraso, recuo)):
        raise ValueError("Atraso e recuo devem ser inteiros não negativos.")
    if not lojas or not lojas <= chaves.keys() or janela.esperadas != HORIZONTE * len(lojas):
        raise ValueError("O painel deve corresponder ao denominador da janela.")
    resultado = {}
    for lag in LAGS:
        limite = max(0, min(HORIZONTE, lag - atraso - recuo))
        aptas = sum(
            janela.origem + (h - lag) * DIA in chaves[loja]
            for h in range(1, limite + 1) for loja in lojas
        )
        resultado[lag] = {
            "disponiveis_na_hipotese": aptas,
            "sem_chave": limite * len(lojas) - aptas,
            "bloqueadas_por_tempo": (HORIZONTE - limite) * len(lojas),
        }
    return resultado


def origens_treino(
    primeira: date, origem_validacao: date, atraso: int,
) -> tuple[date, ...]:
    """Retorna origens cujos 48 alvos cabem no treino com folga hipotética."""
    if type(atraso) is not int or atraso < 0:
        raise ValueError("O atraso deve ser um inteiro não negativo.")
    return tuple(reversed([
        d for d in _origens_anteriores(origem_validacao - SEMANA, primeira)
        if d + (HORIZONTE + atraso + 2) * DIA <= origem_validacao
    ]))


def _ler_chaves(caminho: Path) -> dict[int, set[date]]:
    lojas = {}
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        leitor = csv.reader(arquivo, strict=True)
        colunas = next(leitor)
        i_loja, i_dia = colunas.index("Store"), colunas.index("Date")
        for linha in leitor:
            loja = int(linha[i_loja])
            dia = date.fromisoformat(linha[i_dia])
            datas = lojas.setdefault(loja, set())
            if dia in datas:
                raise ValueError("Chave duplicada na projeção de calendário.")
            datas.add(dia)
    return lojas


def diagnosticar_copia(pasta: Path, referencia: dict) -> dict:
    """Lê apenas Store e Date da cópia cuja identidade de bytes já foi verificada."""
    from src.validar_rossmann import identificar

    if identificar(pasta) != referencia:
        raise ValueError("A cópia não coincide com a versão de referência.")
    historico = _ler_chaves(pasta / "train.csv")
    grade = _ler_chaves(pasta / "test.csv")
    if identificar(pasta) != referencia:
        raise ValueError("A cópia mudou durante a leitura.")
    lojas = set(grade)
    origem = max(map(max, historico.values()))
    alvo_externo = set(_datas_alvo(origem))
    if any(datas != alvo_externo for datas in grade.values()):
        raise ValueError("A grade externa deve ter os 48 dias seguintes em cada loja.")
    inicio = min(map(min, historico.values()))
    primeira = inicio + max(LAGS) * DIA
    nomes = ("validacao", "teste", "oot", "operacao_reservada", "comparacao_reservada")
    janelas = propor_janelas(historico, lojas, origem, primeira + HORIZONTE * DIA, nomes)
    saida = []
    for janela in (*janelas, Janela("grade_externa", origem, 0, len(lojas) * HORIZONTE)):
        saida.append({
            "uso": janela.nome,
            "origem": janela.origem.isoformat(),
            "inicio": janela.inicio.isoformat(),
            "fim": janela.fim.isoformat(),
            "chaves_historicas_presentes": janela.presentes if janela.nome != "grade_externa" else None,
            "chaves_esperadas": janela.esperadas,
            "lags_por_cenario": {
                f"d{d}_b{b}": diagnosticar_lags(historico, lojas, janela, d, b)
                for d in ATRASOS for b in (0, 1)
            },
        })

    treino = []
    for atraso in ATRASOS:
        origens = origens_treino(primeira, janelas[0].origem, atraso)
        treino.append({
            "atraso": atraso,
            "origens": len(origens),
            "primeira_origem": origens[0].isoformat() if origens else None,
            "ultima_origem": origens[-1].isoformat() if origens else None,
            "ultima_data_alvo": (origens[-1] + HORIZONTE * DIA).isoformat() if origens else None,
            "chaves_esperadas": len(origens) * len(lojas) * HORIZONTE,
            "chaves_presentes": sum(
                dia in historico[loja] for origem_treino in origens
                for dia in _datas_alvo(origem_treino) for loja in lojas
            ),
        })

    datas_anterior = [treino[-1]["ultima_data_alvo"], *[j["fim"] for j in saida[:-1]]]
    for janela, anterior in zip(saida, datas_anterior, strict=True):
        janela["dias_livres_apos_maturidade_hipotetica"] = (
            (date.fromisoformat(janela["origem"]) - date.fromisoformat(anterior)).days
            - max(ATRASOS) - 1 if anterior else None
        )

    return {
        "escopo": "Calendário por chaves. Sem evidência de maturidade, ABT ou desempenho.",
        "lojas": len(lojas),
        "horizonte": HORIZONTE,
        "atraso_maximo_para_as_transicoes": max(ATRASOS),
        "dias_livres_minimos": 1,
        "janelas_candidatas": saida,
        "treino_por_cenario": treino,
    }


def main() -> None:
    from src.validar_rossmann import RAIZ

    pasta = RAIZ / "dataset" / "rossmann-store-sales"
    try:
        if pasta.parent.is_symlink():
            raise ValueError("O diretório de dados deve ser local.")
        referencia = json.loads((RAIZ / "config/rossmann_v1.json").read_text(encoding="utf-8"))
        relatorio = diagnosticar_copia(pasta, referencia)
    except (OSError, ValueError):
        raise SystemExit("Falha ao conferir a versão local ou construir o calendário candidato.") from None
    print(json.dumps(relatorio, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
