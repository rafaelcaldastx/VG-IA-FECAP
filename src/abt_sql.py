"""Entradas da ABT com leitura de versões Delta identificadas."""

import json
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

from src.regras_temporais import HORIZONTE, LAGS

TABELA = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*){2}")
RELACOES = ("abt_lojas", "abt_origens", "abt_horizontes", "abt_vendas")
MAIOR_DEFASAGEM = max(LAGS)
EPOCA_UTC = datetime(1970, 1, 1, tzinfo=timezone.utc)
MICROSSEGUNDO = timedelta(microseconds=1)


@dataclass(frozen=True)
class Origem:
    dia: date
    atraso: int
    recuo: int
    decisao_us: int | None = None


def carregar_origens(texto: str, zona_civil: str | None = None) -> tuple[Origem, ...]:
    """Lê origens explícitas. Liga horários de decisão à data civil da fonte."""
    dados = json.loads(texto)
    if not isinstance(dados, list) or not dados:
        raise ValueError("Informe uma lista não vazia de origens.")
    origens = []
    for dado in dados:
        if not isinstance(dado, dict) or not {"origem", "atraso", "recuo"} <= set(dado) <= {
            "origem", "atraso", "recuo", "decisao"
        }:
            raise ValueError("Cada origem deve informar origem, atraso e recuo.")
        if not isinstance(dado["origem"], str):
            raise ValueError("Informe a origem como data civil ISO 8601.")
        dia = date.fromisoformat(dado["origem"])
        if dado["origem"] != dia.isoformat():
            raise ValueError("Informe a origem no formato AAAA-MM-DD.")
        atraso, recuo = dado["atraso"], dado["recuo"]
        if any(type(dias) is not int or dias < 0 for dias in (atraso, recuo)):
            raise ValueError("Atraso e recuo devem ser inteiros não negativos.")
        instante_us = None
        if "decisao" in dado:
            if not zona_civil or not isinstance(dado["decisao"], str):
                raise ValueError("Informe decisão com fuso e a zona civil da publicação.")
            instante = datetime.fromisoformat(dado["decisao"])
            if instante.utcoffset() is None or instante.astimezone(ZoneInfo(zona_civil)).date() != dia:
                raise ValueError("A decisão deve ter fuso e corresponder à origem na zona civil da fonte.")
            instante_us = (instante.astimezone(timezone.utc) - EPOCA_UTC) // MICROSSEGUNDO
        origens.append(Origem(dia, atraso, recuo, instante_us))
    if len({origem.dia for origem in origens}) != len(origens):
        raise ValueError("As origens devem ter datas únicas.")
    if len({origem.decisao_us is None for origem in origens}) != 1:
        raise ValueError("Use um único modo de disponibilidade por execução.")
    return tuple(origens)


def _delta(spark, nome: str, versao: str):
    if not isinstance(nome, str) or not TABELA.fullmatch(nome):
        raise ValueError("Informe a tabela no formato catalogo.schema.tabela.")
    if not isinstance(versao, str) or not re.fullmatch(r"[0-9]{1,19}", versao):
        raise ValueError("Informe a versão Delta como inteiro não negativo.")
    if int(versao) > 2**63 - 1:
        raise ValueError("Versão Delta fora do intervalo suportado.")
    qualificado = ".".join(f"`{parte}`" for parte in nome.split("."))
    return spark.sql(f"SELECT * FROM {qualificado} VERSION AS OF {int(versao)}")


def _exigir_tipos(df, campos: dict[str, set[str]]) -> None:
    tipos = {campo.name: campo.dataType.typeName() for campo in df.schema.fields}
    if any(tipos.get(nome) not in aceitos for nome, aceitos in campos.items()):
        raise ValueError("Tipos ou colunas da tabela Delta divergem do contrato da ABT.")


def _tem_linha(df) -> bool:
    return df.limit(1).count() > 0


def _unicas(df, colunas: tuple[str, ...]) -> bool:
    return not _tem_linha(df.groupBy(*colunas).count().where("count > 1"))


def consultar_abt(
    spark,
    *,
    tabela_historico: str,
    versao_historico: str,
    tabela_grade: str,
    versao_grade: str,
    origens_json: str,
    zona_civil: str | None = None,
    caminho_sql: Path | None = None,
):
    """Prepara uma consulta Spark somente de leitura e devolve o DataFrame e a contagem."""
    origens = carregar_origens(origens_json, zona_civil)
    comprovado = origens[0].decisao_us is not None
    historico = _delta(spark, tabela_historico, versao_historico)
    grade = _delta(spark, tabela_grade, versao_grade)
    inteiros = {"byte", "short", "integer", "long"}
    campos_historico = {"Store": inteiros, "Date": {"date"}, "Sales": inteiros}
    if comprovado:
        campos_historico.update({"PublicadoDia": {"date"}, "PublicadoUs": {"long"}})
    _exigir_tipos(historico, campos_historico)
    if not comprovado and {"PublicadoDia", "PublicadoUs"} & set(historico.columns):
        raise ValueError("O histórico possui colunas de publicação. Informe decisões com horário.")
    _exigir_tipos(grade, {"Store": inteiros, "Date": {"date"}, "Id": inteiros})

    if _tem_linha(grade.where("Store IS NULL OR Store < 1 OR `Date` IS NULL OR Id IS NULL OR Id < 1")):
        raise ValueError("A grade Delta contém chaves inválidas.")
    if not _unicas(grade, ("Store", "Date")) or not _unicas(grade, ("Id",)):
        raise ValueError("A grade Delta contém chaves duplicadas.")
    lojas = grade.selectExpr("Store AS loja").distinct()
    total_lojas = lojas.count()
    assinatura = grade.selectExpr("MIN(`Date`) AS inicio", "MAX(`Date`) AS fim").first()
    if (
        not total_lojas
        or (assinatura.fim - assinatura.inicio).days + 1 != HORIZONTE
        or grade.count() != total_lojas * HORIZONTE
    ):
        raise ValueError("A grade Delta deve ter os mesmos 48 dias para cada loja.")

    colunas = ["Store AS loja", "`Date` AS dia", "Sales AS valor"]
    if comprovado:
        colunas.extend(["PublicadoDia AS publicado_dia", "PublicadoUs AS publicado_us"])
    else:
        colunas.extend(["CAST(NULL AS DATE) AS publicado_dia", "CAST(NULL AS BIGINT) AS publicado_us"])
    vendas = historico.selectExpr(*colunas)
    if _tem_linha(vendas.where("loja IS NULL OR loja < 1 OR dia IS NULL OR valor < 0")):
        raise ValueError("O histórico Delta contém chaves inválidas ou venda negativa.")
    if comprovado and _tem_linha(vendas.where("(publicado_dia IS NULL) <> (publicado_us IS NULL)")):
        raise ValueError("O histórico Delta contém uma publicação com data ou instante ausente.")
    if not _unicas(vendas, ("loja", "dia", "publicado_us")):
        raise ValueError("O histórico Delta contém versões duplicadas.")
    if comprovado and _tem_linha(
        vendas.groupBy("loja", "dia").count().where("count > 1")
        .join(vendas.where("publicado_us IS NULL"), ["loja", "dia"], "left_semi")
    ):
        raise ValueError("Não é possível ordenar as versões do histórico Delta.")

    # Valores acima da maior defasagem já tornam todos os lags indisponíveis.
    # Limitar os parâmetros do SQL preserva esse resultado e evita overflow.
    df_origens = spark.createDataFrame(
        [(o.dia, min(o.atraso, MAIOR_DEFASAGEM), min(o.recuo, MAIOR_DEFASAGEM), o.decisao_us) for o in origens],
        "origem DATE, atraso INT, recuo INT, decisao_us BIGINT",
    )
    horizontes = spark.range(1, HORIZONTE + 1).selectExpr("CAST(id AS INT) AS horizonte")
    caminho = caminho_sql or Path(__file__).resolve().parents[1] / "sql/01_abt_rossmann.sql"
    consulta = caminho.read_text(encoding="utf-8")
    sufixo = uuid4().hex
    visoes = {}
    for nome, df in zip(RELACOES, (lojas, df_origens, horizontes, vendas), strict=True):
        visao = f"{nome}_{sufixo}"
        df.createOrReplaceTempView(visao)
        visoes[nome] = visao
    padrao = r"\b(?:" + "|".join(RELACOES) + r")\b"
    resultado = spark.sql(re.sub(padrao, lambda m: visoes[m.group()], consulta))
    esperado = len(origens) * total_lojas * HORIZONTE
    contagem = resultado.count()
    if contagem != esperado or not _unicas(resultado, ("loja", "origem", "data_alvo")):
        raise RuntimeError("As chaves ou a cardinalidade da ABT divergiram da grade.")
    return resultado, contagem
