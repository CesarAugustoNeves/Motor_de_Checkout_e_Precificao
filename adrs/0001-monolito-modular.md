# ADR-0001: Adoção de Monolito Modular como Estilo Arquitetural Macro

- **Status:** Aceito
- **PR que implementou:** [PR #1 — setup inicial e estrutura modular](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/1)

## Contexto

O Motor de Checkout e Precificação será desenvolvido por um grupo de 4 integrantes com domínio fortemente coeso: cotação de carrinho, cálculo de descontos, cálculo de frete, máquina de estados do pedido e pagamento. Precisamos definir a estrutura macro do sistema equilibrando manutenibilidade, baixa latência na cotação e simplicidade operacional.

## Decisão

Adotar o estilo arquitetural **Monolito Modular**: todos os módulos do sistema executam dentro de um único processo Python/FastAPI e de uma única unidade de implantação, com fronteiras internas explícitas entre domínio, aplicação, infraestrutura e API (`src/checkout/`).

## Alternativas Consideradas

1. **Microsserviços (descartada):** Separar precificação, frete, pedidos e pagamento em serviços distintos adicionaria latência de rede em cada cotação, necessidade de orquestração/Sagas para consistência transacional e custo operacional desproporcional para uma equipe de 4 pessoas.
2. **Arquitetura Orientada a Eventos pura (descartada):** O fluxo central de cotação e confirmação de checkout exige resposta síncrona imediata ao consumidor da API; consistência eventual aumentaria a complexidade sem benefício real no escopo atual.

## Consequências

### Positivas
- Baixa latência na cotação (chamadas em memória, sem serialização/rede entre módulos).
- Deploy, testes automatizados e depuração muito mais simples para os 4 integrantes.
- Transações consistentes dentro de uma única unidade de execução.

### Negativas
- Não permite escalar módulos individualmente (toda a aplicação escala como unidade única).
- Exige disciplina nas revisões de PR para evitar acoplamento indevido entre camadas e módulos internos.
