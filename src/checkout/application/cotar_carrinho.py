from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from checkout.domain.desconto import (
    ContextoDesconto,
    ManipuladorDesconto,
    montar_cadeia_padrao,
    total_desconto,
)
from checkout.domain.dinheiro import Dinheiro
from checkout.domain.excecoes import ErroValorInvalido
from checkout.domain.frete import RegistroEstrategiaFrete, registro_frete_padrao
from checkout.domain.modelos import ItemCarrinho, ResultadoCotacao


@dataclass(frozen=True, slots=True)
class SolicitacaoCotacao:
    itens: Sequence[ItemCarrinho]
    modalidade_frete: str
    distancia_km: Decimal = Decimal("0")
    codigo_cupom: str | None = None


class CotarCarrinhoUseCase:
    def __init__(
        self,
        registro_frete: RegistroEstrategiaFrete | None = None,
        cadeia_descontos: ManipuladorDesconto | None = None,
    ) -> None:
        self._registro_frete = registro_frete or registro_frete_padrao()
        self._cadeia_descontos = cadeia_descontos or montar_cadeia_padrao()

    def executar(self, solicitacao: SolicitacaoCotacao) -> ResultadoCotacao:
        if not solicitacao.itens:
            raise ErroValorInvalido("Carrinho não pode estar vazio para cotação.")

        subtotal = sum((item.subtotal for item in solicitacao.itens), Dinheiro.zero())
        quantidade_total = sum(item.quantidade for item in solicitacao.itens)

        contexto = ContextoDesconto(
            subtotal=subtotal,
            quantidade_total=quantidade_total,
            codigo_cupom=solicitacao.codigo_cupom,
        )
        descontos = self._cadeia_descontos.tratar(contexto)
        desconto_total = total_desconto(descontos).menor_entre(subtotal)

        estrategia_frete = self._registro_frete.obter(solicitacao.modalidade_frete)
        frete = estrategia_frete.calcular(solicitacao.itens, subtotal, solicitacao.distancia_km)

        total = (subtotal - desconto_total) + frete
        return ResultadoCotacao(
            subtotal=subtotal,
            descontos=descontos,
            total_descontos=desconto_total,
            frete=frete,
            total=total,
        )
