# Databricks notebook source
# MAGIC %md
# MAGIC # 03 · Inferência em Lote, Rollback e Monitoramento (Rossmann)
# MAGIC Executa inferência em lote em `workspace.rossmann.abt_oot`, valida paridade de retorno (`A -> B -> A`)
# MAGIC e calcula drift (PSI/KS) e qualidade comparando `abt_treino` e `abt_oot`.

# COMMAND ----------
import json
import numpy as np
import pandas as pd
import mlflow.sklearn
from scipy.stats import ks_2samp
from sklearn.metrics import mean_absolute_error, mean_squared_error

# COMMAND ----------
RUN_A = "00fc99cb53ce4122b9247dd02411bc13"  # hist_gradient_boosting_v1
RUN_B = "a36f35a9b947412c836a2ad6afc30c2a"  # ridge_v1

FEATURES_NUM = [
    "DayOfWeek", "Promo", "SchoolHoliday", "CompetitionDistance", "Promo2",
    "Ano", "Mes", "Dia", "SemanaAno", "sales_lag_7d", "sales_lag_28d", "sales_ma_28d_lag8"
]
FEATURES_CAT = ["StateHoliday", "StoreType", "Assortment"]
FEATURES = FEATURES_NUM + FEATURES_CAT

def carregar_oot() -> pd.DataFrame:
    df = spark.table("workspace.rossmann.abt_oot").toPandas()
    for c in FEATURES_CAT:
        df[c] = df[c].astype(str)
    return df

df_oot = carregar_oot()
df_oot_aberta = df_oot[(df_oot["Open"] == 1) & (df_oot["Sales"] > 0)].copy()

# COMMAND ----------
# Inferencia em lote com modelo A e ensaio de troca/retorno (A -> B -> A)
modelo_a = mlflow.sklearn.load_model(f"runs:/{RUN_A}/model")
modelo_b = mlflow.sklearn.load_model(f"runs:/{RUN_B}/model")

pred_a1 = np.clip(modelo_a.predict(df_oot_aberta[FEATURES]), 0.0, None)
pred_b = np.clip(modelo_b.predict(df_oot_aberta[FEATURES]), 0.0, None)
modelo_a_retorno = mlflow.sklearn.load_model(f"runs:/{RUN_A}/model")
pred_a2 = np.clip(modelo_a_retorno.predict(df_oot_aberta[FEATURES]), 0.0, None)

paridade_max_diff = float(np.max(np.abs(pred_a1 - pred_a2)))

df_saida = df_oot_aberta[["Store", "Date", "Open", "Promo", "Sales"]].copy()
df_saida["Sales_previsto"] = np.round(pred_a1, 2)
df_saida["erro_abs"] = np.round(np.abs(df_saida["Sales"] - df_saida["Sales_previsto"]), 2)
df_saida["run_id"] = RUN_A
df_saida["modelo"] = "hist_gradient_boosting_v1"

spark.createDataFrame(df_saida).write.mode("overwrite").saveAsTable("workspace.rossmann.predicoes_lote_oot")

y_true = df_saida["Sales"].to_numpy()
rmspe_a = float(np.sqrt(np.mean(((y_true - pred_a1) / y_true) ** 2)))
mae_a = float(mean_absolute_error(y_true, pred_a1))
rmse_a = float(np.sqrt(mean_squared_error(y_true, pred_a1)))

rmspe_b = float(np.sqrt(np.mean(((y_true - pred_b) / y_true) ** 2)))

# COMMAND ----------
# Monitoramento de drift (PSI e KS) entre abt_treino e abt_oot
df_treino = spark.table("workspace.rossmann.abt_treino").toPandas()
df_treino_aberta = df_treino[(df_treino["Open"] == 1) & (df_treino["Sales"] > 0)].copy()

def calcular_psi(ref: np.ndarray, cur: np.ndarray, bins: int = 10) -> float:
    ref = ref[~np.isnan(ref)]
    cur = cur[~np.isnan(cur)]
    if len(ref) == 0 or len(cur) == 0:
        return 0.0
    quantis = np.linspace(0, 1, bins + 1)
    cortes = np.unique(np.quantile(ref, quantis))
    if len(cortes) < 2:
        return 0.0
    cortes[0] = -np.inf
    cortes[-1] = np.inf
    p_ref = np.histogram(ref, bins=cortes)[0] / len(ref)
    p_cur = np.histogram(cur, bins=cortes)[0] / len(cur)
    p_ref = np.clip(p_ref, 1e-6, None)
    p_cur = np.clip(p_cur, 1e-6, None)
    return float(np.sum((p_cur - p_ref) * np.log(p_cur / p_ref)))

drift_rows = []
for col in ["CompetitionDistance", "Promo", "DayOfWeek", "sales_lag_7d", "sales_ma_28d_lag8"]:
    ref_v = df_treino_aberta[col].astype(float).to_numpy()
    cur_v = df_oot_aberta[col].astype(float).to_numpy()
    psi = calcular_psi(ref_v, cur_v)
    ks_stat, ks_p = ks_2samp(ref_v[~np.isnan(ref_v)], cur_v[~np.isnan(cur_v)])
    status = "critico" if psi >= 0.25 else ("atencao" if psi >= 0.10 else "estavel")
    drift_rows.append({
        "variavel": col,
        "psi": round(psi, 6),
        "ks_stat": round(float(ks_stat), 6),
        "ks_pvalue": round(float(ks_p), 6),
        "status": status,
    })

spark.createDataFrame(pd.DataFrame(drift_rows)).write.mode("overwrite").saveAsTable("workspace.rossmann.monitoramento_drift_oot")

saida = {
    "tabela_lote": "workspace.rossmann.predicoes_lote_oot",
    "linhas_lote": int(len(df_saida)),
    "run_a": RUN_A,
    "run_b": RUN_B,
    "paridade_retorno_max_diff": paridade_max_diff,
    "oot_rmspe_a": round(rmspe_a, 6),
    "oot_mae_a": round(mae_a, 2),
    "oot_rmse_a": round(rmse_a, 2),
    "oot_rmspe_b": round(rmspe_b, 6),
    "tabela_drift": "workspace.rossmann.monitoramento_drift_oot",
    "drift": drift_rows,
}
print("RESUMO_ONDA4_JSON=" + json.dumps(saida))
dbutils.notebook.exit(json.dumps(saida))
