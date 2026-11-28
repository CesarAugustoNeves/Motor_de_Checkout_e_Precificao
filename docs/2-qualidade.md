# 2. Atributos de Qualidade

Com base na norma **ISO/IEC 25010:2023** (Capítulo 2, seção 2.3), selecionamos os **três atributos de qualidade** mais críticos para um Motor de Checkout e Precificação e explicamos o **trade-off assumido** (seção 2.4).

---

## 1. Manutenibilidade (Modificabilidade)

- **Por que ele, e não outro:** Em um motor de precificação, regras de negócio (novas modalidades de frete, cupons promocionais, tetos de desconto, novos gateways de pagamento) mudam com muito mais frequência do que a infraestrutura. Priorizar modificabilidade evita que cada campanha comercial exija alterar código estável do núcleo.
- **Decisões de arquitetura que o atendem:**
  - [ADR-0001 — Monolito Modular](../adrs/0001-monolito-modular.md)
  - [ADR-0003 — Arquitetura Hexagonal](../adrs/0003-arquitetura-hexagonal.md)
- **Medida observável:** Adicionar uma nova estratégia de frete ou regra de desconto exige apenas a criação de **1 nova classe** implementando a porta correspondente e seus testes unitários, sem modificar os casos de uso existentes e mantendo complexidade ciclomática `<= 10` validada pelo Ruff (`C90`).

---

## 2. Confiabilidade (Correção Funcional e Tolerância a Falhas)

- **Por que ele, e não outro:** No domínio financeiro de checkout, uma diferença de centavos por uso de `float`, uma transição ilegal de pedido (ex.: estornar pedido cancelado) ou uma queda transitória do gateway de pagamento causa prejuízo direto e perda de vendas. Esse atributo é mais crítico aqui do que portabilidade ou compatibilidade multiplataforma.
- **Decisões de arquitetura que o atendem:**
  - [ADR-0005 — Precisão Monetária com Decimal](../adrs/0005-precisao-monetaria-decimal.md)
  - [ADR-0006 — Persistência em SQLite](../adrs/0006-persistencia-sqlite.md)
  - Padrões GoF (**State**) e Transversal (**Resiliência**: timeout, retry com backoff e circuit breaker).
- **Medida observável:**
  - **0 erros de precisão** em operações monetárias (soma, subtração, percentual e arredondamento bancário `ROUND_HALF_EVEN`), comprovados pela suíte automatizada em [`tests/domain/test_dinheiro.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/125dbcdce58732f130b5ffd3c162d303b2a0d8ee/tests/domain/test_dinheiro.py#L1-L67).
  - Recuperação automática em até 3 tentativas em falhas transitórias do gateway simulado e abertura controlada do *circuit breaker* em falhas consecutivas.

---

## 3. Eficiência de Desempenho (Comportamento Temporal)

- **Por que ele, e não outro:** O endpoint de cotação de carrinho é acionado repetidamente enquanto o comprador ajusta itens, aplica cupons ou compara modalidades de frete. Respostas lentas aumentam o abandono de carrinho.
- **Decisões de arquitetura que o atendem:**
  - [ADR-0001 — Monolito Modular](../adrs/0001-monolito-modular.md) (chamadas em processo, sem latência de rede entre módulos).
  - [ADR-0006 — Persistência em SQLite](../adrs/0006-persistencia-sqlite.md) (leitura e escrita locais sem round-trip de rede).
- **Medida observável:** Tempo de resposta alvo **p95 < 100 ms** no endpoint de cotação (`POST /v1/checkout/quote`) em ambiente local, monitorado pelo campo `duracao_ms` nos logs estruturados da API.

---

## Trade-off Assumido (Seção 2.4)

- **O que pioramos de propósito:** Abrimos mão de **escalabilidade horizontal imediata e alta concorrência de escrita distribuída** ao escolher um **Monolito Modular** com **SQLite** em arquivo local (que serializa escritas concorrentes), em vez de microsserviços independentes com banco relacional distribuído.
- **O que ganhamos em troca:** **Simplicidade operacional, baixa latência na cotação, zero infraestrutura externa obrigatória e alta velocidade de desenvolvimento** para uma equipe de 4 pessoas. Caso o sistema precisasse escalar para múltiplas réplicas no futuro, o desacoplamento via porta `RepositorioPedido` ([ADR-0003](../adrs/0003-arquitetura-hexagonal.md)) permitiria substituir o adaptador SQLite por PostgreSQL sem alterar o domínio.
