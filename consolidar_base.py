"""
Junta o CSV mais recente de cada loja em dados/processed/base_consolidada.csv
(mesma estrutura de colunas). Os CSVs por loja NÃO são alterados.
Este arquivo consolidado é derivado: é regenerado a cada execução.
"""

import pandas as pd

from vtex_comum import PASTA_PROCESSED

partes = []
for loja in ("cea", "hering"):
    arquivos = sorted(PASTA_PROCESSED.glob(f"{loja}_produtos_*.csv"))
    if not arquivos:
        raise SystemExit(f"Nenhum CSV de {loja} em {PASTA_PROCESSED}. Rode o coletor primeiro.")
    print(f"{loja}: usando {arquivos[-1].name}")
    partes.append(pd.read_csv(arquivos[-1], dtype={"produto_id": str}))

base = pd.concat(partes, ignore_index=True)
antes = len(base)
base = base.drop_duplicates(subset=["loja", "produto_id"])
saida = PASTA_PROCESSED / "base_consolidada.csv"
if saida.exists():
    print(f"[AVISO] {saida.name} existente será regenerado.")
base.to_csv(saida, index=False, encoding="utf-8-sig")
print(f"{len(base)} produtos ({antes - len(base)} duplicados removidos) -> {saida}")
print(base.groupby(["loja", "genero"]).size().to_string())
