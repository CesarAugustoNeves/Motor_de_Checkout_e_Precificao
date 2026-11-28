# 1. Contexto

## O problema que o sistema resolve

Em operações de e-commerce, calcular o valor final de um carrinho e concluir um pedido raramente é uma soma simples. O preço final depende de regras comerciais que mudam com frequência — descontos progressivos por quantidade, cupons promocionais com teto máximo, múltiplas modalidades de frete e regras de pagamento — além de um ciclo de vida estrito de estados do pedido e da comunicação sujeita a falhas com gateways externos de pagamento.

Quando essas regras ficam misturadas em condicionais rígidas ou acopladas ao framework web e ao banco de dados, surgem três problemas recorrentes: erros de arredondamento monetário, dificuldade de adicionar novas campanhas sem quebrar regras antigas e falhas em cascata quando o gateway de pagamento fica indisponível.

## Para quem

- **Lojas virtuais / aplicações de e-commerce (clientes da API):** consomem a API REST para simular cotações de carrinho em tempo real e confirmar pedidos de forma confiável.
- **Time de engenharia e produto:** precisa incluir novas regras de frete, descontos ou integrações de pagamento com baixo risco de regressão e código auditável.

## Escopo

### O que entra
- **Cotação de carrinho (`POST /v1/checkout/quote`):** cálculo exato de subtotal, cadeia de descontos/cupons com detalhamento (breakdown), frete por modalidade e valor total.
- **Precisão monetária exata:** Value Object `Dinheiro` baseado em `Decimal` com arredondamento bancário (`ROUND_HALF_EVEN`).
- **Orquestração de checkout (`POST /v1/checkout/orders`):** validação, cobrança via gateway de pagamento simulado com tolerância a falhas (timeout, retry e circuit breaker) e persistência do pedido.
- **Ciclo de vida do pedido:** máquina de estados (`RASCUNHO` → `AGUARDANDO_PAGAMENTO` → `PAGO` → `CANCELADO` / `ESTORNADO`) bloqueando transições inválidas.
- **Persistência durável em SQLite** (evoluindo de repositório em memória) mantendo o domínio desacoplado.
- **Observabilidade e implantação:** logs estruturados em JSON com `correlation_id`, endpoint `GET /health` e empacotamento em Docker.

### O que fica fora
- Interface gráfica web ou mobile (o consumo é feito via API REST e Swagger UI em `/docs`).
- Autenticação/autorização completa (OAuth2/JWT) e gestão de cadastro de clientes ou catálogo de estoque.
- Integração real com adquirentes bancários, emissores de nota fiscal ou APIs reais dos Correios (substituídos por adaptadores simulados com comportamento determinístico e injeção de falhas).
