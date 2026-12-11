# Dicionário preliminar de variáveis para a previsão Rossmann

A previsão de vendas diárias usa uma origem fixa e 48 dias por loja. Este dicionário descreve o componente de regras temporais, exercitado apenas com exemplos fictícios. A definição de origem, horizonte, alvo e cobertura usa a [ficha de dados](ficha_target_dataset.md).

## Chave e variáveis implementadas

A chave de cada linha é `(loja, origem, data_alvo)`. A lista de lojas e origens é fornecida pelo chamador. Uma lacuna de histórico preserva a chave de previsão.

| Campo | Tipo e origem | Cálculo e janela | Disponibilidade, risco e tratamento |
|---|---|---|---|
| `loja` | Inteiro categórico, painel informado | Identificador estável da loja | Usar como categoria em eventual pipeline. O código da loja não tem sentido ordinal. Preservar lojas sem histórico e tratar categorias inéditas com transformação ajustada no treino. |
| `origem` | Data civil da emissão | Último dia de referência `O` | Fixa por emissão. Chave para rastreabilidade. |
| `data_alvo` | Data civil, derivada da origem | `O + h` | Determinística. Identifica a data prevista, inclusive em fins de mês e ano. |
| `horizonte` | Inteiro, calendário | `h` de 1 a 48 inclusive | Conhecido na emissão. |
| `dia_semana` | Inteiro, calendário | Dia ISO de `data_alvo`, segunda-feira = 1 e domingo = 7 | Conhecido na emissão e calculado sem consultar vendas ou agendas externas. |
| `mes` | Inteiro, calendário | Mês civil de `data_alvo`, janeiro = 1 | Conhecido na emissão. |
| `venda_lag_42` | Inteiro não negativo ou ausente, histórico da mesma loja | Venda em `data_alvo − 42 dias` | Só buscar se `42 ≥ h + d + b` e houver registro disponível da mesma loja. Sempre indisponível a partir de `h=43`. |
| `venda_lag_49` | Inteiro não negativo ou ausente, histórico da mesma loja | Venda em `data_alvo − 49 dias` | Só buscar se `49 ≥ h + d + b` e houver registro disponível. Em `h=48`, exige `d + b ≤ 1`. |

As regras usam atraso `d` em dias completos e recuo operacional `b`. No cenário fictício sem horário explícito, uma venda observada em `t` torna-se elegível ao fim do dia civil `t + d`. O último dia elegível é `O − b`. No modo com horários, informar uma decisão com fuso por origem. O componente exige um horário válido para cada origem informada. No fuso da decisão, só são elegíveis versões publicadas entre a data civil da venda e o último dia permitido, inclusive. O instante da publicação também deve ser anterior ou igual ao da decisão. Se houver revisões, vale a última versão disponível. Empates de instante ou ordem de versões desconhecida são rejeitados. Sem horário de disponibilidade para a venda, o modo com horários deixa a entrada ausente.

Ausência na data exata, registro nulo ou registro indisponível produz `None`. O componente preserva zero como valor conhecido. Dados inválidos de venda, como negativos ou frações, geram falha. O diagnóstico contabiliza ausências por variável, loja e horizonte. O cálculo de cobertura de rótulos mantém o denominador da grade e conta vendas válidas e maduras segundo a hipótese de atraso e recuo. O piso ratificado é 95%. A exigência de previsão válida para 100% da grade por método será medida quando houver previsões.

## Exclusões e condições para futuras entradas

| Campo ou proposta | Condição |
|---|---|
| `Sales` do dia-alvo, vendas futuras ou ainda imaturas e seus derivados | Mantidos fora das entradas. As vendas de avaliação são vinculadas em tabela separada após passar pelo controle de maturidade. |
| `Customers` do dia previsto e proxies sem prova de disponibilidade | Excluídos. Alterar `Customers` nos microcasos preserva entradas e máscaras. |
| `Id` de submissão | Identificador da entrega externa. Excluído das entradas de previsão. |
| `Open` realizado, promoção, feriados estaduais ou escolares, `Promo2`, sortimento e cadastro de concorrência | Fora do cenário principal. Para avaliar versões planejadas, exigir registro da vigência e prova de que o valor estava disponível em `O`. A presença de um campo na grade externa é insuficiente para provar essa condição em origens anteriores. |
| Médias de 7 e 28 dias | Proposta para avaliação futura. Usar janela de datas civis terminada em `O − d − b` ou antes, verificar a disponibilidade de cada observação e documentar lacunas. |

O diagnóstico trabalha em memória, com Python 3.12 e biblioteca padrão. A suíte usa somente exemplos fictícios. Nenhuma dependência externa precisa ser instalada.

```text
python -X utf8 -m unittest discover -s tests -v
```

A consulta SQL e o pipeline de pré-processamento estão disponíveis. As partições reais e a aplicação desses componentes no Databricks seguem pendentes. O pipeline deverá aprender categorias, imputações, limites de outliers e escalas somente no treino de cada corte. Aplicar a transformação congelada à validação, teste e período posterior reservado, com teste específico para nulos e categorias inéditas. Os cenários fictícios de atraso de 0, 1 e 2 dias ajudam a testar a lógica. Para escolher os cortes reais, medir disponibilidade e cobertura com a fonte autorizada e reservar folga operacional.

Houve apoio do OpenAI Codex na implementação dos controles, nos testes e neste dicionário. A decisão sobre variáveis e cortes cabe ao grupo.

## Saída do pré-processamento

A transformação mantém horizonte, dia da semana e mês em ordem fixa. Cada lag tem uma coluna numérica e seu indicador de ausência. O treino define a mediana de imputação e as categorias de loja. Uma coluna de lag inteiramente ausente no treino fica desativada, com valor 0 e indicador de ausência 1, inclusive na inferência. Para uma loja inédita, a categoria `loja_desconhecida` recebe 1. A representação é esparsa, com zero implícito para categorias inativas. Origem, data-alvo e venda-alvo ficam fora das entradas do estimador. O [guia da ABT](abt_rossmann.md) mostra como ajustar, transformar e recarregar o estado.
