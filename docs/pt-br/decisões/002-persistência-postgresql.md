# ADR 002 | PostgreSQL como persistência principal

`DECISÃO ARQUITETURAL` | `ACEITA` | `VERSÃO 0.1`

## Contexto

O Lastro precisa relacionar observações, ativos, decisões, ocorrências, investigações, vulnerabilidades e evidências. Também precisa preservar dados originais de fontes diferentes e aplicar restrições de integridade específicas.

## Decisão

Utilizar PostgreSQL como banco principal, SQLAlchemy como ORM e Alembic para migrações. Dados originais de registros importados poderão ser armazenados em JSONB, mantendo campos normalizados separados para comparação.

## Consequências

- Relações e restrições relacionais para proteger o histórico
- Suporte a transações para decisões que alteram associações
- JSONB para preservar estruturas de origem variáveis
- Necessidade de testar recursos específicos do PostgreSQL no próprio banco
- Não será introduzido outro banco na primeira versão

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | DECISÕES ARQUITETURAIS | 0.1</sub>