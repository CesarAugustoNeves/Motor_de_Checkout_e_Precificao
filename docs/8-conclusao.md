# 8. Conclusão

## O que funcionou

- **Trocar memória por SQLite sem mexer nos casos de uso:** a persistência começou em memória ([ADR-0002](../adrs/0002-armazenamento-em-memoria.md), [PR #8](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/8)) e evoluiu para SQLite ([ADR-0006](../adrs/0006-persistencia-sqlite.md), [PR #15](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/15)). Como `FinalizarCheckoutUseCase` depende apenas da porta `RepositorioPedido`, o PR #15 não alterou nenhuma linha de `application/` nem de `domain/` — provando na prática a Arquitetura Hexagonal e o DIP.
- **Substituir um ADR em vez de reescrevê-lo:** o `ADR-0002` recebeu o status *"Substituído pelo ADR-0006"*, preservando no histórico tanto a decisão original quanto o motivo técnico da evolução.
- **Padrão State com cobertura exaustiva de transições:** os testes do `CicloVidaPedido` ([PR #3](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/3)) cobrem todas as 20 combinações de estado e ação (5 permitidas e 15 proibidas), garantindo que nenhuma transição inválida passe silenciosamente.
- **`Dinheiro` com `Decimal` e persistência em centavos:** manter o Value Object `Dinheiro` no domínio ([ADR-0005](../adrs/0005-precisao-monetaria-decimal.md)) e gravar centavos inteiros no SQLite preservou a precisão exata em toda a ponta a ponta.
- **Revisões reais de PR e CI com Ruff + pytest:** as revisões entre integrantes capturaram melhorias concretas — como a padronização do domínio para português no [PR #2](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/2), a unificação do `DescontoAplicado` duplicado no [PR #12](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/12) e ajustes de pasta/formatação antes de entrar na `main`.

## O que não funcionou

- **`Pedido` guarda o status como texto solto (`str`):** o padrão State ([PR #3](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/3)) foi implementado antes da entidade `Pedido` ([PR #5](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/5)), e os dois ficaram separados — apenas o caso de uso passa pelo `CicloVidaPedido`. Nada impede outro código de alterar `pedido.status` diretamente.
- **Dependência em cadeia entre PRs iniciais:** módulos como frete e persistência precisaram aguardar o PR de entidades e portas (`modelos.py` e `portas.py`) entrar na `main` ou exigir aliases de compatibilidade.
- **Números de PR escritos nos ADRs antes da abertura do PR:** com vários integrantes abrindo PRs em paralelo, a numeração mudou e foi necessário ajustar links nos ADRs posteriormente.
- **Edição de arquivos soltos pelo editor web do GitHub:** abrir múltiplos PRs `patch-*` pelo navegador gerou arquivos em pastas incorretas e falhas de formatação no Ruff até o fluxo ser unificado via branch local.

## O que faríamos diferente

- **Encapsular o `CicloVidaPedido` dentro de `Pedido`:** expor métodos de domínio como `pedido.confirmar_pagamento()` e `pedido.cancelar()`, deixando `pedido.status` somente leitura para impedir que qualquer trecho de código burle as transições permitidas.
- **Definir `portas.py` e `modelos.py` no primeiro dia com todo o grupo:** fechar os contratos e o idioma dos identificadores (100% português) antes de dividir as branches evitaria aliases de compatibilidade (`CartItem`, `ShippingStrategy`) e bloqueios entre PRs.
- **Abrir o PR primeiro e preencher o número no ADR num commit seguinte do mesmo PR:** evita retrabalho quando há PRs concorrentes.
- **Prever volume Docker junto com o SQLite desde o desenho inicial:** garantir que o arquivo `.db` fique em um volume montado para não perder dados ao recriar o contêiner.

---

## Referências

- **Livro da disciplina:** *(confirmar autor, título e ano exatos do livro-texto da disciplina antes da entrega final)*
- **Refactoring Guru — Padrões de Projeto (GoF):** Shvets, Alexander. *Design Patterns*. Refactoring.Guru. Disponível em: https://refactoring.guru/design-patterns
- **Refactoring Guru — Refatoração e Code Smells:** Shvets, Alexander. *Refactoring and Code Smells*. Refactoring.Guru. Disponível em: https://refactoring.guru/refactoring/smells
- **ISO/IEC 25010:2023:** *Systems and software engineering — Systems and software Quality Requirements and Evaluation (SQuaRE) — Product quality model*. ISO, 2023.
- **C4 Model:** Brown, Simon. *The C4 model for visualising software architecture*. Disponível em: https://c4model.com/
- **FastAPI:** Ramírez, Sebastián. *FastAPI Documentation*. Disponível em: https://fastapi.tiangolo.com/
- **Ruff:** Astral. *Ruff — An extremely fast Python linter and code formatter*. Disponível em: https://docs.astral.sh/ruff/
- **Conventional Commits:** *Conventional Commits 1.0.0*. Disponível em: https://www.conventionalcommits.org/
