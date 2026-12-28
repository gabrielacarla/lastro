from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Finding, FindingStatus
from app.models.finding_status_history import FindingStatusHistory


class FindingNotFoundError(Exception):
    pass


class FindingAlreadyClosedError(Exception):
    pass


class InvalidFindingTransitionError(Exception):
    pass


class InvalidFindingStatusReasonError(Exception):
    pass


def transition_finding_status(
    db: Session,
    finding_id,
    new_status: FindingStatus,
    reason: str | None,
) -> Finding:
    finding = db.scalar(
        select(Finding)
        .where(Finding.id == finding_id)
        .with_for_update()
    )

    if finding is None:
        raise FindingNotFoundError

    if finding.status != FindingStatus.OPEN:
        raise FindingAlreadyClosedError

    if new_status not in {
        FindingStatus.RESOLVED,
        FindingStatus.DISMISSED,
    }:
        raise InvalidFindingTransitionError

    if not isinstance(reason, str) or not reason.strip():
        raise InvalidFindingStatusReasonError

    normalized_reason = reason.strip()

    if len(normalized_reason) > 2000:
        raise InvalidFindingStatusReasonError

    changed_at = datetime.now(timezone.utc)
    previous_status = finding.status

    finding.status = new_status

    if new_status == FindingStatus.RESOLVED:
        finding.resolved_at = changed_at
        finding.dismissed_at = None
    else:
        finding.resolved_at = None
        finding.dismissed_at = changed_at

    history_entry = FindingStatusHistory(
        finding=finding,
        previous_status=previous_status,
        new_status=new_status,
        changed_at=changed_at,
        reason=normalized_reason,
    )

    db.add(history_entry)

    return finding