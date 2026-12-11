# Base analítica e calendário Rossmann

A base analítica (ABT) tem uma entrada por loja, origem e data-alvo, com 48 horizontes por origem. Mantém todas as chaves da grade. Uma venda passada só entra pela data civil exata, na mesma loja, se o atraso e o recuo couberem antes da origem. As vendas-alvo ficam separadas para avaliação após confirmação. O [dicionário](dicionario_features.md) descreve as colunas.

## Calendário candidato

O diagnóstico consultou apenas as chaves `Store` e `Date` da versão local identificada pelos hashes. As origens estão espaçadas em semanas e alinhadas à origem externa de 31/07/2015. A busca preserva as duas janelas operacionais após OOT e recua quando alguma janela fica abaixo de 95% de presença de chaves. Cada transição deixa pelo menos um dia civil inteiro livre entre a maturidade hipotética e o início do dia de emissão, inclusive com atraso de dois dias.

| Uso | Datas-alvo inclusivas | Chaves históricas presentes / esperadas |
|---|---|---:|
| Validação | 29/03 a 15/05/2014 | 41.088 / 41.088 |
| Teste | 24/05 a 10/07/2014 | 39.288 / 41.088 |
| OOT | 14/02 a 02/04/2015 | 41.088 / 41.088 |
| Operação histórica reservada | 11/04 a 28/05/2015 | 41.088 / 41.088 |
| Comparação posterior reservada | 06/06 a 23/07/2015 | 41.088 / 41.088 |
| Grade externa | 01/08 a 17/09/2015 | Sem vendas observadas na grade |

A janela de teste tem 95,62% de presença, apenas 254 chaves acima do mínimo inteiro de 39.034. Se mais de 254 das vendas presentes estiverem inválidas ou imaturas, ela fica abaixo do piso. Com folga calculada para atraso de dois dias, o treino candidato tem 50 origens semanais entre 22/02/2013 e 31/01/2014, com último alvo em 20/03/2014. Há 2.054.400 combinações de loja, origem e data-alvo presentes, incluindo alvos que se repetem entre origens de treino. A mesma última origem também vale para atrasos zero e um, pois a próxima origem semanal deixaria folga insuficiente antes da emissão.

No OOT candidato, o lag de 49 dias tem 40.188 chaves potencialmente utilizáveis para atrasos de zero ou um dia, sem recuo adicional. Com atraso de dois dias, o número cai para 39.332. O cálculo separa chave histórica ausente de indisponibilidade pela fronteira temporal. A maturidade real, a duração da avaliação e o tempo de aprovação ainda precisam ser comprovados. Os cortes continuam candidatos.

Para reproduzir com a cópia local identificada, execute na raiz do repositório.

```text
python -X utf8 -m src.cortes_rossmann
```

O relatório agregado inclui atrasos de zero a dois dias, recuos de zero e um dia e folga por transição. Mantenha a saída em área privada.

## Consulta no Databricks

Abra [01_abt_rossmann.py](../notebooks/01_abt_rossmann.py) com os arquivos do projeto acessíveis na mesma pasta de trabalho. Informe os nomes qualificados e as versões Delta da tabela histórica tipada com `Store`, `Date` e `Sales` e da grade externa com `Id`, `Store` e `Date`. Informe a lista de origens, atrasos e recuos em `origens_json`.

```json
[{"origem":"2014-03-28","atraso":2,"recuo":0}]
```

O exemplo usa a hipótese diária de maturação. Com histórico real de publicação, informe também `zona_civil`, `PublicadoUs` em microssegundos UTC e `decisao` com fuso em cada origem. O dia civil da publicação é derivado do instante e do fuso. Use somente um modo por execução. A grade Delta deve coincidir com o digest canônico das chaves verificadas. A consulta imprime a contagem de chaves e deixa o DataFrame `abt` disponível no notebook. As provas locais executam a consulta em SQLite com funções de calendário equivalentes às do Databricks. Registre o resultado, as verificações de disponibilidade e as referências Delta antes de materializar a ABT e suas partições. Para a futura gravação, use um nome qualificado de destino novo, em um schema autorizado, com `abt.write.format("delta").mode("errorifexists").saveAsTable(destino)`. Após gravar, registre as versões de entrada e saída obtidas no histórico, parâmetros de origem e atraso, cardinalidade, esquema e digest das chaves. A mesma relação entre fonte e destino deve constar para cada partição. A execução registrada até aqui é local, com microcasos.

## Pipeline

O pipeline recebe as entradas da ABT. `ajustar_pipeline(treino)` aprende as categorias de loja e as medianas dos lags a partir do treino do corte. `transformar(entradas)` usa o estado congelado e produz colunas com ordem declarada. Lojas inéditas têm categoria explícita. Cada lag ganha indicador de ausência. Um lag inteiramente ausente no treino fica desativado na inferência. O estado pode ser preservado com `para_json()` e recarregado com `PipelineRossmann.de_json()`.

Para um recorte já separado em DataFrames `treino` e `validacao`, converta as linhas com `Entrada(**linha.asDict())`, conforme o exemplo abaixo. O identificador da versão Delta e a política do corte devem acompanhar o JSON do estado.

```python
from src.pipeline_rossmann import ajustar_pipeline
from src.regras_temporais import Entrada

estado = ajustar_pipeline(Entrada(**linha.asDict()) for linha in treino.toLocalIterator())
transformada = estado.transformar(
    Entrada(**linha.asDict()) for linha in validacao.toLocalIterator()
)
```

O componente mantém a unidade das vendas anteriores, sem escalonamento nem truncamento, para os primeiros modelos de árvore. Qualquer transformação adicional para outra família precisa ser ajustada no treino. A transformação foi exercitada com casos fictícios. A execução sobre a ABT versionada ainda precisa ser registrada antes de usar a saída em um experimento.

Houve apoio do OpenAI Codex na implementação, documentação, testes e revisão.


## Cortes materializados no Databricks (Onda 2)

- **Tabela base:** `workspace.rossmann.abt_rossmann` (sem `Customers`, com lags por loja `sales_lag_7d`, `sales_lag_28d` e `sales_ma_28d_lag8`)
- **Partições cronológicas:**
  - `workspace.rossmann.abt_treino`: `857.764` linhas (`2013-01-01` a `2015-03-10`, `1.115` lojas)
  - `workspace.rossmann.abt_validacao`: `53.520` linhas (`2015-03-11` a `2015-04-27`, `1.115` lojas)
  - `workspace.rossmann.abt_teste`: `53.520` linhas (`2015-04-28` a `2015-06-14`, `1.115` lojas)
  - `workspace.rossmann.abt_oot`: `52.405` linhas (`2015-06-15` a `2015-07-31`, `1.115` lojas)
