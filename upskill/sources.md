# Where sessions live

Check each path and use what exists. Formats change between versions, so read the first line of a file before parsing it.

| Harness | Prompts | Full sessions |
| --- | --- | --- |
| Claude Code | `~/.claude/history.jsonl`, one JSON object per line with `display`, `timestamp` in milliseconds, `project`, `sessionId` and `pastedContents` | `~/.claude/projects/<project path with slashes as dashes>/*.jsonl` |
| Codex | `~/.codex/history.jsonl`, with `text`, `ts` in seconds and `session_id` | `~/.codex/sessions/<year>/<month>/<day>/` and `~/.codex/archived_sessions/`. The first line of each session holds the working directory at `payload.cwd` |
| Cursor | none in one file | `~/.cursor/projects/<project path with slashes as dashes>/agent-transcripts/<id>/<id>.jsonl`. Entries carry no date field, so use the file's modified time |
| opencode | none in one file | `~/.local/share/opencode/` |
| Doubao (豆包) | no separate prompt file; prompts are the `role: "user"` entries inside each `trajectory.jsonl` | `.doubao/agent_mode/workspace/.sessions/<sessionId>/agents/<agentId>/system/trajectory.jsonl` |

A harness missing from this table still keeps its history somewhere under the home directory. Look for it before reporting the source as missing.

## Doubao (豆包)

Full path on Windows:

```
C:\Users\<user>\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\.sessions\
```

One folder per session, named by a numeric session id:

```
.sessions/<sessionId>/
├── board.md                                    # task board for the session
├── memory/MEMORY.md                            # saved memory, if any
└── agents/<agentId>/
    ├── socket/briefing.md, findings.jsonl
    └── system/
        ├── assignment.md                       # the user's original request for this agent
        └── trajectory.jsonl                    # the conversation, OpenAI-style messages
```

`trajectory.jsonl` is one JSON object per line, in this shape:

```json
{"role": "user|assistant|system|tool", "content": "string", "tool_calls": [...], "tool_call_id": "..."}
```

Three differences from the harnesses above, and what to do about each:

1. **No timestamp field.** Date every prompt from the session folder's `LastWriteTime`, and order prompts within a session by line position. State in the notes that dates are session-level, not prompt-level.
2. **No project path field.** One session can touch several projects. Match prompts to the project by content (file paths, folder names, repo names mentioned in the prompt) rather than by a logged path, and say which match rule you used.
3. **Tool traffic is inline.** `role: "tool"` entries and `assistant` entries carrying `tool_calls` are the agent's side. They answer "which commands and skills ran most" and "what was happening just before a correction", the same role full sessions play elsewhere. Read them, but keep `role: "user"` entries as the prompt corpus.

`assignment.md` repeats the first user turn of that agent and is the cheapest place to confirm what a session was about before opening the full trajectory.

## Matching prompts to the project

Match on the project's folder name as a whole path segment, not on one exact path. A worktree, a renamed folder and a tool that manages its own checkouts each log under a different path. List the matched paths in the notes so the person can spot one that doesn't belong.

Where the prompt file carries no path, as with Codex, read each session's working directory and keep the sessions that ran inside the project.

Prompts about this project typed inside another project's session are left out. Say so in the report when a search shows there are some.

## Pastes and images

Claude Code stores a prompt's `display` with placeholders: `[Image #1]` for a screenshot and `[Pasted text #1 +37 lines]` for a paste. A short paste keeps its text in `pastedContents`. A long one is stored elsewhere by hash. Count the ones you could not recover.

Doubao inlines pasted text in `content` in full, and attached files arrive as absolute paths in the prompt text. No placeholder recovery is needed there.

## What the prompt file leaves out

The prompt file holds what the person typed. The full sessions also hold what the agent did, which answers two questions the prompts cannot. One is which commands and skills the agent ran most. The other is what it was doing just before a correction.

Open a session to read it only for a pattern you intend to act on.