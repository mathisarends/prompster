from harnessed.integrations.docker import DockerSandbox
from harnessed.integrations.sandbox import NetworkAccess, SandboxLimits

from agent.workspace.plugin import ArchiveSink, Workspace

_LIMITS = SandboxLimits(cpus=1.0, memory_mb=512, max_processes=128, workspace_mb=64)


def docker_workspace(
    image: str,
    *,
    archive: bytes | None = None,
    on_archive: ArchiveSink | None = None,
) -> Workspace:
    sandbox = DockerSandbox(image=image, network=NetworkAccess.NONE, limits=_LIMITS)
    return Workspace(sandbox=sandbox, archive=archive, on_archive=on_archive)
