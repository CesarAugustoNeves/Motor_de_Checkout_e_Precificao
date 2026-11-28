# 3. Arquitetura

## Plano Macro — Monolito Modular

Adotamos o estilo **Monolito Modular** ([ADR-0001](../adrs/0001-monolito-modular.md)): todos os módulos do sistema (precificação, frete, ciclo de vida de pedidos, pagamento e API REST) vivem em uma única unidade de implantação, mas separados por fronteiras explícitas de pacotes e interfaces.

- **Quando adotar:** Equipes pequenas (4 integrantes), domínio coeso onde cotação e checkout compartilham entidades e consistência transacional, e necessidade de iterar rápido sem overhead de infraestrutura distribuída.
- **Quando evitar:** Quando módulos distintos precisam escalar de forma radicalmente independente (ex.: motor de cotação recebendo 100x mais tráfego que emissão de pedidos em múltiplas regiões) ou quando há dezenas de squads independentes fazendo deploy em ritmos distintos.
- **Custo real:** Acoplamento acidental se as fronteiras internas não forem respeitadas (mitigado pela Arquitetura Hexagonal e revisão de PRs) e necessidade de escalar a aplicação como unidade única.

---

## Dois Estilos Considerados e Descartados

1. **Microsserviços (descartado):** Dividir precificação, frete, pagamento e pedidos em serviços separados introduziria latência de rede em cada cotação, contratos distribuídos, versionamento entre serviços, transações distribuídas (Sagas) e infraestrutura de deploy desproporcional para um time de 4 pessoas.
2. **Arquitetura Orientada a Eventos pura (descartado):** Embora eventos assíncronos sejam úteis para notificações pós-venda, o fluxo central de cotação e confirmação de checkout exige resposta síncrona imediata ao comprador (valor calculado e status da cobrança), tornando consistência eventual um complicador desnecessário no núcleo.

---

## Plano Interno — Arquitetura Hexagonal (Ports & Adapters)

Internamente, o código segue a **Arquitetura Hexagonal** ([ADR-0003](../adrs/0003-arquitetura-hexagonal.md)), isolando completamente as regras de negócio de frameworks web, banco de dados e gateways externos.

```mermaid
flowchart LR
    API["src/checkout/api/<br/>(Rotas FastAPI e Schemas)"] -->|chamada| APP["src/checkout/application/<br/>(Casos de Uso)"]
    APP -->|chamada| DOM["src/checkout/domain/<br/>(Dinheiro, Pedido, Regras, Portas)"]
    DB["src/checkout/infrastructure/persistence/<br/>(Memória e SQLite)"] -.->|implementa porta| DOM
    GW["src/checkout/infrastructure/gateways/<br/>(Adapter + Resiliência)"] -.->|implementa porta| DOM
    OBS["src/checkout/infrastructure/observability/<br/>(Logs JSON e Health)"] -->|observa| API
```

| Camada | Pasta no Código | Responsabilidade |
| :--- | :--- | :--- |
| **Domínio (Núcleo)** | `src/checkout/domain/` | Value Object `Dinheiro`, entidades (`ItemCarrinho`, `Pedido`), exceções explícitas, padrões GoF (`Strategy`, `Chain`, `State`) e portas (`Protocol`). Não importa FastAPI nem SQLite. |
| **Aplicação** | `src/checkout/application/` | Casos de uso (`CotarCarrinhoUseCase`, `FinalizarCheckoutUseCase`) que orquestram o domínio usando apenas as portas. |
| **Infraestrutura (Adaptadores de Saída)** | `src/checkout/infrastructure/` | Repositórios (Memória → SQLite), Adapter do gateway de pagamento, Resiliência (timeout/retry/circuit breaker) e Observabilidade (logs JSON). |
| **API (Adaptador de Entrada)** | `src/checkout/api/` | Rotas HTTP FastAPI, validação de entrada/saída com Pydantic, tradução de exceções de domínio em códigos HTTP e injeção de dependências. |

> **Prova no código atual:** [`src/checkout/domain/dinheiro.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/125dbcdce58732f130b5ffd3c162d303b2a0d8ee/src/checkout/domain/dinheiro.py#L1-L10) importa apenas bibliotecas padrão do Python (`dataclasses`, `decimal`) e `checkout.domain.excecoes`, comprovando o isolamento da camada de domínio.

---

## Diagramas C4

Os arquivos-fonte Mermaid estão versionados em [`diagrams/`](../diagrams/).

### C4 — Nível 1: Contexto
Fonte: [`diagrams/c4-context.mmd`](../diagrams/c4-context.mmd)

```mermaid
flowchart TB
    Cliente["Cliente / Loja Virtual<br/>(Consumidor da API)"]
    Sistema["Motor de Checkout e Precificação<br/>(API REST em Python/FastAPI)"]
    Gateway["Gateway de Pagamento Externo<br/>(Simulado / Legado)"]

    Cliente -->|"chamada HTTP/JSON (cotação e checkout)"| Sistema
    Sistema -->|"chamada (cobrança e estorno via Adapter)"| Gateway
```

### C4 — Nível 2: Contêineres
Fonte: [`diagrams/c4-container.mmd`](../diagrams/c4-container.mmd) *(refinar na Onda 4 após merge do SQLite e Docker — responsável: Integrante 3)*

```mermaid
flowchart TB
    Cliente["Cliente / Loja Virtual"]
    subgraph ContainerApp["Contêiner Docker — Motor de Checkout"]
        API["API REST FastAPI + Uvicorn<br/>(Python 3.12)"]
    end
    SQLite[("Banco SQLite<br/>(Arquivo local)")]
    Gateway["Gateway de Pagamento Simulado"]

    Cliente -->|"chamada HTTPS/JSON"| API
    API -->|"arquivo / SQL (leitura e escrita)"| SQLite
    API -->|"chamada (Adapter + Retry/Circuit Breaker)"| Gateway
```

### C4 — Nível 3: Componentes
Fonte: [`diagrams/c4-component.mmd`](../diagrams/c4-component.mmd) *(detalhar na Onda 4 após merge dos casos de uso e API — responsável: Integrante 3)*

---

## Diagrama de Sequência — Fluxo Central de Checkout
Fonte: [`diagrams/sequence-checkout.mmd`](../diagrams/sequence-checkout.mmd)

```mermaid
sequenceDiagram
    autonumber
    actor Cliente
    participant API as FastAPI (api/)
    participant UC as FinalizarCheckoutUseCase
    participant Desc as Chain de Descontos
    participant Frete as Strategy de Frete
    participant State as Máquina de Estados
    participant GW as Adapter Pagamento + Resiliência
    participant Repo as RepositorioPedido (SQLite)

    Cliente->>API: POST /v1/checkout/orders
    API->>UC: executar(itens, cupom, modalidade_frete)
    UC->>Desc: aplicar(subtotal, itens, cupom)
    Desc-->>UC: descontos + breakdown
    UC->>Frete: calcular(subtotal, peso, cep)
    Frete-->>UC: valor_frete
    UC->>State: criar pedido (RASCUNHO -> AGUARDANDO_PAGAMENTO)
    UC->>GW: cobrar(pedido_id, total)
    GW-->>UC: pagamento aprovado
    UC->>State: confirmar_pagamento (AGUARDANDO_PAGAMENTO -> PAGO)
    UC->>Repo: salvar(pedido)
    Repo-->>UC: pedido persistido
    UC-->>API: PedidoDTO
    API-->>Cliente: 201 Created (JSON + correlation_id)
```
