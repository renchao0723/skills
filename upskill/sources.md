# Where sessions live

Use only the session sources listed below. Check which paths exist and confirm the format before parsing a file. If a source is unavailable, note it and continue.

| Source | Prompts | Session files |
| --- | --- | --- |
| Claude Code | `~/.claude/history.jsonl`, one JSON object per line with `display`, `timestamp` in milliseconds, `project`, `sessionId` and `pastedContents` | `~/.claude/projects/<project path with slashes as dashes>/*.jsonl` |
| Codex | `~/.codex/history.jsonl`, with `text`, `ts` in seconds and `session_id` | `~/.codex/sessions/<year>/<month>/<day>/` and `~/.codex/archived_sessions/`. The first line of each session holds the working directory at `payload.cwd` |
| Cursor | none in one file | `~/.cursor/projects/<project path with slashes as dashes>/agent-transcripts/<id>/<id>.jsonl`. Entries carry no date field, so use the file's modified time |
| opencode | none in one file | `~/.local/share/opencode/` |
| DeepSeek | User messages in a local DeepSeek Chat export | User-specified conversation files, such as `conversations.json` |
| Qwen (千问 / 通义千问) | User messages in Qwen Chat exports or Qwen Code sessions | User-specified local chat exports or project session logs |

## DeepSeek and Qwen exports

Read only local chat exports the user provides or identifies. Inspect the file structure before parsing. For an archive, read the relevant conversation files in place. Keep raw exports outside the project's working files. If no export is available, note the gap and continue with other sources.

- **DeepSeek** — Check the export for `conversations.json`. If a conversation uses a `mapping` tree, follow the selected branch from `current_node` through its parents and reverse it into reading order. Extract user text from the message's text parts or request fragments. Skip reasoning and assistant responses.
- **Qwen (千问 / 通义千问)** — For Qwen Chat, check the supplied export for an ordered message list or a message tree such as `chat.history.messages`. Use the selected branch when available. For Qwen Code, use project session logs identified by the user or the installed client's project-specific export. Confirm the recorded working directory before including a session.
- **Project match** — Prefer recorded project paths. For pathless chats, use an explicit project selection or clear repository references in the conversation. Exclude ambiguous or unrelated turns, especially in mixed-project chats. Record how the match was made.
- **Counting** — Check the role on the message or its author and count only user turns. Preserve original IDs and timestamps when present. For missing dates, retain message order and report the date as unknown. Deduplicate overlapping exports by source, conversation ID and message ID. If a listed tool already recorded the chat, count it once under that tool. A model name alone does not establish a second session. Keep genuine repeated prompts.

## Matching prompts to the project

Match on the project's folder name as a whole path segment, not on one exact path. A worktree, a renamed folder and a tool that manages its own checkouts each log under a different path. List the matched paths in the notes so the person can spot one that doesn't belong.

When a prompt file lacks a path but the session records a working directory, as with Codex, match on that directory. For exports without either field, use the project matching rules above.

Prompts about this project typed inside another project's session are left out. Say so in the report when a search shows there are some.

## Pastes and images

Claude Code stores a prompt's `display` with placeholders: `[Image #1]` for a screenshot and `[Pasted text #1 +37 lines]` for a paste. A short paste keeps its text in `pastedContents`. A long one is stored elsewhere by hash. Count the ones you could not recover.

## What the prompt file leaves out

The prompt file holds what the person typed. The full sessions also hold what the agent did, which answers two questions the prompts cannot. One is which commands and skills the agent ran most. The other is what it was doing just before a correction.

Open a session to read it only for a pattern you intend to act on.