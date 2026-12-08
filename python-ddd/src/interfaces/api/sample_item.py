"""示例接口（可删）：只做参数校验和 HTTP 语义映射，业务在应用层用例。"""

from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from application.use_cases.item_use_cases import ItemUseCases
from interfaces.schemas.item import ItemCreate, ItemRead, ItemUpdate


def make_item_router(get_use_cases: Callable[..., ItemUseCases]) -> APIRouter:
    """路由工厂：用例获取器由组合根注入（FastAPI 依赖形式），接口层只向内依赖应用层。"""

    router = APIRouter(prefix="/items", tags=["items"])

    @router.post("", response_model=ItemRead, status_code=status.HTTP_201_CREATED)
    def create_item(
        data: ItemCreate,
        use_cases: Annotated[ItemUseCases, Depends(get_use_cases)],
    ) -> ItemRead:
        item = use_cases.create(name=data.name, price_cents=data.price_cents)
        return ItemRead.model_validate(item)

    @router.get("", response_model=list[ItemRead])
    def list_items(
        use_cases: Annotated[ItemUseCases, Depends(get_use_cases)],
    ) -> list[ItemRead]:
        return [ItemRead.model_validate(item) for item in use_cases.list()]

    @router.get("/{item_id}", response_model=ItemRead)
    def get_item(
        item_id: int,
        use_cases: Annotated[ItemUseCases, Depends(get_use_cases)],
    ) -> ItemRead:
        item = use_cases.get(item_id)
        if item is None:
            raise HTTPException(status_code=404, detail="item not found")
        return ItemRead.model_validate(item)

    @router.patch("/{item_id}", response_model=ItemRead)
    def update_item(
        item_id: int,
        data: ItemUpdate,
        use_cases: Annotated[ItemUseCases, Depends(get_use_cases)],
    ) -> ItemRead:
        item = use_cases.update(item_id, **data.model_dump(exclude_unset=True))
        if item is None:
            raise HTTPException(status_code=404, detail="item not found")
        return ItemRead.model_validate(item)

    @router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_item(
        item_id: int,
        use_cases: Annotated[ItemUseCases, Depends(get_use_cases)],
    ) -> None:
        if not use_cases.delete(item_id):
            raise HTTPException(status_code=404, detail="item not found")

    return router
