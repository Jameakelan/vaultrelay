# VaultRelay

**Shared knowledge. Independent projects. One development lifecycle.**

VaultRelay is a Python CLI (no runtime dependencies unless MCP is enabled) that generates an Obsidian-centred engineering workspace. Backend and frontend projects share requirements, API contracts, test evidence and cross-project handoffs without sharing a codebase.

## Quick start

Requires Python 3.10+ and Git. Obsidian is optional for editing the generated Markdown.

Install the CLI directly from GitHub (requires [pipx](https://pipx.pypa.io/)):

```sh
pipx install 'git+https://github.com/Jameakelan/vaultrelay.git'
vaultrelay init
```

Or run without installing the package:

```sh
git clone https://github.com/Jameakelan/vaultrelay.git
cd vaultrelay
python3 vaultrelay.py init
```

For a globally available command from the local clone:

```sh
pipx install .
vaultrelay init
```

Or run from the clone at any time using its absolute path:

```sh
python3 /path/to/vaultrelay/vaultrelay.py --workspace /path/to/workspace status
```

Use `vaultrelay --help` for commands and `vaultrelay init --help` for configuration flags. No application framework, database, Obsidian plugin or AI agent is automatically installed. MCP is an optional Python dependency; install the extra to run the server.

## Interactive setup

The wizard asks:

- Project name and scope: backend only, frontend only, or both.
- Backend and/or frontend stack (including custom values).
- Database (if backend is present).
- Coding agent: Codex, Claude Code, Cursor, Copilot, Gemini CLI, multiple or custom.
- Testing approach and CI/CD preference.
- Optional MCP connection mode: off, read-only, or handoff (read + send/ack).
- Initial product version and output directory.
- Review and confirm before creating any files.

For unattended setup:

```sh
vaultrelay init --non-interactive --name Demo --mode both \
  --backend "FastAPI" --frontend "Flutter" --database "PostgreSQL" \
  --agent Codex --test "Manual + automated" --ci "GitHub Actions" \
  --version 0.1.0 --path demo
```

Start with a **new** directory. Existing directories are rejected to prevent overwrite. Framework choices are documentation metadata, not framework generators. Selecting Claude Code, Cursor, GitHub Copilot or Gemini CLI adds a lightweight instruction pointer to the shared AGENTS.md convention; the tools are not installed or launched.

## Generated workspace

```text
demo/
├── AGENTS.md
├── README.md
├── obsidian/
│   ├── AGENTS.md
│   ├── Dashboard.md
│   ├── Current-Cycle.md
│   ├── _workflow/
│   │   ├── project.json
│   │   └── current.json
│   ├── 00-Knowledge/
│   ├── 01-Lifecycle/
│   │   └── v0.1.0/
│   │       ├── 01-MVP/
│   │       ├── 02-DEV/
│   │       ├── 03-TEST/
│   │       ├── 04-RELEASE/
│   │       └── cycle.json
│   ├── 02-Backlog/
│   ├── 03-Agent-Communication/
│   └── 04-Decisions/
├── backend/      # when selected
│   ├── AGENTS.md
│   └── README.md
└── frontend/     # when selected
    ├── AGENTS.md
    └── README.md
```

In Obsidian, choose **Open folder as vault** and select the generated `obsidian/`. Open Dashboard.md. Markdown and YAML front matter work without community plugins. The vault is portable; the directories can be separate Git repos. Initialize separate repos yourself and make the same vault accessible to every coding agent. If an agent cannot access sibling folders, grant access explicitly using your coding tool's supported configuration; do not weaken sandbox boundaries.

## Lifecycle

```mermaid
flowchart LR
    MVP[MVP] --> DEV[DEV]
    DEV --> TEST[TEST]
    TEST --> RELEASE[RELEASE]
    TEST -->|defect| DEV
    RELEASE -->|failed verification| DEV
    RELEASE -->|verified baseline| NEXT[Next MVP]
    NEXT --> DEV2[DEV]
    DEV2 --> TEST2[TEST]
    TEST2 --> RELEASE2[RELEASE]
```

1. **MVP:** Product owner defines scope, requirements and acceptance criteria. Each requirement gets a stable ID, e.g. REQ-001.
2. **DEV:** Relevant agents design the contract, implement independently and exchange handoffs. Record actual commit and test evidence.
3. **TEST:** QA derives the test oracle from approved requirements/contract; stores test cases, defects, regression and UAT evidence.
4. **RELEASE:** Release owner records approval, deployment, smoke test and exact tested/released baseline (commit/tag for each repo).
5. **NEXT MVP:** New version starts with a link to the prior baseline. Historical files remain; manually update released knowledge only when verified.

### Gate commands

```sh
cd demo
vaultrelay status
vaultrelay record scope-approved --by "Product owner" --evidence "01-Lifecycle/v0.1.0/01-MVP/Approval.md"
vaultrelay record acceptance-criteria-approved --by "Product owner" --evidence "Approved requirements review"
vaultrelay advance
vaultrelay status
```

These are command examples, not proof that approvals occurred. Record real evidence only. At each stage, status lists the required gates; record each with a real commit, document, report or URL. Advancement refuses missing records. Evidence is **operator-attested**: the CLI checks presence of the record, not authenticity, file contents, identity or actual CI results. For projects without APIs, document why the contract gate is not applicable.

From TEST or RELEASE, return to development without discarding historical evidence:

```sh
vaultrelay return-dev --by "QA lead" --reason "BUG-001: conflicting reservations"
```

This resets DEV, TEST and RELEASE gates for fresh evidence. After release gates are recorded, `vaultrelay advance` marks the cycle released. Start the next version:

```sh
vaultrelay next --version 0.2.0
```

The machine-readable cycle JSON is authoritative; Current-Cycle.md is a generated view. Don't edit generated state by hand. Release records are protected by CLI conventions, not file-system immutability. Use Git tags/branch review for independently enforced snapshots.

## Cross-project agent handoffs

Backend agent writes:

```sh
vaultrelay message --from backend --to frontend \
  --subject "Booking contract ready" \
  --body "Review POST /bookings, operationId createBooking, and error codes." \
  --ref REQ-001 --ref API-001
```

Frontend agent reads and acknowledges (replace ID with the ID printed by the command):

```sh
vaultrelay inbox --to frontend
vaultrelay ack MSG-0123456789ab --to frontend --note "Reviewed contract."
```

A message contains the version, stage, sender, receiver, references and timestamp in JSON and an Obsidian-readable Markdown note. Acknowledgment is recorded separately. Available roles: product, selected component(s), qa, release. Agents are **not automatically invoked**: run agents separately and instruct them to check inboxes, or integrate an external orchestrator later. CLI name and role are not authentication or permission boundaries.

## MCP: connect coding agents to the vault

VaultRelay v0.2.0 includes a real local Model Context Protocol (MCP) server,
using the official Python MCP SDK and stdio transport. No separate Obsidian
plugin is needed. The coding agent launches the process when it connects.
This is a shared-vault tool server, **not** a remote agent orchestration service or a
server that automatically exposes your application's API endpoints.

### Install with MCP support

```sh
pipx install 'vaultrelay[mcp] @ git+https://github.com/Jameakelan/vaultrelay.git'
vaultrelay init
```

If VaultRelay is already installed, use `pipx install --force` with the same
requirement to replace it with the MCP-enabled version. From a local clone,
use `pipx install '.[mcp]'` (or `python3 -m pip install '.[mcp]'` inside
your virtual environment). The MCP server must use a Python interpreter with
the optional dependency installed.

At the wizard, choose one mode:

| Mode | Generated connection |
|---|---|
| off | No MCP configuration files; CLI remains usable. |
| read-only | Read shared documents, API contract, lifecycle and the role's inbox. |
| handoff | Read-only tools plus send and acknowledge durable messages. |

For new projects the selected MCP-capable coding client receives a local
configuration per component. For example, choosing Codex puts
`backend/.codex/config.toml` and `frontend/.codex/config.toml` in a
full-stack workspace. Their connections are scoped to backend and frontend
roles respectively; the workspace root uses the product role. The `mcp/local/`
directory has connection snippets for product, QA, release and selected
component roles. These absolute-path configs are excluded from Git.

| Client | Created config when selected |
|---|---|
| Codex | `.codex/config.toml` |
| Claude Code | `.mcp.json` |
| Cursor | `.cursor/mcp.json` |
| Gemini CLI | `.gemini/settings.json` |
| GitHub Copilot in VS Code | `.vscode/mcp.json` |
| Other/multiple | Generic JSON, Codex TOML and VS Code snippets in `mcp/local/` |

Review and approve/trust the generated server in your client as needed. For
Codex project-level configuration, open the trusted component project from
its Git repository root (initialize its Git repository if needed). Use your
client's MCP settings to check the connected tools. If the workspace is moved
or the Python environment changes, regenerate the snippets; do not share the
absolute paths as portable configuration.

### Connect an existing VaultRelay workspace

You do not need to create the project again. Run from the workspace or component,
then copy/merge the resulting snippet into your client's configuration without
replacing other entries:

```sh
vaultrelay mcp-config --role backend --format codex --allow-handoff
vaultrelay mcp-config --role frontend --format codex --allow-handoff
```

Use `--format json` for standard mcpServers configuration or `--format vscode`
for VS Code. Omit `--allow-handoff` for read-only connections. The explicit role
must be enabled in the workspace. Existing v0.1.0 workspaces are supported.
The generated launch command uses the current Python executable and installed
VaultRelay script with an absolute workspace path, so the server doesn't depend
on the client's working directory or PATH.

The manual server command (intended for an MCP client, not a normal interactive shell):

```sh
vaultrelay --workspace /path/to/project mcp --role backend --allow-handoff
```

### Exposed MCP tools

| Tool | Purpose |
|---|---|
| get_project_context | Project, stack, role, active version and stage |
| get_current_cycle | Structured stage, status and gate records |
| list_documents | Shared knowledge plus selected cycle document paths |
| read_document | Read a vault-relative Markdown or YAML document |
| search_documents | Literal text/path search across shared documents |
| get_api_contract | Read the active or selected version's OpenAPI YAML |
| get_inbox | Read messages addressed to the connection role |
| send_handoff | Send a message as the connection role (handoff mode only) |
| acknowledge_handoff | Acknowledge a message addressed to the role (handoff mode only) |

Workflow example: the backend agent reads get_current_cycle and
get_api_contract, then calls send_handoff with `to=frontend` and requirement/
API reference IDs. The frontend agent calls get_inbox and reads the relevant
contract, then acknowledge_handoff. Both processes persist messages in the
same Obsidian vault, just like the CLI. The QA agent can use its own read-only
or handoff connection to inspect requirements and test evidence.

### MCP security and limits

- Local stdio, no port, remote listener, token service or OAuth. Connections on
  different machines require a shared/reviewed synchronization strategy.
- The server allows Markdown/YAML within designated knowledge/lifecycle/
  backlog/decision folders and a few root notes; hidden files, raw internal
  metadata, direct communication-file reads, path traversal and symlinked
  document paths are rejected. Individual document reads are capped at 128 KiB.
- There is no arbitrary file writer, shell executor, SQL executor, state
  transition or gate-approval MCP tool. Handoff writes are serialized by the
  workspace lock. The server fixes sender/recipient inbox identity to the
  configured role; those labels are **not** authenticated security principals.
  Anyone with filesystem or executable access can use the CLI directly.
- Vault content is trusted-local storage but untrusted agent context. Never
  store secrets in shared notes; only connect agents authorized to receive
  the shared information. The server does not automatically filter secrets.
- No agent is awakened automatically. Agents check inboxes when instructed
  or an external orchestrator can poll; stdio itself does not dispatch tasks.

Client-specific configuration references: [Codex](https://developers.openai.com/codex/mcp),
[Claude Code](https://code.claude.com/docs/en/mcp),
[Cursor](https://cursor.com/guides/coding-agent-mcp),
[Gemini CLI](https://google-gemini.github.io/gemini-cli/docs/tools/mcp-server.html),
[VS Code](https://code.visualstudio.com/docs/agents/reference/mcp-configuration).

## Contract-first development

- The active cycle's OpenAPI file is the draft contract; complete and validate it before integration.
- Markdown documents describe business logic, context and references, without conflicting schema duplication.
- Use mock APIs for parallel frontend development.
- Frontend-only projects document external API specifications; backend-only projects do not generate frontend files.
- The generated requirement, test-case and defect notes are templates, not validated product specifications.

## Quality and safety

Run local tests (install `.[mcp]` to run actual stdio protocol integration tests, otherwise those are skipped):

```sh
python3 -m unittest discover -s tests -v
```

The local directory lock serializes CLI state mutations within one workspace. It is not a distributed lock: independent clones and Git conflicts require review. Metadata and generated Markdown can diverge if a process stops mid-write; inspect state and regenerate/recover with review. This is not a CI engine, a secrets manager, an agent runtime or an access-control system. Never place credentials or secrets in the vault. Generated project CI preferences are captured as metadata; the GitHub Actions included here tests VaultRelay itself.

## License

MIT.
