# import os
# from dotenv import load_dotenv
#
# load_dotenv()
#
# class Settings:
#     SUPABASE_URL: str = os.getenv("SUPABASE_URL")
#     SUPABASE_KEY: str = os.getenv("SUPABASE_KEY")
#     SUPABASE_SERVICE_KEY: str = os.getenv("SUPABASE_SERVICE_KEY")
#     DATABASE_URL: str = os.getenv("DATABASE_URL")
#     SECRET_KEY: str = os.getenv("SECRET_KEY")
#     ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
#     ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
#
# settings = Settings()


from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    SUPABASE_URL: str
    SUPABASE_KEY: str
    SUPABASE_SERVICE_KEY: str
    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    class Config:
        env_file = ".env"

settings = Settings()
