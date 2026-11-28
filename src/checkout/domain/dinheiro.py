"""Value Object imutável para representação precisa de valores monetários."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation

from checkout.domain.excecoes import ErroMoedaDiferente, ErroValorInvalido

UM_CENTAVO = Decimal("0.01")


@dataclass(frozen=True, slots=True)
class Dinheiro:
    """Representa um valor monetário exato usando Decimal (ver ADR-0005).

    Evita erros de precisão binária inerentes a float e garante arredondamento
    bancário (ROUND_HALF_EVEN) com duas casas decimais.
    """

    valor: Decimal
    moeda: str = "BRL"

    def __post_init__(self) -> None:
        if isinstance(self.valor, bool | float):
            raise ErroValorInvalido(
                "Use Decimal, int ou str para construir Dinheiro; float não é permitido."
            )
        try:
            valor_normalizado = Decimal(self.valor).quantize(
                UM_CENTAVO,
                rounding=ROUND_HALF_EVEN,
            )
        except (InvalidOperation, TypeError, ValueError) as erro:
            raise ErroValorInvalido(f"Valor monetário inválido: {self.valor!r}") from erro

        if valor_normalizado < Decimal("0.00"):
            raise ErroValorInvalido(f"Valor monetário não pode ser negativo: {valor_normalizado}")

        codigo_moeda = self.moeda.strip().upper()
        if len(codigo_moeda) != 3 or not codigo_moeda.isalpha():
            raise ErroValorInvalido(f"Código de moeda inválido: {self.moeda!r}")

        object.__setattr__(self, "valor", valor_normalizado)
        object.__setattr__(self, "moeda", codigo_moeda)

    @classmethod
    def zero(cls, moeda: str = "BRL") -> Dinheiro:
        """Retorna um valor monetário zerado na moeda informada."""
        return cls(Decimal("0.00"), moeda)

    @classmethod
    def de_centavos(cls, centavos: int, moeda: str = "BRL") -> Dinheiro:
        """Constrói Dinheiro a partir de um inteiro em centavos."""
        if isinstance(centavos, bool) or not isinstance(centavos, int):
            raise ErroValorInvalido("Centavos devem ser informados como inteiro.")
        return cls(Decimal(centavos) / Decimal(100), moeda)

    def para_centavos(self) -> int:
        """Converte o valor monetário para inteiro em centavos."""
        return int((self.valor * 100).to_integral_value(rounding=ROUND_HALF_EVEN))

    def _garantir_mesma_moeda(self, outro: Dinheiro) -> None:
        if self.moeda != outro.moeda:
            raise ErroMoedaDiferente(
                f"Não é possível operar moedas diferentes: {self.moeda} e {outro.moeda}."
            )

    def __add__(self, outro: Dinheiro) -> Dinheiro:
        self._garantir_mesma_moeda(outro)
        return Dinheiro(self.valor + outro.valor, self.moeda)

    def __sub__(self, outro: Dinheiro) -> Dinheiro:
        self._garantir_mesma_moeda(outro)
        resultado = self.valor - outro.valor
        if resultado < Decimal("0.00"):
            raise ErroValorInvalido("Subtração resultaria em valor monetário negativo.")
        return Dinheiro(resultado, self.moeda)

    def multiplicar(self, fator: int | Decimal) -> Dinheiro:
        """Multiplica o valor por uma quantidade inteira ou fator Decimal."""
        if isinstance(fator, bool | float):
            raise ErroValorInvalido("Use int ou Decimal para multiplicar valores monetários.")
        fator_decimal = Decimal(fator)
        if fator_decimal < Decimal("0"):
            raise ErroValorInvalido("Fator de multiplicação não pode ser negativo.")
        return Dinheiro(self.valor * fator_decimal, self.moeda)

    def percentual(self, porcentagem: int | Decimal) -> Dinheiro:
        """Calcula uma porcentagem (0 a 100) do valor monetário."""
        if isinstance(porcentagem, bool | float):
            raise ErroValorInvalido("Use int ou Decimal para informar o percentual.")
        porcentagem_decimal = Decimal(porcentagem)
        if porcentagem_decimal < Decimal("0") or porcentagem_decimal > Decimal("100"):
            raise ErroValorInvalido("Percentual deve estar entre 0 e 100.")
        return Dinheiro((self.valor * porcentagem_decimal) / Decimal("100"), self.moeda)

    def menor_entre(self, outro: Dinheiro) -> Dinheiro:
        """Retorna o menor entre dois valores monetários da mesma moeda."""
        self._garantir_mesma_moeda(outro)
        return self if self.valor <= outro.valor else outro
