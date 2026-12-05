# ADR 004 | Reconciliação de ativos baseada em observações

`DECISÃO ARQUITETURAL` | `ACEITA` | `VERSÃO 0.1`

## Contexto

Fontes diferentes podem descrever o mesmo equipamento com atributos divergentes. Identificar um ativo apenas por IP ou hostname pode unir equipamentos distintos ou separar observações do mesmo equipamento.

## Decisão

Tratar cada registro recebido como uma observação independente. Avaliar correspondências com múltiplos atributos e separar a classificação automática da decisão humana.

A avaliação automática distinguirá correspondência confirmada, provável e conflitante. A decisão do analista poderá permanecer pendente, ser confirmada ou rejeitada. Uma observação poderá permanecer sem associação confirmada.

## Consequências

- IP e hostname isolados não determinam identidade
- Valores originais e normalizados serão preservados
- Decisões corrigidas manterão histórico
- Uma observação não poderá ter mais de uma associação confirmada vigente
- Critérios de correspondência precisarão ser validados com dados representativos