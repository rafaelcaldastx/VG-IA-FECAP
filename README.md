# Versionamento e Governança de Produtos de IA — Entrega Final (FECAP)

> Repositório oficial do grupo para a **Entrega 1 (Projeto de Machine Learning de ponta a ponta)** do Módulo 8 — *Versionamento e Governança de Produtos de IA* (Pós-graduação em Data Analytics e IA aplicada a Negócios — FECAP).

- **Repositório:** [https://github.com/rafaelcaldastx/VG-IA-FECAP](https://github.com/rafaelcaldastx/VG-IA-FECAP)
- **Professor:** Lucas Freitas
- **Plataforma:** Databricks Free Edition (Python e SQL)
- **Case escolhido:** Rossmann Store Sales, previsão do valor diário de vendas por loja.

## Ficha do grupo

| Campo | Identificação |
|---|---|
| Nome de trabalho do grupo | VG-IA-FECAP |
| Empresa e setor | Rossmann, varejo. Estudo acadêmico sem vínculo operacional declarado com a empresa. |
| Turma e data da ficha | Módulo 8, 11/12/2026 |
| Problema de negócio | A cada semana, para quais lojas e datas o planejamento comercial deve rever o plano de vendas e a organização da equipe local? |

### Integrantes do grupo

| Nome                                   | Papel no Projeto (ex.: Desenvolvimento, Validação/Aprovação, Negócio) | GitHub            |
| -------------------------------------- | --------------------------------------------------------------------- | ----------------- |
| `Rafael Caldas Teixeira (RA 22023038)` | `Aprovador`                                                           | `@rafaelcaldastx` |
| `Bruno Pimentel (RA 26035023)`         | `Dono do Modelo`                                                      | `@E3ND`           |
| `Felipe Ihy (RA 26035023)`             | `Desenvolvedor`                                                       | `@ihytado2ki`     |
| `Vinicius Marini Gomes (RA 13020784)`  | `Desenvolvedor`                                                       | `[-]`             |
| `Esdras Mendes (RA 22023038)`          | `Desenvolvedor`                                                       | `[-]`             |


**Governança.** Bruno Pimentel responde pelo objetivo e pela ratificação dos critérios de decisão. Felipe Ihy, Vinicius Marini Gomes e Esdras Mendes desenvolvem o modelo. Rafael Caldas Teixeira decide sobre eventual promoção após revisão independente. Quem desenvolve não aprova a própria versão.

Há dois pares de RAs repetidos na tabela. Os integrantes devem conferir os registros em privado antes de qualquer correção. A ficha está em texto na capa. Falta confirmar se o professor também exige a fotografia da ficha.

---

## 1. Visão geral e problema de negócio

No varejo, repetir a venda da última semana pode deixar o plano desatualizado quando mudam o calendário ou as promoções. Rever manualmente todas as lojas e datas pode tomar tempo da equipe e atrasar ajustes. Essas são hipóteses do estudo, sem diagnóstico interno da Rossmann.

Propomos que o responsável pelo planejamento comercial examine primeiro as maiores diferenças absolutas entre a previsão e a referência sazonal. Com os gestores das lojas, ele confere os eventos conhecidos e decide se mantém ou revê o plano. O valor esperado é concentrar a revisão nas datas que mais precisam de atenção. A redução do erro absoluto total frente à referência mede a qualidade da informação para o planejamento. O efeito sobre a operação precisaria de avaliação em uso.

O alvo da regressão supervisionada é `Sales`, o valor vendido por loja e dia. A grade externa identificada tem **48 dias**, ainda sujeitos à conferência dos dados. O estudo não estima vendas por SKU, quantidades de estoque, margem ou lucro, nem determina escalas automaticamente.

O [AI Business Model Canvas](docs/ai_business_canvas.md) apresenta a proposta de valor e o piloto. O [canvas do produto de IA](docs/canvas_produto_ia.md) detalha a decisão, os riscos e o contrato de avaliação. Bruno Pimentel ratificou integralmente a versão 1.0 do contrato de decisão em 11/12/2026. A RMSPE orientará a seleção entre candidatos elegíveis.

### Fonte e contingência de acesso

A fonte de referência é a competição [Rossmann Store Sales no Kaggle](https://www.kaggle.com/competitions/rossmann-store-sales). Há uma cópia local de quatro CSVs em `dataset/rossmann-store-sales/`, fora do Git. A procedência da cópia, os termos de uso e a autorização para processamento em nuvem precisam ser verificados antes das respectivas operações.

Se a cópia faltar ou não puder ser usada, o grupo suspenderá a operação afetada e buscará acesso autorizado à mesma fonte. Se o impedimento persistir, Bruno levará a questão ao grupo e ao professor. Esta contingência preserva o tema. Uma eventual exigência de segundo tema ainda precisa de confirmação.

---

## 2. Estrutura prevista do repositório

```text
VG-IA-FECAP/
├── notebooks/                  # Notebooks e pipeline no Databricks
├── docs/                       # Documentação de negócio, dados e governança
│   ├── ai_business_canvas.md   # AI Business Model Canvas
│   ├── canvas_produto_ia.md    # Decisão, métricas, riscos e contingência
│   ├── ficha_target_dataset.md # Definição da target, janelas, hashes e exclusões por leakage (Aula 2)
│   ├── dicionario_features.md  # Dicionário de features v1 e justificativa de negócio (Aula 3)
│   ├── relatorio_experimentos.md # Comparação de execuções (treino x validação x teste x OOT) (Aula 4)
│   ├── model_card.md           # Model Card oficial do modelo campeão (Aula 5)
│   └── plano_monitoramento.md  # Plano de monitoramento, gatilhos de drift e governança contínua (Aula 6)
├── models/
│   └── metadados_v1.json       # Metadados do modelo registrado e linhagem (lineage)
├── requirements.txt            # Bibliotecas e versões fixadas para reprodutibilidade
└── README.md                   # Visão geral e trilha de entrega do projeto
```

---

## 3. Trilha de Versionamento (Dados, Código e Modelo)

A trilha abaixo organiza os entregáveis previstos em torno da pergunta de governança **"Qual modelo, treinado com quais dados e qual código, tomou esta decisão?"**


| Etapa                           | Aula   | Entregável                                                                                                                                                   | Evidência / Versão                                                 |
| ------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------ |
| **1. Base e Reprodutibilidade** | Aula 1 | Ficha do grupo e dois canvas sobre a base Rossmann | [Ficha](#ficha-do-grupo), [negócio](docs/ai_business_canvas.md) e [produto](docs/canvas_produto_ia.md). Origem e hash da cópia pendentes. |
| **2. Target, ABT e Dados**      | Aula 2 | Definição da *target*, janela de desempenho (`N`), regra de maturidade, remoção de *data leakage* e splits temporais (`treino`, `validação`, `teste`, `OOT`) | `docs/ficha_target_dataset.md` / Delta `VERSION AS OF [PREENCHER]` |
| **3. Features e Código**        | Aula 3 | Engenharia de features, `Pipeline` ajustado apenas no treino, dicionário de features e `requirements.txt`                                                    | `docs/dicionario_features.md` / Commit `[PREENCHER]`               |
| **4. Experimentos e Métricas**  | Aula 4 | Rastreamento no **MLflow**, análise de *overfitting*, comparação com a referência sazonal e avaliação do custo relativo dos erros              | `docs/relatorio_experimentos.md` / MLflow Run `[PREENCHER]`        |
| **5. Registro e Aprovação**     | Aula 5 | Registro no **Unity Catalog** (`@champion` e `@challenger`), tags de linhagem, aprovação independente e **Model Card**                                       | `docs/model_card.md` / Versão `[PREENCHER]`                        |
| **6. Monitoramento e Drift**    | Aula 6 | Detecção de *data/concept drift* (PSI, KS, queda de performance), plano de monitoramento com responsáveis e gatilhos de retreino/rollback                    | `docs/plano_monitoramento.md`                                      |
| **7. Apresentação Final**       | Aula 7 | Apresentação para banca/comitê não técnico + demonstração no Databricks                                                                                      | `[PREENCHER link]`                                                 |


---

## 4. Como consultar esta etapa

A ficha e os canvas são documentos de leitura. Não é necessário abrir a base para analisar a proposta. A reprodução dos experimentos dependerá da validação da fonte, do registro das versões e das instruções de execução no Databricks Free Edition. Não há resultados de treinamento ou modelo aprovado nesta etapa.

O grupo contou com apoio do OpenAI Codex na organização da ficha, na redação dos canvas e na verificação das fórmulas. A avaliação das premissas e as decisões sobre o modelo cabem aos integrantes.

---

## 5. Resumo do Modelo Campeão e Monitoramento

- **Modelo no Unity Catalog:** `[PREENCHER: workspace.<schema>.<modelo>]`
- **Versão campeã (`@champion`):** `[PREENCHER: v1 / v2 / v3]`
- **Desenvolvedor:** `[PREENCHER]` | **Aprovador independente:** `[PREENCHER]`
- **Métricas (Validação / Teste / OOT):** `[PREENCHER: RMSPE, MAE, RMSE, WMAPE, viés e perda ponderada]`

### Plano de Monitoramento (Semáforo)


| Métrica                     | Verde         | Amarelo       | Vermelho      | Dono                            | Ação                                    |
| --------------------------- | ------------- | ------------- | ------------- | ------------------------------- | --------------------------------------- |
| PSI do score / features     | `< 0,10`      | `0,10 a 0,25` | `> 0,25`      | `[PREENCHER: Ciência de Dados]` | Investigar causa; vermelho abre revisão |
| Performance (rótulo maduro) | `[PREENCHER]` | `[PREENCHER]` | `[PREENCHER]` | `[PREENCHER: Validação]`        | Vermelho dispara retreino               |
| Taxa de alertas / operação  | `[PREENCHER]` | `[PREENCHER]` | `[PREENCHER]` | `[PREENCHER: Operação/Risco]`   | Ajustar limiar ou capacidade            |


*(Adapte métricas e limiares conforme o case escolhido no arquivo `docs/plano_monitoramento.md`.)*

---

## 6. Checklist da Entrega Final (Entrega 1)

- [ ] Problema de negócio e *target* bem definidos (sem *data leakage*)
- [ ] Features e experimentos registrados no **MLflow** (com comparação treino x validação x teste x OOT)
- [ ] Modelo registrado no **Unity Catalog** com versão, *alias* (`@champion`), *tags* de aprovação e segregação de funções
- [ ] Trilha completa de versionamento: dados (hashes / Delta time travel), código (commits / `requirements.txt`) e modelo
- [ ] **Model Card** preenchido (`docs/model_card.md`)
- [ ] **Plano de Governança e Monitoramento** preenchido (`docs/plano_monitoramento.md`)
- [ ] Apresentação final para comitê não técnico pronta (dor de mercado, modelo, resultado para o negócio, riscos, próximos passos e demo no Databricks)
- [ ] Link do repositório, notebook final e apresentação enviados até **24 horas antes** da aula de apresentação
