"""Serves the built React pages, so one web service runs the whole app."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

BUILD_FOLDER = Path(__file__).resolve().parents[2] / "frontend" / "dist"


def serve_frontend(app: FastAPI, build_folder: Path = BUILD_FOLDER) -> None:
    """Add the React pages. Call this last, because it matches every address."""
    index_page = build_folder / "index.html"
    if not index_page.is_file():
        print("React pages not built. Run 'npm run build' in the frontend folder.")
        return

    app.mount("/assets", StaticFiles(directory=build_folder / "assets"))

    @app.get("/sw.js", include_in_schema=False)
    def service_worker():
        """The script that opens the pages without a signal.

        It must come from the top address, or it could not cover every page.
        """
        return FileResponse(
            build_folder / "sw.js", headers={"Cache-Control": "no-cache"}
        )

    @app.get("/{path:path}", include_in_schema=False)
    def react_page(path: str):
        """Send index.html for any page, and let React pick what to show.

        The path is never used to open a file, so nobody can use it to read
        other files on the server.
        """
        # A mistyped API address must be an error, not a web page.
        if path == "api" or path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found.")

        # Always check for a newer index.html, so a deploy shows up at once.
        return FileResponse(index_page, headers={"Cache-Control": "no-cache"})
