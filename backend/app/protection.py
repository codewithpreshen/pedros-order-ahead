"""Protects every request and reply, like middleware in ASP.NET."""

from fastapi import FastAPI, HTTPException

# The biggest real request is a 200 KB picture, which is 267 KB when sent as text.
LARGEST_REQUEST_BYTES = 400_000

SECURITY_HEADERS = {
    # Only run scripts and load files from our own address. "blob:" and "data:"
    # let the manager see a picture before saving it. Other sites may not show
    # our pages inside theirs, where they could trick people into tapping.
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' blob: data:; object-src 'none'; "
        "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    ),
    "X-Frame-Options": "DENY",  # The same rule, for older browsers.
    # The link to an order is private, so never tell another site about it.
    "Referrer-Policy": "no-referrer",
    # Never guess a file's type, so a picture can't be run as a script.
    "X-Content-Type-Options": "nosniff",
    # Always use HTTPS for the next year. Browsers ignore this on localhost.
    "Strict-Transport-Security": "max-age=31536000",
}
# FastAPI's own page for trying out the API loads its scripts from another site.
API_DOCS = ("/docs", "/redoc")


class LimitRequestSize:
    """Refuses a request that is too big, before it can fill up the memory."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        received_bytes = 0

        async def receive_and_count():
            # Count what really arrives. The size a sender claims can be wrong
            # or missing.
            nonlocal received_bytes
            message = await receive()
            received_bytes += len(message.get("body", b""))
            if received_bytes > LARGEST_REQUEST_BYTES:
                raise HTTPException(status_code=413, detail="That is too big to send.")
            return message

        await self.app(scope, receive_and_count, send)


class AddSecurityHeaders:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                for name, value in SECURITY_HEADERS.items():
                    if name == "Content-Security-Policy" and scope["path"] in API_DOCS:
                        continue
                    message["headers"].append(
                        (name.lower().encode(), value.encode())
                    )
            await send(message)

        await self.app(scope, receive, send_with_headers)


def add_protection(app: FastAPI) -> None:
    app.add_middleware(LimitRequestSize)
    app.add_middleware(AddSecurityHeaders)
