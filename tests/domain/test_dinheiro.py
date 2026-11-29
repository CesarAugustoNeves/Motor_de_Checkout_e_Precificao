from decimal import Decimal

import pytest

from checkout.domain.dinheiro import Dinheiro
from checkout.domain.excecoes import ErroMoedaDiferente, ErroValorInvalido


def test_dinheiro_normaliza_duas_casas_com_arredondamento_bancario() -> None:
    assert Dinheiro(Decimal("10")).valor == Decimal("10.00")
    assert Dinheiro(Decimal("10.005")).valor == Decimal("10.00")
    assert Dinheiro(Decimal("10.015")).valor == Decimal("10.02")


def test_dinheiro_rejeita_float_negativo_e_moeda_invalida() -> None:
    with pytest.raises(ErroValorInvalido):
        Dinheiro(10.50)  # type: ignore[arg-type]

    with pytest.raises(ErroValorInvalido):
        Dinheiro(Decimal("-0.01"))

    with pytest.raises(ErroValorInvalido):
        Dinheiro(Decimal("10.00"), moeda="BR")


def test_dinheiro_conversao_centavos() -> None:
    valor = Dinheiro.de_centavos(1999)
    assert valor == Dinheiro(Decimal("19.99"))
    assert valor.para_centavos() == 1999


def test_dinheiro_soma_e_subtracao() -> None:
    subtotal = Dinheiro(Decimal("100.00"))
    desconto = Dinheiro(Decimal("15.50"))

    assert subtotal + desconto == Dinheiro(Decimal("115.50"))
    assert subtotal - desconto == Dinheiro(Decimal("84.50"))

    with pytest.raises(ErroValorInvalido):
        _ = desconto - subtotal


def test_dinheiro_rejeita_moedas_diferentes() -> None:
    em_reais = Dinheiro(Decimal("10.00"), "BRL")
    em_dolares = Dinheiro(Decimal("10.00"), "USD")

    with pytest.raises(ErroMoedaDiferente):
        _ = em_reais + em_dolares

    with pytest.raises(ErroMoedaDiferente):
        _ = em_reais - em_dolares


def test_dinheiro_multiplicar_e_percentual() -> None:
    preco_unitario = Dinheiro(Decimal("33.33"))
    assert preco_unitario.multiplicar(3) == Dinheiro(Decimal("99.99"))
    assert Dinheiro(Decimal("200.00")).percentual(Decimal("12.5")) == Dinheiro(Decimal("25.00"))

    with pytest.raises(ErroValorInvalido):
        preco_unitario.percentual(101)


def test_dinheiro_zero_e_menor_entre() -> None:
    assert Dinheiro.zero() == Dinheiro(Decimal("0.00"))
    assert Dinheiro(Decimal("50.00")).menor_entre(Dinheiro(Decimal("30.00"))) == Dinheiro(
        Decimal("30.00")
    )


def test_dinheiro_operadores_multiplicacao_e_comparacao() -> None:
    barato = Dinheiro(Decimal("19.25"))
    caro = Dinheiro(Decimal("38.00"))

    assert barato * Decimal("2") == Dinheiro(Decimal("38.50"))
    assert 2 * barato == Dinheiro(Decimal("38.50"))
    assert caro > barato
    assert caro >= barato
    assert barato < caro
    assert barato <= barato

    with pytest.raises(ErroMoedaDiferente):
        _ = barato < Dinheiro(Decimal("10.00"), "USD")
