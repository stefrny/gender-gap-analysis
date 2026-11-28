"""
Funções compartilhadas pelos coletores (coleta_cea.py e coleta_hering.py).
"""

import gzip
import json
import time
import unicodedata
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests

RAIZ = Path(__file__).resolve().parent
PASTA_RAW = RAIZ / "dados" / "raw"
PASTA_PROCESSED = RAIZ / "dados" / "processed"

CAMINHO_PRODUTOS = "/api/catalog_system/pub/products/search"
CAMINHO_ARVORE = "/api/catalog_system/pub/category/tree/3"
HEADERS = {
    "Accept": "application/json",
    "User-Agent": "ProjetoIntegradorAcademico/1.0 (estudo academico sobre precos)",
}
TAMANHO_PAGINA = 50  # limite confirmado no teste: _to não pode passar de 50
PAUSA_SEGUNDOS = 1.0
MAX_PAGINAS_POR_CONSULTA = 200  # trava de segurança (10.000 produtos por consulta)


def normalizar(texto):
    """minúsculas, sem acento, sem espaços nas pontas."""
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return t.lower().strip()


def get_json(base, caminho, params=None, tentativas=4):
    for i in range(tentativas):
        time.sleep(PAUSA_SEGUNDOS)
        try:
            r = requests.get(base + caminho, params=params, headers=HEADERS, timeout=40)
        except requests.RequestException as erro:
            espera = 2 ** (i + 1)
            print(f"  [rede] {erro} - nova tentativa em {espera}s")
            time.sleep(espera)
            continue
        if r.status_code in (200, 206):
            return r.json()
        if r.status_code in (429, 500, 502, 503, 504):
            espera = 2 ** (i + 2)
            print(f"  [HTTP {r.status_code}] aguardando {espera}s")
            time.sleep(espera)
            continue
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
    raise RuntimeError("Falha após várias tentativas")


def paginar(base, fq, rotulo, max_paginas):
    """Gera os produtos de uma consulta, 50 por vez, até acabar."""
    for pag in range(max_paginas):
        ini = pag * TAMANHO_PAGINA
        params = {"_from": ini, "_to": ini + TAMANHO_PAGINA - 1}
        if fq:
            params["fq"] = fq
        try:
            lote = get_json(base, CAMINHO_PRODUTOS, params)
        except RuntimeError as erro:
            if pag == 0:
                raise
            print(f"  [aviso] consulta encerrada em {ini} produtos: {erro}")
            return
        if not lote:
            return
        yield from lote
        print(f"  {rotulo}: {ini + len(lote)} produtos lidos")
        if len(lote) < TAMANHO_PAGINA:
            return


def _especificacao(produto, nomes):
    """Valor(es) de um campo de especificação, achando o nome sem depender de acento/caixa."""
    alvo = {normalizar(n) for n in nomes}
    for chave, valor in produto.items():
        if normalizar(chave) in alvo:
            if isinstance(valor, list):
                return "; ".join(str(v) for v in valor)
            return str(valor)
    return ""


def classificar_genero(genero_bruto, nome):
    valores = {normalizar(v) for v in genero_bruto.split(";") if v.strip()}
    if "unissex" in normalizar(nome) or "unissex" in valores:
        return "Unissex"
    if valores == {"feminino"}:
        return "Feminino"
    if valores == {"masculino"}:
        return "Masculino"
    if not valores:
        return "Indefinido"
    return "Unissex" if {"feminino", "masculino"} <= valores else "Indefinido"


def escolher_oferta(produto):
    ofertas = []
    for item in produto.get("items") or []:
        for vendedor in item.get("sellers") or []:
            oferta = vendedor.get("commertialOffer") or {}
            if oferta.get("Price") is not None:
                ofertas.append(oferta)
    disponiveis = [o for o in ofertas if o.get("IsAvailable") and (o.get("Price") or 0) > 0]
    base = disponiveis or ofertas
    if not base:
        return None, False
    return min(base, key=lambda o: o.get("Price") or 0), bool(disponiveis)


def extrair_registro(produto, loja, rotulo_consulta, data_coleta):
    oferta, disponivel = escolher_oferta(produto)
    preco = oferta.get("Price") if oferta else None
    lista = oferta.get("ListPrice") if oferta else None
    if preco is not None and preco <= 0:
        preco = None
    if preco is not None and (lista is None or lista < preco):
        lista = preco
    desconto = None
    if preco is not None and lista:
        desconto = round((lista - preco) / lista * 100, 2)
    categorias = produto.get("categories") or []
    genero_bruto = _especificacao(produto, ["Gênero"])
    nome = produto.get("productName") or ""
    return {
        "loja": loja,
        "produto_id": produto.get("productId"),
        "nome": nome,
        "marca": produto.get("brand"),
        "categoria_loja": categorias[0] if categorias else "",
        "tipo_bruto": _especificacao(produto, ["Tipo"]),
        "subcategoria_bruta": _especificacao(produto, ["Sub Categoria"]),
        "genero_bruto": genero_bruto,
        "genero": classificar_genero(genero_bruto, nome),
        "preco_atual": preco,
        "preco_original": lista,
        "desconto_pct": desconto,
        "disponivel": disponivel,
        "url": produto.get("link"),
        "consulta_origem": rotulo_consulta,
        "data_coleta": data_coleta,
    }


def executar_coleta(loja, base, consultas, forcar=False, max_paginas=MAX_PAGINAS_POR_CONSULTA):
    """consultas = lista de (rotulo, fq)."""
    agora = datetime.now()
    data_coleta = agora.isoformat(timespec="seconds")
    PASTA_PROCESSED.mkdir(parents=True, exist_ok=True)
    (PASTA_RAW / loja).mkdir(parents=True, exist_ok=True)

    saida = PASTA_PROCESSED / f"{loja}_produtos_{agora:%Y%m%d}.csv"
    if saida.exists() and not forcar:
        print(f"[AVISO] {saida.name} já existe (coleta de hoje). Nada foi feito.")
        print("Use --forcar para substituir o CSV de hoje (o bruto antigo é sempre mantido).")
        return
    arquivo_raw = PASTA_RAW / loja / f"{loja}_bruto_{agora:%Y%m%d_%H%M}.jsonl.gz"

    vistos, registros, duplicados = set(), [], 0
    with gzip.open(arquivo_raw, "wt", encoding="utf-8") as raw:
        for rotulo, fq in consultas:
            print(f"\n>> {rotulo}  (fq={fq})")
            for produto in paginar(base, fq, rotulo, max_paginas):
                pid = produto.get("productId")
                if pid in vistos:
                    duplicados += 1
                    continue
                vistos.add(pid)
                raw.write(json.dumps(produto, ensure_ascii=False) + "\n")
                registros.append(extrair_registro(produto, loja, rotulo, data_coleta))

    df = pd.DataFrame(registros)
    df.to_csv(saida, index=False, encoding="utf-8-sig")
    print("\n" + "=" * 60)
    print(f"Loja: {loja} | produtos únicos: {len(df)} | duplicados ignorados: {duplicados}")
    print(f"Bruto : {arquivo_raw}")
    print(f"Limpo : {saida}")
    if not df.empty:
        print(df.groupby(["genero"]).size().to_string())
