# Lastro
### Modelo de dados
`DOCUMENTAÇÃO` | `MODELO DE DADOS` | `VERSÃO 0.7`

## 1 | Visão geral

O modelo de dados do Lastro separa quatro conceitos principais:

- **Observação:** informação recebida de uma fonte externa
- **Ativo:** identidade lógica à qual observações podem ser associadas
- **Avaliação de reconciliação:** análise automática de uma possível correspondência
- **Decisão de reconciliação:** decisão registrada pelo analista

Essa separação permite preservar o histórico das fontes e das observações sem transformar automaticamente uma correspondência provável em uma associação definitiva.

Este documento distingue as estruturas já implementadas no banco de dados das entidades que permanecem planejadas.

## 2 | Fontes de dados e coletas

### 2.1 | DataSource

Representa uma fonte de informações utilizada pelo Lastro.

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `id` | UUID | Sim | Identificador da fonte |
| `name` | VARCHAR(120) | Sim | Nome da fonte |
| `source_type` | ENUM | Sim | Tipo da fonte |
| `description` | VARCHAR(500) | Não | Descrição da fonte |
| `is_active` | BOOLEAN | Sim | Indica se a fonte está ativa |
| `created_at` | TIMESTAMPTZ | Sim | Data de criação |
| `updated_at` | TIMESTAMPTZ | Sim | Data da última atualização |

Tipos de fonte disponíveis:

- `inventory`
- `cmdb`
- `discovery`
- `vulnerability_scanner`
- `other`

Uma fonte pode possuir várias importações, execuções de coleta e observações.

### 2.2 | ScanExecution

Representa uma execução de coleta associada a uma fonte.

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `id` | UUID | Sim | Identificador da execução |
| `data_source_id` | UUID | Sim | Fonte responsável pela coleta |
| `started_at` | TIMESTAMPTZ | Sim | Início da execução |
| `finished_at` | TIMESTAMPTZ | Não | Término da execução |
| `status` | ENUM | Sim | Resultado da execução |
| `scope` | JSONB | Não | Escopo da coleta |
| `created_at` | TIMESTAMPTZ | Sim | Data de criação |

Status disponíveis:

- `completed`
- `partial`
- `failed`

Uma execução pertence a uma única fonte e pode estar associada a várias importações e ocorrências de vulnerabilidades.

O escopo é armazenado como JSONB. Sua estrutura detalhada ainda depende da implementação dos cenários de comparação. A ausência de um registro só poderá ser interpretada considerando a cobertura e o escopo da coleta.

### 2.3 | ImportBatch

Representa a importação de um arquivo recebido de uma fonte.

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `id` | UUID | Sim | Identificador da importação |
| `data_source_id` | UUID | Sim | Fonte dos dados |
| `scan_execution_id` | UUID | Não | Execução de coleta associada |
| `filename` | VARCHAR(255) | Sim | Nome do arquivo |
| `file_hash` | VARCHAR(64) | Sim | Hash SHA-256 do arquivo |
| `status` | ENUM | Sim | Estado do processamento |
| `total_records` | INTEGER | Sim | Quantidade total de registros |
| `processed_records` | INTEGER | Sim | Quantidade de registros processados |
| `error_details` | JSONB | Não | Detalhes dos erros encontrados |
| `imported_at` | TIMESTAMPTZ | Sim | Data da importação |

Status disponíveis:

- `pending`
- `processing`
- `completed`
- `completed_with_errors`
- `failed`

Uma importação pertence a uma fonte e pode estar associada a uma execução de coleta. Essa associação é opcional, pois arquivos de inventário, por exemplo, podem ser importados sem uma execução de descoberta correspondente.

O hash do arquivo possui um índice não exclusivo no banco. A existência desse índice não estabelece uma restrição de unicidade.

## 3 | Ativos e observações

### 3.1 | Asset

Representa a identidade lógica de um ativo.

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `id` | UUID | Sim | Identificador do ativo |
| `label` | VARCHAR(255) | Não | Nome ou identificação atribuída |
| `notes` | VARCHAR(2000) | Não | Anotações |
| `created_at` | TIMESTAMPTZ | Sim | Data de criação |
| `updated_at` | TIMESTAMPTZ | Sim | Data da última atualização |

O ativo não possui uma relação direta com `AssetObservation`. Sua associação às observações é estabelecida por meio das decisões de reconciliação e das avaliações que apontam candidatos.

Os atributos técnicos observados não devem ser tratados como propriedades permanentes do ativo sem considerar a fonte e o momento da coleta.

### 3.2 | AssetObservation

Representa um registro recebido de uma fonte externa.

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `id` | UUID | Sim | Identificador da observação |
| `data_source_id` | UUID | Sim | Fonte de origem |
| `import_batch_id` | UUID | Não | Importação associada |
| `source_record_id` | VARCHAR(255) | Não | Identificador original do registro |
| `record_fingerprint` | VARCHAR(64) | Não | Impressão digital do registro |
| `observed_at` | TIMESTAMPTZ | Não | Momento da observação |
| `hostname` | VARCHAR(253) | Não | Hostname observado |
| `ip_address` | INET | Não | Endereço IP observado |
| `mac_address` | VARCHAR(17) | Não | Endereço MAC observado |
| `operating_system` | VARCHAR(255) | Não | Sistema operacional observado |
| `raw_data` | JSONB | Sim | Dados originais recebidos |
| `created_at` | TIMESTAMPTZ | Sim | Data de registro no Lastro |

A observação sempre pertence a uma fonte, mas pode existir sem uma importação associada.

`source_record_id` e `record_fingerprint` possuem restrições de unicidade condicionais ao lote de importação:

- A combinação `import_batch_id` e `source_record_id` não pode se repetir quando ambos estão preenchidos
- A combinação `import_batch_id` e `record_fingerprint` não pode se repetir quando ambos estão preenchidos

Essas restrições não estabelecem unicidade global por fonte. O mesmo identificador original pode aparecer em lotes diferentes.

A impressão digital auxilia na identificação de registros repetidos dentro do contexto de uma importação. Ela não representa a identidade do ativo.

Os dados originais são preservados em `raw_data`, independentemente da normalização aplicada aos campos conhecidos.

## 4 | Reconciliação de ativos

### 4.1 | ReconciliationAssessment

Representa uma avaliação automática da possível correspondência entre uma observação e um ativo candidato.

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `id` | UUID | Sim | Identificador da avaliação |
| `observation_id` | UUID | Sim | Observação analisada |
| `candidate_asset_id` | UUID | Sim | Ativo candidato |
| `candidate_observation_id` | UUID | Não | Observação candidata utilizada na comparação |
| `classification` | ENUM | Sim | Classificação da correspondência |
| `reasons` | JSONB | Sim | Atributos comparados e justificativas da avaliação |
| `evaluated_at` | TIMESTAMPTZ | Sim | Momento da avaliação |

Classificações disponíveis:

- `confirmed`
- `probable`
- `conflicting`

A comparação considera hostname, endereço MAC e endereço IP. Hostname e MAC são os identificadores principais; o endereço IP é complementar.

Os critérios de classificação são:

- `confirmed`: hostname e MAC correspondem, sem divergência entre esses identificadores
- `probable`: hostname ou MAC corresponde, enquanto o outro identificador principal está indisponível
- `conflicting`: um identificador principal corresponde, mas outro identificador principal disponível apresenta divergência

Uma divergência de endereço IP é registrada, mas não determina isoladamente a classificação `conflicting`. A correspondência de IP sem correspondência de hostname ou MAC não é suficiente para gerar uma avaliação.

O campo `reasons` utiliza JSONB para separar os atributos avaliados em três grupos:

- `matching_attributes`: atributos cujos valores correspondem
- `divergent_attributes`: atributos disponíveis cujos valores divergem
- `unavailable_attributes`: atributos que não puderam ser comparados por falta de informação

Cada item contém o nome do atributo e uma descrição do resultado da comparação.

Uma observação pode possuir várias avaliações, inclusive para diferentes observações candidatas do mesmo ativo. Cada avaliação registra o ativo candidato e a observação específica utilizada na comparação, preservando a procedência da evidência. Não existe uma restrição de unicidade que limite a quantidade de avaliações por combinação de observação analisada e observação candidata.

Durante a importação CSV, as observações válidas são comparadas com observações vinculadas a decisões humanas confirmadas e ativas. Uma avaliação é criada para cada par que atende aos critérios de correspondência. A geração e a persistência das avaliações ocorrem na mesma transação da importação. Reimportações de arquivos já reconhecidos não geram novas avaliações.

O campo `candidate_observation_id` é opcional para preservar avaliações históricas cuja observação candidata não pode ser determinada com segurança.

A classificação `confirmed` representa o resultado da avaliação automática. Ela não equivale a uma decisão humana e não estabelece, por si só, uma associação definitiva entre observação e ativo.

### 4.2 | ReconciliationDecision

Representa uma decisão registrada pelo analista sobre a associação entre uma observação e um ativo.

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `id` | UUID | Sim | Identificador da decisão |
| `observation_id` | UUID | Sim | Observação analisada |
| `asset_id` | UUID | Sim | Ativo associado ou avaliado |
| `status` | ENUM | Sim | Estado da decisão |
| `justification` | VARCHAR(2000) | Não | Justificativa do analista |
| `decided_at` | TIMESTAMPTZ | Não | Momento da decisão |
| `superseded_by_id` | UUID | Não | Decisão que substitui esta |
| `created_at` | TIMESTAMPTZ | Sim | Data de criação |

Status disponíveis:

- `pending`
- `confirmed`
- `rejected`

Uma observação pode possuir várias decisões históricas, mas o banco permite no máximo uma decisão confirmada e ativa por observação.

Uma decisão confirmada é considerada ativa quando possui `status = confirmed` e `superseded_by_id IS NULL`.

Quando uma decisão é substituída, o registro anterior é preservado e aponta para a nova decisão por meio de `superseded_by_id`. Esse relacionamento permite acompanhar a cadeia de substituição das decisões, mas não representa um histórico geral de transições de estado.

O banco impede que uma decisão aponte diretamente para si mesma. Essa restrição não representa uma validação geral de ciclos entre várias decisões.

As avaliações automáticas e as decisões humanas permanecem em estruturas separadas.

## 5 | Vulnerabilidades

### 5.1 | Vulnerability

Representa uma vulnerabilidade identificada por uma fonte.

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `id` | UUID | Sim | Identificador da vulnerabilidade |
| `cve_id` | VARCHAR(32) | Não | Identificador CVE |
| `description` | TEXT | Não | Descrição |
| `cvss_version` | VARCHAR(10) | Não | Versão do CVSS |
| `cvss_score` | NUMERIC(3,1) | Não | Pontuação CVSS |
| `severity` | VARCHAR(20) | Não | Severidade informada |
| `source` | VARCHAR(120) | Sim | Fonte da informação |
| `updated_at` | TIMESTAMPTZ | Sim | Data da última atualização |

A pontuação CVSS, quando informada, deve estar entre 0 e 10.

O `cve_id` possui uma restrição de unicidade apenas quando preenchido. Registros sem CVE não são identificados por uma chave única equivalente neste momento.

A estratégia de identificação de vulnerabilidades sem CVE dependerá dos formatos e identificadores fornecidos pelas fontes.

### 5.2 | VulnerabilityOccurrence

Representa a detecção de uma vulnerabilidade em uma observação de ativo.

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `id` | UUID | Sim | Identificador da ocorrência |
| `vulnerability_id` | UUID | Sim | Vulnerabilidade identificada |
| `asset_observation_id` | UUID | Sim | Observação relacionada |
| `scan_execution_id` | UUID | Não | Execução de coleta associada |
| `detected_at` | TIMESTAMPTZ | Não | Momento da detecção |

Cada ocorrência associa uma vulnerabilidade a uma observação. A execução de coleta é opcional.

O histórico de ocorrências deve ser preservado para permitir a análise de recorrência e a verificação de remediações.

## 6 | Achados e evidências

### 6.1 | Finding

Representa uma inconsistência ou situação identificada durante a investigação.

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `id` | UUID | Sim | Identificador do achado |
| `finding_type` | ENUM | Sim | Tipo do achado |
| `status` | ENUM | Sim | Estado atual |
| `identity_key` | VARCHAR(64) | Sim | Chave de identidade do achado |
| `title` | VARCHAR(255) | Sim | Título |
| `description` | VARCHAR(2000) | Sim | Descrição |
| `first_detected_at` | TIMESTAMPTZ | Sim | Primeira detecção |
| `last_detected_at` | TIMESTAMPTZ | Sim | Detecção mais recente |
| `resolved_at` | TIMESTAMPTZ | Não | Momento da resolução |
| `dismissed_at` | TIMESTAMPTZ | Não | Momento do descarte |
| `recurrence_of_id` | UUID | Não | Achado anterior relacionado |
| `created_at` | TIMESTAMPTZ | Sim | Data de criação |
| `updated_at` | TIMESTAMPTZ | Sim | Data da última atualização |

Tipos disponíveis:

- `asset_not_in_inventory`
- `asset_identity_conflict`
- `asset_attribute_changed`
- `asset_not_observed`
- `possible_duplicate_asset`
- `vulnerability_still_present`
- `vulnerability_not_observed`

Status disponíveis:

- `open`
- `resolved`
- `dismissed`

A `identity_key` permite identificar a continuidade de um achado. O campo possui capacidade para armazenar uma chave de até 64 caracteres, mas a composição definitiva ainda não foi estabelecida. Os critérios deverão ser específicos para cada tipo de achado e considerar os identificadores estáveis da situação, sem depender apenas da descrição textual. O algoritmo de geração e a forma de normalização dos componentes também permanecem em aberto.

O banco permite apenas um achado aberto por `identity_key`.

As datas de resolução e descarte devem ser coerentes com o estado:

- Um achado aberto não possui `resolved_at` nem `dismissed_at`
- Um achado resolvido possui `resolved_at` e não possui `dismissed_at`
- Um achado descartado possui `dismissed_at` e não possui `resolved_at`

`recurrence_of_id` permite relacionar um achado recorrente a um achado anterior. O banco impede a autorreferência direta, mas não implementa uma validação geral de ciclos.

O modelo atual não possui pontuação de confiança nem uma tabela específica de histórico de mudanças de status.

### 6.2 | FindingObservation

A relação entre achados e observações é implementada pela tabela associativa `finding_observations`.

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `finding_id` | UUID | Sim | Achado relacionado |
| `observation_id` | UUID | Sim | Observação que constitui evidência |

Os dois campos formam uma chave primária composta.

A relação é muitos-para-muitos:

- Um achado pode estar associado a várias observações
- Uma observação pode servir de evidência para vários achados

A tabela não possui identificador próprio nem campos para registrar o momento do vínculo, uma justificativa ou a classificação individual do papel da evidência. Sua função é estabelecer a associação entre o achado e a observação, sem armazenar metadados adicionais por vínculo.

Um achado não possui uma chave estrangeira direta para `Vulnerability` ou `VulnerabilityOccurrence`. Sua evidência é associada por meio de `AssetObservation`; uma observação, por sua vez, pode estar relacionada a uma ocorrência de vulnerabilidade.

### 6.3 | FindingTransition

A entidade planejada para registrar o histórico de transições de estado dos achados. Seus campos e comportamento estão descritos na seção 8.6.

## 7 | Diagrama das entidades implementadas

O diagrama apresenta as tabelas existentes no banco de dados, seus principais atributos, tipos e relacionamentos.

```mermaid
erDiagram
    DATA_SOURCES {
        uuid id PK
        varchar_120 name
        data_source_type source_type
        varchar_500 description
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    SCAN_EXECUTIONS {
        uuid id PK
        uuid data_source_id FK
        timestamptz started_at
        timestamptz finished_at
        scan_execution_status status
        jsonb scope
        timestamptz created_at
    }

    IMPORT_BATCHES {
        uuid id PK
        uuid data_source_id FK
        uuid scan_execution_id FK
        varchar_255 filename
        varchar_64 file_hash
        import_batch_status status
        integer total_records
        integer processed_records
        jsonb error_details
        timestamptz imported_at
    }

    ASSETS {
        uuid id PK
        varchar_255 label
        varchar_2000 notes
        timestamptz created_at
        timestamptz updated_at
    }

    ASSET_OBSERVATIONS {
        uuid id PK
        uuid data_source_id FK
        uuid import_batch_id FK
        varchar_255 source_record_id
        varchar_64 record_fingerprint
        timestamptz observed_at
        varchar_253 hostname
        inet ip_address
        varchar_17 mac_address
        varchar_255 operating_system
        jsonb raw_data
        timestamptz created_at
    }

    RECONCILIATION_ASSESSMENTS {
        uuid id PK
        uuid observation_id FK
        uuid candidate_asset_id FK
        uuid candidate_observation_id FK
        reconciliation_classification classification
        jsonb reasons
        timestamptz evaluated_at
    }

    RECONCILIATION_DECISIONS {
        uuid id PK
        uuid observation_id FK
        uuid asset_id FK
        reconciliation_decision_status status
        varchar_2000 justification
        timestamptz decided_at
        uuid superseded_by_id FK
        timestamptz created_at
    }

    VULNERABILITIES {
        uuid id PK
        varchar_32 cve_id
        text description
        varchar_10 cvss_version
        numeric_3_1 cvss_score
        varchar_20 severity
        varchar_120 source
        timestamptz updated_at
    }

    VULNERABILITY_OCCURRENCES {
        uuid id PK
        uuid vulnerability_id FK
        uuid asset_observation_id FK
        uuid scan_execution_id FK
        timestamptz detected_at
    }

    FINDINGS {
        uuid id PK
        finding_type finding_type
        finding_status status
        varchar_64 identity_key
        varchar_255 title
        varchar_2000 description
        timestamptz first_detected_at
        timestamptz last_detected_at
        timestamptz resolved_at
        timestamptz dismissed_at
        uuid recurrence_of_id FK
        timestamptz created_at
        timestamptz updated_at
    }

    FINDING_OBSERVATIONS {
        uuid finding_id PK, FK
        uuid observation_id PK, FK
    }

    DATA_SOURCES ||--o{ SCAN_EXECUTIONS : possui
    DATA_SOURCES ||--o{ IMPORT_BATCHES : origina
    DATA_SOURCES ||--o{ ASSET_OBSERVATIONS : informa
    SCAN_EXECUTIONS o|--o{ IMPORT_BATCHES : agrupa
    SCAN_EXECUTIONS o|--o{ VULNERABILITY_OCCURRENCES : registra
    IMPORT_BATCHES o|--o{ ASSET_OBSERVATIONS : recebe
    ASSET_OBSERVATIONS ||--o{ RECONCILIATION_ASSESSMENTS : avaliada
    ASSETS ||--o{ RECONCILIATION_ASSESSMENTS : candidata
    ASSET_OBSERVATIONS o|--o{ RECONCILIATION_ASSESSMENTS : observacao_candidata
    ASSET_OBSERVATIONS ||--o{ RECONCILIATION_DECISIONS : avaliada
    ASSETS ||--o{ RECONCILIATION_DECISIONS : associada
    RECONCILIATION_DECISIONS o|--o{ RECONCILIATION_DECISIONS : substitui
    VULNERABILITIES ||--o{ VULNERABILITY_OCCURRENCES : identificada
    ASSET_OBSERVATIONS ||--o{ VULNERABILITY_OCCURRENCES : registra
    FINDINGS ||--o{ FINDING_OBSERVATIONS : possui
    ASSET_OBSERVATIONS ||--o{ FINDING_OBSERVATIONS : evidencia
    FINDINGS o|--o{ FINDINGS : recorrencia
```

Os campos opcionais aparecem no diagrama sem uma indicação individual de nulabilidade. A obrigatoriedade de cada campo está detalhada nas tabelas das seções anteriores.

As chaves estrangeiras utilizam `ON DELETE RESTRICT`, preservando os registros relacionados e impedindo exclusões que comprometam o histórico.

## 8 | Entidades planejadas

As entidades desta seção ainda não possuem modelos e migrações implementados. Elas representam estruturas previstas para etapas posteriores do projeto.

### 8.1 | Investigation

Representará uma investigação que reúne achados relacionados.

Campos inicialmente previstos:

- `id`
- `title`
- `status`
- `notes`
- `created_at`
- `updated_at`

### 8.2 | InvestigationFinding

Representará a associação entre investigações e achados, permitindo que uma investigação reúna vários achados e que um achado participe de mais de uma investigação.

Campos inicialmente previstos:

- `investigation_id`
- `finding_id`

### 8.3 | RemediationRecord

Representará uma ação de remediação relacionada a um ativo e a uma vulnerabilidade.

Campos inicialmente previstos:

- `id`
- `asset_id`
- `vulnerability_id`
- `status`
- `description`
- `created_at`
- `updated_at`
- `validated_at`

Estados inicialmente previstos:

- `declared`
- `in_validation`
- `validated`
- `rejected`

### 8.4 | RemediationEvidence

Representará as observações utilizadas como evidência de uma ação de remediação.

Campos inicialmente previstos:

- `id`
- `remediation_record_id`
- `observation_id`
- `evidence_role`
- `created_at`

### 8.5 | RemediationStatusHistory

Representará o histórico das alterações de estado de uma remediação.

Campos inicialmente previstos:

- `id`
- `remediation_record_id`
- `previous_status`
- `new_status`
- `justification`
- `changed_at`

Quando uma vulnerabilidade voltar a ser detectada após uma remediação validada, uma nova ocorrência deverá ser registrada. O histórico anterior não será apagado.

### 8.6 | FindingTransition

Representará o histórico das transições de estado de um achado, preservando a sequência de mudanças e suas justificativas.

Campos inicialmente previstos:

- `id`
- `finding_id`
- `previous_status`
- `new_status`
- `justification`
- `source`
- `changed_at`

O campo `previous_status` será nulo no evento inicial, que registra a criação do achado com estado `OPEN`. Esse registro representa o evento de abertura, e não uma transição entre dois estados existentes. A origem da transição distinguirá alterações realizadas pelo sistema (`system`) daquelas registradas por um analista (`analyst`).

A entidade ainda não está implementada. A estrutura definitiva, incluindo as garantias técnicas de imutabilidade do histórico, dependerá de uma decisão posterior.

### 8.7 | Diagrama das entidades planejadas

```mermaid
erDiagram
    INVESTIGATIONS {
        uuid id PK
        varchar title
        varchar status
        text notes
        timestamptz created_at
        timestamptz updated_at
    }

    INVESTIGATION_FINDINGS {
        uuid investigation_id PK, FK
        uuid finding_id PK, FK
    }

    REMEDIATION_RECORDS {
        uuid id PK
        uuid asset_id FK
        uuid vulnerability_id FK
        varchar status
        text description
        timestamptz created_at
        timestamptz updated_at
        timestamptz validated_at
    }

    REMEDIATION_EVIDENCE {
        uuid id PK
        uuid remediation_record_id FK
        uuid observation_id FK
        varchar evidence_role
        timestamptz created_at
    }

    REMEDIATION_STATUS_HISTORY {
        uuid id PK
        uuid remediation_record_id FK
        varchar previous_status
        varchar new_status
        text justification
        timestamptz changed_at
    }

    FINDING_TRANSITIONS {
        uuid id PK
        uuid finding_id FK
        varchar previous_status
        varchar new_status
        text justification
        varchar source
        timestamptz changed_at
    }

    INVESTIGATIONS ||--o{ INVESTIGATION_FINDINGS : reune
    FINDINGS ||--o{ INVESTIGATION_FINDINGS : participa
    ASSETS ||--o{ REMEDIATION_RECORDS : recebe
    VULNERABILITIES ||--o{ REMEDIATION_RECORDS : trata
    REMEDIATION_RECORDS ||--o{ REMEDIATION_EVIDENCE : possui
    ASSET_OBSERVATIONS ||--o{ REMEDIATION_EVIDENCE : comprova
    REMEDIATION_RECORDS ||--o{ REMEDIATION_STATUS_HISTORY : registra
    FINDINGS ||--o{ FINDING_TRANSITIONS : possui
```

O diagrama representa apenas a estrutura conceitual planejada. Ele não indica tabelas existentes no banco atual.

## 9 | Integridade e preservação do histórico

### 9.1 | Garantias implementadas

As estruturas existentes no banco de dados adotam as seguintes regras:

- Chaves estrangeiras impedem referências a registros inexistentes
- Exclusões relacionadas às evidências e aos históricos são restringidas por `ON DELETE RESTRICT`
- Identificadores de origem e impressões digitais possuem unicidade condicionada ao lote de importação
- Uma observação pode possuir no máximo uma decisão confirmada e ativa
- Avaliações automáticas permanecem separadas das decisões humanas
- Decisões substituídas permanecem registradas e relacionadas por `superseded_by_id`
- Uma decisão não pode referenciar diretamente a si mesma
- Dados originais das observações são preservados em `raw_data`
- Um achado aberto não pode compartilhar sua `identity_key` com outro achado aberto
- As datas de resolução e descarte dos achados devem respeitar o estado correspondente
- A autorreferência direta de um achado recorrente é impedida
- Ocorrências de vulnerabilidades são preservadas individualmente

### 9.2 | Garantias ainda planejadas

As seguintes necessidades dependem de estruturas ou definições que ainda não foram implementadas:

- Histórico persistente das transições de estado dos achados por meio de `FindingTransition`
- Registro do evento inicial `OPEN` na criação do Finding
- Atualização do Finding e registro da transição correspondente na mesma transação
- Preservação do histórico de estados das remediações por meio de `RemediationStatusHistory`
- Garantias técnicas de imutabilidade dos registros históricos
- Critérios definitivos para a composição da `identity_key` de cada tipo de achado
- Contrato verificável de cobertura das execuções de coleta para sustentar conclusões sobre ausência de ativos ou vulnerabilidades

A existência de uma regra documentada nesta seção não significa que ela já esteja protegida por uma constraint ou mecanismo específico do banco de dados.

## 10 | Pontos em aberto

Algumas definições dependem da implementação dos próximos fluxos:

- Estrutura detalhada do escopo das execuções de coleta
- Estratégia de identificação de vulnerabilidades sem CVE
- Critérios para identificar atributos estáveis de um ativo
- Estratégia de geração da impressão digital de registros
- Composição da `identity_key` para cada tipo de achado e algoritmo de geração
- Identificadores confiáveis para consolidar achados de cada tipo
- Representação de grupos de ativos candidatos a duplicidade
- Estrutura para preservar valores anteriores e novos em mudanças de atributos
- Contrato de cobertura das execuções de coleta
- Critérios de detecção e resolução para os tipos de achado relacionados a vulnerabilidades
- Estrutura e ciclo de vida das investigações
- Estrutura de evidências e histórico das remediações
- Mecanismo técnico para proteger a imutabilidade dos históricos

Essas definições deverão considerar os formatos reais das fontes e os cenários de investigação, sem presumir atributos ou comportamentos que ainda não foram implementados.

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | MODELO DE DADOS | 0.7</sub>