# 1. Contexto

## O problema que o sistema resolve

Em operações de e-commerce, calcular o valor final de um carrinho e concluir um pedido envolve regras comerciais voláteis — descontos progressivos por quantidade, cupons promocionais com teto máximo, múltiplas modalidades de frete — além de um ciclo de vida rigoroso de estados do pedido e da comunicação sujeita a falhas com gateways externos de pagamento.

Quando essas regras ficam concentradas em condicionais rígidas ou acopladas ao framework web e ao banco de dados, surgem erros de arredondamento financeiro, alto risco de regressão a cada nova campanha comercial e indisponibilidade em cascata quando o gateway externo falha.

## Para quem

- **Lojas virtuais / consumidores da API:** utilizam a API REST para cotar carrinhos em tempo real e finalizar pedidos com segurança.
- **Time de engenharia e produto:** precisa adicionar novas modalidades de frete, regras de desconto ou integrações de pagamento sem alterar o núcleo estável do sistema.

## Escopo

### O que entra
- **Cotação de carrinho:** cálculo exato de subtotal, cadeia de descontos com detalhamento (breakdown), frete por modalidade e total final ([`cotar_carrinho.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/02e8448137529a24012b8f9f8e5b90d612c4ebb6/src/checkout/application/cotar_carrinho.py#L1-L61)).
- **Precisão monetária exata:** Value Object `Dinheiro` com `Decimal` e arredondamento bancário (`ROUND_HALF_EVEN`) ([`dinheiro.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/02e8448137529a24012b8f9f8e5b90d612c4ebb6/src/checkout/domain/dinheiro.py#L1-L103)).
- **Orquestração de checkout e máquina de estados:** transições controladas (`RASCUNHO` → `AGUARDANDO_PAGAMENTO` → `PAGO` → `CANCELADO` / `ESTORNADO`) ([`finalizar_checkout.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/02e8448137529a24012b8f9f8e5b90d612c4ebb6/src/checkout/application/finalizar_checkout.py#L1-L67), [`estado_pedido.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/02e8448137529a24012b8f9f8e5b90d612c4ebb6/src/checkout/domain/estado_pedido.py#L1-L132)).
- **Persistência durável em SQLite:** evoluída a partir de repositório em memória mantendo a mesma porta `RepositorioPedido` ([`repositorio_sqlite.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/02e8448137529a24012b8f9f8e5b90d612c4ebb6/src/checkout/infrastructure/persistencia/repositorio_sqlite.py#L1-L202)).
- **Integração resiliente, API REST e observabilidade:** adaptador de gateway legado com timeout/retry/circuit breaker, endpoints FastAPI com logs estruturados JSON, `/health` e empacotamento Docker.

### O que fica fora
- Interface gráfica web ou mobile (consumo direto via API REST e Swagger UI `/docs`).
- Autenticação/autorização completa (OAuth2/JWT), cadastro de usuários e gestão de estoque.
- Integração real com adquirentes bancários, emissores fiscais ou APIs reais dos Correios (substituídos por adaptadores simulados).
