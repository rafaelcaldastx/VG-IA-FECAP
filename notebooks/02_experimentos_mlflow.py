# Databricks notebook source
# MAGIC %md
# MAGIC # 02 · Experimentos Rossmann (MLflow + Unity Catalog)
# MAGIC Compara baseline sazonal (`sales_lag_7d`) e modelos candidatos sobre os cortes cronológicos da ABT.

# COMMAND ----------
import json
import numpy as np
import pandas as pd
import mlflow
import mlflow.sklearn
from mlflow.models import infer_signature
from mlflow.tracking import MlflowClient
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

# COMMAND ----------
mlflow.set_registry_uri("databricks-uc")
EXP_NAME = "/Users/rafa.xp@gmail.com/VG-IA-FECAP/rossmann_experimentos"
mlflow.set_experiment(EXP_NAME)

FEATURES_NUM = [
    "DayOfWeek", "Promo", "SchoolHoliday", "CompetitionDistance", "Promo2",
    "Ano", "Mes", "Dia", "SemanaAno", "sales_lag_7d", "sales_lag_28d", "sales_ma_28d_lag8"
]
FEATURES_CAT = ["StateHoliday", "StoreType", "Assortment"]
FEATURES = FEATURES_NUM + FEATURES_CAT

def carregar_corte(tabela: str) -> pd.DataFrame:
    df = spark.table(tabela).toPandas()
    df = df[(df["Open"] == 1) & (df["Sales"] > 0)].copy()
    for c in FEATURES_CAT:
        df[c] = df[c].astype(str)
    return df

df_treino = carregar_corte("workspace.rossmann.abt_treino")
df_val = carregar_corte("workspace.rossmann.abt_validacao")
df_teste = carregar_corte("workspace.rossmann.abt_teste")
df_oot = carregar_corte("workspace.rossmann.abt_oot")

def avaliar(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    y_pred = np.clip(y_pred, 0.0, None)
    rmspe = float(np.sqrt(np.mean(((y_true - y_pred) / y_true) ** 2)))
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    return {"rmspe": round(rmspe, 6), "mae": round(mae, 2), "rmse": round(rmse, 2)}

# COMMAND ----------
resultados = []

# 1. Baseline sazonal (lag 7 dias)
with mlflow.start_run(run_name="baseline_sazonal_lag7") as run:
    mlflow.set_tag("modelo", "baseline_sazonal_lag7")
    mlflow.set_tag("origem_dados", "workspace.rossmann.abt_*")
    metricas = {}
    for nome, df in [("treino", df_treino), ("validacao", df_val), ("teste", df_teste), ("oot", df_oot)]:
        pred = df["sales_lag_7d"].fillna(df["sales_ma_28d_lag8"]).fillna(0.0).to_numpy()
        m = avaliar(df["Sales"].to_numpy(), pred)
        for k, v in m.items():
            mlflow.log_metric(f"{nome}_{k}", v)
        metricas[nome] = m
    resultados.append({"run_id": run.info.run_id, "modelo": "baseline_sazonal_lag7", "metricas": metricas})

# 2. Ridge
prep_ohe = ColumnTransformer([
    ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), FEATURES_NUM),
    ("cat", OneHotEncoder(handle_unknown="ignore"), FEATURES_CAT),
])
pipe_ridge = Pipeline([("prep", prep_ohe), ("reg", Ridge(alpha=10.0, random_state=42))])

with mlflow.start_run(run_name="ridge_v1") as run:
    mlflow.set_tag("modelo", "ridge_v1")
    mlflow.log_param("alpha", 10.0)
    pipe_ridge.fit(df_treino[FEATURES], df_treino["Sales"])
    metricas = {}
    for nome, df in [("treino", df_treino), ("validacao", df_val), ("teste", df_teste), ("oot", df_oot)]:
        pred = pipe_ridge.predict(df[FEATURES])
        m = avaliar(df["Sales"].to_numpy(), pred)
        for k, v in m.items():
            mlflow.log_metric(f"{nome}_{k}", v)
        metricas[nome] = m
    sig = infer_signature(df_treino[FEATURES].head(5), pipe_ridge.predict(df_treino[FEATURES].head(5)))
    mlflow.sklearn.log_model(pipe_ridge, "model", signature=sig)
    resultados.append({"run_id": run.info.run_id, "modelo": "ridge_v1", "metricas": metricas})

# 3. HistGradientBoosting
prep_ord = ColumnTransformer([
    ("num", SimpleImputer(strategy="median"), FEATURES_NUM),
    ("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), FEATURES_CAT),
])
pipe_hgb = Pipeline([
    ("prep", prep_ord),
    ("reg", HistGradientBoostingRegressor(max_iter=150, max_depth=8, learning_rate=0.08, random_state=42)),
])

with mlflow.start_run(run_name="hist_gradient_boosting_v1") as run:
    mlflow.set_tag("modelo", "hist_gradient_boosting_v1")
    mlflow.log_params({"max_iter": 150, "max_depth": 8, "learning_rate": 0.08, "random_state": 42})
    pipe_hgb.fit(df_treino[FEATURES], df_treino["Sales"])
    metricas = {}
    for nome, df in [("treino", df_treino), ("validacao", df_val), ("teste", df_teste), ("oot", df_oot)]:
        pred = pipe_hgb.predict(df[FEATURES])
        m = avaliar(df["Sales"].to_numpy(), pred)
        for k, v in m.items():
            mlflow.log_metric(f"{nome}_{k}", v)
        metricas[nome] = m
    sig = infer_signature(df_treino[FEATURES].head(5), pipe_hgb.predict(df_treino[FEATURES].head(5)))
    mlflow.sklearn.log_model(pipe_hgb, "model", signature=sig)
    resultados.append({"run_id": run.info.run_id, "modelo": "hist_gradient_boosting_v1", "metricas": metricas})

# COMMAND ----------
# Seleciona melhor candidato na validacao (menor RMSPE) e registra no Unity Catalog
candidatos = [r for r in resultados if r["modelo"] != "baseline_sazonal_lag7"]
melhor = min(candidatos, key=lambda r: r["metricas"]["validacao"]["rmspe"])
MODEL_NAME = "workspace.rossmann.rossmann_sales_model"
mv = mlflow.register_model(f"runs:/{melhor['run_id']}/model", MODEL_NAME)
client = MlflowClient()
client.set_registered_model_alias(MODEL_NAME, "challenger", mv.version)

saida = {
    "experimento": EXP_NAME,
    "modelo_uc": MODEL_NAME,
    "versao_registrada": mv.version,
    "alias": "challenger",
    "selecionado": melhor["modelo"],
    "resultados": resultados,
}
print("RESUMO_ONDA3_JSON=" + json.dumps(saida))
dbutils.notebook.exit(json.dumps(saida))
