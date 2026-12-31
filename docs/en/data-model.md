# Lastro
### Data Model
`DOCUMENTATION` | `DATA MODEL` | `VERSION 0.7`

## 1 | Overview

Lastro's data model separates four main concepts:

- **Observation:** information received from an external source
- **Asset:** a logical identity to which observations can be associated
- **Reconciliation assessment:** an automated evaluation of a possible match
- **Reconciliation decision:** a decision recorded by an analyst

This separation makes it possible to preserve source and observation history without automatically turning a probable match into a definitive association.

This document distinguishes structures already implemented in the database from entities that are still planned.

## 2 | Data sources and scans

### 2.1 | DataSource

Represents a source of information used by Lastro.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | UUID | Yes | Source identifier |
| `name` | VARCHAR(120) | Yes | Source name |
| `source_type` | ENUM | Yes | Source type |
| `description` | VARCHAR(500) | No | Source description |
| `is_active` | BOOLEAN | Yes | Indicates whether the source is active |
| `created_at` | TIMESTAMPTZ | Yes | Creation timestamp |
| `updated_at` | TIMESTAMPTZ | Yes | Last update timestamp |

Available source types:

- `inventory`
- `cmdb`
- `discovery`
- `vulnerability_scanner`
- `other`

A source can have multiple import batches, scan executions, and observations.

### 2.2 | ScanExecution

Represents a scan execution associated with a source.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | UUID | Yes | Execution identifier |
| `data_source_id` | UUID | Yes | Source responsible for the scan |
| `started_at` | TIMESTAMPTZ | Yes | Execution start time |
| `finished_at` | TIMESTAMPTZ | No | Execution finish time |
| `status` | ENUM | Yes | Execution result |
| `scope` | JSONB | No | Scan scope |
| `created_at` | TIMESTAMPTZ | Yes | Creation timestamp |

Available statuses:

- `completed`
- `partial`
- `failed`

An execution belongs to one source and can be associated with multiple import batches and vulnerability occurrences.

The scope is stored as JSONB. Its detailed structure still depends on the implementation of comparison scenarios. The absence of a record can only be interpreted in the context of scan coverage and scope.

### 2.3 | ImportBatch

Represents the import of a file received from a source.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | UUID | Yes | Import identifier |
| `data_source_id` | UUID | Yes | Data source |
| `scan_execution_id` | UUID | No | Associated scan execution |
| `filename` | VARCHAR(255) | Yes | File name |
| `file_hash` | VARCHAR(64) | Yes | File SHA-256 hash |
| `status` | ENUM | Yes | Processing status |
| `total_records` | INTEGER | Yes | Total number of records |
| `processed_records` | INTEGER | Yes | Number of processed records |
| `error_details` | JSONB | No | Details of encountered errors |
| `imported_at` | TIMESTAMPTZ | Yes | Import timestamp |

Available statuses:

- `pending`
- `processing`
- `completed`
- `completed_with_errors`
- `failed`

An import belongs to a source and may be associated with a scan execution. This association is optional because inventory files, for example, can be imported without a corresponding discovery execution.

The file hash has a non-unique database index. This index does not establish a uniqueness constraint.

## 3 | Assets and observations

### 3.1 | Asset

Represents the logical identity of an asset.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | UUID | Yes | Asset identifier |
| `label` | VARCHAR(255) | No | Assigned name or identifier |
| `notes` | VARCHAR(2000) | No | Notes |
| `created_at` | TIMESTAMPTZ | Yes | Creation timestamp |
| `updated_at` | TIMESTAMPTZ | Yes | Last update timestamp |

An asset has no direct relationship with `AssetObservation`. Its association with observations is established through reconciliation decisions and assessments that reference candidate assets.

Observed technical attributes should not be treated as permanent asset properties without considering their source and collection time.

### 3.2 | AssetObservation

Represents a record received from an external source.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | UUID | Yes | Observation identifier |
| `data_source_id` | UUID | Yes | Source of origin |
| `import_batch_id` | UUID | No | Associated import batch |
| `source_record_id` | VARCHAR(255) | No | Original record identifier |
| `record_fingerprint` | VARCHAR(64) | No | Record fingerprint |
| `observed_at` | TIMESTAMPTZ | No | Observation timestamp |
| `hostname` | VARCHAR(253) | No | Observed hostname |
| `ip_address` | INET | No | Observed IP address |
| `mac_address` | VARCHAR(17) | No | Observed MAC address |
| `operating_system` | VARCHAR(255) | No | Observed operating system |
| `raw_data` | JSONB | Yes | Original received data |
| `created_at` | TIMESTAMPTZ | Yes | Timestamp when the record was stored in Lastro |

An observation always belongs to a source, but it can exist without an associated import batch.

`source_record_id` and `record_fingerprint` have conditional uniqueness constraints within an import batch:

- The combination of `import_batch_id` and `source_record_id` cannot be repeated when both fields are populated
- The combination of `import_batch_id` and `record_fingerprint` cannot be repeated when both fields are populated

These constraints do not establish global uniqueness per source. The same original identifier may appear in different batches.

The fingerprint helps identify duplicate records within an import context. It does not represent the identity of an asset.

Original data is preserved in `raw_data`, regardless of any normalization applied to known fields.

## 4 | Asset reconciliation

### 4.1 | ReconciliationAssessment

Represents an automated evaluation of a possible match between an observation and a candidate asset.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | UUID | Yes | Assessment identifier |
| `observation_id` | UUID | Yes | Evaluated observation |
| `candidate_asset_id` | UUID | Yes | Candidate asset |
| `candidate_observation_id` | UUID | No | Candidate observation used in the comparison |
| `classification` | ENUM | Yes | Match classification |
| `reasons` | JSONB | Yes | Compared attributes and assessment explanations |
| `evaluated_at` | TIMESTAMPTZ | Yes | Assessment timestamp |

Available classifications:

- `confirmed`
- `probable`
- `conflicting`

The comparison considers hostname, MAC address, and IP address. Hostname and MAC address are the principal identifiers; IP address is complementary.

The classification criteria are:

- `confirmed`: hostname and MAC address match, with no divergence between these identifiers
- `probable`: hostname or MAC address matches, but another principal identifier is unavailable
- `conflicting`: one principal identifier matches, but another available principal identifier has a different value

An IP address divergence is recorded but does not independently determine the `conflicting` classification. An IP address match without a hostname or MAC address match is not sufficient to produce an assessment.

The `reasons` field uses JSONB to separate the evaluated attributes into three groups:

- `matching_attributes`: attributes whose values match
- `divergent_attributes`: available attributes whose values differ
- `unavailable_attributes`: attributes that could not be compared due to missing information

Each item contains the attribute name and a description of the comparison result.

An observation can have multiple assessments, including assessments for different candidate observations belonging to the same asset. Each assessment records the candidate asset and the specific observation used in the comparison, preserving evidence provenance. There is no uniqueness constraint limiting the number of assessments per evaluated observation and candidate observation combination.

During CSV import, valid observations are compared with observations linked to active, human-confirmed decisions. An assessment is created for each pair that meets the matching criteria. Assessment generation and persistence occur within the same transaction as the import. Reimports of files already recognized do not generate new assessments.

The `candidate_observation_id` field is optional to preserve historical assessments whose candidate observation cannot be reliably determined.

The `confirmed` classification represents the result of the automated assessment. It is not equivalent to a human decision and does not, by itself, establish a definitive association between an observation and an asset.

### 4.2 | ReconciliationDecision

Represents a decision recorded by an analyst about the association between an observation and an asset.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | UUID | Yes | Decision identifier |
| `observation_id` | UUID | Yes | Evaluated observation |
| `asset_id` | UUID | Yes | Associated or evaluated asset |
| `status` | ENUM | Yes | Decision status |
| `justification` | VARCHAR(2000) | No | Analyst's justification |
| `decided_at` | TIMESTAMPTZ | No | Decision timestamp |
| `superseded_by_id` | UUID | No | Decision that replaces this one |
| `created_at` | TIMESTAMPTZ | Yes | Creation timestamp |

Available statuses:

- `pending`
- `confirmed`
- `rejected`

An observation can have multiple historical decisions, but the database allows at most one active confirmed decision per observation.

A confirmed decision is considered active when it has `status = confirmed` and `superseded_by_id IS NULL`.

When a decision is replaced, the previous record is preserved and points to the new decision through `superseded_by_id`. This field maintains the replacement chain between decisions; it is not a general history of finding status transitions.

The database prevents a decision from directly referencing itself. This constraint does not represent general cycle validation across multiple decisions.

Automated assessments and human decisions remain in separate structures.

## 5 | Vulnerabilities

### 5.1 | Vulnerability

Represents a vulnerability identified by a source.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | UUID | Yes | Vulnerability identifier |
| `cve_id` | VARCHAR(32) | No | CVE identifier |
| `description` | TEXT | No | Description |
| `cvss_version` | VARCHAR(10) | No | CVSS version |
| `cvss_score` | NUMERIC(3,1) | No | CVSS score |
| `severity` | VARCHAR(20) | No | Reported severity |
| `source` | VARCHAR(120) | Yes | Information source |
| `updated_at` | TIMESTAMPTZ | Yes | Last update timestamp |

When provided, the CVSS score must be between 0 and 10.

The `cve_id` has a uniqueness constraint only when populated. Records without a CVE do not currently have an equivalent unique identification key.

The identification strategy for vulnerabilities without a CVE will depend on the formats and identifiers provided by the sources.

### 5.2 | VulnerabilityOccurrence

Represents the detection of a vulnerability in an asset observation.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | UUID | Yes | Occurrence identifier |
| `vulnerability_id` | UUID | Yes | Identified vulnerability |
| `asset_observation_id` | UUID | Yes | Related observation |
| `scan_execution_id` | UUID | No | Associated scan execution |
| `detected_at` | TIMESTAMPTZ | No | Detection timestamp |

Each occurrence associates one vulnerability with one observation. The scan execution is optional.

Occurrence history must be preserved to support recurrence analysis and remediation verification.

## 6 | Findings and evidence

### 6.1 | Finding

Represents an inconsistency or situation identified during an investigation.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | UUID | Yes | Finding identifier |
| `finding_type` | ENUM | Yes | Finding type |
| `status` | ENUM | Yes | Current status |
| `identity_key` | VARCHAR(64) | Yes | Finding identity key |
| `title` | VARCHAR(255) | Yes | Title |
| `description` | VARCHAR(2000) | Yes | Description |
| `first_detected_at` | TIMESTAMPTZ | Yes | First detection |
| `last_detected_at` | TIMESTAMPTZ | Yes | Most recent detection |
| `resolved_at` | TIMESTAMPTZ | No | Resolution timestamp |
| `dismissed_at` | TIMESTAMPTZ | No | Dismissal timestamp |
| `recurrence_of_id` | UUID | No | Related previous finding |
| `created_at` | TIMESTAMPTZ | Yes | Creation timestamp |
| `updated_at` | TIMESTAMPTZ | Yes | Last update timestamp |

Available types:

- `asset_not_in_inventory`
- `asset_identity_conflict`
- `asset_attribute_changed`
- `asset_not_observed`
- `possible_duplicate_asset`
- `vulnerability_still_present`
- `vulnerability_not_observed`

Available statuses:

- `open`
- `resolved`
- `dismissed`

The `identity_key` helps identify the continuity of a finding. The field supports values of up to 64 characters, but its definitive composition has not yet been established. The criteria must be specific to each finding type and consider stable elements of the situation, not just its textual description. The normalization strategy and the algorithm used to generate the key also remain open decisions.

The database allows only one open finding per `identity_key`.

Resolution and dismissal timestamps must be consistent with the finding status:

- An open finding has neither `resolved_at` nor `dismissed_at`
- A resolved finding has `resolved_at` and no `dismissed_at`
- A dismissed finding has `dismissed_at` and no `resolved_at`

`recurrence_of_id` allows a recurring finding to be linked to a previous finding. The database prevents direct self-reference but does not implement general cycle validation.

The current model does not include a confidence score or an implemented status history table. A `FindingTransition` entity is planned to record the initial state and subsequent status changes.

### 6.2 | FindingObservation

The relationship between findings and observations is implemented through the `finding_observations` association table.

| Field | Type | Required | Description |
|---|---|---|---|
| `finding_id` | UUID | Yes | Related finding |
| `observation_id` | UUID | Yes | Observation used as evidence |

Both fields form a composite primary key.

The relationship is many-to-many:

- A finding can be associated with multiple observations
- An observation can serve as evidence for multiple findings

The table has no separate identifier, timestamp, justification, or field to classify the individual role of the evidence. It only establishes the relationship between a finding and an observation.

### 6.3 | FindingTransition

A dedicated entity for finding status history is planned. Its fields and behavior are described in section 8.6.

## 7 | Diagram of implemented entities

The diagram presents the tables currently in the database, their main attributes, data types, and relationships.

```mermaid id="b7j5mw"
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

    DATA_SOURCES ||--o{ SCAN_EXECUTIONS : has
    DATA_SOURCES ||--o{ IMPORT_BATCHES : originates
    DATA_SOURCES ||--o{ ASSET_OBSERVATIONS : informs
    SCAN_EXECUTIONS o|--o{ IMPORT_BATCHES : groups
    SCAN_EXECUTIONS o|--o{ VULNERABILITY_OCCURRENCES : records
    IMPORT_BATCHES o|--o{ ASSET_OBSERVATIONS : receives
    ASSET_OBSERVATIONS ||--o{ RECONCILIATION_ASSESSMENTS : evaluated
    ASSETS ||--o{ RECONCILIATION_ASSESSMENTS : candidate
    ASSET_OBSERVATIONS o|--o{ RECONCILIATION_ASSESSMENTS : candidate_observation
    ASSET_OBSERVATIONS ||--o{ RECONCILIATION_DECISIONS : evaluated
    ASSETS ||--o{ RECONCILIATION_DECISIONS : associated
    RECONCILIATION_DECISIONS o|--o{ RECONCILIATION_DECISIONS : supersedes
    VULNERABILITIES ||--o{ VULNERABILITY_OCCURRENCES : identified
    ASSET_OBSERVATIONS ||--o{ VULNERABILITY_OCCURRENCES : records
    FINDINGS ||--o{ FINDING_OBSERVATIONS : has
    ASSET_OBSERVATIONS ||--o{ FINDING_OBSERVATIONS : evidences
    FINDINGS o|--o{ FINDINGS : recurrence
```

Optional fields are shown in the diagram without an individual nullability indicator. Whether each field is required is detailed in the tables in the previous sections.

The foreign keys in the finding and finding-evidence relationships use `ON DELETE RESTRICT`, preserving related records and preventing deletions that could compromise their history. Findings do not have a direct foreign key to `Vulnerability` or `VulnerabilityOccurrence`; vulnerability evidence is associated through `AssetObservation`, which can also be related to vulnerability occurrences.

## 8 | Planned entities

The entities in this section do not yet have implemented models or migrations. They represent structures planned for later stages of the project.

### 8.1 | Investigation

Will represent an investigation that brings together related findings.

Initially planned fields:

- `id`
- `title`
- `status`
- `notes`
- `created_at`
- `updated_at`

### 8.2 | InvestigationFinding

Will represent the association between investigations and findings, allowing an investigation to include multiple findings and a finding to participate in more than one investigation.

Initially planned fields:

- `investigation_id`
- `finding_id`

### 8.3 | RemediationRecord

Will represent a remediation action related to an asset and a vulnerability.

Initially planned fields:

- `id`
- `asset_id`
- `vulnerability_id`
- `status`
- `description`
- `created_at`
- `updated_at`
- `validated_at`

Initially planned statuses:

- `declared`
- `in_validation`
- `validated`
- `rejected`

### 8.4 | RemediationEvidence

Will represent observations used as evidence for a remediation action.

Initially planned fields:

- `id`
- `remediation_record_id`
- `observation_id`
- `evidence_role`
- `created_at`

### 8.5 | RemediationStatusHistory

Will represent the history of remediation status changes.

Initially planned fields:

- `id`
- `remediation_record_id`
- `previous_status`
- `new_status`
- `justification`
- `changed_at`

When a vulnerability is detected again after a remediation has been validated, a new occurrence must be recorded. Previous history will not be erased.

### 8.6 | FindingTransition

Will represent the history of status changes for a finding.

Initially planned fields:

- `id`
- `finding_id`
- `previous_status`
- `new_status`
- `justification`
- `source`
- `changed_at`

`previous_status` will be nullable for the initial event that records the creation of a finding with `OPEN` status. This record represents an opening event, not a transition between two existing states.

The `source` field will identify whether the transition was generated by the system (`system`) or recorded by an analyst (`analyst`).

The transition history is not implemented in the database yet.

### 8.7 | Diagram of planned entities

```mermaid id="c8k2vp"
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

    INVESTIGATIONS ||--o{ INVESTIGATION_FINDINGS : groups
    FINDINGS ||--o{ INVESTIGATION_FINDINGS : participates
    ASSETS ||--o{ REMEDIATION_RECORDS : receives
    VULNERABILITIES ||--o{ REMEDIATION_RECORDS : addresses
    REMEDIATION_RECORDS ||--o{ REMEDIATION_EVIDENCE : has
    ASSET_OBSERVATIONS ||--o{ REMEDIATION_EVIDENCE : supports
    REMEDIATION_RECORDS ||--o{ REMEDIATION_STATUS_HISTORY : records
    FINDINGS ||--o{ FINDING_TRANSITIONS : records
```

This diagram represents only the planned conceptual structure. It does not indicate tables currently present in the database.

## 9 | Integrity and history preservation

### 9.1 | Implemented guarantees

The database currently enforces the following integrity rules:

- Foreign keys prevent references to nonexistent records
- Finding and finding-evidence relationships use `ON DELETE RESTRICT`
- Source identifiers and fingerprints have conditional uniqueness constraints scoped to an import batch
- An observation can have at most one active confirmed decision
- Automated assessments remain separate from human decisions
- Superseded decisions remain recorded
- A decision cannot directly reference itself
- Original observation data is preserved
- An open finding cannot share its `identity_key` with another open finding
- Finding status timestamps must be consistent with the current status
- A finding cannot directly reference itself as its recurrence
- Vulnerability occurrences are preserved individually

### 9.2 | Planned guarantees

The following rules still depend on the implementation of planned structures and workflows:

- Finding status transitions must be recorded without erasing previous events
- The initial `OPEN` event must be recorded when a finding is created
- Finding updates and their corresponding transition records must be persisted in the same transaction
- Remediation status changes must have a dedicated history
- The immutability of historical transition records must be enforced by the persistence layer

## 10 | Open items

Some definitions depend on the implementation of upcoming workflows:

- Detailed scope structure for scan executions
- Identification strategy for vulnerabilities without a CVE
- Criteria for identifying stable asset attributes
- Record fingerprint generation strategy
- Investigation structure and lifecycle
- Remediation evidence and history structure

These definitions must consider the actual source formats and investigation scenarios, without assuming attributes or behaviors that have not yet been implemented.

<sub>LASTRO | TECHNICAL DOCUMENTATION | DATA MODEL | 0.7</sub>