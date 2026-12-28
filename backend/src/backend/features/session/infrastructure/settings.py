from pydantic import Field

from backend.env import AppSettings


class RunWorkerSettings(AppSettings):
    run_worker_concurrency: int = Field(default=8, ge=1)
    run_worker_grace_seconds: float = Field(default=30.0, ge=0)
    run_worker_lease_seconds: float = Field(default=60.0, gt=0)


class AgentWorkspaceSettings(AppSettings):
    agent_sandbox_image: str | None = None
