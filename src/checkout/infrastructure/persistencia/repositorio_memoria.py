"""Repositório de pedidos em memória (ver ADR-0002).

Implementa a porta ``RepositorioPedido`` guardando os pedidos num dicionário.
Os dados somem quando o processo termina; serve para o início do projeto e
como dublê rápido nos testes dos casos de uso.
"""

from __future__ import annotations

from copy import deepcopy

from checkout.domain.modelos import Pedido


class RepositorioPedidoEmMemoria:
    """Guarda cópias dos pedidos, indexadas pelo ``pedido_id``.

    Salvar e buscar trabalham com cópias para imitar um banco de dados real:
    alterar o objeto depois de salvar não muda o que está guardado até que
    ``salvar`` seja chamado de novo.
    """

    def __init__(self) -> None:
        self._pedidos: dict[str, Pedido] = {}

    def salvar(self, pedido: Pedido) -> None:
        self._pedidos[pedido.pedido_id] = deepcopy(pedido)

    def buscar_por_id(self, pedido_id: str) -> Pedido | None:
        pedido = self._pedidos.get(pedido_id)
        return deepcopy(pedido) if pedido is not None else None

    def listar_todos(self) -> list[Pedido]:
        return [deepcopy(pedido) for pedido in self._pedidos.values()]
