# Databricks notebook source
# MAGIC %md
# MAGIC # Diagnóstico do ambiente
# MAGIC Execute em compute serverless com Python 3.12. Use somente as constantes abaixo.
# MAGIC Registre a versão do ambiente e compare o resultado SQL com (2, 3, ação).

# COMMAND ----------

import platform
import sys
from datetime import datetime, timezone

print(datetime.now(timezone.utc).isoformat(), "Python", platform.python_version())
if sys.version_info[:2] != (3, 12):
    raise RuntimeError("Selecione um ambiente com Python 3.12 e execute novamente.")
print("Python OK | ação")

# COMMAND ----------

# MAGIC %sql
# MAGIC WITH controle AS (
# MAGIC     SELECT 1 AS valor UNION ALL SELECT 2
# MAGIC )
# MAGIC SELECT COUNT(*) AS linhas, SUM(valor) AS total, 'ação' AS texto
# MAGIC FROM controle;
