# Previsão de vendas Rossmann

Roteiro preliminar para o comitê da Entrega 1 de Versionamento e Governança de Produtos de IA, FECAP. Os tempos são planejados. A duração final e o formato das perguntas precisam de confirmação acadêmica. O ensaio cronometrado faz parte da preparação da versão final.

## Núcleo de 10 minutos

### Slide 1 · Onde revisar o plano de vendas · 1 min

**Na tela** — Uma revisão semanal por loja e data. O planejamento comercial usa as maiores diferenças entre previsão e referência sazonal para definir quais casos conferir primeiro.

**Na fala** — O gestor local verifica se existe uma promoção anunciada, alteração de horário ou outro motivo conhecido. O responsável comercial decide se mantém ou ajusta o plano de vendas e a organização da equipe. O valor deste fluxo ainda é uma hipótese a testar em piloto. [Canvas do produto](canvas_produto_ia.md) · [Canvas de negócio](ai_business_canvas.md)

### Slide 2 · 856 lojas e 48 dias por emissão · 1 min

**Na tela** — Estimamos o valor diário vendido, identificado como `Sales` na base. A grade externa verificada contém 41.088 combinações de loja e dia.

**Na fala** — Cada emissão semanal tem uma data de origem e prevê os 48 dias seguintes. O alvo histórico entra na avaliação depois da confirmação. A fonte é a competição Rossmann Store Sales do Kaggle. As previsões dizem respeito ao valor vendido na unidade monetária da base. [Ficha da variável-alvo](ficha_target_dataset.md)

### Slide 3 · Quais vendas já estavam disponíveis? · 1 min 30 s

**Na tela** — Cada entrada precisa estar disponível no momento da emissão. Calendário é conhecido. Vendas anteriores exigem data exata, mesma loja e prazo de confirmação. Uma venda zero é uma observação válida.

**Na fala** — Usar vendas posteriores, quantidade de clientes do dia previsto ou revisões publicadas depois da emissão geraria vazamento de informação. A defasagem de 42 dias perde elegibilidade a partir do horizonte 43. O pipeline aprende medianas e categorias apenas no treino. A importância das variáveis ainda precisa ser medida em um experimento real com cortes fixados. [Dicionário](dicionario_features.md) · [ABT](abt_rossmann.md)

### Slide 4 · As lacunas mudam a escolha do calendário · 1 min 30 s

**Na tela** — Uma janela inicialmente diagnosticada tinha 87,73% de cobertura por chaves. A janela candidata de teste tem 39.288 de 41.088 chaves, ou 95,62%.

**Na fala** — Essa margem é de 254 chaves acima do mínimo inteiro. Com mais de 254 vendas presentes ainda imaturas ou inválidas, a janela fica abaixo de 95%. Validação e OOT candidatos têm todas as chaves. Fixaremos os cortes depois de comprovar maturidade e folga operacional por período. [Ficha da variável-alvo](ficha_target_dataset.md) · [Calendário candidato](abt_rossmann.md#calendário-candidato)

### Slide 5 · Como comparar e decidir · 2 min

**Na tela** — Referência sazonal. Mesma grade para os métodos. Previsões válidas em 100% das chaves e, para avaliar, pelo menos 95% de vendas válidas e maduras. O ganho mínimo ratificado é de 5% no erro absoluto total.

**Na fala** — A referência repete a última venda fechada da mesma loja no mesmo dia da semana. A comparação avalia RMSPE, WMAPE, viés e perda ponderada no mesmo painel. Subprevisão tem peso 1,5 e superprevisão, peso 1,0. Esses pesos representam custo relativo para o planejamento. A melhoria, o custo financeiro efetivo, o contraste de complexidade e a análise de variáveis ainda dependem dos experimentos. [Contrato de decisão](canvas_produto_ia.md#contrato-de-decisão-ratificado) · [Preparação dos experimentos](relatorio_experimentos.md)

### Slide 6 · Uma previsão deve ser recuperável · 2 min

**Na tela** — A previsão leva a uma versão numérica no Unity Catalog, ao registro de treino no MLflow e às versões Delta dos dados. A decisão de Rafael se vincula à versão específica. O monitoramento pode recomendar revisão humana.

**Na fala** — Use o roteiro local para mostrar a fixação da versão no lote e a paridade ao voltar à versão anterior. O lote, as versões, as decisões e as previsões do ensaio são fictícios. Em uma execução real, mostrar a validação de maturidade, a assinatura, o Model Card, a aprovação e a conciliação do perfil. Duas janelas maduras comparáveis com deterioração persistente recomendam revisão. [Demonstração](demonstracao_rossmann.md) · [Model Card](model_card.md) · [Monitoramento](plano_monitoramento.md)

### Slide 7 · Próximo teste da solução · 1 min

**Na tela** — Materializar a base analítica, confirmar os cortes com vendas maduras, comparar os modelos e registrar uma versão para revisão.

**Na fala** — O principal desafio foi acomodar as lacunas históricas sem reduzir a grade nem usar informação futura. Em uma próxima iteração, registraríamos a disponibilidade e as revisões das vendas desde o início e mediríamos, em piloto, se priorizar as lojas divergentes melhora o plano final. [ABT](abt_rossmann.md) · [Canvas de negócio](ai_business_canvas.md)

## Extensão de 5 minutos

### Slide 8 · O que o experimento precisa demonstrar · 2 min

**Na tela** — Comparação por janela, horizonte e faixa de porte. Importância no treino, diagnóstico por permutação no teste congelado e estabilidade em OOT. Evidências recuperáveis por execução.

**Na fala** — Usar validação para escolher e teste e OOT para confirmar a decisão congelada. Mostrar o contraste de complexidade em treino e validação e as hipóteses de custo com os resultados da versão auditada, quando disponíveis. O relatório atual apresenta apenas a preparação da avaliação. [Preparação dos experimentos](relatorio_experimentos.md)

### Slide 9 · Como detectar mudança e decidir uma resposta · 3 min

**Na tela** — Distribuição pode ser observada antes de fechar as vendas. Qualidade depende de vendas maduras. Retorno de versão exige autorização própria.

**Na fala** — Mostrar PSI e KS como sinais para investigar composição, calendário ou qualidade de dados. Comparar a contagem do perfil nativo e do SQL antes e depois de um lote. Abrir revisão quando critérios experimentais forem atingidos e manter a mesma grade ao comparar uma nova versão com a anterior em uma janela posterior. [Monitoramento](plano_monitoramento.md) · [Lote e retorno](inferencia_e_retorno.md)

## Perguntas · 5 minutos, se previstos

1. Em que situação o gestor manteria o plano atual?
2. Como a avaliação trata vendas ainda não confirmadas?
3. Qual versão gerou uma previsão e como voltar a uma versão anterior?
4. Que evidência sustentaria um ganho para o negócio além da redução do erro preditivo?

Houve apoio do OpenAI Codex na preparação do roteiro e na implementação, documentação e verificação dos componentes demonstrados.


## Resultados reais consolidados para a banca

- **Dados e ABT:** `1.017.209` registros históricos em `workspace.rossmann.train` (versão `0`) divididos cronologicamente em treino (`857.764`), validação (`53.520`), teste (`53.520`) e OOT (`52.405`), sem uso de `Customers`.
- **Experimentos (MLflow `940804641106761`):** `hist_gradient_boosting_v1` (`00fc99cb53ce4122b9247dd02411bc13`) alcançou `RMSPE = 0.147787` na validação, `0.148976` no teste e `0.130333` em OOT (`MAE = 649.66`), frente a `0.467965` / `0.449921` / `0.397002` do baseline sazonal (`sales_lag_7d`).
- **Lote, rollback e monitoramento (Job `411602104383029`):** `45.852` previsões gravadas em `workspace.rossmann.predicoes_lote_oot`, paridade de retorno `A -> B -> A` com diferença máxima `0.0` e todas as variáveis monitoradas em `monitoramento_drift_oot` com `PSI < 0.10`.
