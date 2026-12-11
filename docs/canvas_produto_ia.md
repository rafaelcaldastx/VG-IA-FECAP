# Canvas do produto de IA

**Previsão diária de vendas por loja**

[VG-IA-FECAP](../README.md#ficha-do-grupo) — Rossmann Store Sales — versão 1.0 de 11/12/2026

**Contrato V02 ratificado integralmente em 11/12/2026 por Bruno Pimentel, dono do modelo.** A decisão abrange a [versão 1.0 original](https://github.com/rafaelcaldastx/VG-IA-FECAP/blob/c5f6baa963a91a4e42a96c53f61025aee1648528/docs/canvas_produto_ia.md), antes de qualquer comparação de desempenho. A ratificação fixa a regra de avaliação. A aprovação de um modelo dependerá de resultados e decisão independente.

## 1. Decisão apoiada

A cada semana, em quais lojas e datas o planejamento comercial deve manter ou rever o plano de vendas e a organização da equipe local?

**Fato documentado.** A avaliação final da disciplina cita Rossmann Store Sales para previsão por loja. A inspeção preliminar do projeto identificou uma grade externa de 856 lojas por 48 dias. Esses números ainda exigem conferência. O alvo é o valor diário de vendas (`Sales`) de cada loja, na unidade monetária da base. O total vendido não revela a quantidade de cada item, a demanda não atendida, o estoque necessário, a margem ou o lucro.

**Premissa operacional.** Propomos uma emissão semanal em lote. Cada emissão usa uma única data de origem e estima os dias seguintes, de 1 a 48. A frequência de revisão é semanal, a previsão é diária. O prazo até que uma venda seja confirmada é outra questão e precisa ser verificado. O lote deve estar disponível antes do primeiro dia previsto, com tempo para revisão. Uma emissão posterior não substitui a anterior na avaliação.

## 2. Quem usa

O responsável pelo planejamento comercial receberia no Databricks uma tabela por loja e data, com a previsão, a referência sazonal e a diferença entre elas. A lista começaria pelas maiores diferenças em valor absoluto. A divergência sinaliza o que conferir, sem indicar qual estimativa está certa.

Se a previsão superar a referência, o gestor local verificaria se há motivo conhecido, como uma promoção já anunciada, para reforçar a operação. Se ficar abaixo, verificaria mudanças de calendário ou de abertura antes de reduzir o plano. Sem evidência suficiente, manteria o plano e registraria a dúvida. O responsável comercial decide com o gestor e registra o plano final, o motivo, a data e a versão consultada.

**Hipótese de negócio.** Com o mesmo tempo de análise, essa ordem de revisão poderia reduzir o erro do plano final. O [piloto proposto no canvas de negócio](ai_business_canvas.md) compararia planos definidos por pessoas. A análise histórica compara previsões e não mede o efeito da intervenção humana.

## 3. Custo do erro

Sejam `y` a venda confirmada, `p` a previsão e `e = p − y`. Um erro negativo indica subprevisão. Um erro positivo indica superprevisão.

| Direção | Consequência possível | Peso ratificado por unidade de erro |
|---|---|---|
| Subprevisão | O gestor pode perceber tarde a necessidade de reforço, com menos tempo para reorganizar a equipe. | a = 1,5 |
| Superprevisão | O gestor pode reservar capacidade desnecessária e ter de redistribuir tarefas. | b = 1,0 |

**Cenário simulado.** A hipótese de que reagir em cima da hora é mais difícil justifica testar uma penalidade 50% maior para a falta. O valor 1,0 é a referência comum. A diferença de meio ponto permite testar uma assimetria moderada sem presumir que uma direção custe o dobro. A perda ponderada é `L = Σ[a × max(y − p, 0) + b × max(p − y, 0)]`. Os pesos são adimensionais. O resultado é um índice na escala de Sales ponderada pelos pesos, sem conversão em prejuízo financeiro.

Para uma venda fictícia de 10, prever 8 gera perda 3 e prever 12 gera perda 2. Repetir a avaliação com pesos iguais (1,0 e 1,0) e invertidos (1,0 e 1,5) para isolar o efeito da hipótese. Se a diferença de perda passar de não positiva para positiva ou vice-versa, registrar a dependência e devolver a premissa a Bruno antes de recomendar uso. Os cenários alternativos não servem para escolher o que favorece um modelo.

## 4. Métrica de sucesso

### Referência e população

Para cada data prevista, repetir a última venda fechada da mesma loja no mesmo dia da semana disponível na origem. Assim, a referência respeita o ciclo semanal e pode ser reproduzida sem modelo. Mesmo para uma data a mais de sete dias da origem, nunca consultar vendas ocorridas depois da emissão.

- Fixar antes da comparação a grade de lojas da demanda externa confirmada e os 48 horizontes por origem. A estimativa inicial é de 41.088 chaves por emissão (856 × 48). Avaliar cada origem como uma janela separada, inclusive quando houver datas comuns entre emissões. Manter datas-alvo de treino, validação, teste e OOT em períodos distintos. Não generalizar o resultado a toda a rede. Registrar separadamente os resultados de eventuais subgrupos.
- Usar a mesma lista de chaves `(loja, origem, data prevista, horizonte)`, sem duplicatas, e as mesmas regras de avaliação em todos os métodos. Contar ausências por loja, horizonte e método. Sem histórico da loja para aquele dia da semana, usar como contingência comum a mediana daquele dia da semana no treino disponível na origem. Registrar a substituição e sua frequência. Sem mediana válida ou se algum método não produzir uma previsão exigida, sinalizar falha.
- Se o fechamento for conhecido na emissão, prever zero para todos os métodos. Se a abertura for incerta, não usar a realização futura. Proibir número de clientes do próprio dia e vendas ainda indisponíveis. Limitar previsões negativas a zero antes da comparação e registrar a frequência desse ajuste.
- Uma venda observada igual a zero é válida. Um registro ausente ou ainda sujeito a revisão não é zero. Usar somente vendas confirmadas na avaliação, com máscara comum e sem preencher alvos ausentes. Investigar valores reais negativos antes de medir.

### Indicador de negócio e métricas técnicas

O indicador ratificado para o planejamento é a **redução percentual do erro absoluto total** em relação à referência. Para cada método, calcular `E = Σ abs(e)`. Se `E_ref > 0`, o ganho é `100 × (1 − E_candidato / E_ref)`. Um ganho positivo significa menor erro acumulado na previsão. Não equivale a crescimento das vendas ou retorno financeiro.

| Medida técnica | Cálculo e interpretação |
|---|---|
| RMSPE, candidata a principal | `100 × √média((e/y)²)` para vendas positivas. Permite comparar erros relativos entre lojas de portes diferentes e penaliza desvios percentuais grandes. É sensível a vendas pequenas. |
| MAE e RMSE | `média(abs(e))` e `√média(e²)` na unidade monetária de Sales. O primeiro descreve o erro típico em valor e o segundo dá mais peso a erros grandes. |
| WMAPE | `100 × E / Σy`. Mede o erro em relação ao volume total e pode esconder piora em lojas menores. |
| Viés | `média(e)` na unidade de Sales. Para o limite comparável entre painéis, usar `100 × Σe / Σy`. Valores negativos indicam subprevisão líquida. |
| MAPE, para diagnóstico | `100 × média(abs(e/y))` na mesma população positiva da RMSPE, para interpretar efeitos de baixo volume. |

Incluir vendas zero no erro absoluto, no MAE, no RMSE, no viés em valor, na perda e no numerador da WMAPE. Informar totais, positivos e exclusões. Sem vendas positivas, as porcentagens que dividem por vendas ficam indefinidas. Não adicionar constante ao denominador. Se faltar uma medida obrigatória, suspender a decisão.

<a id="contrato-de-decisão-proposto"></a>

### Contrato de decisão ratificado

Aplicar os limites por janela de avaliação, sem arredondar antes da comparação. As fronteiras são inclusivas, salvo a exigência de vitória sobre a referência. Um ponto percentual (p.p.) é a diferença entre duas taxas expressas em porcentagem.

| Critério | Valor ratificado | Justificativa |
|---|---|---|
| Ganho no erro absoluto | Pelo menos 5% frente à referência | Exigir redução de ao menos uma unidade a cada vinte de erro para justificar avaliar um processo mais complexo. |
| Cobertura | Pelo menos 95% das chaves previstas na grade devem ter venda válida e madura. Exigir previsão válida em 100% da grade por método, incluída a contingência comum. | Tolerar até uma observação indisponível em vinte, sem permitir que um método retire casos difíceis. |
| Piora de WMAPE | No máximo 0 p.p. no total e +1 p.p. em cada faixa de porte | No mesmo painel, o ganho agregado já reduz a WMAPE. O limite total confere a conta. A margem por faixa limita a deterioração a uma unidade adicional de erro por cem vendidas. |
| Viés normalizado | De −2% a +2% no total | Limitar o desvio líquido em qualquer direção a duas unidades por cem vendidas, mesmo com bom erro médio. |
| Perda ponderada | `L_candidato − L_ref ≤ 0` com a = 1,5 e b = 1,0 | Não aceitar piora no cenário prioritário para conseguir ganho médio. |
| Referência perfeita | Se `E_ref = 0`, tolerância absoluta de 0 unidade de erro total. Se `L_ref = 0`, admitir diferença de perda no máximo zero. | Sem espaço para melhoria, registrar diferenças absolutas e manter a referência mesmo em empate. |
| Empate de RMSPE | Diferença absoluta de até 0,10 p.p. | Evitar trocar a solução por um décimo de ponto ou menos. É uma margem prática proposta, sem interpretação de significância estatística. |

Para definir porte, ordenar as lojas pela venda diária média no treino, incluindo zeros válidos. Dividir em três grupos de tamanhos tão próximos quanto possível, com desempate por código de loja. Fixar os grupos antes da validação. Tratar lojas sem histórico em faixa separada, se houver. Publicar também erros por horizonte, abertura e promoção quando disponíveis.

**Regra de escolha e rejeição.** A ratificação inclui o painel, a rotina, as métricas, os pesos, os limites e as exceções. Exigir chaves pareadas, cobertura, medidas definidas e todos os limites. Comparar sempre o candidato menos a referência ao verificar a variação de WMAPE. O candidato deve reduzir a RMSPE da referência em mais de 0,10 p.p. Se nenhum passar, manter a referência válida e registrar a rejeição.

Entre os elegíveis, considerar empatados os que estiverem até 0,10 p.p. da menor RMSPE. Preferir o menor aumento de WMAPE na pior faixa de porte, depois o menor tempo de geração no mesmo ambiente e, persistindo empate, o menor identificador de execução em ordem lexical. Registrar tempo, memória e frequência de contingências. Congelar a escolha na validação. Repetir os controles no teste e no período posterior reservado (OOT), sem refazer a seleção. Uma falha impede a recomendação. Documentar a limitação, a hipótese para o próximo teste e a necessidade de uma janela inédita.

## 5. Riscos e respostas

| Sinal de risco | Resposta proposta |
|---|---|
| Dados inacessíveis, permissão incerta ou exposição de informação restrita | Suspender a operação atingida, limitar o acesso, comunicar o dono e seguir a [contingência de acesso](../README.md#fonte-e-contingência-de-acesso). Manter a base fora do Git. |
| Lote atrasado, faltas, duplicatas ou informação futura | Bloquear o lote, registrar a ocorrência e investigar o corte. Usar a referência somente se íntegra e disponível a tempo. Caso contrário, manter o plano anterior sob revisão manual. |
| Erros sistemáticos ou prioridade excessiva para lojas maiores | Examinar faixas de porte e horizontes. Suspender a recomendação se algum limite falhar. Rever a regra com o dono antes de um novo teste. |
| Previsão sem origem rastreável ou versão divergente | Interromper o uso. Recuperar versões de dados, código, ambiente e modelo, repetir o lote e conferir chaves e valores antes de liberar. |

A equipe de desenvolvimento investiga falhas e registra causa, impacto, ação e evidência de recuperação. Bruno coordena a resposta de negócio. A eventual promoção de uma versão cabe a Rafael Caldas Teixeira, após revisão independente. Nenhum resultado numérico substitui essa decisão.

**Histórico das premissas.** Bruno Pimentel é o responsável pelas premissas. A versão 1.0 foi ratificada sem alteração dos critérios originais. Alterações devem identificar no Git a versão anterior, a data, o motivo, o responsável, a diferença e a evidência da decisão de Bruno. A justificativa econômica é relativa. Se o professor exigir equivalência em reais, será necessário confirmar a forma de apresentação e obter base documentada para a conversão.

*Referências acadêmicas do professor Lucas Freitas, FECAP. Aula 1, slide 60 e nota. Aula 2, slides 14–17 e laboratório de fechamento do canvas. Aula 4, slides 60–62.*
