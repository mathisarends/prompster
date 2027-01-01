from pydantic import Field, SecretStr

from backend.env import AppSettings


class S3StorageCredentials(AppSettings, env_prefix="S3_"):
    endpoint_url: str = Field(
        min_length=1, description="S3 endpoint that the API and the worker call."
    )
    access_key: str = Field(min_length=1)
    secret_key: SecretStr = Field(min_length=1)
    public_endpoint_url: str | None = Field(
        default=None,
        description="S3 endpoint for browsers, if it differs from S3_ENDPOINT_URL.",
    )


class StorageSettings(AppSettings):
    storage_bucket_name: str = Field(min_length=1)
