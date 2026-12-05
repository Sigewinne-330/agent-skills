# agent-skills

Custom skills for AI coding agents (Claude, Antigravity, and other `SKILL.md`-compatible agents), kept here for safekeeping and version history.

| Skill | Platform | What it does |
|---|---|---|
| [`ib-p2-corpus`](ib-p2-corpus/SKILL.md) | Cross-platform (Claude, Antigravity, Codex, etc.) | Objective chapter/scene factual indexes, timeline & homonym-disambiguation tables, and a zero-dependency Python CLI (`scripts/corpus_search.py`) for verbatim retrieval and proximity search across Xiao Hong's *Tales of Hulan River* (《呼兰河传》) and William Faulkner's *The Sound and the Fury* (《喧哗与骚动》, Li Wenjun translation). |
| [`claude/sidspark-blog-post`](claude/sidspark-blog-post/SKILL.md) | Claude (Claude in Chrome) | Writes a physics/maths article for [Sidspark](https://sidspark.site) and saves it as a ready-to-publish WordPress draft using Claude in Chrome (`javascript_tool`), house style, SVG figures, MathJax, and REST API. |
| [`antigravity/sidspark-blog-post`](antigravity/sidspark-blog-post/SKILL.md) | Antigravity (`chrome-devtools` MCP) | Adapted version for Antigravity using `chrome-devtools` MCP (`evaluate_script`, `navigate_page`, `list_pages`), supporting local fallback checks and optional private (`status: 'private'`) test publishing. |

## Installation

Each skill is a self-contained folder (`SKILL.md` plus its `scripts/`, `references/`, and/or `resources/`). Install or symlink the **entire skill folder**, not just `SKILL.md`:

- **Claude Code:** copy or symlink to `~/.claude/skills/`, e.g.
  - `ln -s "$(pwd)/ib-p2-corpus" ~/.claude/skills/ib-p2-corpus`
  - `cp -R claude/sidspark-blog-post ~/.claude/skills/`
- **Antigravity:** copy or symlink to `~/.gemini/config/skills/`, e.g.
  - `ln -s "$(pwd)/ib-p2-corpus" ~/.gemini/config/skills/ib-p2-corpus`
  - `cp -R antigravity/sidspark-blog-post ~/.gemini/config/skills/`
- **Claude apps (claude.ai / desktop):** zip the skill folder and upload it as a skill, e.g.
  - `zip -r ib-p2-corpus.zip ib-p2-corpus`
  - `cd claude && zip -r sidspark-blog-post.zip sidspark-blog-post`
