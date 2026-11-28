"""
Hering (API VTEX Search Legacy, pública, sem autenticação).

A árvore da Hering é por TIPO de peça (Camisetas, Regatas, ...), sem departamento
de gênero. Por isso coletamos cada categoria-alvo e o gênero vem do campo GÊNERO
do produto (tratado em vtex_comum.classificar_genero).

Só entram categorias que existem nos dois gêneros e na C&A. A lista abaixo é
um ponto de partida; o tratamento (Etapa 4) confirma quais têm produtos
nos dois gêneros nas duas lojas.
"""

import argparse

from vtex_comum import CAMINHO_ARVORE, executar_coleta, get_json, normalizar

BASE = "https://www.hering.com.br"
CATEGORIAS_ALVO = [
    "Camisetas", "Regatas", "Camisas", "Calças", "Shorts", "Bermudas", "Blusas", "Polos",
]


def montar_consultas():
    arvore = get_json(BASE, CAMINHO_ARVORE)
    por_nome = {normalizar(c["name"]): c for c in arvore}
    consultas = []
    for nome in CATEGORIAS_ALVO:
        cat = por_nome.get(normalizar(nome))
        if cat is None:
            print(f"[aviso] categoria '{nome}' não encontrada na árvore da Hering")
            continue
        consultas.append((cat["name"], f"C:/{cat['id']}/"))
    if not consultas:
        raise RuntimeError("Nenhuma categoria-alvo encontrada na árvore da Hering.")
    return consultas


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--teste", action="store_true", help="limita a 2 páginas por categoria")
    ap.add_argument("--forcar", action="store_true", help="substitui o CSV de hoje")
    args = ap.parse_args()

    consultas = montar_consultas()
    executar_coleta("hering", BASE, consultas, forcar=args.forcar, max_paginas=2 if args.teste else 200)
