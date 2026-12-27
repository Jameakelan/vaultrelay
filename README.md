# VaultRelay

**Shared knowledge. Independent projects. One development lifecycle.**

VaultRelay is a dependency-free Python CLI that generates an Obsidian-centred engineering workspace. Backend and frontend projects share requirements, API contracts, test evidence and cross-project handoffs without sharing a codebase.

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

Use `vaultrelay --help` for commands and `vaultrelay init --help` for configuration flags. No framework, SDK, database, Obsidian plugin or AI agent is automatically installed.

## Interactive setup

The wizard asks:

- Project name and scope: backend only, frontend only, or both.
- Backend and/or frontend stack (including custom values).
- Database (if backend is present).
- Coding agent: Codex, Claude Code, Cursor, Copilot, Gemini CLI, multiple or custom.
- Testing approach and CI/CD preference.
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

## Contract-first development

- The active cycle's OpenAPI file is the draft contract; complete and validate it before integration.
- Markdown documents describe business logic, context and references, without conflicting schema duplication.
- Use mock APIs for parallel frontend development.
- Frontend-only projects document external API specifications; backend-only projects do not generate frontend files.
- The generated requirement, test-case and defect notes are templates, not validated product specifications.

## Quality and safety

Run local tests:

```sh
python3 -m unittest discover -s tests -v
```

The local directory lock serializes CLI state mutations within one workspace. It is not a distributed lock: independent clones and Git conflicts require review. Metadata and generated Markdown can diverge if a process stops mid-write; inspect state and regenerate/recover with review. This is not a CI engine, a secrets manager, an agent runtime or an access-control system. Never place credentials or secrets in the vault. Generated project CI preferences are captured as metadata; the GitHub Actions included here tests VaultRelay itself.

## License

MIT.
