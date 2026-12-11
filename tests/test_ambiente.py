import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.ambiente import RAIZ, caminho_dados, diagnostico


class TestAmbiente(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory(prefix="Governança de IA ")
        self.addCleanup(pasta.cleanup)
        self.raiz = Path(pasta.name).resolve()
        (self.raiz / "config").mkdir()
        self.local = self.raiz / "config" / "ambiente.local.toml"

    def test_exemplo(self):
        exemplo = Path("config/ambiente.example.toml")
        (self.raiz / exemplo).write_bytes((RAIZ / exemplo).read_bytes())
        self.assertEqual(caminho_dados(self.raiz), self.raiz / "dataset/rossmann-store-sales")

    def test_configuracao_local_utf8_sem_dados(self):
        self.local.write_text("[paths]\ndataset = 'dataset/vendas São Paulo'", encoding="utf-8")
        self.assertEqual(caminho_dados(self.raiz), self.raiz / "dataset/vendas São Paulo")
        self.assertFalse((self.raiz / "dataset").exists())

    def test_entrada_invalida_sem_expor_valor(self):
        for valor in ("", "/tmp/a", "C:/base", "C:base", r"\\servidor\base", "dataset",
                      "dataset/../outra", "fora/x", "dataset/a:b", 12):
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                self.local.write_text(f"[paths]\ndataset = {valor!r}", encoding="utf-8")
                caminho_dados(self.raiz)
        for texto in ("[paths]", "conteudo_privado = "):
            self.local.write_text(texto, encoding="utf-8")
            with self.assertRaises(ValueError) as falha:
                caminho_dados(self.raiz)
            self.assertNotIn("conteudo_privado", str(falha.exception))

    def test_sql_incorreto_falha(self):
        self.local.write_text("[paths]\ndataset = 'dataset/base'", encoding="utf-8")
        (self.raiz / "sql").mkdir()
        (self.raiz / "sql/00_ambiente.sql").write_text("SELECT 0", encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "controle SQL"):
            diagnostico(self.raiz)

    def test_recusa_python_fora_do_ambiente(self):
        with patch.object(sys, "prefix", sys.base_prefix), self.assertRaisesRegex(
            RuntimeError, "ambiente virtual"
        ):
            diagnostico()

    def test_diagnostico_de_outro_diretorio(self):
        processo = subprocess.run(
            [sys.executable, "-X", "utf8", str(RAIZ / "src/ambiente.py")],
            cwd=self.raiz, capture_output=True, encoding="utf-8", check=True,
        )
        self.assertIn("venv OK", processo.stdout)
        self.assertIn("2 linhas | soma 3 | ação | OK", processo.stdout)
