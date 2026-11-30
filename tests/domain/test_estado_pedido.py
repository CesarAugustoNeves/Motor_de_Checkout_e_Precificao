import pytest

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
from checkout.domain.excecoes import ErroTransicaoEstadoInvalida

TODAS_AS_ACOES = ("aguardar_pagamento", "confirmar_pagamento", "cancelar", "estornar")

TRANSICOES_PERMITIDAS = {
    (EstadoRascunho, "aguardar_pagamento"): StatusPedido.AGUARDANDO_PAGAMENTO,
    (EstadoRascunho, "cancelar"): StatusPedido.CANCELADO,
    (EstadoAguardandoPagamento, "confirmar_pagamento"): StatusPedido.PAGO,
    (EstadoAguardandoPagamento, "cancelar"): StatusPedido.CANCELADO,
    (EstadoPago, "estornar"): StatusPedido.ESTORNADO,
}

TODOS_OS_ESTADOS = (
    EstadoRascunho,
    EstadoAguardandoPagamento,
    EstadoPago,
    EstadoCancelado,
    EstadoEstornado,
)

TRANSICOES_PROIBIDAS = [
    (estado, acao)
    for estado in TODOS_OS_ESTADOS
    for acao in TODAS_AS_ACOES
    if (estado, acao) not in TRANSICOES_PERMITIDAS
]


@pytest.mark.parametrize(("estado", "acao"), list(TRANSICOES_PERMITIDAS))
def test_transicao_permitida_leva_ao_status_esperado(estado: type[EstadoPedido], acao: str) -> None:
    ciclo = CicloVidaPedido(estado())

    getattr(ciclo, acao)()

    assert ciclo.status == TRANSICOES_PERMITIDAS[(estado, acao)]


@pytest.mark.parametrize(("estado", "acao"), TRANSICOES_PROIBIDAS)
def test_transicao_proibida_lanca_erro_e_mantem_status(
    estado: type[EstadoPedido], acao: str
) -> None:
    ciclo = CicloVidaPedido(estado())
    status_antes = ciclo.status

    with pytest.raises(ErroTransicaoEstadoInvalida):
        getattr(ciclo, acao)()

    assert ciclo.status == status_antes
    assert ciclo.historico == (status_antes,)


def test_pedido_novo_comeca_em_rascunho() -> None:
    ciclo = CicloVidaPedido()

    assert ciclo.status == StatusPedido.RASCUNHO
    assert not ciclo.finalizado


def test_fluxo_completo_registra_historico_em_ordem() -> None:
    ciclo = CicloVidaPedido()

    ciclo.aguardar_pagamento()
    ciclo.confirmar_pagamento()
    ciclo.estornar()

    assert ciclo.historico == (
        StatusPedido.RASCUNHO,
        StatusPedido.AGUARDANDO_PAGAMENTO,
        StatusPedido.PAGO,
        StatusPedido.ESTORNADO,
    )
    assert ciclo.finalizado


@pytest.mark.parametrize("estado", [EstadoCancelado, EstadoEstornado])
def test_estados_terminais_estao_finalizados(estado: type[EstadoPedido]) -> None:
    assert CicloVidaPedido(estado()).finalizado


def test_mensagem_de_erro_explica_acao_e_status() -> None:
    ciclo = CicloVidaPedido(EstadoCancelado())

    with pytest.raises(ErroTransicaoEstadoInvalida, match="estornar.*CANCELADO"):
        ciclo.estornar()
