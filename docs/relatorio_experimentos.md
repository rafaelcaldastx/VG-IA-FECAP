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
