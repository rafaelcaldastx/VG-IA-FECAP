# Demonstração da previsão Rossmann

O percurso da banca começa em uma previsão por loja e dia e termina na evidência da decisão de governança. Este guia prepara o percurso no Databricks e uma contingência local para explicar os controles enquanto o notebook e as evidências reais são concluídos. [Roteiro da apresentação](apresentacao_rossmann.md)

## Percurso no Databricks

| Passo | O que mostrar e registrar |
|---|---|
| 1. Previsão | Consultar uma chave de loja, origem e data-alvo na saída Delta de um lote real. Mostrar horizonte, valor previsto, referência, horário de emissão e versão do modelo. Registrar a versão da saída Delta. |
| 2. Modelo | Partir da versão numérica gravada na linha. Confirmar nome qualificado, versão resolvida, hash do manifesto, assinatura, Model Card, parecer e decisão correspondentes. Mostrar o alias apenas como apontador da versão atualmente publicada. |
| 3. Experimento | Abrir a execução do MLflow pelo identificador do manifesto. Localizar parâmetros, artefato, commit, ambiente, resultados por janela e comparação com a referência. Recuperar o pipeline e conferir sua assinatura. |
| 4. Dados | Abrir o manifesto das partições e da ABT. Mostrar versões Delta dos brutos, da ABT e das entradas do lote. Consultar o histórico e recuperar a versão exata para conferir chaves, contagem e digest conforme a evidência registrada. |
| 5. Resposta | Apresentar o perfil monitorado e a consulta SQL que concilia as contagens no mesmo período e versão. Separar data-alvo, emissão simulada e execução real. Explicar quando uma divergência abre investigação e mostrar o registro de revisão ou retorno, se executado. |

Para habilitar este percurso, são necessários acesso de leitor ao workspace, tabelas tipadas e versionadas, notebook final com execução reproduzível, run recuperável, versão registrada com decisão e lote rastreável. A [consulta existente da ABT](../notebooks/01_abt_rossmann.py) lê versões Delta explícitas quando as tabelas estão disponíveis. O percurso completo, a demonstração do modelo e o ensaio cronometrado ainda aguardam evidência. [ABT](abt_rossmann.md) · [Model Card](model_card.md) · [Monitoramento](plano_monitoramento.md)

## Contingência local com casos fictícios

Abra a raiz do repositório com Python 3.12. Cada comando usa a biblioteca padrão e arquivos versionados. Pode ser executado com o mesmo Python do ambiente virtual descrito nas [instruções de reprodução](../README.md#reproducao). A saída dos testes informa o nome dos casos e seu resultado.

| Controle | Evidência no ensaio |
|---|---|
| ABT e preparação | O SQL em SQLite com equivalentes de funções civis preserva a grade em microcasos. A transformação é recarregável e mantém o estado aprendido apenas no treino. |
| Comparação | No caso com vendas 0 e 10 e previsões 2 e 8, WMAPE é 40% e RMSPE é 20%. O avaliador sempre usa a mesma máscara madura para os métodos. |
| Linhagem | O manifesto fixa a versão e o digest. Parecer ou decisão incompatível, autoaprovação e ordem inválida bloqueiam o caso de ensaio. |
| Lote e retorno | O apontador muda em memória de A para B e retorna a A com autorização própria. Na volta, o mesmo conjunto de chaves produz as previsões originais de A. |
| Monitoramento | Os casos mostram referência congelada, PSI e KS, ausência de qualidade conclusiva sem vendas maduras e o gatilho de revisão após duas janelas comparáveis. |

```text
python -X utf8 src/ambiente.py
python -X utf8 -m unittest discover -s tests -p test_abt_sql.py -v
python -X utf8 -m unittest discover -s tests -p test_pipeline_rossmann.py -v
python -X utf8 -m unittest discover -s tests -p test_avaliar_previsoes.py -v
python -X utf8 -m unittest discover -s tests -p test_governanca_modelo.py -v
python -X utf8 -m unittest discover -s tests -p test_inferencia_lote.py -v
python -X utf8 -m unittest discover -s tests -p test_perfil_distribuicao.py -v
python -X utf8 -m unittest discover -s tests -p test_monitorar_qualidade.py -v
```

Na apresentação, identifique esta rota como uma demonstração de controles locais com exemplos fictícios. Registre commit, sistema, versão de Python, resultados e tempo medido caso essa rota seja utilizada no ensaio.

Houve apoio do OpenAI Codex na preparação e verificação deste guia.


## Roteiro atualizado no workspace

- **Pasta no Databricks:** `/Users/rafa.xp@gmail.com/VG-IA-FECAP/`
  - `00_ambiente.py` e `01_abt_rossmann.py` (diagnóstico e ABT)
  - `02_experimentos_mlflow.py` (experimento `940804641106761`, runs `baa60ee984bf4a2dbac21d00930893a4`, `a36f35a9b947412c836a2ad6afc30c2a`, `00fc99cb53ce4122b9247dd02411bc13`)
  - `03_lote_e_monitoramento.py` (job `411602104383029`, tabelas `predicoes_lote_oot` e `monitoramento_drift_oot`)
