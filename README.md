# Prawn

Bespoke Discord assistant bot for the _Shrimp Gang_.

Prawn is an async, LLM-powered Discord bot built around a generic
event-routing core. Slash commands and gateway events (reactions,
scheduled deliveries) flow through a single partitioned pipeline that
keeps per-channel processing isolated, so one channel's traffic or a
crashed handler can't stall another.

## Features

- **`/ask`** — ask the bot a question. Supports mode-specific tool access
  via MCP (League of Legends and Valorant stats, fetched from an OPGG MCP
  server), in addition to general Q&A.
- **`/summarize`** — summarize recent channel history over an optional
  lookback window.
- **`/schedule`** — schedule an event (voice/stage channel or free-text
  location).
- **`/remind`** — set a reminder, either after a relative delay ("in 10
  minutes") or at an absolute time ("tomorrow at noon"); delivered back
  to the channel when it fires.
- **`/lfg`** — post a "looking for group" call that tracks reactions and
  automatically expires after a configurable wait.

## Architecture

- **Event pipeline** (`EventManager`) — a generic, type-parameterized
  async pipeline that partitions inbound events by channel into
  independent queues, each drained by its own worker. A failing handler
  logs and keeps its partition alive rather than taking down the bot.
  Responses also support self-scheduling (delayed delivery, with
  cancel/overwrite by key) for reminders and LFG timeouts.
- **Routing** (`DiscordEventRouter`) — dispatches events to per-feature
  responders (Ask, Summarize, Schedule, Remind, LFG) behind a common
  `Responder` protocol.
- **Language models** (`LanguageModelPrimitives`) — a pluggable
  `LanguageModel` abstraction with interchangeable backends (OpenAI API,
  local CLI-driven model), so the assistant's provider can be swapped
  without touching command logic.
- **MCP tools** (`prawn.tools.mcp`) — a Model Context Protocol client
  supporting both stdio and HTTP transports, used to expose external
  tool calls (e.g. game-stat lookups) to the language model.
- **Discord adapters** — thin wrappers (`DiscordEventSource`,
  `DiscordResponseSink`, `MessageableChannelFetcher`) that translate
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
   OPENAI_API_KEY=your-openai-api-key
   LOG_LEVEL=INFO  # optional, defaults to INFO
   ```

3. Run the bot:

   ```sh
   uv run main.py
   ```

## Testing

```sh
uv run pytest
```

Tests use `pytest-asyncio` (auto mode) and cover the event pipeline,
Discord adapters, command builders, and responders.
