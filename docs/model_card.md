# Roteiro do Model Card Rossmann

**Estado.** O cartão de uma versão ainda não foi emitido. Este roteiro será preenchido com uma execução recuperável no MLflow e uma versão registrada no Unity Catalog, após os experimentos da equipe.

## Uso pretendido

Apoiar a revisão semanal do plano comercial com previsão do valor vendido por loja e dia, em um painel de 856 lojas e horizonte de 48 dias. A equipe de planejamento comercial decide se mantém ou ajusta o plano. O estudo não cobre demanda por item, estoque, margem, lucro ou definição automática de equipe. [Canvas do produto](canvas_produto_ia.md)

## Preenchimento por versão registrada

| Campo | Evidência a vincular |
|---|---|
| Identidade | Nome qualificado no Unity Catalog, número da versão, `run_id`, versão da assinatura, digest do manifesto e referência do pipeline. |
| Dados e ambiente | Tabelas e versões Delta, manifesto de cortes, origem dos dados, commit completo, versão do ambiente e dependências. |
| Desempenho | Comparação com a referência sazonal, erros, cobertura e custo relativo por janela, horizonte e faixa de porte. Identificar exclusões, vendas zero e medidas indefinidas. |
| Riscos e limitações | Falta de histórico, maturação, diferenças por porte e horizonte, indisponibilidade de promoções planejadas, aberturas desconhecidas, mudanças de distribuição e limites de uso. |
| Operação | Frequência, supervisão, condições para interromper recomendações, versão de contingência e gatilhos de revisão. |
| Decisão | Evidência da revisão técnica independente e decisão de Rafael vinculada ao digest da versão. Registrar horário com fuso, motivo e releitura do alias após eventual promoção. |

## Conferência antes de publicar

1. Recuperar a execução pelo `run_id`, recarregar o pipeline e confrontar a assinatura de entrada e saída, o ambiente e as versões dos dados.
2. Conferir resultados de validação, teste e OOT, as limitações e a decisão de acordo com o contrato ratificado. [Preparação da avaliação](relatorio_experimentos.md)
3. Concluir a avaliação antes do registro. Vincular parecer e decisão à versão numérica e ao digest do manifesto de linhagem. Aliases podem mudar. Conservar a versão resolvida em cada registro de previsão.
4. Após decisão favorável e dentro da sequência de horários, consultar as permissões reais antes de alterar o alias. Confirmar qual versão o catálogo devolve após a alteração.

O controle local testa coerência dos registros fornecidos. A identidade dos responsáveis, o conteúdo das evidências e o estado do Unity Catalog são conferidos separadamente. Houve apoio do OpenAI Codex na implementação, documentação, testes e revisão.

## Reprodução dos controles locais

O módulo [governanca_modelo.py](../src/governanca_modelo.py) produz um manifesto canônico em JSON e um digest SHA-256. O parecer e a decisão devem referenciar esse digest e suas próprias evidências. Identifique todos os responsáveis pelo login do GitHub com o prefixo `github:`. O controle usa o mesmo padrão de identidade para verificar se o aprovador é Rafael e se participou do desenvolvimento.

A suíte exercita metadados fictícios para conferir o vínculo entre versão registrada, run, parecer e decisão, além de segregação e ordem dos horários. Execute o comando na raiz com Python 3.12.

```text
python -X utf8 -m unittest discover -s tests -p test_governanca_modelo.py -v
```


## Registro de execução real (Onda 3)

- **Candidato:** `hist_gradient_boosting_v1` (`run_id`: `00fc99cb53ce4122b9247dd02411bc13`)
- **Métricas observadas:** Validação `RMSPE = 0.147787` | Teste `RMSPE = 0.148976` | OOT `RMSPE = 0.130333`
- **Limitação observada no Unity Catalog (Free Edition Serverless):** a tentativa de `mlflow.register_model` para `workspace.rossmann.rossmann_sales_model` retornou `S3UploadFailedError: AccessDenied (s3:PutObject)` no armazenamento gerenciado do UC. O artefato e as métricas permanecem registrados no MLflow do experimento `940804641106761`. A promoção e o registro definitivo aguardam decisão humana de Rafael e/ou contorno de permissão no workspace.

### Decisão de aprovação humana

- **Aprovador:** Rafael Caldas Teixeira (`@rafaelcaldastx`, papel: `Aprovador`)
- **Data:** `11/12/2026`
- **Versão / Run ID avaliado:** `hist_gradient_boosting_v1` (`00fc99cb53ce4122b9247dd02411bc13`, experimento `940804641106761`)
- **Métricas observadas:** Validação `RMSPE = 0.147787` | Teste `RMSPE = 0.148976` | OOT `RMSPE = 0.130333` (`MAE = 649.66`)
- **Decisão:** **Aprovado** como modelo candidato principal (`@champion` lógico), com paridade de rollback validada (`0.0` no job `411602104383029`) e drift estável (`PSI < 0.10`). Registro físico de alias no Unity Catalog pendente apenas da liberação de escrita `s3:PutObject` no ambiente Free Edition.
