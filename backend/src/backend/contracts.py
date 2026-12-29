import argparse
import json
from pathlib import Path

from canon.contracts import export

from backend.app import default_openapi
from backend.composition import create_api
from backend.presentation.openrpc import openrpc


def main() -> None:
    parser = argparse.ArgumentParser(description="Publish the API's wire contracts.")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output = Path("schema")
    api = create_api()
    manifest = export(api)
    documents = {
        "canon": manifest.model_dump(mode="json", exclude_none=True),
        "openapi": default_openapi(api),
        "openrpc": openrpc(manifest),
    }
    stale = []
    for name, document in documents.items():
        path = output / f"{name}.json"
        data = json.dumps(document, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != data:
                stale.append(path.name)
        else:
            output.mkdir(exist_ok=True)
            path.write_text(data, encoding="utf-8", newline="\n")
    if stale:
        parser.error(
            f"Stale contracts: {', '.join(stale)}. "
            "Run npm --prefix frontend run api:generate."
        )


if __name__ == "__main__":
    main()
