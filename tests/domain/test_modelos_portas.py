from collections.abc import Sequence
from decimal import Decimal

import pytest

from checkout.domain.dinheiro import Dinheiro
from checkout.domain.excecoes import ErroValorInvalido
from checkout.domain.modelos import (
    CartItem,
    DescontoAplicado,
    ItemCarrinho,
    Pedido,
    ResultadoCotacao,
    ResultadoPagamento,
)
from checkout.domain.portas import (
    EstrategiaFrete,
    GatewayPagamento,
    RegraDesconto,
    RepositorioPedido,
    ShippingStrategy,
)


def test_item_carrinho_calcula_subtotal_e_mantem_compatibilidade_cart_item() -> None:
    item = CartItem("SKU-01", Dinheiro(Decimal("50.00")), 2, Decimal("1.5"))

    assert isinstance(item, ItemCarrinho)
    assert item.subtotal == Dinheiro(Decimal("100.00"))
    assert item.quantity == 2
    assert item.weight_kg == Decimal("1.5")


def test_item_carrinho_rejeita_dados_invalidos() -> None:
    with pytest.raises(ErroValorInvalido):
        ItemCarrinho("   ", Dinheiro(Decimal("10.00")), 1)

    with pytest.raises(ErroValorInvalido):
        ItemCarrinho("SKU-01", Dinheiro(Decimal("10.00")), 0)

    with pytest.raises(ErroValorInvalido):
        ItemCarrinho("SKU-01", Dinheiro(Decimal("10.00")), 1, Decimal("-0.5"))


def test_pedido_valida_identificador_e_itens() -> None:
    item = ItemCarrinho("SKU-01", Dinheiro(Decimal("80.00")), 1, Decimal("0.5"))
    desconto = DescontoAplicado("cupom_10", Dinheiro(Decimal("8.00")))
    cotacao = ResultadoCotacao(
        subtotal=Dinheiro(Decimal("80.00")),
        descontos=(desconto,),
        total_descontos=Dinheiro(Decimal("8.00")),
        frete=Dinheiro(Decimal("12.00")),
        total=Dinheiro(Decimal("84.00")),
    )
    pedido = Pedido(pedido_id="PED-001", itens=(item,), cotacao=cotacao)

    assert pedido.status == "RASCUNHO"
    assert pedido.historico_status == ["RASCUNHO"]

    with pytest.raises(ErroValorInvalido):
        Pedido(pedido_id="", itens=(item,), cotacao=cotacao)

    with pytest.raises(ErroValorInvalido):
        Pedido(pedido_id="PED-002", itens=(), cotacao=cotacao)


def test_portas_suportam_tipagem_estrutural_protocol() -> None:
    class FreteFake:
        def calcular(
            self,
            itens: Sequence[ItemCarrinho],
            subtotal: Dinheiro,
            distancia_km: Decimal,
        ) -> Dinheiro:
            return Dinheiro.zero()

    class DescontoFake:
        def calcular_descontos(
            self,
            itens: Sequence[ItemCarrinho],
            subtotal: Dinheiro,
            cupom: str | None = None,
        ) -> list[DescontoAplicado]:
            return []

    class RepositorioFake:
        def salvar(self, pedido: Pedido) -> None:
            pass

        def buscar_por_id(self, pedido_id: str) -> Pedido | None:
            return None

        def listar_todos(self) -> list[Pedido]:
            return []

    class GatewayFake:
        def cobrar(self, pedido_id: str, valor: Dinheiro) -> ResultadoPagamento:
            return ResultadoPagamento(aprovado=True, transacao_id="TX-1")

        def estornar(self, transacao_id: str, valor: Dinheiro) -> ResultadoPagamento:
            return ResultadoPagamento(aprovado=True, transacao_id=transacao_id)

    assert isinstance(FreteFake(), EstrategiaFrete)
    assert isinstance(FreteFake(), ShippingStrategy)
    assert isinstance(DescontoFake(), RegraDesconto)
    assert isinstance(RepositorioFake(), RepositorioPedido)
    assert isinstance(GatewayFake(), GatewayPagamento)
