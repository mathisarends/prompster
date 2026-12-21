## agent package

Prompster's deck-building agent. It is a thin layer over [harnessed](https://github.com/mathisarends/harnessed): one live harnessed session, a set of plugins, and nothing that harnessed already does.

```
agent/
├── agent.py          Agent: opens the session, streams turns, pause/resume/stop/abort
├── events.py         AgentEvent: the union of stream events the agent yields
├── instructions.md   shared system prompt; plugins add their own sections
├── activity/         UI labels for tool calls (call envelopes) → ToolCallAnnouncedEvent
├── conversation/     user input, checkpoints, provider replay, finished replies
├── research/         Spotify search tools → TracksFoundEvent, PlaylistsFoundEvent, SpotifyRetryEvent
├── deck/             deck tools and live deck state → Deck*Event
├── onboarding/       clarifying questions → QuestionAskedEvent
└── review/           deck balance critique
```

Each capability package holds its plugin, tools and events. Tools follow harnessed's idiom: flat signatures with `Annotated[..., Field(...)]` parameters and the docstring as description; short plugin instructions live inline next to the plugin. Only standalone prompts (`instructions.md`, the compaction and critic prompts) are Markdown files.

### agent

```python
async with Agent(
    llm,                       # pydantic_ai model
    phase=Phase.BUILD,
    deck=deck,                 # the workspace deck, or None
    checkpoint=checkpoint,     # AgentCheckpoint from the last commit, or None
    on_commit=save,            # async (AgentCommit) -> None
    session_id=str(session.id),
) as agent:
    async for event in agent.stream(text, images=images, curation_events=events):
        ...
```

`pause_after_current_step()`, `resume()`, `stop_after_current_step()` and `abort()` act on the running turn from any task, and `abort()` also cancels a running model request or tool. So an HTTP request can pause a turn that a websocket is streaming. Status changes arrive on the stream as `Session.StatusChangedEvent`.

`Agent` composes its `Harness` itself instead of using harnessed's `Agent`, whose default `SkillTools` would advertise an empty catalog. Each phase mounts only its own plugins. Hooks run in mount order, so the deck settles before the final reply is published.

Sessions from before checkpoints pass `fallback_transcript`, which seeds the history when there is no checkpoint.

### events

Plugins define typed events with `@event`, register them in `emits` and publish them with `ctx.emit` in tools or `SessionContext.emit` in hooks. They reach `session.stream` like harnessed's own events, and `Agent.stream` yields the subset in `AgentEvent`:

| Event | From |
| --- | --- |
| `Text.DeltaEvent`, `AssistantRepliedEvent` | harnessed, `ReplyPlugin` |
| `ToolCallAnnouncedEvent`, `Tool.CallFinishedEvent` | `ToolActivityPlugin`, harnessed |
| `TracksFoundEvent`, `PlaylistsFoundEvent`, `SpotifyRetryEvent` | `ResearchPlugin` |
| `DeckCreatedEvent`, `DeckTracksAdded/Removed/ReplacedEvent` | `DeckPlugin` |
| `QuestionAskedEvent` | `OnboardingPlugin` |
| `Compaction.StartedEvent/AppliedEvent/FinishedEvent` | harnessed compaction |
| `Session.StatusChangedEvent`, `TurnResultEvent` | harnessed run control |

Plugins also listen to each other's events: `DeckPlugin` remembers the tracks in every `TracksFoundEvent`, so their URIs stay addable, also in later runs and after compaction.

The backend skips text deltas marked as progress. The completed reply uses `answer_text` so provider commentary stays out of the chat. Unlabelled replies still work.

### persistence

`CheckpointStore` maps Harnessed commits to the existing two JSONB columns. Save each `AgentCommit` atomically. Replace `execution` with the journal since the latest snapshot and replace `state` only when the commit supplies a new snapshot. The snapshot includes the deck's track catalog. A paused checkpoint reopens idle, ready for the next message.

The reader also accepts split checkpoints from the previous 0.26 Git pin, which stored the conversation separately from the open turn. It checks the checksum of the original state before harnessed upgrades it. The next write upgrades them.

Back up the checkpoint table before deployment and upgrade readers before enabling new writes, since the old application cannot read the new format.

### spotify

Agent runs only have an app token. In Spotify's Development Mode search pages hold at most 10 items and `playlists.items()` needs a user token, so playlists are read over the legacy `/playlists/{id}/tracks` route, one page per tool call to keep results small.

Research tools run in parallel and share one client. A closed `SpotifyClient` cannot reopen, so `Spotify` closes only a client it created itself.

### context management

- The current deck is appended to each request as `<deck_state>` and is never stored in the history, so the cached prompt prefix stays valid.
- harnessed compacts the history at 80% of the context window and after a provider context-length error, keeping the last three steps.
- `ProviderReplayGuard` drops provider replay state from replies of another model, so a conversation can switch models.
