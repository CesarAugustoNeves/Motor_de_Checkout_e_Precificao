# ADR-0005: Precisão Monetária com `Decimal` e Value Object `Dinheiro`

- **Status:** Aceito
- **Data:** 2026-11-30
- **Responsável:** Cesar Augusto Neves
- **PRs que implementaram:**
  - [PR #2 — adicionar value object Dinheiro e exceções de domínio](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/2)
  - [PR #5 — operadores aritméticos e de comparação em Dinheiro](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/5)

## Contexto

O motor realiza diversas operações financeiras por checkout (subtotal por item, descontos progressivos, cupons percentuais, teto máximo de desconto, cálculo de frete por peso/distância e soma final). Em Python, `float` utiliza representação binária IEEE 754 e produz erros clássicos de precisão (como `0.1 + 0.2 == 0.30000000000000004`), inaceitáveis em um domínio financeiro.

## Decisão

Criar o Value Object imutável **`Dinheiro`** em [`src/checkout/domain/dinheiro.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/02e8448137529a24012b8f9f8e5b90d612c4ebb6/src/checkout/domain/dinheiro.py#L12-L103) baseado em `decimal.Decimal`, garantindo:
- normalização obrigatória para 2 casas decimais com arredondamento bancário (`ROUND_HALF_EVEN`);
- rejeição explícita de `float`, valores negativos e operações entre moedas diferentes;
- conversão explícita `de_centavos()` e `para_centavos()` para fronteiras de persistência (SQLite) e gateways legados.

## Alternativas Consideradas

1. **Usar `float` com `round(x, 2)` (descartada):** Acumula erros silenciosos em cálculos intermediários e obriga o desenvolvedor a lembrar de arredondar em todos os pontos do sistema.
2. **Usar inteiros (`int`) em centavos espalhados pelo código (descartada):** Elimina erro binário, mas introduz *Primitive Obsession* (facilita confundir reais com centavos) e não impede somar moedas distintas.

## Consequências

### Positivas
- Precisão financeira exata garantida por construção em todo o domínio, validada em [`tests/domain/test_dinheiro.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/02e8448137529a24012b8f9f8e5b90d612c4ebb6/tests/domain/test_dinheiro.py#L1-L82).
- Elimina bugs silenciosos de arredondamento e operações inválidas de moeda.
- Permite operadores limpos (`+`, `-`, `*`, `<`, `<=`, `>`, `>=`) usados diretamente nas estratégias de frete e cadeia de descontos.

### Negativas
- Ligeira verbosidade ao instanciar `Dinheiro(Decimal("10.00"))` em vez de literais numéricos simples.
- Exige conversão explícita nas fronteiras da API (Pydantic), persistência (SQLite) e gateway externo.
