"""Testes isolados da identificação de bytes e da proteção da leitura."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src import validar_rossmann as auditor


class TestManifesto(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory(prefix="Validação local ")
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)
        for nome in auditor.CABECALHOS:
            (self.pasta / nome).write_bytes(b"abc\n")

    def test_troca_com_mesmo_tamanho_bloqueia_antes_do_parse(self):
        ref = auditor.identificar(self.pasta)
        (self.pasta / "train.csv").write_bytes(b"abd\n")
        with patch.object(auditor, "verificar") as ler:
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                auditor.inspecionar(self.pasta, ref)
            ler.assert_not_called()

    def test_mudanca_entre_leituras(self):
        ref = auditor.identificar(self.pasta)
        with (patch.object(auditor, "identificar", side_effect=[ref, {}]),
              patch.object(auditor, "verificar", return_value=({}, {}, {})),
              patch.object(auditor, "calendario", return_value={}),
              self.assertRaisesRegex(ValueError, "mudou")):
            auditor.inspecionar(self.pasta, ref)

    def test_nome_inesperado_ou_ausente(self):
        extra = self.pasta / "extra.CSV"
        extra.touch()
        with self.assertRaisesRegex(ValueError, "nomes"):
            auditor.identificar(self.pasta)
        extra.unlink()
        (self.pasta / "store.csv").unlink()
        with self.assertRaisesRegex(ValueError, "nomes"):
            auditor.identificar(self.pasta)

    def test_caminhos_fora_da_area_privada(self):
        for pasta in ("../fora", ".", str(self.pasta.resolve())):
            with (self.subTest(pasta=pasta), patch.object(auditor.sys, "argv", ["cli", "--pasta", pasta]),
                  patch.object(auditor, "inspecionar") as ler, contextlib.redirect_stderr(io.StringIO())):
                self.assertEqual(auditor.main(), 1)
                ler.assert_not_called()

    def test_links_simbolicos_nao_substituem_arquivos(self):
        caminho = self.pasta / "train.csv"
        caminho.unlink()
        try:
            caminho.symlink_to(self.pasta / "store.csv")
        except (OSError, NotImplementedError):
            self.skipTest("Sistema não permite symlink neste ambiente.")
        with self.assertRaisesRegex(ValueError, "regular"):
            auditor.identificar(self.pasta)

    def test_calendario_distinto_bloqueia_reconciliacao(self):
        with self.assertRaisesRegex(ValueError, "Histórico"):
            auditor.reconciliar({
                "historico": {"fim": "2024-12-31", "lojas": 2,
                              "lojas_sem_segundo_semestre_2014": 0, "dessas_na_grade": 0},
                "grade": {},
            })
