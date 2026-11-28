# 7. Padrões Transversais (Capítulo 18)

> **Responsável pela consolidação final:** Integrante 4 (após merge de `feat/adapter-pagamento-resiliencia` e `feat/api-fastapi-observabilidade`).

Aplicamos dois padrões transversais complementares do Capítulo 18 que protegem e monitoram o motor de checkout em produção.

---

## 1. Resiliência — Timeout, Retry e Circuit Breaker (Seção 18.4)

- **Por que este sistema precisa dele:** O checkout depende de um gateway de pagamento externo sujeito a lentidão e falhas transitórias. Sem *timeout*, uma requisição presa consome workers da API; sem *retry* com backoff, falhas momentâneas derrubam vendas válidas; sem *circuit breaker*, uma queda prolongada do gateway causa efeito cascata em todo o sistema.
- **Onde está no código:** `[PENDENTE — adicionar trecho + permalink de src/checkout/infrastructure/gateways/resilience.py após merge de feat/adapter-pagamento-resiliencia]`
- **Como funciona no projeto:**
  - **Timeout:** limita o tempo máximo de espera por tentativa de cobrança.
  - **Retry com backoff exponencial:** repete falhas transitórias até o limite configurado.
  - **Circuit Breaker (`CLOSED`, `OPEN`, `HALF_OPEN`):** interrompe chamadas imediatamente após falhas consecutivas e testa recuperação após janela de espera.

---

## 2. Observabilidade — Logs Estruturados e Health Check (Seção 18.5)

- **Por que este sistema precisa dele:** Em operações financeiras, quando um checkout falha ou fica lento, o time precisa rastrear a requisição ponta a ponta e confirmar rapidamente se a API e o banco SQLite estão saudáveis.
- **Onde está no código:** `[PENDENTE — adicionar trecho + permalink de src/checkout/infrastructure/observability/logging.py e endpoint GET /health após merge de feat/api-fastapi-observabilidade]`
- **Como funciona no projeto:**
  - **Logs estruturados em JSON:** cada requisição gera/propaga um `correlation_id` e registra método, rota, status HTTP e duração em milissegundos.
  - **Health check (`GET /health`):** verifica o estado da API e executa validação leve de conectividade com o SQLite.
