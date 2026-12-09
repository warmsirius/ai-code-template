"""业务异常基类：纯 Python、零框架依赖，领域/应用层代码抛它。

全局处理器（interfaces/errors.py）统一转成错误响应；子类覆写 status_code /
code 表达语义（如 409 conflict）。
"""


class AppError(Exception):
    status_code = 400
    code = "app_error"

    def __init__(self, message: str, *, code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code
