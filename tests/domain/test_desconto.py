from decimal import Decimal

import pytest

from checkout.domain.desconto import (
    CUPONS_PADRAO,
    ContextoDesconto,
    ManipuladorDesconto,
    ManipuladorDescontoCupom,
    ManipuladorDescontoProgressivo,
    ManipuladorTetoDesconto,
    montar_cadeia_padrao,
    total_desconto,
)
from checkout.domain.dinheiro import Dinheiro
from checkout.domain.excecoes import ErroValorInvalido
from checkout.domain.modelos import DescontoAplicado, ResultadoCotacao


def dinheiro(valor: str) -> Dinheiro:
    return Dinheiro(Decimal(valor))


def contexto(
    subtotal: str = "1000.00", quantidade: int = 1, cupom: str | None = None
) -> ContextoDesconto:
    return ContextoDesconto(dinheiro(subtotal), quantidade, cupom)


def valores(aplicados: tuple[DescontoAplicado, ...]) -> list[Dinheiro]:
    return [desconto.valor for desconto in aplicados]


def test_cupons_padrao_tem_promo10_e_vip20():
    assert set(CUPONS_PADRAO) == {"PROMO10", "VIP20"}


def test_desconto_progressivo_nao_se_aplica_ate_o_limite():
    aplicados = ManipuladorDescontoProgressivo().tratar(contexto(quantidade=5))
    assert aplicados == ()


def test_desconto_progressivo_se_aplica_acima_do_limite():
    aplicados = ManipuladorDescontoProgressivo().tratar(contexto(quantidade=6))
    assert valores(aplicados) == [dinheiro("50.00")]


def test_cupom_aplica_o_seu_percentual():
    aplicados = ManipuladorDescontoCupom().tratar(contexto(cupom="PROMO10"))
    assert valores(aplicados) == [dinheiro("100.00")]
    assert aplicados[0].regra == "Cupom PROMO10"


def test_codigo_do_cupom_ignora_maiusculas_e_espacos():
    aplicados = ManipuladorDescontoCupom().tratar(contexto(cupom=" vip20 "))
    assert valores(aplicados) == [dinheiro("200.00")]


@pytest.mark.parametrize("cupom", [None, "", "INEXISTENTE"])
def test_cupom_ausente_ou_desconhecido_nao_gera_desconto(cupom):
    assert ManipuladorDescontoCupom().tratar(contexto(cupom=cupom)) == ()


@pytest.mark.parametrize("taxa", [Decimal("0"), Decimal("-0.1"), Decimal("1.01")])
def test_taxas_invalidas_sao_rejeitadas(taxa):
    with pytest.raises(ErroValorInvalido):
        ManipuladorDescontoCupom({"RUIM": taxa})
    with pytest.raises(ErroValorInvalido):
        ManipuladorDescontoProgressivo(taxa=taxa)
    with pytest.raises(ErroValorInvalido):
        ManipuladorTetoDesconto(taxa_maxima=taxa)


def test_cadeia_padrao_compoe_descontos_em_ordem_sobre_o_valor_restante():
    cadeia = montar_cadeia_padrao()

    aplicados = cadeia.tratar(contexto(quantidade=6, cupom="VIP20"))

    # 5% de 1000,00 = 50,00; depois 20% dos 950,00 restantes = 190,00
    assert [d.regra for d in aplicados] == [
        "Desconto progressivo por quantidade",
        "Cupom VIP20",
    ]
    assert valores(aplicados) == [dinheiro("50.00"), dinheiro("190.00")]
    assert total_desconto(aplicados) == dinheiro("240.00")


def test_ordem_da_cadeia_muda_o_breakdown():
    cupom_primeiro = ManipuladorDescontoCupom()
    cupom_primeiro.definir_proximo(ManipuladorDescontoProgressivo())

    aplicados = cupom_primeiro.tratar(contexto(quantidade=6, cupom="VIP20"))

    # 20% de 1000,00 = 200,00; depois 5% dos 800,00 restantes = 40,00
    assert valores(aplicados) == [dinheiro("200.00"), dinheiro("40.00")]


def test_teto_corta_descontos_em_ordem_e_sinaliza_o_truncado():
    cadeia = montar_cadeia_padrao(cupons={"MEGA50": Decimal("0.50")})

    aplicados = cadeia.tratar(contexto(quantidade=6, cupom="MEGA50"))

    # 50,00 (progressivo) + 475,00 (cupom) passariam do teto de 300,00
    assert valores(aplicados) == [dinheiro("50.00"), dinheiro("250.00")]
    assert aplicados[1].regra == "Cupom MEGA50 (limitado pelo teto)"
    assert total_desconto(aplicados) == dinheiro("300.00")


def test_teto_descarta_descontos_que_nao_cabem_mais():
    teto = ManipuladorTetoDesconto(taxa_maxima=Decimal("0.05"))
    ja_aplicados = (
        DescontoAplicado("A", dinheiro("50.00")),
        DescontoAplicado("B", dinheiro("10.00")),
    )

    aplicados = teto.tratar(contexto(), ja_aplicados)

    assert aplicados == (DescontoAplicado("A", dinheiro("50.00")),)


def test_cadeia_sem_desconto_aplicavel_devolve_breakdown_vazio():
    assert montar_cadeia_padrao().tratar(contexto(quantidade=1)) == ()
    assert total_desconto(()) == Dinheiro.zero()


@pytest.mark.parametrize("subtotal", ["0.01", "9.99", "100.00", "1234.56"])
@pytest.mark.parametrize("quantidade", [1, 6, 50])
@pytest.mark.parametrize("cupom", [None, "PROMO10", "VIP20"])
def test_desconto_total_nunca_passa_do_teto_nem_do_subtotal(subtotal, quantidade, cupom):
    ctx = contexto(subtotal, quantidade, cupom)

    total = total_desconto(montar_cadeia_padrao().tratar(ctx))

    assert total <= ctx.subtotal * Decimal("0.30")
    assert total <= ctx.subtotal


def test_novo_desconto_entra_com_uma_classe_sem_alterar_a_cadeia():
    """OCP: um elo novo é só uma subclasse encadeada com definir_proximo."""

    class AbatimentoFixo(ManipuladorDesconto):
        def _aplicar(self, contexto, aplicados):
            return (*aplicados, DescontoAplicado("Abatimento fixo", dinheiro("10.00")))

    inicio = ManipuladorDescontoProgressivo()
    inicio.definir_proximo(AbatimentoFixo()).definir_proximo(ManipuladorTetoDesconto())

    aplicados = inicio.tratar(contexto(quantidade=1))

    assert valores(aplicados) == [dinheiro("10.00")]


def test_cadeia_devolve_o_mesmo_tipo_de_desconto_usado_na_cotacao():
    """Refatoração: existe uma única classe DescontoAplicado, a do domínio."""
    aplicados = montar_cadeia_padrao().tratar(contexto(quantidade=6, cupom="VIP20"))

    assert all(type(desconto) is DescontoAplicado for desconto in aplicados)
    cotacao = ResultadoCotacao(
        subtotal=dinheiro("1000.00"),
        descontos=aplicados,
        total_descontos=total_desconto(aplicados),
        frete=Dinheiro.zero(),
        total=dinheiro("760.00"),
    )
    assert cotacao.descontos == aplicados
