"""Análise estatística dos preços (feminino x masculino) - C&A e Hering

Entrada : dados/processed/base_tratada.csv
Saída   : resultados/tabelas/*.csv  e  resultados/resumo_analise.txt (regenerados a cada execução)

Fórmula: diferença % = (preço médio feminino - preço médio masculino) / preço médio masculino * 100

Preço principal = PREÇO ORIGINAL (ListPrice), menos afetado por promoções.
A coleta caiu na Black Friday, o preço atual entra como análise complementar.

Robustez: (a) só produtos disponíveis; (b) unidade = MODELO (média das cores do
mesmo modelo), para não contar a mesma peça várias vezes.
"""
import gzip
import json
import sys

import numpy as np
import pandas as pd
from scipy import stats

from vtex_comum import PASTA_PROCESSED, PASTA_RAW, RAIZ, _especificacao

sys.stdout.reconfigure(encoding="utf-8")

PASTA_TAB = RAIZ / "resultados" / "tabelas"
PASTA_TAB.mkdir(parents=True, exist_ok=True)
NOMES = {"cea": "C&A", "hering": "Hering"}
CHAVE_MODELO = {"cea": ["IdModelo"], "hering": ["Produto Base"]}
BOOTSTRAP = 2000
linhas_resumo = []


def saida(texto=""):
    print(texto)
    linhas_resumo.append(str(texto))


def fmt(df):
    return df.to_string(float_format=lambda x: f"{x:,.2f}", index=False)


def carregar_base():
    df = pd.read_csv(PASTA_PROCESSED / "base_tratada.csv", dtype={"produto_id": str})
    df = df[df["entra_na_analise"]].copy()
    df["genero"] = df["genero_final"]
    return df


def mapa_modelos():
    """produto -> modelo, lido do bruto (cache em dados/processed/mapa_modelos.csv)."""
    destino = PASTA_PROCESSED / "mapa_modelos.csv"
    if destino.exists():
        return pd.read_csv(destino, dtype=str).fillna("")
    linhas = []
    for loja, chaves in CHAVE_MODELO.items():
        arquivos = sorted((PASTA_RAW / loja).glob(f"{loja}_bruto_*.jsonl.gz"))
        if not arquivos:
            continue
        print(f"Lendo {arquivos[-1].name} para identificar modelos (pode demorar alguns minutos)...")
        with gzip.open(arquivos[-1], "rt", encoding="utf-8") as f:
            for linha in f:
                p = json.loads(linha)
                linhas.append((loja, str(p.get("productId")), _especificacao(p, chaves)))
    mapa = pd.DataFrame(linhas, columns=["loja", "produto_id", "modelo_id"])
    if len(mapa):
        mapa.to_csv(destino, index=False)
    return mapa


def comparar_categorias(df, col):
    linhas = []
    for (loja, cat), g in df.groupby(["loja", "categoria"]):
        f = g.loc[g["genero"] == "Feminino", col].dropna()
        m = g.loc[g["genero"] == "Masculino", col].dropna()
        if len(f) < 2 or len(m) < 2:
            continue
        dif = f.mean() - m.mean()
        ep = np.sqrt(f.var(ddof=1) / len(f) + m.var(ddof=1) / len(m))
        linhas.append({
            "loja": loja, "categoria": cat, "n_fem": len(f), "n_masc": len(m),
            "media_fem": f.mean(), "media_masc": m.mean(),
            "mediana_fem": f.median(), "mediana_masc": m.median(),
            "dp_fem": f.std(), "dp_masc": m.std(),
            "min_fem": f.min(), "max_fem": f.max(), "min_masc": m.min(), "max_masc": m.max(),
            "dif_abs_rs": dif, "dif_pct": dif / m.mean() * 100,
            "ic95_inf_rs": dif - 1.96 * ep, "ic95_sup_rs": dif + 1.96 * ep,
            "dif_pct_mediana": (f.median() - m.median()) / m.median() * 100,
            "p_welch": stats.ttest_ind(f, m, equal_var=False).pvalue,
            "p_mannwhitney": stats.mannwhitneyu(f, m, alternative="two-sided").pvalue,
        })
    return pd.DataFrame(linhas)


def padronizada(tab):
    linhas = []
    for loja, g in tab.groupby("loja"):
        w = g["n_fem"] + g["n_masc"]
        mf = (g["media_fem"] * w).sum() / w.sum()
        mm = (g["media_masc"] * w).sum() / w.sum()
        linhas.append({"loja": loja, "categorias": len(g), "media_fem_padr": mf,
                       "media_masc_padr": mm, "dif_abs_rs": mf - mm,
                       "dif_pct_padronizada": (mf - mm) / mm * 100})
    return pd.DataFrame(linhas)


def bootstrap_padronizada(df, col, repeticoes=BOOTSTRAP, semente=42):
    """IC95% da diferença % padronizada de cada loja e da diferença entre lojas."""
    rng = np.random.default_rng(semente)
    celulas = {}
    for (loja, cat), g in df.groupby(["loja", "categoria"]):
        f = g.loc[g["genero"] == "Feminino", col].dropna().to_numpy()
        m = g.loc[g["genero"] == "Masculino", col].dropna().to_numpy()
        if len(f) >= 2 and len(m) >= 2:
            celulas.setdefault(loja, []).append((f, m, len(f) + len(m)))
    resultados = {loja: [] for loja in celulas}
    for _ in range(repeticoes):
        for loja, lista in celulas.items():
            num = den = 0.0
            for f, m, w in lista:
                num += w * rng.choice(f, len(f)).mean()
                den += w * rng.choice(m, len(m)).mean()
            resultados[loja].append((num - den) / den * 100)
    linhas = []
    for loja, v in resultados.items():
        linhas.append({"comparacao": NOMES[loja], "ic95_inf_pct": np.percentile(v, 2.5),
                       "ic95_sup_pct": np.percentile(v, 97.5)})
    if "cea" in resultados and "hering" in resultados:
        d = np.array(resultados["cea"]) - np.array(resultados["hering"])
        linhas.append({"comparacao": "C&A menos Hering (p.p.)", "ic95_inf_pct": np.percentile(d, 2.5),
                       "ic95_sup_pct": np.percentile(d, 97.5)})
    return pd.DataFrame(linhas)


def descritiva(df):
    linhas = []
    for (loja, genero), g in df.groupby(["loja", "genero"]):
        for col in ("preco_original", "preco_atual"):
            s = g[col].dropna()
            linhas.append({"loja": loja, "genero": genero, "preco": col, "n": len(s),
                           "media": s.mean(), "mediana": s.median(), "desvio_padrao": s.std(),
                           "minimo": s.min(), "maximo": s.max()})
    return pd.DataFrame(linhas)


def _resumo_desconto(g):
    com = g["desconto_pct"].fillna(0) > 0
    return {"n": len(g), "pct_produtos_com_desconto": com.mean() * 100,
            "desconto_medio_entre_os_com_desconto_pct": g.loc[com, "desconto_pct"].mean(),
            "desconto_medio_geral_pct": g["desconto_pct"].fillna(0).mean()}


def descontos(df):
    por_cat = [{"loja": k[0], "categoria": k[1], "genero": k[2], **_resumo_desconto(g)}
               for k, g in df.groupby(["loja", "categoria", "genero"])]
    por_loja = [{"loja": k[0], "genero": k[1], **_resumo_desconto(g)}
                for k, g in df.groupby(["loja", "genero"])]
    return pd.DataFrame(por_cat), pd.DataFrame(por_loja)


def rodar_variante(nome, df, col):
    tab = comparar_categorias(df, col)
    pad = padronizada(tab)
    tab.to_csv(PASTA_TAB / f"t_categoria_{nome}.csv", index=False)
    pad.to_csv(PASTA_TAB / f"t_padronizada_{nome}.csv", index=False)
    return tab, pad


def main():
    df = carregar_base()
    saida(f"Produtos na análise: {len(df)} | coleta: {str(df['data_coleta'].min())[:10]}")

    contagem = df.groupby(["loja", "genero"]).size().rename("n_produtos").reset_index()
    contagem.to_csv(PASTA_TAB / "t_contagem_loja_genero.csv", index=False)
    saida("\n== Quantidade de produtos por loja e gênero ==")
    saida(fmt(contagem))

    desc = descritiva(df)
    desc.to_csv(PASTA_TAB / "t_descritiva_loja_genero.csv", index=False)
    saida("\n== Estatísticas descritivas por loja e gênero (SEM controle de categoria: só descritivo) ==")
    saida(fmt(desc))

    # --- análise principal
    tab, pad = rodar_variante("principal", df, "preco_original")
    boot = bootstrap_padronizada(df, "preco_original")
    boot.to_csv(PASTA_TAB / "t_bootstrap_principal.csv", index=False)
    cols = ["loja", "categoria", "n_fem", "n_masc", "media_fem", "media_masc", "dif_abs_rs",
            "dif_pct", "dif_pct_mediana", "p_welch", "p_mannwhitney"]
    saida("\n== PRINCIPAL: preço ORIGINAL, comparação dentro de cada categoria ==")
    saida(fmt(tab[cols]))
    saida("\n== PRINCIPAL: diferença % padronizada por categoria (resposta geral, sem efeito de composição) ==")
    saida(fmt(pad))
    saida("\n== IC 95% (bootstrap) da diferença % padronizada e da diferença entre lojas ==")
    saida(fmt(boot))

    saida("\n== Concordância entre lojas (sinal da diferença por categoria, preço original) ==")
    pv = tab.pivot(index="categoria", columns="loja", values="dif_pct")
    if {"cea", "hering"} <= set(pv.columns):
        pv["mesmo_sinal"] = np.sign(pv["cea"]) == np.sign(pv["hering"])
        saida(fmt(pv.reset_index()))
        saida(f"Categorias com mesmo sinal nas duas lojas: {int(pv['mesmo_sinal'].sum())} de {len(pv)}")
    maior = tab.sort_values("dif_pct", ascending=False).iloc[0]
    menor = tab.sort_values("dif_pct").iloc[0]
    saida(f"Maior diferença: {NOMES[maior['loja']]} - {maior['categoria']} ({maior['dif_pct']:+.1f}%)")
    saida(f"Menor diferença: {NOMES[menor['loja']]} - {menor['categoria']} ({menor['dif_pct']:+.1f}%)")

    # descontos / preço atual
    por_cat, por_loja = descontos(df)
    por_cat.to_csv(PASTA_TAB / "t_descontos_categoria.csv", index=False)
    por_loja.to_csv(PASTA_TAB / "t_descontos_loja_genero.csv", index=False)
    saida("\n== Descontos por loja e gênero (coleta na Black Friday: promoções acima do normal) ==")
    saida(fmt(por_loja))
    _, pad_atual = rodar_variante("preco_atual", df.dropna(subset=["preco_atual"]), "preco_atual")
    saida("\n== COMPLEMENTAR: preço ATUAL (promocional), diferença % padronizada ==")
    saida(fmt(pad_atual))

    # robustez
    _, pad_disp = rodar_variante("so_disponiveis", df[df["disponivel"]], "preco_original")
    saida("\n== ROBUSTEZ 1: só produtos disponíveis (preço original) ==")
    saida(fmt(pad_disp))

    mapa = mapa_modelos()
    if len(mapa):
        dm = df.merge(mapa, on=["loja", "produto_id"], how="left")
        dm["modelo_id"] = dm["modelo_id"].replace("", np.nan).fillna(dm["produto_id"])
        dm = dm.groupby(["loja", "categoria", "genero", "modelo_id"], as_index=False)["preco_original"].mean()
        n_mod = dm.groupby(["loja", "genero"]).size().rename("n_modelos").reset_index()
        _, pad_mod = rodar_variante("por_modelo", dm, "preco_original")
        saida("\n== ROBUSTEZ 2: unidade = MODELO (cores do mesmo modelo agrupadas) ==")
        saida(fmt(n_mod))
        saida(fmt(pad_mod))
    else:
        saida("\n[ROBUSTEZ 2 não executada: bruto não encontrado em dados/raw/]")

    (RAIZ / "resultados" / "resumo_analise.txt").write_text("\n".join(linhas_resumo), encoding="utf-8")
    print(f"\nTabelas em {PASTA_TAB}\nResumo em {RAIZ / 'resultados' / 'resumo_analise.txt'}")


if __name__ == "__main__":
    main()
