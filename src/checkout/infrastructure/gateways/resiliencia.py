"""Mecanismos de resiliência para integrações externas: Timeout, Retry e Circuit Breaker."""

from __future__ import annotations

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeoutError
from dataclasses import dataclass
from enum import Enum
from typing import TypeVar

T = TypeVar("T")

EXCECOES_TRANSITORIAS_PADRAO: tuple[type[Exception], ...] = (
    TimeoutError,
    ConnectionError,
    OSError,
)


class ErroCircuitoAberto(Exception):  # noqa: N818 - projeto adota nomes de exceção em português
    """Lançada quando o Circuit Breaker está aberto e bloqueia novas chamadas."""


class EstadoCircuito(Enum):
    """Estados do padrão Circuit Breaker."""

    FECHADO = "CLOSED"
    ABERTO = "OPEN"
    MEIO_ABERTO = "HALF_OPEN"


@dataclass(frozen=True, slots=True)
class ConfiguracaoRetry:
    """Parâmetros de novas tentativas com backoff exponencial."""

    max_tentativas: int = 3
    atraso_base_segundos: float = 0.1
    fator_backoff: float = 2.0

    def __post_init__(self) -> None:
        if self.max_tentativas < 1:
            raise ValueError("max_tentativas deve ser pelo menos 1.")
        if self.atraso_base_segundos < 0:
            raise ValueError("atraso_base_segundos não pode ser negativo.")
        if self.fator_backoff < 1:
            raise ValueError("fator_backoff deve ser maior ou igual a 1.")

    def calcular_atraso(self, tentativa: int) -> float:
        return self.atraso_base_segundos * (self.fator_backoff ** (tentativa - 1))


@dataclass(frozen=True, slots=True)
class ConfiguracaoCircuitBreaker:
    """Parâmetros de abertura e recuperação do Circuit Breaker."""

    limite_falhas: int = 3
    tempo_recuperacao_segundos: float = 30.0

    def __post_init__(self) -> None:
        if self.limite_falhas < 1:
            raise ValueError("limite_falhas deve ser pelo menos 1.")
        if self.tempo_recuperacao_segundos <= 0:
            raise ValueError("tempo_recuperacao_segundos deve ser positivo.")


class CircuitBreaker:
    """Protege chamadas externas interrompendo requisições após falhas consecutivas."""

    def __init__(
        self,
        config: ConfiguracaoCircuitBreaker | None = None,
        relogio: Callable[[], float] = time.monotonic,
    ) -> None:
        self._config = config or ConfiguracaoCircuitBreaker()
        self._relogio = relogio
        self._estado = EstadoCircuito.FECHADO
        self._falhas_consecutivas = 0
        self._aberto_em: float | None = None

    @property
    def estado(self) -> EstadoCircuito:
        if self._estado is EstadoCircuito.ABERTO and self._tempo_recuperacao_expirado():
            self._estado = EstadoCircuito.MEIO_ABERTO
        return self._estado

    @property
    def falhas_consecutivas(self) -> int:
        return self._falhas_consecutivas

    def verificar_disponibilidade(self) -> None:
        if self.estado is EstadoCircuito.ABERTO:
            raise ErroCircuitoAberto(
                "Circuit breaker aberto: chamadas ao gateway temporariamente bloqueadas."
            )

    def registrar_sucesso(self) -> None:
        self._falhas_consecutivas = 0
        self._aberto_em = None
        self._estado = EstadoCircuito.FECHADO

    def registrar_falha(self) -> None:
        self._falhas_consecutivas += 1
        em_teste = self._estado is EstadoCircuito.MEIO_ABERTO
        atingiu_limite = self._falhas_consecutivas >= self._config.limite_falhas

        if em_teste or atingiu_limite:
            self._estado = EstadoCircuito.ABERTO
            self._aberto_em = self._relogio()

    def _tempo_recuperacao_expirado(self) -> bool:
        if self._aberto_em is None:
            return False
        decorrido = self._relogio() - self._aberto_em
        return decorrido >= self._config.tempo_recuperacao_segundos


class ExecutorResiliente:
    """Combina Circuit Breaker, Timeout e Retry com backoff exponencial."""

    def __init__(
        self,
        timeout_segundos: float = 2.0,
        config_retry: ConfiguracaoRetry | None = None,
        circuit_breaker: CircuitBreaker | None = None,
        excecoes_transitorias: tuple[type[Exception], ...] = EXCECOES_TRANSITORIAS_PADRAO,
        aguardar: Callable[[float], None] = time.sleep,
    ) -> None:
        if timeout_segundos <= 0:
            raise ValueError("timeout_segundos deve ser positivo.")
        self._timeout_segundos = timeout_segundos
        self._config_retry = config_retry or ConfiguracaoRetry()
        self._circuit_breaker = circuit_breaker or CircuitBreaker()
        self._excecoes_transitorias = excecoes_transitorias
        self._aguardar = aguardar

    @property
    def circuit_breaker(self) -> CircuitBreaker:
        return self._circuit_breaker

    def executar(self, operacao: Callable[[], T]) -> T:
        """Executa a operação sob proteção de Circuit Breaker, Timeout e Retry."""
        self._circuit_breaker.verificar_disponibilidade()
        try:
            resultado = self._executar_com_retry(operacao)
        except self._excecoes_transitorias:
            self._circuit_breaker.registrar_falha()
            raise

        self._circuit_breaker.registrar_sucesso()
        return resultado

    def _executar_com_retry(self, operacao: Callable[[], T]) -> T:
        ultimo_erro: Exception | None = None

        for tentativa in range(1, self._config_retry.max_tentativas + 1):
            try:
                return self._executar_com_timeout(operacao)
            except self._excecoes_transitorias as erro:
                ultimo_erro = erro
                if tentativa < self._config_retry.max_tentativas:
                    atraso = self._config_retry.calcular_atraso(tentativa)
                    self._aguardar(atraso)

        assert ultimo_erro is not None
        raise ultimo_erro

    def _executar_com_timeout(self, operacao: Callable[[], T]) -> T:
        # Evitamos o context manager do ThreadPoolExecutor porque seu __exit__
        # usa wait=True e bloquearia o retorno mesmo após o timeout estourar.
        executor = ThreadPoolExecutor(max_workers=1)
        futuro = executor.submit(operacao)
        try:
            return futuro.result(timeout=self._timeout_segundos)
        except FuturesTimeoutError as erro:
            futuro.cancel()
            raise TimeoutError(
                f"Operação excedeu o timeout de {self._timeout_segundos:.2f}s."
            ) from erro
        finally:
            executor.shutdown(wait=False, cancel_futures=True)
