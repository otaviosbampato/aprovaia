from fastapi import HTTPException


class ApiError(HTTPException):
    """Erro com código estável para o frontend: detail = {"code", "message"}."""

    def __init__(
        self, status_code: int, code: str, message: str, headers: dict[str, str] | None = None
    ) -> None:
        super().__init__(
            status_code=status_code, detail={"code": code, "message": message}, headers=headers
        )
