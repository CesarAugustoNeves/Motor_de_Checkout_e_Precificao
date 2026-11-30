"""Pacote principal do Motor de Checkout e Precificação."""
"""Gateways externos, adaptadores e mecanismos de resiliência."""

from checkout.infrastructure.gateways.adaptador_pagamento import AdaptadorPagamentoLegado
from checkout.infrastructure.gateways.cliente_legado import ClientePagamentoLegado
from checkout.infrastructure.gateways.resiliencia import (
    CircuitBreaker,
    ConfiguracaoCircuitBreaker,
    ConfiguracaoRetry,
    ErroCircuitoAberto,
    EstadoCircuito,
    ExecutorResiliente,
)

__all__ = [
    "AdaptadorPagamentoLegado",
    "CircuitBreaker",
    "ClientePagamentoLegado",
    "ConfiguracaoCircuitBreaker",
    "ConfiguracaoRetry",
    "ErroCircuitoAberto",
    "EstadoCircuito",
    "ExecutorResiliente",
]
