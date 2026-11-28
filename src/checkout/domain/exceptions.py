"""Exceções explícitas da camada de domínio do motor de checkout."""


class DomainError(Exception):
    """Classe base para violações de regras de negócio do domínio."""


class InvalidAmountError(DomainError):
    """Lançada quando um valor monetário é inválido ou negativo."""


class CurrencyMismatchError(DomainError):
    """Lançada ao operar valores monetários com moedas diferentes."""


class InvalidOrderTransitionError(DomainError):
    """Lançada quando uma transição de estado do pedido não é permitida."""


class PaymentGatewayError(DomainError):
    """Lançada quando o gateway de pagamento falha ao processar uma cobrança."""
