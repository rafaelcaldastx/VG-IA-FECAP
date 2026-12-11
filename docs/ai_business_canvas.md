# AI Business Model Canvas

**Previsão diária de vendas por loja**

[VG-IA-FECAP](../README.md#ficha-do-grupo), versão 1.0 de 11/12/2026

No cenário proposto, a previsão ajudaria a equipe comercial a decidir quais lojas e datas merecem revisão primeiro, enquanto ainda há tempo para ajustar o plano de vendas e a organização da equipe.

Este estudo acadêmico usa o caso Rossmann Store Sales. A rotina semanal, os usuários e o financiamento abaixo são hipóteses do grupo. A [conferência dos dados](ficha_target_dataset.md) confirmou 48 dias de previsão para cada uma das 856 lojas solicitadas.

| Bloco | Aplicação ao planejamento do varejo |
|---|---|
| **1. Segmentos** | O responsável pelo planejamento comercial usaria a previsão com os gestores das lojas. A área comercial seria a possível patrocinadora de uma ferramenta de uso interno. |
| **2. Proposta de valor** | Destacar onde o valor diário previsto mais se afasta da última venda conhecida da mesma loja no mesmo dia da semana. Isso permitiria concentrar o tempo de análise nas maiores divergências. |
| **3. Canais** | A cada semana, uma tabela no Databricks apresentaria loja, data, previsão e referência sazonal, em ordem decrescente da diferença absoluta entre os dois valores. |
| **4. Relacionamento** | Os gestores locais registrariam a decisão e o motivo de cada revisão. Após o fechamento das vendas, a equipe comercial examinaria os erros recorrentes com as lojas. |
| **5. Fontes de receita** | O projeto não prevê cobrança externa. A hipótese de valor interno é reduzir o erro do planejamento com o mesmo tempo de revisão. Uma previsão mais precisa, por si só, não comprova economia ou receita adicional. |
| **6. Recursos-chave** | Histórico de vendas, cadastro de lojas e informações de calendário disponíveis na emissão, além de pessoas capazes de interpretar exceções. O uso da base e seu processamento em nuvem dependem da verificação das permissões. |
| **7. Atividades-chave** | A equipe técnica verificaria os dados, geraria as previsões em lote e acompanharia os erros. Planejamento e gestores confeririam o calendário local antes de manter ou rever o plano e a organização da equipe. |
| **8. Parcerias-chave** | Os gestores locais ajudariam a esclarecer divergências, como uma mudança de abertura já anunciada. O Kaggle é a fonte de referência dos dados e o Databricks Free Edition é a plataforma escolhida para o estudo. Não há parceria comercial presumida. |
| **9. Estrutura de custos** | Acompanhar horas de preparação dos dados, revisão humana e manutenção, além do uso de armazenamento e processamento no treino e na geração das previsões. O peso de cada custo ainda precisa ser medido. |

## Hipótese crítica e teste proposto

**O maior risco está no bloco 2.** Uma diferença grande pode refletir apenas o porte da loja. A lista pode deixar de fora lojas menores onde uma revisão faria mais diferença.

Em um piloto, comparar grupos de lojas de porte semelhante, sorteando quais usariam a lista priorizada e quais receberiam apenas a referência sazonal. Dar aos dois grupos o mesmo tempo de revisão e registrar o plano final antes das vendas. Após o fechamento, comparar a redução do erro absoluto do plano frente à referência em cada grupo e por faixa de porte. Se a vantagem não aparecer ou vier acompanhada de piora nas lojas menores, rever a prioridade antes de ampliar o uso.

Esse piloto depende de registros de decisões humanas. A avaliação histórica descrita no [canvas do produto de IA](canvas_produto_ia.md) mede o erro das previsões e, isoladamente, não permite concluir como os gestores agiriam.

*Modelo de referência do professor Lucas Freitas, FECAP, AI Business Model Canvas, slide 3, e Avaliação Final, slide 6.*
