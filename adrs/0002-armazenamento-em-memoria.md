# ADR-0002: Armazenamento inicial dos pedidos em memória

- **Status:** Substituído pelo [ADR-0006](0006-persistencia-sqlite.md)
- **Data:** 2026-11-29
- **Responsável:** Alex Leandro Soares Torres
- **PR que implementou:** [PR #8 — repositório de pedidos em memória](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/8)

## Contexto

Os casos de uso de checkout precisam salvar e consultar pedidos por meio da porta
`RepositorioPedido` (`salvar`, `buscar_por_id`, `listar_todos`), definida em
`src/checkout/domain/portas.py`. No início do projeto, o grupo ainda está construindo o
domínio, os casos de uso e a API em paralelo. Escolher e configurar um banco de dados agora
atrasaria esse trabalho e obrigaria a mudar o esquema a cada alteração da entidade `Pedido`.

## Decisão

Implementar a porta `RepositorioPedido` com um repositório **em memória**,
`RepositorioPedidoEmMemoria`, em
`src/checkout/infrastructure/persistencia/repositorio_memoria.py`. Ele guarda os pedidos num
dicionário indexado pelo `pedido_id` e trabalha com cópias (`deepcopy`), para se comportar
como um banco: alterar um pedido só tem efeito depois de chamar `salvar`.

Os casos de uso dependem apenas da porta, e não desta classe. Assim, trocar o armazenamento
depois não exige alterar o domínio nem a aplicação.

## Alternativas consideradas

1. **SQLite desde o início (descartada por agora):** traz durabilidade, mas exige definir o
   esquema de tabelas e a conversão de `Dinheiro` e do histórico de status antes de a entidade
   `Pedido` estabilizar. Fica para uma decisão futura, quando o modelo estiver estável.
2. **PostgreSQL (descartada):** exige um servidor separado, credenciais e mais um contêiner
   para rodar o projeto, um custo operacional desproporcional para o escopo e para o time.
3. **Arquivo JSON (descartada):** é durável, mas exige escrever a serialização à mão e não
   oferece consultas nem gravação atômica, o que daria mais trabalho que o SQLite com menos
   garantias.

## Consequências

### Positivas
- Os demais integrantes conseguem desenvolver e testar os casos de uso sem configurar banco.
- Testes muito rápidos e isolados: cada teste cria um repositório vazio.
- A classe continua útil como dublê (*fake*) da porta nos testes dos casos de uso.

### Negativas
- **Os pedidos se perdem quando o processo reinicia**: não serve para produção.
- Não há concorrência segura entre vários processos ou réplicas da API.
- Esta decisão é provisória e deverá ser substituída por um armazenamento durável.
