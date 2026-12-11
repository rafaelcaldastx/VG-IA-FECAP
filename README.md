# Versionamento e Governança de Produtos de IA — Entrega Final (FECAP)

> Repositório oficial do grupo para a **Entrega 1 (Projeto de Machine Learning de ponta a ponta)** do Módulo 8 — *Versionamento e Governança de Produtos de IA* (Pós-graduação em Data Analytics e IA aplicada a Negócios — FECAP).

- **Repositório:** [https://github.com/rafaelcaldastx/VG-IA-FECAP](https://github.com/rafaelcaldastx/VG-IA-FECAP)
- **Professor:** Lucas Freitas
- **Plataforma:** Databricks Free Edition / Google Colab (Python & SQL)
- **Case escolhido:** `[PREENCHER: Case A (Loja Aurora - Prevenção a Fraude) | Case B (Loja Aurora - Previsão de Vendas) | Case próprio]`

---

## Integrantes do Grupo


| Nome                                   | Papel no Projeto (ex.: Desenvolvimento, Validação/Aprovação, Negócio) | GitHub            |
| -------------------------------------- | --------------------------------------------------------------------- | ----------------- |
| `Rafael Caldas Teixeira (RA 22023038)` | `Aprovador`                                                           | `@rafaelcaldastx` |
| `Bruno Pimentel (RA 26035023)`         | `Dono do Modelo`                                                      | `@E3ND`           |
| `Felipe Ihy (RA 26035023)`             | `Desenvolvedor`                                                       | `@ihytado2ki`     |
| `Vinicius Marini Gomes (RA 13020784)`  | `Desenvolvedor`                                                       | `[-]`             |
| `Esdras Mendes (RA 22023038)`          | `Desenvolvedor`                                                       | `[-]`             |


> **Regra de governança (segregação de funções):** quem desenvolve o modelo não pode ser a mesma pessoa que aprova a promoção para produção.

---

## 1. Visão Geral e Problema de Negócio

- **Dor de mercado:** `[PREENCHER: qual perda financeira, operacional ou de clientes o problema gera hoje]`
- **Decisão apoiada pelo modelo:** `[PREENCHER: qual decisão muda com o score/previsão do modelo — ex.: aprovar, enviar para revisão manual ou recusar compra no checkout / planejar reposição semanal]`
- **Público-alvo / Quem usa:** `[PREENCHER: área usuária e patrocinador]`
- **Métrica de negócio e custo do erro:** `[PREENCHER: métrica principal alinhada ao impacto financeiro, ex.: redução de perda com fraude vs. custo de revisão manual e atrito com bom cliente]`

---

## 2. Estrutura do Repositório

```text
VG-IA-FECAP/
├── notebooks/                  # Notebooks das aulas e pipeline completo (Databricks / Colab)
├── docs/                       # Documentação de negócio, dados e governança
│   ├── ai_business_canvas.md   # Canvas do produto de IA (Aula 1 / Aula 2)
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

Este repositório consolida os entregáveis construídos ao longo das aulas para responder à pergunta central de governança: **"Qual modelo, treinado com quais dados e qual código, tomou esta decisão?"**


| Etapa                           | Aula   | Entregável                                                                                                                                                   | Evidência / Versão                                                 |
| ------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------ |
| **1. Base e Reprodutibilidade** | Aula 1 | Geração/ingestão da base com `seed` fixa e conferência de *hash* + AI Business Model Canvas                                                                  | `seed=42` / `[hash]`                                               |
| **2. Target, ABT e Dados**      | Aula 2 | Definição da *target*, janela de desempenho (`N`), regra de maturidade, remoção de *data leakage* e splits temporais (`treino`, `validação`, `teste`, `OOT`) | `docs/ficha_target_dataset.md` / Delta `VERSION AS OF [PREENCHER]` |
| **3. Features e Código**        | Aula 3 | Engenharia de features, `Pipeline` ajustado apenas no treino, dicionário de features e `requirements.txt`                                                    | `docs/dicionario_features.md` / Commit `[PREENCHER]`               |
| **4. Experimentos e Métricas**  | Aula 4 | Rastreamento no **MLflow**, análise de *overfitting*, tratamento de desbalanceamento (se aplicável) e escolha de *threshold* pelo custo do erro              | `docs/relatorio_experimentos.md` / MLflow Run `[PREENCHER]`        |
| **5. Registro e Aprovação**     | Aula 5 | Registro no **Unity Catalog** (`@champion` e `@challenger`), tags de linhagem, aprovação independente e **Model Card**                                       | `docs/model_card.md` / Versão `[PREENCHER]`                        |
| **6. Monitoramento e Drift**    | Aula 6 | Detecção de *data/concept drift* (PSI, KS, queda de performance), plano de monitoramento com responsáveis e gatilhos de retreino/rollback                    | `docs/plano_monitoramento.md`                                      |
| **7. Apresentação Final**       | Aula 7 | Apresentação para banca/comitê não técnico + demonstração no Databricks                                                                                      | `[PREENCHER link]`                                                 |


---

## 4. Como Reproduzir o Projeto

1. **Ambiente:**
   - Acesse o **Databricks Free Edition** (compute *serverless*) ou **Google Colab**.
   - Caso utilize ambiente local/Colab, instale as dependências com versões fixadas:
     ```bash
     pip install -r requirements.txt
     ```
2. **Dados:**
   - Execute o notebook de geração/ingestão da base utilizando a semente oficial (`seed=42`) e valide os *hashes* das tabelas na Ficha do Dataset (`docs/ficha_target_dataset.md`).
   - Utilize as tabelas Delta versionadas no Unity Catalog (`workspace.<schema>.<tabela>`).
3. **Treinamento e Registro:**
   - Execute os notebooks em `notebooks/` na ordem numérica das aulas.
   - Os experimentos são registrados no **MLflow** e o modelo oficial é carregado via *alias* (`@champion`) no **Unity Catalog**.

---

## 5. Resumo do Modelo Campeão e Monitoramento

- **Modelo no Unity Catalog:** `[PREENCHER: workspace.<schema>.<modelo>]`
- **Versão campeã (`@champion`):** `[PREENCHER: v1 / v2 / v3]`
- **Desenvolvedor:** `[PREENCHER]` | **Aprovador independente:** `[PREENCHER]`
- **Métricas (Validação / Teste / OOT):** `[PREENCHER: ex.: AUC, Recall, WMAPE, Custo em R$]`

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