#!/usr/bin/env python3
"""Install-time OpenCode conversion for pstack skills/agents.

Usage: opencode-transform.py <source-skills> <installed-skills> <source-agents> <installed-agents>

Repo files stay pristine (upstream-owned, overwritten on every sync). This
rewrites the INSTALLED copies: Cursor tool names/params become OpenCode ones
(`subagent` tool with `agent:`, `question` tool), Cursor paths become OpenCode
paths (`.opencode/skills/`, `~/.config/opencode/skills/`, session CLI instead
of `~/.cursor/projects/` transcripts), and Cursor-platform features without an
OpenCode equivalent (`/loop`, `deslop`/`cursor-team-kit`, cloud agents) become
explicit run-native instructions.

Each rule asserts its expected hit count and the script exits 1 on mismatch,
so an upstream rewording fails loudly instead of half-applying. Idempotent:
install.sh re-copies from the repo before running this.

Deliberately NOT converted (see INSTALL.md): `origin`/`gh`/Bugbot forge refs.
Platform-only skills use native overlays. Unconfigured model defaults inherit
the parent instead of forwarding Cursor-specific model slugs.
"""

import os
import sys
import re
from pathlib import Path

REPO_SKILLS = sys.argv[1]
INSTALLED_SKILLS = sys.argv[2]
REPO_AGENTS = sys.argv[3]
INSTALLED_AGENTS = sys.argv[4]
CONFIG_DIR = Path(os.environ.get('PSTACK_OPENCODE_CONFIG_DIR', Path(INSTALLED_SKILLS).parent)).resolve()
OVERLAYS = Path(__file__).resolve().parent.parent / 'opencode'

# Overlay-owned: never rewritten (this file documents the raw Cursor strings
# the rules match on, so rewriting it would corrupt the doc).
SKIP_BASENAMES = {'opencode-port-agent.md'}

# (scope, old, new, expected_hits)
# scope None = every *.md under both dirs; otherwise a path relative to SKILLS,
# or an agents/<name>.md path resolved under the installed agents directory.
RULES = [
    (None, '`subagent_type: "poteto-agent"`', '`agent: "poteto-agent"`', 2),
    (None, '`subagent_type: "comment-sicko"`', '`agent: "comment-sicko"`', 1),
    (None, 'Substituting `generalPurpose`', 'Substituting `general`', 1),
    (None, 'the Task tool', 'the `subagent` tool', 3),
    (None, 'one Task subagent', 'one subagent', 1),
    (None, 'Spawn `Task` with', 'Spawn a `subagent` with', 1),
    (None, 'omit Task `model`', 'omit subagent `model`', 1),
    (None, '`run_in_background: true`', '`background: true`', 1),
    (None, 'Prefer AskQuestion over free text.', 'Prefer the `question` tool over free text.', 2),
    (None, 'or use `AskQuestion`.', 'or use the `question` tool.', 1),
    (None, 'confirm intent with `AskQuestion`', 'confirm intent with the `question` tool', 1),
    (None, 'Use the `AskQuestion` tool (structured multi-choice)', 'Use the `question` tool (structured multi-choice)', 1),
    (None, '`allow_multiple: true`', '`multiple: true`', 1),
    ('poteto-mode/SKILL.md',
     'Before commit → `/deslop` from the `cursor-team-kit` plugin.',
     'Before commit → a manual slop-strip pass over the diff.',
     1),
    ('poteto-mode/SKILL.md',
     'Shipping UI / IDE / CLI → `control-ui` or `control-cli` from `cursor-team-kit`.',
     'Shipping UI / IDE / CLI → the matching `verify-*` skill for the surface (generate one with `/create-verification-skill` if none exists).',
     1),
    ('poteto-mode/SKILL.md',
     'set their own `subagent_type`',
     'set their own `agent`',
     1),
    ('poteto-mode/SKILL.md',
     'Starting any agent, whether a Task subagent or a Project worker',
     'Starting any OpenCode subagent',
     1),
    ('poteto-mode/SKILL.md',
     """**Defaults for every `Task` call.** `run_in_background: true`, agent mode (readonly strips MCP), file pointers not inlined context, and an explicit model per role, Project workers included. `/setup-pstack` writes `~/.cursor/rules/pstack-models.mdc`, whose per-role lines override the defaults below and the role models in the routed skills (`arena`, `swarm`, `interrogate`). A role with no line keeps its default. A line of `inherit-parent` or `auto` runs the role on the parent model, so omit `model` and spawn `generalPurpose`, because `poteto-agent` defaults to Opus 5.5. Each code playbook reads its own line (`feature, refactoring`, `bug-fix`, `perf-issue`, or `hillclimb`), prose and judgment read `judgment and prose`, and trivial mechanical edits read `swarm workers`. If the rule has no `# defaults: 3` line, an older setup wrote it. Keep honoring its lines, and tell the user once per session to rerun `/setup-pstack`.

- Code, prose, and judgment: `claude-opus-5-5-xhigh-fast`.
- Trivial mechanical edits: `claude-opus-5-5-high-fast`.
- Diverse review and design panels: one runner each on `claude-fable-5-2-high`, `claude-opus-5-5-high-fast`, and `gemini-4-neon-xhigh`.

**Fable 5.2 is an exception.** It runs outside a panel only when the user named it for this task or two Opus 5.5 xhigh runs of the same brief failed its check. Say which. Difficulty alone never qualifies.

**Match the model to the job.** Start from the role's line or default, keep its family, and set the level the job needs. The `/setup-pstack` budget sets each role's starting level. Panel seats keep their listed level. Raise any other role one step, up to xhigh, for the hardest or subtlest work, lower it one step for judgment, and two or more steps for routine work. No role runs above xhigh. Opus 5.5 always runs its `-fast` slug. Verification always runs on the `swarm workers` model, `claude-opus-5-5-high-fast` by default. A Gemini seat runs at `gemini-4-neon-xhigh` unless its line names another level. If the Task tool rejects a slug, never pass it again. Fall back to the role's line or default, then the calling skill's fallback, then the closest valid slug of the same family, then omit `model`. Say so.""",
     """**Defaults for every `subagent` call.** Subagents run in the background. Use `background: true` if the host's tool schema exposes that argument. Pass file pointers instead of inlining context. Read the role's line in `~/.cursor/rules/pstack-models.mdc`. Each code playbook uses its own line (`feature, refactoring`, `bug-fix`, `perf-issue`, or `hillclimb`). Prose and judgment use `judgment and prose`. Mechanical edits and verification use `swarm workers`. Routed skills (`arena`, `swarm`, `interrogate`) read their own roles.

**Match the model to the job.** Keep the configured model family and use only available variants within the user's budget. Keep panel seats at their configured level. For `inherit-parent`, `auto`, a missing role, or an unavailable model, omit `model` and keep `agent: "poteto-agent"` for direct playbook delegates. Report when a configured model falls back to the parent's model.""",
     1),
    ('swarm/SKILL.md',
     'Spawn all N workers in one message with `subagent_type: generalPurpose`, `environment: "cloud"`, `run_in_background: true`, and the step 3 model, left unset for `auto` or `inherit-parent`. Use `environment: "local"` only when the worker needs access to something on the user\'s computer.',
     "Spawn all N workers in one message with `agent: general`, `background: true`, and the step 3 model, left unset for `auto` or `inherit-parent`. Workers run on this machine with the user's tools and filesystem.",
     1),
    ('swarm/SKILL.md',
     'When a worker must start from a non-default pushed branch, pass `cloud_base_branch`.',
     'When a worker must start from a non-default pushed branch, its brief names the branch and tells it to check that branch out first.',
     1),
    ('recall/SKILL.md',
     'Transcripts live at `~/.cursor/projects/<slug>/agent-transcripts/<uuid>/<uuid>.jsonl`, where `<slug>` is the workspace path with the leading slash dropped and each "/" turned into "-" (so `/Users/you/proj` becomes `Users-you-proj`). Every line is one chat message.',
     "Sessions are listed per project with `opencode session list --format json` (run from the project directory; newest first) and read with `opencode session export <session-id>` (full transcript as JSON; add `--sanitize` when the content will be logged or quoted). Never search another project's sessions without being asked.",
     1),
    ('recall/SKILL.md',
     'Tell every subagent to order candidates by real modification time (`ls -t`) and never by UUID name',
     'Tell every subagent to order candidates by recency (`session list` is newest-first) and never by session-ID name',
     1),
    ('recall/SKILL.md',
     'each citing the chat UUID',
     'each citing the session ID',
     1),
    ('show-me-your-work/SKILL.md',
     "Read this run's transcript under the active workspace's `agent-transcripts/` directory (the system prompt names the path). Don't glob across `~/.cursor/projects/*/`. That reads unrelated private chats.",
     "Read this run's transcript with `opencode session export <this session's ID>` (find it via `opencode session list --format json` from the project directory). Don't trawl other projects' sessions. That reads unrelated private chats.",
     1),
    ('automate-me/SKILL.md',
     '~/.cursor/skills/',
     '~/.config/opencode/skills/',
     2),
    ('automate-me/SKILL.md',
     '.cursor/skills/',
     '.opencode/skills/',
     4),
    ('automate-me/SKILL.md',
     "This skill orchestrates three others: an inline mining pass (see step 1), Cursor's built-in `create-skill` (authoring), and the **unslop** skill (prose discipline). It sequences them. It doesn't replace them.",
     "This skill orchestrates three others: an inline mining pass (see step 1), direct SKILL.md authoring (see step 4), and the **unslop** skill (prose discipline). It sequences them. It doesn't replace them.",
     1),
    ('automate-me/SKILL.md',
     "Locate the active workspace's transcripts before fanning out. The system prompt names the workspace's `agent-transcripts/` directory. Use only that path. Don't glob across `~/.cursor/projects/*/`. That crosses workspace boundaries and reads private chats from unrelated projects.",
     "Locate the active workspace's sessions before fanning out: `opencode session list --format json` from the project directory, newest first. Use only that project's sessions. Don't search other projects' sessions. That crosses workspace boundaries and reads private chats from unrelated projects.",
     1),
    ('automate-me/SKILL.md',
     "Use Cursor's built-in `create-skill` skill to author the skill.",
     'Author the SKILL.md directly in the Agent Skills shape (`name` matching its directory, one-scalar `description`).',
     1),
    ('automate-me/SKILL.md',
     "follow `create-skill`'s YAML rules.",
     'follow plain YAML rules.',
     1),
    ('automate-me/SKILL.md',
     "Apply the **unslop** skill and `create-skill`'s writing guidelines to every line.",
     'Apply the **unslop** skill to every line.',
     1),
    ('automate-me/SKILL.md',
     "A `create-skill`-style test/iterate benchmark loop isn't useful here.",
     "A test/iterate benchmark loop isn't useful here.",
     1),
    ('automate-me/SKILL.md',
     '`create-skill` alone, no mining required.',
     'Direct SKILL.md authoring alone, no mining required.',
     1),
    ('automate-me/SKILL.md',
     'Drafts or revises a personal -mode skill via create-skill + unslop',
     'Drafts or revises a personal -mode skill by direct authoring + unslop',
     1),
    ('setup-pstack/SKILL.md',
     'model slugs you can pass to a `Task` subagent in this session',
     'models you can pass to a `subagent` call in this session (`opencode models` lists them as `providerID/modelID`)',
     1),
    ('setup-pstack/SKILL.md',
     "If Cursor also exposes a models API or CLI that lists the user's entitled models, prefer it for completeness.",
     "If the host also exposes a models API or CLI that lists the user's entitled models (`opencode models` on OpenCode), prefer it for completeness.",
     1),
    ('poteto-help/SKILL.md',
     "Whether `/poteto-mode` stays on depends on how the user starts it:\n\n- Enter on `/poteto-mode` attaches the skill to one message. It fades as the chat moves on.\n- Option+Enter on Mac or Alt+Enter on Windows, or Use as Mode from the skill entry, makes it a Custom Mode. It stays in context every turn until the user exits the mode, and it stays out of casual turns.\n- Cursor's docs list Custom Modes in the Agents Window and the CLI. Elsewhere, start each new task with `/poteto-mode`.",
     'Start each new task with `/poteto-mode`. It runs as one message and fades as the chat moves on, so re-invoke it when the task changes. (On Cursor, Option+Enter pins it as a persistent Custom Mode. OpenCode has no equivalent.)',
     1),
    ('poteto-help/SKILL.md',
     "Link [Cursor's skills docs](https://cursor.com/docs/skills)",
     "Link [OpenCode's skills docs](https://opencode.ai/docs/skills)",
     1),
    (None, 'as cloud agents', 'as background subagents', 1),
    ('poteto-help/SKILL.md',
     '- `/deslop`, `control-cli`, and `control-ui` ship in the `cursor-team-kit` plugin.',
     '- No `deslop` or `control-*` plugin ships on OpenCode: strip slop by hand and drive each surface with a project `verify-*` skill.',
     1),
    ('poteto-help/SKILL.md',
     '- `/loop` and `/create-skill` are Cursor built-ins.',
     '- No `/loop` on OpenCode: keep watches inside the run. No built-in skill authoring: write SKILL.md files directly.',
     1),
    ('poteto-help/SKILL.md',
     "can start Cursor's own skill for the same job instead",
     'can start another similarly-named skill instead',
     1),
    ('poteto-help/SKILL.md',
     "Cursor's Plan Mode works alongside it.",
     "OpenCode's plan agent (Tab to switch) works alongside it.",
     1),
    ('poteto-help/SKILL.md',
     'It was started with Enter. Start it as a Custom Mode, or start each task with `/poteto-mode`.',
     'Start each task with `/poteto-mode`.',
     1),
    ('poteto-help/SKILL.md',
     'Give each agent its own worktree, or run them as cloud agents, which each get their own machine.',
     'Give each agent its own worktree.',
     1),
    ('poteto-help/SKILL.md',
     'do the work under it, and mention once that a Custom Mode keeps it on.',
     'do the work under it, and mention once that starting each task with `/poteto-mode` keeps it on.',
     1),
    ('poteto-help/SKILL.md',
     '`/loop` needs a check that can pass or fail, not a duration.',
     'An overnight run needs a check that can pass or fail, not a duration.',
     1),
    ('poteto-help/SKILL.md',
     'Other tools can read the skills, because they use the Agent Skills format. But most workflow skills, including `/poteto-mode`, `/how`, and `/teach`, spawn Cursor subagents, some with per-role models, and Custom Modes and `/loop` are Cursor features, so those parts may not work there.',
     'Other tools can read the skills, because they use the Agent Skills format. This OpenCode install rewrites the Cursor-only parts (subagent tool names, session lookup, `/loop`, cloud agents). Custom Modes have no equivalent: start each task with `/poteto-mode`.',
     1),
    ('poteto-help/references/recipes.md',
     '/loop until done',
     'run until done',
     1),
    ('poteto-help/references/prompting.md',
     'give `/loop` that predicate',
     'give the run that predicate',
     1),
    ('poteto-mode/playbooks/opening-a-pr.md',
     'Run `/deslop` from `cursor-team-kit` over the diff before commit.',
     'Run a manual slop-strip pass over the diff before commit.',
     1),
    ('poteto-mode/playbooks/shipping.md',
     'One verifier per PR, each a Cursor cloud agent, runs the change the way a user would with the matching control skill (such as `control-ui` or `control-cli` from `cursor-team-kit`), parent against head',
     'One verifier per PR, each a background subagent, runs the change the way a user would with the matching `verify-*` skill, parent against head',
     1),
    ('poteto-mode/playbooks/autopilot-full.md',
     'the slop-strip (the `deslop` skill from the `cursor-team-kit` plugin (`/deslop`))',
     'a manual slop-strip pass over the diff',
     1),
    ('poteto-mode/playbooks/autopilot-full.md',
     'Each owner is a Cursor cloud agent that builds',
     'Arm the hourly audit in step 6 before dispatch. Assign each owner a separate Git worktree and branch. Start each owner with the `subagent` tool and `agent: "poteto-agent"`. Give it the absolute worktree path and tell it to run project commands there. The owner builds',
     1),
    ('poteto-mode/playbooks/autopilot-full.md',
     "Assume the VM dies. Soon after starting, push and start a decision trail in the root agent's store (path in the system prompt) per the **show-me-your-work** skill, then push each finished unit before you start the next.",
     "Keep recovery state outside the owner sessions. Create an untracked `<target-repository>/.opencode/pstack/runs/<run-id>/` directory before scheduling. Record the approved queue and run state, then record each owner's `sessionID`, branch, and worktree at dispatch. Give each owner an absolute path for its own decision trail per the **show-me-your-work** skill. Owners start that trail and push soon after starting, then push each finished unit before starting the next.",
     1),
    ('poteto-mode/playbooks/autopilot-full.md',
     'through its control skill (such as `control-ui` or `control-cli` from `cursor-team-kit`) or a named driver',
     'through its matching `verify-*` skill, or a named driver',
     1),
    ('poteto-mode/playbooks/autopilot-full.md',
     'On the operator\'s go, arm `/loop 1h` to audit until no delegated work is left, because long runs drift and agents stall silently. Each tick re-reads this playbook from trunk',
     """On the operator's go, find `automation.create` and `automation.delete` in OpenCode Code Mode. Arm one hourly audit tick with `trigger: {type: "every", every: "1 hour"}`. Use a prompt action addressed to this root session with `to: {session: <root session ID>}`. Include the absolute run-directory path and this installed playbook's absolute path in the prompt. For Autopilot-stack, also include that playbook's path so every tick honors its no-merge rule. Record the automation ID and confirm the first due time before dispatch. If the host cannot create and remove a recurring session prompt, report that unattended Autopilot is blocked before starting owners.

   Each tick reads the run record and exits unless the run is active. It then re-reads the installed playbook""",
     1),
    ('poteto-mode/playbooks/autopilot-full.md',
     'Replace a stuck agent at once, without waiting for its stop to land.',
     "Stand down a stuck agent promptly. Before assigning its branch or worktree to a replacement, confirm the old owner can no longer write there. If you can't confirm that, report the blocker.",
     1),
    ('poteto-mode/playbooks/autopilot-full.md',
     """**Stand down at once on the operator's stop.** A hold reaches every owner as a zero-writes order. Each reports where it stands and keeps its brief until the operator releases it.""",
     """**Stand down at once on the operator's stop.** Mark the run on hold and send every owner a zero-writes order. Each owner reports where it stands and keeps its brief until released. On normal completion, mark the run complete once no delegated work remains. On hold or completion, remove the recorded automation with `automation.delete` and confirm removal.""",
     1),
    ('poteto-mode/playbooks/bug-fix.md',
     "Drive a long or stubborn hunt with Cursor's `/loop` command.",
     'Drive a long or stubborn hunt inside this run.',
     1),
    ('poteto-mode/playbooks/authoring-a-skill.md',
     "1. Use the **create-skill** skill (Cursor's built-in for authoring SKILL.md files).",
     '1. Author the SKILL.md directly in the Agent Skills shape (`name` matching its directory, one-scalar `description`).',
     1),
    ('poteto-mode/playbooks/autonomous-run.md',
     "Pick the wake mechanism using Cursor's `/loop` command (a built-in, not a pstack skill).",
     'Pick the wake mechanism: a background watcher subagent.',
     1),
    ('poteto-mode/playbooks/visual-parity.md',
     '`/loop` per component until the diff is zero.',
     'Repeat per component until the diff is zero.',
     1),
    ('poteto-mode/playbooks/session-pickup.md',
     "A local transcript under the active workspace's `agent-transcripts/` directory (the system prompt names the path. Do not glob across `~/.cursor/projects/*/`, that crosses workspace boundaries and reads private chats from unrelated projects), a cloud-agent URL, or a pushed branch.",
     "An exported session (`opencode session list --format json` from the project directory, then `opencode session export <id>`; never another project's sessions), or a pushed branch.",
     1),
    ('poteto-mode/playbooks/eval.md',
     "Read each candidate's local transcript under the active workspace's `agent-transcripts/` directory (the system prompt names this path). Do not glob across `~/.cursor/projects/*/`. That crosses workspace boundaries and reads private chats from unrelated projects.",
     "Read each candidate's session via `opencode session export <id>` (list with `opencode session list --format json`). Never read another project's sessions. That crosses workspace boundaries and reads private chats from unrelated projects.",
     1),
    ('poteto-mode/playbooks/worktree-cleanup.md',
     'since a hand-typed `myrepo-worktrees/x` misses one that lives at `.cursor/worktrees/myrepo/x` (principle-encode-lessons-in-structure)',
     'since a hand-typed `myrepo-worktrees/x` misses one that lives under a different root (principle-encode-lessons-in-structure)',
     1),
    ('poteto-mode/playbooks/worktree-cleanup.md',
     'The transcript scan is slow, so background it.',
     'The session scan is slow, so run it in a background subagent.',
     1),
    ('poteto-mode/playbooks/worktree-cleanup.md',
     'Get that set from the user or sidebar',
     'Get that set from the user or the sessions list',
     1),
    ('poteto-mode/playbooks/worktree-cleanup.md',
     'fan subagents out to read the transcripts and report whether the chat is pinned or ongoing',
     'fan subagents out to export and read the sessions and report whether the chat is pinned or ongoing',
     1),
    ('poteto-mode/playbooks/worktree-cleanup.md',
     '`~/Library/Application Support/Cursor` (`state.vscdb.backup`, and `snapshots/roots/<root>` where a `<root>` named for a folder you opened as a workspace balloons)',
     "OpenCode's cache directory (resolve with `opencode debug paths cache`; never delete its session database, data directory, or service configuration)",
     1),
    ('create-verification-skill/SKILL.md',
     '.cursor/skills/verify-',
     '.opencode/skills/verify-',
     3),
    ('maintain-verification-skill/SKILL.md',
     '.cursor/skills/verify-',
     '.opencode/skills/verify-',
     1),
    ('poteto-mode/scripts/check-plan.mjs',
     '"/loop 1h"',
     '"hourly audit tick"',
     1),
    (None, 'spawn `generalPurpose`', 'spawn `general`', 2),
    (None, 'as `generalPurpose`', 'as `general`', 1),
    (None, '`subagent_type: generalPurpose`', '`agent: general`', 1),
    ('how/SKILL.md',
     'and `readonly: true`',
     'and read-only permissions (deny file edits)',
     1),
    ('recall/SKILL.md',
     'readonly strips MCP access',
     'restricted permissions strip MCP access',
     1),
    ('reflect/SKILL.md',
     'Read the whole transcript.',
     'Export this session with `opencode session list --format json` (from the project directory, newest first) and `opencode session export <session-id>`, then read the whole transcript.',
     1),
    ('agents/poteto-agent.md',
     'every Task spawn',
     'every subagent spawn',
     1),
    ('agents/poteto-agent.md',
     'model: claude-opus-5-5-xhigh-fast\n',
     '',
     1),
    ('agents/poteto-agent.md',
     'search `~/.cursor/plugins/` for a file whose path ends in `skills/poteto-mode/SKILL.md`. If more than one file matches, use the copy whose `.cursor-plugin/plugin.json` has the highest `version`.',
     'read `~/.config/opencode/skills/poteto-mode/SKILL.md`.',
     1),
]


def md_files():
    # Only this repo's own skills/agents: the global dirs may hold the user's
    # unrelated skills (and agents/research/), which must never be rewritten.
    for repo_base, inst_base in ((REPO_SKILLS, INSTALLED_SKILLS),
                                 (REPO_AGENTS, INSTALLED_AGENTS)):
        for root, _, files in os.walk(inst_base):
            for f in files:
                if f.endswith('.md') and f not in SKIP_BASENAMES:
                    p = os.path.join(root, f)
                    rel = os.path.relpath(p, inst_base)
                    if os.path.exists(os.path.join(repo_base, rel)):
                        yield p


def main():
    failures = []
    # Scoped (file-specific) rules first: several contain generic patterns
    # (e.g. a full spawn line holding `subagent_type:`), and must match
    # before the generic rewrite removes their anchors.
    ordered = [r for r in RULES if r[0] is not None] + [r for r in RULES if r[0] is None]
    for scope, old, new, expected in ordered:
        if scope is None:
            targets = list(md_files())
        else:
            if scope.startswith('agents/'):
                p = os.path.join(INSTALLED_AGENTS, os.path.basename(scope))
            else:
                p = os.path.join(INSTALLED_SKILLS, scope)
            targets = [p] if os.path.isfile(p) else []
            if not targets:
                failures.append(f'{scope}: file missing')
                continue
        hits = 0
        for p in targets:
            txt = open(p).read()
            n = txt.count(old)
            if n:
                hits += n
                open(p, 'w').write(txt.replace(old, new))
        status = 'OK ' if hits == expected else 'FAIL'
        print(f'{status} [{hits}/{expected}] {old[:70]}')
        if hits != expected:
            failures.append(f'{old[:70]}: hit {hits}, expected {expected}')

    # ---- worktree-audit.sh: transcript dir -> session-CLI scan ----
    sh = os.path.join(INSTALLED_SKILLS, 'poteto-mode/scripts/worktree-audit.sh')
    txt = open(sh).read()
    old_a = ("# Transcripts dir: ~/.cursor/projects/<slugified-repo-path>/agent-transcripts.\n"
             "slug=$(printf '%s' \"$main_wt\" | sed 's#^/##; s#/#-#g')\n"
             "transcripts=\"$HOME/.cursor/projects/$slug/agent-transcripts\"\n"
             "now=$(date +%s)\n")
    new_a = ("# Recent chats: on OpenCode, sessions are listed per project (newest first)\n"
             "# and read with `opencode session export`. Export each (capped) once to temp\n"
             "# files, then grep per worktree below.\n"
             "now=$(date +%s)\n"
             "sessions_dir=$(mktemp -d)\n"
             "if command -v opencode >/dev/null 2>&1 && command -v jq >/dev/null 2>&1; then\n"
             "\t(cd \"$main_wt\" 2>/dev/null && opencode session list --format json 2>/dev/null \\\n"
             "\t\t| jq -r '.[:40] | .[] | \"\\(.updated) \\(.id)\"') > \"$sessions_dir/index\" 2>/dev/null || true\n"
             "\twhile read -r updated id; do\n"
             "\t\t[ -n \"${id:-}\" ] && opencode session export \"$id\" > \"$sessions_dir/$id.json\" 2>/dev/null || true\n"
             "\tdone < \"$sessions_dir/index\"\n"
             "fi\n")
    old_b = ("\t# Most recent chat whose transcript operated in this worktree. Match path\n"
             "\t# followed by \"/\" or a quote so glint-482 does not match glint-482-r37.\n"
             "\tlast=\"-\"; last_ts=0\n"
             "\tif [ -d \"$transcripts\" ]; then\n"
             "\t\tf=$(rg -l -e \"${wt}/\" -e \"${wt}\\\"\" \"$transcripts\" 2>/dev/null \\\n"
             "\t\t\t| xargs stat -f '%m %N' 2>/dev/null | sort -rn | head -1)\n"
             "\t\tif [ -n \"$f\" ]; then last_ts=$(echo \"$f\" | awk '{print $1}')\n"
             "\t\t\tlast=$(date -r \"$last_ts\" '+%Y-%m-%d' 2>/dev/null); fi\n"
             "\tfi\n")
    new_b = ("\t# Most recent session that operated in this worktree: first hit scanning\n"
             "\t# newest-first. Match path followed by \"/\" or a quote so glint-482 does\n"
             "\t# not match glint-482-r37.\n"
             "\tlast=\"-\"; last_ts=0\n"
             "\tif [ -f \"$sessions_dir/index\" ]; then\n"
             "\t\twhile read -r updated id; do\n"
             "\t\t\tf=\"$sessions_dir/$id.json\"\n"
             "\t\t\tif [ -f \"$f\" ] && grep -q -F -e \"${wt}/\" -e \"${wt}\\\"\" \"$f\" 2>/dev/null; then\n"
             "\t\t\t\tlast_ts=$((updated / 1000))\n"
             "\t\t\t\tlast=$(date -r \"$last_ts\" '+%Y-%m-%d' 2>/dev/null || echo \"?\")\n"
             "\t\t\t\tbreak\n"
             "\t\t\tfi\n"
             "\t\tdone < \"$sessions_dir/index\"\n"
             "\tfi\n")
    old_c = 'rm -f "$prs"\n'
    new_c = 'rm -f "$prs"\nrm -rf "$sessions_dir"\n'
    for label, o, n in (('audit.sh block A', old_a, new_a),
                        ('audit.sh block B', old_b, new_b),
                        ('audit.sh cleanup', old_c, new_c)):
        c = txt.count(o)
        print(f'{"OK " if c == 1 else "FAIL"} [{c}/1] {label}')
        if c != 1:
            failures.append(f'{label}: hit {c}, expected 1')
        else:
            txt = txt.replace(o, n)
    open(sh, 'w').write(txt)

    if failures:
        print(f'\n{len(failures)} rule(s) mismatched:')
        for f in failures:
            print(f'  - {f}')
        sys.exit(1)

    # Path conversion is deliberately tree-wide, not an enumerated list of
    # authoring skills: new upstream skills must not write into Cursor either.
    for p in md_files():
        txt = Path(p).read_text()
        # Rewrite literal /tmp/ in upstream skill text before injecting CONFIG_DIR,
        # so an isolated config path under /tmp is not clobbered.
        txt = txt.replace('/tmp/', '$TMPDIR/')
        txt = txt.replace('~/.cursor/rules/pstack-models.mdc', str(CONFIG_DIR / 'instructions/pstack-models.md'))
        txt = txt.replace('pstack-models.mdc', 'pstack-models.md')
        txt = txt.replace('~/.cursor/skills/', str(CONFIG_DIR / 'skills') + '/')
        txt = txt.replace('~/.config/opencode/skills/', str(CONFIG_DIR / 'skills') + '/')
        txt = txt.replace('.cursor/skills/', '.opencode/skills/')
        txt = txt.replace('../../docs/', '../../pstack/docs/')
        txt = txt.replace('../../README.md', '../../pstack/README.md')
        txt = txt.replace('https://opencode.ai/docs/', 'https://opencode.ai/v2/docs/')
        txt = txt.replace('`Task`', '`subagent`')
        txt = txt.replace('omit Task `model`', 'omit subagent `model`')
        txt = txt.replace('`subagent_type: generalPurpose`', '`agent: general`')
        # Replace the longer -fast slug first so it does not become inherit-parent-fast.
        txt = txt.replace('claude-opus-5-5-xhigh-fast', 'inherit-parent')
        txt = txt.replace('claude-opus-5-5-xhigh', 'inherit-parent')
        txt = txt.replace('grok-4.7-xhigh-fast', 'inherit-parent')
        txt = txt.replace(
            'If the `subagent` tool rejects a slug, use the default and say so. If it rejects the default, use the closest valid slug of the same family from its error message.',
            'If a configured model is unavailable, omit `model` and report the fallback; do not guess another model ID.',
        )
        # Retain support files relative to the loaded skill, but never write
        # generated project files into the global skill installation.
        if Path(p).name == 'SKILL.md':
            overlay = OVERLAYS / 'skills' / Path(p).parent.name / 'SKILL.md'
            if overlay.is_file():
                txt = overlay.read_text().replace('{{CONFIG_DIR}}', str(CONFIG_DIR))
            end = re.match(r'\A---\n.*?\n---\n', txt, re.S)
            if not end:
                raise ValueError(f'{p}: missing skill frontmatter')
            guidance = (
                '\n## OpenCode paths and output scope\n\n'
                'Resolve bundled `scripts/`, `references/`, `assets/`, and sibling-skill links '
                'from this skill\'s base directory supplied by the `skill` tool, not from the shell working directory. '
                'Run project commands in the user\'s target repository or assigned worktree. '
                'Use the host-provided scratch directory (or `mktemp` with `TMPDIR`) for temporary '
                'exports and evidence; resolve `$TMPDIR` before writing and use a unique run directory.\n\n'
                'Create new project skills at `<target-repository>/.opencode/skills/<skill-id>/SKILL.md`, '
                'with supporting files beside that entry. Create personal/global skills only when requested, at '
                f'`{CONFIG_DIR}/skills/<skill-id>/SKILL.md`. '
                'Use unique lowercase kebab-case directory IDs and `name`/`description` YAML frontmatter. '
                'Preserve an existing OpenCode skill\'s location when updating it. Do not create `.cursor/` files. '
                'When editing the pstack source repository itself, shared pack skills belong in its '
                '`skills/<skill-id>/` source tree; do not edit installed/generated copies instead.\n\n'
                f'Read pstack model choices from `{CONFIG_DIR}/instructions/pstack-models.md`. '
                'That is user configuration, not a project output. Do not change it unless the user asks to configure models. '
                'Use only confirmed OpenCode `providerID/modelID` identifiers and available `#variant` values '
                'when the host permits model overrides. For `auto`, `inherit-parent`, a missing role, or an '
                'unavailable configured model, omit the subagent `model` argument and report any fallback. '
                'Do not guess model IDs from family names or rejection messages.\n'
            )
            txt = txt[:end.end()] + guidance + txt[end.end():]
        elif Path(p).parent == Path(INSTALLED_AGENTS):
            txt = re.sub(r'^name:.*$', f'name: {Path(p).stem}', txt, count=1, flags=re.M)
            txt = re.sub(r'^is_background:.*\n', '', txt, flags=re.M)
            txt = re.sub(r'^mode:.*\n', '', txt, flags=re.M)
            txt = txt.replace('---\n', '---\nmode: subagent\n', 1)
        Path(p).write_text(txt)
    print(f'\nall {len(RULES)} md rules + audit.sh blocks applied')


if __name__ == '__main__':
    main()
