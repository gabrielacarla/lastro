# LASTRO
### Modelo de dados

`DOCUMENTAÇÃO` | `MODELO DE DADOS` | `VERSÃO 0.3`

---

## 01 | Como o modelo deve ser lido

O modelo separa aquilo que uma fonte observou da identidade do ativo, da avaliação feita pelo Lastro e da decisão tomada pelo analista.

Essa separação é necessária para preservar o histórico. Uma observação não será alterada para refletir uma coleta posterior, e uma decisão corrigida não apagará a decisão anterior.

As entidades e os campos descritos abaixo refletem os modelos já criados no back-end e as estruturas ainda previstas. As partes planejadas estão identificadas no próprio documento.

## 02 | Fontes e importações

### `DataSource`

Representa uma ferramenta ou origem de dados cadastrada.

| Campo | Descrição |
|---|---|
| `id` | Identificador |
| `name` | Nome da fonte |
| `source_type` | Categoria da fonte |
| `description` | Descrição opcional |
| `created_at` | Data de cadastro |

### `ImportBatch`

Representa o recebimento e processamento de um arquivo.

| Campo | Descrição |
|---|---|
| `id` | Identificador |
| `data_source_id` | Fonte de origem |
| `scan_execution_id` | Execução relacionada, quando existir |
| `filename` | Nome recebido |
| `file_hash` | SHA-256 do conteúdo |
| `status` | Estado do processamento |
| `total_records` | Registros identificados |
| `processed_records` | Registros aceitos |
| `error_details` | Detalhes das rejeições |
| `imported_at` | Data da importação |

Uma importação poderá existir sem execução de varredura, como no caso de uma exportação de inventário.

### `ScanExecution`

Representa uma execução de coleta ou varredura.

| Campo | Descrição |
|---|---|
| `id` | Identificador |
| `data_source_id` | Fonte responsável |
| `started_at` | Início da execução |
| `finished_at` | Término, quando conhecido |
| `status` | `COMPLETED`, `PARTIAL` ou `FAILED` |
| `scope` | Escopo registrado |
| `created_at` | Data de registro |

Uma execução poderá estar relacionada a uma ou mais importações. A representação detalhada do escopo ainda será definida; até lá, comparações de ausência deverão ser conservadoras.

## 03 | Ativos e observações

### `Asset`

Representa um ativo acompanhado pelo Lastro. Não deve ser criado automaticamente para cada registro recebido.

Campos atuais: `id`, `label`, `notes`, `created_at` e `updated_at`. Os atributos técnicos observados não serão tratados como valores permanentes do ativo sem considerar sua origem e temporalidade.

### `AssetObservation`

Representa o que uma fonte informou sobre um equipamento em determinado momento.

| Campo | Descrição |
|---|---|
| `id` | Identificador |
| `data_source_id` | Fonte |
| `import_batch_id` | Importação de origem |
| `source_record_id` | Identificador do registro na fonte, quando existir |
| `record_fingerprint` | Identificador calculado para apoiar a deduplicação |
| `hostname` | Hostname normalizado |
| `ip_address` | IP normalizado |
| `mac_address` | MAC normalizado |
| `operating_system` | Sistema operacional normalizado |
| `raw_data` | Conteúdo original |
| `observed_at` | Momento da observação |
| `created_at` | Momento do armazenamento |

O identificador de registro da fonte deverá ser único dentro do contexto daquela fonte, não globalmente. Quando não existir, poderá ser calculado um fingerprint de deduplicação baseado nos dados normalizados e no contexto da coleta.

O fingerprint de importação não representa a identidade do ativo.

### `ReconciliationAssessment`

Registra uma avaliação automática entre uma observação e um ativo candidato. Não representa uma decisão de associação.

| Campo | Descrição |
|---|---|
| `id` | Identificador |
| `observation_id` | Observação avaliada |
| `candidate_asset_id` | Ativo considerado como candidato |
| `classification` | Classificação automática: `CONFIRMED`, `PROBABLE` ou `CONFLICTING` |
| `reasons` | Justificativas e atributos considerados na avaliação |
| `evaluated_at` | Momento da avaliação |

Uma observação poderá possuir avaliações relacionadas a diferentes ativos candidatos. Cada avaliação preserva sua classificação e as razões registradas naquele momento.

A classificação `CONFIRMED` indica uma correspondência identificada pela comparação automática. Não equivale a uma associação confirmada pelo analista e não cria, por si só, um vínculo definitivo entre a observação e o ativo.

As avaliações são armazenadas separadamente das decisões humanas. Uma nova avaliação não deverá sobrescrever uma decisão anterior.

### `ReconciliationDecision`

Registra a decisão humana de associação entre uma observação e um ativo.

| Campo | Descrição |
|---|---|
| `id` | Identificador |
| `observation_id` | Observação avaliada |
| `asset_id` | Ativo associado ou considerado |
| `status` | `PENDING`, `CONFIRMED` ou `REJECTED` |
| `justification` | Motivo da decisão |
| `decided_at` | Data da decisão |
| `superseded_by_id` | Decisão que substituiu esta, quando existir |

A classificação automática da correspondência (`CONFIRMED`, `PROBABLE` ou `CONFLICTING`) não será armazenada como se fosse a decisão humana. São conceitos distintos e deverão permanecer separados no modelo.

Uma observação poderá não ter associação confirmada. Uma associação confirmada e vigente deverá ser única por observação. O PostgreSQL deverá proteger essa regra por índice único parcial ou mecanismo equivalente.

A substituição de uma decisão deverá ocorrer em uma transação. Referências a si própria e ciclos em `superseded_by_id` deverão ser impedidos.

## 04 | Vulnerabilidades

### `Vulnerability`

Representa a vulnerabilidade identificada, preferencialmente por CVE quando disponível.

Campos atuais: `id`, `cve_id`, `description`, `cvss_version`, `cvss_score`, `severity`, `source` e `updated_at`. `source` é obrigatório. A pontuação CVSS é armazenada como valor decimal e aceita valores entre 0 e 10.

O identificador CVE é único quando informado. Registros sem CVE podem existir; uma estratégia própria de identificação dependerá dos formatos de origem.

### `VulnerabilityOccurrence`

Representa uma detecção específica de uma vulnerabilidade.

Campos atuais: `id`, `vulnerability_id`, `asset_observation_id`, `scan_execution_id` e `detected_at`. `scan_execution_id` é opcional quando a ocorrência não estiver relacionada a uma execução registrada.

Cada detecção permanece preservada. Uma nova varredura não deverá sobrescrever uma ocorrência anterior.

## 05 | Ocorrências e investigações

### `Finding`

Representa uma divergência que merece acompanhamento.

| Campo | Descrição |
|---|---|
| `id` | Identificador |
| `finding_type` | Tipo da ocorrência |
| `status` | Estado atual: `OPEN`, `RESOLVED` ou `DISMISSED` |
| `identity_key` | Chave estável de identificação |
| `title` | Título |
| `description` | Descrição |
| `first_detected_at` | Primeira detecção |
| `last_detected_at` | Detecção mais recente |
| `resolved_at` | Data de resolução |
| `dismissed_at` | Data em que foi descartada |
| `recurrence_of_id` | Finding anterior relacionado, quando existir |
| `created_at` | Data de criação do registro |
| `updated_at` | Data da última atualização |

A `identity_key` é formada a partir do tipo e dos elementos estáveis envolvidos, não apenas do texto descritivo. O modelo atual não possui um campo `confidence`.

### `finding_observations`

Tabela de associação entre findings e observações. Relaciona `finding_id` e `observation_id`.

Um finding poderá reunir várias observações, e uma observação poderá servir de evidência para findings diferentes. Essa associação não possui o campo `evidence_role`.

O modelo atual não possui uma tabela `FindingStatusHistory`. O histórico de transições de findings ainda não foi implementado.

### `Investigation`

Representa uma análise conduzida pelo analista.

Campos previstos: `id`, `title`, `status`, `notes`, `created_at` e `updated_at`. Essa entidade ainda não possui modelo ou migração no back-end.

### `InvestigationFinding`

Relaciona investigações e findings. A relação é muitos-para-muitos: uma investigação poderá reunir vários findings, e um finding poderá participar de investigações diferentes. Essa relação ainda está planejada.

## 06 | Remediação

### `RemediationRecord`

Registra uma correção declarada para uma vulnerabilidade em um ativo. Essa entidade ainda não possui modelo ou migração no back-end.

Campos previstos: `id`, `asset_id`, `vulnerability_id`, `status`, `description`, `created_at`, `updated_at` e `validated_at`.

Estados: `DECLARED`, `IN_VALIDATION`, `VALIDATED` e `REJECTED`.

### `RemediationEvidence`

Relaciona uma remediação às observações utilizadas como evidência. Essa relação ainda está planejada. Deverá conter `remediation_record_id`, `observation_id`, `evidence_role` e `created_at`.

### `RemediationStatusHistory`

Preserva as transições de estado da remediação por meio de `remediation_record_id`, `previous_status`, `new_status`, `justification` e `changed_at`. Essa entidade ainda está planejada.

Uma vulnerabilidade detectada novamente após remediação validada deverá gerar nova ocorrência, sem apagar o registro anterior.

## 07 | Relações principais

As relações abaixo mostram as entidades que já possuem modelos no back-end.

```mermaid
erDiagram
    DATA_SOURCE ||--o{ IMPORT_BATCH : origina
    DATA_SOURCE ||--o{ SCAN_EXECUTION : executa
    SCAN_EXECUTION ||--o{ IMPORT_BATCH : agrupa
    IMPORT_BATCH ||--o{ ASSET_OBSERVATION : recebe
    DATA_SOURCE ||--o{ ASSET_OBSERVATION : informa
    ASSET_OBSERVATION ||--o{ RECONCILIATION_ASSESSMENT : avaliada
    ASSET ||--o{ RECONCILIATION_ASSESSMENT : candidata
    ASSET_OBSERVATION ||--o{ RECONCILIATION_DECISION : avaliada
    ASSET ||--o{ RECONCILIATION_DECISION : candidata
    ASSET_OBSERVATION ||--o{ VULNERABILITY_OCCURRENCE : registra
    VULNERABILITY ||--o{ VULNERABILITY_OCCURRENCE : identificada
    SCAN_EXECUTION ||--o{ VULNERABILITY_OCCURRENCE : detecta
    FINDING ||--o{ FINDING_OBSERVATIONS : possui
    ASSET_OBSERVATION ||--o{ FINDING_OBSERVATIONS : evidencia
```

As entidades de investigação e remediação ainda previstas estão representadas separadamente.

```mermaid
erDiagram
    INVESTIGATION ||--o{ INVESTIGATION_FINDING : reúne
    FINDING ||--o{ INVESTIGATION_FINDING : participa
    ASSET ||--o{ REMEDIATION_RECORD : recebe
    VULNERABILITY ||--o{ REMEDIATION_RECORD : trata
    REMEDIATION_RECORD ||--o{ REMEDIATION_EVIDENCE : reúne
    ASSET_OBSERVATION ||--o{ REMEDIATION_EVIDENCE : comprova
    REMEDIATION_RECORD ||--o{ REMEDIATION_STATUS_HISTORY : registra
```

O primeiro diagrama mostra as relações já modeladas. O segundo reúne as relações ainda previstas. Cardinalidades opcionais e restrições específicas permanecem definidas pelos modelos e pelas migrações.

## 08 | Integridade e preservação

- Chaves estrangeiras para relações entre registros
- Identificador de origem único dentro da fonte, quando fornecido
- No máximo uma associação confirmada e vigente por observação
- Avaliações automáticas separadas das decisões humanas
- Histórico de decisões preservado; históricos de transição de findings e remediações ainda planejados
- Reimportação idempotente
- Observações originais não sobrescritas por coletas posteriores
- Exclusões restritas quando comprometerem evidências ou histórico

As restrições deverão refletir regras reais do domínio. Não serão adicionadas apenas para tornar o esquema aparentemente mais rígido.

## 09 | Pontos a fechar durante a implementação

A estrutura detalhada de `scope`, a identificação de vulnerabilidades sem CVE, os atributos estáveis de `Asset` e a estratégia exata de fingerprint ainda dependem dos formatos reais de entrada. Essas decisões não deverão ser resolvidas por suposição.

---

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | MODELO DE DADOS | 0.3</sub>