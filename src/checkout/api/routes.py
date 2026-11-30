from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from checkout.api.schemas import (
    CotacaoRequest,
    CotacaoResponse,
    CriarPedidoRequest,
    HealthResponse,
    PedidoResponse,
)
from checkout.application.cotar_carrinho import CotarCarrinhoUseCase, SolicitacaoCotacao
from checkout.application.finalizar_checkout import (
    FinalizarCheckoutUseCase,
    SolicitacaoCheckout,
)
from checkout.domain.estado_pedido import (
    CicloVidaPedido,
    EstadoAguardandoPagamento,
    EstadoCancelado,
    EstadoEstornado,
    EstadoPago,
    EstadoPedido,
    EstadoRascunho,
    StatusPedido,
)
from checkout.domain.modelos import Pedido
from checkout.domain.portas import GatewayPagamento
from checkout.infrastructure.persistencia.repositorio_sqlite import RepositorioPedidoSQLite

MAPA_ESTADOS: dict[str, type[EstadoPedido]] = {
    StatusPedido.RASCUNHO: EstadoRascunho,
    StatusPedido.AGUARDANDO_PAGAMENTO: EstadoAguardandoPagamento,
    StatusPedido.PAGO: EstadoPago,
    StatusPedido.CANCELADO: EstadoCancelado,
    StatusPedido.ESTORNADO: EstadoEstornado,
}


def _reconstruir_ciclo(status_atual: str, historico: list[str]) -> CicloVidaPedido:
    classe_estado = MAPA_ESTADOS[status_atual]
    ciclo = CicloVidaPedido(classe_estado())
    ciclo._historico = [StatusPedido(item) for item in historico]
    return ciclo


def _buscar_pedido_ou_404(repositorio: RepositorioPedidoSQLite, pedido_id: str) -> Pedido:
    pedido = repositorio.buscar_por_id(pedido_id)
    if pedido is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pedido '{pedido_id}' não encontrado.",
        )
    return pedido


def _persistir_transicao(
    pedido: Pedido,
    ciclo: CicloVidaPedido,
    repositorio: RepositorioPedidoSQLite,
) -> PedidoResponse:
    pedido.status = ciclo.status
    pedido.historico_status = list(ciclo.historico)
    repositorio.salvar(pedido)
    return PedidoResponse.de_dominio(pedido)


def criar_rotas(
    cotar_use_case: CotarCarrinhoUseCase,
    finalizar_use_case: FinalizarCheckoutUseCase,
    repositorio: RepositorioPedidoSQLite,
    gateway: GatewayPagamento,
) -> APIRouter:
    router = APIRouter()

    @router.get("/health", response_model=HealthResponse, tags=["Observabilidade"])
    def verificar_saude() -> HealthResponse:
        if not repositorio.verificar_conexao():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Banco SQLite indisponível.",
            )
        return HealthResponse(status="ok", banco_sqlite="ok")

    @router.post("/v1/checkout/quote", response_model=CotacaoResponse, tags=["Checkout"])
    def cotar_carrinho(requisicao: CotacaoRequest) -> CotacaoResponse:
        itens = [item.para_dominio() for item in requisicao.itens]
        cotacao = cotar_use_case.executar(
            SolicitacaoCotacao(
                itens=itens,
                modalidade_frete=requisicao.modalidade_frete,
                distancia_km=requisicao.distancia_km,
                codigo_cupom=requisicao.codigo_cupom,
            )
        )
        return CotacaoResponse.de_dominio(cotacao)

    @router.post(
        "/v1/checkout/orders",
        response_model=PedidoResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["Checkout"],
    )
    def criar_pedido(requisicao: CriarPedidoRequest) -> PedidoResponse:
        itens = [item.para_dominio() for item in requisicao.itens]
        pedido = finalizar_use_case.executar(
            SolicitacaoCheckout(
                itens=itens,
                modalidade_frete=requisicao.modalidade_frete,
                distancia_km=requisicao.distancia_km,
                codigo_cupom=requisicao.codigo_cupom,
                pedido_id=requisicao.pedido_id,
            )
        )
        return PedidoResponse.de_dominio(pedido)

    @router.get("/v1/checkout/orders/{pedido_id}", response_model=PedidoResponse, tags=["Checkout"])
    def buscar_pedido(pedido_id: str) -> PedidoResponse:
        return PedidoResponse.de_dominio(_buscar_pedido_ou_404(repositorio, pedido_id))

    @router.post(
        "/v1/checkout/orders/{pedido_id}/cancel",
        response_model=PedidoResponse,
        tags=["Checkout"],
    )
    def cancelar_pedido(pedido_id: str) -> PedidoResponse:
        pedido = _buscar_pedido_ou_404(repositorio, pedido_id)
        ciclo = _reconstruir_ciclo(pedido.status, pedido.historico_status)
        ciclo.cancelar()
        return _persistir_transicao(pedido, ciclo, repositorio)

    @router.post(
        "/v1/checkout/orders/{pedido_id}/refund",
        response_model=PedidoResponse,
        tags=["Checkout"],
    )
    def estornar_pedido(pedido_id: str) -> PedidoResponse:
        pedido = _buscar_pedido_ou_404(repositorio, pedido_id)
        ciclo = _reconstruir_ciclo(pedido.status, pedido.historico_status)
        ciclo.estornar()
        if pedido.transacao_pagamento_id:
            gateway.estornar(pedido.transacao_pagamento_id, pedido.cotacao.total)
        return _persistir_transicao(pedido, ciclo, repositorio)

    return router
