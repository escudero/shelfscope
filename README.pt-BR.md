# shelfscope: uma loja com espaço para 200 produtos. Quais 200?

🌐 [English](README.md) · **Português (Brasil)**

Uma loja de bairro pequena só tem espaço para 200 produtos. A escolha óbvia são os 200 mais vendidos. Eu quis ver se um otimizador acha outros 200 que deixam mais clientes saírem com **tudo** o que vieram comprar. Escolhi a prateleira com os pedidos passados de 150.608 cestas do Instacart e medi o resultado em 65.605 pedidos posteriores, que nenhum método viu.

> Um estudo pessoal de **Claudio Escudero** ([claudioescudero.com](https://claudioescudero.com) · [linkedin.com/in/claudioescudero](https://www.linkedin.com/in/claudioescudero/)). Não é um produto nem uma biblioteca.

<p align="center"><img src="docs/media/hero.png" width="820" alt="Dois gráficos de barras. Cestas que saem completas: mais vendidos 2,3%, guloso equilibrado 4,1%, MILP 5,0%. Itens encontrados na prateleira: mais vendidos 28,8%, guloso equilibrado 28,2%, MILP 19,3%"></p>
<sub>Teste: o último pedido de 65.605 clientes do Instacart, depois de todos os pedidos usados para escolher a prateleira.</sub>

## Em resumo

- ✅ **O otimizador dobra as cestas completas.** Com os 200 mais vendidos, 2,3% das cestas futuras saem completas. Com os 200 escolhidos pela **MILP**, 5,0%: 2,15× [IC 95% 2,05–2,27].
- ✅ **Uma prateleira equilibrada leva quase todo o ganho de graça.** A prateleira gulosa com α = 0,5 completa 4,1% das cestas (1,79× [1,72–1,86]) e atende 28,2% de todos os itens, contra 28,8% dos mais vendidos.
- ❌ **A melhor prateleira para cestas completas atende menos itens.** A prateleira da MILP mantém só 46 dos 200 mais vendidos. Ela tira cebola, alho e limão orgânicos, e os itens encontrados caem de 28,8% para 19,3%.
- ✅ **O algoritmo guloso simples empata com o solver exato.** A seleção gulosa para frente leva 2 s e completa tantas cestas passadas quanto o ótimo provado (7.492). No teste: 4,95% contra 4,96% da MILP, que leva 42 s.
- ❌ **A MILP com os 38.489 produtos não terminou.** Depois de 10 minutos, o HiGHS ainda não tinha um limite útil. Restrita aos 4.000 produtos mais vendidos, ela chegou ao ótimo provado em 42 s.
- ❌ **A maior parte das cestas completas é pequena.** 1.314 das 3.254 cestas completas do teste têm um item. Uma compra do mês com 30 itens quase nunca cabe em 200 produtos.

### Termos

| Termo | O que é |
|---|---|
| cesta | Um pedido do Instacart: o conjunto de produtos dele |
| prateleira | Os 200 produtos que a loja tem |
| cesta completa | Todos os produtos da cesta estão na prateleira |
| itens atendidos | Parte dos produtos da cesta que está na prateleira (item fill rate) |
| mais vendidos | O baseline: os 200 produtos presentes em mais cestas passadas |
| seleção gulosa para frente | Começa vazia e acrescenta, um por vez, o produto com o maior ganho (greedy forward selection) |
| eliminação gulosa para trás | Começa com os N mais vendidos e tira, um por vez, o produto que quebra menos cestas (greedy backward elimination) |
| MILP | Programação linear inteira mista: um modelo exato do problema, resolvido pelo HiGHS |
| pool | Os N produtos mais vendidos entre os quais a MILP e a eliminação para trás podem escolher |
| α (alfa) | Peso que o guloso dá às cestas quase completas (veja abaixo) |
| passado / validação / teste | Os pedidos passados escolhem a prateleira. O último pedido de metade dos clientes (validação) escolhe o método e os parâmetros. A outra metade (teste) é usada uma vez só, para os números daqui |

## Como funciona

```mermaid
flowchart LR
    D["Instacart<br/>pedidos"] --> P["Cestas passadas<br/>150.608"]
    D --> F["Último pedido<br/>de cada cliente"]
    P --> S["Escolher 200 produtos<br/>mais vendidos / guloso / MILP"]
    F --> V["Validação<br/>escolhe método e α"]
    F --> T["Teste<br/>cestas completas"]
    S --> V --> T
```

1. **Download** de uma amostra do Instacart: 150.608 pedidos passados e o último pedido de 131.209 clientes.
2. **Split.** Os pedidos passados escolhem a prateleira. O último pedido de cada cliente vem depois de todos os pedidos passados dele, então funciona como um holdout temporal. Os clientes são divididos ao meio, com seed fixa: validação e teste.
3. **Escolher 200 produtos** com cada método, só com os pedidos passados.
4. **Medir** cada prateleira na validação, escolher a melhor e medir uma vez no teste, com bootstrap por cliente para o IC 95%.

## O problema, e por que ele é difícil

Uma cesta só é completa se **todos** os produtos dela estão na prateleira. Então o objetivo é:

> escolher 200 produtos para maximizar o número de cestas passadas que cabem inteiras neles.

É um problema de cobertura máxima num hipergrafo: cada cesta é uma hiperaresta que liga os produtos dela, e só conta se todos forem escolhidos. É NP-difícil. Também não é submodular: um produto pode não valer nada sozinho e valer muito junto com os parceiros dele. Por isso, a garantia de sempre dos algoritmos gulosos em problemas de cobertura não vale aqui.

**Modelo MILP.** Uma variável binária x por produto (está ou não na prateleira) e uma y por cesta distinta (completa ou não). Cestas iguais são juntadas, com peso w.

```
max  Σ_b  w_b · y_b
s.a. y_b ≤ x_j      para cada produto j da cesta b
     Σ_j  x_j = 200
     x_j ∈ {0, 1},   0 ≤ y_b ≤ 1
```

Só as cestas com todos os produtos dentro do pool podem ficar completas, então as outras ficam de fora. Com um pool de 4.000 produtos, são 39.382 cestas distintas, e o HiGHS prova o ótimo em 42 s.

**Seleção gulosa para frente.** A cada passo, o ganho de um produto é o número de cestas que ele completa agora, mais α^(m−1) para cada cesta que ele deixa faltando m produtos. Com α = 0, só contam as cestas completadas na hora. Com α maior, contam também os produtos que deixam muitas cestas mais perto de completas, como o leite.

**Eliminação gulosa para trás.** Começa com os N mais vendidos, em que toda cesta dentro do pool está completa. Tira, um por vez, o produto cuja saída quebra menos cestas completas.

## Resultados

Cada método com todos os parâmetros que testei. A validação escolhe; o teste aparece só como referência.

| Método | Completas, validação | Atendidos, validação | Completas, teste | Atendidos, teste | Em comum com os mais vendidos | Tempo (s) |
|---|---|---|---|---|---|---|
| mais vendidos | 2,40% | 28,9% | 2,31% | 28,8% | 200 | — |
| guloso para frente, α = 0 | 4,92% | 19,4% | 4,95% | 19,3% | 46 | 1,7 |
| guloso para frente, α = 0,1 | 4,83% | 21,4% | 4,83% | 21,4% | 58 | 1,8 |
| guloso para frente, α = 0,3 | 4,62% | 24,8% | 4,54% | 24,7% | 85 | 1,8 |
| **guloso para frente, α = 0,5** (equilibrado) | 4,20% | 28,3% | **4,11%** | **28,2%** | 124 | 1,7 |
| guloso para trás, pool 400 | 2,92% | 28,8% | 2,83% | 28,7% | 157 | 0,1 |
| guloso para trás, pool 1.000 | 3,82% | 27,8% | 3,84% | 27,7% | 121 | 0,1 |
| guloso para trás, pool 2.000 | 4,63% | 24,4% | 4,56% | 24,3% | 84 | 0,4 |
| guloso para trás, pool 4.000 | 4,89% | 20,1% | 4,89% | 20,0% | 51 | 1,3 |
| MILP, pool 400 | 2,93% | 28,7% | 2,84% | 28,6% | 155 | 0,5 |
| MILP, pool 1.000 | 3,80% | 27,7% | 3,83% | 27,6% | 119 | 3,1 |
| MILP, pool 2.000 | 4,63% | 24,1% | 4,56% | 24,0% | 82 | 9,5 |
| **MILP, pool 4.000** (mais cestas) | **4,96%** | 19,4% | **4,96%** | 19,3% | 46 | 42 |
| MILP, pool 8.000 | 4,92% | 19,4% | 4,95% | 19,3% | 46 | 145 |
| MILP, todos os produtos | 4,89% | 19,4% | 4,91% | 19,3% | 45 | 603, parou |

Duas escolhas, as duas na validação:

- **Mais cestas completas:** a MILP com pool de 4.000.
- **Equilibrada:** a que mais completa cestas entre as prateleiras que perdem no máximo 1 ponto de itens atendidos. É o guloso com α = 0,5.

| No teste, contra os mais vendidos | Cestas completas | Itens atendidos |
|---|---|---|
| Mais vendidos | 2,31% [2,19–2,42] | 28,8% |
| Guloso equilibrado | 4,11% [3,96–4,26], 1,79× [1,72–1,86] | 28,2%, −0,6 ponto [−0,7 a −0,5] |
| MILP, mais cestas | 4,96% [4,79–5,12], 2,15× [2,05–2,27] | 19,3%, −9,5 pontos [−9,7 a −9,3] |

Os intervalos vêm de um **bootstrap por cliente** (2.000 reamostragens, pareado). Cada cesta do teste é de um cliente diferente.

<p align="center"><img src="docs/media/frontier.png" width="640" alt="Gráfico de dispersão de cestas completas contra itens atendidos no teste. Os mais vendidos ficam embaixo à direita (28,8% atendidos, 2,3% completas). O guloso com α de 0,5 a 0 sobe para a esquerda, até 5,0% completas e 19,3% atendidos. A MILP e o guloso para trás ficam na mesma curva"></p>

Todos os métodos caem na mesma curva: mais cestas completas custam itens atendidos. O α move o guloso ao longo dessa curva.

### O que muda na prateleira

<p align="center"><img src="docs/media/departments.png" width="640" alt="Barras por departamento, mais vendidos contra MILP: hortifrúti 109 para 69, laticínios e ovos 48 para 25, bebidas 15 para 29, snacks 1 para 35"></p>

Os mais vendidos são quase todos hortifrúti e laticínios. Esses produtos estão em muitas cestas, mas sempre ao lado de outros, então quase nunca completam uma cesta sozinhos. A MILP troca 154 deles. Saem cebola amarela, alho, abobrinha e limão orgânicos. Entram água mineral com gás, leite semidesnatado, salsa, tortilla chips, mix de castanhas e cookies: produtos que muitas vezes são o pedido inteiro, ou que vêm com poucos parceiros que também estão na prateleira.

<p align="center"><img src="docs/media/basket_sizes.png" width="640" alt="Barras de cestas completas do teste por tamanho. Mais vendidos: 803 com um item, 353 com dois, 172 com três. MILP: 1.314 com um item, 776 com dois, 471 com três, e mais em todos os tamanhos"></p>

A prateleira da MILP completa mais cestas em todos os tamanhos, não só as de um item.

### A MILP e o tamanho do pool

<p align="center"><img src="docs/media/milp_pools.png" width="640" alt="Gráfico de linha: cestas passadas completas por tamanho do pool da MILP. 3,2% com 400 produtos, 4,1% com 1.000, 4,7% com 2.000, 5,0% com 4.000 e 8.000, um pouco menos com todos os produtos, em que o solver parou no limite de 10 minutos. O guloso chega a 5,0% em 2 segundos"></p>

Um pool maior dá uma prateleira melhor até 4.000 produtos. Com 8.000, o objetivo no passado só cresce uma cesta (7.491 para 7.492). Com os 38.489 produtos, o HiGHS bateu o limite de 10 minutos com uma prateleira um pouco pior que a do pool de 4.000 e sem limite útil. A seleção gulosa para frente completa 7.492 cestas passadas em 2 segundos: o mesmo que o ótimo provado com pool de 8.000, e uma a mais que o pool de 4.000.

## O que deu errado no caminho

| Problema | O que fiz |
|---|---|
| O PuLP 4 mudou a API das variáveis, e a primeira MILP quebrou em `LpVariable(cat=...)` | Montei o modelo direto no `highspy`, a API Python do HiGHS, como matriz esparsa |
| A MILP com os 38.489 produtos parou no limite de 10 minutos com limite superior de 150.608 cestas (todas), então não provou nada | Restringi a um pool dos mais vendidos. Com 4.000, o ótimo sai provado em 42 s, e 8.000 só acrescenta uma cesta |
| A prateleira com mais cestas completas tira básicos como cebola e alho, e os itens atendidos caem de 28,8% para 19,3% | Acrescentei o peso α ao guloso e uma escolha equilibrada na validação: no máximo 1 ponto de itens atendidos perdido |
| Com α = 0, o guloso começa com muitos empates (nenhum produto completa cesta sozinho, fora as cestas de um item) | Desempatei pelo número de cestas com o produto |
| A teoria não garante nada para o guloso aqui, porque o problema não é submodular | Comparei com o ótimo provado da MILP: os dois completam 7.492 cestas passadas |
| Um pool pequeno esconde o ganho: a MILP com 400 produtos fica só 0,5 ponto acima dos mais vendidos | Testei pools de 400 até todos os produtos na validação |
| Cestas completas são raras com qualquer prateleira: de 2% a 5% | Mantive o número. O Instacart vende 50 mil produtos e o pedido médio tem 10; uma loja de bairro de verdade tem menos produtos e cestas menores |

## Os dados

| Dataset | Conteúdo | Usado |
|---|---|---|
| **Instacart Online Grocery Shopping 2017**, cópia livre [`attik/Instacart-Market-Basket-Analysis`](https://huggingface.co/datasets/attik/Instacart-Market-Basket-Analysis), revisão `ff7fd35` | 3,4 milhões de pedidos de 206 mil clientes, 50 mil produtos em 134 corredores e 21 departamentos | Os primeiros 25 MB do `order_products__prior.csv` (150.608 pedidos passados com 38.489 produtos, uma amostra ao acaso porque o número do pedido não segue o tempo); `order_products__train.csv` (131.209 últimos pedidos); `orders.csv`, produtos, corredores e departamentos. Cerca de 160 MB |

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

`python scripts/03_choose.py --fast` pula a MILP e roda em 10 s. Cada script tem os parâmetros no topo. O `04_evaluate.py` grava todos os resultados em `data/output/results.json`.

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

## Organização do repositório

Cada script é uma etapa e só lê o que as etapas anteriores gravaram.

| Script | O que faz | Algoritmos e técnicas | Grava |
|---|---|---|---|
| [`01_fetch.py`](scripts/01_fetch.py) | Baixa os arquivos do Instacart numa revisão fixa. Do arquivo de 578 MB de pedidos passados, baixa só os primeiros 25 MB. | Requisição HTTP Range | `data/raw/` |
| [`02_prepare.py`](scripts/02_prepare.py) | Separa as cestas em passado (para escolher) e último pedido de cada cliente (para medir), e divide os clientes em validação e teste. | Holdout temporal, split por cliente com seed fixa | `data/output/past_items.parquet`, `future_items.parquet` |
| [`03_choose.py`](scripts/03_choose.py) | Escolhe os 200 produtos com cada método e parâmetro, só com as cestas passadas. | Mais vendidos, **seleção gulosa para frente** com α, **eliminação gulosa para trás**, **MILP** resolvida pelo **HiGHS** com pool dos mais vendidos | `data/output/shelves.json`, `choose_log.json` |
| [`04_evaluate.py`](scripts/04_evaluate.py) | Mede cada prateleira na validação e no teste, escolhe a melhor e a equilibrada na validação e compara o que cada uma mantém. | Taxa de cestas completas, item fill rate, bootstrap pareado por cliente (2.000 reamostragens) | `data/output/results.json` |
| [`05_figures.py`](scripts/05_figures.py) | Desenha as imagens do README e grava os números e as listas de produtos do vídeo. | matplotlib | `docs/media/*.png`, `data/output/video/` |
| [`common.py`](scripts/common.py) | Código comum: caminhos, tamanho da prateleira, a matriz cesta × produto e a medida de uma prateleira. | Matriz esparsa (SciPy) | — |
| [`shelfscope.py`](scripts/shelfscope.py) | Ferramenta de linha de comando para o seu CSV (veja acima). | Seleção gulosa para frente, MILP | `shelf.csv` |

`data/` não está no git. Rodar os scripts recria a pasta.

## Limitações

- **O Instacart é mercado on-line.** O catálogo tem 50 mil produtos, e os clientes compram de muitos corredores. Uma loja de bairro tem outros clientes e cestas menores.
- **"Completa" é tudo ou nada.** Um cliente que acha 9 de 10 produtos ainda pode comprá-los. O número de itens atendidos cobre esse lado.
- **Sem quantidade, preço, margem ou espaço de prateleira.** Cada produto ocupa uma vaga e cada cesta vale um.
- **Sem substitutos.** Se falta uma marca de leite, o cliente pode levar outra. O modelo conta a cesta como incompleta.
- **Uma amostra:** os primeiros 25 MB de pedidos passados mais o último pedido de cada cliente, sem datas.
- **A MILP com todos os produtos não chegou ao ótimo.** A melhor prateleira provada usa um pool com os 4.000 mais vendidos.

## Créditos e licenças

- **Código:** © 2026 Claudio Escudero, [CC BY-NC 4.0](LICENSE), só para uso não comercial.
- **Dados:** *The Instacart Online Grocery Shopping Dataset 2017*, acessado em https://www.instacart.com/datasets/grocery-shopping-2017, pela cópia na Hugging Face de `attik`; uso não comercial. Os dados são baixados da fonte, não redistribuídos.
- **Solver:** [HiGHS](https://highs.dev) (Huangfu e Hall, *Mathematical Programming Computation*, 2018), pelo `highspy`.
- **Guloso para problemas de cobertura:** Nemhauser, Wolsey e Fisher, *Mathematical Programming*, 1978.
- **Estudos relacionados:** [basketlore](https://github.com/escudero/basketlore), que usa a mesma amostra do Instacart para regras de "comprados juntos", e [zerocast](https://github.com/escudero/zerocast), a outra metade da mesma votação no LinkedIn: prever as vendas do Walmart com modelos que nunca as viram.
