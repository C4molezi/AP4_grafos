"""
Problema 2/3 - Escoamento da Safra até o Porto de Rio Grande (RG).

Reduz múltiplas fontes (silos) via super-fonte e restrições de capacidade em
vértices (terminais) via divisão de vértice (vertex splitting), resolvendo o
problema com Edmonds-Karp e corte mínimo de `fluxo.py`.

Uso:
    python safra.py
"""

from __future__ import annotations

import sys
from typing import Dict, List, Optional, Tuple

from fluxo import Aresta, RedeFluxo, corte_minimo, edmonds_karp

SUPER_FONTE = "SUPER_FONTE"
PORTO_DESTINO = "RG"
INCREMENTO_OBRA = 20

CAMINHO_RODOVIAS = "exemplos/rodovias.txt"
CAMINHO_PRODUCAO = "exemplos/producao.txt"
CAMINHO_TERMINAIS = "exemplos/terminais.txt"


def _ler_pares_inteiros(caminho: str) -> Dict[str, int]:
    """Lê arquivos no formato CHAVE VALOR (ignorando linhas vazias e '#')."""
    dados: Dict[str, int] = {}
    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:
            for num_linha, linha in enumerate(arquivo, start=1):
                conteudo = linha.strip()
                if not conteudo or conteudo.startswith("#"):
                    continue
                partes = conteudo.split()
                if len(partes) != 2:
                    raise ValueError(
                        f"Formato inválido em '{caminho}' (linha {num_linha}): '{conteudo}'."
                    )
                chave, valor_str = partes
                dados[chave] = dados.get(chave, 0) + int(valor_str)
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"Arquivo não encontrado: '{caminho}'. "
            "Verifique se a pasta 'exemplos/' está presente no diretório atual."
        ) from exc
    return dados


def _ler_rodovias(caminho: str) -> List[Tuple[str, str, int]]:
    """Lê os trechos rodoviários/hidroviários no formato ORIGEM DESTINO CAPACIDADE."""
    trechos: List[Tuple[str, str, int]] = []
    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:
            for num_linha, linha in enumerate(arquivo, start=1):
                conteudo = linha.strip()
                if not conteudo or conteudo.startswith("#"):
                    continue
                partes = conteudo.split()
                if len(partes) != 3:
                    raise ValueError(
                        f"Formato inválido em '{caminho}' (linha {num_linha}): '{conteudo}'."
                    )
                trechos.append((partes[0], partes[1], int(partes[2])))
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"Arquivo não encontrado: '{caminho}'. "
            "Verifique se a pasta 'exemplos/' está presente no diretório atual."
        ) from exc
    return trechos


def montar_rede_safra(
    caminho_rodovias: str = CAMINHO_RODOVIAS,
    caminho_producao: str = CAMINHO_PRODUCAO,
    caminho_terminais: str = CAMINHO_TERMINAIS,
    aplicar_restricao_terminais: bool = True,
    incremento_trecho: Optional[Tuple[str, str, int]] = None,
    incremento_terminal: Optional[Tuple[str, int]] = None,
) -> Tuple[RedeFluxo, Dict[str, int], Dict[str, int], List[Tuple[str, str, int]]]:
    """
    Constrói a rede de fluxo do escoamento da safra:
      1. Cria uma super-fonte conectada a cada silo com capacidade igual à produção diária.
      2. Aplica divisão de vértice (vertex splitting) para cada terminal com restrição:
         substitui v por v_in -> v_out com capacidade igual à do terminal,
         redirecionando arestas de entrada para v_in e arestas de saída a partir de v_out.

    Parâmetros opcionais permitem desativar a restrição dos terminais ou simular
    obras (+incremento em um único trecho ou terminal).
    """
    trechos = _ler_rodovias(caminho_rodovias)
    producao = _ler_pares_inteiros(caminho_producao)
    terminais = _ler_pares_inteiros(caminho_terminais)

    terminais_ativos: Dict[str, int] = dict(terminais) if aplicar_restricao_terminais else {}
    if incremento_terminal is not None and aplicar_restricao_terminais:
        vertice_term, delta = incremento_terminal
        if vertice_term in terminais_ativos:
            terminais_ativos[vertice_term] += delta

    def nome_entrada(v: str) -> str:
        return f"{v}_in" if v in terminais_ativos else v

    def nome_saida(v: str) -> str:
        return f"{v}_out" if v in terminais_ativos else v

    rede = RedeFluxo()

    # 1. Super-fonte -> Silos (múltiplas fontes)
    for silo, qtd in producao.items():
        rede.adicionar_aresta(SUPER_FONTE, nome_entrada(silo), qtd)

    # 2. Arestas internas dos terminais (vertex splitting)
    for terminal, cap in terminais_ativos.items():
        rede.adicionar_aresta(f"{terminal}_in", f"{terminal}_out", cap)

    # 3. Trechos rodoviários e hidroviário
    for origem, destino, cap in trechos:
        cap_efetiva = cap
        if incremento_trecho is not None:
            inc_u, inc_v, delta = incremento_trecho
            if origem == inc_u and destino == inc_v:
                cap_efetiva += delta
        rede.adicionar_aresta(nome_saida(origem), nome_entrada(destino), cap_efetiva)

    return rede, producao, terminais, trechos


def _descrever_aresta_corte(aresta: Aresta) -> str:
    """
    Mapeia arestas da rede transformada de volta para a linguagem do domínio
    (identificando terminais divididos v_in -> v_out e super-fonte).
    """
    u, v = aresta.origem, aresta.destino
    if u.endswith("_in") and v.endswith("_out") and u[:-3] == v[:-4]:
        terminal = u[:-3]
        return f"Terminal {terminal} (transbordo, cap = {aresta.capacidade})"
    if u == SUPER_FONTE:
        silo = v[:-3] if v.endswith("_in") else v
        return f"Produção do silo {silo} (cap = {aresta.capacidade})"

    u_limpo = u[:-4] if u.endswith("_out") else u
    v_limpo = v[:-3] if v.endswith("_in") else v
    return f"Trecho {u_limpo}->{v_limpo} (cap = {aresta.capacidade})"


def main() -> None:
    try:
        rede, producao, terminais, trechos = montar_rede_safra()
    except (FileNotFoundError, ValueError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        sys.exit(1)

    producao_total = sum(producao.values())
    fluxo_base, _ = edmonds_karp(rede, SUPER_FONTE, PORTO_DESTINO)
    _, corte_base = corte_minimo(rede, SUPER_FONTE, fluxo_maximo=fluxo_base)

    # -------------------------------------------------------------------------
    # Questão 1: Escoamento total até o Porto de Rio Grande (RG)
    # -------------------------------------------------------------------------
    print("=== 1. Escoamento Atual até o Porto de Rio Grande (RG) ===")
    print(f"Produção diária total dos silos: {producao_total} cargas/dia")
    print(f"Fluxo máximo que chega a {PORTO_DESTINO}:     {fluxo_base} cargas/dia")
    if fluxo_base == producao_total:
        print("Conclusão: Toda a produção diária é escoada.")
    else:
        print(
            f"Conclusão: NÃO é possível escoar toda a produção "
            f"(déficit de {producao_total - fluxo_base} cargas/dia)."
        )

    # -------------------------------------------------------------------------
    # Questão 2: Gargalos identificados pelo corte mínimo
    # -------------------------------------------------------------------------
    print("\n=== 2. Gargalos da Rede (Corte Mínimo) ===")
    for aresta in corte_base:
        print(f"  - {_descrever_aresta_corte(aresta)}")
    print(f"Capacidade total do corte mínimo: {sum(a.capacidade for a in corte_base)} cargas/dia")

    # -------------------------------------------------------------------------
    # Questão 3: Cenário sem restrição de capacidade no terminal TH
    # -------------------------------------------------------------------------
    rede_sem_term, _, _, _ = montar_rede_safra(aplicar_restricao_terminais=False)
    fluxo_sem_term, _ = edmonds_karp(rede_sem_term, SUPER_FONTE, PORTO_DESTINO)
    _, corte_sem_term = corte_minimo(
        rede_sem_term, SUPER_FONTE, fluxo_maximo=fluxo_sem_term
    )

    print("\n=== 3. Cenário sem Restrição de Capacidade nos Terminais (TH ilimitado) ===")
    print(
        f"Novo fluxo máximo: {fluxo_sem_term} cargas/dia "
        f"(ganho de +{fluxo_sem_term - fluxo_base} cargas/dia)"
    )
    print("Novo corte mínimo:")
    for aresta in corte_sem_term:
        print(f"  - {_descrever_aresta_corte(aresta)}")
    print(
        "Explicação: Sem a limitação em TH, mais cargas chegam a POA pela hidrovia, "
        "porém o trecho de chegada ao porto POA->RG (capacidade 90) satura rapidamente "
        "(antes recebia 85), passando a integrar o novo corte mínimo junto com PE->RG (80)."
    )

    # -------------------------------------------------------------------------
    # Questão 4: Simulação automatizada de obras (+20 cargas/dia)
    # -------------------------------------------------------------------------
    print(f"\n=== 4. Simulação de Obras (+{INCREMENTO_OBRA} cargas/dia em 1 trecho ou terminal) ===")
    resultados: List[Tuple[str, int, int]] = []

    # Testa cada terminal com restrição
    for terminal, cap in terminais.items():
        rede_sim, _, _, _ = montar_rede_safra(
            incremento_terminal=(terminal, INCREMENTO_OBRA)
        )
        novo_fluxo, _ = edmonds_karp(rede_sim, SUPER_FONTE, PORTO_DESTINO)
        corte_minimo(rede_sim, SUPER_FONTE, fluxo_maximo=novo_fluxo)
        resultados.append(
            (f"Terminal {terminal} ({cap} -> {cap + INCREMENTO_OBRA})", novo_fluxo, novo_fluxo - fluxo_base)
        )

    # Testa cada trecho rodoviário/hidroviário (sem duplicar pares já testados)
    trechos_unicos: Dict[Tuple[str, str], int] = {}
    for u, v, cap in trechos:
        trechos_unicos[(u, v)] = trechos_unicos.get((u, v), 0) + cap

    for (u, v), cap in trechos_unicos.items():
        rede_sim, _, _, _ = montar_rede_safra(
            incremento_trecho=(u, v, INCREMENTO_OBRA)
        )
        novo_fluxo, _ = edmonds_karp(rede_sim, SUPER_FONTE, PORTO_DESTINO)
        corte_minimo(rede_sim, SUPER_FONTE, fluxo_maximo=novo_fluxo)
        resultados.append(
            (f"Trecho {u}->{v} ({cap} -> {cap + INCREMENTO_OBRA})", novo_fluxo, novo_fluxo - fluxo_base)
        )

    resultados_ordenados = sorted(resultados, key=lambda item: (-item[2], item[0]))
    print(f"{'Obra Avaliada':<32} {'Novo Fluxo':>12} {'Ganho':>8}")
    print("-" * 54)
    for descricao, novo_fluxo, ganho in resultados_ordenados:
        marcador = " <-- MELHOR" if ganho == resultados_ordenados[0][2] and ganho > 0 else ""
        print(f"{descricao:<32} {novo_fluxo:>12} {f'+{ganho}':>8}{marcador}")

    melhor_ganho = resultados_ordenados[0][2]
    melhores = [desc for desc, _, g in resultados_ordenados if g == melhor_ganho]
    print(
        f"\nMelhor obra: {', '.join(melhores)} "
        f"(aumenta o fluxo de {fluxo_base} para {fluxo_base + melhor_ganho} cargas/dia; "
        f"ganho = +{melhor_ganho})."
    )
    print(
        "Por que obras fora do corte mínimo dão ganho zero? "
        "Pelo teorema fluxo máximo-corte mínimo, o corte mínimo atual (capacidade "
        f"{fluxo_base}) continua sendo um limitante superior válido para qualquer fluxo "
        "se nenhuma de suas arestas for ampliada."
    )
    print(
        f"Por que o ganho da melhor obra (+{melhor_ganho}) é menor que +{INCREMENTO_OBRA}? "
        "Porque, ao ampliar uma aresta do corte mínimo, o fluxo cresce apenas até "
        "saturar um novo conjunto de arestas (um novo corte mínimo a montante ou a "
        f"jusante) antes que os +{INCREMENTO_OBRA} adicionais sejam totalmente aproveitados."
    )


if __name__ == "__main__":
    main()