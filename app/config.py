from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@db:5432/plantcare"
    FIREBASE_CREDENTIALS_PATH: str = "./firebase-credentials.json"

    # OpenAI
    OPENAI_API_KEY: str = ""

    # Yandex Object Storage (S3-compatible)
    S3_ENDPOINT_URL: str = "https://storage.yandexcloud.net"
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""
    S3_BUCKET_NAME: str = "plantcare-photos"
    S3_REGION: str = "ru-central1"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
