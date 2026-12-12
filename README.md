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

O alvo da regressão supervisionada é `Sales`, o valor vendido por loja e dia. A [ficha dos dados](docs/ficha_target_dataset.md) confirma **856 lojas por 48 dias** na grade externa. De 04/12/2014 a 20/01/2015 há registros para apenas 87,73% desse painel. Essa janela histórica fica abaixo dos 95% exigidos para avaliar uma decisão. O estudo não estima vendas por SKU, quantidades de estoque, margem ou lucro, nem determina escalas automaticamente.

O [AI Business Model Canvas](docs/ai_business_canvas.md) apresenta a proposta de valor e o piloto. O [canvas do produto de IA](docs/canvas_produto_ia.md) detalha a decisão, os riscos e o contrato de avaliação. Bruno Pimentel ratificou integralmente a versão 1.0 do contrato de decisão em 11/12/2026. A RMSPE orientará a seleção entre candidatos elegíveis.

### Fonte e contingência de acesso

Bruno confirmou a [página de dados da competição Rossmann Store Sales no Kaggle](https://www.kaggle.com/competitions/rossmann-store-sales/data) como origem dos quatro CSVs locais em `dataset/rossmann-store-sales/`. Os arquivos ficam fora do Git. Registrar os termos de uso e a autorização para processamento em nuvem antes das respectivas operações.

Se a cópia faltar ou não puder ser usada, o grupo suspenderá a operação afetada e buscará acesso autorizado à mesma fonte. Se o impedimento persistir, Bruno levará a questão ao grupo e ao professor. Esta contingência preserva o tema. Uma eventual exigência de segundo tema ainda precisa de confirmação.

---

## 2. Estrutura prevista do repositório

```text
VG-IA-FECAP/
├── config/
│   ├── ambiente.example.toml # Configuração do diagnóstico
│   └── rossmann_v1.json       # Tamanhos e hashes dos quatro CSVs
├── sql/                        # Consulta de diagnóstico
├── evidence/                   # Evidências técnicas sanitizadas
├── src/                        # Validação local de estrutura, chaves e calendário
├── tests/                      # Testes com casos fictícios
├── notebooks/                  # Notebooks e pipeline no Databricks
├── docs/                       # Documentação de negócio, dados e governança
│   ├── ai_business_canvas.md   # AI Business Model Canvas
│   ├── canvas_produto_ia.md    # Decisão, métricas, riscos e contingência
│   ├── ficha_target_dataset.md # Definição da target, janelas, hashes e exclusões por leakage (Aula 2)
│   ├── dicionario_features.md  # Dicionário de features v1 e justificativa de negócio (Aula 3)
│   ├── relatorio_experimentos.md # Comparação de execuções (treino x validação x teste x OOT) (Aula 4)
│   ├── model_card.md           # Roteiro do Model Card para versão registrada (Aula 5)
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
| **1. Base e Reprodutibilidade** | Aula 1 | Ficha do grupo e dois canvas sobre a base Rossmann | [Ficha](#ficha-do-grupo), [negócio](docs/ai_business_canvas.md) e [produto](docs/canvas_produto_ia.md). [Hashes verificados](config/rossmann_v1.json). [Diagnóstico de ambiente](evidence/ambiente.md). Origem Kaggle declarada. |
| **2. Target, ABT e Dados**      | Aula 2 | Definição da *target*, janela de desempenho (`N`), regra de maturidade, remoção de *data leakage* e splits temporais (`treino`, `validação`, `teste`, `OOT`) | [Ficha](docs/ficha_target_dataset.md), [guia da ABT](docs/abt_rossmann.md) e [notebook 01](notebooks/01_abt_rossmann.py). Tabelas Delta materializadas em `workspace.rossmann` (`train` v0, `abt_treino`, `abt_validacao`, `abt_teste`, `abt_oot`). |
| **3. Features e Código**        | Aula 3 | Engenharia de features, `Pipeline` ajustado apenas no treino, dicionário de features e `requirements.txt`                                                    | [Dicionário](docs/dicionario_features.md), [pipeline](src/pipeline_rossmann.py) e [requirements.txt](requirements.txt). Ajuste executado no treino real em [02_experimentos_mlflow.py](notebooks/02_experimentos_mlflow.py). |
| **4. Experimentos e Métricas**  | Aula 4 | Rastreamento no **MLflow**, análise de *overfitting*, comparação com a referência sazonal e avaliação do custo relativo dos erros              | [Relatório de experimentos](docs/relatorio_experimentos.md). Experimento MLflow `940804641106761` com 3 runs (`baseline_sazonal_lag7`, `ridge_v1`, `hist_gradient_boosting_v1`). |
| **5. Registro e Aprovação**     | Aula 5 | Registro no **Unity Catalog** (`@champion` e `@challenger`), tags de linhagem, aprovação independente e **Model Card**                                       | [Model Card](docs/model_card.md), [metadados](models/metadados_v1.json) e [ensaio de lote e retorno](docs/inferencia_e_retorno.md). Aprovação de Rafael registrada; registro físico de alias no UC limitado por `s3:PutObject` (`AccessDenied`) no Free Edition. |
| **6. Monitoramento e Drift**    | Aula 6 | Detecção de *data/concept drift* (PSI, KS, queda de performance), plano de monitoramento com responsáveis e gatilhos de retreino/rollback                    | [Plano de monitoramento](docs/plano_monitoramento.md) e [notebook 03](notebooks/03_lote_e_monitoramento.py). Job `411602104383029`: `45.852` previsões em `predicoes_lote_oot`, paridade rollback `0.0` e `PSI < 0.10` em `monitoramento_drift_oot`. |
| **7. Apresentação Final**       | Aula 7 | Apresentação para banca/comitê não técnico + demonstração no Databricks                                                                                      | [Roteiro da apresentação](docs/apresentacao_rossmann.md) e [guia da demonstração](docs/demonstracao_rossmann.md) atualizados com dados reais. Ensaio cronometrado e envio pendentes. |


---

<a id="reproducao-dados"></a>

## 4. Como reproduzir a conferência local

A ficha e os canvas são documentos de leitura. Não é necessário abrir a base para analisar a proposta. A reprodução dos experimentos dependerá da validação da fonte, do registro das versões e das instruções de execução no Databricks Free Edition. Não há resultados de treinamento ou modelo aprovado nesta etapa.

Na raiz do repositório, use CPython 3.12 e a biblioteca padrão. Crie o ambiente apenas se ele ainda não existir. Os testes usam exemplos fictícios e funcionam sem os CSVs.

| Operação | Linux | Windows |
|---|---|---|
| Criar ambiente | `python3.12 -m venv .venv` | `py -3.12 -m venv .venv` |
| Testar | `.venv/bin/python -X utf8 -m unittest discover -s tests -v` | `.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v` |
| Conferir uma cópia autorizada | `.venv/bin/python -X utf8 -m src.validar_rossmann` | `.venv\Scripts\python.exe -X utf8 -m src.validar_rossmann` |

O último comando lê os quatro arquivos de `dataset/rossmann-store-sales/` sem baixar dados. Para outra subpasta de `dataset/`, acrescente `--pasta nome_da_subpasta`. Mantenha o relatório JSON em área privada. O código de saída 0 confirma a versão e as verificações estruturais. Revise as exceções de cobertura e disponibilidade na ficha. O código 1 indica falha de leitura ou validação. Investigue a causa antes de prosseguir.

A execução desta conferência foi verificada em Omarchy Linux com CPython 3.12.16. Os comandos para Windows ainda precisam de teste nesta versão. A recuperação no Databricks permanece pendente.

<a id="reproducao"></a>

### Diagnóstico da fundação em Linux e Windows

Use CPython 3.12 com venv, pip e SQLite. A [versão local de referência](.python-version) é 3.12.16. Abra o terminal na raiz de uma cópia limpa do projeto, de preferência em uma pasta com espaços e acentos. Execute a coluna do seu sistema, na ordem. A ativação do ambiente é dispensável.

| Etapa | Omarchy Linux | Windows |
|---|---|---|
| Criar ambiente | `python3.12 -m venv .venv` | `py -3.12 -m venv .venv` |
| Conferir dependências | `.venv/bin/python -m pip install --no-index -r requirements.txt` | `.venv\Scripts\python.exe -m pip install --no-index -r requirements.txt` |
| Checar consistência | `.venv/bin/python -m pip check` | `.venv\Scripts\python.exe -m pip check` |
| Executar diagnóstico | `.venv/bin/python -X utf8 src/ambiente.py` | `.venv\Scripts\python.exe -X utf8 src/ambiente.py` |
| Executar testes | `.venv/bin/python -X utf8 -m unittest discover -s tests -v` | `.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v` |

Se o Python 3.12 estiver disponível por outro caminho, use esse executável na primeira linha. No Omarchy com uv disponível, uma alternativa local é executar `uv python install 3.12.16 --install-dir .python-local --no-bin --no-registry` e usar o Python da subpasta `bin` dessa instalação para criar a venv.

Espere `venv OK`, `2 linhas | soma 3 | ação | OK` e os testes com `OK`. O [workflow](.github/workflows/ambiente.yml) repete o diagnóstico com Python 3.12 em Ubuntu e Windows a cada push se o GitHub Actions estiver habilitado. Confira os dois resultados em Actions pelo hash do commit.

A configuração padrão é [ambiente.example.toml](config/ambiente.example.toml). Para personalizar, copie para `config/ambiente.local.toml` e use uma subpasta relativa de `dataset/` com separador `/`. A referência do projeto é `dataset/rossmann-store-sales`. O diagnóstico resolve o caminho sem abrir a base. Mantenha dados, segredos e saídas sensíveis fora do Git. Antes de enviar dados para a nuvem, confirme origem e permissões.

### Databricks Free Edition

1. Registre o commit com `git rev-parse HEAD`. No **Workspace**, abra o menu de uma pasta privada, selecione **Import** e escolha somente [notebooks/00_ambiente.py](notebooks/00_ambiente.py) em formato fonte. Confira se aparecem três células, com introdução, Python e SQL. [Guia de importação](https://docs.databricks.com/aws/en/notebooks/notebook-export-import).
2. Conecte o notebook a compute serverless. No painel **Environment**, escolha uma base Standard com Python 3.12, como a [versão 5](https://docs.databricks.com/aws/en/release-notes/serverless/environment-version/five), se disponível. Aplique a mudança. Não há pacotes adicionais, arquivos de dados ou catálogo a configurar para a consulta de constantes.
3. Execute **Run all**. A célula Python informa hora UTC, versão e `Python OK | ação`. A célula SQL deve mostrar uma linha com `linhas = 2`, `total = 3` e `texto = ação`. Se houver falha, registre a célula e o erro sanitizado.
4. Separadamente, no **Catalog Explorer**, consulte **Permissions** no catálogo e no schema destinados ao grupo. Verifique `USE CATALOG` no catálogo e `USE SCHEMA` e `CREATE MODEL` no schema, incluindo herança. Se não houver destino definido ou acesso à consulta, marque como pendente. Não altere privilégios nem crie objetos.
5. Guarde commit, data e fuso, executor, referência da execução, versão do ambiente, Python, resultados por célula e situação de cada permissão. Remova identificadores sensíveis e tokens. O teste não comprova ingestão Delta, MLflow, registro ou monitoramento.

### Regras temporais para a futura base analítica

A mesma suíte de testes exercita a grade de 48 dias, a disponibilidade de vendas anteriores por loja e as restrições de cronologia. Os exemplos fictícios comparam atrasos de 0, 1 e 2 dias. O [dicionário preliminar de variáveis](docs/dicionario_features.md) descreve as entradas permitidas e os campos que exigem comprovação de disponibilidade. O [guia da ABT](docs/abt_rossmann.md) documenta o SQL de preparação, o calendário candidato e o pipeline. Os cortes dependem da conferência de maturação e da execução com os dados versionados no Databricks.

O grupo contou com apoio do OpenAI Codex na organização da ficha, na redação dos canvas, na verificação das fórmulas e na implementação, documentação e revisão dos testes, do diagnóstico de ambiente, da conferência local e das regras temporais. A avaliação das premissas e as decisões sobre o modelo cabem aos integrantes.

---

## 5. Resumo do Modelo Campeão e Monitoramento

- **Modelo no Unity Catalog:** `workspace.rossmann.rossmann_sales_model` *(limitação observada no Free Edition Serverless: `mlflow.register_model` retornou `AccessDenied (s3:PutObject)` ao gravar artefato de versão; modelo e métricas preservados no MLflow)*
- **Candidato e versão campeã (`@champion` lógico):** `hist_gradient_boosting_v1` · MLflow `run_id` `00fc99cb53ce4122b9247dd02411bc13` (experimento `940804641106761`) · [Metadados e linhagem](models/metadados_v1.json)
- **Desenvolvedor:** Felipe Ihy (`@ihytado2ki`), Vinicius Marini Gomes e Esdras Mendes | **Aprovador independente:** Rafael Caldas Teixeira (`@rafaelcaldastx`, aprovado em 11/12/2026 no [Model Card](docs/model_card.md#decisão-de-aprovação-humana))
- **Métricas (`hist_gradient_boosting_v1` vs `baseline_sazonal_lag7`):**
  - Validação: `RMSPE = 0.147787` | `MAE = 731.24` (baseline: `RMSPE = 0.467965` | `MAE = 2590.22`)
  - Teste: `RMSPE = 0.148976` | `MAE = 745.58` (baseline: `RMSPE = 0.449921` | `MAE = 2413.58`)
  - OOT: `RMSPE = 0.130333` | `MAE = 649.66` (baseline: `RMSPE = 0.397002` | `MAE = 2201.34`)

### Monitoramento

- **Execução observada (Job `411602104383029`):** `45.852` previsões em `workspace.rossmann.predicoes_lote_oot`, paridade de rollback `A -> B -> A` = `0.0` e todas as variáveis monitoradas em `workspace.rossmann.monitoramento_drift_oot` com `PSI < 0.10`.
- PSI abaixo de 0,10 segue acompanhamento. De 0,10 a 0,25 inclusive pede investigação. Acima de 0,25, Bruno abre revisão.
- A qualidade é inconclusiva sem o piso de cobertura madura ou sem volume para calcular a perda normalizada. Duas janelas maduras, consecutivas e comparáveis acima do limite experimental recomendam revisão humana.
- Falha grave de contrato interrompe o lote e pede intervenção imediata.

Os limiares de operação continuam sujeitos à calibração contínua em produção. [Plano de monitoramento](docs/plano_monitoramento.md)

---

## 6. Checklist da Entrega Final (Entrega 1)

- [x] Problema de negócio e *target* bem definidos (sem *data leakage*)
- [x] Features e experimentos registrados no **MLflow** (com comparação treino x validação x teste x OOT)
- [ ] Modelo registrado no **Unity Catalog** com versão, *alias* (`@champion`), *tags* de aprovação e segregação de funções *(aprovação humana registrada no [Model Card](docs/model_card.md) e entidade criada em `workspace.rossmann.rossmann_sales_model`; registro físico de versão/alias bloqueado por `s3:PutObject AccessDenied` no Free Edition)*
- [x] Trilha completa de versionamento: dados (hashes / Delta time travel), código (commits / `requirements.txt`) e modelo (`models/metadados_v1.json`)
- [x] **Model Card** preenchido (`docs/model_card.md`)
- [x] **Plano de Governança e Monitoramento** preenchido (`docs/plano_monitoramento.md`)
- [ ] Apresentação final para comitê não técnico pronta (roteiro e demo atualizados com dados reais; falta ensaio cronometrado)
- [ ] Link do repositório, notebook final e apresentação enviados até **24 horas antes** da aula de apresentação
