# ADR-0001: Adoção de Monolito Modular como Estilo Arquitetural Macro

- **Status:** Aceito
- **Data:** 2026-11-30
- **Responsável:** Cesar Augusto Neves
- **PRs que implementaram:**
  - [PR #1 — setup inicial e estrutura modular](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/1)
  - [PR #5 — entidades de domínio e portas Protocol](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/5)
  - [PR #13 — casos de uso de cotação e checkout](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/13)

## Contexto

O Motor de Checkout e Precificação é desenvolvido por uma equipe de 4 integrantes com domínio fortemente coeso: cotação de carrinho, cadeia de descontos, cálculo de frete, máquina de estados do pedido, pagamento e persistência. Precisamos definir o estilo arquitetural macro equilibrando manutenibilidade, baixa latência na cotação e simplicidade operacional.

## Decisão

Adotar o estilo arquitetural **Monolito Modular**: todos os módulos do sistema executam em uma única unidade de implantação (processo Python/FastAPI), mas organizados com fronteiras explícitas em [`src/checkout/`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/tree/02e8448137529a24012b8f9f8e5b90d612c4ebb6/src/checkout) (`domain/`, `application/`, `infrastructure/` e `api/`), comunicando-se via chamadas em processo e contratos `Protocol` em [`portas.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/02e8448137529a24012b8f9f8e5b90d612c4ebb6/src/checkout/domain/portas.py#L1-L52).

## Alternativas Consideradas

1. **Microsserviços (descartada):** Separar precificação, frete, pedidos e pagamento em serviços independentes adicionaria latência de rede em cada cotação, contratos distribuídos, Sagas para consistência transacional e custo operacional desproporcional para um time de 4 pessoas.
2. **Arquitetura Orientada a Eventos pura (descartada):** O fluxo central de cotação e finalização de checkout exige resposta síncrona imediata ao consumidor da API; consistência eventual aumentaria a complexidade sem ganho real no escopo atual.

## Consequências

### Positivas
- Baixa latência na cotação (chamadas diretas em memória, sem serialização de rede entre módulos).
- Deploy, depuração e suíte de testes automatizados (atualmente >140 testes rodando em menos de 1 segundo) muito mais simples.
- Consistência transacional direta dentro da mesma unidade de execução.

### Negativas
- Não permite escalar módulos individualmente (a aplicação escala como unidade única).
- Exige disciplina nas revisões de PR para preservar as fronteiras entre camadas e evitar acoplamento acidental.
