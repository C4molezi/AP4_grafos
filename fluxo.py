"""
Implementação de Redes de Fluxo, Ford-Fulkerson (DFS), Edmonds-Karp (BFS)
e Corte Mínimo para a Atividade Prática 4 (Teoria dos Grafos).

Uso via CLI:
    python fluxo.py --input exemplos/clrs.txt --fonte s --sumidouro t
    python fluxo.py --input exemplos/clrs.txt --fonte s --sumidouro t --metodo dfs
    python fluxo.py --input exemplos/clrs.txt --fonte s --sumidouro t --benchmark
"""

from __future__ import annotations

import argparse
from collections import deque
import sys
import time
from typing import Dict, List, Optional, Set, Tuple


class Aresta:
    """Representa uma aresta dirigida (original ou reversa) no grafo residual."""

    __slots__ = ("origem", "destino", "capacidade", "fluxo", "original", "rev")

    def __init__(
        self,
        origem: str,
        destino: str,
        capacidade: int,
        original: bool = True,
    ) -> None:
        self.origem: str = origem
        self.destino: str = destino
        self.capacidade: int = capacidade
        self.fluxo: int = 0
        self.original: bool = original
        self.rev: Optional[Aresta] = None

    @property
    def capacidade_residual(self) -> int:
        """Retorna a capacidade residual atual c_f(u, v) = c(u, v) - f(u, v)."""
        return self.capacidade - self.fluxo

    def __repr__(self) -> str:
        tipo = "orig" if self.original else "rev"
        return (
            f"Aresta({self.origem}->{self.destino}, "
            f"fluxo={self.fluxo}/{self.capacidade}, {tipo})"
        )


class RedeFluxo:
    """
    Grafo dirigido com suporte a grafo residual, arestas antiparalelas
    e agregação de arestas paralelas.
    """

    def __init__(self) -> None:
        self.adj: Dict[str, List[Aresta]] = {}
        self.vertices: Set[str] = set()
        self._originais_por_par: Dict[Tuple[str, str], Aresta] = {}
        self._ordem_originais: List[Aresta] = []
        self.estatisticas: Dict[str, float] = {}

    def adicionar_vertice(self, v: str) -> None:
        """Garante que o vértice v exista na estrutura da rede."""
        if v not in self.adj:
            self.adj[v] = []
        self.vertices.add(v)

    def adicionar_aresta(self, origem: str, destino: str, capacidade: int) -> Aresta:
        """
        Adiciona uma aresta dirigida (origem -> destino) com a capacidade dada.

        - Se já existir uma aresta original para o mesmo par ordenado (origem, destino),
          soma as capacidades.
        - Se existir a aresta antiparalela (destino -> origem), cria um par
          independente (direta, reversa), evitando colisões no grafo residual.
        """
        if capacidade < 0:
            raise ValueError(
                f"Capacidade negativa não permitida na aresta {origem}->{destino}: {capacidade}"
            )

        self.adicionar_vertice(origem)
        self.adicionar_vertice(destino)

        chave = (origem, destino)
        if chave in self._originais_por_par:
            aresta_existente = self._originais_por_par[chave]
            aresta_existente.capacidade += capacidade
            return aresta_existente

        direta = Aresta(origem, destino, capacidade, original=True)
        reversa = Aresta(destino, origem, 0, original=False)
        direta.rev = reversa
        reversa.rev = direta

        self.adj[origem].append(direta)
        self.adj[destino].append(reversa)

        self._originais_por_par[chave] = direta
        self._ordem_originais.append(direta)
        return direta

    def arestas_originais(self) -> List[Aresta]:
        """Retorna todas as arestas originais da rede na ordem de inserção."""
        return list(self._ordem_originais)

    def resetar_fluxo(self) -> None:
        """Zera o fluxo de todas as arestas (originais e reversas)."""
        for lista in self.adj.values():
            for aresta in lista:
                aresta.fluxo = 0
        self.estatisticas = {}

    def clonar(self) -> RedeFluxo:
        """Cria uma cópia independente da rede com fluxo zerado."""
        copia = RedeFluxo()
        for v in self.vertices:
            copia.adicionar_vertice(v)
        for aresta in self._ordem_originais:
            copia.adicionar_aresta(aresta.origem, aresta.destino, aresta.capacidade)
        return copia


def carregar_rede(caminho: str) -> RedeFluxo:
    """
    Carrega uma rede de fluxo a partir de um arquivo texto no formato:
        ORIGEM DESTINO CAPACIDADE

    Linhas vazias e linhas iniciadas com '#' são ignoradas.
    """
    rede = RedeFluxo()
    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:
            for num_linha, linha in enumerate(arquivo, start=1):
                conteudo = linha.strip()
                if not conteudo or conteudo.startswith("#"):
                    continue
                partes = conteudo.split()
                if len(partes) != 3:
                    raise ValueError(
                        f"Formato inválido em '{caminho}' (linha {num_linha}): '{conteudo}'. "
                        "Esperado: ORIGEM DESTINO CAPACIDADE."
                    )
                origem, destino, cap_str = partes
                try:
                    capacidade = int(cap_str)
                except ValueError as exc:
                    raise ValueError(
                        f"Capacidade não inteira em '{caminho}' (linha {num_linha}): '{cap_str}'."
                    ) from exc
                rede.adicionar_aresta(origem, destino, capacidade)
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"Arquivo de entrada não encontrado: '{caminho}'. "
            "Verifique o caminho e execute a partir da pasta 'atividade-fluxo/'."
        ) from exc

    return rede


def _aumentar_caminho(
    s: str, t: str, pai: Dict[str, Aresta]
) -> int:
    """
    Calcula o gargalo ao longo do caminho s -> t reconstruído via dicionário `pai`
    e atualiza o fluxo nas arestas diretas e reversas.
    """
    gargalo: Optional[int] = None
    atual = t
    while atual != s:
        aresta = pai[atual]
        res = aresta.capacidade_residual
        if gargalo is None or res < gargalo:
            gargalo = res
        atual = aresta.origem

    assert gargalo is not None and gargalo > 0

    atual = t
    while atual != s:
        aresta = pai[atual]
        assert aresta.rev is not None
        aresta.fluxo += gargalo
        aresta.rev.fluxo -= gargalo
        atual = aresta.origem

    return gargalo


def _coletar_fluxos_originais(G: RedeFluxo) -> Dict[Tuple[str, str], int]:
    """Extrai um mapa {(u, v): fluxo} para todas as arestas originais da rede."""
    return {
        (aresta.origem, aresta.destino): aresta.fluxo
        for aresta in G.arestas_originais()
    }


def ford_fulkerson_dfs(
    G: RedeFluxo, s: str, t: str
) -> Tuple[int, Dict[Tuple[str, str], int]]:
    """
    Executa o método de Ford-Fulkerson utilizando busca em profundidade (DFS iterativa).

    Retorna:
        (fluxo_maximo, fluxos), onde `fluxos` mapeia (u, v) -> fluxo na aresta original.
    """
    G.resetar_fluxo()
    G.adicionar_vertice(s)
    G.adicionar_vertice(t)

    inicio = time.perf_counter()
    fluxo_maximo = 0
    caminhos = 0
    nos_visitados_total = 0

    if s != t:
        while True:
            pai: Dict[str, Aresta] = {}
            visitados: Set[str] = {s}
            pilha: List[str] = [s]
            encontrou = False

            while pilha:
                u = pilha.pop()
                nos_visitados_total += 1
                if u == t:
                    encontrou = True
                    break
                for aresta in G.adj.get(u, []):
                    v = aresta.destino
                    if v not in visitados and aresta.capacidade_residual > 0:
                        visitados.add(v)
                        pai[v] = aresta
                        if v == t:
                            encontrou = True
                            break
                        pilha.append(v)
                if encontrou:
                    break

            if not encontrou:
                break

            fluxo_maximo += _aumentar_caminho(s, t, pai)
            caminhos += 1

    tempo_s = time.perf_counter() - inicio
    G.estatisticas = {
        "caminhos_aumentantes": caminhos,
        "nos_visitados": nos_visitados_total,
        "tempo_s": tempo_s,
    }
    return fluxo_maximo, _coletar_fluxos_originais(G)


def edmonds_karp(
    G: RedeFluxo, s: str, t: str
) -> Tuple[int, Dict[Tuple[str, str], int]]:
    """
    Executa o algoritmo de Edmonds-Karp (Ford-Fulkerson com BFS para escolher
    sempre o caminho aumentante com menor número de arestas).

    Retorna:
        (fluxo_maximo, fluxos), onde `fluxos` mapeia (u, v) -> fluxo na aresta original.
    """
    G.resetar_fluxo()
    G.adicionar_vertice(s)
    G.adicionar_vertice(t)

    inicio = time.perf_counter()
    fluxo_maximo = 0
    caminhos = 0
    nos_visitados_total = 0

    if s != t:
        while True:
            pai: Dict[str, Aresta] = {}
            visitados: Set[str] = {s}
            fila: deque[str] = deque([s])
            encontrou = False

            while fila:
                u = fila.popleft()
                nos_visitados_total += 1
                for aresta in G.adj.get(u, []):
                    v = aresta.destino
                    if v not in visitados and aresta.capacidade_residual > 0:
                        visitados.add(v)
                        pai[v] = aresta
                        if v == t:
                            encontrou = True
                            break
                        fila.append(v)
                if encontrou:
                    break

            if not encontrou:
                break

            fluxo_maximo += _aumentar_caminho(s, t, pai)
            caminhos += 1

    tempo_s = time.perf_counter() - inicio
    G.estatisticas = {
        "caminhos_aumentantes": caminhos,
        "nos_visitados": nos_visitados_total,
        "tempo_s": tempo_s,
    }
    return fluxo_maximo, _coletar_fluxos_originais(G)


def corte_minimo(
    Gf: RedeFluxo, s: str, fluxo_maximo: Optional[int] = None
) -> Tuple[Set[str], List[Aresta]]:
    """
    A partir do grafo residual final `Gf`, encontra o corte mínimo (S, V \\ S):
      - S: conjunto de vértices alcançáveis a partir de `s` usando arestas com c_f > 0;
      - arestas_corte: arestas originais (u, v) em E com u in S e v not in S.

    Se `fluxo_maximo` for informado, verifica explicitamente o teorema
    do fluxo máximo e corte mínimo (capacidade do corte == fluxo máximo).
    """
    Gf.adicionar_vertice(s)
    alcancaveis: Set[str] = {s}
    fila: deque[str] = deque([s])

    while fila:
        u = fila.popleft()
        for aresta in Gf.adj.get(u, []):
            v = aresta.destino
            if v not in alcancaveis and aresta.capacidade_residual > 0:
                alcancaveis.add(v)
                fila.append(v)

    arestas_corte: List[Aresta] = [
        aresta
        for aresta in Gf.arestas_originais()
        if aresta.origem in alcancaveis and aresta.destino not in alcancaveis
    ]

    if fluxo_maximo is not None:
        capacidade_corte = sum(a.capacidade for a in arestas_corte)
        assert capacidade_corte == fluxo_maximo, (
            f"Inconsistência no teorema fluxo máximo/corte mínimo: "
            f"capacidade do corte ({capacidade_corte}) != fluxo máximo ({fluxo_maximo})."
        )

    return alcancaveis, arestas_corte


def _formatar_corte(arestas_corte: List[Aresta]) -> str:
    """Formata a linha do corte mínimo no padrão esperado pela atividade."""
    capacidade_total = sum(a.capacidade for a in arestas_corte)
    if not arestas_corte:
        return f"Corte minimo: (vazio) capacidade = {capacidade_total}"
    itens = ", ".join(f"{a.origem}->{a.destino} ({a.capacidade})" for a in arestas_corte)
    return f"Corte minimo: {itens} capacidade = {capacidade_total}"


def executar_benchmark(rede: RedeFluxo, s: str, t: str) -> None:
    """Compara Ford-Fulkerson (DFS) e Edmonds-Karp (BFS) na mesma rede."""
    rede_bfs = rede.clonar()
    fluxo_bfs, _ = edmonds_karp(rede_bfs, s, t)
    stats_bfs = rede_bfs.estatisticas

    rede_dfs = rede.clonar()
    fluxo_dfs, _ = ford_fulkerson_dfs(rede_dfs, s, t)
    stats_dfs = rede_dfs.estatisticas

    assert fluxo_bfs == fluxo_dfs, (
        f"Divergência entre algoritmos: BFS={fluxo_bfs}, DFS={fluxo_dfs}"
    )

    print("\n=== Benchmark: Edmonds-Karp (BFS) vs. Ford-Fulkerson (DFS) ===")
    print(f"{'Algoritmo':<25} {'Fluxo':>8} {'Caminhos':>10} {'Nos Vis.':>10} {'Tempo (ms)':>12}")
    print("-" * 69)
    print(
        f"{'Edmonds-Karp (BFS)':<25} {fluxo_bfs:>8} "
        f"{int(stats_bfs['caminhos_aumentantes']):>10} "
        f"{int(stats_bfs['nos_visitados']):>10} "
        f"{stats_bfs['tempo_s'] * 1000:>12.4f}"
    )
    print(
        f"{'Ford-Fulkerson (DFS)':<25} {fluxo_dfs:>8} "
        f"{int(stats_dfs['caminhos_aumentantes']):>10} "
        f"{int(stats_dfs['nos_visitados']):>10} "
        f"{stats_dfs['tempo_s'] * 1000:>12.4f}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Calcula o fluxo máximo e o corte mínimo em uma rede de fluxo."
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Caminho para o arquivo da rede (formato: ORIGEM DESTINO CAPACIDADE).",
    )
    parser.add_argument("--fonte", required=True, help="Vértice fonte (s).")
    parser.add_argument("--sumidouro", required=True, help="Vértice sumidouro (t).")
    parser.add_argument(
        "--metodo",
        choices=["bfs", "dfs"],
        default="bfs",
        help="Algoritmo a utilizar: 'bfs' (Edmonds-Karp, padrão) ou 'dfs' (Ford-Fulkerson).",
    )
    parser.add_argument(
        "--benchmark",
        action="store_true",
        help="Executa comparação de desempenho entre Edmonds-Karp (BFS) e Ford-Fulkerson (DFS).",
    )
    args = parser.parse_args()

    try:
        rede = carregar_rede(args.input)
    except (FileNotFoundError, ValueError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        sys.exit(1)

    if args.metodo == "bfs":
        fluxo_max, _ = edmonds_karp(rede, args.fonte, args.sumidouro)
    else:
        fluxo_max, _ = ford_fulkerson_dfs(rede, args.fonte, args.sumidouro)

    _, arestas_corte = corte_minimo(rede, args.fonte, fluxo_maximo=fluxo_max)

    print(f"Fluxo maximo: {fluxo_max}")
    for aresta in rede.arestas_originais():
        if aresta.fluxo > 0:
            print(f"{aresta.origem}->{aresta.destino}: {aresta.fluxo}/{aresta.capacidade}")
    print(_formatar_corte(arestas_corte))

    if args.benchmark:
        executar_benchmark(rede, args.fonte, args.sumidouro)


if __name__ == "__main__":
    main()