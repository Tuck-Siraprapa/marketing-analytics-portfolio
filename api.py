"""Token-protected, loopback-only practice service. Run python api.py for local requests."""
from contextlib import asynccontextmanager
from pathlib import Path
import secrets
from typing import Annotated, Literal
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, StrictBool
from workflow import Desk, Conflict


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["approve", "refer"]
    read_source: StrictBool


def create(token, database=":memory:"):
    if len(token) < 32:
        raise ValueError("Use a random token of at least 32 characters")
    bearer = HTTPBearer(auto_error=False)

    def authorize(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
        if credentials is None or not secrets.compare_digest(credentials.credentials.encode(), token.encode()):
            raise HTTPException(401, "Authorization required", headers={"WWW-Authenticate": "Bearer"})

    @asynccontextmanager
    async def lifespan(app):
        with Desk(database) as desk:
            app.state.desk = desk
            yield

    app = FastAPI(title="Local evidence review", version="1.0", lifespan=lifespan,
                  dependencies=[Depends(authorize)], docs_url=None, redoc_url=None)

    @app.post("/cases/{code}", status_code=201)
    def start(code: str):
        """Use LOT-01, LOT-02, LOT-03 or a case such as th-08 or en-01."""
        try:
            return app.state.desk.start(code)
        except KeyError:
            raise HTTPException(404, "Unknown practice case") from None

    @app.get("/reviews/{key}")
    def read(key: str):
        try:
            return app.state.desk.read(key)
        except KeyError:
            raise HTTPException(404, "Unknown review ID") from None

    @app.post("/reviews/{key}")
    def finish(key: str, review: Review):
        try:
            return app.state.desk.finish(key, review.action, review.read_source)
        except KeyError:
            raise HTTPException(404, "Unknown review ID") from None
        except Conflict as exc:
            raise HTTPException(409, str(exc)) from None
    return app


if __name__ == "__main__":
    import uvicorn
    from getpass import getpass
    key = getpass("Choose a temporary local bearer token (32+ characters, hidden input): ")
    uvicorn.run(create(key, Path(__file__).parent / "reviews.sqlite"), host="127.0.0.1",
                port=8765, access_log=False)
