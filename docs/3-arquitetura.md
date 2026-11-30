# 3. Arquitetura

> Todos os links de código apontam para o commit
> [`f48e7c5`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/tree/f48e7c5dda46062c47bd6f540ffa3f214dc97469)
> da `main`. As fontes dos diagramas estão em [`diagrams/`](../diagrams/).

## 3.1 Plano macro: monolito modular

O sistema é um **monolito modular** ([ADR-0001](../adrs/0001-monolito-modular.md)). Cotação,
frete, descontos, ciclo de vida do pedido, pagamento e API rodam em **um único processo
Python** e são implantados juntos. Os módulos são separados por pacotes e por portas
(`Protocol`), não por rede.

- **Quando adotar:** time pequeno (4 pessoas), domínio coeso (cotação e checkout usam as mesmas
  entidades e precisam de consistência no mesmo pedido) e necessidade de iterar rápido, sem a
  infraestrutura de um sistema distribuído.
- **Quando evitar:** quando partes do sistema precisam escalar de forma muito diferente (por
  exemplo, a cotação receber 100 vezes mais tráfego que o fechamento de pedidos) ou quando
  vários times independentes precisam implantar em ritmos diferentes.
- **Custo real:** o sistema escala como uma unidade só, e as fronteiras entre módulos dependem
  de disciplina, porque nada impede um import "por fora". Mitigamos isso com a arquitetura
  hexagonal (3.2) e com a revisão obrigatória de PRs.

**Prova no código:** o caso de uso de checkout chama o cálculo de cotação, o State do pedido, o
repositório e o gateway como **chamadas de função no mesmo processo**, sem HTTP nem fila entre
os módulos:

```python
cotacao = self._cotar_carrinho.executar(SolicitacaoCotacao(...))
...
ciclo = CicloVidaPedido()
ciclo.aguardar_pagamento()
...
self._repositorio_pedido.salvar(pedido)
resultado_pagamento = self._gateway_pagamento.cobrar(pedido.pedido_id, cotacao.total)
```
[`src/checkout/application/finalizar_checkout.py#L34-L66`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/f48e7c5dda46062c47bd6f540ffa3f214dc97469/src/checkout/application/finalizar_checkout.py#L34-L66)

## 3.2 Plano interno: arquitetura hexagonal (ports & adapters)

Dentro do monolito, o código segue a **arquitetura hexagonal**
([ADR-0003](../adrs/0003-arquitetura-hexagonal.md)). As dependências apontam sempre para
dentro: `api/` e `infrastructure/` dependem de `application/` e `domain/`, nunca o contrário.

```mermaid
flowchart LR
    API["api/<br/>(adaptador de entrada:<br/>rotas FastAPI)"] -->|chamada| APP["application/<br/>(casos de uso)"]
    APP -->|chamada| DOM["domain/<br/>(entidades, regras,<br/>padrões GoF e portas)"]
    INFRA["infrastructure/<br/>(adaptadores de saída:<br/>SQLite, memória, gateway)"] -.->|implementa as portas| DOM
```

| Parte | Pasta | O que tem hoje |
| :--- | :--- | :--- |
| Domínio (núcleo) | [`src/checkout/domain/`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/tree/f48e7c5dda46062c47bd6f540ffa3f214dc97469/src/checkout/domain) | `Dinheiro`, entidades (`Pedido`, `ItemCarrinho`), exceções, portas (`portas.py`), Strategy (`frete.py`), Chain of Responsibility (`desconto.py`) e State (`estado_pedido.py`) |
| Aplicação | [`src/checkout/application/`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/tree/f48e7c5dda46062c47bd6f540ffa3f214dc97469/src/checkout/application) | `CotarCarrinhoUseCase` e `FinalizarCheckoutUseCase` |
| Adaptadores de saída | [`src/checkout/infrastructure/`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/tree/f48e7c5dda46062c47bd6f540ffa3f214dc97469/src/checkout/infrastructure) | `persistencia/`: repositórios em memória e SQLite. `gateways/`: Adapter e resiliência (PR #14, em revisão) |
| Adaptador de entrada | `src/checkout/api/` | Rotas FastAPI (a implementar) |

### O domínio não conhece infraestrutura

As portas são declaradas no domínio como `Protocol`. O domínio diz **o que** precisa, sem saber
**quem** implementa:

```python
@runtime_checkable
class RepositorioPedido(Protocol):
    def salvar(self, pedido: Pedido) -> None: ...

    def buscar_por_id(self, pedido_id: str) -> Pedido | None: ...

    def listar_todos(self) -> list[Pedido]: ...
```
[`src/checkout/domain/portas.py#L39-L46`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/f48e7c5dda46062c47bd6f540ffa3f214dc97469/src/checkout/domain/portas.py#L39-L46)

Nenhum arquivo de `domain/` ou `application/` importa `fastapi`, `pydantic` ou `sqlite3`. Dá para
conferir com:

```bash
grep -rn "fastapi\|pydantic\|sqlite3" src/checkout/domain src/checkout/application
```
O comando não retorna nada.

### A aplicação recebe as portas, não as implementações

O caso de uso recebe o gateway e o repositório pelo construtor, tipados pelas portas:

```python
class FinalizarCheckoutUseCase:
    def __init__(
        self,
        cotar_carrinho: CotarCarrinhoUseCase,
        gateway_pagamento: GatewayPagamento,
        repositorio_pedido: RepositorioPedido,
    ) -> None:
```
[`src/checkout/application/finalizar_checkout.py#L23-L29`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/f48e7c5dda46062c47bd6f540ffa3f214dc97469/src/checkout/application/finalizar_checkout.py#L23-L29)

### A infraestrutura implementa as portas

Duas implementações cumprem a mesma porta `RepositorioPedido`. Trocar uma pela outra não muda
nenhuma linha do caso de uso:

```python
class RepositorioPedidoSQLite:
    def __init__(self, caminho_banco: str | Path) -> None:
        self._conexao = sqlite3.connect(str(caminho_banco), check_same_thread=False)
        ...
    def salvar(self, pedido: Pedido) -> None:
```
[`src/checkout/infrastructure/persistencia/repositorio_sqlite.py#L72-L91`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/f48e7c5dda46062c47bd6f540ffa3f214dc97469/src/checkout/infrastructure/persistencia/repositorio_sqlite.py#L72-L91)
e
[`src/checkout/infrastructure/persistencia/repositorio_memoria.py#L15-L34`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/f48e7c5dda46062c47bd6f540ffa3f214dc97469/src/checkout/infrastructure/persistencia/repositorio_memoria.py#L15-L34)

Os testes dos casos de uso usam o repositório em memória no lugar do SQLite, sem banco de dados:

```python
def test_finalizar_checkout_aprovado_persiste_pedido_pago() -> None:
    repositorio = RepositorioPedidoEmMemoria()
    gateway = GatewayPagamentoFake(aprovar=True)
    caso_de_uso = FinalizarCheckoutUseCase(
        cotar_carrinho=CotarCarrinhoUseCase(),
        gateway_pagamento=gateway,
        repositorio_pedido=repositorio,
    )
```
[`tests/application/test_casos_de_uso.py#L69-L76`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/f48e7c5dda46062c47bd6f540ffa3f214dc97469/tests/application/test_casos_de_uso.py#L69-L76)

Isso foi testado na prática: a persistência começou em memória
([ADR-0002](../adrs/0002-armazenamento-em-memoria.md), PR #8) e passou para SQLite
([ADR-0006](../adrs/0006-persistencia-sqlite.md), PR #15) sem alterar `application/` nem
`domain/`. O PR #15 só mexeu em `infrastructure/`, `tests/` e `adrs/`.

## 3.3 Estilos considerados e descartados

1. **Microsserviços (descartado).** Separar precificação, frete, pedidos e pagamento em serviços
   colocaria uma chamada de rede em cada cotação e exigiria contratos versionados entre serviços,
   transações distribuídas (Sagas) para manter o pedido consistente e uma infraestrutura de
   implantação desproporcional para um time de 4 pessoas. Os módulos não têm necessidade de
   escala independente que pague esse custo.
2. **Arquitetura orientada a eventos (descartada).** Eventos assíncronos ajudariam em tarefas
   pós-venda (notificações, por exemplo), mas o fluxo central precisa de **resposta síncrona**:
   o cliente espera o valor da cotação e o resultado da cobrança na mesma requisição.
   Consistência eventual complicaria o núcleo sem benefício no escopo atual.

## 3.4 Diagramas C4

Os conectores levam o tipo como rótulo: chamada, arquivo ou implementa.

### Nível 1: Contexto
Fonte: [`diagrams/c4-context.mmd`](../diagrams/c4-context.mmd)

```mermaid
flowchart TB
    Cliente["Cliente / Loja Virtual<br/>(Consumidor da API)"]
    Sistema["Motor de Checkout e Precificação<br/>(API REST em Python/FastAPI)"]
    Gateway["Gateway de Pagamento Externo<br/>(Simulado / Legado)"]

    Cliente -->|"chamada HTTP/JSON (cotação e checkout)"| Sistema
    Sistema -->|"chamada (cobrança e estorno via Adapter)"| Gateway
```

### Nível 2: Contêineres
Fonte: [`diagrams/c4-container.mmd`](../diagrams/c4-container.mmd)

```mermaid
flowchart TB
    Cliente["Cliente / Loja Virtual<br/>[Pessoa ou sistema externo]<br/>Consome a API para cotar carrinhos e fechar pedidos"]

    subgraph Sistema["Sistema: Motor de Checkout e Precificação"]
        direction TB
        API["Aplicação da API<br/>[Contêiner: Python 3.12 + FastAPI + Uvicorn]<br/>Monolito modular: cotação, checkout,<br/>ciclo de vida do pedido e pagamento"]
        Banco[("Banco de pedidos<br/>[Contêiner: SQLite, arquivo .db]<br/>Pedidos, itens, descontos<br/>e histórico de status")]
    end

    Gateway["Gateway de pagamento legado<br/>[Sistema externo, simulado]<br/>Cobranças e estornos em centavos"]

    Cliente -->|"chamada HTTP/JSON<br/>(cotação, checkout, consulta)"| API
    API -->|"arquivo<br/>(SQL via sqlite3, leitura e escrita)"| Banco
    API -->|"chamada síncrona<br/>(Adapter + Timeout/Retry/Circuit Breaker)"| Gateway
```

O banco é um **arquivo** acessado pelo próprio processo da API (não há servidor de banco
separado), como decidido no [ADR-0006](../adrs/0006-persistencia-sqlite.md).

### Nível 3: Componentes (contêiner da API)
Fonte: [`diagrams/c4-component.mmd`](../diagrams/c4-component.mmd)

```mermaid
flowchart TB
    Cliente["Cliente / Loja Virtual<br/>(consumidor da API)"]

    subgraph Container["Contêiner: API do Motor de Checkout (Python 3.12 + FastAPI + Uvicorn)"]
        direction TB

        subgraph Entrada["api/ — adaptador de entrada"]
            Rotas["Rotas REST<br/>[FastAPI]<br/>/v1/checkout/quote, /orders"]
        end

        subgraph Aplicacao["application/ — casos de uso"]
            Cotar["CotarCarrinhoUseCase<br/>[cotar_carrinho.py]"]
            Finalizar["FinalizarCheckoutUseCase<br/>[finalizar_checkout.py]"]
        end

        subgraph Dominio["domain/ — núcleo, sem framework"]
            Frete["RegistroEstrategiaFrete<br/>[frete.py · Strategy]"]
            Descontos["Cadeia de descontos<br/>[desconto.py · Chain of Responsibility]"]
            Ciclo["CicloVidaPedido<br/>[estado_pedido.py · State]"]
            Portas["Portas Protocol<br/>RepositorioPedido · GatewayPagamento<br/>[portas.py]"]
        end

        subgraph Saida["infrastructure/ — adaptadores de saída"]
            RepoSQLite["RepositorioPedidoSQLite<br/>[persistencia/repositorio_sqlite.py]"]
            RepoMemoria["RepositorioPedidoEmMemoria<br/>[persistencia/repositorio_memoria.py]<br/>(dublê nos testes)"]
            Adaptador["AdaptadorPagamentoLegado<br/>[gateways/adaptador_pagamento.py · Adapter]"]
            Resiliencia["ExecutorResiliente<br/>[gateways/resiliencia.py]<br/>Timeout · Retry · Circuit Breaker"]
        end
    end

    Banco[("Banco SQLite<br/>(arquivo .db)")]
    Gateway["Gateway de pagamento legado<br/>(simulado: ClientePagamentoLegado)"]

    Cliente -->|"chamada HTTP/JSON"| Rotas
    Rotas -->|"chamada"| Cotar
    Rotas -->|"chamada"| Finalizar
    Finalizar -->|"chamada"| Cotar
    Cotar -->|"chamada"| Frete
    Cotar -->|"chamada"| Descontos
    Finalizar -->|"chamada"| Ciclo
    Finalizar -->|"chamada via porta"| Portas
    RepoSQLite -.->|"implementa RepositorioPedido"| Portas
    RepoMemoria -.->|"implementa RepositorioPedido"| Portas
    Adaptador -.->|"implementa GatewayPagamento"| Portas
    Adaptador -->|"chamada"| Resiliencia
    RepoSQLite -->|"arquivo (SQL via sqlite3)"| Banco
    Resiliencia -->|"chamada (payload legado em centavos)"| Gateway
```

Cada caixa corresponde a um arquivo do repositório. As setas "chamada" saindo de
`FinalizarCheckoutUseCase` correspondem às linhas
[`finalizar_checkout.py#L34-L66`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/f48e7c5dda46062c47bd6f540ffa3f214dc97469/src/checkout/application/finalizar_checkout.py#L34-L66),
e as setas "implementa" correspondem às classes que cumprem as portas de
[`portas.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/f48e7c5dda46062c47bd6f540ffa3f214dc97469/src/checkout/domain/portas.py).

## 3.5 Diagrama de sequência: finalizar checkout

Fonte: [`diagrams/sequence-checkout.mmd`](../diagrams/sequence-checkout.mmd)

```mermaid
sequenceDiagram
    autonumber
    actor Cliente
    participant API as Rotas FastAPI (api/)
    participant UC as FinalizarCheckoutUseCase
    participant Cotar as CotarCarrinhoUseCase
    participant Desc as Cadeia de descontos (Chain)
    participant Frete as RegistroEstrategiaFrete (Strategy)
    participant Ciclo as CicloVidaPedido (State)
    participant Repo as RepositorioPedido (SQLite)
    participant GW as AdaptadorPagamentoLegado (Adapter + Resiliência)

    Cliente->>API: POST /v1/checkout/orders
    API->>UC: executar(SolicitacaoCheckout)
    UC->>Cotar: executar(SolicitacaoCotacao)
    Cotar->>Desc: tratar(contexto)
    Desc-->>Cotar: descontos aplicados
    Cotar->>Frete: obter(modalidade).calcular(itens, subtotal, distância)
    Frete-->>Cotar: valor do frete
    Cotar-->>UC: ResultadoCotacao
    UC->>Ciclo: aguardar_pagamento() [RASCUNHO → AGUARDANDO_PAGAMENTO]
    UC->>Repo: salvar(pedido)
    UC->>GW: cobrar(pedido_id, total)
    alt pagamento aprovado
        GW-->>UC: ResultadoPagamento(aprovado=True)
        UC->>Ciclo: confirmar_pagamento() [→ PAGO]
    else pagamento recusado
        GW-->>UC: ResultadoPagamento(aprovado=False)
        UC->>Ciclo: cancelar() [→ CANCELADO]
    end
    UC->>Repo: salvar(pedido)
    UC-->>API: Pedido
    API-->>Cliente: 201 Created (JSON)
```

A sequência segue o código de
[`FinalizarCheckoutUseCase.executar`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/f48e7c5dda46062c47bd6f540ffa3f214dc97469/src/checkout/application/finalizar_checkout.py#L34-L66).
O pedido é salvo **duas vezes**: antes da cobrança, já em `AGUARDANDO_PAGAMENTO`, para não perder
o registro se o gateway falhar; e depois, com o status final (`PAGO` ou `CANCELADO`):

```python
ciclo = CicloVidaPedido()
ciclo.aguardar_pagamento()
...
self._repositorio_pedido.salvar(pedido)

resultado_pagamento = self._gateway_pagamento.cobrar(pedido.pedido_id, cotacao.total)
if resultado_pagamento.aprovado:
    ciclo.confirmar_pagamento()
    pedido.transacao_pagamento_id = resultado_pagamento.transacao_id
else:
    ciclo.cancelar()

pedido.status = ciclo.status
pedido.historico_status = list(ciclo.historico)
self._repositorio_pedido.salvar(pedido)
```
[`src/checkout/application/finalizar_checkout.py#L44-L66`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/f48e7c5dda46062c47bd6f540ffa3f214dc97469/src/checkout/application/finalizar_checkout.py#L44-L66)
