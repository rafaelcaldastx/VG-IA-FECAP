"""Confere o formato fonte e a paridade do SQL sem depender do Databricks."""

import unittest

from src.ambiente import RAIZ


class TestNotebook(unittest.TestCase):
    def test_formato_python_e_sql(self):
        arquivo = RAIZ / "notebooks/00_ambiente.py"
        fonte = arquivo.read_text(encoding="utf-8")
        self.assertTrue(fonte.startswith("# Databricks notebook source\n"))
        abertura, python, sql = fonte.split("# COMMAND ----------")
        self.assertIn("# MAGIC %md", abertura)
        compile(python, arquivo.name, "exec")
        linhas = sql.strip().splitlines()
        self.assertEqual(linhas[0], "# MAGIC %sql")
        consulta = "\n".join(linha.removeprefix("# MAGIC ") for linha in linhas[1:])
        referencia = (RAIZ / "sql/00_ambiente.sql").read_text(encoding="utf-8")
        self.assertEqual(consulta, referencia.strip())
