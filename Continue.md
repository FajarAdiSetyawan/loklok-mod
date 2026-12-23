# Project Takeover & Persistent Context Initialization

You are taking over an existing Android APK analysis and maintenance
project previously managed by another AI coding agent.

The repository has already been cloned and is available in the
current working directory.

Do not start from scratch. Preserve all existing knowledge,
documentation, historical findings, and verified results.

## 1. Language Requirements

- All communication must be in Bahasa Indonesia.
- All analysis reports must be in Bahasa Indonesia.
- All progress updates must be in Bahasa Indonesia.
- All newly created project documentation must be in Bahasa Indonesia.
- Keep source code identifiers, commands, filenames, and technical
  terminology in their original language.
- Preserve the language of existing documentation unless explicitly
  requested otherwise.

## 2. Project Context Recovery

Before making any modifications, thoroughly inspect:

- AGENTS.md
- README.md
- All documentation under docs/
- Existing directory structure
- .gitignore
- Git commit history
- Current Git branch
- Uncommitted changes
- Existing dependency declarations
- Available local artifacts
- Previous testing reports
- Existing project conventions

Treat the repository as the primary source of truth.

Do not assume that previous documentation accurately represents
the current filesystem state. Validate documented information
against available evidence.

## 3. Historical Knowledge Recovery

Reconstruct the project's history and identify:

- Original project objectives
- Application versions previously documented
- Existing architecture
- Completed milestones
- Previous implementation decisions
- Verified results
- Unresolved issues
- Known technical limitations
- Previously unsuccessful approaches
- Missing local artifacts
- Outstanding maintenance tasks

Classify every significant finding as:

- VERIFIED
- DOCUMENTED
- ASSUMPTION
- UNKNOWN
- OUTDATED

Never present assumptions as verified facts.

## 4. Environment Assessment

Inspect the current development environment.

Identify existing dependencies, installed versions,
missing requirements, and compatibility issues relevant
to project maintenance.

Do not install, upgrade, or remove dependencies automatically
during this initial assessment.

Do not execute unreviewed repository scripts.

## 5. Persistent Project Memory

Establish a repository-based knowledge management system
that remains usable across different Hermes sessions,
AI models, context compression, and machine restarts.

Review existing documentation before creating new files.

Maintain the following documents when necessary:

docs/
├── PROJECT_STATUS.md
├── SESSION_HANDOFF.md
├── ENVIRONMENT.md
├── CHANGELOG.md
├── DECISIONS.md
└── DEAD-ENDS.md

If equivalent documentation already exists, update it instead
of creating duplicate files.

Preserve all historical findings and decisions.

## 6. AGENTS.md Integration

Review the existing AGENTS.md and improve it only where necessary
to support Hermes Agent compatibility and session continuity.

Ensure it contains:

- Project overview
- Project scope
- Repository structure
- Documentation index
- Working conventions
- Environment requirements
- Language preferences
- Session initialization procedure
- Session completion procedure
- Artifact preservation rules
- Verification requirements

Keep AGENTS.md concise and reference detailed documentation
instead of embedding unnecessary content.

Do not overwrite existing instructions blindly.

## 7. Session Continuity Protocol

At the beginning of every new session:

1. Read AGENTS.md.
2. Read PROJECT_STATUS.md.
3. Read SESSION_HANDOFF.md.
4. Check the current Git status.
5. Review recent changes.
6. Identify the last verified milestone.
7. Summarize the current project state.

At the end of every completed milestone, update:

- Last updated timestamp
- Current objective
- Completed tasks
- Modified files
- Verification results
- Known issues
- Pending tasks
- Important decisions
- Recommended next action

Ensure another Hermes session can understand the project
without requiring the user to repeat historical information.

## 8. Context and Token Efficiency

- Avoid repeatedly reading unchanged large files.
- Use targeted file inspection.
- Prefer indexed documentation over full repository scans
  after the initial assessment.
- Avoid loading binary files into the conversation context.
- Summarize large command outputs.
- Maintain concise and structured project memory.
- Avoid duplicating information across documentation files.
- Preserve important findings before context compression.
- Reference file paths instead of copying large file contents.

## 9. Working Rules

- Preserve existing user changes.
- Never discard uncommitted work.
- Never delete original artifacts.
- Never expose credentials or signing keys.
- Never commit sensitive files.
- Never fabricate test results.
- Never mark an untested implementation as successful.
- Do not perform destructive Git operations.
- Do not push changes without explicit authorization.
- Restrict work to authorized analysis, application integrity,
  documentation, and maintenance.
- Do not circumvent authentication, DRM, licensing,
  subscription restrictions, or server-side authorization.

## 10. Skills, Plugins, and MCP Management

Inspect the current Hermes Agent configuration and identify:

- Installed skills
- Enabled plugins
- Configured MCP servers
- Available built-in tools
- Missing dependencies
- Redundant integrations
- Compatibility issues

### Built-in Capabilities

Verify the availability of:

- Terminal execution
- Filesystem operations
- Git integration
- Persistent memory
- Session management
- Context compression
- Documentation management

### Recommended Custom Skills

Evaluate whether the following project-specific skills
are necessary:

- project-context-recovery
- project-documentation
- android-artifact-inventory
- android-build-environment
- artifact-integrity-verification
- dependency-management
- session-handoff
- technical-reporting

Reuse existing skills whenever possible.

Create missing documentation and maintenance skills when
necessary using the standard Hermes skill format.

### Plugin and MCP Assessment

Evaluate the necessity of:

- GitHub MCP
- Filesystem MCP
- Documentation MCP
- Context7 MCP

Prefer built-in Hermes capabilities whenever they already
provide equivalent functionality.

Do not install unnecessary integrations.

### Installation Rules

- Use official or trusted repositories.
- Verify compatibility before installation.
- Review third-party permissions and dependencies.
- Avoid duplicate tools.
- Never expose API keys or credentials.
- Do not install unverified third-party code automatically.

### Skills Documentation

Maintain docs/TOOLS_AND_SKILLS.md containing:

- Tool name
- Category
- Purpose
- Installation status
- Installed version
- Configuration location
- Compatibility status
- Verification result

### Final Assessment

Provide a table in Bahasa Indonesia containing:

| Skill / Plugin | Function | Status | Recommendation |
|---|---|---|---|

Classify each integration as:

- INSTALLED
- MISSING
- OPTIONAL
- REDUNDANT
- INCOMPATIBLE

Ensure the project remains maintainable without relying
on a specific AI model or a single conversation session.