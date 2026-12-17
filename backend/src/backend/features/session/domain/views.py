from enum import StrEnum


class Phase(StrEnum):
    ONBOARDING = "onboarding"
    BUILD = "build"


class RunStatus(StrEnum):
    RUNNING = "running"
    PAUSED = "paused"
    COMPACTING = "compacting"
