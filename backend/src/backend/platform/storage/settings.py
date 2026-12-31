from fastapi_canon.integrations.settings import Settings
from pydantic import SecretStr

from backend.env import AppSettings


class S3StorageCredentials(Settings, env_prefix="S3_"):
    endpoint_url: str
    access_key: str
    secret_key: SecretStr
    public_endpoint_url: str | None = None


class StorageSettings(AppSettings):
    storage_bucket_name: str
