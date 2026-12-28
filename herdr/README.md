# Herdr Configuration

My [Herdr](https://herdr.dev) terminal multiplexer configuration for agentic development workflows.

## Files

| File | Purpose |
|------|---------|
| `config.toml` | Keybindings, UI settings, theme (vesper) — the personal defaults |
| `spreader.yaml` | Workspace definitions for herdr-spreader — the personal repo list |
| `scripts/resolve-repos.sh` | Work out which repo list is in effect, and print it |
| `scripts/gen-spreader.sh` | Generate a repo list by scanning a directory |
| `scripts/scaffold-workspace.sh` | Apply the standard tab layout to a live workspace |
| `scripts/setup-tabs.sh` | Tab creation helper script |
| `scripts/jira-show.sh` | Render a Jira ticket as markdown — backs the `prefix+j` popup |
| `scripts/ticket-pane.sh` | Open a ticket in a pane of its own, on a worktree — backs `prefix+shift+t` |
| `hooks/claude-agent-state.sh` | Claude Code integration hook |
| `hooks/codex-agent-state.sh` | Codex integration hook |

## Machine-local overrides

Everything in this directory is the *personal* config and gets committed. A
machine that needs a different setup — a work laptop whose repo list has no
business in a public GitHub repo — drops an override into `~/.config/herdr`:

| Local file | Replaces |
|------------|----------|
| `~/.config/herdr/repos.local.yaml` | `spreader.yaml` (the repo list) |
| `~/.config/herdr/config.local.toml` | `config.toml` (keys, theme, UI) |
| `~/.config/herdr/theme.local` | Just the theme name: `make setup-config` regenerates `config.local.toml` from `config.toml` with it |

**Overrides replace, they never merge.** When `repos.local.yaml` exists the
committed list is ignored outright, so a work machine shows work repos and
nothing else. `make setup-config` picks whichever applies and points
`~/.config/herdr/{config.toml,spreader.yaml}` at it; `make status` says which one
won.

Build a local list by scanning your code directory:

```bash
make repos-local                      # scans ~/Code, writes repos.local.yaml, relinks
make repos-local CODE_DIR=~/work      # scan somewhere else
make repos                            # show the active list, ✓/✗ per directory
```

Or drive the generator directly for finer control:

```bash
herdr-gen-spreader --scan ~/Code --exclude talks,notes \
  -o ~/.config/herdr/repos.local.yaml --force

herdr-gen-spreader --scan ~/work ~/side/one-off   # stdout, extra paths appended
```

It is a plain generated file — edit it by hand afterwards if a workspace needs a
non-standard layout. Regenerating overwrites those edits.

For a one-off list that isn't either of the above, point `$HERDR_REPOS` at any
file; it beats both. A `$HERDR_REPOS` that doesn't exist is an error rather than
a silent fallback, so a typo can't quietly hand you the wrong repos.

`make unlink` leaves both local files alone — they're yours, and nothing in the
repo can reconstruct their contents.

## Upgrading herdr

`herdr update` downloads and installs the latest binary — safe on its own,
nothing restarts. The server (and every pane on it) is the part that needs
care:

1. Wait for a quiet moment — check `herdr agent list` for anything mid-task.
2. `herdr update` to fetch the new binary.
3. Restart the server. Try `herdr update --handoff` first (live handoff —
   panes survive if it works). The reliable fallback: `herdr server stop`,
   then launch `herdr` again. The layout restores from the saved session,
   and with the Claude integration ≥ v6 each Claude pane is relaunched
   with `--resume <session-id>`, so conversations come back intact
   (`[session] resume_agents_on_restore` must be enabled). The pane you
   run the restart from dies with the server — reattach from a fresh
   terminal.
4. Refresh the integration hooks (they version with herdr):
   `herdr integration install claude`, `herdr integration install codex` and
   `herdr integration install omp`.
5. `herdr --version` to confirm, and commit the rewritten hook files if
   this machine hosts the repo checkout — herdr writes them through the
   symlinks.

## Notifications

Blocked/done agent alerts go to a phone via [ntfy](https://ntfy.sh), routed by
the [notify-router](https://github.com/pradyb/herdr-notify-router) plugin
(herdr ≥ 0.9.1):

```bash
herdr plugin install pradyb/herdr-notify-router --yes
```

The config is machine-local (`~/.config/herdr/plugins/config/pradyb.notify-router/notify.toml`,
chmod 600 — it names the ntfy topic, which is the only secret). Current policy:
`blocked` → push after 30s (cancelled if the agent unblocks itself, skipped for
the focused pane), `done` → push, 5-minute dedupe per pane+status. On a new
machine: install the plugin, write a `notify.toml` with an `[sinks.phone]`
ntfy sink and the two rules, subscribe to the topic in the ntfy app, then
`herdr plugin action invoke test --plugin pradyb.notify-router`.

## Installation

### Prerequisites

1. Install [Herdr](https://herdr.dev)
2. Optionally install herdr-spreader: `cargo install herdr-spreader`
3. `jq` and `lazygit` are required by the standard layout
4. `glow` is required by the `prefix+j` Jira viewer, plus a token in the Keychain

The simplest route is `make setup-config` from the repo root, which creates every
symlink below. To do it by hand:

```bash
# Create config directory if it doesn't exist
mkdir -p ~/.config/herdr

# Symlink the main config
ln -sf ~/Code/agentic-development/herdr/config.toml ~/.config/herdr/config.toml

# Symlink spreader config (if using herdr-spreader)
ln -sf ~/Code/agentic-development/herdr/spreader.yaml ~/.config/herdr/spreader.yaml

# Symlink automation scripts
ln -sf ~/Code/agentic-development/herdr/scripts/setup-tabs.sh ~/.config/herdr/setup-tabs.sh

# Put the scripts on PATH
mkdir -p ~/.local/bin
ln -sf ~/Code/agentic-development/herdr/scripts/scaffold-workspace.sh ~/.local/bin/herdr-scaffold-workspace
ln -sf ~/Code/agentic-development/herdr/scripts/gen-spreader.sh ~/.local/bin/herdr-gen-spreader
ln -sf ~/Code/agentic-development/herdr/scripts/jira-show.sh ~/.local/bin/jira-show
ln -sf ~/Code/agentic-development/herdr/scripts/ticket-pane.sh ~/.local/bin/herdr-ticket
```

Symlink `config.local.toml` / `repos.local.yaml` instead of the repo copies where
they exist — see [Machine-local overrides](#machine-local-overrides).

### Agent Integration Hooks

The hooks in `hooks/` are typically installed by Herdr itself when you enable integrations. They're included here for reference. If you need to manually install:

```bash
# Claude Code hook
mkdir -p ~/.claude/hooks
ln -sf ~/Code/agentic-development/herdr/hooks/claude-agent-state.sh ~/.claude/hooks/herdr-agent-state.sh

# Codex hook
mkdir -p ~/.codex
ln -sf ~/Code/agentic-development/herdr/hooks/codex-agent-state.sh ~/.codex/herdr-agent-state.sh
```

### omp

[omp](https://omp.sh) (oh-my-pi) has the right-hand pane. It is there so the model
can change without changing the tool: it uses the OpenAI Codex login today, and can
use other providers or local Ollama models.

Install omp and log in on each machine, since logins are never committed. Then:

```bash
make setup-omp
```

That installs herdr's omp extension and adds `anthropic` to omp's
`disabledProviders`, so omp never uses Claude models. It keeps any other providers
already disabled there.

A machine with its own `repos.local.yaml` needs `codex` changed to `omp` in that
file by hand.

## Configuration Overview

### Keybindings (`config.toml`)

- **Prefix**: `Ctrl+a` (like tmux/screen)
- **`prefix+f`**: Goto (jump between workspaces)
- **`prefix+g`**: Open lazygit in a popup (80% width/height)
- **`prefix+t`**: Create a new workspace with the standard tabs (prompts for label and path)
- **`prefix+o`**: Capture a thought into today's Obsidian daily note
- **`prefix+j`**: Read a Jira ticket in a popup — see [Jira ticket viewer](#jira-ticket-viewer)
- **`prefix+shift+t`**: Open a ticket in a pane of its own — see [A pane per ticket](#a-pane-per-ticket)

### Jira ticket viewer

`prefix+j` prompts for a key and renders the ticket through `glow`: status, assignee,
priority, epic, labels, links, subtasks, the description and the comments. `q` closes it.
A bare number is expanded against the default project, so `7656` means `COS-7656`.

`scripts/jira-show.sh` calls the Jira REST API directly rather than going through an
agent. That is deliberate: a headless `claude -p` lookup against the Atlassian MCP
measured **20–30 seconds** — acceptable for a slash command, useless for a keypress.
Talking to the API is roughly a third of a second.

**Setup.** The token lives in the macOS Keychain, so nothing sensitive is in this repo
or in a dotfile. Create one at
[id.atlassian.com](https://id.atlassian.com/manage-profile/security/api-tokens), then:

```bash
security add-generic-password -s jira-api-token \
  -a stephen.mccullough@white.space -w 'PASTE_TOKEN' -U
```

Run that in a normal shell rather than pasting the token into an agent session. If the
token is missing, `jira-show` prints these instructions instead of failing silently.

**Overrides**, all environment variables with sensible defaults: `JIRA_SITE`,
`JIRA_EMAIL`, `JIRA_DEFAULT_PROJECT`, `JIRA_KEYCHAIN_SERVICE`.

Requires `glow` (already a dependency of the standard layout via `bat`/`glow`), `curl`
and `python3`. The description is Atlassian Document Format, converted to markdown by an
embedded renderer covering headings, marks, links, nested lists, fenced code, blockquotes,
rules, panels and tables.

### A pane per ticket

`prefix+shift+t` asks for a ticket, offers a branch name for editing, and opens
that ticket in a tab of its own, labelled with the key — in the repo's own
workspace, not a new one.

The pane stands in `<repo>/.claude/worktrees/<ticket>`, the same place Claude
Code puts its own worktrees. That is the whole point of the thing. `collie` can
open a pane per *review* in a shared checkout because a review only reads; two
tickets in one checkout would fight over `HEAD` the moment either branched.
The tab sits in the repo's workspace and stands in the worktree, so the ticket
stays where you expect it while the work does not collide.

```bash
herdr-ticket 123                        # repo taken from the pane you are in
herdr-ticket ABC-123 --repo frontend --ticket
herdr-ticket ABC-123 --print-branch     # what it would call the branch
herdr-ticket --list                     # what is open
herdr-ticket --close ABC-123 --delete-branch
```

`--ticket` splits the ticket body in below the agent, through the same renderer
`prefix+j` uses. `--no-agent` leaves a plain shell.

**The branch.** An existing branch carrying the key is reused; two of them is a
question it refuses to answer for you. Otherwise the name is derived from the
ticket — `fix/` for a Bug and `feat/` otherwise, then the key and a slug of the
title with the `[Area] |` prefix dropped. It gets the shape right and the words
roughly, which is why the keypress offers it for editing rather than imposing it.

**Which workspace.** A repo is usually open in more than one — a stray pane
`cd`'d into another checkout is enough — so the anchor is the workspace holding
the *most* of that repo's panes, and the ticket's tab goes there.

**Cleaning up.** `--close` refuses to bin a worktree with uncommitted changes or
a branch that has never been pushed; it closes the panes, removes the worktree,
and with `--delete-branch` drops the branch if it merged. The worktrees are
excluded through `.git/info/exclude` rather than `.gitignore`, so they stay out
of `git status` without committing a rule to a repo that did not ask for one.

### Theme

Using **vesper** with `auto_switch = false`.

### Workspaces (`spreader.yaml`)

Defines one workspace per project, each with the same four tabs:

| Tab | Contents |
|-----|----------|
| `agentic` | Claude Code (left pane) + omp (right pane) |
| `git` | lazygit |
| `obsidian` | Plain shell |
| `system` | Plain shell |

Roots live under `~/Code`.

## Usage

### Using herdr-spreader

Builds every workspace in `spreader.yaml` from scratch:

```bash
herdr-spreader apply --file ~/.config/herdr/spreader.yaml

# Preview without touching anything
herdr-spreader apply --file ~/.config/herdr/spreader.yaml --dry-run
```

### Scaffolding a live workspace

`spreader.yaml` covers workspaces created at setup time. For a workspace that
already exists, or a one-off project not in the YAML, use the scaffold script.
It must be run from inside a herdr pane (`HERDR_ENV=1`):

```bash
# Create a workspace for a directory and lay it out in one step
herdr-scaffold-workspace --cwd ~/Code/some-project

# Apply the layout to a workspace that already exists
herdr-scaffold-workspace --workspace w7

# Apply it to every workspace except the one you're running from
herdr-scaffold-workspace --all
```

The script is idempotent: existing tabs are left alone and agents are only
started in panes that don't already host one, so re-running is safe.

Agents are named `cc-<slug>` (Claude) and `om-<slug>` (omp), where `<slug>` is
the workspace label reduced to `[a-z][a-z0-9_-]{0,31}`. On first launch in a new
directory, an agent may ask whether you trust its contents; the script reports the
agent as not ready and moves on, leaving the prompt for you to answer.

## Customisation

Edit `spreader.yaml` for your personal list, or `~/.config/herdr/repos.local.yaml`
for this machine's. Each workspace follows this structure:

```yaml
- name: project-name
  root: ~/Code/project-directory
  tabs:
    - label: agentic
      panes:
        - command: claude
        - command: omp
    - label: git
      panes:
        - command: lazygit
    - label: obsidian
      panes:
        - command: zsh
    - label: system
      panes:
        - command: zsh
```

Give every tab at least one pane — spreader warns about tabs declared with a
bare label and no `panes:` block.
