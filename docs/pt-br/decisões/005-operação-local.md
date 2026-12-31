# ADR 005 | Operação local

`DECISÃO ARQUITETURAL` | `ACEITA` | `VERSÃO 0.1`

## Contexto

A primeira versão será utilizada por um único analista em ambiente próprio. Não há necessidade definida de hospedagem, acesso remoto, múltiplas contas ou infraestrutura gerenciada.

## Decisão

Executar o Lastro localmente em Windows ou Linux, utilizando Docker Compose para a API e o PostgreSQL. A interface será executada localmente durante o desenvolvimento e consumirá a API REST.

## Consequências

- Não há dependência de hospedagem paga
- Os dados permanecem no ambiente local
- Não haverá autenticação ou gestão de usuários na primeira versão
- Integrações externas serão complementares e não poderão impedir o uso dos dados locais
- Segurança e autorização de qualquer varredura permanecem sob responsabilidade do operador

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | DECISÕES ARQUITETURAIS | 0.1</sub>