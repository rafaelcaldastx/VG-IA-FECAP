"""Diagnóstico de datas, sem acesso a vendas ou construção de variáveis."""

from collections import Counter
from datetime import date, timedelta

Painel = dict[int, set[date]]
DIA = timedelta(days=1)
DEFASAGEM = timedelta(days=49)
PISO_PERCENTUAL = 95  # contrato de decisão v1.0, cobertura de vendas maduras


def periodo(inicio: date, fim: date) -> list[date]:
    if fim < inicio:
        raise ValueError("Período invertido.")
    return [inicio + DIA * i for i in range((fim - inicio).days + 1)]


def janela(historico: Painel, lojas: set[int], datas: list[date]) -> dict:
    """Conta chaves ausentes e, só entre as presentes, as sem histórico exato."""
    if not lojas or not datas or not lojas.issubset(historico):
        raise ValueError("Painel vazio ou sem correspondência no histórico.")
    if datas != periodo(datas[0], datas[-1]):
        raise ValueError("A janela deve ser diária e contínua.")

    por_loja = Counter()
    por_h = [[0, 0] for _ in datas]
    for loja in lojas:
        presentes = historico[loja]
        observadas = sem_anterior = 0
        for i, alvo in enumerate(datas):
            if alvo not in presentes:
                por_h[i][0] += 1
                continue
            observadas += 1
            if alvo - DEFASAGEM not in presentes:
                sem_anterior += 1
                por_h[i][1] += 1
        por_loja[observadas, sem_anterior] += 1

    esperadas = len(lojas) * len(datas)
    faltas = sum(a for a, _ in por_h)
    observadas = esperadas - faltas
    return {
        "inicio": datas[0].isoformat(),
        "fim": datas[-1].isoformat(),
        "esperadas": esperadas,
        "observadas": observadas,
        "ausentes": faltas,
        "sem_chave_49": sum(b for _, b in por_h),
        "teto_percentual": round(100 * observadas / esperadas, 4),
        "piso_possivel": 100 * observadas >= PISO_PERCENTUAL * esperadas,
        "perfis_de_lojas": [
            {"dias": dias, "sem_chave_49": sem, "lojas": n}
            for (dias, sem), n in sorted(por_loja.items())
        ],
        # Omitir apenas horizontes em que as duas contagens são zero.
        "excecoes_por_horizonte": [
            {"h": i + 1, "data": datas[i].isoformat(), "ausentes": a, "sem_chave_49": b}
            for i, (a, b) in enumerate(por_h) if a or b
        ],
    }


def calendario(historico: Painel, grade: Painel) -> dict:
    """Compara a grade futura com o histórico, sem escolher cortes de avaliação."""
    if not historico or not grade or not all(historico.values()) or not all(grade.values()):
        raise ValueError("Calendário vazio.")
    if not grade.keys() <= historico.keys():
        raise ValueError("Loja da grade ausente do histórico.")
    inicio = min(map(min, historico.values()))
    origem = max(map(max, historico.values()))
    fim = max(map(max, grade.values()))
    futuro = periodo(origem + DIA, fim)
    esperado = set(futuro)
    if any(dias != esperado for dias in grade.values()):
        raise ValueError("Grade externa com lacunas, sobreposição ou início incorreto.")

    rede, externas = set(historico), set(grade)
    dias_rede = set(periodo(inicio, origem))
    lacuna_2014 = set(periodo(date(2014, 7, 1), date(2014, 12, 31)))
    com_lacuna = set()
    faltas = Counter()
    for loja, dias in historico.items():
        ausentes = dias_rede - dias
        if lacuna_2014 <= ausentes:
            com_lacuna.add(loja)
        faltas.update(ausentes)

    # Compactar dias consecutivos com a mesma quantidade de lojas ausentes.
    intervalos = []
    anterior = None
    for dia, n in sorted(faltas.items()):
        if anterior and dia == anterior + DIA and n == intervalos[-1]["ausentes_por_dia"]:
            intervalos[-1]["fim"] = dia.isoformat()
        else:
            intervalos.append({"inicio": dia.isoformat(), "fim": dia.isoformat(),
                               "ausentes_por_dia": n})
        anterior = dia

    relatorio = {
        "historico": {
            "inicio": inicio.isoformat(), "fim": origem.isoformat(),
            "lojas": len(rede), "dias": len(dias_rede),
            "pares_ausentes": sum(faltas.values()), "intervalos": intervalos,
            "lojas_sem_segundo_semestre_2014": len(com_lacuna),
            "dessas_na_grade": len(com_lacuna & externas),
        },
        "grade": {
            "inicio": futuro[0].isoformat(), "fim": fim.isoformat(),
            "primeiro_h": (futuro[0] - origem).days, "ultimo_h": (fim - origem).days,
            "dias_por_loja": len(futuro), "lojas": len(externas),
            "pares": sum(map(len, grade.values())),
            "sem_chave_49": sum(d - DEFASAGEM not in historico[s]
                                for s in externas for d in futuro),
        },
        "janelas_ilustrativas": {},
    }
    for rotulo, primeiro, ultimo in [
        ("validacao", date(2014, 12, 4), date(2015, 1, 20)),
        ("teste", date(2015, 1, 21), date(2015, 3, 9)),
    ]:
        datas = periodo(primeiro, ultimo)
        relatorio["janelas_ilustrativas"][rotulo] = {
            "rede": janela(historico, rede, datas),
            "painel_externo": janela(historico, externas, datas),
        }
    return relatorio
