"""Cliente simulado de um gateway de pagamento legado com contrato incompatível."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any


class ClientePagamentoLegado:
    """Simula um provedor externo que opera com dicionários e centavos inteiros."""

    def __init__(
        self,
        latencia_segundos: float = 0.0,
        falhas_transitorias_restantes: int = 0,
        recusar_acima_de_centavos: int | None = None,
        aguardar: Callable[[float], None] = time.sleep,
    ) -> None:
        self._latencia_segundos = latencia_segundos
        self._falhas_transitorias_restantes = falhas_transitorias_restantes
        self._recusar_acima_de_centavos = recusar_acima_de_centavos
        self._aguardar = aguardar
        self._sequencia = 0
        self.total_chamadas = 0

    def processar_cobranca(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Processa cobrança no formato legado {ref_pedido, valor_centavos, cod_moeda}."""
        self._preparar_chamada()

        valor_centavos = int(payload["valor_centavos"])
        id_transacao = self._proximo_id("LEG")

        if (
            self._recusar_acima_de_centavos is not None
            and valor_centavos > self._recusar_acima_de_centavos
        ):
            return {
                "cod_retorno": "51",
                "id_tx": id_transacao,
                "detalhe": "LIMITE_EXCEDIDO",
            }

        return {
            "cod_retorno": "00",
            "id_tx": id_transacao,
            "detalhe": "APROVADO",
        }

    def processar_estorno(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Processa estorno no formato legado {id_tx_original, valor_centavos, cod_moeda}."""
        self._preparar_chamada()

        if not str(payload.get("id_tx_original", "")).strip():
            return {
                "cod_retorno": "14",
                "id_tx": "",
                "detalhe": "TRANSACAO_INEXISTENTE",
            }

        return {
            "cod_retorno": "00",
            "id_tx": self._proximo_id("EST"),
            "detalhe": "ESTORNADO",
        }

    def _preparar_chamada(self) -> None:
        self.total_chamadas += 1
        if self._latencia_segundos > 0:
            self._aguardar(self._latencia_segundos)

        if self._falhas_transitorias_restantes > 0:
            self._falhas_transitorias_restantes -= 1
            raise ConnectionError("Falha transitória de comunicação com o provedor legado.")

    def _proximo_id(self, prefixo: str) -> str:
        self._sequencia += 1
        return f"{prefixo}-{self._sequencia:06d}"
