"""
Gráficos para o relatório final (resultados/graficos/g1..g4.png).

Entrada : dados/processed/base_tratada.csv e resultados/tabelas/*.csv
Saída   : resultados/graficos/g1..g4 (PNG). Regenerados a cada execução.
"""

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.ticker import FuncFormatter

from vtex_comum import PASTA_PROCESSED, RAIZ

sys.stdout.reconfigure(encoding="utf-8")

TAB = RAIZ / "resultados" / "tabelas"
PASTA_GRAF = RAIZ / "resultados" / "graficos"
PASTA_GRAF.mkdir(parents=True, exist_ok=True)

NOMES = {"cea": "C&A", "hering": "Hering"}
ORDEM_GEN = ["Feminino", "Masculino"]
COR = {"Feminino": "#C2185B", "Masculino": "#1565C0"}
brl = FuncFormatter(lambda v, _: "R$ " + f"{v:,.0f}".replace(",", "."))

sns.set_theme(style="whitegrid", font_scale=1.0)

df = pd.read_csv(PASTA_PROCESSED / "base_tratada.csv", dtype={"produto_id": str})
df = df[df["entra_na_analise"]].copy()
df["genero"] = df["genero_final"]
df["loja_nome"] = df["loja"].map(NOMES)
ORDEM_CAT = sorted(df["categoria"].unique())
ORDEM_LOJA = [NOMES[l] for l in ("cea", "hering") if l in df["loja"].unique()]
DATA_COLETA = str(df["data_coleta"].min())[:10]
OBS_BF = " (Black Friday)" if DATA_COLETA == "2026-11-27" else ""
RODAPE = (f"Fonte: APIs de catálogo das lojas (VTEX), coleta em {DATA_COLETA}{OBS_BF}. "
          f"n = {len(df):,} produtos".replace(",", "."))


def rotulo_reais(ax):
    for c in ax.containers:
        ax.bar_label(c, labels=[f"R$ {b.get_height():.0f}" for b in c], fontsize=8, padding=2)


def salvar(fig, nome):
    fig.text(0.01, 0.005, RODAPE, fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    caminho = PASTA_GRAF / nome
    fig.savefig(caminho, dpi=200)
    plt.close(fig)
    print("salvo:", caminho)


# G1 - preço médio por loja e gênero
fig, ax = plt.subplots(figsize=(8, 6))
sns.barplot(data=df, x="loja_nome", y="preco_original", hue="genero", order=ORDEM_LOJA,
            hue_order=ORDEM_GEN, palette=COR, errorbar=("ci", 95), ax=ax)
rotulo_reais(ax)
ax.yaxis.set_major_formatter(brl)
ax.set_title("Preço original médio: feminino x masculino, por loja\n"
             "(todas as categorias juntas, sem controle de categoria; ver gráfico 4)")
ax.set_xlabel("")
ax.set_ylabel("Preço original médio (R$)")
ax.legend(title="Público")
salvar(fig, "g1_preco_medio_por_loja.png")

# G2 - preço médio por categoria (um painel por loja)
fig, axes = plt.subplots(1, len(ORDEM_LOJA), figsize=(8 * len(ORDEM_LOJA), 6.5), sharey=True)
for ax, loja in zip(axes, ORDEM_LOJA):
    sns.barplot(data=df[df["loja_nome"] == loja], x="categoria", y="preco_original", hue="genero",
                order=ORDEM_CAT, hue_order=ORDEM_GEN, palette=COR, errorbar=("ci", 95), ax=ax)
    rotulo_reais(ax)
    ax.set_title(loja)
    ax.set_xlabel("")
    ax.set_ylabel("Preço original médio (R$)")
    ax.yaxis.set_major_formatter(brl)
    ax.tick_params(axis="x", rotation=25)
    ax.legend(title="Público")
fig.suptitle("Preço original médio por categoria, feminino x masculino", fontsize=14)
salvar(fig, "g2_preco_por_categoria.png")


# G3 - diferença % por categoria + geral padronizada
cat = pd.read_csv(TAB / "t_categoria_principal.csv")
pad = pd.read_csv(TAB / "t_padronizada_principal.csv")
geral = pd.DataFrame({"loja": pad["loja"], "categoria": "GERAL (padronizada)", "dif_pct": pad["dif_pct_padronizada"]})
g3 = pd.concat([cat[["loja", "categoria", "dif_pct"]], geral], ignore_index=True)
g3["loja_nome"] = g3["loja"].map(NOMES)
ordem3 = ORDEM_CAT + ["GERAL (padronizada)"]
fig, ax = plt.subplots(figsize=(12, 6.5))
sns.barplot(data=g3, x="categoria", y="dif_pct", hue="loja_nome", order=ordem3,
            hue_order=ORDEM_LOJA, palette={"C&A": "#6A1B9A", "Hering": "#EF6C00"}, ax=ax)
for c in ax.containers:
    ax.bar_label(c, labels=[f"{b.get_height():+.1f}%" for b in c], fontsize=8, padding=2)
ax.axhline(0, color="black", linewidth=0.8)
ax.set_title("Diferença percentual de preço original: (feminino - masculino) / masculino\n"
             "Positivo = feminino mais caro")
ax.set_xlabel("")
ax.set_ylabel("Diferença percentual (%)")
ax.tick_params(axis="x", rotation=25)
ax.legend(title="Loja")
salvar(fig, "g3_diferenca_percentual.png")

# G4 - preço original x preço atual (promocional)
longo = df.melt(id_vars=["loja_nome", "genero"], value_vars=["preco_original", "preco_atual"],
                var_name="tipo_preco", value_name="preco").dropna(subset=["preco"])
titulos = {"preco_original": "Preço original (tabela)", "preco_atual": "Preço atual (com promoção)"}
fig, axes = plt.subplots(1, 2, figsize=(14, 6), sharey=True)
for ax, tipo in zip(axes, ["preco_original", "preco_atual"]):
    sns.barplot(data=longo[longo["tipo_preco"] == tipo], x="loja_nome", y="preco", hue="genero",
                order=ORDEM_LOJA, hue_order=ORDEM_GEN, palette=COR, errorbar=("ci", 95), ax=ax)
    rotulo_reais(ax)
    ax.set_title(titulos[tipo])
    ax.set_xlabel("")
    ax.set_ylabel("Preço médio (R$)")
    ax.yaxis.set_major_formatter(brl)
    ax.legend(title="Público")
fig.suptitle("Preços originais x promocionais (coleta na Black Friday; todas as categorias juntas)", fontsize=14)
salvar(fig, "g4_original_vs_promocional.png")
