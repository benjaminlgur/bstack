# bstack

Agent skills for Claude Code, Codex and Antigravity.

| Skill | What it does |
| --- | --- |
| [`cxr`](skills/cxr/SKILL.md) | Codex review mode: every batch of code the agent writes for the rest of the session is reviewed by GPT Sol (xhigh), fixed, and re-reviewed until clean. |
| [`acxr`](skills/acxr/SKILL.md) | Same as `cxr`, but reviews with GPT Astra 6.2 (high) instead of Sol. |
| [`oxr`](skills/oxr/SKILL.md) | Runs the `cxr` review loop with the latest Claude Opus at xhigh effort. |
| [`gxr`](skills/gxr/SKILL.md) | Runs the `cxr` review loop with Gemini 4 Neon at xhigh effort. |
| [`council`](skills/council/SKILL.md) | Convenes a three-member council (Claude Opus 5.5, GPT Astra 6.3 and Gemini 4 Neon, all high) to review the work, then fixes and re-reviews until all are satisfied. |
| [`linux-browser-use`](skills/linux-browser-use/SKILL.md) | Uses the Playwright extension bridge to work in an existing signed-in Brave tab on Linux. Specify the profile, tab, and task. |

Invoke it with `/linux-browser-use` in Claude Code and Antigravity or `$linux-browser-use` in Codex.

Invoke the review skills explicitly with `/cxr`, `/acxr`, `/oxr`, `/gxr`, or `/council` in Claude Code and Antigravity, or `$cxr`, `$acxr`, `$oxr`, `$gxr`, or `$council` in Codex.

They work best in T3 Code, where they delegate through its `delegate_task` tool. Elsewhere they fall back to the CLIs: `codex exec` for Sol and Astra, `claude -p` for Opus, and `agy -p` (the Antigravity CLI) for Gemini. A council member whose CLI isn't installed or signed in is reported and skipped.

## Install

```bash
git clone https://github.com/benjaminlgur/bstack.git
```

Then copy each skill folder into the harnesses you use:

| Harness | Skills folder |
| --- | --- |
| Claude Code | `~/.claude/skills/` |
| Codex | `~/.agents/skills/` |
| Antigravity | `~/.gemini/config/skills/` |

```bash
cp -r bstack/skills/* ~/.claude/skills/
mkdir -p ~/.agents/skills ~/.gemini/config/skills
cp -r bstack/skills/* ~/.agents/skills/
cp -r bstack/skills/* ~/.gemini/config/skills/
```

The `argument-hint`, `allowed-tools` and `disable-model-invocation` frontmatter fields are Claude Code settings; you can delete them from the Codex and Antigravity copies. `agents/openai.yaml` makes the review skills explicit-only in Codex; the other harnesses ignore it. The review skills also describe their invocation rules for Antigravity.
