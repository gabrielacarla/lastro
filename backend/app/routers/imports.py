import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DataSource, DataSourceType, ImportBatch, ScanExecution
from app.services.csv_import import (
    MAX_FILE_SIZE,
    CSVImportError,
    import_csv,
)


router = APIRouter(tags=["Importação"])


class DataSourceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    source_type: DataSourceType = DataSourceType.INVENTORY
    description: str | None = Field(default=None, max_length=500)


def batch_response(
    batch: ImportBatch,
    duplicate: bool = False,
) -> dict:
    return {
        "id": str(batch.id),
        "data_source_id": str(batch.data_source_id),
        "scan_execution_id": (
            str(batch.scan_execution_id)
            if batch.scan_execution_id
            else None
        ),
        "filename": batch.filename,
        "status": batch.status.value,
        "total_records": batch.total_records,
        "processed_records": batch.processed_records,
        "error_details": batch.error_details,
        "duplicate": duplicate,
    }


@router.post("/data-sources", status_code=201)
def create_data_source(
    payload: DataSourceCreate,
    db: Session = Depends(get_db),
):
    name = payload.name.strip()

    if not name:
        raise HTTPException(
            status_code=422,
            detail="O nome da fonte não pode ficar vazio.",
        )

    source = DataSource(
        name=name,
        source_type=payload.source_type,
        description=payload.description,
    )

    db.add(source)
    db.commit()
    db.refresh(source)

    return {
        "id": str(source.id),
        "name": source.name,
        "source_type": source.source_type.value,
        "description": source.description,
        "is_active": source.is_active,
    }


@router.post("/data-sources/{data_source_id}/imports")
async def create_import(
    data_source_id: uuid.UUID,
    file: UploadFile = File(...),
    new_collection: bool = Form(False),
    scan_execution_id: uuid.UUID | None = Form(None),
    db: Session = Depends(get_db),
):
    source = db.get(DataSource, data_source_id)

    if source is None:
        raise HTTPException(
            status_code=404,
            detail="Fonte de dados não encontrada.",
        )

    if not source.is_active:
        raise HTTPException(
            status_code=409,
            detail="A fonte de dados está inativa.",
        )

    if source.source_type != DataSourceType.INVENTORY:
        raise HTTPException(
            status_code=422,
            detail="A importação CSV está disponível apenas para fontes de inventário.",
        )

    if scan_execution_id is not None:
        scan = db.get(ScanExecution, scan_execution_id)

        if scan is None or scan.data_source_id != source.id:
            raise HTTPException(
                status_code=422,
                detail="A coleta informada não pertence a esta fonte.",
            )

    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=422,
            detail="Envie um arquivo com extensão .csv.",
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="O arquivo excede o limite de 10 MB.",
        )

    filename = file.filename.replace("\\", "/").rsplit("/", 1)[-1]

    try:
        batch, duplicate = import_csv(
            db,
            data_source_id=source.id,
            filename=filename,
            content=content,
            scan_execution_id=scan_execution_id,
            new_collection=new_collection,
        )

        db.commit()
        db.refresh(batch)

    except CSVImportError as exc:
        db.rollback()
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception:
        db.rollback()
        raise

    return JSONResponse(
        status_code=200 if duplicate else 201,
        content=batch_response(batch, duplicate),
    )