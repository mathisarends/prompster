## agent package

Prompster's deck-building agent. It is a thin layer over [harnessed](https://github.com/mathisarends/harnessed): one live harnessed session, a set of plugins, and nothing that harnessed already does.

```
agent/
├── agent.py          Agent: opens the session, streams turns, pause/resume/stop/abort
├── events.py         AgentEvent: the union of stream events the agent yields
├── instructions.md   shared system prompt; plugins add their own sections
├── activity/         UI labels for tool calls (call envelopes) → ToolCallAnnouncedEvent
├── conversation/     user input, checkpoints, finished replies
├── research/         Spotify search tools → TracksFoundEvent, PlaylistsFoundEvent, SpotifyRetryEvent
├── deck/             deck tools and live deck state → Deck*Event
├── onboarding/       clarifying questions → QuestionAskedEvent
├── review/           deck balance critique
└── workspace/        sandboxed files with shell and file tools
```

Each capability package holds its plugin, tools and events. Tools follow harnessed's idiom: flat signatures with `Annotated[..., Field(...)]` parameters and the text for the model in `@tool(description=...)`; short plugin instructions live inline next to the plugin. Only standalone prompts (`instructions.md`, the compaction and critic prompts) are Markdown files.

### agent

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

`pause_after_current_step()`, `resume()`, `stop_after_current_step()` and `abort()` act on the running turn from any task, and `abort()` also cancels a running model request or tool. So an HTTP request can pause a turn that a websocket is streaming. Status changes arrive on the stream as `SessionStatusChangedEvent`.

harnessed's `Agent` always mounts `SkillTools`. This package has no skills, so `WithoutSkillTools` drops the two tools from each request. Each phase mounts only its own plugins. Hooks run in mount order, so the deck settles before the final reply is published.

Sessions from before checkpoints pass `fallback_transcript`, which seeds the history when there is no checkpoint.

### events

Plugins define typed events with `@event`, register them in `emits` and publish them with `ctx.emit` in tools or `SessionContext.emit` in hooks. They reach `session.stream` like harnessed's own events, and `Agent.stream` yields the subset in `AgentEvent`:

| Event | From |
| --- | --- |
| `TextDeltaEvent`, `AssistantRepliedEvent` | harnessed, `ReplyPlugin` |
| `ToolCallAnnouncedEvent`, `ToolCallFinishedEvent` | `ToolActivityPlugin`, harnessed |
| `TracksFoundEvent`, `PlaylistsFoundEvent`, `SpotifyRetryEvent` | `ResearchPlugin` |
| `DeckCreatedEvent`, `DeckTracksAdded/Removed/ReplacedEvent` | `DeckPlugin` |
| `QuestionAskedEvent` | `OnboardingPlugin` |
| `CompactionStarted/Applied/FinishedEvent` | harnessed compaction |
| `SessionStatusChangedEvent`, `RunResultEvent` | harnessed run control |

Plugins also listen to each other's events: `DeckPlugin` remembers the tracks in every `TracksFoundEvent`, so their URIs stay addable, also in later runs and after compaction.

The backend skips text deltas marked as progress. The completed reply uses `answer_text` so provider commentary stays out of the chat. Unlabelled replies still work.

### workspace

`workspace=docker_workspace(image, archive=..., on_archive=...)` gives the build phase a container without network and harnessed's shell and file tools. The image needs `python3` and `tar`.

`WorkspaceSeed` fills a sandbox with `deck/tracks.jsonl`. The sandbox needs the seed to start, so `WorkspaceFiles`, which needs the shell, is a second plugin and saves Spotify results under `research/`. A sandbox lives for one session: the agent's files are packed with `tar` when a turn ends and unpacked inside the next sandbox.

### persistence

`CheckpointStore` maps harnessed commits to two JSONB columns. Save each `AgentCommit` atomically. `execution` changes with every commit and holds harnessed's checkpoint, including the deck's track catalog, and the messages of the open turn. `state` holds all earlier messages and is replaced only when a turn ends. An interrupted or paused turn is dropped on reopening, but its messages stay.

harnessed 0.38 and later cannot reopen checkpoints written by 0.37 or earlier. `conversation/legacy.py` imports them instead: the finished conversation, the track catalog and the user's last unanswered message. Partial replies and tool results of an interrupted turn are left out. The next write stores the session in the new format.

Older versions of the app cannot read the new format. Back up `session_agent_checkpoints` before deployment, since a rollback needs the old rows.

### spotify

Agent runs only have an app token. In Spotify's Development Mode search pages hold at most 10 items and `playlists.items()` needs a user token, so playlists are read over the legacy `/playlists/{id}/tracks` route, one page per tool call to keep results small.

Research tools run in parallel and share one client. A closed `SpotifyClient` cannot reopen, so `Spotify` closes only a client it created itself.

### context management

- The current deck is appended to each request as `<deck_state>` and is never stored in the history, so the cached prompt prefix stays valid.
- harnessed compacts the history at 80% of the context window and after a provider context-length error, keeping the last three steps.
- harnessed replays provider state only to the model that wrote it, so a conversation can switch models.
