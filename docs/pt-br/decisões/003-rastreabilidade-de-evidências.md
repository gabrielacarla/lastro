# ADR 003 | Rastreabilidade de evidências

`DECISÃO ARQUITETURAL` | `ACEITA` | `VERSÃO 0.1`

## Contexto

Uma ocorrência ou decisão só é útil quando o analista consegue retornar aos registros que a sustentam. Copiar valores para descrições sem manter a origem cria evidências desconectadas e dificulta reconstruir o histórico.

## Decisão

Manter observações imutáveis como registros de origem e relacioná-las a ocorrências, decisões e remediações por referências explícitas. Alterações de estado e decisões corrigidas gerarão registros históricos próprios.

## Consequências

- A origem de uma evidência permanece consultável
- Novas coletas não sobrescrevem observações anteriores
- O modelo terá tabelas de associação e histórico
- Exclusões precisarão respeitar relações históricas
- Descrições e anotações complementam, mas não substituem, referências de origem

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | DECISÕES ARQUITETURAIS | 0.1</sub>