from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    jwt_secret: str
    jwt_expiry_hours: int = 24
    bcrypt_cost: int = 12

    class Config:
        env_file = ".env"
        case_sensitive = False


# Single instance used throughout the app
settings = Settings()
