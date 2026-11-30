# 5. Clean Code

## Práticas Aplicadas no Código

### 1. Nomes claros
As classes, métodos e variáveis usam vocabulário direto do domínio em português (decisão reforçada em revisão do PR #2), eliminando siglas ambíguas:

```python
    @classmethod
    def de_centavos(cls, centavos: int, moeda: str = "BRL") -> Dinheiro:
        """Constrói Dinheiro a partir de um inteiro em centavos."""
        if isinstance(centavos, bool) or not isinstance(centavos, int):
            raise ErroValorInvalido("Centavos devem ser informados como inteiro.")
        return cls(Decimal(centavos) / Decimal(100), moeda)
```

- **Permalink:** [`src/checkout/domain/dinheiro.py` (L51-L56)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/125dbcdce58732f130b5ffd3c162d303b2a0d8ee/src/checkout/domain/dinheiro.py#L51-L56)

**No frete:** nomes que dizem a intenção (`_garantir_distancia_valida`, `_peso_total_kg`, `EstrategiaLimiteFreteGratis`):

```python
def _peso_total_kg(itens: Iterable[ItemCarrinho]) -> Decimal:
    return sum((item.weight_kg * item.quantity for item in itens), Decimal("0"))


def _garantir_distancia_valida(distancia_km: Decimal) -> None:
    if distancia_km < 0:
        raise ErroValorInvalido("A distância de entrega não pode ser negativa.")
```

- **Permalink:** [`src/checkout/domain/frete.py` (L20-L26)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/frete.py#L20-L26)


### 2. Funções pequenas, com uma responsabilidade e poucos parâmetros
Cada operação monetária faz uma única tarefa com 1 parâmetro, mantendo a complexidade ciclomática abaixo do teto `max-complexity = 10` exigido pelo Ruff:

```python
    def percentual(self, porcentagem: int | Decimal) -> Dinheiro:
        """Calcula uma porcentagem (0 a 100) do valor monetário."""
        if isinstance(porcentagem, bool | float):
            raise ErroValorInvalido("Use int ou Decimal para informar o percentual.")
        porcentagem_decimal = Decimal(porcentagem)
        if porcentagem_decimal < Decimal("0") or porcentagem_decimal > Decimal("100"):
            raise ErroValorInvalido("Percentual deve estar entre 0 e 100.")
        return Dinheiro((self.valor * porcentagem_decimal) / Decimal("100"), self.moeda)
```

- **Permalink:** [`src/checkout/domain/dinheiro.py` (L86-L93)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/125dbcdce58732f130b5ffd3c162d303b2a0d8ee/src/checkout/domain/dinheiro.py#L86-L93)

**No frete:** a fórmula de PAC e Sedex cabe em poucas linhas, sem ramificações, e delega a validação a uma função própria:

```python
    def calcular(
        self, itens: Sequence[ItemCarrinho], subtotal: Dinheiro, distancia_km: Decimal
    ) -> Dinheiro:
        _garantir_distancia_valida(distancia_km)
        valor_peso = self.valor_por_kg * _peso_total_kg(itens)
        valor_distancia = self.valor_por_km * distancia_km
        return self.tarifa_base + valor_peso + valor_distancia
```

- **Permalink:** [`src/checkout/domain/frete.py` (L39-L45)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/frete.py#L39-L45)


### 3. Ausência de duplicação relevante
A checagem de compatibilidade de moedas foi centralizada no método auxiliar `_garantir_mesma_moeda`, reutilizado por `__add__`, `__sub__` e `menor_entre`:

```python
    def _garantir_mesma_moeda(self, outro: Dinheiro) -> None:
        if self.moeda != outro.moeda:
            raise ErroMoedaDiferente(
                f"Não é possível operar moedas diferentes: {self.moeda} e {outro.moeda}."
            )
```

- **Permalink:** [`src/checkout/domain/dinheiro.py` (L62-L66)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/125dbcdce58732f130b5ffd3c162d303b2a0d8ee/src/checkout/domain/dinheiro.py#L62-L66)

**No frete:** a fórmula "tarifa base + valor por kg + valor por km" existe uma única vez, em `_FretePesoDistancia`; PAC e Sedex só declaram as tarifas:

```python
    tarifa_base: Dinheiro
    valor_por_kg: Dinheiro
    valor_por_km: Dinheiro

    def calcular(
        self, itens: Sequence[ItemCarrinho], subtotal: Dinheiro, distancia_km: Decimal
    ) -> Dinheiro:
        _garantir_distancia_valida(distancia_km)
        valor_peso = self.valor_por_kg * _peso_total_kg(itens)
        valor_distancia = self.valor_por_km * distancia_km
        return self.tarifa_base + valor_peso + valor_distancia
```

- **Permalink:** [`src/checkout/domain/frete.py` (L35-L45)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/frete.py#L35-L45)

```python
class EstrategiaFretePac(_FretePesoDistancia):
    tarifa_base = Dinheiro(Decimal("12.00"))
    valor_por_kg = Dinheiro(Decimal("2.50"))
    valor_por_km = Dinheiro(Decimal("0.01"))


class EstrategiaFreteSedex(_FretePesoDistancia):
    tarifa_base = Dinheiro(Decimal("25.00"))
    valor_por_kg = Dinheiro(Decimal("4.00"))
    valor_por_km = Dinheiro(Decimal("0.03"))
```

- **Permalink:** [`src/checkout/domain/frete.py` (L48-L57)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/frete.py#L48-L57)


### 4. Baixo acoplamento e alta coesão
- `src/checkout/domain/dinheiro.py` não depende de FastAPI, Pydantic nem SQLite.
- `src/checkout/domain/frete.py` importa só a biblioteca padrão e módulos do próprio domínio (`dinheiro`, `excecoes`, `modelos`, `portas`):

```python
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from decimal import Decimal

from checkout.domain.dinheiro import Dinheiro
from checkout.domain.excecoes import ErroValorInvalido
from checkout.domain.modelos import ItemCarrinho
from checkout.domain.portas import EstrategiaFrete
```

- **Permalink:** [`src/checkout/domain/frete.py` (L3-L11)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/frete.py#L3-L11)

Verificação:

```bash
grep -rnE "^(import|from) (fastapi|pydantic|sqlite3)" src/checkout/domain/ || echo "domínio limpo"
```

- `[PENDENTE: adicionar permalink dos casos de uso e adaptadores após Onda 3]`

### 5. Comentários só para explicar o porquê
Não há comentários descrevendo o óbvio linha a linha; o único comentário técnico justifica uma decisão de convenção do projeto frente à regra `N818` do Ruff:

```python
class ErroDominio(Exception):  # noqa: N818 - projeto adota nomes de exceção em português
    """Classe base para violações de regras de negócio do domínio."""
```

- **Permalink:** [`src/checkout/domain/excecoes.py` (L4-L5)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/125dbcdce58732f130b5ffd3c162d303b2a0d8ee/src/checkout/domain/excecoes.py#L4-L5)

**No desconto:** o comentário explica uma decisão de negócio, não o que o código faz:

```python
    def _aplicar(self, contexto: ContextoDesconto, aplicados: Aplicados) -> Aplicados:
        # Cupom desconhecido não derruba o checkout: apenas não gera desconto.
        codigo = (contexto.codigo_cupom or "").strip().upper()
        taxa = self._cupons.get(codigo)
        if taxa is None:
            return aplicados
```

- **Permalink:** [`src/checkout/domain/desconto.py` (L98-L103)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/desconto.py#L98-L103)


### 6. Tratamento de erro explícito
Erros de regra de negócio usam hierarquia dedicada (`ErroDominio`) em vez de retornar `None`, `-1` ou exceções genéricas:

- **Permalink:** [`src/checkout/domain/excecoes.py` (L1-L21)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/125dbcdce58732f130b5ffd3c162d303b2a0d8ee/src/checkout/domain/excecoes.py#L1-L21)

**No frete:** modalidade desconhecida e distância negativa viram exceções nomeadas, com mensagem útil (a primeira lista as opções válidas):

```python
    def obter(self, modalidade: str) -> EstrategiaFrete:
        try:
            return self._estrategias[_normalizar(modalidade)]
        except KeyError:
            disponiveis = ", ".join(sorted(self._estrategias))
            raise ModalidadeFreteDesconhecidaError(
                f"Modalidade de frete '{modalidade}' desconhecida. Disponíveis: {disponiveis}."
            ) from None
```

- **Permalink:** [`src/checkout/domain/frete.py` (L111-L118)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/frete.py#L111-L118)

```python
def _garantir_distancia_valida(distancia_km: Decimal) -> None:
    if distancia_km < 0:
        raise ErroValorInvalido("A distância de entrega não pode ser negativa.")
```

- **Permalink:** [`src/checkout/domain/frete.py` (L24-L26)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/frete.py#L24-L26)


---

## Linter, Formatador e Testes Automatizados

- **Ferramenta:** **Ruff** (`ruff check .` e `ruff format --check .`) configurado em [`pyproject.toml` (L27-L51)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/125dbcdce58732f130b5ffd3c162d303b2a0d8ee/pyproject.toml#L27-L51).
- **Regras ligadas:** `E` (pycodestyle), `W` (warnings), `F` (pyflakes), `I` (isort), `N` (pep8-naming), `UP` (pyupgrade), `B` (flake8-bugbear), `SIM` (flake8-simplify) e `C90` (complexidade ciclomática máxima 10).
- **CI no GitHub Actions:** [`.github/workflows/ci.yml` (L1-L36)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/125dbcdce58732f130b5ffd3c162d303b2a0d8ee/.github/workflows/ci.yml#L1-L36) executa linter, formatador e testes em todo PR para a `main`.
- **Testes automatizados (`pytest`):**
  ```bash
  ruff check .
  ruff format --check .
  pytest
  ```
  Atualmente cobrem normalização monetária, arredondamento bancário, rejeição de `float`/negativos/moedas divergentes e operações em [`tests/domain/test_dinheiro.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/125dbcdce58732f130b5ffd3c162d303b2a0d8ee/tests/domain/test_dinheiro.py#L1-L67).

- **Testes do frete e dos descontos:** cobrem as quatro modalidades, a fronteira do frete grátis (R$ 199,99 e R$ 200,00), distância negativa, modalidade desconhecida, a composição e a ordem da cadeia de descontos, o teto de 30% e a regra de que o desconto total nunca passa do teto nem do subtotal, em [`tests/domain/test_frete.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/tests/domain/test_frete.py#L1-L137) e [`tests/domain/test_desconto.py`](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/tests/domain/test_desconto.py#L1-L167).

---

## Refatorações e Code Smells Eliminados (Refactoring Guru)

- **PR:** #N (`refactor/clean-code-precificacao`)

| Code smell | Técnica aplicada | Onde |
|---|---|---|
| Alternative Classes with Different Interfaces (duas classes `DescontoAplicado` com o mesmo papel e campos diferentes, `regra` e `nome`) | Remover a classe duplicada e reutilizar a do domínio; renomear `nome` para `regra` | `desconto.py` passou a importar `DescontoAplicado` de `modelos.py` |

**Antes** (a cópia dentro da cadeia, commit `<HASH_ANTES>`):

```python
@dataclass(frozen=True)
class DescontoAplicado:
    nome: str
    valor: Dinheiro
```

- **Permalink:** [`src/checkout/domain/desconto.py` (L29-L32)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/<HASH_ANTES>/src/checkout/domain/desconto.py#L29-L32)

**Depois** (a cadeia usa a classe do domínio):

```python
from checkout.domain.dinheiro import Dinheiro
from checkout.domain.excecoes import ErroValorInvalido
from checkout.domain.modelos import DescontoAplicado
```

- **Permalink:** [`src/checkout/domain/desconto.py` (L10-L12)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/desconto.py#L10-L12)

O diff completo, o teste que prova o efeito e a justificativa SOLID estão em [`docs/4-solid.md`](4-solid.md#refatoração-antes-e-depois).