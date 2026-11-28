"""
Teste independente das APIs de catálogo (C&A e Hering).

Poucas requisições foram feitas (cerca de 10 por loja, com pausa entre elas).
Não é a coleta completa: serve só para confirmar, com respostas reais,
o endpoint, os campos e a possibilidade de separar feminino/masculino.

Salva em dados/raw/testes_api/:
  - <loja>_amostra.json        (resposta bruta de 5 produtos)
  - <loja>_arvore_categorias.json
  - log_teste.txt              (tudo que aparece na tela)
"""

import json
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

sys.stdout.reconfigure(encoding="utf-8")

LOJAS = {
    "cea": "https://www.cea.com.br",
    "hering": "https://www.hering.com.br",
}
CAMINHO_PRODUTOS = "/api/catalog_system/pub/products/search"
CAMINHO_ARVORE = "/api/catalog_system/pub/category/tree/3"

HEADERS = {
    "Accept": "application/json",
    "User-Agent": "ProjetoIntegradorAcademico/1.0 (estudo academico sobre precos)",
}
PAUSA_SEGUNDOS = 1.5
PASTA = Path(__file__).resolve().parent / "dados" / "raw" / "testes_api"
PASTA.mkdir(parents=True, exist_ok=True)

linhas_log = []


def log(texto=""):
    print(texto)
    linhas_log.append(str(texto))


def get(base, caminho, params=None):
    """Uma requisição GET com pausa. Retorna (status, json | None)."""
    time.sleep(PAUSA_SEGUNDOS)
    try:
        r = requests.get(base + caminho, params=params, headers=HEADERS, timeout=30)
    except requests.RequestException as erro:
        log(f"  [ERRO de rede] {erro}")
        return None, None
    log(f"  GET {r.url}")
    log(f"  -> HTTP {r.status_code} | {r.headers.get('Content-Type')}")
    try:
        return r.status_code, r.json()
    except ValueError:
        log(f"  [!] Resposta não é JSON: {r.text[:200]!r}")
        return r.status_code, None


def salvar_json(nome, dados):
    caminho = PASTA / nome
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"  salvo: {caminho}")


def resumir_produto(p):
    log(f"   - productId={p.get('productId')} | {p.get('productName')}")
    log(f"     marca={p.get('brand')} | categorias={p.get('categories')}")
    log(f"     link={p.get('link')}")
    for chave in p:
        if "nero" in chave.lower() or "gender" in chave.lower():
            log(f"     campo de gênero '{chave}' = {p.get(chave)}")
    log(f"     especificações disponíveis: {p.get('allSpecifications')}")
    itens = p.get("items") or []
    if itens and itens[0].get("sellers"):
        oferta = itens[0]["sellers"][0].get("commertialOffer", {})
        log(
            f"     1º SKU: Price={oferta.get('Price')} | ListPrice={oferta.get('ListPrice')}"
            f" | IsAvailable={oferta.get('IsAvailable')}"
        )
    else:
        log("     [!] sem items/sellers")


def testar_loja(nome, base):
    log("\n" + "=" * 70)
    log(f"LOJA: {nome.upper()}  ({base})")
    log("=" * 70)

    log("\n[1] Amostra de 5 produtos (_from=0&_to=4)")
    status, dados = get(base, CAMINHO_PRODUTOS, {"_from": 0, "_to": 4})
    if not isinstance(dados, list):
        log("  >>> API de produtos NÃO respondeu no formato esperado. Pare aqui para esta loja.")
        return
    log(f"  produtos retornados: {len(dados)}")
    salvar_json(f"{nome}_amostra.json", dados)
    for p in dados:
        resumir_produto(p)

    log("\n[2] Árvore de categorias (3 níveis)")
    status, arvore = get(base, CAMINHO_ARVORE)
    departamentos = []
    if isinstance(arvore, list):
        salvar_json(f"{nome}_arvore_categorias.json", arvore)
        for cat in arvore:
            log(f"   - id={cat.get('id')} | {cat.get('name')} | filhos={len(cat.get('children') or [])}")
            nome_cat = (cat.get("name") or "").lower()
            if "femin" in nome_cat or "mascul" in nome_cat:
                departamentos.append(cat)
    else:
        log("  [!] árvore de categorias indisponível")

    log("\n[3] Produtos por departamento feminino/masculino (fq=C:/<id>/)")
    if not departamentos:
        log("  Nenhum departamento com 'femin'/'mascul' no nome. Veja o JSON da árvore.")
    for cat in departamentos[:4]:
        log(f"  Departamento: {cat.get('name')} (id {cat.get('id')})")
        status, lista = get(
            base, CAMINHO_PRODUTOS, {"fq": f"C:/{cat.get('id')}/", "_from": 0, "_to": 2}
        )
        if isinstance(lista, list):
            for p in lista:
                resumir_produto(p)

    log("\n[4] Tamanho máximo de página (_from=0&_to=59)")
    status, lista = get(base, CAMINHO_PRODUTOS, {"_from": 0, "_to": 59})
    if isinstance(lista, list):
        log(f"  produtos retornados: {len(lista)}")
    else:
        log(f"  resposta: {lista}")

    log("\n[5] Limite de profundidade (_from=2500&_to=2504)")
    status, lista = get(base, CAMINHO_PRODUTOS, {"_from": 2500, "_to": 2504})
    if isinstance(lista, list):
        log(f"  produtos retornados: {len(lista)}")
    else:
        log(f"  resposta: {lista}")


def main():
    log(f"Teste iniciado em {datetime.now().isoformat(timespec='seconds')}")
    for nome, base in LOJAS.items():
        testar_loja(nome, base)
    log("\nFim do teste.")
    (PASTA / "log_teste.txt").write_text("\n".join(linhas_log), encoding="utf-8")
    print(f"\nLog salvo em {PASTA / 'log_teste.txt'}")


if __name__ == "__main__":
    main()
