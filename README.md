# Versionamento e Governança de Produtos de IA — Entrega Final (FECAP)

> Repositório oficial do grupo para a **Entrega 1 (Projeto de Machine Learning de ponta a ponta)** do Módulo 8 — *Versionamento e Governança de Produtos de IA* (Pós-graduação em Data Analytics e IA aplicada a Negócios — FECAP).

- **Repositório:** [https://github.com/rafaelcaldastx/VG-IA-FECAP](https://github.com/rafaelcaldastx/VG-IA-FECAP)
- **Professor:** Lucas Freitas
- **Plataforma:** Databricks Free Edition (Python e SQL)
- **Case escolhido:** Rossmann Store Sales, previsão do valor diário de vendas por loja.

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

## 2. Estrutura prevista e arquivos disponíveis

```text
VG-IA-FECAP/
├── notebooks/                  # Diagnóstico 00_ambiente.py e próximos notebooks Databricks
├── config/                     # Configuração de exemplo sem segredos
├── src/                        # Diagnóstico local em Python
├── sql/                        # Consulta de controle
├── tests/                      # Testes de reprodução e paridade do notebook
├── evidence/                   # Evidências técnicas sanitizadas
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

A trilha abaixo organiza os entregáveis previstos para responder à pergunta central de governança: **"Qual modelo, treinado com quais dados e qual código, tomou esta decisão?"**


| Etapa                           | Aula   | Entregável                                                                                                                                                   | Evidência / Versão                                                 |
| ------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------ |
| **1. Base e Reprodutibilidade** | Aula 1 | Base Rossmann, verificação de origem e *hash* + AI Business Model Canvas                                                                  | [Ambiente](evidence/ambiente.md) / hash da base pendente                                               |
| **2. Target, ABT e Dados**      | Aula 2 | Definição da *target*, janela de desempenho (`N`), regra de maturidade, remoção de *data leakage* e splits temporais (`treino`, `validação`, `teste`, `OOT`) | `docs/ficha_target_dataset.md` / Delta `VERSION AS OF [PREENCHER]` |
| **3. Features e Código**        | Aula 3 | Engenharia de features, `Pipeline` ajustado apenas no treino, dicionário de features e `requirements.txt`                                                    | `docs/dicionario_features.md` / Commit `[PREENCHER]`               |
| **4. Experimentos e Métricas**  | Aula 4 | Rastreamento no **MLflow**, análise de *overfitting*, tratamento de desbalanceamento (se aplicável) e escolha de *threshold* pelo custo do erro              | `docs/relatorio_experimentos.md` / MLflow Run `[PREENCHER]`        |
| **5. Registro e Aprovação**     | Aula 5 | Registro no **Unity Catalog** (`@champion` e `@challenger`), tags de linhagem, aprovação independente e **Model Card**                                       | `docs/model_card.md` / Versão `[PREENCHER]`                        |
| **6. Monitoramento e Drift**    | Aula 6 | Detecção de *data/concept drift* (PSI, KS, queda de performance), plano de monitoramento com responsáveis e gatilhos de retreino/rollback                    | `docs/plano_monitoramento.md`                                      |
| **7. Apresentação Final**       | Aula 7 | Apresentação para banca/comitê não técnico + demonstração no Databricks                                                                                      | `[PREENCHER link]`                                                 |


---

<a id="reproducao"></a>
## 4. Como reproduzir o diagnóstico

O diagnóstico usa apenas constantes. Funciona sem os CSVs, sem credenciais e sem baixar bibliotecas. A [evidência local](evidence/ambiente.md) identifica o código executado. As demais etapas da trilha são entregas previstas.

### Omarchy Linux e Windows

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

### Colaboração e uso de IA

Faça alterações em branch de trabalho e abra um pull request para revisão por outra pessoa. Cada integrante deve verificar o acesso necessário ao seu papel e registrar data, versão e operação realizada. Preserve as referências dos commits e revisões. Houve apoio do OpenAI Codex na implementação do diagnóstico, nos testes e na documentação técnica. A avaliação e as decisões sobre o modelo cabem ao grupo.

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