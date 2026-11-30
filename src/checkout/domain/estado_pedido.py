"""Ciclo de vida do pedido com o padrão State (GoF, comportamental).

Transições permitidas:

    RASCUNHO             -> AGUARDANDO_PAGAMENTO | CANCELADO
    AGUARDANDO_PAGAMENTO -> PAGO | CANCELADO
    PAGO                 -> ESTORNADO
    CANCELADO, ESTORNADO -> (terminais: nenhuma transição)
"""

from __future__ import annotations

from enum import StrEnum
from typing import NoReturn

from checkout.domain.excecoes import ErroTransicaoEstadoInvalida


class StatusPedido(StrEnum):
    """Nome estável de cada estado, usado para exibir e persistir o pedido."""

    RASCUNHO = "RASCUNHO"
    AGUARDANDO_PAGAMENTO = "AGUARDANDO_PAGAMENTO"
    PAGO = "PAGO"
    CANCELADO = "CANCELADO"
    ESTORNADO = "ESTORNADO"


class EstadoPedido:
    """Estado base: por padrão, recusa todas as transições.

    Cada estado concreto sobrescreve só as transições que aceita. Assim a regra
    "de onde para onde o pedido pode ir" fica dentro do próprio estado, e não
    espalhada em ``if status == ...`` pelo código.
    """

    status: StatusPedido
    terminal: bool = False

    def aguardar_pagamento(self) -> EstadoPedido:
        self._recusar("aguardar pagamento")

    def confirmar_pagamento(self) -> EstadoPedido:
        self._recusar("confirmar o pagamento de")

    def cancelar(self) -> EstadoPedido:
        self._recusar("cancelar")

    def estornar(self) -> EstadoPedido:
        self._recusar("estornar")

    def _recusar(self, acao: str) -> NoReturn:
        raise ErroTransicaoEstadoInvalida(
            f"Não é possível {acao} um pedido com status {self.status}."
        )


class EstadoRascunho(EstadoPedido):
    status = StatusPedido.RASCUNHO

    def aguardar_pagamento(self) -> EstadoPedido:
        return EstadoAguardandoPagamento()

    def cancelar(self) -> EstadoPedido:
        return EstadoCancelado()


class EstadoAguardandoPagamento(EstadoPedido):
    status = StatusPedido.AGUARDANDO_PAGAMENTO

    def confirmar_pagamento(self) -> EstadoPedido:
        return EstadoPago()

    def cancelar(self) -> EstadoPedido:
        return EstadoCancelado()


class EstadoPago(EstadoPedido):
    status = StatusPedido.PAGO

    def estornar(self) -> EstadoPedido:
        return EstadoEstornado()


class EstadoCancelado(EstadoPedido):
    status = StatusPedido.CANCELADO
    terminal = True


class EstadoEstornado(EstadoPedido):
    status = StatusPedido.ESTORNADO
    terminal = True


class CicloVidaPedido:
    """Contexto do State: guarda o estado atual e delega a ele cada transição.

    Também registra o histórico de status, para auditoria e para a persistência.
    Se a transição for inválida, o estado e o histórico ficam como estavam.
    """

    def __init__(self, estado_inicial: EstadoPedido | None = None) -> None:
        self._estado = estado_inicial or EstadoRascunho()
        self._historico: list[StatusPedido] = [self._estado.status]

    @property
    def status(self) -> StatusPedido:
        return self._estado.status

    @property
    def finalizado(self) -> bool:
        return self._estado.terminal

    @property
    def historico(self) -> tuple[StatusPedido, ...]:
        return tuple(self._historico)

    def aguardar_pagamento(self) -> None:
        self._mudar_para(self._estado.aguardar_pagamento())

    def confirmar_pagamento(self) -> None:
        self._mudar_para(self._estado.confirmar_pagamento())

    def cancelar(self) -> None:
        self._mudar_para(self._estado.cancelar())

    def estornar(self) -> None:
        self._mudar_para(self._estado.estornar())

    def _mudar_para(self, novo_estado: EstadoPedido) -> None:
        self._estado = novo_estado
        self._historico.append(novo_estado.status)
