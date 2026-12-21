# Prawn

Bespoke Discord assistant bot for the _Shrimp Gang_.

Prawn is an async, LLM-powered Discord bot built around a typed
event-routing core. Slash commands and scheduled deliveries enter through
one dispatcher. Interactive LFG work is handled directly, while longer
running operations flow through a concurrent worker pool.

## Features

- **`/ask`** — ask the bot a question. Prawn uses the question to select
  relevant tools for League of Legends and Valorant stats from OP.GG or
  stored Riot ID lookup. General questions use no specialized tools. If
  tool selection fails, Prawn logs the failure and attempts a general answer.
- **`/summarize`** — summarize recent channel history over an optional
  lookback window.
- **`/schedule`** — schedule an event (voice/stage channel or free-text
  location).
- **`/remind`** — set a reminder, either after a relative delay ("in 10
  minutes") or at an absolute time ("tomorrow at noon"); delivered back
  to the channel when it fires.
- **`/lfg`** — create an interactive looking-for-group post that players
  can join or the creator can cancel with Discord buttons.

## Architecture

- **Infrastructure** (`prawn`) — reusable language-model, tool, repository,
  protocol, session, timer, and worker-pool building blocks.
- **Discord application** (`prawn_discord`) — the bot built on top of the
  `prawn` infrastructure, including its events, commands, delegates, and
  Discord-specific adapters.
- **Routing** (`DiscordEventDispatcher`) — the single ingress point for
  typed Discord events. LFG events are handled directly, while all other
  events are placed on the asynchronous work queue.
- **Queued execution** (`EventWorkerPool`) — runs configurable concurrent
  workers that retrieve queued events. A failing handler is logged without
  stopping the remaining workers.
- **Event handling** (`DiscordQueuedEventHandler`) — maps queued events to their
  per-feature delegates and supplies the Discord capabilities each operation
  requires. Delayed reminders re-enter through the dispatcher.
- **Language models** (`LanguageModelPrimitives`) — a pluggable
  `LanguageModel` abstraction with interchangeable backends (OpenAI,
  OpenRouter, local CLI-driven model), so the assistant's provider can be
  swapped without touching command logic.
- **MCP tools** (`prawn.tools.mcp`) — a Model Context Protocol client
  supporting both stdio and HTTP transports, used to expose external
  tool calls (e.g. game-stat lookups) to the language model.
- **Discord adapters** — thin wrappers (`DiscordEventRegistrar`,
  `MessageableChannelFetcher`) that translate
  between `discord.py` and the bot's internal event/response types,
  keeping the core logic testable without a live Discord connection.

## Requirements

- Python >= 3.14
- [uv](https://github.com/astral-sh/uv) (or `pip`) for dependency
  management

## Setup

1. Install dependencies:

   ```sh
   uv sync
   ```

2. Create a `.env` file in the project root with:

   ```
   DISCORD_BOT_TOKEN=your-discord-bot-token
   DISCORD_GUILD_ID=your-discord-server-id
   LANGUAGE_MODEL=GPT_5_4
   OPENAI_API_KEY=your-openai-api-key
   OPENROUTER_API_KEY=your-openrouter-api-key
   SUPABASE_URL=your-postgres-connection-string
   DISCORD_EVENT_WORKERS=4  # optional, defaults to 4
   LOG_LEVEL=INFO  # optional, defaults to INFO
   ```

   `LANGUAGE_MODEL` defaults to `GPT_5_4`. Set it to
   `GEMMA_4_26B_A4B` to use OpenRouter. Only the API key for the selected
   model's provider is required.

3. Run the bot:

   ```sh
   uv run main.py
   ```

## Testing

```sh
uv run pytest
```

Tests use `pytest-asyncio` (auto mode) and cover the event pipeline,
Discord adapters, command builders, and dispatching.

The `/ask` tests use scripted model responses to exercise routing and tool
dispatch without network calls. To check routing quality with a live model,
try a general question, a game stats question, a stored Riot ID lookup,
and a question involving both games in a test guild. Check the
`Selected ask capabilities` log entries and the corresponding answers.
