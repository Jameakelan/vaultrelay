# VaultRelay

**Shared knowledge. Independent projects. One development lifecycle.**

VaultRelay is a Python CLI (no runtime dependencies unless MCP is enabled) that generates an Obsidian-centred engineering workspace. Backend, frontend and product MCP Server projects share requirements, contracts, test evidence and cross-project handoffs without sharing a codebase.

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

## Open Obsidian (v0.4.1)

Install the Obsidian desktop app separately. From the workspace root or any
nested component directory, run:

```sh
vaultrelay obsidian
# Short alias:
vaultrelay obs
```

The command opens the workspace's `obsidian/Current-Cycle.md` using its absolute
path and the Obsidian URI handler. On first use, register the workspace vault:

```sh
vaultrelay obs --setup
```

In the vault manager, select **Open folder as vault** and choose the printed
`obsidian/` directory. Then run `vaultrelay obs` again. Obsidian's URI API
requires an existing registered vault for path-based note opening.

From an external linked component, specify the workspace explicitly:

```sh
vaultrelay --workspace /path/to/workspace obs
```

For headless environments, `vaultrelay obs --uri` prints the encoded URI without
launching anything. Launching uses macOS `open`, Windows `os.startfile`, or Linux
`xdg-open` (a configured desktop URI handler is required). A successful launch
request does not confirm that Obsidian has displayed the note. No Obsidian
settings, source files or workflow state are modified by this command.

## Open VS Code (v0.4.2)

```sh
vaultrelay code
```

Equivalent to `code .`: opens the current directory, whether inside or outside
a VaultRelay workspace. Run from the workspace root to open the entire workspace,
or from a component directory to open that component. To open a different folder:

```sh
vaultrelay --workspace /path/to/workspace code
```

Requires VS Code and its `code` command on PATH. On macOS, use the VS Code
Command Palette's **Shell Command: Install 'code' command in PATH** first.
VaultRelay does not install the editor or bypass VS Code Workspace Trust.

## Import directly from a Git repository (v0.4.2)

```sh
vaultrelay import https://github.com/OWNER/REPO.git
```

The existing wizard suggests the repository name as the project name and asks
which components and stack to use. For multiple components, select which role
receives the supplied repository; the remaining components use their usual
source prompts. Each repository is cloned only after confirmation. The original
repository is not modified or pushed to.

For unattended use, specify the mode (and the repository role if multiple roles
are still unassigned):

```sh
vaultrelay import https://github.com/OWNER/REPO.git --non-interactive \
  --mode frontend --frontend Flutter --path my-workspace

vaultrelay import https://github.com/OWNER/REPO.git --non-interactive \
  --mode all --repo-role frontend --frontend Flutter --path my-full-workspace
```

The positional URL is assigned to exactly one component. Use repeatable
`--source ROLE=SOURCE` for additional components; do not assign the same role
twice. Existing HTTPS/SSH/local Git validation and baseline review still apply.
Unspecified sources in non-interactive mode default to new scaffolds.

## Import directly from a local project path (v0.4.3)

```sh
vaultrelay import /Users/me/projects/glubz-app
vaultrelay import "/Users/me/projects/My Flutter App"
```

An existing local directory is linked in place, regardless of whether it is a
Git checkout. It is **not cloned, copied, moved or modified** during import.
The wizard suggests the directory name as the project name, asks for the
component type and stack, and defaults the new knowledge workspace to a sibling
directory named `<project>-knowledge`. A custom destination must not overlap
the source project. Paths containing spaces should be quoted.

Non-interactive example:

```sh
vaultrelay import /Users/me/projects/glubz-app --non-interactive \
  --mode frontend --frontend Flutter
```

The imported baseline includes available project metadata and Git status, not
a verified release. Existing local edits and untracked files stay in the source
project. The knowledge workspace stores its resolved local path. From the source
project, use `vaultrelay --workspace /Users/me/projects/glubz-app-knowledge obs`
or other workspace commands; detached source paths cannot discover the vault by
walking their parent directories.

**Migration from v0.4.2:** a bare local Git directory now links instead of cloning.
To explicitly clone a local Git repository, use `vaultrelay import git:/path/to/repo`
or the existing `--source frontend=git:/path/to/repo` option. Remote HTTPS/SSH URLs
continue to clone after confirmation. `local:/path/to/project` also explicitly
selects linking.

## Interactive setup

The wizard asks:

- Project name and any nonempty combination of backend, frontend and product MCP Server.
- Backend and/or frontend stack (including custom values).
- Database (if backend is present).
- Coding agent: Codex, Claude Code, Cursor, Copilot, Gemini CLI, multiple or custom.
- Testing approach and CI/CD preference.
- If the product MCP Server is selected: technology (Python FastMCP, low-level official Python SDK, TypeScript SDK or custom) and transport (stdio or streamable-http).
- Optional **workspace MCP** connection mode: off, read-only, or handoff (read + send/ack). This is independent of the product MCP Server.
- Initial product version and output directory.
- Review and confirm before creating any files.

For unattended setup:

```sh
vaultrelay init --non-interactive --name Demo --mode both \
  --backend "FastAPI" --frontend "Flutter" --database "PostgreSQL" \
  --agent Codex --test "Manual + automated" --ci "GitHub Actions" \
  --version 0.1.0 --path demo
```

### Component combinations (v0.3.0)

| CLI mode | Backend | Frontend | Product MCP |
|---|---|---|---|
| `backend` | yes | — | — |
| `frontend` | — | yes | — |
| `mcp` | — | — | yes |
| `both` (default, legacy) | yes | yes | — |
| `backend-mcp` | yes | — | yes |
| `frontend-mcp` | — | yes | yes |
| `all` | yes | yes | yes |

Create an independent product MCP Server project, without workspace MCP:

```sh
vaultrelay init --non-interactive --name AgentTools --mode mcp \
  --mcp-stack "Python (FastMCP)" --mcp-transport stdio \
  --workspace-mcp off --path agent-tools
```

Create all three components and enable the optional workspace MCP:

```sh
vaultrelay init --non-interactive --name Demo --mode all \
  --backend FastAPI --frontend Flutter --database PostgreSQL \
  --mcp-stack "TypeScript (MCP SDK)" --mcp-transport streamable-http \
  --agent Codex --workspace-mcp handoff --path demo
```

The product MCP flags are accepted only if the MCP component is selected.
Non-interactive defaults for that component are Python (FastMCP) and stdio.
`--workspace-mcp` (legacy alias `--mcp`) is a separate choice, never the
product stack or transport. The product transport is recorded in documentation
and an MCP capability manifest; it does not start a server or change the
workspace MCP's local stdio transport. Scaffolded product directories contain
instructions, source/test placeholders and an environment template, not SDK
installation or an implemented server.

Start with a **new workspace** directory. Existing directories are rejected to prevent overwrite; existing source repositories can be linked or cloned with the import command below. Framework choices are documentation metadata, not framework generators. Selecting Claude Code, Cursor, GitHub Copilot or Gemini CLI adds a lightweight instruction pointer to the shared AGENTS.md convention; the tools are not installed or launched.

## Existing projects (v0.4.0)

VaultRelay supports three project origins independently of the seven component
combinations:

- **Greenfield:** all selected components are new scaffolds.
- **Brownfield:** all selected components are linked existing directories or Git clones.
- **Hybrid:** new scaffolds and existing components share a single vault.

Create a **new knowledge workspace**, not a replacement for your source repo.
Use `vaultrelay import` for an interactive source wizard (new, existing local
directory, or Git repository per component). The original `vaultrelay init`
wizard is unchanged; both commands also support repeatable `--source ROLE=SOURCE`
flags for unattended imports. Omitted sources default to new in non-interactive mode.

### Existing Flutter project

```sh
vaultrelay import --non-interactive --name GLUBZ --mode frontend \
  --frontend Flutter --source 'frontend=local:/Users/me/projects/glubz-app' \
  --agent Codex --workspace-mcp handoff --path glubz-knowledge
```

The external Flutter directory stays where it is and is not copied, moved,
or edited. The workspace stores its resolved path in project.json. An external
component must use `vaultrelay --workspace /path/to/glubz-knowledge ...` from
outside the workspace because ancestor discovery does not resolve detached paths.

### Hybrid: existing frontend, Git backend, new MCP

```sh
vaultrelay import --non-interactive --name Demo --mode all \
  --source 'frontend=local:/path/to/frontend' \
  --source 'backend=git:https://github.com/OWNER/REPO.git' \
  --source mcp=new --mcp-stack 'Python (FastMCP)' \
  --mcp-transport stdio --workspace-mcp handoff --path demo-knowledge
```

Git sources clone into the new workspace component directory without initializing
over the original project or recursing into submodules. HTTPS, SSH, git@host:path
and local Git repositories are accepted; embedded HTTPS credentials and helper
protocols are rejected. Configure private-repo access with your existing Git
credentials before starting. Import does not install dependencies, execute
project code, or push commits. Only clone committed repository content; use
local linking to work with existing uncommitted changes.

### Scan and imported baseline

```sh
cd glubz-knowledge
vaultrelay scan
vaultrelay status
vaultrelay baseline --by "Product Owner" --evidence "Reviewed imported baseline and repository state"
```

Scan detects common manifest/dependency markers (Flutter/Dart, Node/React,
Next.js, Vue, NestJS, Express, Python/FastAPI/Django/MCP, Java, Go, Rust),
source/test directory presence, Git HEAD and dirty status. Detection is
heuristic, not an architectural analysis or proof of product behavior.
No environment files or source contents are printed. Review and expand
`obsidian/01-Lifecycle/v0.1.0/01-MVP/Imported-Baseline.md` with actual
requirements and evidence. The imported baseline is deliberately **not**
a release; the additional imported-baseline-reviewed gate must be recorded
before advancing the initial MVP. Review is operator-attested and subsequent
normal cycles do not repeat the initial import gate.

### Safe instructions and MCP configuration

Existing projects are read-only during import. If the workspace MCP is enabled,
central snippets are generated in `.vaultrelay/mcp/local/` for each role even
when its repository is external. To preview and explicitly apply a merge:

```sh
vaultrelay integrate --role frontend
vaultrelay integrate --role frontend --apply
```

The plan appends a delimited VaultRelay block to existing AGENTS.md (preserving
prior text), and adds the named vaultrelay MCP server while preserving other
server entries/settings. Supported formats are the selected client's Codex TOML,
Claude/Cursor/Gemini JSON or VS Code JSON. For existing TOML files, validation
requires Python 3.11+ (on Python 3.10 use the central snippet manually).
Malformed JSON/TOML, a conflicting VaultRelay block/entry, duplicate JSON keys,
and symlinked config paths are refused before writes. Re-applying equivalent
configuration is idempotent. The tool does not automatically edit gitignore,
client trust settings, or source code in imported repositories. Review the
diff and keep absolute-path configs local; existing tool-specific instructions
may need a reference to AGENTS.md. Merges are preflighted and per-file atomic,
not a distributed transaction across separate files/repos.

### Add a component to an existing VaultRelay workspace

```sh
vaultrelay attach --role frontend --source 'local:/path/to/frontend' --stack Flutter
vaultrelay attach --role mcp --source new --stack 'Python (FastMCP)' --transport stdio
vaultrelay doctor
```

Attach adds a previously unselected role during a fresh MVP before any gate
evidence has been recorded. It supports new, local and Git sources, adds missing
templates and role-specific gates, and preserves existing requirement notes.
It does not replace an existing role or alter a released cycle. After a release,
start the next MVP before attaching. If existing source is attached, it adds
an imported-baseline gate for that cycle. Use integrate separately for project
config. Doctor reports missing component paths, missing cycle state, optional
SDK availability and missing/stale central MCP snippets. It is a basic local
configuration check, not a live health or security test.

Older workspaces without component_sources keep their original role-directory
convention and remain usable. No automatic relocation of existing code or
configuration is performed.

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
├── frontend/     # when selected
│   ├── AGENTS.md
│   └── README.md
├── mcp/          # product MCP Server, when selected
│   ├── AGENTS.md
│   ├── README.md
│   ├── mcp-project.json
│   ├── src/
│   ├── tests/
│   └── .env.example
└── .vaultrelay/mcp/  # optional workspace MCP, independent of product
    ├── README.md
    └── local/         # absolute-path snippets; Git-ignored
```

In Obsidian, choose **Open folder as vault** and select the generated `obsidian/`. Open Dashboard.md. Markdown and YAML front matter work without community plugins. The vault is portable; the directories can be separate Git repos. Initialize separate repos yourself and make the same vault accessible to every coding agent. If an agent cannot access sibling folders, grant access explicitly using your coding tool's supported configuration; do not weaken sandbox boundaries.

## Lifecycle

```mermaid
flowchart LR
    MVP[Requirements] --> DESIGN[System Design]
    DESIGN --> DEV[DEV / Implement]
    DEV --> TEST[TEST / Verify]
    TEST --> RELEASE[RELEASE]
    TEST -->|defect| DEV
    RELEASE -->|failed verification| DEV
    RELEASE -->|verified baseline| NEXT[Next MVP]
    NEXT --> DESIGN2[System Design]
    DESIGN2 --> DEV2[DEV]
    DEV2 --> TEST2[TEST]
    TEST2 --> RELEASE2[RELEASE]
```

1. **MVP — Requirements → System Design:** Product owner defines scope, requirements and acceptance criteria. Each requirement gets a stable ID, e.g. REQ-001. Review system design after requirement/baseline approval and before DEV.
2. **DEV:** Relevant agents refine contracts within the approved design, implement independently and exchange handoffs. Record actual commit and test evidence.
3. **TEST:** QA derives the test oracle from approved requirements/contract; stores test cases, defects, regression and UAT evidence.
4. **RELEASE:** Release owner records approval, deployment, smoke test and exact tested/released baseline (commit/tag for each repo).
5. **NEXT MVP:** New version starts with a link to the prior baseline. Historical files remain; manually update released knowledge only when verified.

### Requirements-driven system design (v0.5.0)

Every new cycle includes these versioned Markdown documents in `01-MVP/`:

| Document | Purpose |
|---|---|
| `MVP.md` / `Requirement-Template.md` | Scope, stable REQ/AC IDs and acceptance criteria |
| `System-Design.md` | Design IDs, component/sequence/activity PlantUML diagrams, interfaces, data and non-functional design |
| `Traceability-Matrix.md` | REQ → AC → DES → component/contract → implementation commit/PR → TC → result/evidence |

The design contains editable fenced `plantuml` blocks. For example, a draft sequence diagram:

````markdown
```plantuml
@startuml
actor User
participant "System" as System
User -> System : Request (REQ-XXX)
System --> User : Expected result (AC-XXX)
@enduml
```
````

Templates are illustrative, not actual architecture or verified requirements. Replace all placeholders, include failure scenarios, review the selected roles, and reference the approved revision in DEV and TEST. PlantUML is plain text in Markdown; Obsidian and GitHub may display the source rather than the diagram unless a compatible renderer is configured. VaultRelay does not install a plugin, run a renderer, or send designs to an external PlantUML server. Prefer a local renderer for confidential designs; see [PlantUML syntax](https://plantuml.com/).

The `system-design-approved` gate is mandatory for new cycles (all component combinations). Record it only after all other MVP gates (including imported baseline and MCP capabilities, where applicable) are recorded. Re-recording any prerequisite invalidates a prior design approval. Both design/traceability documents must exist; gate evidence remains human-attested, not automatic semantic or UML validation. Agents can read these Markdown documents with existing workspace MCP document tools.

Existing active and released cycles keep their original gate records and are not automatically rewritten. The next MVP gets the design templates and gate; attaching a component in a fresh MVP also adds missing design templates and the gate without replacing authored notes. Review diagrams after an attach so they reflect all selected roles.

### Gate commands

```sh
cd demo
vaultrelay status
vaultrelay record scope-approved --by "Product owner" --evidence "01-Lifecycle/v0.1.0/01-MVP/Approval.md"
vaultrelay record acceptance-criteria-approved --by "Product owner" --evidence "Approved requirements review"
vaultrelay record system-design-approved --by "Design reviewer" --evidence "Reviewed System-Design.md and Traceability-Matrix.md at commit <SHA>"
vaultrelay advance
vaultrelay status
```

These are command examples, not proof that approvals occurred. Record real evidence only. At each stage, status lists the required gates; record each with a real commit, document, report or URL. Advancement refuses missing records. Evidence is **operator-attested**: the CLI checks presence of the record, not authenticity, file contents, identity or actual CI results. For projects without APIs, document why the contract gate is not applicable.

From TEST or RELEASE, return to development without discarding historical evidence:

```sh
vaultrelay return-dev --by "QA lead" --reason "BUG-001: conflicting reservations"
```

This resets DEV, TEST and RELEASE gates for fresh evidence. If requirements or system design change during an unreleased DEV, TEST or RELEASE stage, reopen MVP instead:

```sh
vaultrelay return-mvp --by "Product owner" --reason "REQ-001 changed after design review"
```

This resets all gate evidence, keeps prior evidence in history, and preserves all authored documents and source code. Re-review requirements and design before implementing again. Released cycles cannot be reopened. After release gates are recorded, `vaultrelay advance` marks the cycle released. Start the next version:

```sh
vaultrelay next --version 0.2.0
```

The machine-readable cycle JSON is authoritative; Current-Cycle.md is a generated view. Don't edit generated state by hand. Release records are protected by CLI conventions, not file-system immutability. Use Git tags/branch review for independently enforced snapshots.

### Product MCP lifecycle

Every cycle of a workspace with the product MCP component includes:

| Stage | Generated product MCP documents | Additional gates |
|---|---|---|
| MVP | MCP-Requirements.md | mcp-capabilities-approved |
| DEV | MCP-Spec.md, MCP-Contract.md, MCP-Tool-Template.md, mcp-capabilities.yaml | mcp-implementation, mcp-contract-validation |
| TEST | MCP-Test-Plan.md | mcp-protocol-tests, mcp-security-tests |
| RELEASE | MCP-Release.md | mcp-client-verification |

The draft YAML capability manifest records tools, resources, prompts, protocol
version and transport. It is a project-specific documentation template, not an
official wire schema or executable server. Test plans cover real client
initialization, capability discovery, input/output schema, errors, authorization,
negative and transport tests. The release document captures the exact server
version, verified client launch/endpoint, transport security and rollback.
Use the existing gate commands to record real evidence. For MCP-only projects,
no OpenAPI draft or HTTP contract gate is generated; mixed projects have both
contracts. The next version regenerates the appropriate templates and gates.

The product MCP role is included in handoffs and can connect to the workspace
MCP with its own role's configuration, if enabled.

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

## Workspace MCP: connect coding agents to the vault

VaultRelay includes a real local Model Context Protocol (MCP) server,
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
roles respectively; the product MCP component has its own `mcp` role if selected. The workspace root uses the product role. The `.vaultrelay/mcp/local/`
directory has connection snippets for product, QA, release and selected
component roles. These absolute-path configs are excluded from Git.

| Client | Created config when selected |
|---|---|
| Codex | `.codex/config.toml` |
| Claude Code | `.mcp.json` |
| Cursor | `.cursor/mcp.json` |
| Gemini CLI | `.gemini/settings.json` |
| GitHub Copilot in VS Code | `.vscode/mcp.json` |
| Other/multiple | Generic JSON, Codex TOML and VS Code snippets in `.vaultrelay/mcp/local/` |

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
must be enabled in the workspace. Existing v0.1.0 and v0.2.0 workspaces remain supported. Their old `mcp/local/` snippets are not moved or overwritten automatically; existing client configs stay valid while their Python executable and script path exist. New workspaces generate snippets in `.vaultrelay/mcp/local/`. Use `mcp-config` to regenerate individual snippets when needed. The old `--mcp` flag remains an alias for `--workspace-mcp`, and the legacy `both` mode remains backend + frontend.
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
| get_api_contract | Read OpenAPI YAML (if backend or frontend is selected) |
| get_mcp_contract | Read product MCP capability YAML (if product MCP is selected) |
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

- The active cycle's OpenAPI file (HTTP-based components) and MCP capability manifest (product MCP component) are draft contracts; complete and validate applicable contracts before integration.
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
