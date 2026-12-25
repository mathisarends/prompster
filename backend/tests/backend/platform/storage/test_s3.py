import asyncio
from urllib.parse import parse_qs, urlparse

from obstore.store import MemoryStore, S3Store

from backend.platform.storage import S3ObjectStorage


def test_object_operations() -> None:
    async def run() -> None:
        storage = S3ObjectStorage(
            store=MemoryStore(), signing_store=S3Store(bucket="prompster")
        )

        await storage.upload_bytes("folder/file.txt", b"hello", "text/plain")
        assert await storage.exists("folder/file.txt")
        assert await storage.download_bytes("folder/file.txt") == b"hello"
        files = await storage.list_files("folder/")
        assert [file.name for file in files] == ["file.txt"]

        await storage.move("folder/file.txt", "folder/moved.txt")
        assert not await storage.exists("folder/file.txt")
        await storage.delete_folder("folder/")
        assert not await storage.exists("folder/moved.txt")

    asyncio.run(run())


def test_create_signed_url_signs_with_public_endpoint() -> None:
    storage = S3ObjectStorage.connect(
        endpoint_url="http://seaweedfs:8333",
        public_endpoint_url="http://127.0.0.1:8333",
        access_key="prompster",
        secret_key="prompster",
        bucket="prompster",
    )

    signed_url = asyncio.run(
        storage.create_signed_url(
            path="users/u/chat/s/image.png",
            ttl_seconds=86_400,
        )
    )

    parsed = urlparse(signed_url)
    query = parse_qs(parsed.query)

    assert parsed.scheme == "http"
    assert parsed.netloc == "127.0.0.1:8333"
    assert parsed.path == "/prompster/users/u/chat/s/image.png"
    assert query["X-Amz-Expires"] == ["86400"]
    assert "X-Amz-Signature" in query
