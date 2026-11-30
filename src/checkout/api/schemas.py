from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from checkout.domain.dinheiro import Dinheiro
from checkout.domain.modelos import ItemCarrinho, Pedido, ResultadoCotacao


class ItemCarrinhoSchema(BaseModel):
    sku: str = Field(min_length=1)
    preco_unitario: Decimal = Field(ge=Decimal("0"))
    quantidade: int = Field(gt=0)
    peso_kg: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))

    def para_dominio(self) -> ItemCarrinho:
        return ItemCarrinho(
            sku=self.sku,
            preco_unitario=Dinheiro(self.preco_unitario),
            quantidade=self.quantidade,
            peso_kg=self.peso_kg,
        )


class CotacaoRequest(BaseModel):
    itens: list[ItemCarrinhoSchema] = Field(min_length=1)
    modalidade_frete: str = Field(min_length=1)
    distancia_km: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    codigo_cupom: str | None = None


class CriarPedidoRequest(CotacaoRequest):
    pedido_id: str | None = None


class DescontoAplicadoResponse(BaseModel):
    regra: str
    valor: str
    moeda: str


class CotacaoResponse(BaseModel):
    subtotal: str
    descontos: list[DescontoAplicadoResponse]
    total_descontos: str
    frete: str
    total: str
    moeda: str

    @classmethod
    def de_dominio(cls, cotacao: ResultadoCotacao) -> CotacaoResponse:
        return cls(
            subtotal=str(cotacao.subtotal.valor),
            descontos=[
                DescontoAplicadoResponse(
                    regra=desconto.regra,
                    valor=str(desconto.valor.valor),
                    moeda=desconto.valor.moeda,
                )
                for desconto in cotacao.descontos
            ],
            total_descontos=str(cotacao.total_descontos.valor),
            frete=str(cotacao.frete.valor),
            total=str(cotacao.total.valor),
            moeda=cotacao.total.moeda,
        )


class PedidoResponse(BaseModel):
    pedido_id: str
    status: str
    historico_status: list[str]
    transacao_pagamento_id: str | None
    criado_em: datetime
    cotacao: CotacaoResponse

    @classmethod
    def de_dominio(cls, pedido: Pedido) -> PedidoResponse:
        return cls(
            pedido_id=pedido.pedido_id,
            status=pedido.status,
            historico_status=pedido.historico_status,
            transacao_pagamento_id=pedido.transacao_pagamento_id,
            criado_em=pedido.criado_em,
            cotacao=CotacaoResponse.de_dominio(pedido.cotacao),
        )


class HealthResponse(BaseModel):
    status: str
    banco_sqlite: str
