# LASTRO
### Investigation Flow

`DOCUMENTATION` | `INVESTIGATION FLOW` | `VERSION 0.5`

---

## 01 | An investigation starts before a finding

Reliable analysis depends on knowing what was received, where it came from, and in what context. For this reason, the process starts with data import, before discrepancies are identified.

The flow below describes the intended Lastro process. It distinguishes implemented steps from those that still require integration or development.

```mermaid
flowchart TD
    A["Select source and file"] --> B["Validate structure"]
    B --> C{"Is the file valid?"}
    C -->|No| D["Record failure or rejections"]
    C -->|Yes| E["Calculate hash and check for duplicates"]
    E --> F["Register import"]
    F --> G["Preserve accepted observations"]
    G --> I["Search for candidate observations"]
    I --> J["Compare available attributes"]
    J --> K["Generate automated assessments"]
    K --> H["Review import result"]
    K -.-> L["Review and decide association"]
    L -.-> M["Identify discrepancies"]
    M -.-> N["Create or update finding"]
    N -.-> O["Open investigation"]
    O -.-> P["Examine evidence"]
    P -.-> Q["Record conclusion and history"]
```

Solid lines represent the implemented import and automated assessment generation workflow. Dashed lines represent activities that still require development or integration, such as human decisions about associations and the subsequent investigation steps.

## 02 | Receiving and validating data

The analyst selects a data source and uploads a CSV file. Lastro validates the format and known fields, calculates the file hash, and processes the records.

Valid records may be stored even when other records in the same file are rejected. Rejected records retain the reasons that prevented their processing.

The processing workflow normalizes known fields, preserves the original data, and records the import result. Duplicate detection uses the file hash.

CSV import is already implemented, including validation, normalization, preservation of original data, rejection records, and duplicate file detection.

JSON import has not yet been implemented.

## 03 | Observations and reconciliation

Each accepted record creates an observation linked to its data source and import batch. The observation preserves normalized attributes, original data, and the timestamp provided by the source.

The candidate search considers exclusively observations associated with active, human-confirmed decisions. A decision is considered active when `status = CONFIRMED` and `superseded_by_id IS NULL`. Previous automated assessments are not used as identity confirmation or as a source of new candidates.

The search uses hostname or MAC address to locate possible matches. An IP address alone is not sufficient to identify an asset. Candidate observations are grouped by asset, allowing related historical records to be reviewed.

The comparison between observations considers hostname and MAC address as principal identifiers, and IP address as a complementary attribute. At least one matching principal identifier is required to produce an assessment.

The comparison supports three classifications:

- `CONFIRMED`: hostname and MAC address match, with no divergence between these principal identifiers
- `PROBABLE`: hostname or MAC address matches, while the other principal identifier is unavailable
- `CONFLICTING`: one principal identifier matches, but another available principal identifier has a different value

IP address differences are recorded as attribute divergences, but do not determine the classification on their own. An IP address match without a hostname or MAC address match is not sufficient to produce an assessment.

Each comparison records three groups of information:

- `matching_attributes`: attributes that match between the observations
- `divergent_attributes`: available attributes with different values
- `unavailable_attributes`: attributes missing from at least one observation and therefore unavailable for comparison

Each recorded attribute includes a description explaining its classification. These details form the assessment reasons and are stored in a JSON structure. Missing information is treated as unavailable, not as a divergence.

The comparison does not use the operating system or observation timestamp as classification criteria.

The `ReconciliationAssessment` model stores the classification, assessment reasons, analyzed observation, candidate asset, the specific candidate observation used in the comparison, and the assessment timestamp.

During CSV import, each new valid observation is compared with candidate observations associated with active, human-confirmed decisions. An assessment is generated for each pair that meets the matching criteria. Assessment generation and persistence occur within the same transaction as the import. Reimports of previously recognized files do not generate new assessments.

The `ReconciliationDecision` model keeps human decisions separate from automated assessments. It records the status, justification, decision date, and any previous decision it supersedes.

The analyst interface and decision workflow have not yet been implemented. Once developed, they must allow analysts to review automated assessments, compare attributes, access original source data, and preserve association history. The automated `CONFIRMED` classification does not create or confirm a human decision.

## 04 | Identifying discrepancies

After reconciliation, Lastro is expected to assess whether a situation requires follow-up.

An isolated IP address change must not automatically be treated as a problem. Differences in identity attributes must be evaluated considering which information is available and how reliable the match is.

An asset's absence can only be assessed when the scope and coverage of the collections allow a valid comparison. Likewise, the absence of a vulnerability in a later report does not prove that it was fixed without sufficient evidence.

When a discrepancy already has an open finding, new evidence should be associated with it. If a resolved situation occurs again, a new finding may be created with a reference to the previous history.

Finding models and their associations with observations already exist. However, the automatic rules for identifying, creating, and updating findings have not yet been implemented.

## 05 | Investigation

An investigation is expected to bring together related findings and allow the analyst to record context, analysis, and conclusions.

The interface should allow navigation through the relationships between findings, observations, data sources, imports, scan executions, and reconciliation decisions.

Notes complement records but do not replace source evidence. Closing an investigation must not delete findings, observations, or previous decisions.

Investigation entities and their corresponding workflow have not yet been implemented.

## 06 | Remediation validation

When a correction is declared, the analyst should be able to record a remediation associated with the asset and vulnerability.

The remediation must preserve its declared status, the evidence used for validation, the result, and the analyst's justification.

A new collection may provide evidence of correction, provided its coverage is sufficient to support that conclusion.

If the vulnerability appears again, Lastro must record the new detection without deleting the previous remediation history.

The remediation model and workflow are still planned.

## 07 | What the interface must make visible

During an investigation, the analyst should be able to answer:

- What information originated the discrepancy?
- Which tool produced the record?
- When was the information observed and imported?
- Which attributes were compared?
- Which values were normalized, and what were their original values?
- Was the match assessed automatically or decided by the analyst?
- What was the scope of the collection?
- Which evidence supports the finding?
- What changed since the previous analysis?
- Is there a related previous finding?

If the data does not allow one of these questions to be answered, the interface must show that limitation rather than suggest a conclusion.

---

<sub>LASTRO | TECHNICAL DOCUMENTATION | INVESTIGATION FLOW | 0.5</sub>