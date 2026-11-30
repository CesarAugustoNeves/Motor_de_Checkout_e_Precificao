from decimal import Decimal

import pytest

from checkout.application.cotar_carrinho import CotarCarrinhoUseCase, SolicitacaoCotacao
from checkout.application.finalizar_checkout import (
    FinalizarCheckoutUseCase,
    SolicitacaoCheckout,
)
from checkout.domain.dinheiro import Dinheiro
from checkout.domain.estado_pedido import StatusPedido
from checkout.domain.excecoes import ErroGatewayPagamento, ErroValorInvalido
from checkout.domain.modelos import ItemCarrinho, ResultadoPagamento
from checkout.infrastructure.persistencia.repositorio_memoria import (
    RepositorioPedidoEmMemoria,
)


class GatewayPagamentoFake:
    def __init__(self, aprovar: bool = True, falhar: bool = False) -> None:
        self._aprovar = aprovar
        self._falhar = falhar
        self.cobrancas: list[tuple[str, Dinheiro]] = []

    def cobrar(self, pedido_id: str, valor: Dinheiro) -> ResultadoPagamento:
        self.cobrancas.append((pedido_id, valor))
        if self._falhar:
            raise ErroGatewayPagamento("Gateway indisponível.")
        if self._aprovar:
            return ResultadoPagamento(aprovado=True, transacao_id=f"TX-{pedido_id}")
        return ResultadoPagamento(aprovado=False, transacao_id="", mensagem="Recusado")

    def estornar(self, transacao_id: str, valor: Dinheiro) -> ResultadoPagamento:
        return ResultadoPagamento(aprovado=True, transacao_id=transacao_id)


def criar_itens_padrao() -> list[ItemCarrinho]:
    return [
        ItemCarrinho("SKU-01", Dinheiro(Decimal("50.00")), 6, Decimal("0.5")),
    ]


def test_cotar_carrinho_aplica_descontos_em_cadeia_e_frete() -> None:
    caso_de_uso = CotarCarrinhoUseCase()
    solicitacao = SolicitacaoCotacao(
        itens=criar_itens_padrao(),
        modalidade_frete="pac",
        distancia_km=Decimal("100"),
        codigo_cupom="PROMO10",
    )

    cotacao = caso_de_uso.executar(solicitacao)

    assert cotacao.subtotal == Dinheiro(Decimal("300.00"))
    assert len(cotacao.descontos) == 2
    assert cotacao.total_descontos == Dinheiro(Decimal("43.50"))
    assert cotacao.frete == Dinheiro(Decimal("20.50"))
    assert cotacao.total == Dinheiro(Decimal("277.00"))


def test_cotar_carrinho_vazio_lanca_erro() -> None:
    caso_de_uso = CotarCarrinhoUseCase()
    solicitacao = SolicitacaoCotacao(itens=[], modalidade_frete="pac")

    with pytest.raises(ErroValorInvalido):
        caso_de_uso.executar(solicitacao)


def test_finalizar_checkout_aprovado_persiste_pedido_pago() -> None:
    repositorio = RepositorioPedidoEmMemoria()
    gateway = GatewayPagamentoFake(aprovar=True)
    caso_de_uso = FinalizarCheckoutUseCase(
        cotar_carrinho=CotarCarrinhoUseCase(),
        gateway_pagamento=gateway,
        repositorio_pedido=repositorio,
    )

    pedido = caso_de_uso.executar(
        SolicitacaoCheckout(
            itens=criar_itens_padrao(),
            modalidade_frete="retirada_loja",
            codigo_cupom="PROMO10",
            pedido_id="PED-100",
        )
    )

    salvo = repositorio.buscar_por_id("PED-100")
    assert salvo is not None
    assert pedido.status == StatusPedido.PAGO
    assert pedido.historico_status == [
        StatusPedido.RASCUNHO,
        StatusPedido.AGUARDANDO_PAGAMENTO,
        StatusPedido.PAGO,
    ]
    assert pedido.transacao_pagamento_id == "TX-PED-100"
    assert salvo == pedido
    assert gateway.cobrancas == [("PED-100", pedido.cotacao.total)]


def test_finalizar_checkout_recusado_cancela_pedido() -> None:
    repositorio = RepositorioPedidoEmMemoria()
    gateway = GatewayPagamentoFake(aprovar=False)
    caso_de_uso = FinalizarCheckoutUseCase(
        cotar_carrinho=CotarCarrinhoUseCase(),
        gateway_pagamento=gateway,
        repositorio_pedido=repositorio,
    )

    pedido = caso_de_uso.executar(
        SolicitacaoCheckout(
            itens=criar_itens_padrao(),
            modalidade_frete="retirada_loja",
            pedido_id="PED-200",
        )
    )

    assert pedido.status == StatusPedido.CANCELADO
    assert pedido.historico_status == [
        StatusPedido.RASCUNHO,
        StatusPedido.AGUARDANDO_PAGAMENTO,
        StatusPedido.CANCELADO,
    ]
    assert pedido.transacao_pagamento_id is None


def test_finalizar_checkout_com_falha_no_gateway_mantem_pedido_aguardando_pagamento() -> None:
    repositorio = RepositorioPedidoEmMemoria()
    gateway = GatewayPagamentoFake(falhar=True)
    caso_de_uso = FinalizarCheckoutUseCase(
        cotar_carrinho=CotarCarrinhoUseCase(),
        gateway_pagamento=gateway,
        repositorio_pedido=repositorio,
    )

    with pytest.raises(ErroGatewayPagamento):
        caso_de_uso.executar(
            SolicitacaoCheckout(
                itens=criar_itens_padrao(),
                modalidade_frete="retirada_loja",
                pedido_id="PED-300",
            )
        )

    salvo = repositorio.buscar_por_id("PED-300")
    assert salvo is not None
    assert salvo.status == StatusPedido.AGUARDANDO_PAGAMENTO
