# ADR-0005: Precisão Monetária com `Decimal` e Value Object `Dinheiro`

- **Status:** Aceito
- **PR que implementou:** [PR #2 — adicionar value object Dinheiro e exceções de domínio](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/2) (integrado à `main` via [PR #1](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/1))

## Contexto

O sistema realiza dezenas de operações financeiras por checkout (multiplicação por quantidade, descontos percentuais empilhados, tetos de desconto, frete e soma final). Em Python, números de ponto flutuante (`float`) usam representação binária IEEE 754 e produzem erros clássicos de precisão (por exemplo, `0.1 + 0.2 == 0.30000000000000004`), inaceitáveis em um motor de precificação.

## Decisão

Criar um Value Object imutável **`Dinheiro`** em [`src/checkout/domain/dinheiro.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/125dbcdce58732f130b5ffd3c162d303b2a0d8ee/src/checkout/domain/dinheiro.py#L14-L101) baseado em `decimal.Decimal`, com:
- normalização obrigatória para 2 casas decimais usando arredondamento bancário (`ROUND_HALF_EVEN`);
- rejeição explícita de `float`, valores negativos e operações entre moedas diferentes;
- conversão explícita `de_centavos()` / `para_centavos()` para integração segura com gateways externos e persistência.

## Alternativas Consideradas

1. **Usar `float` com `round(x, 2)` (descartada):** Acumula erros silenciosos em cálculos intermediários e exige lembrar de arredondar em todos os pontos do sistema.
2. **Usar inteiros (`int`) em centavos espalhados pelo código (descartada):** Elimina erro binário, mas facilita confusão semântica entre reais e centavos (*Primitive Obsession*) e não impede somar valores de moedas distintas.

## Consequências

### Positivas
- Precisão financeira exata e previsível garantida por construção em todo o domínio.
- Impossibilidade de misturar `float`, valores negativos ou moedas diferentes silenciosamente.
- Facilita testes unitários determinísticos de arredondamento e bordas.

### Negativas
- Ligeiro custo adicional de verbosidade ao instanciar `Dinheiro(Decimal("10.00"))` em vez de literais numéricos simples.
- Exige conversão explícita na fronteira da API (Pydantic) e na camada de persistência (SQLite).
