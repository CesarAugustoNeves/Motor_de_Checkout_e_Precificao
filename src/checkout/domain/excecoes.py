"""Exceções explícitas da camada de domínio do motor de checkout."""


class ErroDominio(Exception):  # noqa: N818 - projeto adota nomes de exceção em português
    """Classe base para violações de regras de negócio do domínio."""


class ErroValorInvalido(ErroDominio):
    """Lançada quando um valor monetário é inválido ou negativo."""


class ErroMoedaDiferente(ErroDominio):
    """Lançada ao operar valores monetários com moedas diferentes."""


class ErroTransicaoEstadoInvalida(ErroDominio):
    """Lançada quando uma transição de estado do pedido não é permitida."""


class ErroGatewayPagamento(ErroDominio):
    """Lançada quando o gateway de pagamento falha ao processar uma cobrança."""
