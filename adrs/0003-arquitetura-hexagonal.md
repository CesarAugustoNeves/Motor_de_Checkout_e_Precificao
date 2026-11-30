# ADR-0003: Organização interna em arquitetura hexagonal (domain / application / infrastructure / api)

- **Status:** Aceito
- **Responsável:** Enryco Sucoski Martins
- **PRs relacionados:** #1 (`chore/setup-repo`, estrutura de pastas), #2 e #5 (domínio: `Dinheiro`, exceções, entidades e portas), #6 (`feat/strategy-frete`) e #7 (`feat/chain-descontos`)
- **Relacionado a:** ADR-0001 (Monolito Modular, estilo macro)

## Contexto

O ADR-0001 define o estilo macro: um **Monolito Modular**. Falta definir como organizar o código *dentro* do
módulo. O sistema tem regras de negócio que mudam com frequência (frete, descontos, ciclo de vida do pedido) e
infraestrutura que **vai mudar durante o projeto**: o armazenamento começa em memória (ADR-0002) e passa a
SQLite (ADR-0006); o gateway de pagamento é um cliente legado com contrato incompatível; a API REST é FastAPI.

Se as regras de negócio importarem FastAPI, Pydantic ou `sqlite3`, cada troca de infraestrutura obriga a mexer
nas regras e a retestá-las, e testar uma regra de frete passa a exigir subir banco ou servidor.

## Decisão

Adotar **arquitetura hexagonal (ports & adapters)**, com quatro pastas em `src/checkout/`:

| Pasta | Papel | Pode importar |
|---|---|---|
| `domain/` | Regras de negócio puras e **portas** (`Protocol`). Hoje: `dinheiro.py` (`Dinheiro`), `modelos.py` (entidades), `excecoes.py` (erros de domínio), `portas.py` (contratos), `estado_pedido.py` (ciclo de vida do pedido), `frete.py` (estratégias de frete) e `desconto.py` (cadeia de descontos) | apenas a biblioteca padrão e o próprio `domain/` |
| `application/` | Casos de uso (`CotarCarrinhoUseCase`, `FinalizarCheckoutUseCase`) que orquestram o domínio por meio das portas | `domain/` |
| `infrastructure/` | **Adaptadores**: repositórios (memória, SQLite), gateway de pagamento, resiliência, logging | `domain/` (implementa as portas) |
| `api/` | Entrada HTTP (FastAPI): rotas, schemas, tradução de erros | `application/`, `domain/` |

A regra de dependência aponta sempre para dentro: `api` e `infrastructure` dependem de `domain`/`application`,
nunca o contrário. As portas ficam em `domain/portas.py`.

**Verificação objetiva** (também parte do DoD): nenhum arquivo de `domain/` importa `fastapi`, `pydantic` ou
`sqlite3`:

```bash
grep -rnE "^(import|from) (fastapi|pydantic|sqlite3)" src/checkout/domain/ || echo "domínio limpo"
```

## Alternativas consideradas

1. **MVC acoplado.** Controller chama Model que acessa o banco direto. É simples no começo, mas as regras
   ficam misturadas com HTTP e persistência: não dá para trocar memória por SQLite sem editar regras, e
   testar frete exige a camada web.
2. **Camadas tradicionais (apresentação → negócio → dados).** Separa responsabilidades, mas a camada de negócio
   depende da de dados, então o domínio conhece o banco. Trocar o armazenamento propaga mudança para cima.

## Consequências

**Positivas**

- Trocar o repositório em memória pelo repositório SQLite não exige mudar nenhum caso de uso (ADR-0006).
- Regras de frete e desconto são testadas só com objetos Python, sem banco nem servidor, e rodam rápido no CI
  (`tests/domain/test_frete.py` e `tests/domain/test_desconto.py`).
- Os quatro integrantes trabalham em paralelo, cada um em uma pasta, porque as portas já fixam os contratos.

**Negativas / custo assumido**

- Mais arquivos e indireção: toda dependência externa precisa de uma porta e de um adaptador, mesmo quando só
  existe uma implementação.
- Exige disciplina: nada impede tecnicamente um `import sqlite3` em `domain/`, então a regra depende de revisão
  de PR e da verificação acima.

## Evidência no código

- Estrutura de pastas em `src/checkout/` (`domain/`, `application/`, `infrastructure/`, `api/`):
  https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/tree/76865aeca5141bc2908e7cdd4c47faad458354f5/src/checkout
- Portas (`Protocol`) em `domain/portas.py`:
  https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/76865aeca5141bc2908e7cdd4c47faad458354f5/src/checkout/domain/portas.py
- Estratégia de frete dependendo só de `Dinheiro`, das exceções e da porta `ShippingStrategy` (nenhum import de `fastapi`, `pydantic` ou `sqlite3`):
  https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/76865aeca5141bc2908e7cdd4c47faad458354f5/src/checkout/domain/frete.py#L3-L11
- `EstrategiaLimiteFreteGratis` recebendo a estratégia padrão pelo construtor, como porta:
  https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/76865aeca5141bc2908e7cdd4c47faad458354f5/src/checkout/domain/frete.py#L69-L82
- Cadeia de descontos montada a partir de dependências recebidas por parâmetro (`cupons`, `taxa_maxima`):
  https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/76865aeca5141bc2908e7cdd4c47faad458354f5/src/checkout/domain/desconto.py#L138-L147