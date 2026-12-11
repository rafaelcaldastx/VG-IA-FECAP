# Inferência em lote e retorno de versão

## Ensaio local

O ensaio usa versões, decisões, entradas e previsões fictícias. Ele demonstra o que deve acontecer quando uma referência muda durante um lote ou quando a equipe decide voltar a uma versão anterior. Os testes usam um apontador em memória.

1. Consultar o alias uma vez, fixar a versão numérica e o digest do manifesto e carregar o preditor pela versão fixada.
2. Conferir a decisão dessa versão, o horário de emissão e a zona civil do primeiro alvo. Vincular cada previsão à sua chave de loja, origem, data-alvo e horizonte.
3. Repetir as mesmas entradas com a segunda versão de ensaio. Retornar à primeira versão com autorização específica que identifique o alias, a versão atual e a de destino, além do responsável, da evidência e do horário. A versão de destino deve continuar elegível, e as previsões devem coincidir por chave com as da primeira execução.

O módulo [inferencia_lote.py](../src/inferencia_lote.py) recebe funções de resolução e carregamento. O carregador recebe o nome, a versão numérica e o digest fixados, e devolve o preditor e sua identidade. O retorno registra a emissão em UTC, a identidade e as previsões na ordem da grade. No ensaio, o preditor simulado devolve as previsões diretamente por chave. No Databricks, essa adaptação precisará associar as entradas da ABT, a assinatura e o artefato recuperado às mesmas chaves.

Se o alias estiver ausente, o digest divergir, faltar uma decisão coerente ou houver falha nas chaves ou horários, o lote deve parar. Nenhuma versão alternativa é escolhida automaticamente. Valores previstos negativos seguem a regra de truncamento a zero do [contrato de decisão](canvas_produto_ia.md#contrato-de-decisão-ratificado).

Execute os testes na raiz com Python 3.12 e biblioteca padrão.

```text
python -X utf8 -m unittest discover -s tests -p test_inferencia_lote.py -v
```

## Provas para Databricks

Com a versão real registrada e aprovada, recuperar o manifesto, a assinatura e as decisões conforme o [Model Card](model_card.md). No notebook de execução, registrar a versão Delta da entrada, a grade e a zona civil. Consultar o alias e carregar o artefato pelo nome qualificado e pela versão numérica resolvida. Registrar no resultado o identificador do lote, a versão, o digest e o horário de emissão. Conferir cardinalidade e ausência de duplicatas antes de persistir as previsões.

Para ensaiar um retorno em ambiente autorizado, registrar a versão inicial, a versão de teste, a aprovação da operação e a versão elegível de retorno. Usar o mesmo conjunto de entradas, as mesmas chaves e tolerância numérica documentada antes do ensaio. Após apontar de volta para a versão anterior, reler o alias, repetir a execução e reconciliar o resultado com o lote original. Conservar evidência das três execuções.

O ensaio local deixa em aberto o registro no Unity Catalog, a decisão real, a configuração de permissões, a gravação Delta e a execução no workspace. Houve apoio do OpenAI Codex na implementação, na documentação, nos testes e na revisão.
