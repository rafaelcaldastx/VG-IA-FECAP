"""Conferência local e somente leitura da versão identificada dos CSVs Rossmann."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from src.calendario_rossmann import calendario
from src.contrato_rossmann import CABECALHOS, verificar

RAIZ = Path(__file__).resolve().parents[1]


def identificar(pasta: Path) -> dict:
    """Calcula as impressões sobre os bytes originais, sem normalizar o texto."""
    if pasta.is_symlink() or not pasta.is_dir():
        raise ValueError("Pasta ausente ou link simbólico.")
    if {p.name for p in pasta.iterdir() if p.suffix.lower() == ".csv"} != set(CABECALHOS):
        raise ValueError("Conjunto de nomes CSV diferente do contrato.")
    arquivos = {}
    for nome in CABECALHOS:
        caminho = pasta / nome
        if caminho.is_symlink() or not caminho.is_file():
            raise ValueError(f"{nome} precisa ser um arquivo regular local.")
        with caminho.open("rb") as arquivo:
            digest = hashlib.file_digest(arquivo, "sha256").hexdigest()
        arquivos[nome] = {"bytes": caminho.stat().st_size, "sha256": digest}
    return arquivos


def reconciliar(dados: dict) -> None:
    """Falha se a reprodução divergir da auditoria de chaves da versão 1."""
    historico, grade = dados["historico"], dados["grade"]
    if (historico["fim"], historico["lojas"], historico["lojas_sem_segundo_semestre_2014"],
            historico["dessas_na_grade"]) != ("2015-07-31", 1115, 180, 180):
        raise ValueError("Histórico ou distribuição de lacunas divergente.")
    if (grade["inicio"], grade["fim"], grade["primeiro_h"], grade["ultimo_h"],
            grade["dias_por_loja"], grade["lojas"], grade["pares"]) != (
            "2015-08-01", "2015-09-17", 1, 48, 48, 856, 41088):
        raise ValueError("Grade divergente da referência.")
    janelas = dados["janelas_ilustrativas"]
    for painel, total in (("rede", 53520), ("painel_externo", 41088)):
        for nome, faltas, sem_49 in (("validacao", 5040, 3600), ("teste", 0, 5220)):
            r = janelas[nome][painel]
            if (r["esperadas"], r["observadas"], r["ausentes"], r["sem_chave_49"]) != (
                    total, total - faltas, faltas, sem_49):
                raise ValueError(f"Contagens divergentes em {nome}, {painel}.")
        perfis = janelas["validacao"][painel]["perfis_de_lojas"]
        if [(p["dias"], p["lojas"]) for p in perfis] != [(20, 180), (48, total // 48 - 180)]:
            raise ValueError(f"Cobertura por loja divergente em {painel}.")


def inspecionar(pasta: Path, referencia: dict) -> dict:
    antes = identificar(pasta)
    if antes != referencia:
        raise ValueError("Bytes ou SHA-256 diferentes da versão de referência.")
    resumo, historico, grade = verificar(pasta)
    dados = calendario(historico, grade)
    if identificar(pasta) != antes:
        raise ValueError("A cópia mudou durante a leitura. Descarte a execução.")
    reconciliar(dados)
    return {
        "escopo": "Integridade local. Origem, direitos e maturidade não atestados.",
        "arquivos": antes,
        "contrato": resumo,
        "calendario": dados,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pasta", default="rossmann-store-sales",
                        help="Subpasta relativa a dataset/ dentro do projeto.")
    args = parser.parse_args()
    try:
        base = RAIZ / "dataset"
        pasta = base / args.pasta
        if (base.is_symlink() or Path(args.pasta).is_absolute() or
                ".." in Path(args.pasta).parts or pasta.resolve() == base or
                not pasta.resolve().is_relative_to(base)):
            raise ValueError("Use uma subpasta local de dataset/.")
        referencia = json.loads((RAIZ / "config/rossmann_v1.json").read_text(encoding="utf-8"))
        relatorio = inspecionar(pasta, referencia)
    except OSError:
        print("Falha de leitura dos arquivos locais. Confira caminhos e permissões.", file=sys.stderr)
        return 1
    except ValueError as erro:
        print(f"Inspeção interrompida. {erro}", file=sys.stderr)
        return 1
    print(json.dumps(relatorio, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
