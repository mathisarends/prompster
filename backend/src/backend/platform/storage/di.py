from dishka import Provider, Scope, provide

from backend.platform.storage import (
    S3ObjectStorage,
    S3StorageCredentials,
    StorageSettings,
)
from backend.shared.storage import ObjectStorage


class ObjectStorageProvider(Provider):
    @provide(scope=Scope.APP)
    def storage_config(self) -> StorageSettings:
        return StorageSettings()

    @provide(scope=Scope.APP)
    def credentials(self) -> S3StorageCredentials:
        return S3StorageCredentials()

    @provide(scope=Scope.APP)
    def object_storage(
        self, config: StorageSettings, credentials: S3StorageCredentials
    ) -> ObjectStorage:
        return S3ObjectStorage.connect(
            endpoint_url=credentials.endpoint_url,
            access_key=credentials.access_key,
            secret_key=credentials.secret_key.get_secret_value(),
            bucket=config.storage_bucket_name,
            public_endpoint_url=credentials.public_endpoint_url,
        )
