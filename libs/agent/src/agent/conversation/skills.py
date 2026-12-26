from dataclasses import replace

from harnessed import Plugin, SkillTools, hook
from harnessed.hooks import Next, PrepareRequest
from harnessed.models import ModelRequest

_SKILL_TOOLS = frozenset(
    {SkillTools.load_skill.__name__, SkillTools.read_skill_file.__name__}
)


class WithoutSkillTools(Plugin):
    @hook(PrepareRequest)
    async def drop_skill_tools(
        self,
        _event: PrepareRequest,
        next_: Next[ModelRequest],
    ) -> ModelRequest:
        request = await next_()
        tools = tuple(tool for tool in request.tools if tool.name not in _SKILL_TOOLS)
        return replace(request, tools=tools)
