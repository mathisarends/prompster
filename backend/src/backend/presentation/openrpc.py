import json
from dataclasses import asdict

from canon.contracts import Manifest, project
from pydantic.json_schema import JsonSchemaValue

from backend.presentation.authentication.errors import (
    AUTHENTICATION_REQUIRED_ERROR,
    FORBIDDEN_ORIGIN_ERROR,
    AuthenticationRequiredError,
    ForbiddenOriginError,
)


def openrpc(manifest: Manifest) -> JsonSchemaValue:
    document = json.loads(project(manifest, "openrpc"))
    operations = {method.name: method for method in manifest.methods}
    for method in document["methods"]:
        operation = operations[method["name"]]
        method["x-canon-errors"] = [problem.code for problem in operation.errors]
        if method["x-stream"]:
            method["x-canon-event"] = method["result"]["schema"]
            method["result"]["schema"] = {"type": "null"}
    paths = set()
    for method in manifest.methods:
        paths.update(
            binding.path
            for binding in method.bindings
            if binding.transport == "ws" and binding.path
        )
    errors = (
        AUTHENTICATION_REQUIRED_ERROR.describe(AuthenticationRequiredError),
        FORBIDDEN_ORIGIN_ERROR.describe(ForbiddenOriginError),
    )
    document["servers"] = [
        {
            "name": "sessions",
            "url": f"{{baseUrl}}{path}",
            "x-canon-handshake-errors": [asdict(problem) for problem in errors],
        }
        for path in sorted(paths)
    ]
    document["x-canon-streams"] = {
        "open": "$/open",
        "event": "$/event",
        "cancel": "$/cancel",
        "methods": [
            method["name"] for method in document["methods"] if method["x-stream"]
        ],
    }
    return document
