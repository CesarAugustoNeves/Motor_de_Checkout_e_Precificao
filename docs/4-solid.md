# 4. Princípios SOLID

> **Regra de ouro:** Sem teoria — cada princípio abaixo aponta diretamente para o código do repositório e explica o problema concreto que resolveu ou evitou.
>
> **Responsável pela consolidação final:** Integrante 2 (após conclusão das Ondas 2 e 3).

---

## S — Single Responsibility Principle (SRP)

**Onde aparece:** `src/checkout/domain/dinheiro.py` e `src/checkout/domain/excecoes.py`

```python
@dataclass(frozen=True, slots=True)
class Dinheiro:
    valor: Decimal
    moeda: str = "BRL"

    def __post_init__(self) -> None:
        if isinstance(self.valor, bool | float):
            raise ErroValorInvalido(
                "Use Decimal, int ou str para construir Dinheiro; float não é permitido."
            )
        ...
```

- **Permalink:** [`src/checkout/domain/dinheiro.py` (L14-L44)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/125dbcdce58732f130b5ffd3c162d303b2a0d8ee/src/checkout/domain/dinheiro.py#L14-L44)
- **Efeito no código:** `Dinheiro` tem uma única responsabilidade — garantir aritmética e normalização monetária exatas. As regras de frete, descontos e persistência não precisam repetir validação de `Decimal`, arredondamento ou checagem de moeda.

---

## O — Open/Closed Principle (OCP)

- **Status:** `[PENDENTE — preencher após merge de feat/strategy-frete e feat/chain-descontos]`
- **Onde aparecerá:** `src/checkout/domain/frete.py` (`EstrategiaFrete`) e `src/checkout/domain/descontos.py` (`RegraDesconto`).
- **Efeito esperado:** Novas modalidades de frete ou descontos entram por extensão (novas classes), sem editar o motor de cálculo.

---

## L — Liskov Substitution Principle (LSP)

- **Status:** `[PENDENTE — preencher após merge de feat/strategy-frete]`
- **Onde aparecerá:** Implementações concretas de `EstrategiaFrete` (`FretePac`, `FreteSedex`, `RetiradaLoja`, `FreteGratis`) validadas por testes parametrizados de contrato.
- **Efeito esperado:** Qualquer estratégia pode ser substituída no caso de uso sem quebrar invariantes (ex.: nunca retornar valor negativo ou lançar erro inesperado de tipo).

---

## I — Interface Segregation Principle (ISP)

- **Status:** `[PENDENTE — preencher após merge de feat/dominio-modelos-portas e feat/persistencia-sqlite]`
- **Onde aparecerá:** `src/checkout/domain/portas.py` — interfaces (`Protocol`) pequenas e focadas (`EstrategiaFrete`, `RegraDesconto`, `RepositorioPedido`, `GatewayPagamento`) em vez de uma interface genérica única.
- **Efeito esperado:** Cada adaptador implementa apenas os métodos de que realmente participa, facilitando testes com *fakes* enxutos.

---

## D — Dependency Inversion Principle (DIP)

- **Status:** `[PENDENTE — preencher após merge de feat/usecases-checkout e feat/persistencia-sqlite]`
- **Onde aparecerá:** `src/checkout/application/` dependendo de `RepositorioPedido` e `GatewayPagamento` (`Protocol`), permitindo trocar `RepositorioMemoria` por `RepositorioSQLite` sem tocar nos casos de uso.
- **Efeito esperado:** Domínio e casos de uso desacoplados da infraestrutura, testáveis em milissegundos sem banco ou rede.

---

## Refatoração (Antes e Depois)

- **Status:** `[PENDENTE — vincular PR refactor/clean-code-precificacao na Onda 3 com diff de antes e depois]`
