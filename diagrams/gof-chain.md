# Diagrama de classes: padrão Chain of Responsibility (descontos)

Código: `src/checkout/domain/desconto.py` (permalink: `https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/f01083c244103710bac64773ef86446776527fbc/src/checkout/domain/desconto.py`).

```mermaid
classDiagram
    direction TB

    class CotarCarrinhoUseCase {
        <<Client>>
    }
    class ManipuladorDesconto {
        <<abstract>>
        -proximo: ManipuladorDesconto
        +definir_proximo(manipulador) ManipuladorDesconto
        +tratar(contexto, aplicados) Aplicados
        #_aplicar(contexto, aplicados) Aplicados
    }
    class ManipuladorDescontoProgressivo {
        <<ConcreteHandler>>
        -min_itens: int
        -taxa: Decimal
    }
    class ManipuladorDescontoCupom {
        <<ConcreteHandler>>
        -cupons: Mapping
    }
    class ManipuladorTetoDesconto {
        <<ConcreteHandler>>
        -taxa_maxima: Decimal
    }
    class ContextoDesconto {
        <<value object>>
        +subtotal: Dinheiro
        +quantidade_total: int
        +codigo_cupom: str
    }
    class DescontoAplicado {
        <<value object>>
        +nome: str
        +valor: Dinheiro
    }

    CotarCarrinhoUseCase --> ManipuladorDesconto : primeiro elo da cadeia
    ManipuladorDesconto o-- ManipuladorDesconto : proximo
    ManipuladorDesconto <|-- ManipuladorDescontoProgressivo
    ManipuladorDesconto <|-- ManipuladorDescontoCupom
    ManipuladorDesconto <|-- ManipuladorTetoDesconto
    ManipuladorDesconto ..> ContextoDesconto : lê
    ManipuladorDesconto ..> DescontoAplicado : acumula no breakdown

    note for ManipuladorDesconto "Ordem padrão: quantidade progressiva, cupom e teto máximo (último elo). Cada percentual incide sobre o valor restante."
```

## Papéis do padrão

| Papel na Chain of Responsibility | Classe no código | O que faz |
|---|---|---|
| Client | `CotarCarrinhoUseCase` | Monta a cadeia (`montar_cadeia_padrao`) e chama `tratar` no primeiro elo |
| Handler | `ManipuladorDesconto` | Aplica o seu desconto (`_aplicar`) e repassa ao próximo elo (`definir_proximo`, `tratar`) |
| ConcreteHandler | `ManipuladorDescontoProgressivo` | 5% quando o carrinho tem mais de 5 itens |
| ConcreteHandler | `ManipuladorDescontoCupom` | Percentual do cupom (`PROMO10`, `VIP20`); cupom desconhecido não gera desconto |
| ConcreteHandler | `ManipuladorTetoDesconto` | Último elo: limita o total a 30% do subtotal, cortando na ordem de aplicação |

## Como ler o diagrama

- Seta com losango vazio (`o--`): cada elo guarda uma referência ao próximo, formando a cadeia.
- Seta cheia com triângulo (`<|--`): herança; os três elos concretos implementam `_aplicar`.
- Seta tracejada (`..>`): `ContextoDesconto` entra como dado de leitura e `DescontoAplicado` é o que cada elo acrescenta ao breakdown.
- Um elo novo é uma subclasse de `ManipuladorDesconto` encadeada com `definir_proximo`; a cadeia existente não muda (OCP).