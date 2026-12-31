from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Asset


router = APIRouter(
    prefix="/assets",
    tags=["Assets"],
)


class CreateAssetRequest(BaseModel):
    label: str | None = Field(default=None, max_length=255)
    notes: str | None = Field(default=None, max_length=2000)


def serialize_asset(asset: Asset) -> dict:
    return {
        "id": asset.id,
        "label": asset.label,
        "notes": asset.notes,
        "created_at": asset.created_at,
        "updated_at": asset.updated_at,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_asset(
    payload: CreateAssetRequest,
    db: Session = Depends(get_db),
):
    asset = Asset(
        label=payload.label,
        notes=payload.notes,
    )

    db.add(asset)
    db.commit()
    db.refresh(asset)

    return serialize_asset(asset)
