"""How we reply when the input breaks a rule in schemas.py."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def reply_to_invalid_input(_request: Request, error: RequestValidationError):
    """Say what is wrong without repeating what was sent.

    FastAPI's own reply repeats the input. That would echo mobile numbers, and
    it crashes on input that can't be turned back into JSON.
    """
    problems = []
    for problem in error.errors():
        # For example ("body", "items", 0, "quantity") becomes "items.0.quantity".
        field = ".".join(str(part) for part in problem["loc"][1:])
        problems.append(
            {
                # Unknown field names come from the sender, so make them safe.
                "field": field.encode("ascii", "replace").decode(),
                "message": problem["msg"].removeprefix("Value error, "),
            }
        )
    return JSONResponse(status_code=422, content={"detail": problems})


def add_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, reply_to_invalid_input)
