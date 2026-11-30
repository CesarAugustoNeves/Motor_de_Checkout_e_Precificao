from __future__ import annotations

import json
import logging
from datetime import UTC, datetime


def configurar_logger_estruturado(nome: str = "checkout.api") -> logging.Logger:
    logger = logging.getLogger(nome)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


def registrar_requisicao_http(
    logger: logging.Logger,
    correlation_id: str,
    metodo: str,
    caminho: str,
    status_code: int,
    duracao_ms: float,
) -> None:
    evento = {
        "timestamp": datetime.now(UTC).isoformat(),
        "nivel": "INFO",
        "evento": "requisicao_http",
        "correlation_id": correlation_id,
        "metodo": metodo,
        "caminho": caminho,
        "status_code": status_code,
        "duracao_ms": round(duracao_ms, 2),
    }
    logger.info(json.dumps(evento, ensure_ascii=False))
