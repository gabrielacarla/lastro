# Lastro
### Application Requirements and Behavior

> The record shows what was found. The history helps explain what happened.

`DOCUMENTATION` | `REQUIREMENTS` | `VERSION 0.4`

---

## 01 | Starting point

Inventories, discovery tools, and scanners describe different parts of an infrastructure. Each records what it was able to observe, according to its own criteria and at a particular point in time.

The problem begins when this information does not match.

A device appears in one tool but not in the inventory. An IP address starts identifying another device. A vulnerability remains present after a fix has been declared. An asset disappears from a collection even though nobody has confirmed its deactivation.

**Lastro** brings these records together to investigate discrepancies, track changes, and preserve the evidence supporting each conclusion.

It does not aim to replace the tools that produce the data. Its role begins after collection: understanding where information came from, comparing it with other records, and showing what can and cannot be concluded from it.

## 02 | The path of a record

The workflow follows a sequence: receive information, preserve its origin, compare observations, and allow the analyst to examine the results.

```mermaid
flowchart TD
    A["Data sources"] --> B["Import"]
    B --> C["Observations"]
    C --> D["Reconciliation"]
    D --> E["Findings"]
    E --> F["Investigation"]
    F --> G["Conclusion and history"]
```

Each stage must preserve its relationship with the previous one. A finding must not lose its reference to the observation that originated it, just as a reconciliation decision must identify the records that were compared.

### 2.1 | Receive data without losing its origin

The first version will accept CSV and JSON files from registered data sources. Interpretation will depend on known structures previously defined for each data type. The application must not assume that every CSV or JSON file has a recognizable format.

Each import must record the source, filename, SHA-256 hash, processing time, status, number of received, processed, and rejected records, and error details.

The processing statuses will be:

| Status | Meaning |
|---|---|
| `PENDING` | Awaiting processing |
| `PROCESSING` | Currently processing |
| `COMPLETED` | Completed without errors |
| `COMPLETED_WITH_ERRORS` | Completed with rejected records |
| `FAILED` | Processing was not completed |

Validation must not prevent valid records from being processed when only part of the file contains errors. Rejected records must retain the reason for rejection. Retrying a processing operation must not duplicate observations that have already been accepted.

**Repeating an import does not necessarily mean a new collection.**

The hash identifies the content but does not determine when the data was collected. If the same tool produces identical files on different days, they may still represent distinct observations.

When the source provides an execution identifier, it must be preserved. When no such identifier is available, the analyst must decide whether the file represents a new collection or a re-import. Lastro must present possible repetitions for comparison without making that decision on its own.

Re-imports must be idempotent. A new collection must generate new observations, even when its data is identical to previous records.

### 2.2 | An observation is not the asset

An incoming record represents what a data source reported. It does not automatically represent an already known device.

Lastro must compare available attributes to assess possible matches. These include hostname, IP address, MAC address, operating system, source-specific identifiers, and observation history.

No single attribute must be used as definitive identification. The assessment must consider the combination of available identifiers and preserve the information supporting its result.

Classifications must follow these criteria:

| Classification | Criteria |
|---|---|
| `CONFIRMED` | Hostname and MAC match, with no divergence in either principal identifier |
| `PROBABLE` | Hostname or MAC matches, with no divergence in the other available principal identifier |
| `CONFLICTING` | One principal identifier matches while the other diverges, when both are available |

An IP address difference must be recorded as an attribute divergence, but it must not determine a `CONFLICTING` classification on its own. IP addresses may change or be reused.

Missing attributes must be treated as unavailable, not as divergences. Lack of information is not evidence of incompatibility.

Each assessment's justifications must make it possible to identify:

- Matching attributes
- Divergent attributes
- Unavailable attributes
- Explanation of the criteria supporting the classification

This classification represents the assessment of the data, not a human decision. A probable match may be confirmed, rejected, or left pending by the analyst. Each decision must record its outcome, justification, and date.

Candidate searches must consider observations associated with active, human-confirmed decisions. Previous automatic assessments must not be used as identity confirmation or as the source of new candidates.

The `ReconciliationAssessment` model must retain the assessed observation, candidate asset, classification, justifications, and assessment date, independently of human decisions.

In the current implementation, the initial comparison uses hostname, MAC, and IP and returns the `CONFIRMED` and `PROBABLE` classifications. Candidate searches consider hostname and MAC without using IP alone. The `CONFLICTING` classification, structured recording of matching, divergent, and unavailable attributes, and integration of automatic assessment generation and persistence into the import workflow have not yet been implemented.

> **Failing to find a match does not mean finding a new asset.** An observation may remain without a confirmed association until sufficient evidence is available.

If a confirmed association needs to be corrected, the previous decision must remain in the history. The new decision must point to the previous one without deleting or overwriting what happened.

An observation must not have more than one active confirmed association at the same time.

### 2.3 | What changes between collections

Observations must be comparable without losing their original values.

Lastro will retain the received content and normalized values in separate fields. Hostnames may be converted to a comparison standard, IP addresses must be validated and represented canonically, and MAC addresses must follow a consistent representation.

Normalization must not modify the original evidence.

Two distinct timestamps will also be retained:

- `observed_at`: when the source observed the information
- `created_at`: when the record was stored in Lastro

This distinction makes it possible to reconstruct the sequence of events without confusing collection time with processing time.

## 03 | When a discrepancy becomes a finding

Not every change represents a problem. An IP address may change legitimately, a hostname may be updated, and a tool may fail to find a device due to limitations in its own collection process.

Lastro must identify relevant discrepancies without turning every change into an alert.

| Type | Identified situation |
|---|---|
| `ASSET_NOT_IN_INVENTORY` | Discovered asset without a confirmed match in the inventory |
| `ASSET_IDENTITY_CONFLICT` | Conflict between identification attributes |
| `ASSET_ATTRIBUTE_CHANGED` | Relevant change between observations |
| `ASSET_NOT_OBSERVED` | Asset not found in a comparable collection |
| `POSSIBLE_DUPLICATE_ASSET` | Records that may refer to the same asset |
| `VULNERABILITY_STILL_PRESENT` | Vulnerability found after a declared fix |
| `VULNERABILITY_NOT_OBSERVED` | Vulnerability not found in a collection with adequate coverage |

A finding must retain its type, description, identification key, and detection and resolution dates. The assessment of supporting evidence must consider the degree of confidence without treating it as a field that already exists in the current model.

The implemented finding statuses are `OPEN`, `RESOLVED`, and `DISMISSED`. The current model does not have intermediate investigation or confirmation statuses.

| Status | Usage |
|---|---|
| `OPEN` | Awaiting analysis |
| `RESOLVED` | Problem resolved |
| `DISMISSED` | Identification dismissed |

The same discrepancy must not generate duplicate findings on every new import. While it remains open, new evidence must be associated with the existing record.

If the problem reappears after being resolved or dismissed, a new finding may be created and linked to the previous one through `recurrence_of_id`.

### 3.1 | Absence requires context

A collection represents only what the tool was able to examine.

For this reason, each scan execution must record its source, start time, end time, status, and scope. An execution may be completed, partial, or failed.

Comparisons between executions will depend on scope compatibility. In the first version, absence may support a conclusion only when the scopes are equivalent and there is sufficient coverage for the analysis.

> A device not found in a partial collection cannot be treated as deactivated. A vulnerability missing from a report cannot be considered fixed without evidence that the relevant asset and scope were examined.

Lastro must indicate when the available data is insufficient to determine whether a change, absence, or resolution occurred.

## 04 | Investigation means being able to trace back to the source

A finding identifies something that requires attention. An investigation brings together the records needed to understand what happened.

Investigations will be created manually by the analyst. Each investigation may include multiple findings, and a finding may participate in more than one investigation.

Each investigation must contain a title, status, notes, and creation and update dates.

The interface must allow navigation between a finding and its evidence, access to original records, and tracking of decisions made during the analysis.

The lookup path must preserve, when applicable, the data source, originating import, scan execution, original observation, normalized values, match assessments, analyst decisions, related findings, and change history.

Evidence must retain references to the records from which it originated. Storing only a textual description without allowing its provenance to be identified is not sufficient.

The interface must prioritize the readability of these relationships. Charts, indicators, and summaries may be included when they help the investigation, but they will not be the center of the application.

## 05 | Vulnerabilities do not end with a declared fix

A vulnerability may be identified in different scan executions. Each detection must remain recorded without replacing previous ones.

The vulnerability record contains the CVE, description, CVSS version, score, severity, source, and update date. The source is required, and the CVSS score, when provided, must be between 0 and 10. When available, Lastro may complement this data through the NVD while preserving the origin of the information.

The CVSS score will not be treated as a definitive priority. The assessment also depends on the affected asset, its exposure, and the context of the finding.

### 5.1 | The remediation lifecycle

| Status | Meaning |
|---|---|
| `DECLARED` | Fix reported but not yet validated |
| `IN_VALIDATION` | Evidence under review |
| `VALIDATED` | Fix supported by evidence |
| `REJECTED` | Fix not confirmed |

A remediation record must relate the asset, vulnerability, fix description, status, and relevant dates.

Status changes must retain their history, including the previous status, new status, justification, and date. Evidence used for validation must point to its source records.

A new scan may support validation provided that it examined the relevant asset and scope. The mere absence of a vulnerability from a report is not sufficient.

If the vulnerability reappears after a fix has been validated, Lastro must record a new detection and preserve the history of the previous remediation.

## 06 | The past must not be overwritten

The current state of an asset or finding does not tell the whole story.

Observations, association decisions, findings, investigations, and remediations must preserve the relationships needed to reconstruct what happened over time.

A corrected decision must generate a new decision. A status change must generate a historical record. A new detection must remain separate from previous ones.

The integrity of this information will be protected through foreign keys, uniqueness constraints, and deletion rules compatible with evidence preservation.

Records must not be removed when doing so would compromise decisions, investigations, or the traceability of a conclusion.

## 07 | Execution environment

Lastro will be a local application, running on Windows or Linux, without requiring paid hosting or cloud infrastructure for its core functions.

| Layer | Technology |
|---|---|
| Interface | React, TypeScript, and Vite |
| API | Python and FastAPI |
| Persistence | PostgreSQL |
| ORM and validation | SQLAlchemy and Pydantic |
| Migrations | Alembic |
| Environment | Docker and Docker Compose |
| API tests | Pytest |
| Interface tests | Vitest |
| API contract | OpenAPI |

The interface will consume a local REST API. Data must remain available after restarts, and import or validation errors must be presented clearly.

Integrations with external sources, such as the NVD, must not compromise already stored records when those sources are unavailable.

The first version will be used by a single analyst. There will be no authentication, account registration, user management, or role-based permissions at this stage.

## 08 | Scope limitations of this version

Lastro will receive and analyze information produced by authorized tools. It will not be responsible for managing agents, executing fixes on devices, or replacing discovery and scanning tools.

Any future integration with Nmap will be restricted to laboratory environments and authorized targets.

The following are also outside this initial definition: cloud operation, user and permission management, automated remediation, automatic incident response, advanced risk prioritization, and direct integrations with tools that have not yet been defined.

The possibility of future integration does not mean that it has already been implemented. Each new data source must have its format and behavior defined before being incorporated.

## 09 | Decisions dependent on implementation

Some details must be validated using real files and behavior tests.

| Decision | What remains to be defined |
|---|---|
| Initial data sources | Tools and formats supported in the first version |
| Scan scope | Representation of IPs, CIDRs, and target lists |
| Reconciliation | Minimum criteria for each classification and conflict identification |
| NVD | Data lookup and update policy |
| Import | Format-specific error handling |

Until these decisions are finalized, behavior must remain conservative. Lastro must preserve what it receives, indicate what it could not determine, and avoid conclusions that are not supported by the evidence.

---

<sub>LASTRO | TECHNICAL DOCUMENTATION | REQUIREMENTS | 0.4</sub>

<sub>Document under consolidation. The described behaviors represent design decisions, not features that have already been implemented or tested.</sub>