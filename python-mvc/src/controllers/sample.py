"""示例控制器（sample 前缀标识，可整组删除）。
只做参数校验和 HTTP 语义映射，业务在 services。
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from core.db import get_db
from schemas.sample_item import SampleItemCreate, SampleItemRead, SampleItemUpdate
from services import sample_item_service

DbSession = Annotated[Session, Depends(get_db)]

router = APIRouter(prefix="/sample-items", tags=["sample-items"])


@router.post("", response_model=SampleItemRead, status_code=status.HTTP_201_CREATED)
def create_item(data: SampleItemCreate, db: DbSession) -> SampleItemRead:
    return SampleItemRead.model_validate(sample_item_service.create_item(db, data))


@router.get("", response_model=list[SampleItemRead])
def list_items(db: DbSession) -> list[SampleItemRead]:
    items = sample_item_service.list_items(db)
    return [SampleItemRead.model_validate(item) for item in items]


@router.get("/{item_id}", response_model=SampleItemRead)
def get_item(item_id: int, db: DbSession) -> SampleItemRead:
    item = sample_item_service.get_item(db, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="item not found")
    return SampleItemRead.model_validate(item)


@router.patch("/{item_id}", response_model=SampleItemRead)
def update_item(item_id: int, data: SampleItemUpdate, db: DbSession) -> SampleItemRead:
    item = sample_item_service.update_item(db, item_id, data)
    if item is None:
        raise HTTPException(status_code=404, detail="item not found")
    return SampleItemRead.model_validate(item)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int, db: DbSession) -> None:
    if not sample_item_service.delete_item(db, item_id):
        raise HTTPException(status_code=404, detail="item not found")
