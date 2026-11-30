"""Adaptador que conecta a porta GatewayPagamento ao cliente legado com resiliência."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from checkout.domain.dinheiro import Dinheiro
from checkout.domain.excecoes import ErroGatewayPagamento
from checkout.domain.modelos import ResultadoPagamento
from checkout.infrastructure.gateways.cliente_legado import ClientePagamentoLegado
from checkout.infrastructure.gateways.resiliencia import (
    ErroCircuitoAberto,
    ExecutorResiliente,
)

CODIGO_APROVADO = "00"


class AdaptadorPagamentoLegado:
    """Adapter GoF que traduz Dinheiro e contratos de domínio para ClientePagamentoLegado."""

    def __init__(
        self,
        cliente: ClientePagamentoLegado,
        executor_resiliente: ExecutorResiliente | None = None,
    ) -> None:
        self._cliente = cliente
        self._executor = executor_resiliente or ExecutorResiliente()

    def cobrar(self, pedido_id: str, valor: Dinheiro) -> ResultadoPagamento:
        """Realiza cobrança convertendo Dinheiro em centavos para o payload legado."""
        payload = {
            "ref_pedido": pedido_id,
            "valor_centavos": valor.para_centavos(),
            "cod_moeda": valor.moeda,
        }
        resposta = self._chamar_com_resiliencia(
            lambda: self._cliente.processar_cobranca(payload),
            operacao="cobrança",
        )
        return self._traduzir_resposta(resposta)

    def estornar(self, transacao_id: str, valor: Dinheiro) -> ResultadoPagamento:
        """Realiza estorno convertendo Dinheiro em centavos para o payload legado."""
        payload = {
            "id_tx_original": transacao_id,
            "valor_centavos": valor.para_centavos(),
            "cod_moeda": valor.moeda,
        }
        resposta = self._chamar_com_resiliencia(
            lambda: self._cliente.processar_estorno(payload),
            operacao="estorno",
        )
        return self._traduzir_resposta(resposta)

    def _chamar_com_resiliencia(
        self,
        chamada: Callable[[], dict[str, Any]],
        operacao: str,
    ) -> dict[str, Any]:
        try:
            return self._executor.executar(chamada)
        except ErroCircuitoAberto as erro:
            raise ErroGatewayPagamento(
                f"Gateway indisponível durante {operacao}: circuito aberto."
            ) from erro
        except (TimeoutError, ConnectionError, OSError) as erro:
            raise ErroGatewayPagamento(
                f"Falha de comunicação com gateway durante {operacao}: {erro}"
            ) from erro

    def _traduzir_resposta(self, resposta: dict[str, Any]) -> ResultadoPagamento:
        try:
            codigo = str(resposta["cod_retorno"])
            transacao_id = str(resposta["id_tx"])
            mensagem = str(resposta.get("detalhe", ""))
        except (KeyError, TypeError) as erro:
            raise ErroGatewayPagamento(
                "Resposta malformada recebida do gateway legado."
            ) from erro

        return ResultadoPagamento(
            aprovado=codigo == CODIGO_APROVADO,
            transacao_id=transacao_id,
            mensagem=mensagem,
        )