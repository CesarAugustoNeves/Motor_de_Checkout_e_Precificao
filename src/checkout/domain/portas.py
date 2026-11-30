from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal
from typing import Protocol, runtime_checkable

from checkout.domain.dinheiro import Dinheiro
from checkout.domain.modelos import (
    DescontoAplicado,
    ItemCarrinho,
    Pedido,
    ResultadoPagamento,
)


@runtime_checkable
class EstrategiaFrete(Protocol):
    def calcular(
        self,
        itens: Sequence[ItemCarrinho],
        subtotal: Dinheiro,
        distancia_km: Decimal,
    ) -> Dinheiro: ...


ShippingStrategy = EstrategiaFrete


@runtime_checkable
class RegraDesconto(Protocol):
    def calcular_descontos(
        self,
        itens: Sequence[ItemCarrinho],
        subtotal: Dinheiro,
        cupom: str | None = None,
    ) -> list[DescontoAplicado]: ...


@runtime_checkable
class RepositorioPedido(Protocol):
    def salvar(self, pedido: Pedido) -> None: ...

    def buscar_por_id(self, pedido_id: str) -> Pedido | None: ...

    def listar_todos(self) -> list[Pedido]: ...


@runtime_checkable
class GatewayPagamento(Protocol):
    def cobrar(self, pedido_id: str, valor: Dinheiro) -> ResultadoPagamento: ...

    def estornar(self, transacao_id: str, valor: Dinheiro) -> ResultadoPagamento: ...
