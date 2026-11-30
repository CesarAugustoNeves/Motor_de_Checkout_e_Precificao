from __future__ import annotations

import time
from decimal import Decimal

import pytest

from checkout.domain.dinheiro import Dinheiro
from checkout.domain.excecoes import ErroGatewayPagamento
from checkout.domain.portas import GatewayPagamento
from checkout.infrastructure.gateways.adaptador_pagamento import AdaptadorPagamentoLegado
from checkout.infrastructure.gateways.cliente_legado import ClientePagamentoLegado
from checkout.infrastructure.gateways.resiliencia import (
    CircuitBreaker,
    ConfiguracaoCircuitBreaker,
    ConfiguracaoRetry,
    EstadoCircuito,
    ExecutorResiliente,
)


class RelogioFalso:
    """Relógio controlável para testar expiração do Circuit Breaker sem sleep real."""

    def __init__(self, tempo_inicial: float = 0.0) -> None:
        self._agora = tempo_inicial

    def __call__(self) -> float:
        return self._agora

    def avancar(self, segundos: float) -> None:
        self._agora += segundos


def test_adaptador_implementa_porta_gateway_pagamento() -> None:
    adaptador = AdaptadorPagamentoLegado(cliente=ClientePagamentoLegado())
    assert isinstance(adaptador, GatewayPagamento)


def test_cobranca_aprovada_adapta_dinheiro_e_resposta() -> None:
    cliente = ClientePagamentoLegado()
    adaptador = AdaptadorPagamentoLegado(cliente=cliente)

    resultado = adaptador.cobrar("PED-001", Dinheiro(Decimal("199.90")))

    assert resultado.aprovado is True
    assert resultado.transacao_id == "LEG-000001"
    assert resultado.mensagem == "APROVADO"
    assert cliente.total_chamadas == 1


def test_cobranca_recusada_nao_aciona_retry_nem_abre_circuito() -> None:
    atrasos: list[float] = []
    cliente = ClientePagamentoLegado(recusar_acima_de_centavos=10000)
    executor = ExecutorResiliente(
        config_retry=ConfiguracaoRetry(max_tentativas=3, atraso_base_segundos=0.1),
        aguardar=atrasos.append,
    )
    adaptador = AdaptadorPagamentoLegado(cliente=cliente, executor_resiliente=executor)

    resultado = adaptador.cobrar("PED-002", Dinheiro(Decimal("150.00")))

    assert resultado.aprovado is False
    assert resultado.mensagem == "LIMITE_EXCEDIDO"
    assert cliente.total_chamadas == 1
    assert atrasos == []
    assert executor.circuit_breaker.estado is EstadoCircuito.FECHADO


def test_estorno_aprovado_adapta_contrato_legado() -> None:
    adaptador = AdaptadorPagamentoLegado(cliente=ClientePagamentoLegado())

    resultado = adaptador.estornar("LEG-000001", Dinheiro(Decimal("50.00")))

    assert resultado.aprovado is True
    assert resultado.transacao_id == "EST-000001"
    assert resultado.mensagem == "ESTORNADO"


def test_retry_com_backoff_exponencial_recupera_de_falhas_transitorias() -> None:
    atrasos: list[float] = []
    cliente = ClientePagamentoLegado(falhas_transitorias_restantes=2)
    executor = ExecutorResiliente(
        config_retry=ConfiguracaoRetry(
            max_tentativas=3,
            atraso_base_segundos=0.1,
            fator_backoff=2.0,
        ),
        aguardar=atrasos.append,
    )
    adaptador = AdaptadorPagamentoLegado(cliente=cliente, executor_resiliente=executor)

    resultado = adaptador.cobrar("PED-003", Dinheiro(Decimal("89.90")))

    assert resultado.aprovado is True
    assert cliente.total_chamadas == 3
    assert atrasos == pytest.approx([0.1, 0.2])
    assert executor.circuit_breaker.estado is EstadoCircuito.FECHADO
    assert executor.circuit_breaker.falhas_consecutivas == 0


def test_timeout_converte_em_erro_gateway_pagamento() -> None:
    cliente = ClientePagamentoLegado(latencia_segundos=0.25, aguardar=time.sleep)
    executor = ExecutorResiliente(
        timeout_segundos=0.05,
        config_retry=ConfiguracaoRetry(max_tentativas=1, atraso_base_segundos=0.0),
    )
    adaptador = AdaptadorPagamentoLegado(cliente=cliente, executor_resiliente=executor)

    with pytest.raises(ErroGatewayPagamento, match="timeout"):
        adaptador.cobrar("PED-004", Dinheiro(Decimal("25.00")))


def test_circuit_breaker_abre_apos_falhas_consecutivas_e_bloqueia_chamadas() -> None:
    relogio = RelogioFalso()
    cliente = ClientePagamentoLegado(falhas_transitorias_restantes=10)
    circuit_breaker = CircuitBreaker(
        config=ConfiguracaoCircuitBreaker(limite_falhas=2, tempo_recuperacao_segundos=30.0),
        relogio=relogio,
    )
    executor = ExecutorResiliente(
        config_retry=ConfiguracaoRetry(max_tentativas=2, atraso_base_segundos=0.0),
        circuit_breaker=circuit_breaker,
        aguardar=lambda _: None,
    )
    adaptador = AdaptadorPagamentoLegado(cliente=cliente, executor_resiliente=executor)

    with pytest.raises(ErroGatewayPagamento):
        adaptador.cobrar("PED-005", Dinheiro(Decimal("40.00")))
    assert circuit_breaker.estado is EstadoCircuito.FECHADO

    with pytest.raises(ErroGatewayPagamento):
        adaptador.cobrar("PED-006", Dinheiro(Decimal("40.00")))
    assert circuit_breaker.estado is EstadoCircuito.ABERTO

    chamadas_antes_do_bloqueio = cliente.total_chamadas
    with pytest.raises(ErroGatewayPagamento, match="circuito aberto"):
        adaptador.cobrar("PED-007", Dinheiro(Decimal("40.00")))

    assert cliente.total_chamadas == chamadas_antes_do_bloqueio


def test_circuit_breaker_recupera_de_aberto_para_meio_aberto_e_fechado() -> None:
    relogio = RelogioFalso()
    cliente = ClientePagamentoLegado(falhas_transitorias_restantes=1)
    circuit_breaker = CircuitBreaker(
        config=ConfiguracaoCircuitBreaker(limite_falhas=1, tempo_recuperacao_segundos=10.0),
        relogio=relogio,
    )
    executor = ExecutorResiliente(
        config_retry=ConfiguracaoRetry(max_tentativas=1, atraso_base_segundos=0.0),
        circuit_breaker=circuit_breaker,
    )
    adaptador = AdaptadorPagamentoLegado(cliente=cliente, executor_resiliente=executor)

    with pytest.raises(ErroGatewayPagamento):
        adaptador.cobrar("PED-008", Dinheiro(Decimal("75.00")))
    assert circuit_breaker.estado is EstadoCircuito.ABERTO

    relogio.avancar(10.0)
    assert circuit_breaker.estado is EstadoCircuito.MEIO_ABERTO

    resultado = adaptador.cobrar("PED-009", Dinheiro(Decimal("75.00")))
    assert resultado.aprovado is True
    assert circuit_breaker.estado is EstadoCircuito.FECHADO


def test_resposta_malformada_do_legado_gera_erro_de_dominio() -> None:
    class ClienteQuebrado(ClientePagamentoLegado):
        def processar_cobranca(self, payload: dict[str, object]) -> dict[str, object]:
            return {"inesperado": True}

    adaptador = AdaptadorPagamentoLegado(cliente=ClienteQuebrado())

    with pytest.raises(ErroGatewayPagamento, match="malformada"):
        adaptador.cobrar("PED-010", Dinheiro(Decimal("10.00")))
