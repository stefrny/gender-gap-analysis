"""
C&A (API VTEX Search Legacy, pública, sem autenticação).

Percorre os departamentos "Moda Feminina" e "Moda Masculina",
subgrupo "Roupas", e coleta cada categoria de nível 3 (Blusas, Calças, ...).
Os IDs vêm da própria árvore de categorias da API (nada fixo no código).
"""

import argparse

from vtex_comum import CAMINHO_ARVORE, executar_coleta, get_json, normalizar

BASE = "https://www.cea.com.br"
DEPARTAMENTOS = {"moda feminina", "moda masculina"}


def montar_consultas():
    arvore = get_json(BASE, CAMINHO_ARVORE)
    consultas = []
    for depto in arvore:
        if normalizar(depto.get("name")) not in DEPARTAMENTOS:
            continue
        for grupo in depto.get("children") or []:
            if normalizar(grupo.get("name")) != "roupas":
                continue
            for cat in grupo.get("children") or []:
                fq = f"C:/{depto['id']}/{grupo['id']}/{cat['id']}/"
                rotulo = f"{depto['name']} > Roupas > {cat['name']}"
                consultas.append((rotulo, fq))
    if not consultas:
        raise RuntimeError("Nenhuma categoria de roupas encontrada na árvore da C&A.")
    return consultas


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--teste", action="store_true", help="limita a 2 páginas por categoria")
    ap.add_argument("--forcar", action="store_true", help="substitui o CSV de hoje")
    args = ap.parse_args()

    consultas = montar_consultas()
    print(f"{len(consultas)} categorias encontradas:")
    for rotulo, _ in consultas:
        print(" -", rotulo)
    executar_coleta("cea", BASE, consultas, forcar=args.forcar, max_paginas=2 if args.teste else 200)
