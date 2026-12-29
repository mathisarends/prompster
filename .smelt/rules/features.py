from smelt.rules import calls, require

require(
    "project/feature-registration",
    calls.to("fastapi_canon.Feature").only_in_modules(
        "backend.features.*.feature", "backend.composition"
    ),
    hint="Register the routers and providers in the feature.py of the feature.",
)
