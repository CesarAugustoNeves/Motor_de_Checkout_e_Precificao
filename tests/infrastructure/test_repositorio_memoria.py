from decimal import Decimal

from checkout.domain.dinheiro import Dinheiro
from checkout.domain.modelos import ItemCarrinho, Pedido, ResultadoCotacao
from checkout.domain.portas import RepositorioPedido
from checkout.infrastructure.persistencia.repositorio_memoria import (
    RepositorioPedidoEmMemoria,
)


def criar_pedido(pedido_id: str) -> Pedido:
    item = ItemCarrinho("SKU-01", Dinheiro(Decimal("50.00")), 2, Decimal("1.5"))
    cotacao = ResultadoCotacao(
        subtotal=Dinheiro(Decimal("100.00")),
        descontos=(),
        total_descontos=Dinheiro.zero(),
        frete=Dinheiro(Decimal("15.00")),
        total=Dinheiro(Decimal("115.00")),
    )
    return Pedido(pedido_id=pedido_id, itens=(item,), cotacao=cotacao)


def test_repositorio_em_memoria_cumpre_a_porta_do_dominio() -> None:
    assert isinstance(RepositorioPedidoEmMemoria(), RepositorioPedido)


def test_salvar_e_buscar_devolve_o_mesmo_pedido() -> None:
    repositorio = RepositorioPedidoEmMemoria()
    pedido = criar_pedido("PED-1")

    repositorio.salvar(pedido)

    assert repositorio.buscar_por_id("PED-1") == pedido


def test_buscar_pedido_inexistente_devolve_none() -> None:
    assert RepositorioPedidoEmMemoria().buscar_por_id("NAO-EXISTE") is None


def test_salvar_de_novo_atualiza_o_pedido() -> None:
    repositorio = RepositorioPedidoEmMemoria()
    pedido = criar_pedido("PED-1")
    repositorio.salvar(pedido)

    pedido.status = "AGUARDANDO_PAGAMENTO"
    pedido.historico_status.append("AGUARDANDO_PAGAMENTO")
    repositorio.salvar(pedido)

    salvo = repositorio.buscar_por_id("PED-1")
    assert salvo is not None
    assert salvo.status == "AGUARDANDO_PAGAMENTO"
    assert salvo.historico_status == ["RASCUNHO", "AGUARDANDO_PAGAMENTO"]
    assert len(repositorio.listar_todos()) == 1


def test_alterar_pedido_sem_salvar_nao_muda_o_guardado() -> None:
    repositorio = RepositorioPedidoEmMemoria()
    pedido = criar_pedido("PED-1")
    repositorio.salvar(pedido)

    pedido.status = "CANCELADO"
    buscado = repositorio.buscar_por_id("PED-1")
    assert buscado is not None
    buscado.historico_status.append("CANCELADO")

    salvo = repositorio.buscar_por_id("PED-1")
    assert salvo is not None
    assert salvo.status == "RASCUNHO"
    assert salvo.historico_status == ["RASCUNHO"]


def test_listar_todos_devolve_na_ordem_em_que_foram_salvos() -> None:
    repositorio = RepositorioPedidoEmMemoria()
    for pedido_id in ("PED-1", "PED-2", "PED-3"):
        repositorio.salvar(criar_pedido(pedido_id))

    ids = [pedido.pedido_id for pedido in repositorio.listar_todos()]

    assert ids == ["PED-1", "PED-2", "PED-3"]


def test_repositorio_novo_comeca_vazio() -> None:
    assert RepositorioPedidoEmMemoria().listar_todos() == []
