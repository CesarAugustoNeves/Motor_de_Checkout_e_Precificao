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
        nome = "Desconto progressivo por quantidade"
        return (*aplicados, DescontoAplicado(nome, valor))
```

- **Permalink:** [`src/checkout/domain/desconto.py` (L75-L93)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/<HASH>/src/checkout/domain/desconto.py#L75-L93)
- **Efeito no código:** cada elo da cadeia de descontos tem uma única regra. `ManipuladorDescontoProgressivo` só decide "mais de N itens ganha X%"; cupom e teto são outras classes (`ManipuladorDescontoCupom`, `ManipuladorTetoDesconto`). Mudar a regra do cupom não toca na regra por quantidade nem no teto, e cada uma é testada isoladamente em `tests/domain/test_desconto.py`.

---

## O — Open/Closed Principle (OCP)

**Onde aparece:** `src/checkout/domain/frete.py` (`RegistroEstrategiaFrete`) e `src/checkout/domain/desconto.py` (`ManipuladorDesconto`).

**Frete:** uma modalidade nova é uma classe nova + uma chamada a `registrar`; o registro não muda.

```python
    def registrar(self, modalidade: str, estrategia: ShippingStrategy) -> None:
        self._estrategias[_normalizar(modalidade)] = estrategia
```

- **Permalink:** [`src/checkout/domain/frete.py` (L108-L109)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/<HASH>/src/checkout/domain/frete.py#L108-L109)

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

- **Permalink:** [`tests/domain/test_frete.py` (L118-L132)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/<HASH>/tests/domain/test_frete.py#L118-L132)

**Descontos:** um elo novo é uma subclasse de `ManipuladorDesconto` encadeada com `definir_proximo`; a cadeia existente não muda.

```python
    def definir_proximo(self, manipulador: ManipuladorDesconto) -> ManipuladorDesconto:
        """Encadeia o próximo elo e o devolve, permitindo encadear chamadas."""
        self._proximo = manipulador
        return manipulador
```

- **Permalink:** [`src/checkout/domain/desconto.py` (L53-L56)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/<HASH>/src/checkout/domain/desconto.py#L53-L56)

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

- **Permalink:** [`tests/domain/test_desconto.py` (L140-L152)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/<HASH>/tests/domain/test_desconto.py#L140-L152)

- **Efeito no código:** novas modalidades de frete e novas regras de desconto entram por extensão. Sem esse desenho, o cálculo teria um `if/elif` por modalidade (`pac`, `sedex`, ...) e cada novidade exigiria editar, e arriscar quebrar, as regras que já funcionavam.

---

## L — Liskov Substitution Principle (LSP)

**Onde aparece:** `src/checkout/domain/frete.py`, nas implementações da porta `ShippingStrategy` (`EstrategiaFretePac`, `EstrategiaFreteSedex`, `EstrategiaRetiradaLoja` e `EstrategiaLimiteFreteGratis`). Esta última pode ser usada onde qualquer estratégia é esperada, inclusive embrulhando outra:

```python
class EstrategiaLimiteFreteGratis:
    """Frete grátis a partir de um subtotal mínimo; abaixo dele, delega.

    Compõe outra estratégia em vez de herdar dela, então funciona com
    qualquer modalidade paga (PAC, Sedex, ...).
    """

    def __init__(
        self,
        estrategia_padrao: ShippingStrategy,
        subtotal_minimo: Dinheiro = SUBTOTAL_MINIMO_FRETE_GRATIS,
    ) -> None:
        self._estrategia_padrao = estrategia_padrao
        self._subtotal_minimo = subtotal_minimo

    def calcular(
        self, itens: Sequence[CartItem], subtotal: Dinheiro, distancia_km: Decimal
    ) -> Dinheiro:
        if subtotal >= self._subtotal_minimo:
            return Dinheiro.zero()
        return self._estrategia_padrao.calcular(itens, subtotal, distancia_km)
```

- **Permalink:** [`src/checkout/domain/frete.py` (L69-L89)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/<HASH>/src/checkout/domain/frete.py#L69-L89)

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

- **Permalink:** [`tests/domain/test_frete.py` (L81-L92)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/<HASH>/tests/domain/test_frete.py#L81-L92)

- **Efeito no código:** toda estratégia devolve `Dinheiro` não negativo e não altera o carrinho recebido (há outro teste para carrinho vazio). O código que usa o registro trata todas do mesmo jeito, sem `isinstance` nem tratamento especial para a retirada na loja ou o frete grátis.

---

## I — Interface Segregation Principle (ISP)

- **Status:** `[PENDENTE — colar o trecho de portas.py com as interfaces (Protocol) e o permalink, após o merge de feat/persistencia-sqlite]`
- **Parte do Integrante 2:** as estratégias de frete só dependem do método `calcular` da porta `ShippingStrategy`; `EstrategiaLimiteFreteGratis` não precisa conhecer persistência, pagamento ou descontos:

```python
    def calcular(
        self, itens: Sequence[CartItem], subtotal: Dinheiro, distancia_km: Decimal
    ) -> Dinheiro:
        if subtotal >= self._subtotal_minimo:
            return Dinheiro.zero()
        return self._estrategia_padrao.calcular(itens, subtotal, distancia_km)
```

- **Permalink:** [`src/checkout/domain/frete.py` (L84-L89)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/<HASH>/src/checkout/domain/frete.py#L84-L89)

- **Onde aparecerá o restante:** `src/checkout/domain/portas.py`, com portas pequenas e separadas (frete, desconto, repositório de pedidos, gateway de pagamento) em vez de uma interface única.
- **Efeito esperado:** cada adaptador implementa só os métodos de que participa, e os *fakes* de teste ficam enxutos.

---

## D — Dependency Inversion Principle (DIP)

**Onde aparece (parte do Integrante 2):** `src/checkout/domain/frete.py` e `src/checkout/domain/desconto.py`. `EstrategiaLimiteFreteGratis` recebe a estratégia de contingência pela porta `ShippingStrategy`, em vez de criar `EstrategiaFretePac` por conta própria:

```python
    def __init__(
        self,
        estrategia_padrao: ShippingStrategy,
        subtotal_minimo: Dinheiro = SUBTOTAL_MINIMO_FRETE_GRATIS,
    ) -> None:
        self._estrategia_padrao = estrategia_padrao
        self._subtotal_minimo = subtotal_minimo
```

- **Permalink:** [`src/checkout/domain/frete.py` (L76-L82)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/<HASH>/src/checkout/domain/frete.py#L76-L82)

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

- **Permalink:** [`src/checkout/domain/desconto.py` (L145-L154)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/<HASH>/src/checkout/domain/desconto.py#L145-L154)

- **Efeito no código:** qualquer estratégia que cumpra o contrato pode ser plugada no frete grátis (o teste `test_nova_modalidade_de_frete_e_adicionada_sem_alterar_codigo_existente` usa uma estratégia criada no próprio teste), e os testes montam cadeias com cupons e teto próprios sem alterar o código.
- **Status do restante:** `[PENDENTE — preencher após merge de feat/usecases-checkout e feat/persistencia-sqlite]`: `src/checkout/application/` dependendo das portas de repositório e de pagamento, permitindo trocar o repositório em memória pelo SQLite sem tocar nos casos de uso.

---

## Refatoração (Antes e Depois)

- **Status:** `[PENDENTE — vincular PR refactor/clean-code-precificacao na Onda 3 com diff de antes e depois]`