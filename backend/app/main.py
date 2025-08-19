# from pathlib import Path
#
# from dotenv import load_dotenv

# env_path = Path(__file__).resolve().parent.parent / ".env"
# load_dotenv(dotenv_path=env_path)

from fastapi import FastAPI
from fastapi.security import HTTPBearer
from supabase import create_client, Client

from app.core.config import settings
from app.core.modules import init_routers, make_middleware


def create_app() -> FastAPI:
    app_ = FastAPI(
        title="FastAPI Supabase Demo",
        description="Complete FastAPI application with Supabase authentication and CRUD",
        version="1.0.0",
        # dependencies=[Depends(Logging)],
        middleware=make_middleware(),
    )
    init_routers(app_=app_)
    return app_


app = create_app()

