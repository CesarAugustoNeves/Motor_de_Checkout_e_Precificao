from pathlib import Path

from fastapi.testclient import TestClient

from checkout.api.main import criar_aplicacao
from checkout.infrastructure.gateways.adaptador_pagamento import AdaptadorPagamentoLegado
from checkout.infrastructure.gateways.cliente_legado import ClientePagamentoLegado
from checkout.infrastructure.gateways.resiliencia import ConfiguracaoRetry, ExecutorResiliente


def _payload_checkout() -> dict[str, object]:
    return {
        "itens": [
            {
                "sku": "SKU-01",
                "preco_unitario": "50.00",
                "quantidade": 6,
                "peso_kg": "0.5",
            }
        ],
        "modalidade_frete": "pac",
        "distancia_km": "100",
        "codigo_cupom": "PROMO10",
    }


def test_health_check_retorna_ok_e_correlation_id(tmp_path: Path) -> None:
    app = criar_aplicacao(caminho_banco=tmp_path / "checkout.db")
    cliente = TestClient(app)

    resposta = cliente.get("/health", headers={"X-Correlation-ID": "req-123"})

    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok", "banco_sqlite": "ok"}
    assert resposta.headers["X-Correlation-ID"] == "req-123"


def test_cotar_carrinho_via_api(tmp_path: Path) -> None:
    app = criar_aplicacao(caminho_banco=tmp_path / "checkout.db")
    cliente = TestClient(app)

    resposta = cliente.post("/v1/checkout/quote", json=_payload_checkout())

    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados["subtotal"] == "300.00"
    assert dados["total_descontos"] == "43.50"
    assert dados["frete"] == "20.50"
    assert dados["total"] == "277.00"
    assert len(dados["descontos"]) == 2


def test_cotar_com_modalidade_invalida_retorna_400(tmp_path: Path) -> None:
    app = criar_aplicacao(caminho_banco=tmp_path / "checkout.db")
    cliente = TestClient(app)
    payload = _payload_checkout()
    payload["modalidade_frete"] = "drone"

    resposta = cliente.post("/v1/checkout/quote", json=payload)

    assert resposta.status_code == 400
    assert "drone" in resposta.json()["erro"]


def test_criar_consultar_e_estornar_pedido_via_api(tmp_path: Path) -> None:
    app = criar_aplicacao(caminho_banco=tmp_path / "checkout.db")
    cliente = TestClient(app)
    payload = _payload_checkout()
    payload["pedido_id"] = "PED-API-1"

    criacao = cliente.post("/v1/checkout/orders", json=payload)
    assert criacao.status_code == 201
    assert criacao.json()["status"] == "PAGO"

    consulta = cliente.get("/v1/checkout/orders/PED-API-1")
    assert consulta.status_code == 200
    assert consulta.json()["pedido_id"] == "PED-API-1"

    estorno = cliente.post("/v1/checkout/orders/PED-API-1/refund")
    assert estorno.status_code == 200
    assert estorno.json()["status"] == "ESTORNADO"

    cancelamento_invalido = cliente.post("/v1/checkout/orders/PED-API-1/cancel")
    assert cancelamento_invalido.status_code == 409


def test_buscar_pedido_inexistente_retorna_404(tmp_path: Path) -> None:
    app = criar_aplicacao(caminho_banco=tmp_path / "checkout.db")
    cliente = TestClient(app)

    resposta = cliente.get("/v1/checkout/orders/NAO-EXISTE")

    assert resposta.status_code == 404


def test_falha_no_gateway_retorna_503(tmp_path: Path) -> None:
    gateway_com_falha = AdaptadorPagamentoLegado(
        cliente=ClientePagamentoLegado(falhas_transitorias_restantes=5),
        executor_resiliente=ExecutorResiliente(
            config_retry=ConfiguracaoRetry(max_tentativas=2, atraso_base_segundos=0.0),
            aguardar=lambda _: None,
        ),
    )
    app = criar_aplicacao(caminho_banco=tmp_path / "checkout.db", gateway=gateway_com_falha)
    cliente = TestClient(app)

    resposta = cliente.post("/v1/checkout/orders", json=_payload_checkout())

    assert resposta.status_code == 503
    assert "erro" in resposta.json()
