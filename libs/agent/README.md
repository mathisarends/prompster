# agent

Prompster's deck-building agent: one live [harnessed](https://github.com/mathisarends/harnessed) session with a set of plugins. The backend opens it for each turn and streams its events.

```python
async with Agent(
    llm,  # pydantic_ai model
    phase=Phase.BUILD,
    deck=deck,  # the workspace deck, or None
    checkpoint=checkpoint,  # AgentCheckpoint from the last commit, or None
    on_commit=save,  # async (AgentCommit) -> None
    session_id=str(session.id),
) as agent:
    async for event in agent.stream(text, images=images, curation_events=events):
        ...
```

`stream` yields the events of the `AgentEvent` union in [`events.py`](src/agent/events.py). Any task can call `pause_after_current_step()`, `resume()`, `stop_after_current_step()` or `abort()`, which also cancels a running model request or tool.

## Structure

```
agent/
├── agent.py          Agent: opens the session, streams turns, pause/resume/stop/abort
├── events.py         AgentEvent: the union of stream events the agent yields
├── instructions.md   shared system prompt; plugins add their own sections
├── activity/         UI labels for tool calls
├── conversation/     user input, checkpoints, finished replies
├── research/         Spotify search tools
├── deck/             deck tools and live deck state
├── onboarding/       clarifying questions
├── review/           deck balance critique
└── workspace/        sandboxed files with shell and file tools
```

Each package holds its plugin, tools and events. Short plugin instructions live next to the plugin, standalone prompts in Markdown files.

- Hooks run in mount order, so the deck settles before the final reply is published.
- `DeckPlugin` remembers the tracks of every `TracksFoundEvent`. Their URIs stay addable in later runs and after compaction.
- The deck is appended to each request as `<deck_state>` and never stored in the history, so the cached prompt prefix stays valid.
- harnessed always mounts `SkillTools`. `WithoutSkillTools` drops them, since this package has no skills.
- Text deltas marked as progress are provider commentary. The backend skips them, and the completed reply uses `answer_text`.
- harnessed replays provider state only to the model that wrote it, so a conversation can switch models.

## Workspace

`workspace=docker_workspace(image, archive=..., on_archive=...)` gives the build phase a container without network. The image needs `python3` and `tar`. A sandbox lives for one session: its files are packed when a turn ends and unpacked in the next one.

`WorkspaceSeed` and `WorkspaceFiles` are two plugins because the sandbox needs the seed to start, while the files need its shell.

## Persistence

Save each `AgentCommit` atomically. `execution` changes with every commit, `state` only when a turn ends. Reopening drops an interrupted or paused turn but keeps its messages. Sessions without a checkpoint pass `fallback_transcript`.

harnessed 0.38 and later cannot reopen older checkpoints. `conversation/legacy.py` imports them without the partial replies and tool results of an interrupted turn, and the next write uses the new format. Older app versions cannot read it: back up `session_agent_checkpoints` before deployment, since a rollback needs the old rows.

## Spotify

Agent runs only have an app token. In Development Mode, search pages hold at most 10 items and `playlists.items()` needs a user token, so playlists are read over the legacy `/playlists/{id}/tracks` route, one page per call.

A closed `SpotifyClient` cannot reopen, so `Spotify` closes only a client it created itself.
