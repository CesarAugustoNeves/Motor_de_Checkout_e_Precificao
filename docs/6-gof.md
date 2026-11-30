# 6. Padrões GoF

Utilizamos o catálogo do **Refactoring Guru** como referência oficial. Aplicamos **4 padrões** (3 comportamentais e 1 estrutural), todos motivados por problemas concretos do domínio de checkout e precificação.

---

## 1. Strategy (Comportamental)

- **Problema concreto:** o cálculo de frete varia conforme a modalidade escolhida (`pac`, `sedex`, `retirada_loja`, `frete_gratis_pac`). Manter todas as fórmulas em `if/elif` dentro do caso de uso dificulta testes isolados e força editar código estável a cada nova transportadora.
- **Onde está no código:** [`src/checkout/domain/frete.py` (L69-L122)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/6e014cfbc88737bd0b3908d57b6ee3fb26f4f4ee/src/checkout/domain/frete.py#L69-L122)

```python
class EstrategiaLimiteFreteGratis:
    def __init__(
        self,
        estrategia_padrao: ShippingStrategy,
        subtotal_minimo: Dinheiro = SUBTOTAL_MINIMO_FRETE_GRATIS,
    ) -> None:
        self._estrategia_padrao = estrategia_padrao
        self._subtotal_minimo = subtotal_minimo

    def calcular(
        self, itens: Sequence[CartItem], subtotal: Dinheiro, distancia_km: Decimal
    ) -> Dinheiro:
        if subtotal >= self._subtotal_minimo:
            return Dinheiro.zero()
        return self._estrategia_padrao.calcular(itens, subtotal, distancia_km)
```

- **Diagrama de classes (Mermaid):** fonte em [`diagrams/gof-strategy.md`](../diagrams/gof-strategy.md)

```mermaid
classDiagram
    direction LR

    class CotarCarrinhoUseCase {
        -_registro_frete: RegistroEstrategiaFrete
        +executar(solicitacao) ResultadoCotacao
    }
    class RegistroEstrategiaFrete {
        +registrar(modalidade, estrategia) None
        +obter(modalidade) EstrategiaFrete
    }
    class EstrategiaFrete {
        <<interface>>
        +calcular(itens, subtotal, distancia_km) Dinheiro
    }
    class _FretePesoDistancia {
        +calcular(itens, subtotal, distancia_km) Dinheiro
    }
    class EstrategiaFretePac
    class EstrategiaFreteSedex
    class EstrategiaRetiradaLoja
    class EstrategiaLimiteFreteGratis

    CotarCarrinhoUseCase --> RegistroEstrategiaFrete : consulta
    RegistroEstrategiaFrete o-- EstrategiaFrete : registra por nome
    EstrategiaFrete <|.. _FretePesoDistancia
    EstrategiaFrete <|.. EstrategiaRetiradaLoja
    EstrategiaFrete <|.. EstrategiaLimiteFreteGratis
    _FretePesoDistancia <|-- EstrategiaFretePac
    _FretePesoDistancia <|-- EstrategiaFreteSedex
    EstrategiaLimiteFreteGratis o-- EstrategiaFrete : delega abaixo do mínimo
```

- **Benefício:** novas modalidades entram por extensão (OCP), cada fórmula é testada isoladamente e `EstrategiaLimiteFreteGratis` compõe qualquer outra estratégia.
- **Custo:** mais classes pequenas e necessidade de um registro (`RegistroEstrategiaFrete`) para resolver a modalidade recebida como texto na API.

---

## 2. Chain of Responsibility (Comportamental)

- **Problema concreto:** um carrinho pode acumular múltiplos descontos em ordem específica (desconto progressivo por quantidade → cupom percentual → teto máximo de 30% sobre o subtotal). Empilhar tudo em um único método torna difícil reordenar regras ou gerar um breakdown auditável.
- **Onde está no código:** [`src/checkout/domain/desconto.py` (L42-L57 e L138-L147)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/6e014cfbc88737bd0b3908d57b6ee3fb26f4f4ee/src/checkout/domain/desconto.py#L42-L57)

```python
class ManipuladorDesconto(ABC):
    def definir_proximo(self, manipulador: ManipuladorDesconto) -> ManipuladorDesconto:
        self._proximo = manipulador
        return manipulador

    def tratar(self, contexto: ContextoDesconto, aplicados: Aplicados = ()) -> Aplicados:
        aplicados = self._aplicar(contexto, aplicados)
        if self._proximo is None:
            return aplicados
        return self._proximo.tratar(contexto, aplicados)
```

- **Diagrama de classes (Mermaid):** fonte em [`diagrams/gof-chain.md`](../diagrams/gof-chain.md)

```mermaid
classDiagram
    direction LR

    class ManipuladorDesconto {
        <<abstract>>
        -_proximo: ManipuladorDesconto
        +definir_proximo(manipulador) ManipuladorDesconto
        +tratar(contexto, aplicados) Aplicados
        #_aplicar(contexto, aplicados) Aplicados
    }
    class ManipuladorDescontoProgressivo
    class ManipuladorDescontoCupom
    class ManipuladorTetoDesconto

    ManipuladorDesconto --> ManipuladorDesconto : _proximo
    ManipuladorDesconto <|-- ManipuladorDescontoProgressivo
    ManipuladorDesconto <|-- ManipuladorDescontoCupom
    ManipuladorDesconto <|-- ManipuladorTetoDesconto
```

- **Benefício:** pipeline composável, transparente (devolve tupla de `DescontoAplicado`) e extensível com novos elos sem modificar os existentes.
- **Custo:** um nível extra de indireção; a ordem de encadeamento altera o resultado (ex.: o teto deve ser o último elo), exigindo testes explícitos de composição.

---

## 3. State (Comportamental)

- **Problema concreto:** um pedido possui transições rígidas (`RASCUNHO` → `AGUARDANDO_PAGAMENTO` → `PAGO` → `ESTORNADO`, além de `CANCELADO` antes do pagamento). Verificar o status com `if/elif` em cada operação facilita deixar brechas para transições ilegais.
- **Onde está no código:** [`src/checkout/domain/estado_pedido.py` (L29-L92)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/6e014cfbc88737bd0b3908d57b6ee3fb26f4f4ee/src/checkout/domain/estado_pedido.py#L29-L92)

```python
class EstadoPedido:
    status: StatusPedido
    terminal: bool = False

    def aguardar_pagamento(self) -> EstadoPedido:
        self._recusar("aguardar pagamento")

    def confirmar_pagamento(self) -> EstadoPedido:
        self._recusar("confirmar o pagamento de")
```

- **Diagrama de classes (Mermaid):** fonte em [`diagrams/gof-state.mmd`](../diagrams/gof-state.mmd)

```mermaid
classDiagram
    direction TB

    class CicloVidaPedido {
        -_estado: EstadoPedido
        +status() StatusPedido
        +historico() tuple~StatusPedido~
        +aguardar_pagamento() None
        +confirmar_pagamento() None
        +cancelar() None
        +estornar() None
    }
    class EstadoPedido {
        +status: StatusPedido
        +terminal: bool
        +aguardar_pagamento() EstadoPedido
        +confirmar_pagamento() EstadoPedido
        +cancelar() EstadoPedido
        +estornar() EstadoPedido
    }
    class EstadoRascunho
    class EstadoAguardandoPagamento
    class EstadoPago
    class EstadoCancelado
    class EstadoEstornado

    CicloVidaPedido o-- EstadoPedido : delega
    EstadoPedido <|-- EstadoRascunho
    EstadoPedido <|-- EstadoAguardandoPagamento
    EstadoPedido <|-- EstadoPago
    EstadoPedido <|-- EstadoCancelado
    EstadoPedido <|-- EstadoEstornado
```

- **Benefício:** cada estado declara exatamente o que aceita e recusa o restante por padrão com `ErroTransicaoEstadoInvalida`; as 20 combinações de estado × ação estão cobertas em [`tests/domain/test_estado_pedido.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/6e014cfbc88737bd0b3908d57b6ee3fb26f4f4ee/tests/domain/test_estado_pedido.py#L1-L96).
- **Custo:** cinco classes de estado em vez de uma função única com condicionais.

---

## 4. Adapter (Estrutural)

- **Problema concreto:** o gateway de pagamento externo (`ClientePagamentoLegado`) espera dicionários legados com valores em centavos inteiros (`ref_pedido`, `valor_centavos`, `cod_moeda`) e devolve códigos proprietários (`cod_retorno: "00"`), incompatíveis com a porta `GatewayPagamento` que opera com `Dinheiro` e `ResultadoPagamento`.
- **Onde está no código:** [`src/checkout/infrastructure/gateways/adaptador_pagamento.py` (L20-L55)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/d1c0257b66c97e357f2d36b06ea5bfb75958342b/src/checkout/infrastructure/gateways/adaptador_pagamento.py#L20-L55)

```python
class AdaptadorPagamentoLegado:
    def cobrar(self, pedido_id: str, valor: Dinheiro) -> ResultadoPagamento:
        payload = {
            "ref_pedido": pedido_id,
            "valor_centavos": valor.para_centavos(),
            "cod_moeda": valor.moeda,
        }
        resposta = self._chamar_com_resiliencia(
            lambda: self._cliente.processar_cobranca(payload),
            operacao="cobrança",
        )
        return self._traduzir_resposta(resposta)
```

- **Diagrama de classes (Mermaid):** fonte em [`diagrams/gof-adapter.mmd`](../diagrams/gof-adapter.mmd)

```mermaid
classDiagram
    direction LR

    class FinalizarCheckoutUseCase {
        -_gateway_pagamento: GatewayPagamento
        +executar(solicitacao) Pedido
    }
    class GatewayPagamento {
        <<interface>>
        +cobrar(pedido_id, valor) ResultadoPagamento
        +estornar(transacao_id, valor) ResultadoPagamento
    }
    class AdaptadorPagamentoLegado {
        -_cliente: ClientePagamentoLegado
        -_executor: ExecutorResiliente
        +cobrar(pedido_id, valor) ResultadoPagamento
        +estornar(transacao_id, valor) ResultadoPagamento
    }
    class ClientePagamentoLegado {
        +processar_cobranca(payload) dict
        +processar_estorno(payload) dict
    }

    FinalizarCheckoutUseCase --> GatewayPagamento : chama via porta
    GatewayPagamento <|.. AdaptadorPagamentoLegado : implementa
    AdaptadorPagamentoLegado --> ClientePagamentoLegado : adapta contrato legado
```

- **Benefício:** mantém `domain/` e `application/` completamente imunes ao formato proprietário do provedor externo; trocar de adquirente exige apenas outro adaptador.
- **Custo:** camada extra de tradução de entrada/saída entre `Dinheiro`/`ResultadoPagamento` e dicionários legados.
