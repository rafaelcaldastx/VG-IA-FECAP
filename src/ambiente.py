"""Verifica configuração, isolamento e SQL sem acessar os arquivos de vendas."""

import platform
import sqlite3
import sys
import tomllib
from contextlib import closing
from pathlib import Path, PureWindowsPath

RAIZ = Path(__file__).resolve().parents[1]


def caminho_dados(raiz: Path) -> Path:
    """Carrega o exemplo ou a substituição local e restringe a base à pasta privada."""
    config = raiz / "config" / "ambiente.local.toml"
    if not config.exists():
        config = config.with_name("ambiente.example.toml")
    try:
        valor = tomllib.loads(config.read_text(encoding="utf-8"))["paths"]["dataset"]
    except (OSError, KeyError, TypeError, ValueError):
        raise ValueError("Confira o TOML e a chave paths.dataset.") from None

    if not isinstance(valor, str) or not valor or PureWindowsPath(valor).anchor:
        raise ValueError("Use um caminho relativo em paths.dataset.")
    if "\\" in valor or ":" in valor or ".." in Path(valor).parts or "\0" in valor:
        raise ValueError("Use / como separador, sem recuar diretórios.")
    privada = raiz.resolve() / "dataset"
    destino = (raiz / valor).resolve()
    if not destino.is_relative_to(privada) or destino == privada:
        raise ValueError("Indique uma subpasta de dataset/.")
    return destino


def diagnostico(raiz: Path = RAIZ) -> None:
    if sys.version_info[:2] != (3, 12) or sys.prefix == sys.base_prefix:
        raise RuntimeError("Execute no ambiente virtual com Python 3.12.")
    caminho_dados(raiz)
    consulta = (raiz / "sql" / "00_ambiente.sql").read_text(encoding="utf-8")
    with closing(sqlite3.connect(":memory:")) as banco:
        resultado = banco.execute(consulta).fetchall()
    if resultado != [(2, 3, "ação")]:
        raise RuntimeError("Resultado inesperado no controle SQL.")
    print(f"{platform.system()} | Python {platform.python_version()} | venv OK")
    print(f"SQLite {sqlite3.sqlite_version} | 2 linhas | soma 3 | ação | OK")


if __name__ == "__main__":
    try:
        diagnostico()
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as erro:
        raise SystemExit(f"Falha no diagnóstico: {erro}") from None
