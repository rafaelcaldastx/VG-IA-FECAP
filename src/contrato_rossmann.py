"""Validação local dos CSVs. Retém somente contagens e chaves do calendário."""

import csv
from collections import defaultdict
from collections.abc import Iterator
from datetime import date
from pathlib import Path

CABECALHOS = {
    "store.csv": [
        "Store", "StoreType", "Assortment", "CompetitionDistance",
        "CompetitionOpenSinceMonth", "CompetitionOpenSinceYear", "Promo2",
        "Promo2SinceWeek", "Promo2SinceYear", "PromoInterval",
    ],
    "train.csv": [
        "Store", "DayOfWeek", "Date", "Sales", "Customers", "Open", "Promo",
        "StateHoliday", "SchoolHoliday",
    ],
    "test.csv": [
        "Id", "Store", "DayOfWeek", "Date", "Open", "Promo", "StateHoliday",
        "SchoolHoliday",
    ],
    "sample_submission.csv": ["Id", "Sales"],
}
_OPCIONAIS = {
    "store.csv": {
        "CompetitionDistance", "CompetitionOpenSinceMonth", "CompetitionOpenSinceYear",
        "Promo2SinceWeek", "Promo2SinceYear", "PromoInterval",
    },
    "test.csv": {"Open"},
}
_INTERVALOS = {"Jan,Apr,Jul,Oct", "Feb,May,Aug,Nov", "Mar,Jun,Sept,Dec"}


def _ler(pasta: Path, nome: str, resumo: dict) -> Iterator[list[str]]:
    campos = CABECALHOS[nome]
    opcionais = _OPCIONAIS.get(nome, set())
    nulos = resumo["nulos"][nome] = dict.fromkeys(campos, 0)
    total = 0
    try:
        with (pasta / nome).open(encoding="utf-8", newline="") as arquivo:
            leitor = csv.reader(arquivo, strict=True)
            if next(leitor, None) != campos:
                raise ValueError(f"{nome} com cabeçalho divergente")
            for linha in leitor:
                if len(linha) != len(campos):
                    raise ValueError(f"{nome} com largura divergente")
                if "" in linha or "NA" in linha:
                    for i, valor in enumerate(linha):
                        if valor in ("", "NA"):
                            campo = campos[i]
                            if campo not in opcionais:
                                raise ValueError(f"{nome} com {campo} obrigatório nulo")
                            nulos[campo] += 1
                            linha[i] = ""
                total += 1
                yield linha
    except (OSError, UnicodeError, csv.Error):
        raise ValueError(f"{nome} ilegível ou CSV malformado") from None
    if not total:
        raise ValueError(f"{nome} sem registros")
    resumo["linhas"][nome] = total


def _inteiro(texto: str, campo: str, minimo: int = 0, maximo: int | None = None) -> int:
    if texto.isascii() and texto.isdecimal():
        try:
            valor = int(texto)
        except ValueError:
            raise ValueError(f"{campo} excede o limite de dígitos") from None
        if valor >= minimo and (maximo is None or valor <= maximo):
            return valor
    raise ValueError(f"{campo} fora do domínio inteiro")


def _cadastro(pasta: Path, resumo: dict) -> set[int]:
    lojas = set()
    anomalias = resumo["anomalias"]["store.csv"] = {
        "mes_ano_incompletos": 0,
        "semana_ano_incompletos": 0,
        "promo2_sem_detalhes_completos": 0,
        "detalhes_sem_promo2": 0,
    }
    for linha in _ler(pasta, "store.csv", resumo):
        chave, tipo, mix, distancia, mes, ano, promo2, semana, inicio, intervalo = linha
        loja = _inteiro(chave, "Store", 1)
        if loja in lojas:
            raise ValueError("Store duplicada em store.csv")
        lojas.add(loja)
        if tipo not in {"a", "b", "c", "d"} or mix not in {"a", "b", "c"}:
            raise ValueError("StoreType ou Assortment fora do domínio")
        if distancia:
            _inteiro(distancia, "CompetitionDistance")
        if mes:
            _inteiro(mes, "CompetitionOpenSinceMonth", 1, 12)
        if ano:
            _inteiro(ano, "CompetitionOpenSinceYear", 1, 9999)
        if promo2 not in {"0", "1"}:
            raise ValueError("Promo2 fora do domínio")
        if semana:
            _inteiro(semana, "Promo2SinceWeek", 1, 53)
        if inicio:
            _inteiro(inicio, "Promo2SinceYear", 1, 9999)
        if intervalo and intervalo not in _INTERVALOS:
            raise ValueError("PromoInterval fora do domínio")
        anomalias["mes_ano_incompletos"] += bool(mes) != bool(ano)
        anomalias["semana_ano_incompletos"] += bool(semana) != bool(inicio)
        detalhes = (semana, inicio, intervalo)
        if promo2 == "1" and not all(detalhes):
            anomalias["promo2_sem_detalhes_completos"] += 1
        if promo2 == "0" and any(detalhes):
            anomalias["detalhes_sem_promo2"] += 1
    return lojas


def _data(texto: str, dia: str) -> date:
    try:
        data = date.fromisoformat(texto)
    except ValueError:
        raise ValueError("Date inválida") from None
    if data.isoformat() != texto:
        raise ValueError("Date fora do formato YYYY-MM-DD")
    if dia != str(data.isoweekday()):
        raise ValueError("DayOfWeek incompatível com Date")
    return data


def _registrar_id(ids: set[int], texto: str, nome: str) -> None:
    chave = _inteiro(texto, "Id", 1)
    if chave in ids:
        raise ValueError(f"Id duplicado em {nome}")
    ids.add(chave)


def _painel(pasta: Path, nome: str, lojas: set[int], resumo: dict) -> tuple[dict, set[int]]:
    calendario = defaultdict(set)
    ids = set()
    feriados = defaultdict(set)
    situacao = resumo["abertura"][nome] = {"fechada": 0, "desconhecida": 0}
    anomalias = resumo["anomalias"][nome] = {}
    if nome == "train.csv":
        anomalias["aberta_com_venda_zero"] = 0
    for linha in _ler(pasta, nome, resumo):
        if nome == "train.csv":
            chave, dia, texto, vendas, clientes, aberta, promo, estadual, escolar = linha
            valor = _inteiro(vendas, "Sales")
            _inteiro(clientes, "Customers")
            if aberta == "0" and valor > 0:
                raise ValueError("Conflito entre Open e Sales em train.csv")
            if aberta == "1" and valor == 0:
                anomalias["aberta_com_venda_zero"] += 1
        else:
            identificador, chave, dia, texto, aberta, promo, estadual, escolar = linha
            _registrar_id(ids, identificador, nome)
        loja = _inteiro(chave, "Store", 1)
        data = _data(texto, dia)
        datas = calendario[loja]
        if data in datas:
            raise ValueError(f"Par Store e Date duplicado em {nome}")
        datas.add(data)
        if aberta not in {"0", "1", ""} or promo not in {"0", "1"}:
            raise ValueError(f"Open ou Promo fora do domínio em {nome}")
        situacao["fechada"] += aberta == "0"
        situacao["desconhecida"] += aberta == ""
        if estadual not in {"0", "a", "b", "c"} or escolar not in {"0", "1"}:
            raise ValueError(f"StateHoliday ou SchoolHoliday fora do domínio em {nome}")
        if estadual != "0":
            feriados[data].add(estadual)

    # Variação regional é possível. Apenas sinalizar códigos não zero distintos.
    anomalias["datas_com_feriados_estaduais_distintos"] = sum(
        len(codigos) > 1 for codigos in feriados.values()
    )
    # A unicidade já verificada do cadastro garante no máximo um vínculo por chave.
    antes = resumo["linhas"][nome]
    depois = sum(len(datas) for loja, datas in calendario.items() if loja in lojas)
    if antes != depois:
        raise ValueError(f"Store sem cadastro em {nome}")
    resumo["cardinalidade"][nome] = {
        "lojas": len(calendario), "antes": antes, "depois": depois,
    }
    return dict(calendario), ids


def verificar(pasta: Path) -> tuple[dict, dict[int, set[date]], dict[int, set[date]]]:
    """Verifica os quatro contratos e retorna resumo, histórico e grade por loja."""
    resumo = {"linhas": {}, "nulos": {}, "cardinalidade": {}, "abertura": {}, "anomalias": {}}
    lojas = _cadastro(pasta, resumo)
    historico, _ = _painel(pasta, "train.csv", lojas, resumo)
    grade, ids = _painel(pasta, "test.csv", lojas, resumo)
    amostra = set()
    for identificador, vendas in _ler(pasta, "sample_submission.csv", resumo):
        _registrar_id(amostra, identificador, "sample_submission.csv")
        _inteiro(vendas, "Sales da amostra")
    if ids != amostra:
        raise ValueError("Conjuntos de Id divergentes em test.csv e sample_submission.csv")
    resumo["ids_em_comum"] = len(ids)
    return resumo, historico, grade
