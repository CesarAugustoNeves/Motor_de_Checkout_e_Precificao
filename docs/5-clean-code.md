# 5. Clean Code

> **Responsável pela consolidação final:** Integrante 2 (atualizar com evidências adicionais e PR de refatoração na Onda 3).

---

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

### 4. Baixo acoplamento e alta coesão
- `src/checkout/domain/dinheiro.py` não depende de FastAPI, Pydantic nem SQLite.
- `[PENDENTE: adicionar permalink dos casos de uso e adaptadores após Onda 3]`

### 5. Comentários só para explicar o porquê
Não há comentários descrevendo o óbvio linha a linha; o único comentário técnico justifica uma decisão de convenção do projeto frente à regra `N818` do Ruff:

```python
class ErroDominio(Exception):  # noqa: N818 - projeto adota nomes de exceção em português
    """Classe base para violações de regras de negócio do domínio."""
```

- **Permalink:** [`src/checkout/domain/excecoes.py` (L4-L5)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/125dbcdce58732f130b5ffd3c162d303b2a0d8ee/src/checkout/domain/excecoes.py#L4-L5)

### 6. Tratamento de erro explícito
Erros de regra de negócio usam hierarquia dedicada (`ErroDominio`) em vez de retornar `None`, `-1` ou exceções genéricas:

- **Permalink:** [`src/checkout/domain/excecoes.py` (L1-L21)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/125dbcdce58732f130b5ffd3c162d303b2a0d8ee/src/checkout/domain/excecoes.py#L1-L21)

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

---

## Refatorações e Code Smells Eliminados (Refactoring Guru)

- **Status:** `[PENDENTE — documentar o code smell eliminado e o PR refactor/clean-code-precificacao na Onda 3]`
