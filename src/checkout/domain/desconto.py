"""Pipeline de descontos (padrão Chain of Responsibility)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from decimal import Decimal

from checkout.domain.dinheiro import Dinheiro
from checkout.domain.excecoes import ErroValorInvalido

MIN_ITENS_PROGRESSIVO = 5
TAXA_PROGRESSIVA = Decimal("0.05")
TAXA_MAXIMA_DESCONTO = Decimal("0.30")
CUPONS_PADRAO: Mapping[str, Decimal] = {
    "PROMO10": Decimal("0.10"),
    "VIP20": Decimal("0.20"),
}


@dataclass(frozen=True)
class ContextoDesconto:
    subtotal: Dinheiro
    quantidade_total: int
    codigo_cupom: str | None = None


@dataclass(frozen=True)
class DescontoAplicado:
    nome: str
    valor: Dinheiro


Aplicados = tuple[DescontoAplicado, ...]


def total_desconto(aplicados: Iterable[DescontoAplicado]) -> Dinheiro:
    return sum((d.valor for d in aplicados), Dinheiro.zero())


def _garantir_taxa_valida(taxa: Decimal) -> None:
    if not Decimal("0") < taxa <= Decimal("1"):
        raise ErroValorInvalido("O percentual de desconto deve estar entre 0 e 1.")


class ManipuladorDesconto(ABC):
    """Elo da cadeia: aplica o seu desconto e repassa ao próximo elo."""

    def __init__(self) -> None:
        self._proximo: ManipuladorDesconto | None = None

    def definir_proximo(self, manipulador: ManipuladorDesconto) -> ManipuladorDesconto:
        """Encadeia o próximo elo e o devolve, permitindo encadear chamadas."""
        self._proximo = manipulador
        return manipulador

    def tratar(
        self, contexto: ContextoDesconto, aplicados: Aplicados = ()
    ) -> Aplicados:
        aplicados = self._aplicar(contexto, aplicados)
        if self._proximo is None:
            return aplicados
        return self._proximo.tratar(contexto, aplicados)

    @abstractmethod
    def _aplicar(self, contexto: ContextoDesconto, aplicados: Aplicados) -> Aplicados:
        """Devolve ``aplicados`` acrescido do desconto deste elo, se houver."""

    @staticmethod
    def _valor_restante(contexto: ContextoDesconto, aplicados: Aplicados) -> Dinheiro:
        return contexto.subtotal - total_desconto(aplicados)


class ManipuladorDescontoProgressivo(ManipuladorDesconto):
    """Desconto automático para carrinhos com mais de N itens."""

    def __init__(
        self,
        min_itens: int = MIN_ITENS_PROGRESSIVO,
        taxa: Decimal = TAXA_PROGRESSIVA,
    ) -> None:
        super().__init__()
        _garantir_taxa_valida(taxa)
        self._min_itens = min_itens
        self._taxa = taxa

    def _aplicar(self, contexto: ContextoDesconto, aplicados: Aplicados) -> Aplicados:
        if contexto.quantidade_total <= self._min_itens:
            return aplicados
        valor = self._valor_restante(contexto, aplicados) * self._taxa
        nome = "Desconto progressivo por quantidade"
        return (*aplicados, DescontoAplicado(nome, valor))


class ManipuladorDescontoCupom(ManipuladorDesconto):
    """Desconto percentual por cupom (ex.: PROMO10, VIP20)."""

    def __init__(self, cupons: Mapping[str, Decimal] = CUPONS_PADRAO) -> None:
        super().__init__()
        for taxa in cupons.values():
            _garantir_taxa_valida(taxa)
        self._cupons = {codigo.upper(): taxa for codigo, taxa in cupons.items()}

    def _aplicar(self, contexto: ContextoDesconto, aplicados: Aplicados) -> Aplicados:
        # Cupom desconhecido não derruba o checkout: apenas não gera desconto.
        codigo = (contexto.codigo_cupom or "").strip().upper()
        taxa = self._cupons.get(codigo)
        if taxa is None:
            return aplicados
        valor = self._valor_restante(contexto, aplicados) * taxa
        return (*aplicados, DescontoAplicado(f"Cupom {codigo}", valor))


class ManipuladorTetoDesconto(ManipuladorDesconto):
    """Teto de desconto sobre o subtotal, para a promoção não gerar prejuízo.

    Deve ser o último elo. Se a soma passar do teto, corta os descontos na
    ordem em que foram aplicados, mantendo o breakdown coerente com o total.
    """

    def __init__(self, taxa_maxima: Decimal = TAXA_MAXIMA_DESCONTO) -> None:
        super().__init__()
        _garantir_taxa_valida(taxa_maxima)
        self._taxa_maxima = taxa_maxima

    def _aplicar(self, contexto: ContextoDesconto, aplicados: Aplicados) -> Aplicados:
        orcamento = contexto.subtotal * self._taxa_maxima
        limitados: list[DescontoAplicado] = []
        for desconto in aplicados:
            mantido = min(desconto.valor, orcamento)
            orcamento = orcamento - mantido
            if mantido == Dinheiro.zero():
                continue
            limitados.append(self._com_valor(desconto, mantido))
        return tuple(limitados)

    @staticmethod
    def _com_valor(desconto: DescontoAplicado, mantido: Dinheiro) -> DescontoAplicado:
        if mantido == desconto.valor:
            return desconto
        return DescontoAplicado(f"{desconto.nome} (limitado pelo teto)", mantido)


def montar_cadeia_padrao(
    cupons: Mapping[str, Decimal] = CUPONS_PADRAO,
    taxa_maxima: Decimal = TAXA_MAXIMA_DESCONTO,
) -> ManipuladorDesconto:
    """Monta: quantidade progressiva -> cupom -> teto máximo."""
    inicio = ManipuladorDescontoProgressivo()
    cupom = ManipuladorDescontoCupom(cupons)
    teto = ManipuladorTetoDesconto(taxa_maxima)
    inicio.definir_proximo(cupom).definir_proximo(teto)
    return inicio