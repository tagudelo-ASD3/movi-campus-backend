"""Application settings loaded from the .env file or environment variables."""

from functools import lru_cache
from typing import List, Literal, Optional
from urllib.parse import quote

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.constants import MIN_JWT_SECRET_LENGTH


class Settings(BaseSettings):
    """Application settings.

    Fields without a default value are required; the application does not
    start if any of them is missing. The application does not start either if
    JWT_SECRET_KEY is shorter than MIN_JWT_SECRET_LENGTH, if JWT_ALGORITHM is
    not an HMAC algorithm, if ACCESS_TOKEN_EXPIRE_MINUTES is not positive or if
GOOGLE_CLIENT_ID or APPLE_CLIENT_ID is empty.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "MoviCampus API"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"
    API_PREFIX: str = "/api/v1"

    DB_HOST: str
    DB_PORT: int = 3306
    DB_USER: str
    DB_PASSWORD: str
    DB_NAME: str
    DB_SSL_CA: Optional[str] = None

    CORS_ORIGINS: List[str]

    JWT_SECRET_KEY: str = Field(min_length=MIN_JWT_SECRET_LENGTH)
    JWT_ALGORITHM: Literal["HS256", "HS384", "HS512"] = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=60, gt=0)

    UPLOAD_DIR: str = "uploads"

    GOOGLE_CLIENT_ID: str = Field(min_length=1)
    APPLE_CLIENT_ID: str = Field(min_length=1)

    @property
    def database_url(self) -> str:
        """Build the MySQL connection URL from the DB_* variables.

        When DB_SSL_CA is set, the connection uses TLS and checks the server
        certificate against that CA file, as cloud MySQL services require.

        @return: SQLAlchemy URL using the PyMySQL driver and utf8mb4 charset.
        @rtype: str
        """
        url = (
            f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"
        )
        if self.DB_SSL_CA:
            url += f"&ssl_ca={quote(self.DB_SSL_CA, safe='/')}"
        return url


@lru_cache
def get_settings() -> Settings:
    """Return the application settings, loaded only once.

    @return: single settings instance.
    @rtype: Settings
    @raise pydantic.ValidationError: if a required variable is missing or has an invalid type.
    """
    return Settings()


settings = get_settings()
