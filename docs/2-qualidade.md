# 2. Atributos de Qualidade

Com base na norma **ISO/IEC 25010:2023** (Capítulo 2, seção 2.3), priorizamos os **três atributos de qualidade** mais críticos para um Motor de Checkout e Precificação e assumimos explicitamente **um trade-off arquitetural** (seção 2.4).

---

## 1. Manutenibilidade (Modificabilidade)

- **Por que ele, e não outro:** Regras comerciais de frete, cupons e descontos mudam frequentemente em campanhas de e-commerce. Priorizar modificabilidade evita regressões no motor central a cada nova regra comercial.
- **Decisões de arquitetura que o atendem:**
  - [ADR-0001 — Monolito Modular](../adrs/0001-monolito-modular.md)
  - ADR-0003 — Arquitetura Hexagonal (isolamento via [`src/checkout/domain/portas.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/02e8448137529a24012b8f9f8e5b90d612c4ebb6/src/checkout/domain/portas.py#L1-L52))
- **Medida observável:** Adicionar uma nova modalidade de frete exige apenas 1 classe implementando `EstrategiaFrete` + registro em [`RegistroEstrategiaFrete`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/02e8448137529a24012b8f9f8e5b90d612c4ebb6/src/checkout/domain/frete.py#L96-L122), sem alterar os casos de uso, mantendo complexidade ciclomática `<= 10` verificada automaticamente pelo Ruff (`C90`).

---

## 2. Confiabilidade (Correção Funcional e Tolerância a Falhas)

- **Por que ele, e não outro:** Em checkout financeiro, diferenças de centavos, transições ilegais de pedido (ex.: estornar pedido cancelado) ou quedas momentâneas do gateway de pagamento causam prejuízo financeiro direto — muito mais crítico aqui do que portabilidade multiplataforma.
- **Decisões de arquitetura que o atendem:**
  - [ADR-0005 — Precisão Monetária com Decimal](../adrs/0005-precisao-monetaria-decimal.md)
  - [ADR-0006 — Persistência em SQLite](../adrs/0006-persistencia-sqlite.md) (substitui [ADR-0002](../adrs/0002-armazenamento-em-memoria.md))
  - Máquina de estados em [`estado_pedido.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/02e8448137529a24012b8f9f8e5b90d612c4ebb6/src/checkout/domain/estado_pedido.py#L1-L132) e resiliência (timeout, retry e circuit breaker) no gateway de pagamento.
- **Medida observável:**
  - **0 erros de precisão monetária** em toda a suíte [`tests/domain/test_dinheiro.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/02e8448137529a24012b8f9f8e5b90d612c4ebb6/tests/domain/test_dinheiro.py#L1-L82).
  - **100% das 15 transições proibidas bloqueadas** com `ErroTransicaoEstadoInvalida` sem corromper o histórico em [`tests/domain/test_estado_pedido.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/02e8448137529a24012b8f9f8e5b90d612c4ebb6/tests/domain/test_estado_pedido.py#L36-L61).

---

## 3. Eficiência de Desempenho (Comportamento Temporal)

- **Por que ele, e não outro:** A cotação de carrinho é chamada repetidamente enquanto o comprador ajusta quantidades, cupons e modalidades de frete; latência alta aumenta abandono de compra.
- **Decisões de arquitetura que o atendem:**
  - [ADR-0001 — Monolito Modular](../adrs/0001-monolito-modular.md) (execução em processo, sem chamadas de rede entre módulos).
  - [ADR-0006 — Persistência em SQLite](../adrs/0006-persistencia-sqlite.md) (acesso local em arquivo sem round-trip de rede).
- **Medida observável:** Tempo de resposta alvo **p95 < 100 ms** na cotação (`CotarCarrinhoUseCase` / `POST /v1/checkout/quote`) em ambiente local, registrado nos logs estruturados da API.

---

## Trade-off Assumido (Seção 2.4)

- **O que pioramos de propósito:** Abrimos mão de **escalabilidade horizontal imediata e alta concorrência de escrita distribuída** ao adotar um **Monolito Modular** com **SQLite** em arquivo local (que serializa escritas concorrentes), em vez de microsserviços independentes com banco relacional distribuído.
- **O que ganhamos em troca:** **Simplicidade operacional, baixa latência local, zero infraestrutura externa obrigatória e velocidade de entrega** para o time de 4 integrantes. O desacoplamento via porta `RepositorioPedido` já comprovou na prática (migração do [ADR-0002](../adrs/0002-armazenamento-em-memoria.md) para o [ADR-0006](../adrs/0006-persistencia-sqlite.md)) que trocar o banco futuramente não impacta o domínio nem os casos de uso.
