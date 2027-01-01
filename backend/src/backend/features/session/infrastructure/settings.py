from pydantic import Field

from backend.env import AppSettings


class RunWorkerSettings(AppSettings):
    run_worker_concurrency: int = Field(
        default=8, ge=1, description="Agent turns that one worker runs at a time."
    )
    run_worker_grace_seconds: float = Field(
        default=30.0, ge=0, description="Time to finish running turns on shutdown."
    )
    run_worker_lease_seconds: float = Field(
        default=60.0,
        gt=0,
        description="Time after which a turn of a lost worker ends as interrupted.",
    )


class AgentWorkspaceSettings(AppSettings):
    agent_sandbox_image: str | None = Field(
        default=None,
        description=(
            "A pulled image with python3 and tar gives the agent a sandboxed "
            "workspace. The worker then needs Docker, see docs/getting-started.md."
        ),
    )
