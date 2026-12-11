# Plano de monitoramento e retreino Rossmann

O painel acompanha a qualidade dos dados, as mudanças na distribuição das entradas e previsões e a qualidade medida quando a venda estiver confirmada. O lote resolve a versão uma vez e conserva essa identidade durante a execução. Os sinais abaixo são referências para o ensaio local. Bruno deve calibrá-los em períodos comparáveis antes do uso operacional. [ABT e calendário](abt_rossmann.md) · [Lote e retorno](inferencia_e_retorno.md)

| Sinal | Frequência | Regra inicial | Responsável e ação |
|---|---|---|---|
| Contrato do lote | A cada lote | Divergência de esquema ou grade, duplicatas, valores inválidos ou versão incompatível | Executor interrompe a publicação. Bruno coordena investigação e decide se aciona versão anterior elegível ou planejamento manual. |
| Mudança de distribuição | Semanal, por versão e segmento comparável | PSI abaixo de 0,10 segue acompanhamento. De 0,10 a 0,25 inclusive, investigar. Acima de 0,25, abrir revisão. Com amostra abaixo do mínimo configurado, registrar inconclusivo. | Desenvolvimento verifica calendário, mix de lojas, horizontes, nulos, novidade categórica e alterações na origem. Bruno define a ação. |
| Disponibilidade da venda | A cada atualização de qualidade | Exigir ao menos 95% da grade com vendas válidas, maduras e disponíveis no instante de corte. | Bruno acompanha faltas e atrasos. Sem cobertura ou denominador suficiente, qualidade inconclusiva. O perfil de distribuição continua disponível. |
| Qualidade preditiva | Depois do fechamento e por janela de avaliação | Comparar MAE, WMAPE, RMSPE, viés e perda ponderada com a referência do mesmo painel. Duas janelas maduras consecutivas acima do limite experimental de perda abrem revisão. | Desenvolvimento analisa resíduos, calendário e segmentos. Bruno confirma a abertura e define a investigação. |
| Revisão programada | A cada ciclo definido pelo dono do modelo | Conferir validade dos limites, disponibilidade e comportamento por faixa de porte e horizonte. | Bruno pode abrir investigação ou autorizar a preparação de um desafiante. Rafael delibera sobre troca de versão após revisão independente. |

## Distribuições e rótulos

Congele os cortes numéricos e o vocabulário categórico na referência. Use as mesmas faixas no período atual, incluindo as caudas abertas. Separe valores ausentes de categorias novas. Registre tamanhos de amostras, contagens e a suavização usada para calcular PSI. KS é uma medida descritiva para diferenças entre distribuições numéricas. PSI e KS apoiam investigação. Atribuir a mudança à relação entre entrada e alvo exige evidência com vendas maduras e comparação dentro de segmentos estáveis.

O [perfil de distribuição](../src/perfil_distribuicao.py) ajusta a referência e calcula PSI e KS. A comparação exige o mesmo identificador de segmento. Antes de chamar o componente, confira se as amostras representam lojas, calendário e horizontes comparáveis. O PSI aplica o piso simétrico de 0,000001 às proporções por faixa, renormaliza cada distribuição e soma `(atual − referência) × ln(atual / referência)`. Esse piso mantém o cálculo definido em faixas vazias e precisa ser mantido entre janelas.

Para avaliação, associe a previsão congelada à venda versionada pela chave completa. Exija que a venda já estivesse disponível no corte. Considere venda zero como observação válida. Faltas e rótulos ainda sujeitos a revisão ficam fora da máscara de erros. Guarde o denominador e os motivos de suspensão. O [controle de qualidade](../src/monitorar_qualidade.py) expressa a deterioração como a diferença de perda ponderada entre modelo e referência, multiplicada por 100 e dividida pelo volume de vendas maduras. A regra de duas janelas reinicia com janela inconclusiva, mudança de versão ou de referência ou perda dentro do limite.

## Perfil nativo no Databricks

1. Conservar colunas próprias para data-alvo, origem ou emissão histórica simulada e instante de execução real. Identificar a versão resolvida do modelo e a versão Delta da entrada e da saída.
2. Criar o perfil sobre a tabela de lotes autorizada. Registrar configuração, coluna temporal usada, janela, filtros, versão, horário com fuso e atualização concluída.
3. Na criação e depois de acrescentar um lote, comparar as contagens do perfil com uma consulta SQL usando a mesma coluna temporal, os mesmos filtros e as mesmas partições. Reconciliar linhas e chaves únicas por janela, versão e lote.
4. Medir separadamente os dias de 2015 representados por data-alvo. Se o perfil agrupar apenas pela hora de execução ou omitir histórico, documentar a lacuna e preservar a série por data-alvo em Delta. A criação e a atualização exigem provas distintas.

Para as duas conferências, a consulta abaixo exemplifica a contagem por data-alvo. Substitua `previsoes_versionadas` pela relação autorizada e alinhe os filtros aos do perfil. Se o perfil usar o instante real, aplique os limites à coluna de execução real e registre esse resultado separadamente.

```sql
SELECT modelo_versao, lote_id,
       COUNT(*) AS linhas,
       COUNT(DISTINCT struct(loja, origem, data_alvo)) AS chaves,
       COUNT(DISTINCT data_alvo) AS dias_alvo
FROM previsoes_versionadas
WHERE data_alvo BETWEEN :inicio AND :fim
GROUP BY modelo_versao, lote_id
ORDER BY modelo_versao, lote_id
```

## Da revisão à nova decisão

A revisão pode começar pelo calendário ou por um gatilho. Registre o sinal, o dono, a janela, os recortes afetados, a versão, a referência e a decisão sobre investigar, manter, retornar ou preparar um desafiante. Antes de treinar, defina um novo corte com vendas disponíveis, mantenha a versão anterior congelada e reserve um período posterior comum. Cruze a ordem de fechamento, ajuste, avaliação, parecer, aprovação, publicação e emissão.

Compare o desafiante e a versão anterior nas mesmas chaves, sem reabrir teste ou OOT para seleção. Vincule motivo, run, versões Delta, commit, resultados, parecer e decisão de Rafael à versão avaliada. Qualquer promoção ou retorno segue os controles de autorização. [Avaliação](relatorio_experimentos.md) · [Model Card](model_card.md)

O código local é exercitado com casos fictícios. O resultado da operação em Databricks, a calibração dos limites, o retreino e a decisão de versão serão registrados separadamente. Houve apoio do OpenAI Codex na implementação, documentação, testes e revisão.

## Reprodução local

Execute a suíte na raiz com Python 3.12 e a biblioteca padrão.

```text
python -X utf8 -m unittest discover -s tests -v
```


## Perfil de drift real observado (`abt_treino` vs `abt_oot`, Onda 4)

- **Job run ID:** `411602104383029`
- **Tabela de registro:** `workspace.rossmann.monitoramento_drift_oot`

| Variável | PSI | KS | p-valor KS | Status |
|---|---:|---:|---:|---|
| `CompetitionDistance` | `0.000109` | `0.002321` | `0.974396` | `estavel` |
| `Promo` | `0.000000` | `0.038907` | `0.000000` | `estavel` |
| `DayOfWeek` | `0.005081` | `0.025036` | `0.000000` | `estavel` |
| `sales_lag_7d` | `0.026665` | `0.044486` | `0.000000` | `estavel` |
| `sales_ma_28d_lag8` | `0.021347` | `0.057408` | `0.000000` | `estavel` |

- Todas as variáveis monitoradas permaneceram abaixo do limite de atenção (`PSI < 0.10`).
