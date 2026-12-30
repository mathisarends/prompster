from smelt.rules import calls, require

require(
    "project/application-registration",
    calls.to("canon.Application").only_in_modules("backend.composition"),
    hint="Assemble applications in backend.composition.",
)
