# 4. Princípios SOLID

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

**Também aparece em:** `src/checkout/domain/desconto.py`

```python
class ManipuladorDescontoProgressivo(ManipuladorDesconto):
    """Desconto automático para carrinhos com mais de N itens."""

    def __init__(
        self,
        min_itens: int = MIN_ITENS_PROGRESSIVO,
        taxa: Decimal = TAXA_PROGRESSIVA,
    ) -> None:
        super().__init__()
        _garantir_taxa_valida(taxa)
        self._min_itens = min_itens
        self._taxa = taxa

    def _aplicar(self, contexto: ContextoDesconto, aplicados: Aplicados) -> Aplicados:
        if contexto.quantidade_total <= self._min_itens:
            return aplicados
        valor = self._valor_restante(contexto, aplicados) * self._taxa
        regra = "Desconto progressivo por quantidade"
        return (*aplicados, DescontoAplicado(regra, valor))
```

- **Permalink:** [`src/checkout/domain/desconto.py` (L68-L86)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/desconto.py#L68-L86)
- **Efeito no código:** cada elo da cadeia de descontos tem uma única regra. `ManipuladorDescontoProgressivo` só decide "mais de N itens ganha X%"; cupom e teto são outras classes (`ManipuladorDescontoCupom`, `ManipuladorTetoDesconto`). Mudar a regra do cupom não toca na regra por quantidade nem no teto, e cada uma é testada isoladamente em `tests/domain/test_desconto.py`.

---

## O — Open/Closed Principle (OCP)

**Onde aparece:** `src/checkout/domain/frete.py` (`RegistroEstrategiaFrete`) e `src/checkout/domain/desconto.py` (`ManipuladorDesconto`).

**Frete:** uma modalidade nova é uma classe nova + uma chamada a `registrar`; o registro não muda.

```python
    def registrar(self, modalidade: str, estrategia: EstrategiaFrete) -> None:
        self._estrategias[_normalizar(modalidade)] = estrategia
```

- **Permalink:** [`src/checkout/domain/frete.py` (L108-L109)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/frete.py#L108-L109)

O teste define uma estratégia nova *dentro do próprio teste* e a registra, sem tocar em nenhuma classe existente:

```python
def test_nova_modalidade_de_frete_e_adicionada_sem_alterar_codigo_existente():
    """OCP: uma classe nova + registrar; nada do motor precisa mudar."""

    class EstrategiaTarifaFixa:
        def calcular(
            self, itens: Sequence[CartItem], subtotal: Dinheiro, distancia_km: Decimal
        ) -> Dinheiro:
            return dinheiro("9.90")

    registro = registro_frete_padrao()
    registro.registrar("fixo", EstrategiaTarifaFixa())

    custo = registro.obter("fixo").calcular(criar_itens(), SUBTOTAL, DISTANCIA)
    assert custo == dinheiro("9.90")
    assert "fixo" in registro.modalidades
```

- **Permalink:** [`tests/domain/test_frete.py` (L118-L132)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/tests/domain/test_frete.py#L118-L132)

**Descontos:** um elo novo é uma subclasse de `ManipuladorDesconto` encadeada com `definir_proximo`; a cadeia existente não muda.

```python
    def definir_proximo(self, manipulador: ManipuladorDesconto) -> ManipuladorDesconto:
        """Encadeia o próximo elo e o devolve, permitindo encadear chamadas."""
        self._proximo = manipulador
        return manipulador
```

- **Permalink:** [`src/checkout/domain/desconto.py` (L48-L51)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/desconto.py#L48-L51)

```python
def test_novo_desconto_entra_com_uma_classe_sem_alterar_a_cadeia():
    """OCP: um elo novo é só uma subclasse encadeada com definir_proximo."""

    class AbatimentoFixo(ManipuladorDesconto):
        def _aplicar(self, contexto, aplicados):
            return (*aplicados, DescontoAplicado("Abatimento fixo", dinheiro("10.00")))

    inicio = ManipuladorDescontoProgressivo()
    inicio.definir_proximo(AbatimentoFixo()).definir_proximo(ManipuladorTetoDesconto())

    aplicados = inicio.tratar(contexto(quantidade=1))

    assert valores(aplicados) == [dinheiro("10.00")]
```

- **Permalink:** [`tests/domain/test_desconto.py` (L140-L152)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/tests/domain/test_desconto.py#L140-L152)

- **Efeito no código:** novas modalidades de frete e novas regras de desconto entram por extensão. Sem esse desenho, o cálculo teria um `if/elif` por modalidade (`pac`, `sedex`, ...) e cada novidade exigiria editar, e arriscar quebrar, as regras que já funcionavam.

---

## L — Liskov Substitution Principle (LSP)

**Onde aparece:** `src/checkout/domain/frete.py`, nas implementações da porta `EstrategiaFrete` (`EstrategiaFretePac`, `EstrategiaFreteSedex`, `EstrategiaRetiradaLoja` e `EstrategiaLimiteFreteGratis`). Esta última pode ser usada onde qualquer estratégia é esperada, inclusive embrulhando outra:

```python
class EstrategiaLimiteFreteGratis:
    """Frete grátis a partir de um subtotal mínimo; abaixo dele, delega.

    Compõe outra estratégia em vez de herdar dela, então funciona com
    qualquer modalidade paga (PAC, Sedex, ...).
    """

    def __init__(
        self,
        estrategia_padrao: EstrategiaFrete,
        subtotal_minimo: Dinheiro = SUBTOTAL_MINIMO_FRETE_GRATIS,
    ) -> None:
        self._estrategia_padrao = estrategia_padrao
        self._subtotal_minimo = subtotal_minimo

    def calcular(
        self, itens: Sequence[ItemCarrinho], subtotal: Dinheiro, distancia_km: Decimal
    ) -> Dinheiro:
        if subtotal >= self._subtotal_minimo:
            return Dinheiro.zero()
        return self._estrategia_padrao.calcular(itens, subtotal, distancia_km)
```

- **Permalink:** [`src/checkout/domain/frete.py` (L69-L89)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/frete.py#L69-L89)

Um único teste parametrizado executa as **mesmas** verificações para todas as modalidades registradas (`pac`, `sedex`, `retirada_loja`, `frete_gratis_pac`) e para três distâncias:

```python
@pytest.mark.parametrize("modalidade", sorted(registro_frete_padrao().modalidades))
@pytest.mark.parametrize("distancia", [Decimal("0"), Decimal("10"), Decimal("2500")])
def test_toda_estrategia_registrada_respeita_o_mesmo_contrato(modalidade, distancia):
    """LSP: qualquer estratégia é substituível sem exceções inesperadas."""
    itens = criar_itens()
    estrategia = registro_frete_padrao().obter(modalidade)

    custo = estrategia.calcular(itens, SUBTOTAL, distancia)

    assert isinstance(custo, Dinheiro)
    assert custo >= Dinheiro.zero()
    assert itens == criar_itens()  # não altera o carrinho recebido
```

- **Permalink:** [`tests/domain/test_frete.py` (L81-L92)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/tests/domain/test_frete.py#L81-L92)

- **Efeito no código:** toda estratégia devolve `Dinheiro` não negativo e não altera o carrinho recebido (há outro teste para carrinho vazio). O código que usa o registro trata todas do mesmo jeito, sem `isinstance` nem tratamento especial para a retirada na loja ou o frete grátis.

---

## I — Interface Segregation Principle (ISP)

**Onde aparece:** `src/checkout/domain/portas.py`. Cada necessidade do domínio tem a sua própria porta (`Protocol`), pequena e focada: frete (1 método), desconto (1), repositório de pedidos (3) e gateway de pagamento (2), em vez de uma interface única com tudo.

```python
@runtime_checkable
class EstrategiaFrete(Protocol):
    def calcular(
        self,
        itens: Sequence[ItemCarrinho],
        subtotal: Dinheiro,
        distancia_km: Decimal,
    ) -> Dinheiro: ...


ShippingStrategy = EstrategiaFrete


@runtime_checkable
class RegraDesconto(Protocol):
    def calcular_descontos(
        self,
        itens: Sequence[ItemCarrinho],
        subtotal: Dinheiro,
        cupom: str | None = None,
    ) -> list[DescontoAplicado]: ...


@runtime_checkable
class RepositorioPedido(Protocol):
    def salvar(self, pedido: Pedido) -> None: ...

    def buscar_por_id(self, pedido_id: str) -> Pedido | None: ...

    def listar_todos(self) -> list[Pedido]: ...


@runtime_checkable
class GatewayPagamento(Protocol):
    def cobrar(self, pedido_id: str, valor: Dinheiro) -> ResultadoPagamento: ...

    def estornar(self, transacao_id: str, valor: Dinheiro) -> ResultadoPagamento: ...
```

- **Permalink:** [`src/checkout/domain/portas.py` (L16-L52)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/portas.py#L16-L52)

- **Efeito no código:** quem calcula frete não precisa conhecer persistência nem pagamento, e vice-versa. `EstrategiaLimiteFreteGratis` só chama `calcular`, e o *fake* do teste de OCP implementa a porta inteira com um único método:

```python
    class EstrategiaTarifaFixa:
        def calcular(
            self, itens: Sequence[CartItem], subtotal: Dinheiro, distancia_km: Decimal
        ) -> Dinheiro:
            return dinheiro("9.90")
```

- **Permalink:** [`tests/domain/test_frete.py` (L121-L125)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/tests/domain/test_frete.py#L121-L125)

Se existisse uma interface única (`ServicoCheckout` com frete, desconto, repositório e pagamento), esse fake teria de implementar métodos que nunca usa, e cada adaptador seria forçado a conhecer assuntos que não são dele.

---

## D — Dependency Inversion Principle (DIP)

**Onde aparece (frete e descontos):** `src/checkout/domain/frete.py` e `src/checkout/domain/desconto.py`. `EstrategiaLimiteFreteGratis` recebe a estratégia de contingência pela porta `EstrategiaFrete`, em vez de criar `EstrategiaFretePac` por conta própria:

```python
    def __init__(
        self,
        estrategia_padrao: EstrategiaFrete,
        subtotal_minimo: Dinheiro = SUBTOTAL_MINIMO_FRETE_GRATIS,
    ) -> None:
        self._estrategia_padrao = estrategia_padrao
        self._subtotal_minimo = subtotal_minimo
```

- **Permalink:** [`src/checkout/domain/frete.py` (L76-L82)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/frete.py#L76-L82)

A cadeia de descontos também recebe suas configurações por parâmetro (`cupons`, `taxa_maxima`), e a montagem concreta fica concentrada em um único ponto:

```python
def montar_cadeia_padrao(
    cupons: Mapping[str, Decimal] = CUPONS_PADRAO,
    taxa_maxima: Decimal = TAXA_MAXIMA_DESCONTO,
) -> ManipuladorDesconto:
    """Monta: quantidade progressiva -> cupom -> teto máximo."""
    inicio = ManipuladorDescontoProgressivo()
    cupom = ManipuladorDescontoCupom(cupons)
    teto = ManipuladorTetoDesconto(taxa_maxima)
    inicio.definir_proximo(cupom).definir_proximo(teto)
    return inicio
```

- **Permalink:** [`src/checkout/domain/desconto.py` (L138-L147)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/desconto.py#L138-L147)

- **Efeito no código:** qualquer estratégia que cumpra a porta pode ser plugada no frete grátis (o teste `test_nova_modalidade_de_frete_e_adicionada_sem_alterar_codigo_existente` usa uma estratégia criada no próprio teste), e os testes montam cadeias com cupons e teto próprios sem alterar o código.
- **Status do restante:** `[PENDENTE — preencher após merge de feat/usecases-checkout e feat/persistencia-sqlite]`: `src/checkout/application/` dependendo de `RepositorioPedido` e `GatewayPagamento`, permitindo trocar o repositório em memória pelo SQLite sem tocar nos casos de uso.

---

## Refatoração (Antes e Depois)

- **PR:** #N (`refactor/clean-code-precificacao`)
- **Code smell (Refactoring Guru):** *Alternative Classes with Different Interfaces*. Existiam **duas** classes `DescontoAplicado` com o mesmo papel e campos diferentes (`regra` no domínio, `nome` na cadeia de descontos).

**Antes:** a classe do domínio e a cópia dentro da cadeia (commit `<HASH_ANTES>`, a `main` antes do PR):

```python
@dataclass(frozen=True, slots=True)
class DescontoAplicado:
    regra: str
    valor: Dinheiro

    def __post_init__(self) -> None:
        if not self.regra or not self.regra.strip():
            raise ErroValorInvalido("Nome da regra de desconto não pode ser vazio.")
        object.__setattr__(self, "regra", self.regra.strip())
```

- **Permalink:** [`src/checkout/domain/modelos.py` (L48-L56)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/<HASH_ANTES>/src/checkout/domain/modelos.py#L48-L56)

```python
@dataclass(frozen=True)
class DescontoAplicado:
    nome: str
    valor: Dinheiro
```

- **Permalink:** [`src/checkout/domain/desconto.py` (L29-L32)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/<HASH_ANTES>/src/checkout/domain/desconto.py#L29-L32)

**Depois:** a cadeia importa e usa a classe do domínio; a cópia foi removida e o campo `nome` virou `regra`:

```python
from checkout.domain.dinheiro import Dinheiro
from checkout.domain.excecoes import ErroValorInvalido
from checkout.domain.modelos import DescontoAplicado
```

- **Permalink:** [`src/checkout/domain/desconto.py` (L10-L12)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/desconto.py#L10-L12)

```python
    def _aplicar(self, contexto: ContextoDesconto, aplicados: Aplicados) -> Aplicados:
        if contexto.quantidade_total <= self._min_itens:
            return aplicados
        valor = self._valor_restante(contexto, aplicados) * self._taxa
        regra = "Desconto progressivo por quantidade"
        return (*aplicados, DescontoAplicado(regra, valor))
```

- **Permalink:** [`src/checkout/domain/desconto.py` (L81-L86)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/src/checkout/domain/desconto.py#L81-L86)

Teste que prova o efeito: a saída da cadeia é exatamente o tipo aceito por `ResultadoCotacao.descontos`.

```python
def test_cadeia_devolve_o_mesmo_tipo_de_desconto_usado_na_cotacao():
    """Refatoração: existe uma única classe DescontoAplicado, a do domínio."""
    aplicados = montar_cadeia_padrao().tratar(contexto(quantidade=6, cupom="VIP20"))

    assert all(type(desconto) is DescontoAplicado for desconto in aplicados)
    cotacao = ResultadoCotacao(
        subtotal=dinheiro("1000.00"),
        descontos=aplicados,
        total_descontos=total_desconto(aplicados),
        frete=Dinheiro.zero(),
        total=dinheiro("760.00"),
    )
    assert cotacao.descontos == aplicados
```

- **Permalink:** [`tests/domain/test_desconto.py` (L155-L167)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/dafcd63/tests/domain/test_desconto.py#L155-L167)

- **Efeito no código:** há uma única definição de `DescontoAplicado`. A saída da cadeia já serve como `ResultadoCotacao.descontos`, sem conversão entre dois tipos parecidos, e a validação do domínio (nome da regra não vazio) passa a valer também para os descontos da cadeia. O comportamento foi preservado: os testes anteriores continuam passando, mudando apenas `.nome` para `.regra`.