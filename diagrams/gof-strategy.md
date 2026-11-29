# Diagrama de classes: padrão Strategy (cálculo de frete)

Código: `src/checkout/domain/frete.py` (permalink: `<HASH>`; conferir ao fechar a Onda 4).

```mermaid
classDiagram
    direction LR

    class PricingEngine {
        <<Context>>
        -frete: RegistroEstrategiaFrete
        +price(request) PricingBreakdown
    }
    class RegistroEstrategiaFrete {
        +registrar(modalidade, estrategia)
        +obter(modalidade) ShippingStrategy
        +modalidades: tuple
    }
    class ShippingStrategy {
        <<interface>>
        +calcular(itens, subtotal, distancia_km) Dinheiro
    }
    class _FretePesoDistancia {
        <<abstract base>>
        +tarifa_base: Dinheiro
        +valor_por_kg: Dinheiro
        +valor_por_km: Dinheiro
        +calcular(itens, subtotal, distancia_km) Dinheiro
    }
    class EstrategiaFretePac {
        <<ConcreteStrategy>>
    }
    class EstrategiaFreteSedex {
        <<ConcreteStrategy>>
    }
    class EstrategiaRetiradaLoja {
        <<ConcreteStrategy>>
        +calcular(itens, subtotal, distancia_km) Dinheiro
    }
    class EstrategiaLimiteFreteGratis {
        <<ConcreteStrategy>>
        -subtotal_minimo: Dinheiro
        +calcular(itens, subtotal, distancia_km) Dinheiro
    }

    PricingEngine --> RegistroEstrategiaFrete : escolhe pela modalidade
    RegistroEstrategiaFrete o-- ShippingStrategy : estratégias por nome
    ShippingStrategy <|.. _FretePesoDistancia
    ShippingStrategy <|.. EstrategiaRetiradaLoja
    ShippingStrategy <|.. EstrategiaLimiteFreteGratis
    _FretePesoDistancia <|-- EstrategiaFretePac
    _FretePesoDistancia <|-- EstrategiaFreteSedex
    EstrategiaLimiteFreteGratis o-- ShippingStrategy : estrategia_padrao
```

## Papéis do padrão

| Papel no Strategy | Classe no código | O que faz |
|---|---|---|
| Context | `PricingEngine` | Pede ao registro a estratégia da modalidade e chama `calcular`, sem `if/elif` |
| Strategy (porta) | `ShippingStrategy` | Contrato único: `calcular(itens, subtotal, distancia_km)` |
| ConcreteStrategy | `EstrategiaFretePac`, `EstrategiaFreteSedex` | Tarifa base + valor por kg + valor por km (fórmula na base `_FretePesoDistancia`) |
| ConcreteStrategy | `EstrategiaRetiradaLoja` | Custo zero |
| ConcreteStrategy | `EstrategiaLimiteFreteGratis` | Grátis a partir do subtotal mínimo; abaixo disso delega para `estrategia_padrao` |
| Seletor | `RegistroEstrategiaFrete` | Mapeia o nome da modalidade para a estratégia; modalidade nova = `registrar` |

## Como ler o diagrama

- Seta com losango vazio (`o--`): agregação. O registro guarda estratégias, e `EstrategiaLimiteFreteGratis` guarda outra estratégia para usar quando o frete não é grátis.
- Seta tracejada com triângulo (`<|..`): a classe cumpre o contrato `ShippingStrategy`.
- Seta cheia com triângulo (`<|--`): herança, usada só para reaproveitar a fórmula de PAC e Sedex.