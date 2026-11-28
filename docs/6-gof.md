# 6. Padrões GoF

Utilizamos o catálogo do **Refactoring Guru** como referência. Aplicamos **4 padrões** que resolvem problemas concretos do domínio de checkout e precificação.

> **Responsável pela consolidação final:** Integrante 4 (com apoio dos Integrantes 2 e 3 após merge dos PRs da Onda 2).

---

## 1. Strategy (Comportamental)

- **Problema concreto:** O cálculo de frete varia radicalmente conforme a modalidade escolhida (`PAC`, `SEDEX`, `Retirada na loja`, `Frete Grátis` por valor mínimo). Concentrar todas as fórmulas em `if/elif` dentro do caso de uso dificulta testes isolados e quebra o OCP a cada nova transportadora.
- **Onde está no código:** `[PENDENTE — adicionar trecho + permalink após merge de feat/strategy-frete]`
- **Diagrama de classes (Mermaid):** `[PENDENTE — incorporar diagrams/gof-strategy.mmd]`
- **Benefício:** Cada modalidade fica isolada, testável de forma independente e extensível sem tocar no motor de cotação.
- **Custo:** Mais classes pequenas para gerenciar e necessidade de um mapeamento/seletor para escolher a estratégia a partir do nome vindo da API.

---

## 2. Chain of Responsibility (Comportamental)

- **Problema concreto:** Um carrinho pode receber múltiplos descontos em ordem específica (desconto progressivo por quantidade → cupom percentual → teto máximo de 30% para proteger margem). Regras acopladas num único bloco tornam difícil reordenar, ativar/desativar ou auditar quanto cada desconto reduziu.
- **Onde está no código:** `[PENDENTE — adicionar trecho + permalink após merge de feat/chain-descontos]`
- **Diagrama de classes (Mermaid):** `[PENDENTE — incorporar diagrams/gof-chain.mmd]`
- **Benefício:** Pipeline composável, fácil de estender e com breakdown transparente de cada etapa de desconto.
- **Custo:** Um nível extra de indireção; a ordem de encadeamento dos handlers passa a ser crítica e precisa estar coberta por testes.

---

## 3. State (Comportamental)

- **Problema concreto:** Um pedido possui transições rígidas (`RASCUNHO` → `AGUARDANDO_PAGAMENTO` → `PAGO` → `ESTORNADO`, além de `CANCELADO` em estados pré-pagamento). Controlar todas as combinações com condicionais espalhadas aumenta o risco de transições inválidas (ex.: pagar um pedido já cancelado).
- **Onde está no código:** `[PENDENTE — adicionar trecho + permalink após merge de feat/state-pedido]`
- **Diagrama de classes (Mermaid):** `[PENDENTE — incorporar diagrams/gof-state.mmd]`
- **Benefício:** Cada estado declara explicitamente o que aceita e o que rejeita, eliminando `if/elif` duplicados.
- **Custo:** Aumento no número de classes de estado (uma por status do ciclo de vida).

---

## 4. Adapter (Estrutural)

- **Problema concreto:** O gateway de pagamento externo simulado (`LegacyPaymentClient`) possui um contrato incompatível com o nosso domínio (exige dicionário legado e valores inteiros em centavos, retornando códigos proprietários). Acoplar o domínio a esse contrato contaminaria o núcleo.
- **Onde está no código:** `[PENDENTE — adicionar trecho + permalink após merge de feat/adapter-pagamento-resiliencia]`
- **Diagrama de classes (Mermaid):** `[PENDENTE — incorporar diagrams/gof-adapter.mmd]`
- **Benefício:** Isola a tradução de contrato em uma única classe (`LegacyPaymentAdapter`) que implementa a porta `GatewayPagamento`.
- **Custo:** Camada extra de tradução entre objetos do domínio (`Dinheiro`) e payload externo.
