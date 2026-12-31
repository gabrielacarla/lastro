# ADR 004 | Reconciliação de ativos baseada em observações

`DECISÃO ARQUITETURAL` | `ACEITA` | `VERSÃO 0.3`

## Contexto

Fontes diferentes podem descrever o mesmo equipamento com atributos divergentes. Identificar um ativo apenas por IP ou hostname pode unir equipamentos distintos ou separar observações do mesmo equipamento.

Também é necessário distinguir uma avaliação automática de correspondência de uma decisão confirmada por um analista, mantendo o histórico das associações realizadas.

## Decisão

Tratar cada registro recebido como uma observação independente. Avaliar correspondências com múltiplos atributos e separar a classificação automática da decisão humana.

A avaliação automática será registrada separadamente da decisão do analista. Suas classificações previstas são correspondência confirmada, provável e conflitante. Cada avaliação deverá preservar a observação analisada, o ativo candidato e a observação candidata específica utilizada na comparação.

A decisão do analista poderá permanecer pendente, ser confirmada ou rejeitada. Uma observação poderá permanecer sem associação confirmada.

A busca por observações candidatas deverá considerar apenas associações confirmadas por decisão humana e ainda vigentes. Avaliações automáticas anteriores não serão utilizadas como evidência para novas buscas.

Decisões substituídas deverão permanecer no histórico, sem continuar sendo consideradas associações vigentes.

## Consequências

- IP e hostname isolados não determinam identidade
- Valores originais e normalizados serão preservados
- Avaliações automáticas e decisões humanas terão registros separados
- Decisões corrigidas manterão histórico
- Uma observação não poderá ter mais de uma associação confirmada vigente
- Avaliações automáticas não serão tratadas como fatos ou decisões humanas
- Critérios de correspondência precisarão ser validados com dados representativos
- A comparação e a geração automática de avaliações estão integradas à importação CSV para observações válidas que atendam aos critérios de correspondência

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | DECISÕES ARQUITETURAIS | 0.3</sub>