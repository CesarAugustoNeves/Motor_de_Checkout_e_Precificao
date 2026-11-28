"""Value Object imutável para representação precisa de valores monetários."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation

from checkout.domain.exceptions import CurrencyMismatchError, InvalidAmountError

CENT = Decimal("0.01")


@dataclass(frozen=True, slots=True)
class Money:
    """Representa um valor monetário exato usando Decimal (ver ADR-0005).

    Evita erros de precisão binária inerentes a float e garante arredondamento
    bancário (ROUND_HALF_EVEN) com duas casas decimais.
    """

    amount: Decimal
    currency: str = "BRL"

    def __post_init__(self) -> None:
        if isinstance(self.amount, bool | float):
            raise InvalidAmountError(
                "Use Decimal, int ou str para construir Money; float não é permitido."
            )
        try:
            normalized = Decimal(self.amount).quantize(CENT, rounding=ROUND_HALF_EVEN)
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise InvalidAmountError(f"Valor monetário inválido: {self.amount!r}") from exc

        if normalized < Decimal("0.00"):
            raise InvalidAmountError(f"Valor monetário não pode ser negativo: {normalized}")

        currency_code = self.currency.strip().upper()
        if len(currency_code) != 3 or not currency_code.isalpha():
            raise InvalidAmountError(f"Código de moeda inválido: {self.currency!r}")

        object.__setattr__(self, "amount", normalized)
        object.__setattr__(self, "currency", currency_code)

    @classmethod
    def zero(cls, currency: str = "BRL") -> Money:
        """Retorna um valor monetário zerado na moeda informada."""
        return cls(Decimal("0.00"), currency)

    @classmethod
    def from_cents(cls, cents: int, currency: str = "BRL") -> Money:
        """Constrói Money a partir de um inteiro em centavos."""
        if isinstance(cents, bool) or not isinstance(cents, int):
            raise InvalidAmountError("Centavos devem ser informados como inteiro.")
        return cls(Decimal(cents) / Decimal(100), currency)

    def to_cents(self) -> int:
        """Converte o valor monetário para inteiro em centavos."""
        return int((self.amount * 100).to_integral_value(rounding=ROUND_HALF_EVEN))

    def _ensure_same_currency(self, other: Money) -> None:
        if self.currency != other.currency:
            raise CurrencyMismatchError(
                f"Não é possível operar moedas diferentes: {self.currency} e {other.currency}."
            )

    def __add__(self, other: Money) -> Money:
        self._ensure_same_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def __sub__(self, other: Money) -> Money:
        self._ensure_same_currency(other)
        result = self.amount - other.amount
        if result < Decimal("0.00"):
            raise InvalidAmountError("Subtração resultaria em valor monetário negativo.")
        return Money(result, self.currency)

    def multiply(self, factor: int | Decimal) -> Money:
        """Multiplica o valor por uma quantidade inteira ou fator Decimal."""
        if isinstance(factor, bool | float):
            raise InvalidAmountError("Use int ou Decimal para multiplicar valores monetários.")
        decimal_factor = Decimal(factor)
        if decimal_factor < Decimal("0"):
            raise InvalidAmountError("Fator de multiplicação não pode ser negativo.")
        return Money(self.amount * decimal_factor, self.currency)

    def percentage(self, percent: int | Decimal) -> Money:
        """Calcula uma porcentagem (0 a 100) do valor monetário."""
        if isinstance(percent, bool | float):
            raise InvalidAmountError("Use int ou Decimal para informar o percentual.")
        decimal_percent = Decimal(percent)
        if decimal_percent < Decimal("0") or decimal_percent > Decimal("100"):
            raise InvalidAmountError("Percentual deve estar entre 0 e 100.")
        return Money((self.amount * decimal_percent) / Decimal("100"), self.currency)

    def min_with(self, other: Money) -> Money:
        """Retorna o menor entre dois valores monetários da mesma moeda."""
        self._ensure_same_currency(other)
        return self if self.amount <= other.amount else other
