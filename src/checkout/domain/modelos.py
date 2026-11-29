from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal

from checkout.domain.dinheiro import Dinheiro
from checkout.domain.excecoes import ErroValorInvalido


@dataclass(frozen=True, slots=True)
class ItemCarrinho:
    sku: str
    preco_unitario: Dinheiro
    quantidade: int
    peso_kg: Decimal = Decimal("0")

    def __post_init__(self) -> None:
        if not self.sku or not self.sku.strip():
            raise ErroValorInvalido("SKU do item não pode ser vazio.")
        if isinstance(self.quantidade, bool) or self.quantidade <= 0:
            raise ErroValorInvalido("Quantidade do item deve ser um inteiro positivo.")
        if isinstance(self.peso_kg, bool | float):
            raise ErroValorInvalido("Use Decimal ou int para informar o peso em kg.")
        peso_decimal = Decimal(self.peso_kg)
        if peso_decimal < Decimal("0"):
            raise ErroValorInvalido("Peso do item não pode ser negativo.")

        object.__setattr__(self, "sku", self.sku.strip())
        object.__setattr__(self, "peso_kg", peso_decimal)

    @property
    def subtotal(self) -> Dinheiro:
        return self.preco_unitario.multiplicar(self.quantidade)

    @property
    def quantity(self) -> int:
        return self.quantidade

    @property
    def weight_kg(self) -> Decimal:
        return self.peso_kg


CartItem = ItemCarrinho


@dataclass(frozen=True, slots=True)
class DescontoAplicado:
    regra: str
    valor: Dinheiro

    def __post_init__(self) -> None:
        if not self.regra or not self.regra.strip():
            raise ErroValorInvalido("Nome da regra de desconto não pode ser vazio.")
        object.__setattr__(self, "regra", self.regra.strip())


@dataclass(frozen=True, slots=True)
class ResultadoCotacao:
    subtotal: Dinheiro
    descontos: tuple[DescontoAplicado, ...]
    total_descontos: Dinheiro
    frete: Dinheiro
    total: Dinheiro


@dataclass(frozen=True, slots=True)
class ResultadoPagamento:
    aprovado: bool
    transacao_id: str
    mensagem: str = ""


@dataclass
class Pedido:
    pedido_id: str
    itens: tuple[ItemCarrinho, ...]
    cotacao: ResultadoCotacao
    status: str = "RASCUNHO"
    historico_status: list[str] = field(default_factory=lambda: ["RASCUNHO"])
    transacao_pagamento_id: str | None = None
    criado_em: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if not self.pedido_id or not self.pedido_id.strip():
            raise ErroValorInvalido("Identificador do pedido não pode ser vazio.")
        if not self.itens:
            raise ErroValorInvalido("Pedido deve conter pelo menos um item.")
        self.pedido_id = self.pedido_id.strip()
