# Reprodução do ambiente de previsão de vendas

**Resultado em Omarchy Linux 4.6.1, x86_64** — 7 testes passaram em 0,072 s. Execução pelo Codex em 11/12/2026, das 11h53min56s às 11h54min00s (UTC−03), sobre o [commit d256c75](https://github.com/rafaelcaldastx/VG-IA-FECAP/commit/d256c75e9ceb4b6ffc9ad15b01989fbe060dcaf2).

Extração de `git archive --format=zip HEAD` em pasta temporária com espaços e acentos. Sem dados, configuração privada ou ambiente prévio. Foi criado um ambiente virtual com CPython 3.12.16. O único pacote listado foi pip 26.3, fornecido pelo ambiente virtual. Todos os comandos abaixo terminaram com código 0.

```text
python3.12 -m venv .venv
.venv/bin/python -m pip install --no-index -r requirements.txt
.venv/bin/python -m pip check
No broken requirements found.

.venv/bin/python -X utf8 src/ambiente.py
Linux | Python 3.12.16 | venv OK
SQLite 3.54.1 | 2 linhas | soma 3 | ação | OK

.venv/bin/python -X utf8 -m unittest discover -s tests -v
Ran 7 tests in 0.072s
OK

.venv/bin/python -X utf8 notebooks/00_ambiente.py
2026-12-11T14:54:00.775839+00:00 Python 3.12.16
Python OK | ação
```

O primeiro comando abrevia o caminho do interpretador local. O [conjunto de testes](../tests/) confere o exemplo de configuração, a substituição local em UTF-8, entradas inválidas, rejeição de SQL incorreto, isolamento, execução a partir de outro diretório e formato do notebook com a mesma consulta do [arquivo SQL](../sql/00_ambiente.sql). O controle usa dois valores constantes e deve produzir uma linha com `(2, 3, ação)`.

O Python local trata a célula SQL do notebook como comentários. A consulta foi executada no SQLite. Faltam resultados do Windows e do Databricks, incluindo compute, SQL nativo e permissões do Unity Catalog. Para acrescentar provas, siga o [roteiro de reprodução](../README.md#reproducao) e registre ambiente, commit, horário com fuso, executor, saída e referência da execução sem credenciais.
