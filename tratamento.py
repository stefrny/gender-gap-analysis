"""
Tratamento que padroniza categorias, gênero e preços.

Entrada : dados/processed/base_consolidada.csv
Saída   : dados/processed/base_tratada.csv       (TODOS os registros, com flags)
          dados/processed/relatorio_tratamento.txt

Nenhum registro é apagado: cada exclusão da análise fica registrada na coluna
'motivo_exclusao' (justificativa explícita). 'entra_na_analise' = True/False.
Os arquivos de saída são derivados e regenerados a cada execução.
"""

import re
import sys

import pandas as pd

from vtex_comum import PASTA_PROCESSED, normalizar

sys.stdout.reconfigure(encoding="utf-8")

MIN_PRODUTOS_POR_CELULA = 30  # mínimo por (categoria x loja x gênero) para comparar

# Ordem importa: a primeira regra que casar define a categoria.
REGRAS = [
    ("Regatas", r"\bregatas?\b"),
    ("Polos", r"\bpolos?\b"),
    ("Camisetas", r"\bcamisetas?\b|\bt-?shirts?\b"),
    ("Camisas", r"\bcamisas?\b"),
    ("Shorts e bermudas", r"\bshorts?\b|\bbermudas?\b"),
    ("Calças", r"\bcalcas?\b"),
    ("Blusas", r"\bblusas?\b"),
]
# Peças que NÃO são a categoria comparada (kits, vestidos, calça legging, etc.)
NAO_COMPARAVEL = (
    r"\b(conjuntos?|kits?|vestidos?|macacao|macacoes|macaquinhos?|saias?|pijamas?|"
    r"jardineiras?|biquinis?|sungas?|cuecas?|calcinhas?|sutias?|meias?|leggings?|"
    r"jeggings?|camisolas?|cropped|bodys?|bodies|robes?|roupao)\b"
)
INFANTIL = r"\b(?:kids?|infantil|bebe|menino|menina|puc)\b"


def categoria_padronizada(nome, tipo):
    texto = normalizar(nome)
    if re.search(NAO_COMPARAVEL, texto):
        return "Fora do escopo"
    for categoria, padrao in REGRAS:
        if re.search(padrao, texto):
            return categoria
    texto_tipo = normalizar(tipo)
    for categoria, padrao in REGRAS:
        if re.search(padrao, texto_tipo):
            return categoria
    return "Não mapeado"


def main():
    df = pd.read_csv(PASTA_PROCESSED / "base_consolidada.csv", dtype={"produto_id": str})
    n0 = len(df)
    for col in ("nome", "marca", "tipo_bruto", "consulta_origem"):
        df[col] = df[col].fillna("")

    # 1) Gênero final. C&A 'Indefinido' (campo vazio) herda o departamento da consulta.
    df["genero_final"] = df["genero"]
    df["genero_inferido_depto"] = False
    for dep, valor in (("moda feminina", "Feminino"), ("moda masculina", "Masculino")):
        mask = (
            (df["loja"] == "cea")
            & (df["genero"] == "Indefinido")
            & df["consulta_origem"].map(normalizar).str.contains(dep)
        )
        df.loc[mask, "genero_final"] = valor
        df.loc[mask, "genero_inferido_depto"] = True

    # 2) Categoria padronizada, infantil e preço válido.
    df["categoria"] = [categoria_padronizada(n, t) for n, t in zip(df["nome"], df["tipo_bruto"])]
    df["infantil"] = (df["nome"] + " " + df["marca"]).map(normalizar).str.contains(INFANTIL, regex=True)
    df["preco_valido"] = df["preco_original"].notna() & (df["preco_original"] > 0)

    # 3) Motivo de exclusão (primeiro que se aplicar).
    motivo = pd.Series("", index=df.index)
    regras_exclusao = [
        ("infantil", df["infantil"]),
        ("gênero unissex/indefinido", ~df["genero_final"].isin(["Feminino", "Masculino"])),
        ("peça não comparável (kit, vestido, etc.)", df["categoria"] == "Fora do escopo"),
        ("categoria não mapeada", df["categoria"] == "Não mapeado"),
        ("sem preço original válido", ~df["preco_valido"]),
    ]
    for texto, cond in regras_exclusao:
        motivo = motivo.mask((motivo == "") & cond, texto)
    df["motivo_exclusao"] = motivo

    # 4) Categoria só entra se tiver n mínimo nas 4 células (2 lojas x 2 gêneros).
    ok = df[df["motivo_exclusao"] == ""]
    contagem = ok.groupby(["categoria", "loja", "genero_final"]).size().unstack(["loja", "genero_final"]).fillna(0)
    validas = contagem[(contagem >= MIN_PRODUTOS_POR_CELULA).all(axis=1)].index.tolist() if contagem.shape[1] == 4 else []
    ficou_fora = (df["motivo_exclusao"] == "") & ~df["categoria"].isin(validas)
    df.loc[ficou_fora, "motivo_exclusao"] = f"categoria sem >= {MIN_PRODUTOS_POR_CELULA} produtos em cada loja/gênero"
    df["entra_na_analise"] = df["motivo_exclusao"] == ""

    # 5) Relatório
    linhas = []
    add = linhas.append
    add(f"Registros de entrada: {n0}")
    add(f"Entram na análise: {int(df['entra_na_analise'].sum())}")
    add("\n== Motivos de exclusão ==")
    add(df.loc[~df["entra_na_analise"]].groupby(["loja", "motivo_exclusao"]).size().to_string())
    add(f"\nC&A com gênero herdado do departamento: {int(df['genero_inferido_depto'].sum())}")
    add("\n== Produtos (válidos) por categoria x loja x gênero ==")
    add(contagem.astype(int).to_string())
    add(f"\nCategorias mantidas (n >= {MIN_PRODUTOS_POR_CELULA} em cada célula): {validas}")
    add("\n== Estatísticas de preço original por loja/gênero (entram na análise) ==")
    add(df[df["entra_na_analise"]].groupby(["loja", "genero_final"])["preco_original"].describe().round(2).to_string())
    add("\n== Marcas entre os produtos que entram na análise (conferir se não sobrou infantil) ==")
    add(df[df["entra_na_analise"]].groupby(["loja", "marca"]).size().to_string())
    add("\n== Amostra de nomes por categoria (conferir se a regra acertou) ==")
    for cat in [c for c, _ in REGRAS]:
        for loja in ("cea", "hering"):
            nomes = df[(df["categoria"] == cat) & (df["loja"] == loja)]["nome"]
            if len(nomes):
                add(f"[{cat} | {loja}] " + " || ".join(nomes.sample(min(5, len(nomes)), random_state=1)))
    add("\n== Amostra de 30 nomes NÃO mapeados (para ajustar as regras) ==")
    nao = df[df["categoria"] == "Não mapeado"]
    if len(nao):
        add("\n".join(f"{l}: {n}" for l, n in nao[["loja", "nome"]].sample(min(30, len(nao)), random_state=1).values))
    add("\n== Amostra de 15 nomes 'Fora do escopo' ==")
    fora = df[df["categoria"] == "Fora do escopo"]
    if len(fora):
        add("\n".join(f"{l}: {n}" for l, n in fora[["loja", "nome"]].sample(min(15, len(fora)), random_state=1).values))

    texto = "\n".join(linhas)
    print(texto)
    (PASTA_PROCESSED / "relatorio_tratamento.txt").write_text(texto, encoding="utf-8")
    saida = PASTA_PROCESSED / "base_tratada.csv"
    if saida.exists():
        print(f"\n[AVISO] {saida.name} existente foi regenerado.")
    df.to_csv(saida, index=False, encoding="utf-8-sig")
    print(f"\nSalvo: {saida}\nSalvo: {PASTA_PROCESSED / 'relatorio_tratamento.txt'}")


if __name__ == "__main__":
    main()
