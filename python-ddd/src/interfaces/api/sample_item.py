"""示例接口（sample 前缀标识，可整组删除）。
只做参数校验和 HTTP 语义映射，业务在应用层用例；用例获取器由组合根注入。
"""

from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from application.use_cases.sample_item_use_cases import SampleItemUseCases
from interfaces.schemas.sample_item import (
    SampleItemCreate,
    SampleItemRead,
    SampleItemUpdate,
)


def make_sample_item_router(
    get_use_cases: Callable[..., SampleItemUseCases],
) -> APIRouter:
    """路由工厂：接口层只向内依赖应用层，不触碰基础设施。"""

    router = APIRouter(prefix="/sample-items", tags=["sample-items"])

    @router.post("", response_model=SampleItemRead, status_code=status.HTTP_201_CREATED)
    def create_item(
        data: SampleItemCreate,
        use_cases: Annotated[SampleItemUseCases, Depends(get_use_cases)],
    ) -> SampleItemRead:
        item = use_cases.create(name=data.name, price_cents=data.price_cents)
        return SampleItemRead.model_validate(item)

    @router.get("", response_model=list[SampleItemRead])
    def list_items(
        use_cases: Annotated[SampleItemUseCases, Depends(get_use_cases)],
    ) -> list[SampleItemRead]:
        items = use_cases.list()
        return [SampleItemRead.model_validate(item) for item in items]

    @router.get("/{item_id}", response_model=SampleItemRead)
    def get_item(
        item_id: int,
        use_cases: Annotated[SampleItemUseCases, Depends(get_use_cases)],
    ) -> SampleItemRead:
        item = use_cases.get(item_id)
        if item is None:
            raise HTTPException(status_code=404, detail="item not found")
        return SampleItemRead.model_validate(item)

    @router.patch("/{item_id}", response_model=SampleItemRead)
    def update_item(
        item_id: int,
        data: SampleItemUpdate,
        use_cases: Annotated[SampleItemUseCases, Depends(get_use_cases)],
    ) -> SampleItemRead:
        item = use_cases.update(item_id, **data.model_dump(exclude_unset=True))
        if item is None:
            raise HTTPException(status_code=404, detail="item not found")
        return SampleItemRead.model_validate(item)

    @router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_item(
        item_id: int,
        use_cases: Annotated[SampleItemUseCases, Depends(get_use_cases)],
    ) -> None:
        if not use_cases.delete(item_id):
            raise HTTPException(status_code=404, detail="item not found")

    return router
