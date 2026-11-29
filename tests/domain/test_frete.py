from collections.abc import Sequence
from decimal import Decimal

import pytest

from checkout.domain.dinheiro import Dinheiro
from checkout.domain.excecoes import ErroValorInvalido
from checkout.domain.frete import (
    EstrategiaFretePac,
    EstrategiaFreteSedex,
    EstrategiaLimiteFreteGratis,
    EstrategiaRetiradaLoja,
    ModalidadeFreteDesconhecidaError,
    RegistroEstrategiaFrete,
    registro_frete_padrao,
)
from checkout.domain.modelos import CartItem


def dinheiro(valor: str) -> Dinheiro:
    return Dinheiro(Decimal(valor))


def criar_itens() -> list[CartItem]:
    # 2 x 1,0 kg + 1 x 0,5 kg = 2,5 kg; subtotal = 130,00
    return [
        CartItem("A", dinheiro("50.00"), 2, Decimal("1.0")),
        CartItem("B", dinheiro("30.00"), 1, Decimal("0.5")),
    ]


SUBTOTAL = dinheiro("130.00")
DISTANCIA = Decimal("100")


def test_pac_cobra_tarifa_base_mais_peso_mais_distancia():
    # 12,00 + 2,50 * 2,5 kg + 0,01 * 100 km
    custo = EstrategiaFretePac().calcular(criar_itens(), SUBTOTAL, DISTANCIA)
    assert custo == dinheiro("19.25")


def test_sedex_cobra_tarifa_expressa():
    # 25,00 + 4,00 * 2,5 kg + 0,03 * 100 km
    custo = EstrategiaFreteSedex().calcular(criar_itens(), SUBTOTAL, DISTANCIA)
    assert custo == dinheiro("38.00")


def test_sedex_e_mais_caro_que_pac_para_o_mesmo_carrinho():
    pac = EstrategiaFretePac().calcular(criar_itens(), SUBTOTAL, DISTANCIA)
    sedex = EstrategiaFreteSedex().calcular(criar_itens(), SUBTOTAL, DISTANCIA)
    assert sedex > pac


def test_retirada_na_loja_e_sempre_gratis():
    custo = EstrategiaRetiradaLoja().calcular(criar_itens(), SUBTOTAL, DISTANCIA)
    assert custo == Dinheiro.zero()


@pytest.mark.parametrize(
    "subtotal, esperado",
    [
        ("199.99", "19.25"),  # logo abaixo do mínimo: cobra a modalidade base
        ("200.00", "0.00"),  # exatamente no mínimo: já é grátis
        ("350.00", "0.00"),
    ],
)
def test_limite_frete_gratis_na_fronteira(subtotal, esperado):
    estrategia = EstrategiaLimiteFreteGratis(estrategia_padrao=EstrategiaFretePac())
    custo = estrategia.calcular(criar_itens(), dinheiro(subtotal), DISTANCIA)
    assert custo == dinheiro(esperado)


def test_limite_frete_gratis_aceita_minimo_e_estrategia_personalizados():
    estrategia = EstrategiaLimiteFreteGratis(
        estrategia_padrao=EstrategiaFreteSedex(), subtotal_minimo=dinheiro("100.00")
    )
    assert estrategia.calcular(criar_itens(), SUBTOTAL, DISTANCIA) == Dinheiro.zero()
    assert estrategia.calcular(criar_itens(), dinheiro("99.99"), DISTANCIA) == dinheiro("38.00")


@pytest.mark.parametrize("modalidade", sorted(registro_frete_padrao().modalidades))
@pytest.mark.parametrize("distancia", [Decimal("0"), Decimal("10"), Decimal("2500")])
def test_toda_estrategia_registrada_respeita_o_mesmo_contrato(modalidade, distancia):
    """LSP: qualquer estratégia é substituível sem exceções inesperadas."""
    itens = criar_itens()
    estrategia = registro_frete_padrao().obter(modalidade)

    custo = estrategia.calcular(itens, SUBTOTAL, distancia)

    assert isinstance(custo, Dinheiro)
    assert custo >= Dinheiro.zero()
    assert itens == criar_itens()  # não altera o carrinho recebido


@pytest.mark.parametrize("modalidade", sorted(registro_frete_padrao().modalidades))
def test_toda_estrategia_registrada_lida_com_carrinho_vazio(modalidade):
    estrategia = registro_frete_padrao().obter(modalidade)
    custo = estrategia.calcular([], Dinheiro.zero(), Decimal("10"))
    assert custo >= Dinheiro.zero()


@pytest.mark.parametrize("classe_estrategia", [EstrategiaFretePac, EstrategiaFreteSedex])
def test_distancia_negativa_e_rejeitada(classe_estrategia):
    with pytest.raises(ErroValorInvalido):
        classe_estrategia().calcular(criar_itens(), SUBTOTAL, Decimal("-1"))


def test_busca_no_registro_ignora_maiusculas_e_espacos():
    registro = registro_frete_padrao()
    assert isinstance(registro.obter("  SEDEX "), EstrategiaFreteSedex)


def test_registro_rejeita_modalidade_desconhecida_listando_as_disponiveis():
    with pytest.raises(ModalidadeFreteDesconhecidaError, match="drone"):
        registro_frete_padrao().obter("drone")


def test_nova_modalidade_de_frete_e_adicionada_sem_alterar_codigo_existente():
    """OCP: uma classe nova + registrar; nada do motor precisa mudar."""

    class EstrategiaTarifaFixa:
        def calcular(
            self, itens: Sequence[CartItem], subtotal: Dinheiro, distancia_km: Decimal
        ) -> Dinheiro:
            return dinheiro("9.90")

    registro = registro_frete_padrao()
    registro.registrar("fixo", EstrategiaTarifaFixa())

    custo = registro.obter("fixo").calcular(criar_itens(), SUBTOTAL, DISTANCIA)
    assert custo == dinheiro("9.90")
    assert "fixo" in registro.modalidades


def test_registro_pode_ser_construido_a_partir_de_um_mapeamento():
    registro = RegistroEstrategiaFrete({"Retirada": EstrategiaRetiradaLoja()})
    assert registro.modalidades == ("retirada",)
