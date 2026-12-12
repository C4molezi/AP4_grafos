"""
Problema 4 - Alocação de Alunos a Vagas de Estágio via Fluxo Máximo.

Modela o emparelhamento bipartido máximo como uma rede de fluxo:
  SUPER_FONTE --(1)--> ALUNO --(1)--> EMPRESA --(vagas)--> SUPER_SUMIDOURO

Uso:
    python estagios.py
"""

from __future__ import annotations

import sys
from typing import Dict, List, Optional, Tuple

from fluxo import RedeFluxo, corte_minimo, edmonds_karp

SUPER_FONTE = "SUPER_FONTE"
SUPER_SUMIDOURO = "SUPER_SUMIDOURO"
PREFIXO_ALUNO = "ALU::"
PREFIXO_EMPRESA = "EMP::"

CAMINHO_VAGAS = "exemplos/vagas.txt"
CAMINHO_INTERESSES = "exemplos/interesses.txt"


def _ler_vagas(caminho: str) -> Dict[str, int]:
    """Lê o arquivo de vagas no formato EMPRESA VAGAS."""
    vagas: Dict[str, int] = {}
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
                empresa, qtd_str = partes
                vagas[empresa] = vagas.get(empresa, 0) + int(qtd_str)
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"Arquivo não encontrado: '{caminho}'. "
            "Verifique se a pasta 'exemplos/' está presente no diretório atual."
        ) from exc
    return vagas


def _ler_interesses(caminho: str) -> List[Tuple[str, str]]:
    """Lê o arquivo de interesses no formato ALUNO EMPRESA."""
    pares: List[Tuple[str, str]] = []
    vistos = set()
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
                par = (partes[0], partes[1])
                if par not in vistos:
                    vistos.add(par)
                    pares.append(par)
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"Arquivo não encontrado: '{caminho}'. "
            "Verifique se a pasta 'exemplos/' está presente no diretório atual."
        ) from exc
    return pares


def alocar_estagios(
    caminho_vagas: str = CAMINHO_VAGAS,
    caminho_interesses: str = CAMINHO_INTERESSES,
    empresa_vaga_extra: Optional[str] = None,
    exibir: bool = True,
) -> Tuple[int, List[Tuple[str, str]], List[str], Dict[str, int]]:
    """
    Modela e resolve a alocação ótima de estágios como um problema de fluxo máximo.

    Retorna:
        (total_alocados, alocacoes, nao_alocados, vagas)
    """
    vagas = _ler_vagas(caminho_vagas)
    interesses = _ler_interesses(caminho_interesses)

    alunos = sorted({aluno for aluno, _ in interesses})

    rede = RedeFluxo()

    # Super-fonte -> cada aluno (capacidade 1: cada aluno ocupa no máximo 1 vaga)
    for aluno in alunos:
        rede.adicionar_aresta(SUPER_FONTE, f"{PREFIXO_ALUNO}{aluno}", 1)

    # Cada aluno -> empresas de seu interesse (capacidade 1)
    for aluno, empresa in interesses:
        if empresa in vagas:
            rede.adicionar_aresta(
                f"{PREFIXO_ALUNO}{aluno}", f"{PREFIXO_EMPRESA}{empresa}", 1
            )

    # Cada empresa -> super-sumidouro (capacidade = número de vagas ofertadas)
    for empresa, qtd in vagas.items():
        cap = qtd + (1 if empresa == empresa_vaga_extra else 0)
        rede.adicionar_aresta(f"{PREFIXO_EMPRESA}{empresa}", SUPER_SUMIDOURO, cap)

    total_alocados, _ = edmonds_karp(rede, SUPER_FONTE, SUPER_SUMIDOURO)
    corte_minimo(rede, SUPER_FONTE, fluxo_maximo=total_alocados)

    alocacoes: List[Tuple[str, str]] = []
    alocados_set = set()
    for aresta in rede.arestas_originais():
        if (
            aresta.origem.startswith(PREFIXO_ALUNO)
            and aresta.destino.startswith(PREFIXO_EMPRESA)
            and aresta.fluxo == 1
        ):
            aluno = aresta.origem[len(PREFIXO_ALUNO) :]
            empresa = aresta.destino[len(PREFIXO_EMPRESA) :]
            alocacoes.append((aluno, empresa))
            alocados_set.add(aluno)

    alocacoes.sort()
    nao_alocados = [a for a in alunos if a not in alocados_set]

    if exibir:
        print("=== Alocação Ótima de Estágios ===")
        for aluno, empresa in alocacoes:
            print(f"{aluno} -> {empresa}")
        print(
            f"\nTotal de alunos alocados: {total_alocados} de {len(alunos)} alunos "
            f"({sum(vagas.values())} vagas ofertadas)."
        )
        if nao_alocados:
            print(f"Alunos não alocados: {', '.join(nao_alocados)}")

    return total_alocados, alocacoes, nao_alocados, vagas


def main() -> None:
    try:
        total_atual, _, _, vagas = alocar_estagios(exibir=True)
    except (FileNotFoundError, ValueError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        sys.exit(1)

    print("\n=== Simulação: Negociação de +1 Vaga Adicional por Empresa ===")
    empresas_com_ganho: List[str] = []

    print(f"{'Empresa':<18} {'Vagas (Antes -> Depois)':>24} {'Alocados':>10} {'Ganho':>8}")
    print("-" * 64)
    for empresa, qtd in vagas.items():
        novo_total, _, _, _ = alocar_estagios(
            empresa_vaga_extra=empresa, exibir=False
        )
        ganho = novo_total - total_atual
        if ganho > 0:
            empresas_com_ganho.append(empresa)
        vagas_str = f"{qtd} -> {qtd + 1}"
        print(f"{empresa:<18} {vagas_str:>24} {novo_total:>10} {f'+{ganho}':>8}")

    if empresas_com_ganho:
        print(
            "\nEmpresas cuja vaga adicional aumenta o total de alunos alocados: "
            + ", ".join(empresas_com_ganho)
        )
    else:
        print("\nNenhuma vaga adicional isolada aumenta o número de alunos alocados.")


if __name__ == "__main__":
    main()