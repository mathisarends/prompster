from fastapi_canon.error import Unavailable

from backend.features.health.domain import ServiceNotReadyError

SERVICE_NOT_READY_ERROR = Unavailable(ServiceNotReadyError)
