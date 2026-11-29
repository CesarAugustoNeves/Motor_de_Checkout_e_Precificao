"""Estratégias de frete (padrão Strategy) e registro por modalidade."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from decimal import Decimal

from checkout.domain.dinheiro import Dinheiro
from checkout.domain.excecoes import ErroValorInvalido
from checkout.domain.modelos import ItemCarrinho
from checkout.domain.portas import EstrategiaFrete

SUBTOTAL_MINIMO_FRETE_GRATIS = Dinheiro(Decimal("200.00"))


class ModalidadeFreteDesconhecidaError(ValueError):
    """A modalidade de frete pedida não está registrada."""


def _peso_total_kg(itens: Iterable[ItemCarrinho]) -> Decimal:
    return sum((item.weight_kg * item.quantity for item in itens), Decimal("0"))


def _garantir_distancia_valida(distancia_km: Decimal) -> None:
    if distancia_km < 0:
        raise ErroValorInvalido("A distância de entrega não pode ser negativa.")


class _FretePesoDistancia:
    """Base de PAC e Sedex: tarifa base + valor por kg + valor por km.

    Só as tarifas mudam entre as modalidades; a fórmula fica em um único lugar.
    """

    tarifa_base: Dinheiro
    valor_por_kg: Dinheiro
    valor_por_km: Dinheiro

    def calcular(
        self, itens: Sequence[ItemCarrinho], subtotal: Dinheiro, distancia_km: Decimal
    ) -> Dinheiro:
        _garantir_distancia_valida(distancia_km)
        valor_peso = self.valor_por_kg * _peso_total_kg(itens)
        valor_distancia = self.valor_por_km * distancia_km
        return self.tarifa_base + valor_peso + valor_distancia


class EstrategiaFretePac(_FretePesoDistancia):
    tarifa_base = Dinheiro(Decimal("12.00"))
    valor_por_kg = Dinheiro(Decimal("2.50"))
    valor_por_km = Dinheiro(Decimal("0.01"))


class EstrategiaFreteSedex(_FretePesoDistancia):
    tarifa_base = Dinheiro(Decimal("25.00"))
    valor_por_kg = Dinheiro(Decimal("4.00"))
    valor_por_km = Dinheiro(Decimal("0.03"))


class EstrategiaRetiradaLoja:
    """Retirada na loja: o cliente busca o pedido, então não há frete."""

    def calcular(
        self, itens: Sequence[ItemCarrinho], subtotal: Dinheiro, distancia_km: Decimal
    ) -> Dinheiro:
        return Dinheiro.zero()


class EstrategiaLimiteFreteGratis:
    """Frete grátis a partir de um subtotal mínimo; abaixo dele, delega.

    Compõe outra estratégia em vez de herdar dela, então funciona com
    qualquer modalidade paga (PAC, Sedex, ...).
    """

    def __init__(
        self,
        estrategia_padrao: EstrategiaFrete,
        subtotal_minimo: Dinheiro = SUBTOTAL_MINIMO_FRETE_GRATIS,
    ) -> None:
        self._estrategia_padrao = estrategia_padrao
        self._subtotal_minimo = subtotal_minimo

    def calcular(
        self, itens: Sequence[ItemCarrinho], subtotal: Dinheiro, distancia_km: Decimal
    ) -> Dinheiro:
        if subtotal >= self._subtotal_minimo:
            return Dinheiro.zero()
        return self._estrategia_padrao.calcular(itens, subtotal, distancia_km)


def _normalizar(modalidade: str) -> str:
    return modalidade.strip().lower()


class RegistroEstrategiaFrete:
    """Mapeia o nome da modalidade para a estratégia.

    Adicionar uma modalidade nova é chamar ``registrar``; nenhum ``if/elif``
    do motor precisa ser alterado (OCP).
    """

    def __init__(self, estrategias: Mapping[str, EstrategiaFrete] | None = None) -> None:
        self._estrategias: dict[str, EstrategiaFrete] = {}
        for modalidade, estrategia in (estrategias or {}).items():
            self.registrar(modalidade, estrategia)

    def registrar(self, modalidade: str, estrategia: EstrategiaFrete) -> None:
        self._estrategias[_normalizar(modalidade)] = estrategia

    def obter(self, modalidade: str) -> EstrategiaFrete:
        try:
            return self._estrategias[_normalizar(modalidade)]
        except KeyError:
            disponiveis = ", ".join(sorted(self._estrategias))
            raise ModalidadeFreteDesconhecidaError(
                f"Modalidade de frete '{modalidade}' desconhecida. Disponíveis: {disponiveis}."
            ) from None

    @property
    def modalidades(self) -> tuple[str, ...]:
        return tuple(sorted(self._estrategias))


def registro_frete_padrao() -> RegistroEstrategiaFrete:
    pac = EstrategiaFretePac()
    return RegistroEstrategiaFrete(
        {
            "pac": pac,
            "sedex": EstrategiaFreteSedex(),
            "retirada_loja": EstrategiaRetiradaLoja(),
            "frete_gratis_pac": EstrategiaLimiteFreteGratis(estrategia_padrao=pac),
        }
    )
