from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path

import pytest

from checkout.domain.dinheiro import Dinheiro
from checkout.domain.modelos import DescontoAplicado, ItemCarrinho, Pedido, ResultadoCotacao
from checkout.domain.portas import RepositorioPedido
from checkout.infrastructure.persistencia.repositorio_sqlite import RepositorioPedidoSQLite


def criar_pedido(pedido_id: str) -> Pedido:
    itens = (
        ItemCarrinho("SKU-01", Dinheiro(Decimal("33.33")), 3, Decimal("1.25")),
        ItemCarrinho("SKU-02", Dinheiro(Decimal("10.00")), 1),
    )
    cotacao = ResultadoCotacao(
        subtotal=Dinheiro(Decimal("109.99")),
        descontos=(DescontoAplicado("PROMO10", Dinheiro(Decimal("11.00"))),),
        total_descontos=Dinheiro(Decimal("11.00")),
        frete=Dinheiro(Decimal("19.25")),
        total=Dinheiro(Decimal("118.24")),
    )
    return Pedido(pedido_id=pedido_id, itens=itens, cotacao=cotacao)


@pytest.fixture
def caminho_banco(tmp_path: Path) -> Path:
    return tmp_path / "pedidos.db"


@pytest.fixture
def repositorio(caminho_banco: Path) -> Iterator[RepositorioPedidoSQLite]:
    repositorio = RepositorioPedidoSQLite(caminho_banco)
    yield repositorio
    repositorio.fechar()


def test_repositorio_sqlite_cumpre_a_porta_do_dominio(
    repositorio: RepositorioPedidoSQLite,
) -> None:
    assert isinstance(repositorio, RepositorioPedido)


def test_salvar_e_buscar_preserva_todos_os_dados_do_pedido(
    repositorio: RepositorioPedidoSQLite,
) -> None:
    pedido = criar_pedido("PED-1")

    repositorio.salvar(pedido)

    assert repositorio.buscar_por_id("PED-1") == pedido


def test_valores_monetarios_voltam_exatos_do_banco(repositorio: RepositorioPedidoSQLite) -> None:
    repositorio.salvar(criar_pedido("PED-1"))

    salvo = repositorio.buscar_por_id("PED-1")

    assert salvo is not None
    assert salvo.itens[0].preco_unitario.valor == Decimal("33.33")
    assert salvo.itens[0].peso_kg == Decimal("1.25")
    assert salvo.cotacao.total.valor == Decimal("118.24")


def test_pedidos_continuam_salvos_depois_de_reabrir_o_banco(caminho_banco: Path) -> None:
    pedido = criar_pedido("PED-1")
    primeiro = RepositorioPedidoSQLite(caminho_banco)
    primeiro.salvar(pedido)
    primeiro.fechar()

    reaberto = RepositorioPedidoSQLite(caminho_banco)

    assert reaberto.buscar_por_id("PED-1") == pedido
    assert len(reaberto.listar_todos()) == 1
    reaberto.fechar()


def test_salvar_de_novo_atualiza_status_e_historico(repositorio: RepositorioPedidoSQLite) -> None:
    pedido = criar_pedido("PED-1")
    repositorio.salvar(pedido)

    pedido.status = "AGUARDANDO_PAGAMENTO"
    pedido.historico_status.append("AGUARDANDO_PAGAMENTO")
    pedido.transacao_pagamento_id = "TX-123"
    repositorio.salvar(pedido)

    salvo = repositorio.buscar_por_id("PED-1")
    assert salvo is not None
    assert salvo.status == "AGUARDANDO_PAGAMENTO"
    assert salvo.historico_status == ["RASCUNHO", "AGUARDANDO_PAGAMENTO"]
    assert salvo.transacao_pagamento_id == "TX-123"
    assert len(repositorio.listar_todos()) == 1


def test_buscar_pedido_inexistente_devolve_none(repositorio: RepositorioPedidoSQLite) -> None:
    assert repositorio.buscar_por_id("NAO-EXISTE") is None


def test_listar_todos_devolve_na_ordem_em_que_foram_salvos(
    repositorio: RepositorioPedidoSQLite,
) -> None:
    for pedido_id in ("PED-1", "PED-2", "PED-3"):
        repositorio.salvar(criar_pedido(pedido_id))

    ids = [pedido.pedido_id for pedido in repositorio.listar_todos()]

    assert ids == ["PED-1", "PED-2", "PED-3"]


def test_verificar_conexao_confirma_que_o_banco_responde(
    repositorio: RepositorioPedidoSQLite,
) -> None:
    assert repositorio.verificar_conexao()
