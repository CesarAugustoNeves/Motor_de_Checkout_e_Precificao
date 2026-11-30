# 7. Padrões Transversais (Capítulo 18)

Aplicamos dois padrões transversais do Capítulo 18 no código do Motor de Checkout e Precificação: **Resiliência (18.4)** na comunicação com o gateway externo e **Observabilidade (18.5)** na camada HTTP da API.

---

## 1. Resiliência — Timeout, Retry e Circuit Breaker (Seção 18.4)

### Por que este sistema precisa dele
O fluxo de checkout chama um gateway de pagamento externo sujeito a lentidão e falhas transitórias de rede. Sem **timeout**, uma chamada travada bloqueia workers da API; sem **retry com backoff**, oscilações momentâneas derrubam vendas válidas; sem **circuit breaker**, uma indisponibilidade prolongada causa falhas em cascata.

### Onde está no código
- [`src/checkout/infrastructure/gateways/resiliencia.py` (L119-L182)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/d1c0257b66c97e357f2d36b06ea5bfb75958342b/src/checkout/infrastructure/gateways/resiliencia.py#L119-L182) — `CircuitBreaker` (`FECHADO`, `ABERTO`, `MEIO_ABERTO`) e `ExecutorResiliente` combinando timeout, retry exponencial e circuit breaker.
- [`src/checkout/infrastructure/gateways/adaptador_pagamento.py` (L57-L71)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/d1c0257b66c97e357f2d36b06ea5bfb75958342b/src/checkout/infrastructure/gateways/adaptador_pagamento.py#L57-L71) — encapsulamento das chamadas ao gateway e tradução de erros para `ErroGatewayPagamento` (HTTP `503` na API).
- [`tests/infrastructure/test_pagamento_resiliencia.py` (L1-L176)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/d1c0257b66c97e357f2d36b06ea5bfb75958342b/tests/infrastructure/test_pagamento_resiliencia.py#L1-L176) — testes validando recuperação por retry, timeout e abertura/fechamento do circuito.

```python
class ExecutorResiliente:
    def executar(self, operacao: Callable[[], T]) -> T:
        self._circuit_breaker.verificar_disponibilidade()
        try:
            resultado = self._executar_com_retry(operacao)
        except self._excecoes_transitorias:
            self._circuit_breaker.registrar_falha()
            raise
        self._circuit_breaker.registrar_sucesso()
        return resultado
```

---

## 2. Observabilidade — Logs Estruturados e Health Check (Seção 18.5)

### Por que este sistema precisa dele
Em operações financeiras, quando uma cotação fica lenta ou um checkout retorna erro `409`/`503`, a equipe precisa correlacionar a requisição ponta a ponta e verificar imediatamente se a API e o banco SQLite estão saudáveis.

### Onde está no código
- **Logs estruturados JSON:** [`src/checkout/infrastructure/observability/logging.py` (L19-L36)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/ebe9ea25358d67b7ecc28ce63d3978aba10686cb/src/checkout/infrastructure/observability/logging.py#L19-L36)
- **Middleware `X-Correlation-ID` e medição de latência (`duracao_ms`):** [`src/checkout/api/main.py` (L68-L87)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/ebe9ea25358d67b7ecc28ce63d3978aba10686cb/src/checkout/api/main.py#L68-L87)
- **Endpoint `GET /health` validando o SQLite (`verificar_conexao()`):** [`src/checkout/api/routes.py` (L73-L80)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/ebe9ea25358d67b7ecc28ce63d3978aba10686cb/src/checkout/api/routes.py#L73-L80)
- **Testes de integração:** [`tests/api/test_endpoints.py` (L27-L34)](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/blob/ebe9ea25358d67b7ecc28ce63d3978aba10686cb/tests/api/test_endpoints.py#L27-L34)

```python
    @app.middleware("http")
    async def middleware_observabilidade(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        correlation_id = request.headers.get("X-Correlation-ID") or uuid4().hex
        inicio = time.perf_counter()
        response = await call_next(request)
        duracao_ms = (time.perf_counter() - inicio) * 1000
        response.headers["X-Correlation-ID"] = correlation_id
        registrar_requisicao_http(
            logger=logger,
            correlation_id=correlation_id,
            metodo=request.method,
            caminho=request.url.path,
            status_code=response.status_code,
            duracao_ms=duracao_ms,
        )
        return response
```
