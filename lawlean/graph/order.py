# SPDX-License-Identifier: Apache-2.0
"""Small graph utilities: strongly connected components (iterative Tarjan) and dependency order. No external dependencies.

[한국어]
작은 그래프 유틸: 강연결요소(SCC) + 위상정렬. 외부 의존성 없음.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Hashable, Iterable


def scc(nodes: Iterable[Hashable], edges: dict[Hashable, set]) -> list[list]:
    """Tarjan (반복형). 반환 순서는 '역위상' — 의존 대상이 먼저 나온다."""
    index: dict = {}
    low: dict = {}
    on: set = set()
    stack: list = []
    out: list[list] = []
    counter = 0
    for root in nodes:
        if root in index:
            continue
        work = [(root, iter(edges.get(root, ())))]
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on.add(root)
        while work:
            v, it = work[-1]
            advanced = False
            for w in it:
                if w not in index:
                    index[w] = low[w] = counter
                    counter += 1
                    stack.append(w)
                    on.add(w)
                    work.append((w, iter(edges.get(w, ()))))
                    advanced = True
                    break
                if w in on:
                    low[v] = min(low[v], index[w])
            if advanced:
                continue
            work.pop()
            if work:
                low[work[-1][0]] = min(low[work[-1][0]], low[v])
            if low[v] == index[v]:
                comp = []
                while True:
                    w = stack.pop()
                    on.discard(w)
                    comp.append(w)
                    if w == v:
                        break
                out.append(comp)
    return out


def dependency_order(nodes: list, deps: dict) -> list[list]:
    """deps[x] = x 가 의존하는(참조하는) 노드들.
    반환: 형식화 순서대로의 묶음 리스트. 각 묶음은 서로 순환 참조하므로 함께 다뤄야 한다."""
    return scc(nodes, deps)  # Tarjan 출력 순서 = 의존 대상 먼저


def invert(edges: dict) -> dict:
    inv: dict = defaultdict(set)
    for a, bs in edges.items():
        for b in bs:
            inv[b].add(a)
    return inv
