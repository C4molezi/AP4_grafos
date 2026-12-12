# Atividade Prática 4 — Fluxo Máximo e Corte Mínimo

## 1. Descrição do Projeto

Este projeto implementa, utilizando apenas a biblioteca padrão do Python 3, o método de **Ford-Fulkerson** (nas variantes **Busca em Profundidade — DFS** e **Edmonds-Karp — BFS**) e o cálculo do **Corte Mínimo** em redes de fluxo dirigidas.

O projeto serve tanto como motor genérico para cálculo de fluxo máximo em grafos dirigidos quanto como ferramenta de apoio à decisão para dois problemas clássicos de otimização combinatória:
1. **Escoamento da Safra:** determina a capacidade máxima diária de transporte de grãos de múltiplos silos até o Porto de Rio Grande, identifica gargalos logísticos (trechos rodoviários/hidroviários e terminais de transbordo) e simula o impacto de obras de infraestrutura.
2. **Alocação de Estágios:** resolve o problema de emparelhamento bipartido máximo entre alunos e vagas de estágio ofertadas por empresas, além de identificar quais empresas aumentariam a taxa de alocação caso ofertassem uma vaga extra.

---

## 2. Estrutura do Projeto

```text
AP4/
├── README.md
├── fluxo.py
├── safra.py
├── estagios.py
└── exemplos/
    ├── clrs.txt
    ├── antiparalelas.txt
    ├── desconexa.txt
    ├── rodovias.txt
    ├── producao.txt
    ├── terminais.txt
    ├── vagas.txt
    └── interesses.txt
```

* `fluxo.py`: estruturas `Aresta` e `RedeFluxo` (com suporte a grafo residual, arestas antiparalelas e agregação de arestas paralelas), algoritmos `ford_fulkerson_dfs`, `edmonds_karp` e `corte_minimo`, além de interface CLI e modo de benchmark.
* `safra.py`: modelagem e resolução do problema de escoamento da safra (redução de múltiplas fontes via super-fonte, divisão de vértice no terminal hidroviário `TH` e simulação de obras).
* `estagios.py`: modelagem e resolução da alocação de alunos a vagas de estágio via rede bipartida de fluxo e simulação de vaga adicional por empresa.
* `exemplos/`: arquivos de entrada em texto simples utilizados nos testes e estudos de caso.

---

## 3. Instalação

### Pré-requisitos
* **Python 3.8 ou superior** instalado no sistema.
* Nenhuma dependência externa é necessária (o código utiliza exclusivamente módulos nativos como `collections`, `argparse`, `sys`, `time` e `typing`).

---

## 4. Uso

Todos os comandos abaixo devem ser executados a partir da pasta `AP4/`.

### 4.1. Cálculo de Fluxo Máximo e Corte Mínimo (`fluxo.py`)

**Rede clássica do CLRS (fluxo máximo esperado = `23`):**
```bash
python3 fluxo.py --input exemplos/clrs.txt --fonte s --sumidouro t
```

**Rede com arestas antiparalelas (fluxo máximo esperado = `14`):**
```bash
python3 fluxo.py --input exemplos/antiparalelas.txt --fonte S --sumidouro T
```

**Rede desconexa / sumidouro inalcançável (fluxo máximo esperado = `0`, corte mínimo vazio):**
```bash
python3 fluxo.py --input exemplos/desconexa.txt --fonte S --sumidouro T
```

**Executando com Ford-Fulkerson (DFS) em vez de Edmonds-Karp (BFS):**
```bash
python3 fluxo.py --input exemplos/clrs.txt --fonte s --sumidouro t --metodo dfs
```

**Benchmark comparativo entre Edmonds-Karp (BFS) e Ford-Fulkerson (DFS):**
```bash
python3 fluxo.py --input exemplos/clrs.txt --fonte s --sumidouro t --benchmark
```

### 4.2. Escoamento da Safra (`safra.py`)

Executa a modelagem da rede logística, calcula o fluxo máximo até o Porto de Rio Grande (`RG`), aponta os gargalos via corte mínimo, avalia o cenário sem restrição no terminal `TH` e simula obras de `+20 cargas/dia`:

```bash
python3 safra.py
```

### 4.3. Alocação de Estágios (`estagios.py`)

Calcula o emparelhamento ótimo entre alunos e empresas e simula o ganho da negociação de `+1` vaga adicional para cada empresa:

```bash
python3 estagios.py
```

---

## 5. Modelagem e Resultados dos Estudos de Caso

### 5.1. Escoamento da Safra (`safra.py`)

Para reduzir o problema original (4 silos produtores e limite de transbordo no vértice `TH`) a uma rede de fluxo padrão:
1. **Super-fonte (`SUPER_FONTE`):** conectada a cada silo (`CS: 80`, `RS: 50`, `CA: 40`, `CP: 30`) com capacidade igual à sua produção diária.
2. **Divisão de vértice (*vertex splitting*) em `TH`:** o terminal `TH` é dividido em `TH_in` e `TH_out`, conectados pela aresta `TH_in -> TH_out` de capacidade `45`.

```text
                      +--(80)--> [CS] --(70)--> [TH_in] ==(45)==> [TH_out] --(60)--> [POA] --(90)--> [RG]
                      |           |                                                    ^              ^
[SUPER_FONTE] --------+--(50)--> [RS]   (demais conexões rodoviárias via RP, PG,       |              |
                      +--(40)--> [CA]    CP, ES, CQ...) -------------------------------+--(80)--------+
                      +--(30)--> [CP]                                                    [PE]
```

* **Escoamento total:** chegam **165 cargas/dia** ao Porto de Rio Grande (`RG`) de um total de **200 cargas/dia** produzidas (déficit de 35 cargas/dia).
* **Gargalos (Corte Mínimo):** Terminal `TH` (`45`), `RP -> POA` (`15`), `PG -> POA` (`25`) e `PE -> RG` (`80`), somando `165`.
* **Cenário sem restrição em `TH`:** o fluxo sobe para **170 cargas/dia** (`+5`), pois o trecho `POA -> RG` (capacidade `90`) satura e passa a compor o corte mínimo junto com `PE -> RG` (`80`).
* **Melhor obra (`+20 cargas/dia`):** ampliar `PE -> RG` (de `80` para `100`) eleva o fluxo para **180 cargas/dia** (`+15`). Obras fora do corte mínimo geram ganho zero porque o corte mínimo atual permanece como limitante superior; o ganho da melhor obra é `+15` (menor que `20`) porque os acessos que chegam em `PE` (`CP->PE: 25`, `ES->PE: 30` e `PG->CQ->PE: 40`) limitam a entrada total em `PE` a `95 cargas/dia`.

### 5.2. Alocação de Estágios (`estagios.py`)

Modelagem bipartida com arestas unitárias de `SUPER_FONTE` para cada aluno, arestas unitárias de cada aluno para as empresas de seu interesse e arestas das empresas para `SUPER_SUMIDOURO` com capacidade igual ao total de vagas:

```text
                  +--(1)--> [ALU01] --(1)--> [AGRODADOS] --(2)--+
                  |            \                                |
[SUPER_FONTE] ----+--(1)--> [ALU02]      ...                    +--> [SUPER_SUMIDOURO]
                  |                                             |
                  +--(1)--> [ALU11] --(1)--> [LAB_UFSM]  --(4)--+
```

* **Alocação ótima:** **9 de 11 alunos** são alocados (mesmo havendo 10 vagas), pois `LAB_UFSM` fica com 1 vaga ociosa (`3/4`) enquanto há excesso de demanda nos demais grupos de empresas.
* **Negociação de `+1` vaga:** adicionar uma vaga em **`AGRODADOS`**, **`COOPSUL`**, **`JACUI_ENERGIA`** ou **`PREFEITURA`** eleva o total de alocados de **9 para 10** (`+1`).

---

## Autor 
Gabriel Augusto Camolezi