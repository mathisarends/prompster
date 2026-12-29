import asyncio
import os
import socket
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from unittest.mock import Mock
from uuid import UUID

import pytest
import uvicorn
from canon import Application
from canon.testing import instance
from doubles.database import database
from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart
from pydantic_ai.models import override_allow_model_requests
from pydantic_ai.models.function import AgentInfo, FunctionModel
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from backend.app import create_app
from backend.composition import create_api, create_runner
from backend.features.auth.infrastructure import JwtSettings
from backend.features.auth.infrastructure.jwt import JwtTokenIssuer
from backend.features.llm.application import ChatModels
from backend.features.user.infrastructure.orm import UserRow
from backend.tables import metadata

_FRONTEND = Path(__file__).resolve().parents[3] / "frontend"
_SERVICES = ("TEST_POSTGRES_URI", "TEST_REDIS_URL", "TEST_S3_ENDPOINT_URL")


@pytest.mark.skipif(
    not all(os.getenv(key) for key in _SERVICES),
    reason="Needs disposable PostgreSQL, Redis and S3 services and the frontend",
)
@pytest.mark.usefixtures("runtime_env")
@pytest.mark.asyncio
async def test_typescript_client_drives_the_api_and_worker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FRONTEND_BASE_URL", "http://127.0.0.1:5173")
    monkeypatch.setenv("REDIS_URL", os.environ["TEST_REDIS_URL"])
    monkeypatch.setenv("S3_ENDPOINT_URL", os.environ["TEST_S3_ENDPOINT_URL"])
    monkeypatch.setenv("S3_SECRET_KEY", "secret")
    monkeypatch.setenv("STORAGE_BUCKET_NAME", "prompster")
    monkeypatch.setenv("RUN_WORKER_GRACE_SECONDS", "2")
    monkeypatch.setenv("AGENT_SANDBOX_IMAGE", "")
    url = os.environ["TEST_POSTGRES_URI"]
    async with database(*metadata().sorted_tables, url=url) as container:
        engine = await container.get(AsyncEngine)
        owner = UUID(int=42)
        async with AsyncSession(engine) as session:
            session.add(UserRow(id=owner, name="Synthetic Runner"))
            await session.commit()
        tokens = JwtTokenIssuer(JwtSettings()).create_session(owner)
        histories: list[list[ModelMessage]] = []
        models = Mock(spec=ChatModels)
        models.get.return_value = _model(histories)
        pool = instance(AsyncEngine, engine)
        api_models = Mock(spec=ChatModels)
        api = create_api().override(pool, instance(ChatModels, api_models))
        worker = create_runner().override(pool, instance(ChatModels, models))

        with override_allow_model_requests(allow_model_requests=False):
            async with (
                worker.open() as runtime,
                runtime.workers(),
                _serve(api) as base_url,
            ):
                await _exercise_client(base_url, tokens.refresh_token)

        api_models.get.assert_not_called()
        assert len(histories) == 2
        previous = [entry for entry in histories[1] if isinstance(entry, ModelResponse)]
        assert any(
            isinstance(part, TextPart) and part.content == "First answer"
            for part in previous[-1].parts
        )


def _model(histories: list[list[ModelMessage]]) -> FunctionModel:
    async def stream(
        messages: list[ModelMessage], _info: AgentInfo
    ) -> AsyncIterator[str]:
        histories.append(messages)
        if len(histories) == 1:
            yield "First answer"
            return
        yield "Waiting for stop"
        await asyncio.Event().wait()

    async def title(_messages: list[ModelMessage], _info: AgentInfo) -> ModelResponse:
        return ModelResponse(parts=[TextPart("Generated title")])

    return FunctionModel(title, stream_function=stream, model_name="scripted")


@asynccontextmanager
async def _serve(api: Application) -> AsyncIterator[str]:
    config = uvicorn.Config(
        create_app(api),
        access_log=False,
        log_config=None,
        timeout_graceful_shutdown=5,
    )
    server = uvicorn.Server(config)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        task = asyncio.create_task(server.serve(sockets=[sock]))
        try:
            async with asyncio.timeout(15):
                while not server.started:
                    if task.done():
                        await task
                        pytest.fail("API stopped during startup")
                    await asyncio.sleep(0.01)
            yield f"http://127.0.0.1:{sock.getsockname()[1]}"
        finally:
            server.should_exit = True
            await task


async def _exercise_client(base_url: str, refresh_token: str) -> None:
    process = await asyncio.create_subprocess_exec(
        "node",
        "--import",
        "tsx",
        "tests/integration/canon.mjs",
        cwd=_FRONTEND,
        env={**os.environ, "CANON_URL": base_url, "CANON_AUTH": refresh_token},
    )
    try:
        async with asyncio.timeout(45):
            assert await process.wait() == 0
    finally:
        if process.returncode is None:
            process.kill()
            await asyncio.wait_for(process.wait(), timeout=5)
