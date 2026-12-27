# LASTRO
### Business Rules

`DOCUMENTATION` | `BUSINESS RULES` | `VERSION 0.8`

---

The rules in this document define the expected behavior of Lastro. Whenever a rule has not yet been implemented, this will be stated explicitly to avoid confusing a project decision with an existing feature.

## 01 | Information has an origin

Every received record must retain its reference to the data source and import that originated it. When a related scan execution exists, that relationship must also be preserved.

Original content must not be replaced by normalized values. The application may normalize fields for comparison, but it must keep the received data available for consultation.

`observed_at` and `created_at` represent different points in time. The first indicates when the source observed the information; the second indicates when Lastro stored it.

## 02 | Reimporting must not create duplicates

The file name is not a reliable identifier. A content hash can identify identical files, but it does not, by itself, determine whether two files represent the same collection.

When the source provides an execution identifier, it must be used to provide context for the collection. Without such an identifier, the analyst must choose between registering a new collection and reimporting previously received data.

A reimport must not duplicate accepted observations. A new collection must create new observations, even if the content is identical.

Duplicate records within the same file must be identified by source record ID or by a content and context fingerprint. A source record identifier must be interpreted within its own source, not as a global identifier.

Matching IP addresses or hostnames are not sufficient reasons to discard records.

A partially valid import may store accepted records and separately record rejected ones. A retry must not duplicate records that have already been processed.

## 03 | A match is not a decision

Lastro must evaluate attributes together. IP address, hostname, or MAC address alone cannot determine identity.

Candidate searches must consider exclusively observations associated with active, human-confirmed decisions. A decision is considered active when it has `status = CONFIRMED` and `superseded_by_id IS NULL`. Previous automated assessments must not be used as identity confirmation or as the origin of new candidates.

Identity comparison must consider hostname and MAC address as primary identifiers. IP address may contribute as complementary evidence, but must not determine identity on its own.

Automated assessments must distinguish between:

| Classification | Meaning |
|---|---|
| `CONFIRMED` | Hostname and MAC address match, with no divergence between these identifiers |
| `PROBABLE` | Hostname or MAC address matches, without a divergence in the other available primary identifier |
| `CONFLICTING` | One primary identifier matches while another available primary identifier diverges |

Classification rules must follow these criteria:

- Matching hostname and MAC address result in `CONFIRMED`, provided there is no divergence between these identifiers
- A match on only one primary identifier, without a divergence in the other, results in `PROBABLE`
- A matching hostname with a divergent MAC address, or a matching MAC address with a divergent hostname, results in `CONFLICTING`
- A missing attribute must not be interpreted as a divergence
- IP address differences must be recorded as attribute divergences, but must not independently determine the `CONFLICTING` classification
- An IP address match alone is not sufficient to generate an identity assessment

Each assessment must record matching, divergent, and unavailable attributes, along with the reasons supporting its classification. It must also preserve the reference to the specific candidate observation used in the comparison, in addition to the candidate asset.

During CSV import, each new valid observation must be compared with candidate observations linked to active, human-confirmed decisions. An assessment must be generated for each pair that meets the matching criteria. Generation and persistence must take place within the same transaction as the import. Reimports of files already recognized must not generate new assessments.

An automated classification is not equivalent to an analyst decision. An assessment must retain its criteria and justifications separately from the human decision. The `CONFIRMED` classification represents only the result of the automated comparison and does not create or confirm a human decision.

A human decision may have the status `PENDING`, `CONFIRMED`, or `REJECTED`, and must always be linked to the observation and candidate asset. an assessment classification must not create or finalize a human decision.

The decision workflow is exposed through the reconciliation API:

| Method | Endpoint | Responsibility |
|---|---|---|
| `GET` | `/reconciliation/observations/{observation_id}/assessments` | Retrieve an observation's automated assessments |
| `GET` | `/reconciliation/observations/{observation_id}/decisions` | Retrieve decisions and their history |
| `POST` | `/reconciliation/decisions` | Register a new decision |
| `PATCH` | `/reconciliation/decisions/{decision_id}` | Finalize a pending decision |

Creating a decision requires `observation_id` and `asset_id`. The justification is optional at this stage. Every newly created decision must start with `status = PENDING`.

A `PENDING` decision may remain without a justification. Finalizing it as `CONFIRMED` or `REJECTED` requires a non-empty justification, with a limit of 2,000 characters. Whitespace-only justifications are not accepted. A finalized decision cannot be changed again.

When replacing a confirmed association, finalization must use `supersedes_decision_id` to identify the previous decision. Replacement is only accepted when the new decision is being confirmed and the previous decision exists, belongs to the same observation, is confirmed, and has not already been superseded.

The previous decision's justification and other data must remain preserved in the history and must not be overwritten. Replacing the previous association and confirming the new decision must take place within the same transaction. If the operation fails, its changes must be rolled back.

An observation may remain without a confirmed association. It must not be forced into an asset merely to complete a record.

An observation must not have two active confirmed associations. Correcting an association must preserve the previous decision and take place within a single transaction.

## 04 | Absence depends on coverage

Not finding an asset in a collection does not prove that it has been decommissioned. Not finding a vulnerability in a report does not prove that it has been fixed.

Before recording an absence as a discrepancy, Lastro must verify whether the collection scope allows a valid comparison. In the first version, only equivalent scopes with sufficient coverage may support this type of conclusion.

Partial or failed collections must not support conclusions about areas that were not examined.

## 05 | A change is not necessarily a problem

Changes to IP address, hostname, or operating system must not automatically generate findings. The application must consider the context and previous observations.

The initial finding types are:

- `ASSET_NOT_IN_INVENTORY`
- `ASSET_IDENTITY_CONFLICT`
- `ASSET_ATTRIBUTE_CHANGED`
- `ASSET_NOT_OBSERVED`
- `POSSIBLE_DUPLICATE_ASSET`
- `VULNERABILITY_STILL_PRESENT`
- `VULNERABILITY_NOT_OBSERVED`

A finding must have a stable key based on its type and the elements involved. Its text description must not be used as an identifier.

While a finding remains open, new evidence of the same problem must be attached to the existing finding. If the problem reappears after resolution, a new finding may be created and linked to the previous one.

Confidence and status are separate concepts. Confidence expresses the strength of the evidence; status expresses the progress of the analysis.

## 06 | Evidence must be traceable

All evidence used to support a finding, decision, or remediation must point to its source record whenever that record exists in Lastro.

The application must allow users to identify the data source, import, related scan execution, observation, and original content.

An analyst's written description may complement the evidence, but must not replace the reference to the original record.

## 07 | Remediation requires validation

A declared correction must not be considered automatically validated.

The remediation lifecycle will use the following states:

| State | Meaning |
|---|---|
| `DECLARED` | Correction reported |
| `IN_VALIDATION` | Evidence under review |
| `VALIDATED` | Correction supported by evidence |
| `REJECTED` | Correction not confirmed |

Every state transition must preserve the previous state, the new state, the justification, and the date.

Validation through a new scan depends on sufficient coverage of the asset and relevant scope. The absence of a vulnerability in a partial collection does not prove that it has been fixed.

If the vulnerability appears again after validation, Lastro must preserve the new detection and link it to the previous history without rewriting the completed remediation.

## 08 | History must not be discarded

Decisions, observations, findings, investigations, evidence, and state transitions must remain available for as long as they are needed to explain a conclusion.

Correcting information must create a new record or transition. It must not silently erase the previous state.

Deletions must be restricted whenever they could break historical relationships or eliminate investigation evidence.

## 09 | Initial operation

The first version will run locally and serve a single analyst. It will not include authentication, user accounts, or role-based permissions.

The application will not execute remediations, manage agents, or perform indiscriminate scans. Scanning integrations will be limited to authorized environments.

## 10 | Current implementation status

The preceding rules define the expected behavior. The current state of the code must be considered separately:

| Area | Status |
|---|---|
| CSV import | Implemented, including validation, normalization, preservation of original data, and rejection records |
| Duplicate file detection | Implemented using the file hash |
| Observations | Model and persistence implemented |
| Candidate search | Implemented using active, human-confirmed decisions and hostname or MAC address |
| Observation comparison | Implemented using hostname, MAC address, and IP address |
| Automated classifications | `CONFIRMED`, `PROBABLE`, and `CONFLICTING` implemented in the comparison |
| Conflict detection | Implemented for comparisons between primary identifiers |
| Attribute recording | Implemented for matching, divergent, and unavailable attributes, with justifications |
| Assessment persistence | Automatic generation and persistence integrated into CSV import, with the candidate observation recorded |
| Human decisions | Model, statuses, history preservation, and API for retrieval, creation, and finalization implemented and tested; interface still pending |
| Automatic finding identification | Not yet implemented |
| Investigations | Planned |
| Remediations | Planned |

Implementation must follow the rules in this document. A feature should only be presented as complete when its behavior has actually been implemented and tested.

---

<sub>LASTRO | TECHNICAL DOCUMENTATION | BUSINESS RULES | 0.8</sub>