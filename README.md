# Análise de Desigualdade Salarial e Poder de Compra por Gênero (RAIS SP, C&A & Hering)

## 1. Objetivo e Hipóteses
Este projeto investiga o impacto duplo da desigualdade de gênero no consumo cotidiano, cruzando dados censitários de remuneração do mercado formal paulista com a precificação de peças de vestuário equivalentes no varejo.

- **H1:** O gap salarial entre homens e mulheres persiste mesmo após normalização por carga horária e escolaridade.
- **H2:** Itens equivalentes de vestuário apresentam precificação superior no segmento feminino (*Pink Tax*).
- **H3:** O esforço de compra (medido em horas de trabalho necessárias por peça) é substancialmente maior para mulheres.

## 2. Fontes de Dados e Metodologia
- **Mercado de Trabalho (RAIS - Ministério do Trabalho / PDET):** 14.934.483 vínculos ativos válidos no estado de São Paulo (após filtragem de ativos em 31/12 e remoção de *outliers* extremos). Processamento em lote via Python (`pandas` com *chunking*).
- **Varejo de Vestuário (C&A e Hering):** 42.025 produtos coletados via APIs públicas de catálogo (plataforma VTEX) em 27/11/2026, resultando em **23.870 peças comparáveis** distribuídas em 6 categorias equivalentes (`Feminino` e `Masculino`).
- **Métricas:** Uso de **mediana (Q2)** e **intervalo interquartil (Q1–Q3)** na análise salarial e de esforço de compra, e médias padronizadas por categoria na comparação de preços de tabela, evitando distorções causadas por assimetrias de distribuição e composição de catálogo.

## 3. Principais Resultados

### 3.1. Desigualdade Salarial (RAIS - SP)
| Indicador | Feminino | Masculino | Diferença / Gap |
| :--- | :---: | :---: | :---: |
| Vínculos Ativos | 6.919.507 (46,33%) | 8.014.976 (53,67%) | -7,34 p.p. |
| Mediana Salarial Mensal | R$ 2.655,44 | R$ 3.210,03 | **-17,28%** (-R$ 554,59) |
| Mediana Salário-Hora | R$ 14,59/h | R$ 17,08/h | **-14,55%** (-R$ 2,49/h) |
| Gap no Ensino Superior | R$ 5.312,48 | R$ 6.956,08 | **-23,63%** |
| Gap na Pós-Graduação | R$ 10.320,46 | R$ 14.366,03 | **-28,16%** |

![Gap Mensal vs Hora](graficos/01_gap_mensal_vs_hora.png)
![Distribuição e Assimetria](graficos/02_distribuicao_quartis_assimetria.png)
![Teto de Vidro por Escolaridade](graficos/03_gap_por_escolaridade.png)

### 3.2. Análise de Preços: Roupas Femininas São Mais Caras que as Masculinas?

**Como os dados foram coletados.** Os preços foram obtidos nos catálogos online da **C&A** e da **Hering** por meio das APIs públicas de catálogo (plataforma VTEX), sem autenticação, sem *web scraping* e sem dados simulados. A coleta foi feita em **27/11/2026 (Black Friday)** e reuniu 42.025 produtos. Na C&A, os produtos foram coletados pelos departamentos *Moda Feminina* e *Moda Masculina*; na Hering, por categoria de produto, com o gênero identificado pelo campo `GÊNERO` do catálogo.

**Como as categorias foram padronizadas.** As lojas classificam as peças de formas diferentes (a C&A, por exemplo, agrupa regatas e camisetas em "Blusas"). Por isso, as categorias foram padronizadas pelo nome do produto, e a comparação considera apenas seis categorias com produtos femininos e masculinos nas duas lojas: **Camisetas, Regatas, Camisas, Polos, Calças e Shorts/Bermudas**. Foram excluídos produtos infantis, unissex, peças sem equivalente (vestidos, saias, kits etc.) e a categoria Blusas, que não tem equivalente masculino. Restaram **23.870 produtos** (C&A: 17.785; Hering: 6.085).

**Como a diferença foi calculada.** A comparação é feita **dentro de cada categoria**, nunca misturando categorias diferentes, usando o preço original (de tabela), que sofre menos influência das promoções da Black Friday:

> Diferença % = (preço médio feminino − preço médio masculino) ÷ preço médio masculino × 100

Resultado positivo significa que o produto feminino tem preço médio maior. A diferença geral de cada loja é a média das categorias ponderada pelo número de produtos de cada uma (diferença "padronizada"), o que evita que a mistura de categorias distorça o resultado.

**Diferença média entre roupas femininas e masculinas equivalentes (preço original):**

| Loja | Preço médio feminino* | Preço médio masculino* | Diferença | Diferença % (IC 95%) |
| :--- | :---: | :---: | :---: | :---: |
| C&A | R$ 132,17 | R$ 113,49 | +R$ 18,68 | **+16,5%** (+15,4% a +17,5%) |
| Hering | R$ 170,61 | R$ 150,77 | +R$ 19,84 | **+13,2%** (+11,8% a +14,6%) |

*\*Médias padronizadas pelas categorias (mesma composição de categorias para os dois gêneros).*

O gráfico abaixo mostra os preços médios brutos de cada loja, sem controle de categoria; a comparação justa é a da tabela acima e do gráfico por categoria a seguir.

![Preço original médio por loja e gênero](resultados/graficos/g1_preco_medio_por_loja.png)

**Diferença percentual por categoria (preço original):**

| Categoria | C&A | Hering |
| :--- | :---: | :---: |
| Regatas | +18,8% | **+51,5%** |
| Camisas | **+36,4%** | +6,7% |
| Polos | +0,8%* | +25,2% |
| Calças | +18,4% | +9,2% |
| Shorts e bermudas | +12,7% | +8,9% |
| Camisetas | −3,8% | +1,2%* |

*\*Diferença sem significância estatística (p > 0,05).*

![Diferença percentual por categoria e loja](resultados/graficos/g3_diferenca_percentual.png)

**Principais conclusões dos resultados de preços:**
- **Maiores diferenças:** Regatas na Hering (+51,5%), Camisas na C&A (+36,4%) e Polos na Hering (+25,2%).
- **Menores diferenças:** Camisetas nas duas lojas e Polos na C&A ficaram próximas de zero; apenas as Camisetas da C&A apresentaram preço feminino menor (−3,8%).
- **Semelhança entre as lojas:** as duas lojas apresentam diferença geral positiva e o mesmo sentido da diferença em 5 das 6 categorias, mas a intensidade varia. A diferença geral da C&A é de 1,5 a 5,0 pontos percentuais maior que a da Hering, embora a Hering tenha diferenças maiores em Regatas e Polos.
- **Sensibilidade:** com o preço promocional (Black Friday), a diferença cai para +3,5% na Hering e vai a +19,5% na C&A; considerando só produtos disponíveis, fica em +9,1% na Hering e −3,0% na C&A. A Hering manteve diferença positiva em todas as versões testadas; na C&A o resultado depende mais do filtro aplicado.

### 3.3. Impacto no Poder de Compra Real (Cruzamento RAIS + Varejo)
Para mensurar o esforço real de consumo, o preço mediano de cada uma das 6 categorias equivalentes (base de 23.870 produtos) foi dividido pelo salário-hora mediano de cada gênero na RAIS SP (**R$ 14,59/h** para mulheres e **R$ 17,08/h** para homens), convertendo o custo monetário em **horas de trabalho necessárias** (`notebooks/analise_conjunta.ipynb`):

| Categoria | Preço Mediano (Fem / Masc) | Horas de Trabalho (Fem) | Horas de Trabalho (Masc) | Diferença de Esforço |
| :--- | :---: | :---: | :---: | :---: |
| **Camisas** | R$ 219,99 / R$ 99,99 | 15,1h | 5,8h | **+9,2h** (+157,8%) |
| **Polos** | R$ 169,99 / R$ 129,99 | 11,7h | 7,6h | **+4,0h** (+53,1%) |
| **Calças** | R$ 189,99 / R$ 159,99 | 13,0h | 9,4h | **+3,7h** (+39,0%) |
| **Regatas** | R$ 99,99 / R$ 69,99 | 6,8h | 4,1h | **+2,8h** (+67,1%) |
| **Shorts e bermudas** | R$ 139,99 / R$ 119,99 | 9,6h | 7,0h | **+2,6h** (+36,4%) |
| **Camisetas** | R$ 89,99 / R$ 69,99 | 6,2h | 4,1h | **+2,1h** (+50,5%) |
| **Cesta Completa (6 peças)** | **R$ 909,94 / R$ 649,94** | **62,4h** (~7,8 dias) | **38,1h** (~4,8 dias) | **+24,3h** (+3,0 dias) |

- Em **100% das categorias comparadas (6 de 6)**, as mulheres precisam dedicar mais horas de trabalho para adquirir a peça equivalente, inclusive considerando os preços promocionais de Black Friday.
- Para adquirir uma peça mediana de cada uma das 6 categorias, uma mulher precisa trabalhar **3 dias inteiros a mais** (jornadas de 8h) do que um homem.

![Poder de Compra Real: Horas de Trabalho por Categoria](graficos/04_esforco_compra_horas.png)

### 3.4. Limitações do Estudo
- **Sazonalidade da coleta de preços:** a captura ocorreu em **um único dia (Black Friday)**, quando promoções e disponibilidade diferem do padrão anual.
- **Equivalência por categoria:** as categorias comparam tipos de peça equivalentes, não peças idênticas (modelagem, tecido e acabamento podem variar).
- **Recorte amostral:** jaquetas, suéteres e casacos não foram comparados, e Blusas ficaram de fora por falta de equivalente masculino; cada variação de cor aparece como um item no catálogo.
- **Natureza observacional:** os dados descrevem disparidades salariais e de preços de tabela observados nas bases e **não comprovam causalidade** nem intenção discriminatória isolada.

### 3.5. Conclusão Geral e Veredito das Hipóteses
- **H1 Confirmada:** No mercado formal de São Paulo, mulheres recebem mediana salarial **17,28% menor** no mês e **14,55% menor** por hora trabalhada, com agravamento nos níveis superiores de ensino (chegando a **28,16%** na pós-graduação).
- **H2 Confirmada com ressalvas por categoria:** Comparando categorias equivalentes, as roupas femininas apresentaram preço de tabela médio **16,5% maior na C&A e 13,2% maior na Hering**, com destaque para Regatas (+51,5% na Hering) e Camisas (+36,4% na C&A), enquanto Camisetas apresentaram paridade ou leve vantagem feminina (−3,8% na C&A).
- **H3 Confirmada:** A combinação de menor remuneração por hora e preços superiores na maioria das categorias confirma uma **dupla desvantagem econômica** no consumo cotidiano, exigindo maior jornada de trabalho das mulheres para adquirir todos os tipos de peças analisados.

## 4. Estrutura do Repositório
**Análise salarial (RAIS SP) e integração conjunta:**
- `coleta_salarios.py`: extração e higienização em lote dos microdados da RAIS SP.
- `notebooks/analise_salarios.ipynb`: estatística descritiva, salário-hora, recorte por escolaridade e visualizações.
- `notebooks/analise_conjunta.ipynb`: cruzamento entre salário-hora (RAIS) e preços do varejo (`cruzamento_esforco_compra.csv`).
- `graficos/`: visualizações da análise salarial e do esforço de compra em alta resolução (300 DPI).

**Análise de preços de roupas (C&A e Hering):**
- `teste_apis_precos.py` e `vtex_comum.py`: diagnóstico inicial e funções compartilhadas das APIs VTEX.
- `coleta_cea.py` e `coleta_hering.py`: coleta dos catálogos da C&A e da Hering.
- `consolidar_base.py` e `tratamento.py`: unificação, padronização das 6 categorias e filtragem dos 23.870 produtos válidos.
- `analise_estatistica.py` e `graficos.py`: testes estatísticos (*bootstrap*, IC 95%) e gráficos de preços.
- `dados/raw/` e `dados/processed/`: microdados brutos (ignorados no Git) e bases tratadas (`base_tratada.csv`, `resumo_geral_salarios.csv`, `resumo_salarios_escolaridade.csv`, `cruzamento_esforco_compra.csv`).
- `resultados/tabelas/` e `resultados/graficos/`: tabelas estatísticas e gráficos da análise de preços.