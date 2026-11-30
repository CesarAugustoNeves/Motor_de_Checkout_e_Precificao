from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from uuid import uuid4

from checkout.application.cotar_carrinho import CotarCarrinhoUseCase, SolicitacaoCotacao
from checkout.domain.estado_pedido import CicloVidaPedido
from checkout.domain.modelos import ItemCarrinho, Pedido
from checkout.domain.portas import GatewayPagamento, RepositorioPedido


@dataclass(frozen=True, slots=True)
class SolicitacaoCheckout:
    itens: Sequence[ItemCarrinho]
    modalidade_frete: str
    distancia_km: Decimal = Decimal("0")
    codigo_cupom: str | None = None
    pedido_id: str | None = None


class FinalizarCheckoutUseCase:
    def __init__(
        self,
        cotar_carrinho: CotarCarrinhoUseCase,
        gateway_pagamento: GatewayPagamento,
        repositorio_pedido: RepositorioPedido,
    ) -> None:
        self._cotar_carrinho = cotar_carrinho
        self._gateway_pagamento = gateway_pagamento
        self._repositorio_pedido = repositorio_pedido

    def executar(self, solicitacao: SolicitacaoCheckout) -> Pedido:
        cotacao = self._cotar_carrinho.executar(
            SolicitacaoCotacao(
                itens=solicitacao.itens,
                modalidade_frete=solicitacao.modalidade_frete,
                distancia_km=solicitacao.distancia_km,
                codigo_cupom=solicitacao.codigo_cupom,
            )
        )

        pedido_id = solicitacao.pedido_id or f"PED-{uuid4().hex[:8].upper()}"
        ciclo = CicloVidaPedido()
        ciclo.aguardar_pagamento()

        pedido = Pedido(
            pedido_id=pedido_id,
            itens=tuple(solicitacao.itens),
            cotacao=cotacao,
            status=ciclo.status,
            historico_status=list(ciclo.historico),
        )
        self._repositorio_pedido.salvar(pedido)

        resultado_pagamento = self._gateway_pagamento.cobrar(pedido.pedido_id, cotacao.total)
        if resultado_pagamento.aprovado:
            ciclo.confirmar_pagamento()
            pedido.transacao_pagamento_id = resultado_pagamento.transacao_id
        else:
            ciclo.cancelar()

        pedido.status = ciclo.status
        pedido.historico_status = list(ciclo.historico)
        self._repositorio_pedido.salvar(pedido)
        return pedido
