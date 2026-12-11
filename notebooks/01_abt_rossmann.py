# Databricks notebook source
# MAGIC %md
# MAGIC # Consulta da ABT Rossmann
# MAGIC Abra o notebook no checkout do projeto. Informe tabelas Delta tipadas, versões e origens documentadas.
# MAGIC O histórico traz Store, Date e Sales. A grade traz Id, Store e Date.
# MAGIC Para usar a disponibilidade comprovada, inclua PublicadoUs (BIGINT de microssegundos UTC desde 1970)
# MAGIC no histórico. A consulta deriva o dia da publicação a partir do instante e do fuso civil.
# MAGIC Cada origem nesse modo recebe uma decisão ISO 8601 com fuso. No modo hipotético, omita decisão.
# MAGIC A consulta devolve somente entradas, mantém a grade e registra a contagem. A saída não exibe linhas privadas nem grava tabelas.

# COMMAND ----------

import sys
from pathlib import Path

raiz = next(
    (p for p in (Path.cwd(), Path.cwd().parent) if (p / "src/abt_sql.py").is_file()),
    None,
)
if raiz is None:
    raise RuntimeError("Abra este notebook com os arquivos SQL e Python no checkout do projeto.")
sys.path.insert(0, str(raiz))

from src.abt_sql import consultar_abt

for campo in (
    "tabela_historico", "versao_historico", "tabela_grade", "versao_grade", "origens_json", "zona_civil"
):
    dbutils.widgets.text(campo, "")

# COMMAND ----------

abt, linhas = consultar_abt(
    spark,
    tabela_historico=dbutils.widgets.get("tabela_historico"),
    versao_historico=dbutils.widgets.get("versao_historico"),
    tabela_grade=dbutils.widgets.get("tabela_grade"),
    versao_grade=dbutils.widgets.get("versao_grade"),
    origens_json=dbutils.widgets.get("origens_json"),
    zona_civil=dbutils.widgets.get("zona_civil") or None,
)
print(f"ABT consultada com {linhas} chaves únicas.")
