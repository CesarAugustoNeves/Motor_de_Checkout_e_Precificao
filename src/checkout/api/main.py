from __future__ import annotations

import os
import time
from collections.abc import Awaitable, Callable
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request, Response, status
from fastapi.responses import JSONResponse

from checkout.api.routes import criar_rotas
from checkout.application.cotar_carrinho import CotarCarrinhoUseCase
from checkout.application.finalizar_checkout import FinalizarCheckoutUseCase
from checkout.domain.excecoes import (
    ErroGatewayPagamento,
    ErroMoedaDiferente,
    ErroTransicaoEstadoInvalida,
    ErroValorInvalido,
)
from checkout.domain.frete import ModalidadeFreteDesconhecidaError
from checkout.domain.portas import GatewayPagamento
from checkout.infrastructure.gateways.adaptador_pagamento import AdaptadorPagamentoLegado
from checkout.infrastructure.gateways.cliente_legado import ClientePagamentoLegado
from checkout.infrastructure.observability.logging import (
    configurar_logger_estruturado,
    registrar_requisicao_http,
)
from checkout.infrastructure.persistencia.repositorio_sqlite import RepositorioPedidoSQLite

CAMINHO_BANCO_PADRAO = os.getenv("CHECKOUT_DB_PATH", "checkout.db")


def _registrar_tratadores_de_erro(app: FastAPI) -> None:
    @app.exception_handler(ErroValorInvalido)
    @app.exception_handler(ErroMoedaDiferente)
    @app.exception_handler(ModalidadeFreteDesconhecidaError)
    async def tratar_erro_validacao(_: Request, erro: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"erro": str(erro)},
        )

    @app.exception_handler(ErroTransicaoEstadoInvalida)
    async def tratar_erro_transicao(_: Request, erro: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"erro": str(erro)},
        )

    @app.exception_handler(ErroGatewayPagamento)
    async def tratar_erro_gateway(_: Request, erro: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"erro": str(erro)},
        )


def criar_aplicacao(
    caminho_banco: str | Path = CAMINHO_BANCO_PADRAO,
    gateway: GatewayPagamento | None = None,
) -> FastAPI:
    app = FastAPI(
        title="Motor de Checkout e Precificação",
        version="0.1.0",
    )
    logger = configurar_logger_estruturado()

    @app.middleware("http")
    async def middleware_observabilidade(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        correlation_id = request.headers.get("X-Correlation-ID") or uuid4().hex
        inicio = time.perf_counter()
        response = await call_next(request)
        duracao_ms = (time.perf_counter() - inicio) * 1000
        response.headers["X-Correlation-ID"] = correlation_id
        registrar_requisicao_http(
            logger=logger,
            correlation_id=correlation_id,
            metodo=request.method,
            caminho=request.url.path,
            status_code=response.status_code,
            duracao_ms=duracao_ms,
        )
        return response

    repositorio = RepositorioPedidoSQLite(caminho_banco)
    gateway_ativo = gateway or AdaptadorPagamentoLegado(ClientePagamentoLegado())
    cotar_use_case = CotarCarrinhoUseCase()
    finalizar_use_case = FinalizarCheckoutUseCase(
        cotar_carrinho=cotar_use_case,
        gateway_pagamento=gateway_ativo,
        repositorio_pedido=repositorio,
    )

    _registrar_tratadores_de_erro(app)
    app.include_router(
        criar_rotas(
            cotar_use_case=cotar_use_case,
            finalizar_use_case=finalizar_use_case,
            repositorio=repositorio,
            gateway=gateway_ativo,
        )
    )
    return app


app = criar_aplicacao()
