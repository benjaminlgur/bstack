---
name: gxr
description: Turns on session-wide code review by Gemini 4 Neon at xhigh effort. Review each batch, fix agreed findings, and re-review until clean. Invoke only when the user requests this mode with `/gxr` (Claude Code, Antigravity), `$gxr` (Codex), or the standalone token `gxr`. Skip generic review requests and discussions of the skill itself.
argument-hint: "[task]"
allowed-tools: mcp__t3-code__orchestrator_capabilities, mcp__t3-code__delegate_task, mcp__t3-code__task_cancel, Bash(agy models), Bash(agy -p:*)
---

# Gemini Neon review mode

For the rest of the session, have Gemini 4 Neon review each batch of code you write at `xhigh` effort. Check the findings, make the smallest fixes you agree with, and repeat until a round turns up nothing worth acting on. Keep the mode on across follow-ups and new tasks until the user turns it off, for example with "gxr off".

Start any task in the user's message. Claude Code also passes the task on an `ARGUMENTS:` line. Treat any unreviewed code you already wrote this session as the first batch. If there's no task or code to review yet, confirm in one line that Gemini Neon review mode is on.

## When to review

- Review a coherent batch of work after running the usual checks and before reporting it done or ending your turn. On longer tasks, review at each milestone.
- Skip prose, comments, and throwaway inspection or debugging scripts. Keep those scripts outside the repo.
- Review scripts the user will keep, schedule, or rerun like any other code. For a one-off script with hard-to-undo effects such as a database backfill or bulk deletion, review that file **before** running it.

## Running a review

In T3 Code, use one new review delegate per round, including re-reviews.

1. Call `orchestrator_capabilities` with `search: "neon"` once per thread before the first review. Confirm that Antigravity can run Gemini 4 Neon at `xhigh`. Use `target: {providerInstanceId: "antigravity", model: "gemini-4-neon", options: {thought_level: "xhigh"}}`.
2. Start `delegate_task` with `role: "review"`, `mode: "async"`, `isolation: "shared"` so the reviewer sees uncommitted work, the target above, the full brief below as `task`, and a fresh `clientRequestId`. Save the `taskId`. Each child starts without history. Never continue a reviewer via `t3_thread_send`.
3. Follow the returned `next` and wait for completion. Don't poll, start a second reviewer, or change the files being reviewed. On a timeout, transient error, or empty reply, cancel any still-running task with `task_cancel` and retry once with the same brief. If the retry fails, report the incomplete review.

If the provider, model, or effort is unavailable, or authentication or usage limits block the review, stop and report the problem. Leave the batch unapproved. Don't substitute another model, lower effort, a CLI inside T3, or your own review.

### Outside T3 Code

Only when T3 tools are absent and a direct `orchestrator_capabilities` call fails, use the Antigravity CLI. Check `agy models` for the Neon xhigh slug. If the CLI lists separate effort levels for the base model, use `--model gemini-4-neon --effort xhigh` instead. If you can't confirm Neon at xhigh, report the problem.

Run from the project root with a long timeout or in the background. Write the same brief to a fresh temporary directory outside the project each round. Keep the prompt directly after `-p`.

```bash
agy -p "Read the review brief at <brief-dir>/brief.md and follow it." --model gemini-4-neon-xhigh --mode plan --add-dir "<brief-dir>" --print-timeout 60m > "<brief-dir>/review.txt"
```

Read the output after the command exits. If the command fails or produces no substantive review, report the problem and leave the batch unapproved.

Both T3 and the CLI rely on the brief's review-only instruction. Keep CLI plan mode on, and check the working tree before and after each round. If the reviewer changes files, stop and tell the user before touching them.

### The brief

Scope the review to the batch. Leave unrelated work untouched. If you can't separate it, ask the user. State the user's intent and exclusions in one or two sentences. List checks and results, including any missing checks and pre-existing failures. Fix failures introduced by the batch before sending it.

Keep the same diff command across rounds. For uncommitted work, use `git diff HEAD -- <paths>` and include untracked files in scope from `git status --short`. For branch work use `git diff $(git merge-base HEAD <base-branch>) -- <paths>`. For a single commit use `git show <sha>`. Outside Git, list the files.

Send this brief in round one.

```text
Review only. Do not edit files, commit, push, comment on PRs, or start subagents.
Repo: <absolute path>
Intent: <what the user wants>
Out of scope: <what the change deliberately excludes>
Checks: <commands and results>
Read: <diff command and untracked files in scope>
Focus: <for later batches, what changed since the last clean review>
Read surrounding code. Find bugs, broken callers, and mismatches with the intent.
Skip style unless it hides a bug. Flag unnecessary code, tests, or guards.
blocker = intended case wrong. should = real bug callers will hit within scope.
nit = other paths, rare cases, small costs, and other optional improvements.
Reply with:
VERDICT: APPROVE or CHANGES
G1 [blocker|should|nit] <file>:<line> <claim>. Fix: <suggestion>
```

For each re-review, repeat the full brief and append the updated ledger.

```text
Ledger:
G1 fixed: <what changed>
G2 disagree: <evidence from code, test, or output>
G3 declined (nit): <one line>
Changed since last round: <files or diff command>
Check only open IDs and changed code. Mark each old ID resolved or still open
with a reason. Number new findings after the last ID.
```

## Handling findings

Record the scoped diff's `--shortstat` before the first round. Track each finding's ID, severity, and outcome per batch. Verify the claim and severity yourself.

- For a real blocker or should, make the smallest fix that addresses the failure. Prefer deleting or narrowing unnecessary code. Add a focused regression test when the intent needs it.
- For disagreements, record evidence. Decline nits and out-of-scope changes in one line each. Mention issues in code you didn't write this session to the user and leave that code alone.
- Rerun affected checks and compare the diff size. Trim unnecessary growth. Request a fresh review after fixing a blocker or should. Nits and changes only to comments, docs, or formatting need no further round.
- Reopen settled findings only for new evidence. If a dispute persists after two replies, summarize both sides for the user to decide. If new bugs keep appearing in one area, reconsider the design.

Finish when the current diff earns APPROVE or a completed review leaves no actionable blocker or should. Report the number of rounds, model and effort, fixes, declined findings and reasons, diff size before and after review, and test results.
