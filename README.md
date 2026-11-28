# Análise de Desigualdade Salarial e Poder de Compra por Gênero (RAIS SP & C&A)

## 1. Objetivo e Hipóteses
Este projeto investiga o impacto duplo da desigualdade de gênero no consumo cotidiano, cruzando dados censitários de remuneração do mercado formal paulista com a precificação de peças de vestuário equivalentes no varejo.

- **H1:** O gap salarial entre homens e mulheres persiste mesmo após normalização por carga horária e escolaridade.
- **H2:** Itens equivalentes de vestuário apresentam precificação superior no segmento feminino (*Pink Tax*).
- **H3:** O esforço de compra (medido em horas de trabalho necessárias por peça) é substancialmente maior para mulheres.

## 2. Fontes de Dados e Metodologia
- **Mercado de Trabalho (RAIS - Ministério do Trabalho / PDET):** 14.934.483 vínculos ativos válidos no estado de São Paulo (após filtragem de ativos em 31/12 e remoção de *outliers* extremos). Processamento em lote via Python (`pandas` com *chunking*).
- **Varejo de Vestuário (C&A):** Amostra de peças equivalentes coletadas por departamento (`Feminino` e `Masculino`).
- **Métricas:** Uso de **mediana (Q2)** e **intervalo interquartil (Q1–Q3)** para evitar distorção causada pela assimetria salarial e de preços.

## 3. Principais Resultados

### 3.1. Desigualdade Salarial (RAIS - SP)
| Indicador | Feminino | Masculino | Diferença / Gap |
| :--- | :---: | :---: | :---: |
| Vínculos Ativos | 6.919.507 (46,33%) | 8.014.976 (53,67%) | -7,34 p.p. |
| Mediana Salarial Mensal | R$ 2.655,44 | R$ 3.210,03 | **-17,28%** (-R$ 554,59) |
| Mediana Salário-Hora | R$ 14,59/h | R$ 17,08/h | **-14,55%** (-R$ 2,49/h) |
| Gap no Ensino Superior | R$ 5.312,48 | R$ 6.956,08 | **-23,63%** |
| Gap na Pós-Graduação | R$ 10.320,46 | R$ 14.366,03 | **-28,16%** |

### 3.2. Precificação no Varejo (C&A)
*(Em atualização após integração de `dados/processed/roupas_cea_limpo.csv`)*

### 3.3. Impacto no Poder de Compra (Esforço em Horas)
*(Em atualização no notebook `notebooks/analise_conjunta.ipynb`)*

### 3.4. Análise de Preços: Roupas Femininas São Mais Caras que as Masculinas?

**Como os dados foram coletados.** Os preços foram obtidos nos catálogos online da **C&A** e da **Hering** por meio das APIs públicas de catálogo (plataforma VTEX), sem autenticação, sem *web scraping* e sem dados simulados. A coleta foi feita em **27/11/2026 (Black Friday)** e reuniu 42.025 produtos. Na C&A, os produtos foram coletados pelos departamentos *Moda Feminina* e *Moda Masculina*; na Hering, por categoria de produto, com o gênero identificado pelo campo `GÊNERO` do catálogo.

**Como as categorias foram padronizadas.** As lojas classificam as peças de formas diferentes (a C&A, por exemplo, agrupa regatas e camisetas em "Blusas"). Por isso, as categorias foram padronizadas pelo nome do produto, e a comparação considera apenas seis categorias com produtos femininos e masculinos nas duas lojas: **Camisetas, Regatas, Camisas, Polos, Calças e Shorts/Bermudas**. Foram excluídos produtos infantis, unissex, peças sem equivalente (vestidos, saias, kits etc.) e a categoria Blusas, que não tem equivalente masculino. Restaram **23.870 produtos** (C&A: 17.785; Hering: 6.085).

**Como a diferença foi calculada.** A comparação é feita **dentro de cada categoria**, nunca misturando categorias diferentes, usando o preço original (de tabela), que sofre menos influência das promoções da Black Friday:

> Diferença % = (preço médio feminino − preço médio masculino) ÷ preço médio masculino × 100

Resultado positivo significa que o produto feminino tem preço médio maior. A diferença geral de cada loja é a média das categorias ponderada pelo número de produtos de cada uma (diferença "padronizada"), o que evita que a mistura de categorias distorça o resultado.

### 3.5. Análise de Preços: Resultados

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

**Principais conclusões dos resultados:**
- **Maiores diferenças:** Regatas na Hering (+51,5%), Camisas na C&A (+36,4%) e Polos na Hering (+25,2%).
- **Menores diferenças:** Camisetas nas duas lojas e Polos na C&A ficaram próximas de zero; apenas as Camisetas da C&A apresentaram preço feminino menor (−3,8%).
- **Semelhança entre as lojas:** as duas lojas apresentam diferença geral positiva e o mesmo sentido da diferença em 5 das 6 categorias, mas a intensidade varia. A diferença geral da C&A é de 1,5 a 5,0 pontos percentuais maior que a da Hering, embora a Hering tenha diferenças maiores em Regatas e Polos.
- **Sensibilidade:** com o preço promocional (Black Friday), a diferença cai para +3,5% na Hering e vai a +19,5% na C&A; considerando só produtos disponíveis, fica em +9,1% na Hering e −3,0% na C&A. A Hering manteve diferença positiva em todas as versões testadas; na C&A o resultado depende mais do filtro aplicado.

### 3.6. Análise de Preços: Limitações
- A coleta ocorreu em **um único dia (Black Friday)**, quando promoções e disponibilidade diferem do normal.
- As categorias são equivalentes **por tipo de peça**, não peças idênticas: modelagem, tecido e custo podem variar entre os públicos.
- Jaquetas, suéteres e casacos não foram comparados, e Blusas ficaram de fora por falta de equivalente masculino.
- Cada cor aparece como um produto no catálogo, o que pode repetir peças quase idênticas na amostra.
- O resultado da C&A varia conforme a versão da análise (de −3,0% a +20,4%), e a causa não foi investigada.
- Os dados descrevem o catálogo das duas lojas na data da coleta e não representam todo o varejo de vestuário.

### 3.7. Conclusão da Análise de Preços e Conexão com o Tema do Projeto
**Resposta à pergunta de pesquisa:** comparando categorias equivalentes, as roupas femininas tiveram preço de tabela médio **16,5% maior na C&A e 13,2% maior na Hering**. A diferença não é uniforme: é grande em algumas categorias (Regatas, Camisas, Polos), pequena ou inexistente em outras e, nas Camisetas da C&A, favorável às mulheres.

**Reflexão sobre o tema geral do projeto.** Este projeto trata da desigualdade econômica entre homens e mulheres em duas frentes. A análise salarial (seção 3.1) indica que mulheres têm remuneração mediana menor que a de homens, o que reduz o poder de compra. A diferença de preços encontrada em determinadas categorias de vestuário pode ampliar esse efeito no consumo. Juntas, as duas análises sugerem que mulheres podem enfrentar uma **dupla desvantagem econômica**: receber menos e, em determinadas situações, pagar mais por produtos equivalentes.

Trata-se de uma reflexão a partir dos resultados do projeto: a análise de preços descreve diferenças de preço de tabela entre produtos equivalentes por categoria e **não comprova causalidade** nem intenção discriminatória.

## 4. Estrutura do Repositório
- `coleta_salarios.py`: scripts de extração e higienização em lote.
- `dados/processed/`: tabelas agregadas e limpas utilizadas nas análises.
- `notebooks/`: análises exploratórias individuais e cruzamento conjunto.

**Análise de preços de roupas (C&A e Hering):**
- `teste_apis_precos.py`: teste inicial das APIs das duas lojas.
- `vtex_comum.py`: funções compartilhadas pelos coletores.
- `coleta_cea.py` e `coleta_hering.py`: coleta dos produtos da C&A e da Hering via API.
- `consolidar_base.py`: junta os dados das duas lojas em uma única base.
- `tratamento.py`: padroniza categorias, gênero e preços e define quais produtos entram na análise.
- `analise_estatistica.py`: cálculo das diferenças de preço entre os gêneros.
- `graficos.py`: geração dos gráficos.
- `requirements.txt`: bibliotecas necessárias.
- `dados/raw/`: dados brutos da API (e `dados/raw/testes_api/`, amostras dos testes).
- `dados/processed/`: dados tratados (`base_tratada.csv`, `base_consolidada.csv` e CSVs por loja).
- `resultados/tabelas/`: tabelas com os resultados da análise.
- `resultados/graficos/`: gráficos da análise de preços.
