"""Starting point of the app, like Program.cs in ASP.NET."""

from fastapi import FastAPI

app = FastAPI(title="Pedros Order-Ahead")


@app.get("/health")
def health():
    """Tell the host the app is running.

    This must never touch the database. The host calls it often, and each
    query would keep the free Neon database awake and use up its hours.
    """
    return {"status": "ok"}
