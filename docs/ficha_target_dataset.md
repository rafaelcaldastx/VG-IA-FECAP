# Ficha da variável-alvo e dos dados Rossmann

**Versão local 1, verificada em 11/12/2026.** A grade externa contém 48 dias consecutivos para cada uma das 856 lojas solicitadas. O primeiro período histórico examinado cobre, no máximo, **87,73%** desse painel. Por isso, ele não atende ao mínimo de 95% do [contrato de decisão ratificado](canvas_produto_ia.md#contrato-de-decisão-ratificado).

## O que prever e quando avaliar

Em cada emissão semanal, estimar o valor diário de vendas registrado em `train.csv` como `Sales` para cada loja do painel nos 48 dias seguintes à origem e avaliar a previsão somente depois de confirmada a venda do dia.

A unidade é o valor monetário informado pela base. O registro descreve vendas realizadas. Ele não permite deduzir demanda perdida, estoque por produto ou margem. A previsão orienta a [revisão humana do plano comercial](../README.md#ficha-do-grupo).

- **Evento e horizonte.** Uma observação corresponde a uma loja e uma data civil. Cada emissão usa o que estava disponível na origem. Para a grade externa, a última data histórica é 31/07/2015. O primeiro alvo é 01/08 e o último é 17/09/2015. São 31 dias de agosto e 17 de setembro. Seis semanas exatas cobririam apenas 42 dias.
- **Confirmação.** Os quatro arquivos não contêm horários de publicação nem histórico de revisões. A data da venda não prova quando o valor estava fechado. O atraso até a confirmação continua desconhecido. Antes de escolher cortes, obter evidência de fechamento ou comparar hipóteses de atraso de 0, 1 e 2 dias, com custo de espera e tempo para revisão e emissão mesmo com atraso zero.
- **Observação e exclusões.** O histórico começa em 01/01/2013. Usar apenas informações disponíveis até a origem. Excluir vendas futuras, o número de clientes do dia previsto, aberturas realizadas e promoções ou cadastros sem prova de disponibilidade antecipada. Um campo em `test.csv` não comprova que existia na mesma antecedência em períodos passados. Janelas de observação, cortes de treino, validação, teste e período posterior (OOT) continuam em aberto.

## Origem e limites de uso

Bruno Pimentel confirmou em 11/12/2026 que a cópia de quatro CSVs veio da [página de dados da competição Rossmann Store Sales no Kaggle](https://www.kaggle.com/competitions/rossmann-store-sales/data). Segundo seu relato, Felipe Ihy obteve os arquivos em 10/12. O ano da obtenção foi inferido pelo contexto. Os hashes abaixo identificam os CSVs locais. O pacote original segue sem identificação.

Documentar as [regras aplicáveis](https://www.kaggle.com/competitions/rossmann-store-sales/rules) para uso acadêmico, processamento em nuvem, compartilhamento, retenção e eventual redistribuição. Até registrar as permissões correspondentes, manter os arquivos fora do Git e suspender as operações afetadas.

## Manifesto local

Os [tamanhos e SHA-256 completos](../config/rossmann_v1.json) identificam os bytes originais de cada CSV, inclusive cabeçalho e quebras de linha. A conferência compara o conteúdo antes e depois da leitura com a versão de referência. Os quatro arquivos coincidiram. A tabela traz prefixos de 12 caracteres para consulta. As contagens excluem o cabeçalho.

| Arquivo | Função e chave única | Linhas | Bytes | SHA-256 abreviado |
|---|---|---:|---:|---|
| `train.csv` | Histórico por Store e Date, 1.115 lojas | 1.017.209 | 38.057.952 | `f6e4597c142d` |
| `test.csv` | Grade futura por Store e Date, também única por Id | 41.088 | 1.427.425 | `e75f79972de0` |
| `store.csv` | Cadastro por Store, sem versão temporal explícita | 1.115 | 45.010 | `f56bd124a284` |
| `sample_submission.csv` | Formato de submissão por Id, sem data própria | 41.088 | 317.611 | `592d892eb070` |

Cada linha da grade e do histórico corresponde a uma única loja cadastrada. O vínculo preservou as 41.088 e 1.017.209 linhas, respectivamente. Os conjuntos de Id da grade e da amostra coincidiram nos dois sentidos. A coluna Sales da amostra serve apenas ao formato de submissão. A grade externa não contém vendas observadas e não serve para medir erro local.

Não houve geração de dados com semente. Os exemplos fictícios dos testes são separados da base real. Qualquer mudança de bytes exige investigar a origem e versionar um novo manifesto antes de aceitar a cópia.

## Dicionário e contrato de leitura

Na tabela, H indica histórico, G grade externa, C cadastro e A amostra. Os tipos e domínios abaixo são as regras de leitura desta versão. A equipe de desenvolvimento verifica o contrato a cada nova cópia. Bruno responde pelas definições e pelo encaminhamento de anomalias. A frequência de atualização original é desconhecida.

| Campo | Fonte e tipo | Significado, limite e disponibilidade |
|---|---|---|
| Store | H, G, C · inteiro positivo | Identifica a loja. Deve existir uma única vez no cadastro. |
| Date, DayOfWeek | H, G · data e inteiro | Data civil AAAA-MM-DD e dia ISO de 1 a 7, com segunda-feira igual a 1. Conhecidos pelo calendário. |
| Id | G, A · inteiro positivo | Identifica a solicitação na grade e alinha a amostra. Não é variável preditiva. |
| Sales | H, A · inteiro não negativo | Venda do dia em H, sujeita a confirmação. Em A, é somente um campo do exemplo. |
| Customers | H · inteiro não negativo | Clientes observados no dia. Indisponível na emissão para o próprio alvo. |
| Open | H, G · indicador 0 ou 1 | Loja fechada ou aberta. Nulo permitido apenas em G. Exigir evidência de abertura planejada antes de usar. |
| Promo | H, G · indicador 0 ou 1 | Promoção no dia. Confirmar quando o plano foi divulgado. |
| StateHoliday | H, G · texto | 0, a, b ou c indicam ausência, feriado público, Páscoa ou Natal. Confirmar calendário local na origem. |
| SchoolHoliday | H, G · indicador 0 ou 1 | Férias escolares na localidade. Validar calendário publicado. |
| StoreType, Assortment | C · texto | Tipo de loja (a–d) e categoria de sortimento (a–c). Vigência histórica a confirmar. |
| CompetitionDistance | C · inteiro não negativo, opcional | Distância ao concorrente. Não presumir que o cadastro atual valia no passado. |
| CompetitionOpenSinceMonth, CompetitionOpenSinceYear | C · inteiros opcionais | Mês de 1 a 12 e ano de 1 a 9999 da abertura do concorrente. Examinar pares incompletos e data de conhecimento. |
| Promo2 | C · indicador 0 ou 1 | Participação em promoção recorrente. Confirmar a vigência na origem. |
| Promo2SinceWeek, Promo2SinceYear | C · inteiros opcionais | Início da promoção, semana de 1 a 53 e ano de 1 a 9999. A convenção de semana requer confirmação. |
| PromoInterval | C · texto opcional | Meses do ciclo promocional, conforme as três sequências aceitas no [leitor](../src/contrato_rossmann.py). Conferir o plano disponível na emissão. |

O leitor exige UTF-8, cabeçalhos na ordem definida, largura correta, tipos válidos e chaves sem duplicatas. Aceita vazio e `NA` apenas nos campos opcionais. Uma chave ausente no cadastro, uma data impossível ou uma venda positiva com fechamento registrado interrompe a conferência. Sinais de inconsistência entre campos opcionais ou códigos não nulos de feriado estadual distintos no mesmo dia exigem revisão. Diferenças regionais são possíveis.

### Exceções observadas

- **Abertura.** Há 172.817 registros de fechamento no histórico e 5.984 na grade. Não houve venda positiva com fechamento registrado. Em 54 registros históricos a loja estava aberta e a venda foi zero. Preservar o registro, investigar a ocorrência e aplicar as regras de zero do contrato. A grade tem 11 aberturas desconhecidas. Não presumir fechamento nem forçar previsão zero.
- **Cadastro.** Há 3 distâncias ausentes e 354 ausências em cada campo de mês e ano da concorrência. Semana, ano e intervalo de Promo2 têm 544 ausências cada. Não houve pares incompletos ou divergência entre participação e detalhes da Promo2. Ausência de informação sobre concorrentes não comprova ausência de concorrência.
- **Calendário.** Todos os dias da semana conferiram com a data. Não houve dia com códigos estaduais não zero conflitantes. A verificação não comprova a exatidão dos feriados contra um calendário oficial.

## Cobertura e disponibilidade de histórico

Em 942 dias, a rede teria 1.050.330 combinações de loja e data. Faltam 33.121. Uma loja não tem registro em 01/01/2013. Outras 180 lojas não têm registros nos 184 dias de 01/07 a 31/12/2014. Essas 180 estão no painel de 856 lojas da grade externa. Uma linha ausente não equivale a venda zero.

As janelas abaixo são diagnósticos de calendário. O teto considera todos os registros presentes como potencialmente válidos. A última coluna conta, somente entre os registros presentes, quantos não têm a chave da mesma loja exatamente 49 dias antes. Nenhum valor defasado foi extraído.

| Período ilustrativo | Painel | Presentes / esperados | Ausentes | Teto de cobertura | Sem chave 49 dias antes |
|---|---|---:|---:|---:|---:|
| 04/12/2014 a 20/01/2015 | 1.115 lojas | 48.480 / 53.520 | 5.040 | 90,58% | 3.600 |
| 04/12/2014 a 20/01/2015 | 856 lojas | 36.048 / 41.088 | 5.040 | 87,73% | 3.600 |
| 21/01 a 09/03/2015 | 1.115 lojas | 53.520 / 53.520 | 0 | 100% | 5.220 |
| 21/01 a 09/03/2015 | 856 lojas | 41.088 / 41.088 | 0 | 100% | 5.220 |

No primeiro recorte, 935 lojas da rede têm 48 datas e 180 têm só 20. No painel externo, são 676 com 48 e as mesmas 180 com 20. Faltam os primeiros 28 dias para essas lojas e as 20 datas restantes não têm chave 49 dias antes. No segundo recorte, as faltas de histórico ocorrem nos primeiros 29 dias para as mesmas 180 lojas.

O piso de 95% exige pelo menos **39.034 vendas válidas e maduras** de 41.088. O primeiro recorte fica 2.986 abaixo desse mínimo mesmo no melhor caso. O segundo tem todas as chaves, mas a maturidade ainda precisa ser demonstrada. A exigência de previsões em 100% da grade por método será verificada com modelos, em outra etapa. Preservar todas as lojas e decidir os cortes antes de comparar desempenho.

Para prever o dia de horizonte `h`, uma venda de `k` dias antes só pode entrar se `k ≥ h + d + b`, onde `d` é o atraso de confirmação e `b` o recuo adicional para preparar o lote. Mesmo sem atraso ou recuo, 42 dias são insuficientes a partir de `h = 43`. Na grade externa, todas as chaves de 49 dias antes existem. No horizonte 48, isso deixa apenas um dia para a soma do atraso e do recuo. A existência da chave não prova que a venda já estava disponível.

## Reprodução e próxima prova

O [roteiro local](../README.md#reproducao-dados) identifica o ambiente e os comandos. Em 11/12/2026, o código [e093665](https://github.com/rafaelcaldastx/VG-IA-FECAP/tree/e0936657ae217055ed9e806c45acecd849ad98d6) passou em 24 testes isolados no Omarchy Linux com CPython 3.12.16. Duas execuções locais produziram o mesmo relatório agregado. Nenhum teste de desempenho foi feito.

**Recuperação Delta informada pelo responsável.** Bruno relatou que realizou o ensaio e aceitou o resultado provisoriamente. Faltam referências de execução, comandos, nomes de tabelas, versões e resultados reconciliados. Usar os passos abaixo para documentar as provas e repetir apenas as verificações sem registro, conforme os usos autorizados.

1. Registrar a versão inicial de cada tabela bruta, esquema, execução, horário com fuso, permissões e vínculo com os hashes dos CSVs.
2. Em cópia isolada, testar a rejeição de um registro inválido e criar uma alteração controlada. Consultar `DESCRIBE HISTORY` e reler a versão anterior com `VERSION AS OF`, registrando as versões efetivas e o SQL executado.
3. Reconciliar contagens, lojas, chaves, datas e conteúdo. Para o SHA-256 lógico, ordenar pela chave, usar colunas na ordem do contrato e uma lista JSON compacta por linha em UTF-8 com quebra LF, datas ISO, inteiros decimais e nulos JSON. Comparar com a mesma serialização da fonte. Manter esse digest separado do hash dos bytes do CSV. Totais e taxas de zeros por recorte dependem da liberação dos rótulos.
4. Definir retenção e comprovar a releitura de uma cópia independente autorizada. A consulta histórica por si só não comprova recuperação de longo prazo.

*Referências acadêmicas do professor Lucas Freitas, FECAP. Avaliação Final, slides 3–4. Aula 2, slides 18–24, 36, 42–44 e 50–51. Guia do Laboratório da Aula 2, seções 2 e 4.*


## Ingestão e Time Travel no Databricks (Ondas 1 e 2)

- **Workspace:** `https://dbc-d5d9bc41-91bd.cloud.databricks.com`
- **Volume de origem:** `/Volumes/workspace/rossmann/raw/` (`train.csv`, `store.csv`, `test.csv`, `sample_submission.csv`)
- **Tabelas Delta no Unity Catalog (`workspace.rossmann`):**
  - `train` (`VERSION AS OF 0`): `1.017.209` linhas (`2013-01-01` a `2015-07-31`, `1.115` lojas)
  - `store` (`VERSION AS OF 0`): `1.115` linhas
  - `test` (`VERSION AS OF 0`): `41.088` linhas (`2015-08-01` a `2015-09-17`, `856` lojas)
  - `sample_submission` (`VERSION AS OF 0`): `41.088` linhas
