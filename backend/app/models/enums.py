import enum


class DataSourceType(str, enum.Enum):
    INVENTORY = "inventory"
    CMDB = "cmdb"
    DISCOVERY = "discovery"
    VULNERABILITY_SCANNER = "vulnerability_scanner"
    OTHER = "other"


class ImportBatchStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    COMPLETED_WITH_ERRORS = "completed_with_errors"
    FAILED = "failed"


class ScanExecutionStatus(str, enum.Enum):
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"


class ReconciliationDecisionStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"


class ReconciliationClassification(str, enum.Enum):
    CONFIRMED = "confirmed"
    PROBABLE = "probable"
    CONFLICTING = "conflicting"


class FindingType(str, enum.Enum):
    ASSET_NOT_IN_INVENTORY = "asset_not_in_inventory"
    ASSET_IDENTITY_CONFLICT = "asset_identity_conflict"
    ASSET_ATTRIBUTE_CHANGED = "asset_attribute_changed"
    ASSET_NOT_OBSERVED = "asset_not_observed"
    POSSIBLE_DUPLICATE_ASSET = "possible_duplicate_asset"
    VULNERABILITY_STILL_PRESENT = "vulnerability_still_present"
    VULNERABILITY_NOT_OBSERVED = "vulnerability_not_observed"


class FindingStatus(str, enum.Enum):
    OPEN = "open"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"