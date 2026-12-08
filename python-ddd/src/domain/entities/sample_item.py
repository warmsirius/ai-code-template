from dataclasses import dataclass
from datetime import datetime

_NAME_MAX = 200


@dataclass
class SampleItem:
    """示例实体（sample 前缀标识，可整组删除）：零框架依赖，不变式集中校验。"""

    id: int | None = None
    name: str = ""
    price_cents: int = 0
    created_at: datetime | None = None

    def __post_init__(self) -> None:
        self._validate()

    def update(
        self, *, name: str | None = None, price_cents: int | None = None
    ) -> None:
        """合法的状态变更入口；None 表示不变更该字段。"""
        if name is not None:
            self.name = name
        if price_cents is not None:
            self.price_cents = price_cents
        self._validate()

    def _validate(self) -> None:
        if not self.name or len(self.name) > _NAME_MAX:
            raise ValueError("name 必填且不超过 200 字符")
        # 金额一律存整数分，避免浮点误差
        if self.price_cents < 0:
            raise ValueError("price_cents 不能为负")
