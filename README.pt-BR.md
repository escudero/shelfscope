# Escolher 200 produtos: algoritmo guloso ou programação inteira?

**shelfscope** · Estudo de [Claudio Escudero](https://claudioescudero.com) · [English](README.md)

O algoritmo guloso levou **1,7 segundo** para completar **7.492 cestas**. O HiGHS levou 145 segundos para provar que esse era o melhor resultado possível entre os 8.000 produtos mais frequentes. O guloso chegou à mesma contagem podendo escolher entre 38.489 produtos. No teste, o guloso completou 4,95% dos pedidos, contra 4,96% da MILP escolhida na validação.

![Cestas completas no histórico após cada escolha. Com 200 produtos, o guloso completa 7.492, a variante ponderada 6.520 e os mais vendidos 3.912.](docs/media/steps-pt.png)

[Percorra as 200 escolhas, produto por produto](docs/media/steps.csv) · [Código dos algoritmos](scripts/03_choose.py)

## Por que a banana ficou em quarto?

A banana apareceu em 22.325 pedidos, mais que qualquer outro produto. Com a loja vazia, só completava **91**. O pacote de bananas orgânicas completava **119**. Foi por aí que o guloso começou.

| Passo | Produto escolhido | Novas cestas completas | Acumulado |
|---:|---|---:|---:|
| 1 | Pacote de bananas orgânicas | 119 | 119 |
| 2 | Refrigerante | 111 | 230 |
| 3 | Água de nascente | 108 | 338 |
| 4 | Banana | 93 | 431 |

Na quarta rodada, a banana já valia duas cestas a mais. **O ganho muda a cada escolha.** No código, `A` é uma matriz esparsa com uma linha por pedido e uma coluna por produto. O vetor `missing` guarda quantos produtos ainda faltam em cada pedido.

```python
# Com α = 0, só contam os pedidos aos quais falta um item.
gain = A.T @ (missing == 1)
gain[chosen] = -1
j = np.lexsort((-popularity, -gain))[0]
```

A multiplicação soma os ganhos dos candidatos. Desempato pela popularidade, coloco o vencedor na prateleira e atualizo só os pedidos que o contêm. Na versão ponderada, dou a cada candidato `α ** (m - 1)` por pedido em que faltam `m` itens. Com α = 0,5, os créditos são 1, ½, ¼…

## O que a MILP enxerga que o guloso pode perder?

Imagine dez cestas de pão com queijo e uma só de café. Com duas vagas, o guloso puro pega o café primeiro e perde a chance de fechar as dez. A programação linear inteira mista (MILP) escolhe o conjunto de uma vez.

Usei uma variável binária `x` por produto e uma variável `y` entre 0 e 1 por cesta distinta. Juntei pedidos iguais com peso `w`.

```text
maximizar  Σ w[b] · y[b]
sujeito a  Σ x[j] = 200
           y[b] ≤ x[j]   para cada produto j da cesta b
```

Se faltar qualquer produto, uma das restrições força `y` a zero. Se todos estiverem na loja, maximizar a soma leva `y` a 1. Por isso só `x` precisa ser binária.

Com o catálogo inteiro, o solver chegou a 7.473 cestas em dez minutos sem provar o ótimo. Com 4.000 candidatos, provou 7.491 em 42 segundos. Dobrar o catálogo rendeu uma cesta a mais no histórico. Na validação, ganhou a lista de 200 produtos escolhidos entre 4.000 candidatos.

[Tempo e resultado por tamanho de catálogo](docs/media/milp_pools.png)

## E nos pedidos que ficaram de fora?

Você já colocou morangos na prateleira. Sobrou uma vaga. **Laranja ou água com gás?**

Encontrei estes dois pedidos no Instacart. Se eu escolher pela popularidade, levo a laranja. Se eu contar quantas compras consigo atender por inteiro, levo a água. Dá para abrir espaço para as duas, mas aí outro produto precisa sair.

![Dois pedidos de morangos. Os mais vendidos completam o da laranja, a MILP completa o da água e a seleção equilibrada completa ambos.](docs/media/hero-pt.png)

[Veja quais produtos entraram em cada lista](docs/media/stock.csv) · [Compare os departamentos](docs/media/departments.png)

## O que eu perdi ao trocar 154 produtos

Eu montei duas lojas de 200 produtos com os mesmos 150.608 pedidos anteriores. Na primeira, contei em quantos pedidos apareceu cada produto e fiquei com os 200 primeiros. Na segunda, usei programação inteira (MILP). Cada compra valia um ponto se eu tivesse tudo. Se faltasse um único item, zero.

Depois passei **65.605 pedidos** pelas duas lojas. A segunda completou **2.502 compras que a primeira não conseguia atender**. Mas perdi 760 que antes saíam completas. Só 752 deram certo nas duas.

| Como escolhi os 200 | Compras completas | Itens encontrados por compra¹ |
|---|---:|---:|
| Mais vendidos | 1.512 (2,30%) | 28,76% |
| Máximo de cestas completas · MILP | **3.254 (4,96%)** | 19,27% |
| Seleção equilibrada | 2.697 (4,11%) | 28,16% |

¹ Calculei a fração atendida de cada lista e tirei a média. Uma compra de dois itens pesa tanto quanto uma de vinte.

A laranja orgânica apareceu em **1.980** pedidos anteriores. A água com gás, em **594**. Saiu a laranja, entrou a água. Para entender por quê, basta imaginar uma lista de dez itens da qual faltam três. Incluir a laranja ajuda o cliente, mas não rende um ponto sequer.

Na terceira loja, usei o guloso com α = 0,5. Com essa regra, consegui **1.185 compras completas a mais** que os mais vendidos e perdi só 0,60 ponto percentual de cobertura média. É a lista que eu levaria para um teste em loja.

[Quantos itens tinham as cestas completas?](docs/media/basket_sizes.png) · [Quanto custou cada ganho de cobertura?](docs/media/frontier.png)

## O que essa loja mede

Simulei disponibilidade, não vendas. Não sei se alguém trocaria de marca, quanto gastaria ou se voltaria à loja. Cada produto ocupa uma vaga, seja uma garrafa ou uma caixa. Até a melhor lista deixa algo de fora em 95% dos pedidos do aplicativo.

<details>
<summary>Como separei os clientes, escolhi as listas e calculei os intervalos</summary>

Usei os primeiros 25 MB do histórico, ordenado por ID, sem datas globais. O corte pode truncar o último pedido. Separei o último pedido rotulado de cada cliente em validação (65.604) e teste (65.605), com seed 7. A ordem temporal vale por cliente.

Na validação escolhi o método com mais compras completas. Depois de ver a perda de cobertura no primeiro teste, fiz uma análise exploratória: entre as listas que perdiam até 1 ponto percentual na validação, qual completava mais pedidos? Ganhou o guloso com α = 0,5. Se faltam *m* itens antes da escolha, cada um vale α elevado a *m − 1*. Assim, um item que fecha a compra vale 1 e um que deixa só mais um faltando vale 0,5.

No teste, a MILP completou 2,15 vezes o número de pedidos do baseline (IC 95% de 2,05 a 2,27). Fiz bootstrap pareado por cliente com 2.000 reamostragens. O intervalo mede a variação entre clientes com as listas fixas.

</details>

## Teste nas suas cestas

O [`scripts/shelfscope.py`](scripts/shelfscope.py) lê qualquer CSV com uma linha por item e as colunas `basket` e `product`:

```bash
python scripts/shelfscope.py minhas_cestas.csv --k 50                     # guloso, mais cestas completas
python scripts/shelfscope.py minhas_cestas.csv --k 50 --alpha 0.5         # guloso, equilibrado
python scripts/shelfscope.py minhas_cestas.csv --k 50 --milp-pool 500     # também a MILP exata
```

```
top_sellers          complete  1.03%   served 16.32%
greedy_add_a0.0      complete  1.94%   served 12.23%
milp                 complete  1.78%   served 12.81%
```

Ele grava a última prateleira em `shelf.csv`. Esses números são dentro da amostra: separe um período posterior para conferir.


<details>
<summary>Reproduzir o estudo: dados, comandos e scripts</summary>

## Os dados

| Dataset | Conteúdo | Usado |
|---|---|---|
| **Instacart Online Grocery Shopping 2017**, cópia livre [`attik/Instacart-Market-Basket-Analysis`](https://huggingface.co/datasets/attik/Instacart-Market-Basket-Analysis), revisão `ff7fd35` | 3,4 milhões de pedidos de 206 mil clientes, 50 mil produtos em 134 corredores e 21 departamentos | Os primeiros 25 MB do `order_products__prior.csv` (150.608 pedidos passados com 38.489 produtos, amostra por ID); `order_products__train.csv` (131.209 últimos pedidos); `orders.csv`, produtos, corredores e departamentos. Cerca de 160 MB |

## Como reproduzir

Linux ou macOS, Python 3.12 e [uv](https://docs.astral.sh/uv/). Sem GPU. Rodou num notebook com 12 GB; a MILP com 8.000 produtos usa 1,7 GB de RAM.

```bash
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -r requirements.txt

python scripts/01_fetch.py       # amostra do Instacart, ~160 MB (~1 min)
python scripts/02_prepare.py     # cestas de passado, validação e teste (5 s)
python scripts/03_choose.py      # todas as prateleiras (~14 min; 10 deles na MILP com todos os produtos)
python scripts/04_evaluate.py    # escolhas na validação, resultado no teste (6 s)
python scripts/05_figures.py     # imagens do README e dados do vídeo (3 s)
```

Cada script tem os parâmetros no topo. O `04_evaluate.py` grava todos os resultados em `data/output/results.json`.

## Organização do repositório

Cada script é uma etapa e só lê o que as etapas anteriores gravaram.

| Script | O que faz | Algoritmos e técnicas | Grava |
|---|---|---|---|
| [`01_fetch.py`](scripts/01_fetch.py) | Baixa os arquivos do Instacart numa revisão fixa. Do arquivo de 578 MB de pedidos passados, baixa só os primeiros 25 MB. | Requisição HTTP Range | `data/raw/` |
| [`02_prepare.py`](scripts/02_prepare.py) | Separa as cestas em passado (para escolher) e último pedido de cada cliente (para medir), e divide os clientes em validação e teste. | Holdout temporal, split por cliente com seed fixa | `data/output/past_items.parquet`, `future_items.parquet` |
| [`03_choose.py`](scripts/03_choose.py) | Escolhe os 200 produtos com cada método e parâmetro, só com as cestas passadas. | Mais vendidos, **seleção gulosa para frente** com α, **eliminação gulosa para trás**, **MILP** resolvida pelo **HiGHS** com pool dos mais vendidos | `data/output/shelves.json`, `choose_log.json` |
| [`04_evaluate.py`](scripts/04_evaluate.py) | Mede cada prateleira na validação e no teste, escolhe a melhor e a equilibrada na validação e compara o que cada uma mantém. | Taxa de cestas completas, item fill rate, bootstrap pareado por cliente (2.000 reamostragens) | `data/output/results.json` |
| [`05_figures.py`](scripts/05_figures.py) | Desenha as imagens do README e grava os números e as listas de produtos do vídeo. | matplotlib | `docs/media/*.png`, `docs/media/*.csv`, `data/output/video/` |
| [`common.py`](scripts/common.py) | Código comum: caminhos, tamanho da prateleira, a matriz cesta × produto e a medida de uma prateleira. | Matriz esparsa (SciPy) | — |
| [`shelfscope.py`](scripts/shelfscope.py) | Ferramenta de linha de comando para o seu CSV (veja acima). | Seleção gulosa para frente, MILP | `shelf.csv` |

`data/` não está no git. Rodar os scripts recria a pasta.

</details>

## Créditos e licenças

- **Código:** © 2026 Claudio Escudero, [CC BY-NC 4.0](LICENSE), só para uso não comercial.
- **Dados:** *The Instacart Online Grocery Shopping Dataset 2017*, acessado em https://www.instacart.com/datasets/grocery-shopping-2017, pela cópia na Hugging Face de `attik`; uso não comercial. Os dados são baixados da fonte, não redistribuídos.
- **Solver:** [HiGHS](https://highs.dev) (Huangfu e Hall, *Mathematical Programming Computation*, 2018), pelo `highspy`.
- **Guloso para problemas de cobertura:** Nemhauser, Wolsey e Fisher, *Mathematical Programming*, 1978.
