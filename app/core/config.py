from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de la aplicación leída del archivo ``.env`` o del entorno.

    Los campos sin valor por defecto son obligatorios y la aplicación no
    arranca si falta alguno.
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

    CORS_ORIGINS: List[str]

    @property
    def database_url(self) -> str:
        """Construye la URL de conexión a MySQL a partir de las variables ``DB_*``.

        :return: URL en formato SQLAlchemy con el driver PyMySQL y codificación utf8mb4.
        :rtype: str
        """
        return (
            f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"
        )


@lru_cache
def get_settings() -> Settings:
    """Devuelve la configuración de la aplicación, cargada una sola vez.

    :return: instancia única de la configuración.
    :rtype: Settings
    :raises pydantic.ValidationError: si falta una variable obligatoria o tiene un tipo inválido.
    """
    return Settings()


settings = get_settings()
