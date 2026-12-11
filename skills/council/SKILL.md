---
name: council
description: Convenes a three-member council (Claude Opus 5.5, GPT Astra 6.3 and Gemini 4 Neon, all at high reasoning) on the user's request, usually a review or feedback, then fixes what you agree with and re-reviews until all members are satisfied. Invoke ONLY when the user explicitly invokes it, by typing `/council` (Claude Code, Antigravity) or `$council` (Codex). Never invoke it for a general review request or on your own initiative.
argument-hint: "[what the council should review or weigh in on]"
disable-model-invocation: true
---

# Council

The request is the text after the skill's name in the message that invoked it (Claude Code also passes it as an `ARGUMENTS:` line at the end of this skill). If it is empty, the council takes up whatever the user's message or the current task is about.

Before an audit, address outstanding PR comments, fix known issues, and run
relevant checks. Give the council the updated implementation; do not defer known
fixes until reviews return. If the user wants to discard the implementation
and explore new ideas, skip fixes to code being replaced.

## Members

The council has exactly three members. Start every member in parallel for every
round:

| Member | Model | Reasoning effort |
| --- | --- | --- |
| Claude Opus 5.5 | `claude-opus-5-5` | `high` |
| GPT Astra 6.3 | `gpt-6.3-astra` | `high` |
| Gemini 4 Neon | `gemini-4-neon` | `high` |

Each member is a separate run, even when you are running on one of these models
yourself. If a member is unavailable, or only at a different model or effort,
report it instead of substituting, and run the council with the members that are
available.

## Starting the members

**In T3 Code** (the `delegate_task` tool exists): call `orchestrator_capabilities`
once, then call `delegate_task` once per member in the same turn, with
`role: "review"` for a review:

- Opus: `target: {providerInstanceId: "claudeAgent", model: "claude-opus-5-5", options: {effort: "high"}}`
- Astra: `target: {providerInstanceId: "codex", model: "gpt-6.3-astra", options: {reasoningEffort: "high"}}`
- Gemini: `target: {providerInstanceId: "antigravity", model: "gemini-4-neon", options: {thought_level: "high"}}`

If `orchestrator_capabilities` lists different ids or option names, use what it
lists. If a member's provider is disabled (`canRunChildTask: false`), or lacks
its model or `high`, report that and go on without it (see Members). Each new
round is a new `delegate_task`, not a message to an earlier delegate.

**Outside T3 Code** (Claude Code, Codex or Antigravity on its own): run each
member as a CLI process, all in parallel, from the project root. A high-effort
run can take more than 10 minutes, so run each one in the background (in Claude
Code, its own Bash call with `run_in_background: true`) or with a long timeout:

```bash
codex exec -m gpt-6.3-astra -c model_reasoning_effort=high -s read-only --skip-git-repo-check -C <project-root> -o <astra-out-file> "Read the council brief at <brief-file> and follow it."
claude -p "Read the council brief at <brief-file> and follow it." --model claude-opus-5-5 --effort high --permission-mode plan --add-dir <brief-dir> > <opus-out-file>
agy -p "Read the council brief at <brief-file> and follow it." --model gemini-4-neon-high --mode plan --add-dir <brief-dir> --print-timeout 60m > <gemini-out-file>
```

- Keep each prompt directly after `-p`. `--add-dir` takes several values and
  swallows a prompt placed after it. `claude` and `agy` have no `-C`, so start
  them in the project root.
- In Claude Code, use `claude -p` for Opus, not the Agent tool: the Agent tool's
  `opus` alias runs on the session's own model whenever that is any Opus, so it
  cannot pin Opus 5.5.
- `agy` takes the effort in the model slug. If `agy models` lists no
  `gemini-4-neon` slug at `high`, report that and go on without Gemini. `agy`
  needs one interactive sign-in first; `authentication required` means the user
  has to run `agy` once.
- If your sandbox blocks a command (no network, or writes outside the
  workspace), ask for approval to run it outside the sandbox.
- Read each output file as its process exits. `<astra-out-file>` holds only Astra's
  final answer. If a run failed, show the user its error (not logged in, model
  unavailable, usage limit) instead of switching models, and go on with the
  members that ran.

Put the brief and output files outside the project (your scratchpad directory,
else the system temp directory) and use new names each round, so they never show
up in a member's diff.

## Briefing the members

Members start with none of this conversation. Give each the same brief: the
user's request; the context they need (project path, what changed and why, how to
see it, such as uncommitted changes, a base branch, a commit, or file paths; the
checks you ran and their results; known trade-offs); and what to return.

For review or feedback, tell them to stay read-only: no edits, commits, pushes,
or PR comments. The CLI runs back this up for Astra (`-s read-only`) and Opus
(`--permission-mode plan`); `agy --mode plan` investigates read-only but its docs
don't promise it blocks writes, and T3 delegates rely on the instruction alone.
Check `git status` after each round, and if a member changed files, stop and tell
the user before touching anything.

For a code review, ask each member for a score out of 10 along with its findings.
Tell code-review members not to deduct points for missing permanent tests on
narrow fixes, UI polish, or exotic edges when the author provides verification
proof, and to flag low-value or redundant new tests in the diff.

## Rounds

Do not wait idle. When a member's result arrives, check its findings against the
code at once and decide what to fix while the other members run. Do not edit
files while another member is still reviewing the same checkout. If the user's
instructions mark a member as non-blocking, do not wait for it; treat a late
result as feedback and do not record its score.

Collect every member's response and summarize the useful findings,
disagreements, and recommended next steps.

Count each full review pass as one round. A fresh review after fixes starts a
new round.

Treat findings as claims to check, not orders. If you agree with a
recommendation, make the change; if you decline one, say why. After making
changes, rerun the relevant checks and start a fresh round, giving the members
your reasons for anything you declined. Continue until every member is
satisfied with the outcome.

Do not let repeated reviews result in scope creep. It is your job to fight to
keep scope limited. Never add tests or extract helpers solely to satisfy
optional nits or chase a higher score once real bugs are fixed.

## Reporting

If the work ends in a pull request, put the results in the PR description.
Put this section before the model and harness line at the end:

```markdown
## Council review

Rounds: 2

| Delegate | Round 1 | Round 2 |
| --- | --- | --- |
| Claude Opus 5.5 | 7/10 | 9/10 |
| GPT Astra 6.3 | 8/10 | 10/10 |
| Gemini 4 Neon | 8/10 | 9/10 |
```

If a delegate gives no score, write `no score`. Do not invent one. If a member
was unavailable and did not take part, write `not run`.
If the PR is open, edit the description. Do not post a comment for this.
If there is no PR, put the same results in the final reply only.
