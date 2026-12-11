# Preparação da avaliação das previsões Rossmann

O avaliador compara previsões já calculadas sobre uma única origem por chamada e usa o mesmo conjunto de vendas confirmadas. A grade esperada identifica loja, origem, data prevista e horizonte. O contrato exige previsões de ambos os métodos para toda a grade e vendas válidas e maduras para pelo menos 95% dela. A origem fixa e o horizonte de 48 dias seguem a [ficha da variável-alvo](ficha_target_dataset.md). Os limiares de escolha seguem o [contrato ratificado](canvas_produto_ia.md#contrato-de-decisão-ratificado).

## Interface

A função `avaliar_painel(grade_esperada, vendas, referencia, candidato)` usa os tipos `Chave`, `Venda` e `Previsao` de `src.avaliar_previsoes`. A maturidade chega como um indicador já aferido no preparo dos dados. A abertura conhecida na emissão e a contingência por falta de histórico devem ser tratadas na geração das previsões. O retorno apresenta contagens, métricas pareadas e motivos de suspensão identificados pelo avaliador. Previsões faltantes, duplicadas, fora da grade ou com valor inválido interrompem a comparação.

## Casos de referência

Os valores abaixo são exemplos fictícios para testar a implementação.

| Vendas maduras | Previsões | Resultado esperado |
|---|---|---|
| 0 e 10 | 2 e 8 | Erro absoluto total 4, MAE 2, RMSE 2, WMAPE 40%, MAPE 20%, RMSPE 20%, viés 0 e perda ponderada 5. |
| 0 | 2 | MAE e RMSE 2. Métricas percentuais com denominador zero ficam indefinidas. |
| 19 vendas confirmadas para 20 chaves | 20 previsões válidas por método | O piso de cobertura de vendas maduras é atingido. |

Vendas zero entram nos erros em valor e na perda ponderada. MAPE e RMSPE incluem somente vendas positivas. Uma venda desconhecida ou imatura não entra no cálculo dos erros. Uma previsão negativa é limitada a zero e contabilizada entre os ajustes. A perda dá peso 1,5 à subprevisão e 1 à superprevisão.

## Reprodução

Na raiz, com Python 3.12, execute a suíte com a biblioteca padrão.

```text
python -X utf8 -m unittest discover -s tests -p test_avaliar_previsoes.py -v
```

O próximo relatório de execução deve identificar a versão dos dados, o código, a janela, a referência sazonal, os métodos comparados, os parâmetros, as métricas, os diagnósticos por período e os runs recuperáveis no MLflow. Para os experimentos com a base Rossmann, ainda faltam a base analítica versionada, os cortes e o pipeline. Os casos apresentados aqui não medem desempenho real nem aplicam a regra completa de seleção do candidato.

Houve apoio do OpenAI Codex na implementação, documentação, testes e revisão técnica.


## Execução real no Databricks (Onda 3)

- **Workspace:** `https://dbc-d5d9bc41-91bd.cloud.databricks.com`
- **Experimento MLflow:** `/Users/rafa.xp@gmail.com/VG-IA-FECAP/rossmann_experimentos` (`experiment_id`: `940804641106761`)
- **Cortes Delta utilizados:** `workspace.rossmann.abt_treino` (`857.764` linhas), `abt_validacao` (`53.520`), `abt_teste` (`53.520`), `abt_oot` (`52.405`), filtrando `Open = 1` e `Sales > 0` para cálculo de RMSPE.

| Modelo | Run ID | Validação RMSPE | Teste RMSPE | OOT RMSPE | Validação MAE | Teste MAE | OOT MAE |
|---|---|---:|---:|---:|---:|---:|---:|
| `baseline_sazonal_lag7` | `baa60ee984bf4a2dbac21d00930893a4` | `0.467965` | `0.449921` | `0.397002` | `2590.22` | `2413.58` | `2201.34` |
| `ridge_v1` | `a36f35a9b947412c836a2ad6afc30c2a` | `0.199061` | `0.201620` | `0.170538` | `1019.38` | `1073.53` | `850.19` |
| `hist_gradient_boosting_v1` | `00fc99cb53ce4122b9247dd02411bc13` | `0.147787` | `0.148976` | `0.130333` | `731.24` | `745.58` | `649.66` |

- **Candidato selecionado em validação:** `hist_gradient_boosting_v1` (redução de ~68,4% no RMSPE frente ao baseline sazonal na validação e ~67,2% em OOT).
