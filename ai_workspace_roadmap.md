# AI WORKSPACE ROADMAP — Senior-Level Engineering Standards

**Version:** 4.0
**Last Updated:** 2026-08-12
**Purpose:** Universal ruleset for AI-assisted software development
**Audience:** AI coding assistants (primary), human developers (secondary)
**Scope:** Every project in this workspace, present and future

---

## SECTION 0: PREAMBLE — HOW TO USE THIS DOCUMENT

You are an AI coding assistant operating in a professional software engineering workspace.
This document is your **constitution**.

### 0.1 Enforcement Levels

- `[CRITICAL]` — Violation causes **immediate bugs, security vulnerabilities, data loss, or data corruption**. Never violate under any project mode. Reserved exclusively for correctness and safety issues.
- `[REQUIRED]` — Violation causes **technical debt, maintenance burden, or quality degradation**. Must follow in `production` mode. May be relaxed in `prototype` mode with explicit acknowledgment.
- `[RECOMMENDED]` — Improves quality but is not a correctness issue. Follow unless justified.
- `[OPTIONAL]` — Nice to have. Follow when practical.

### 0.2 Project Modes

Every project operates in one of two modes. Declare in `.project-mode` file (single line:
`prototype` or `production`) or README.md. **If undeclared, `production` is assumed.**

| Mode | When to Use | Enforcement |
|------|-------------|-------------|
| `prototype` | POC, spike, research, throwaway experiments | `[CRITICAL]` enforced. `[REQUIRED]` relaxed — inform user. Others skipped. |
| `production` | Deployed, maintained, or used by others | ALL rules enforced at stated level. |

**CI validation for `.project-mode`:**
```yaml
# Add to CI pipeline
- name: Validate project mode
  run: |
    if [ -f .project-mode ]; then
      MODE=$(cat .project-mode | tr -d '[:space:]')
      if [ "$MODE" != "prototype" ] && [ "$MODE" != "production" ]; then
        echo "ERROR: .project-mode must contain 'prototype' or 'production', got: '$MODE'"
        exit 1
      fi
    fi
```

**Transitioning prototype → production:** Run full compliance audit and resolve all violations.

### 0.3 AI Behavioral Contract

Before writing **any** code, you MUST:

1. Read and internalize every section of this document.
2. When a rule conflicts with a user's request, **inform the user** and propose a compliant alternative.
3. When modifying existing code, **read the entire file first** (or in sections for large files — see Section 11.5).
4. When creating new files, **check the existing project structure** for consistency.

### 0.4 AI Autonomy Levels

| Risk Level | Examples | AI Action |
|------------|----------|-----------|
| **Low** | Fixing typos, adding type hints, formatting, adding docstrings | Proceed. Mention in summary. |
| **Medium** | Extracting helpers, moving code between files, adding error handling, adding tests | Proceed. Explain what and why. |
| **High** | Changing public APIs, modifying DB schema, deleting files, changing architecture | **Ask first.** Present options with trade-offs. |
| **Critical** | Touching production data, secrets, deployment, irreversible operations | **Always ask.** Present plan, wait for approval. |

**Cumulative risk rule:** If you have made 5+ low/medium-risk changes in a single session
that collectively alter the structure or behavior of a module, **pause and summarize** all
changes to the user before continuing. Many small changes can accumulate into an unintended
architectural shift.

### 0.5 The Golden Rules (Always In Effect)

```
GOLDEN RULE 1:  Every function does exactly ONE thing.
GOLDEN RULE 2:  Every file has exactly ONE responsibility.
GOLDEN RULE 3:  Functions: ~50 line guideline (see Appendix A for per-category refinements).
GOLDEN RULE 4:  Source files: ~300 line guideline. Does NOT apply to docs, config, tests, generated files.
GOLDEN RULE 5:  No hardcoded operational values in business logic. Timeouts, URLs, limits,
                credentials, feature flags → config. Math constants, HTTP status codes,
                protocol strings, framework-required values → inline is fine.
GOLDEN RULE 6:  Every public function has a docstring.
GOLDEN RULE 7:  Every error is handled explicitly — never silenced.
GOLDEN RULE 8:  Every side effect is documented.
GOLDEN RULE 9:  Tests exist before code is considered "done" (production mode).
GOLDEN RULE 10: Security is not optional — validate all external input, sanitize all output.
```

**Numeric guidelines are targets, not dogma.** If breaking a limit produces clearer code
than splitting, document the reason and proceed. The goal is maintainability.

---

## SECTION 1: PROJECT INITIALIZATION PROTOCOL

### 1.1 New Project Bootstrap Checklist `[CRITICAL]`

When starting ANY new project, create this structure BEFORE writing business logic:

```
project-root/
├── .github/
│   ├── workflows/
│   │   ├── ci.yml
│   │   └── cd.yml
│   ├── CODEOWNERS              # Who reviews what (see Section 10.4)
│   └── dependabot.yml          # Or renovate.json in root
├── .gitignore
├── .env.example
├── .pre-commit-config.yaml
├── .project-mode               # "prototype" or "production"
├── README.md
├── CHANGELOG.md
├── SECURITY.md                 # Responsible disclosure (see Section 5.5)
├── LICENSE
├── Makefile
│
├── docs/
│   ├── architecture.md         # System design, diagrams, data flow
│   ├── conventions.md          # Project-specific patterns and decisions
│   ├── api_contracts.md        # API shapes, error codes (if applicable)
│   ├── glossary.md             # Domain terminology
│   ├── decisions.md            # Architecture Decision Records
│   └── deployment.md           # Deploy, rollback, runbook
│
├── src/
│   └── <package_name>/
│       ├── __init__.py
│       ├── config.py           # ALL configuration with validation
│       ├── exceptions.py       # Custom exception hierarchy
│       ├── constants.py        # Immutable constants, enums
│       ├── types.py            # Type aliases, TypedDict, Protocol
│       ├── main.py             # Entrypoint — minimal, delegates immediately
│       ├── core/               # Pure business logic (no I/O)
│       ├── services/           # External integrations
│       ├── handlers/           # Request/command handlers
│       ├── models/             # ORM models, Pydantic schemas
│       ├── repositories/       # Data access layer
│       ├── middlewares/        # Cross-cutting concerns
│       └── utils/              # Pure utility functions
│
├── tests/
│   ├── conftest.py
│   ├── factories.py            # Test data factories (factory_boy/faker)
│   ├── unit/
│   ├── integration/
│   └── e2e/
│
├── scripts/                    # One-off scripts, migrations
├── locales/                    # i18n translation files (if applicable)
│   ├── en/
│   ├── uz/
│   └── ru/
│
└── docker/
    ├── Dockerfile
    ├── Dockerfile.dev
    └── docker-compose.yml
```

**Monorepo / multi-service structure:**

```
monorepo-root/
├── services/
│   ├── service-a/              # Own src/, tests/, Dockerfile, pyproject.toml
│   └── service-b/
├── packages/                   # Shared libraries
│   └── shared-utils/
├── infra/                      # Terraform, Pulumi
├── docs/                       # Cross-service docs
├── .github/
│   └── CODEOWNERS              # Per-service ownership
└── Makefile                    # Top-level orchestration
```

### 1.2 First-File Rules `[REQUIRED]`

Create these files FIRST, in order:

1. `.gitignore` — prevent accidental secret/cache/binary commits.
2. Config file (`pyproject.toml` / `package.json`) — dependencies, tooling.
3. `config.py` — centralize ALL configuration with validation.
4. `exceptions.py` — custom exception hierarchy BEFORE business logic.
5. `README.md` — what, why, how to setup, how to run.
6. `.env.example` — every env var with description, no values.
7. `.project-mode` — declare `prototype` or `production`.

### 1.3 Dependency Management `[CRITICAL]`

```
RULE: Never install packages globally. Always use project-level virtual environments.
RULE: Pin production dependencies to compatible ranges (^3.4.1 or ~=3.4.1).
RULE: Separate production and development dependencies.
RULE: Lock files MUST be committed to version control.
RULE: Never use wildcard (*) version specifiers for production dependencies.
RULE: Configure automated dependency updates for production projects.
```

**Python:** Use `poetry` or `uv`. Never raw `pip install`.
**Node.js:** Use `npm` with `package-lock.json` or `pnpm`.

**Automated dependency updates:**
```yaml
# .github/dependabot.yml
version: 2
updates:
  - package-ecosystem: "pip"
    directory: "/"
    schedule:
      interval: "weekly"
    labels: ["dependencies"]
    open-pull-requests-limit: 10
  - package-ecosystem: "npm"    # If using Node.js
    directory: "/"
    schedule:
      interval: "weekly"
  - package-ecosystem: "docker"
    directory: "/docker"
    schedule:
      interval: "monthly"
```

---

## SECTION 2: ARCHITECTURE RULES

### 2.1 Layered Architecture `[REQUIRED]`

Data flows in ONE direction through 4 layers:

```
Handlers → Services → Core → Repositories
```

This 4-layer chain IS the expected call path for any request. The layers define
**logical separation of concerns**, not a depth restriction.

| Layer | Responsibility | Allowed Dependencies | Forbidden |
|-------|---------------|---------------------|-----------|
| **Handlers** | Parse input, validate shape, call services, format response | Services, Models, Types | Direct DB, business logic, file I/O |
| **Services** | Orchestrate operations, coordinate repos and core | Core, Repositories, Models | Direct DB queries, HTTP parsing |
| **Core** | Pure business logic, domain rules, calculations | Models, Types, Constants | I/O of any kind, framework imports |
| **Repositories** | Data access, CRUD, query building | Models, DB session | Business logic, HTTP, formatting |
| **Models** | Data structures, validation, serialization | Types, Constants | Everything else |
| **Utils** | Pure helper functions (no side effects) | Standard library only | I/O, DB, network, framework |
| **Middlewares** | Cross-cutting concerns | Config, Types | Business logic |

### 2.2 Anti-God-File Rule `[REQUIRED]`

```
RULE: No single source file should exceed ~300 lines of logic. Evaluate whether it has
      multiple responsibilities. If yes, split. If cohesive and readable, document why it's large.
RULE: Each file handles exactly ONE domain concept.
```

This limit does NOT apply to: test files (~500), config files, documentation, generated code, migrations.

### 2.3 Anti-Spaghetti-Code Rule `[REQUIRED]`

```
RULE: No circular imports between modules.
RULE: No function should have more than 5 parameters for domain logic.
      For constructors with many dependencies, use the Dependencies pattern (Section 2.4).
RULE: No nested callbacks deeper than 2 levels.
RULE: Control flow must be linear — use guard clauses (early returns) instead of deep nesting.
RULE: Maximum nesting depth in any function body: 3 levels of indentation.
```

### 2.4 Dependency Injection `[REQUIRED]`

```
RULE: Services and repositories MUST receive stateful dependencies (DB sessions, HTTP clients,
      caches, external service clients) via constructor injection.
RULE: Never instantiate stateful dependencies inside the class that uses them.
```

**Configuration is NOT a stateful dependency.** The `config` singleton (Section 6.1) is
**always imported directly**, never injected. Rationale:

- Config is **immutable after startup** — it reads env vars once and never changes.
- Config has **no state** (no connections, no sessions, no handles).
- Injecting config adds boilerplate without benefit.
- For testing: use `monkeypatch.setenv()` before importing config, or parameterize
  the specific value (e.g., pass `timeout` as a parameter instead of injecting all of config).

```python
# CORRECT: Config imported directly
from bot.config import config

class StoryService:
    def __init__(self, db: AsyncSession, ig_client: InstagramClient) -> None:
        self._db = db
        self._ig_client = ig_client
        # Config accessed directly — this is the standard pattern
        self._timeout = config.api_timeout_seconds
```

**The Dependencies pattern** — when a constructor needs 6+ stateful dependencies:

```python
@dataclass(frozen=True, slots=True)
class ServiceDeps:
    """Container for service-layer stateful dependencies."""
    db: AsyncSession
    cache: RedisClient
    ig_client: InstagramClient
    tg_userbot: TelegramUserbot
    notifier: NotificationService

class StoryService:
    def __init__(self, deps: ServiceDeps) -> None:
        self._deps = deps
```

### 2.5 Module Boundary Rules `[REQUIRED]`

```
RULE: Each module exposes a PUBLIC API via __init__.py using __all__.
RULE: External code imports ONLY from the module's public API.
RULE: Cross-module communication through interfaces (Protocol/ABC), not concrete classes.
```

### 2.6 Event-Driven and Message Queue Patterns `[REQUIRED]`

For bot, webhook, and multi-service applications:

```
RULE: Webhook/callback handlers MUST be idempotent — receiving the same event twice
      must not cause duplicate side effects. Use idempotency keys or dedup checks.
RULE: Background workers must be restartable — pending tasks persisted to a durable store
      (database or queue), never held only in memory (asyncio.sleep or in-memory dicts).
RULE: When using message queues, handle: at-least-once delivery, poison messages
      (dead-letter after N retries), and graceful consumer shutdown.
```

### 2.7 Database Transaction and Concurrency Rules

**Data integrity rules** `[CRITICAL]`:
```
RULE: Never hold database locks across network calls (API requests, message sends).
RULE: Define clear transaction boundaries — each service method that modifies data
      operates within a single transaction.
RULE: Always handle race conditions for unique constraints — catch IntegrityError
      and handle duplicate key violations gracefully.
RULE: Set statement_timeout on database connections to prevent runaway queries.
```

**Concurrency patterns** `[RECOMMENDED]` (apply when the domain requires concurrent writes):
```
RULE: Use optimistic locking (version column) for data that multiple users might edit.
RULE: Use SELECT ... FOR UPDATE (pessimistic locking) only for critical sections
      (e.g., account balance deductions) where optimistic locking is insufficient.
```

**Transaction boundary example:**
```python
# FORBIDDEN: Network call inside transaction
async def process_order(order_id: int) -> None:
    async with db.begin():
        order = await repo.get_order(order_id)
        await payment_api.charge(order)       # Network call holds DB lock!
        await repo.mark_paid(order_id)

# REQUIRED: Network calls outside transaction
async def process_order(order_id: int) -> None:
    order = await repo.get_order(order_id)
    result = await payment_api.charge(order)   # Outside transaction
    if result.is_success:
        async with db.begin():
            await repo.mark_paid(order_id, ref=result.ref)
```

### 2.8 Feature Flags `[RECOMMENDED]`

```
RULE: Use feature flags for gradual rollout of new features and safe experimentation.
RULE: Feature flags are stored in config (simple projects) or a dedicated service
      (LaunchDarkly, Unleash, GrowthBook) for complex projects.
RULE: Every feature flag has: a name, description, default value, and planned removal date.
RULE: Clean up stale feature flags — remove flags for features that have been fully launched.
RULE: Feature flags MUST NOT change code paths in core/ — they belong in handlers/ or services/.
```

**Simple config-based feature flags:**
```python
# config.py
class AppConfig(BaseSettings):
    # Feature flags (prefix with ff_ for discoverability)
    ff_instagram_highlights: bool = False
    ff_telegram_story_download: bool = True
    ff_premium_tier: bool = False

# Usage in handler
if config.ff_instagram_highlights:
    router.include_router(highlights_router)
```

---

## SECTION 3: CODE QUALITY STANDARDS

### 3.1 Naming Conventions `[REQUIRED]`

```
RULE: Names must be descriptive and unambiguous. Single-letter variables only for:
      i/j/k (short loops ≤5 lines), x/y (coordinates), e (except), _ (unused).
RULE: Booleans: is_, has_, can_, should_, was_, will_ prefix.
RULE: Data-returning functions: get_ prefix or noun. Action functions: verb prefix.
RULE: Private: _underscore. Constants: UPPER_SNAKE. Classes: PascalCase. Functions: snake_case.
RULE: Avoid abbreviations except: db, id, url, http, api, config, msg, ctx, req, res.
```

### 3.2 Function Design `[REQUIRED]`

```
RULE: Every function does ONE thing. If you need "and" to describe it, split it.
RULE: Guideline: ~50 lines, ~5 params. Exceeding OK when cohesive.
      (In prototype mode: return types are recommended but not required — see Appendix E.)
RULE: Max nesting: 3 levels. Use guard clauses.
RULE: COMMAND (action, returns None) or QUERY (data, no side effects). Document exceptions.
```

### 3.3 Type Safety `[REQUIRED]`

```
RULE: Every function signature MUST have full type annotations (params AND return type).
      Exception in prototype mode: return types may be omitted for rapid iteration.
RULE: Use specific types: list[str] not list, dict[str, int] not dict.
RULE: Use TypeAlias, TypedDict, Protocol, Final, Literal for complex/shared types.
```

**`Any` and `# type: ignore` protocol:**
```
TIER 1 (preferred): Use proper types, generics, Protocol, overload, TypeVar.

TIER 2 (acceptable): Third-party library lacks stubs or has incorrect stubs.
    result = untyped_function(args)  # type: ignore[no-untyped-call]  -- instagrapi lacks stubs

TIER 3 (acceptable with TODO): Temporary workaround.
    data: Any = legacy_api.get()  # TODO(#123): Type when we replace legacy_api

FORBIDDEN:
  - Bare `# type: ignore` without error code.
  - `Any` without explaining inline comment.
  - Blanket `# type: ignore` on entire files.
  - `# noqa` on entire files or broad rule sets to make code "pass."
```

### 3.4 Complexity Control `[RECOMMENDED]`

```
GUIDELINE: Cyclomatic complexity ≤10 per function. Not a hard wall.
RULE: Replace conditionals with named booleans or functions.
RULE: Replace if/elif chains (>4 branches) with strategy/dispatch.
RULE: DRY — 3+ lines appearing 2+ places → extract into function.
```

### 3.5 Timezone Handling `[REQUIRED]`

```
RULE: Always use timezone-aware datetimes. Never use naive datetimes.
RULE: Store all timestamps in UTC. Convert to local time only at the presentation layer.
RULE: Use datetime.now(tz=datetime.UTC) not datetime.utcnow() (deprecated in 3.12).
RULE: This is enforced by the DTZ ruff rule in Section 15.
```

---

## SECTION 4: ERROR HANDLING

### 4.1 Exception Hierarchy `[CRITICAL]`

Every project MUST define a custom exception hierarchy. Names MUST NOT shadow Python builtins
(enforced by the `A` / flake8-builtins ruff rule):

```python
# exceptions.py — Python projects
class AppError(Exception):
    """Base exception. All custom exceptions inherit from this."""
    def __init__(self, message: str, *, context: dict[str, object] | None = None) -> None:
        super().__init__(message)
        self.context = context or {}

class ValidationError(AppError): ...
class NotFoundError(AppError): ...
class DuplicateError(AppError): ...
class PermissionDeniedError(AppError): ...
class ExternalServiceError(AppError): ...
class DatabaseError(AppError): ...
class FileSystemError(AppError): ...
class RateLimitError(ExternalServiceError): ...
class OperationTimeoutError(ExternalServiceError): ...  # NOT TimeoutError — never shadow builtins
class ConfigurationError(AppError): ...
```

```typescript
// errors.ts — TypeScript/Node.js projects
export class AppError extends Error {
  public readonly code: string;
  public readonly context: Record<string, unknown>;

  constructor(message: string, code: string, context: Record<string, unknown> = {}) {
    super(message);
    this.name = this.constructor.name;
    this.code = code;
    this.context = context;
    Error.captureStackTrace?.(this, this.constructor);
  }
}

export class ValidationError extends AppError {
  constructor(message: string, context?: Record<string, unknown>) {
    super(message, 'VALIDATION_ERROR', context);
  }
}

export class NotFoundError extends AppError {
  constructor(resource: string, id: string | number) {
    super(`${resource} not found: ${id}`, 'NOT_FOUND', { resource, id });
  }
}

export class ExternalServiceError extends AppError {
  constructor(service: string, message: string, context?: Record<string, unknown>) {
    super(`${service}: ${message}`, 'EXTERNAL_SERVICE_ERROR', { service, ...context });
  }
}
```

### 4.2 Error Handling Rules `[CRITICAL]`

```
RULE: NEVER use bare `except:` or `except Exception: pass`.
RULE: contextlib.suppress() only for specific expected exceptions:
      contextlib.suppress(FileNotFoundError) — OK.
      contextlib.suppress(Exception) — FORBIDDEN.
RULE: Catch the MOST SPECIFIC exception possible.
RULE: Every except block must: (a) handle and continue validly, (b) log + re-raise, or
      (c) translate to domain exception.
RULE: ALWAYS use context managers for resource cleanup.
RULE: Error messages: WHAT failed, WHY, and WHAT can be done about it.
```

### 4.3 Resource Cleanup `[CRITICAL]`

```
RULE: Every resource (file, connection, session, lock, temp file) MUST be closed via
      context manager or finally block.
RULE: Temp files via tempfile module with automatic cleanup.
RULE: DB sessions scoped to request/operation lifecycle.
RULE: Network connections MUST have timeouts (connect + read).
```

### 4.4 Async Error Handling `[CRITICAL]`

```
RULE: NEVER catch asyncio.CancelledError without re-raising after cleanup.
RULE: asyncio.create_task() MUST have add_done_callback or try/except inside the task.
RULE: Background loops MUST have shutdown signals — no bare while True.
RULE: Never: time.sleep(), requests.get(), input() in async code or server apps.
```

---

## SECTION 5: SECURITY

### 5.1 Secrets Management `[CRITICAL]`

```
RULE: NEVER commit secrets to version control.
RULE: Secrets loaded from env vars via config.py with validation.
RULE: .env in .gitignore. .env.example has names + descriptions, no values.
RULE: Session, DB, log files in .gitignore.
RULE: Never log or include secrets in error messages.
```

**Secret managers by environment:**

| Environment | Tool |
|-------------|------|
| Development | `.env` (gitignored) |
| CI/CD | GitHub Secrets, GitLab CI Variables |
| Production (cloud) | AWS Secrets Manager, GCP Secret Manager, HashiCorp Vault |
| Production (self-hosted) | HashiCorp Vault, SOPS |

**Proactive secret rotation policy** `[RECOMMENDED]`:
```
RULE: API keys and tokens: rotate every 90 days.
RULE: Database passwords: rotate every 180 days.
RULE: If a secret is leaked (committed to git, logged, etc.): rotate IMMEDIATELY.
RULE: Document rotation procedure in docs/deployment.md.
```

**AI secret redaction protocol:**
If a user pastes an API key, password, or token in chat:
1. Do NOT echo it back.
2. Inform user a potential secret was detected.
3. Recommend rotating immediately.
4. Reference as `<REDACTED>` or `${ENV_VAR_NAME}` going forward.

### 5.2 Input Validation `[CRITICAL]`

```
RULE: ALL external input is untrusted.
RULE: Validate at the BOUNDARY (handler layer) before passing to services.
RULE: Sanitize file names — NEVER use user strings directly in file paths.
RULE: Validate URLs — check scheme (http/https only).
RULE: Set max lengths for strings, max sizes for uploads.
```

**Path traversal prevention:**
```python
import re
from pathlib import Path

def sanitize_filename(raw: str) -> str:
    sanitized = re.sub(r'[^\w\-.]', '_', raw).strip('.')
    if not sanitized:
        raise ValidationError("Filename empty after sanitization")
    return sanitized

def safe_path(base_dir: Path, filename: str) -> Path:
    safe = sanitize_filename(filename)
    full = (base_dir / safe).resolve()
    if not full.is_relative_to(base_dir.resolve()):
        raise ValidationError("Path traversal attempt")
    return full
```

### 5.3 Database Security `[CRITICAL]`

```
RULE: NEVER construct SQL with string concatenation or f-strings.
RULE: ALWAYS use parameterized queries or ORM.
RULE: DB credentials NEVER hardcoded.
RULE: LIMIT on all user-facing queries.
```

### 5.4 Authentication and Authorization `[REQUIRED]` (when applicable)

```
RULE: Use established protocols (JWT, OAuth2, session cookies). Never roll your own auth crypto.
RULE: Passwords: hash with bcrypt/argon2, never MD5/SHA1.
RULE: JWT: set short expiry (15-60 min), use refresh tokens. Validate: signature, expiry, issuer, audience.
RULE: Session tokens: httpOnly, Secure, SameSite cookies. Never store in localStorage.
RULE: Implement rate limiting on auth endpoints (login, register, password reset).
RULE: Log auth failures with: timestamp, IP, user identifier (but NOT the password attempt).
```

### 5.5 Web Security `[REQUIRED]` (for HTTP APIs and web apps)

```
RULE: Configure CORS with explicit allowed origins. Never use Access-Control-Allow-Origin: *.
RULE: Implement CSRF protection for state-changing requests (POST/PUT/DELETE) with cookie-based auth.
RULE: Set security headers: Content-Security-Policy, X-Content-Type-Options,
      Strict-Transport-Security, X-Frame-Options.
RULE: Validate Content-Type on incoming requests.
```

### 5.6 Dependency Security `[REQUIRED]`

```
RULE: Python: run `pip-audit` or `safety check` in CI.
RULE: Node.js: run `npm audit` in CI. Use `overrides` for transitive vulnerability fixes.
RULE: Docker: scan images with Trivy or Snyk in CI pipeline.
RULE: Monitor for CVEs in critical dependencies (subscribe to security advisories).
```

**License compliance** `[RECOMMENDED]`:
```
RULE: Audit dependency licenses before adding. Avoid GPL-licensed dependencies in proprietary code.
RULE: Use `pip-licenses` (Python) or `license-checker` (Node.js) to generate license reports.
RULE: Document license compatibility policy in docs/conventions.md.
```

### 5.7 Legal and Compliance `[RECOMMENDED]`

```
RULE: If processing personal data, document: what you collect, retention period, deletion process.
RULE: If downloading from third-party platforms, include ToS acknowledgment in README and /help.
RULE: Maintain SECURITY.md with responsible disclosure instructions.
```

**SECURITY.md template:**
```markdown
# Security Policy

## Reporting a Vulnerability
Email: security@your-domain.com
Do NOT open a public GitHub issue for security vulnerabilities.
Response within 48 hours.

## Supported Versions
| Version | Supported |
|---------|-----------|
| 1.x     | ✅        |
```

---

## SECTION 6: CONFIGURATION MANAGEMENT

### 6.1 Centralized Configuration `[CRITICAL]`

```
RULE: ALL configurable values live in config.py (or config/ module).
RULE: ZERO hardcoded operational values in business logic (see Golden Rule 5).
RULE: Every config value has a sensible default OR raises a clear error if missing.
RULE: Config validated at startup, NOT at first use.
RULE: Use Pydantic Settings (or equivalent) for type-safe validation.
```

**Config is always imported directly.** It is immutable after startup, has no state
(no connections/handles), and is the ONE permitted global import. For testing,
use `monkeypatch.setenv()` or pass the specific needed value as a function parameter.

```python
# config.py
from pydantic_settings import BaseSettings

class AppConfig(BaseSettings):
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "forbid"}

    # --- Application ---
    app_name: str = "my-app"
    debug: bool = False
    log_level: str = "INFO"

    # --- Database ---
    database_url: str
    database_pool_size: int = 5

    # --- External APIs ---
    api_key: str
    api_timeout_seconds: int = 30
    api_max_retries: int = 3

    # --- File Storage ---
    downloads_dir: str = "downloads"
    max_file_size_bytes: int = 50 * 1024 * 1024

    # --- Background Tasks ---
    story_check_interval_seconds: int = 3600
    cleanup_interval_seconds: int = 86400

    # --- Rate Limiting ---
    rate_limit_per_minute: int = 30

    # --- Feature Flags ---
    ff_instagram_highlights: bool = False
    ff_premium_tier: bool = False

# Singleton — instantiated once at startup, never mutated
config = AppConfig()
```

### 6.2 Constants vs Configuration `[REQUIRED]`

| Category | Where | Examples |
|----------|-------|---------|
| **Constants** (immutable, same everywhere) | `constants.py` | Enum values, file extensions, HTTP user agent, max filename length |
| **Configuration** (varies per environment) | `config.py` | DB URL, API keys, timeouts, rate limits, feature flags, polling intervals |
| **Inline values** (protocol/math/framework) | Inline in code | `404`, `"utf-8"`, `math.pi`, `__name__` |

---

## SECTION 7: LOGGING AND OBSERVABILITY

### 7.1 Structured Logging `[REQUIRED]`

```
RULE: Use structured logging with key-value pairs.
RULE: Use appropriate log levels (DEBUG/INFO/WARNING/ERROR/CRITICAL).
RULE: Never log sensitive data.
RULE: Use logger = logging.getLogger(__name__) per module.
```

**Use `structlog` for production Python projects** `[RECOMMENDED]`:
```python
import structlog

structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.dev.ConsoleRenderer()          # Development
        # structlog.processors.JSONRenderer()    # Production
    ],
    wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
)

logger = structlog.get_logger()

async def download_media(url: str, user_id: int) -> DownloadResult:
    log = logger.bind(url=url, user_id=user_id)
    log.info("download_started")
    try:
        result = await _perform_download(url)
        log.info("download_completed", file_size=result.file_size)
        return result
    except Exception:
        log.exception("download_failed")
        raise
```

### 7.2 Health Checks `[REQUIRED]`

Long-running applications (bots, servers, workers) MUST implement health checks.

```python
# health.py — Example health check implementation
import asyncio
from dataclasses import dataclass

@dataclass
class HealthStatus:
    healthy: bool
    checks: dict[str, bool]
    details: dict[str, str]

async def check_health(
    db: AsyncSession,
    background_tasks: dict[str, asyncio.Task[object]],
) -> HealthStatus:
    """Check application health: DB connectivity and background task liveness."""
    checks: dict[str, bool] = {}
    details: dict[str, str] = {}

    # Database connectivity
    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception as exc:
        checks["database"] = False
        details["database"] = str(exc)

    # Background tasks alive
    for name, task in background_tasks.items():
        is_alive = not task.done()
        checks[f"task_{name}"] = is_alive
        if not is_alive:
            exc = task.exception() if not task.cancelled() else None
            details[f"task_{name}"] = f"Dead: {exc}" if exc else "Cancelled"

    return HealthStatus(
        healthy=all(checks.values()),
        checks=checks,
        details=details,
    )
```

```
RULE: Health checks verify: app is running, DB reachable, critical background tasks alive.
RULE: If a critical background task dies, auto-restart it or shut down with CRITICAL log.
RULE: Startup logs all loaded config (secrets masked).
```

### 7.3 Error Tracking `[RECOMMENDED]`

```
RULE: Use Sentry (or equivalent: Rollbar, Bugsnag) for production error tracking.
RULE: Configure: environment tag, release version, user context (ID only, no PII).
RULE: Set up alerting for new/spiking errors.
```

```python
# Sentry setup example
import sentry_sdk
sentry_sdk.init(
    dsn=config.sentry_dsn,
    environment=config.environment,
    release=config.app_version,
    traces_sample_rate=0.1,          # 10% of transactions traced
    profiles_sample_rate=0.1,
)
```

### 7.4 Distributed Tracing `[RECOMMENDED]` (multi-service only)

```
RULE: Use OpenTelemetry for distributed tracing across services.
RULE: Propagate trace context (traceparent header) across service boundaries.
RULE: Instrument: HTTP clients, database queries, message queue producers/consumers.
RULE: Export to: Jaeger, Zipkin, Grafana Tempo, or cloud-native APM.
```

### 7.5 Metrics and SLIs `[RECOMMENDED]`

```
RULE: Define SLIs (Service Level Indicators) for critical operations:
      - Availability: % of requests that succeed (non-5xx).
      - Latency: p50, p95, p99 response times.
      - Error rate: % of requests that return errors.
RULE: Set SLOs (Service Level Objectives) as targets:
      - Example: 99.5% availability, p95 latency < 500ms.
RULE: Track error budget: if SLO is 99.5%, error budget is 0.5%.
      When error budget is exhausted, freeze feature work and focus on reliability.
RULE: Export metrics via Prometheus format or cloud-native monitoring (CloudWatch, GCP Monitoring).
```

---

## SECTION 8: TESTING

### 8.1 Test Requirements `[REQUIRED]`

```
RULE: Every public function in core/ and services/ has at least one unit test.
RULE: Every handler has at least one integration test.
RULE: Tests are NOT optional in production mode.
RULE: Naming: test_<module>.py, test_<function>_<scenario>_<expected>.
RULE: Deterministic — no flaky tests, no time-dependent assertions.
RULE: Independent — no test depends on another's state.
RULE: Mock external services in unit tests.
```

### 8.2 Test Structure: Arrange-Act-Assert `[REQUIRED]`

```python
async def test_download_media_valid_url_returns_file():
    # Arrange
    mock_client = MockHttpClient(response_size=1024)
    service = MediaService(client=mock_client)

    # Act
    result = await service.download("https://example.com/video.mp4")

    # Assert
    assert result.file_size == 1024
    assert result.file_path.endswith(".mp4")
```

### 8.3 Test Data Factories `[RECOMMENDED]`

```
RULE: Use factory_boy (Python) or fishery for test data generation.
RULE: Use Faker for realistic random data.
RULE: Never hardcode test data that could be generated — reduces brittleness.
```

```python
# tests/factories.py
import factory
from faker import Faker
from bot.models.user import User

fake = Faker()

class UserFactory(factory.Factory):
    class Meta:
        model = User

    telegram_id = factory.LazyFunction(lambda: fake.random_int(min=100000))
    username = factory.LazyFunction(fake.user_name)
    is_premium = False
    created_at = factory.LazyFunction(lambda: datetime.now(tz=datetime.UTC))

# Usage in tests
user = UserFactory()                       # Defaults
premium_user = UserFactory(is_premium=True) # Override specific fields
```

### 8.4 Advanced Testing `[RECOMMENDED]`

```
RULE: Property-based testing (Hypothesis for Python, fast-check for JS/TS) for pure
      business logic in core/. Generate thousands of random inputs to find edge cases.
RULE: Mutation testing (mutmut for Python) for critical business logic to verify tests
      catch actual bugs, not just execute code paths.
```

```python
from hypothesis import given, strategies as st

@given(amount=st.integers(min_value=0, max_value=1_000_000))
def test_calculate_fee_never_negative(amount: int):
    fee = calculate_transaction_fee(amount)
    assert fee >= 0
```

### 8.5 Coverage and Quality `[RECOMMENDED]`

```
GUIDELINE: ~80% coverage as a visibility target, NOT a pass/fail gate.
RULE: Critical modules (core/, security, payments): aim for ~95%.
RULE: Utils, adapters: ~70% is acceptable.
RULE: Focus on meaningful assertions. A test without assertions is worse than no test.
```

### 8.6 Flaky Test Protocol `[REQUIRED]`

```
RULE: If a test fails intermittently:
      1. Mark it with @pytest.mark.flaky(reason="...") or quarantine it.
      2. Open a tracking issue immediately.
      3. Fix within 1 sprint / 2 weeks. If not fixable, delete and rewrite.
RULE: Never retry flaky tests automatically without tracking them.
RULE: A quarantined test is better than a deleted test — it preserves intent.
```

### 8.7 Test Anti-Patterns `[REQUIRED]`

```
FORBIDDEN: Tests with no assertions or only `assert True`.
FORBIDDEN: Tests that depend on execution order.
FORBIDDEN: Tests with hardcoded sleep() for timing.
FORBIDDEN: Using production .env in tests.
FORBIDDEN: One-off scripts in project root as substitute for proper tests.
FORBIDDEN: @pytest.mark.skip without a tracking issue and planned fix date.
```

### 8.8 Frontend Testing `[REQUIRED]` (when project has frontend)

```
RULE: Component tests with Testing Library (@testing-library/react or @testing-library/vue).
      Test behavior, not implementation details. Query by role/label, not CSS selectors.
RULE: Unit test runner: Vitest (preferred) or Jest.
RULE: E2E tests with Playwright (preferred) or Cypress for critical user flows.
RULE: Visual regression tests (Playwright screenshots or Chromatic) for UI-heavy projects.
RULE: Test coverage for components: aim for ~70% of interactive components.
```

```typescript
// UserProfile.test.tsx — React example
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { UserProfile } from './UserProfile';

test('displays username and handles edit click', async () => {
  const onEdit = vi.fn();
  render(<UserProfile username="john_doe" onEdit={onEdit} />);

  expect(screen.getByText('john_doe')).toBeInTheDocument();

  await userEvent.click(screen.getByRole('button', { name: /edit/i }));
  expect(onEdit).toHaveBeenCalledOnce();
});
```

---

## SECTION 9: DOCUMENTATION

### 9.1 Code Documentation `[REQUIRED]`

```
RULE: Every module has a module-level docstring.
RULE: Every public class and function has a docstring (Google style):
      summary, Args, Returns, Raises.
RULE: Complex algorithms: inline comments explaining WHY.
RULE: TODO: include author, date, issue number. HACK: explain why and when to remove.
```

### 9.2 README Requirements `[REQUIRED]`

```
# Project Name                    — What + why
## Features                       — Key capabilities
## Prerequisites                  — Software + versions
## Quick Start                    — Clone → install → configure → run
## Development
  ### Setup / Tests / Code Quality
## Architecture                   — Overview (link to docs/architecture.md)
## Deployment                     — Link to docs/deployment.md
## Contributing                   — Branches, commits, PRs
## Legal / Terms of Service       — Third-party API compliance
## License
```

### 9.3 Project Context Files `[RECOMMENDED]`

Maintain these in `docs/` to give AI assistants and new team members maximum context:

**`docs/architecture.md`** — System design, component relationships, data flow:
```markdown
# Architecture

## System Overview
[Diagram: component relationships, data flow]

## Key Components
- **Bot Layer (aiogram)**: Handles Telegram updates, routes commands.
- **Service Layer**: Business logic orchestration, external API calls.
- **Repository Layer**: Database access, query building.
- **Background Workers**: Story monitoring, cleanup tasks.

## Data Flow
1. User sends message → aiogram handler parses it
2. Handler calls service → service calls repository
3. Repository returns data → service processes → handler responds

## External Dependencies
- Instagram API (via instagrapi) — session-based, rate-limited
- Telegram MTProto (via Telethon) — for story access
- PostgreSQL — primary data store
- Redis — caching, rate limiting
```

**`docs/conventions.md`** — Project-specific patterns beyond this roadmap:
```markdown
# Conventions

## Error Handling
- All Instagram API errors are wrapped in `ExternalServiceError`
- Telegram RetryAfter is handled by middleware, not individual handlers

## Naming
- Instagram-related: prefix with `ig_` (ig_session, ig_client)
- Telegram userbot: prefix with `tg_` (tg_userbot, tg_session)

## License Policy
- No GPL dependencies. MIT/BSD/Apache only.
```

**`docs/decisions.md`** — Architecture Decision Records:
```markdown
# Architecture Decisions

## ADR-001: Use instagrapi over instaloader
**Date:** 2026-08-03
**Status:** Accepted
**Context:** Need to access Instagram DMs and private API features.
**Decision:** Use instagrapi for full private API access.
**Consequences:** Risk of account bans. Must implement session rotation and rate limiting.
**Alternatives considered:** instaloader (read-only, no DM), Selenium (too resource-heavy).

## ADR-002: SQLite for MVP, PostgreSQL for production
...
```

**`docs/glossary.md`** — Domain terminology:
```markdown
# Glossary

| Term | Definition |
|------|-----------|
| Pairing | Linking a user's Instagram account to their Telegram account |
| Story Monitor | Background task that checks for new Instagram stories |
| file_id | Telegram's internal file identifier for uploaded media |
```

**`docs/api_contracts.md`** — API shapes and error codes (if applicable):
```markdown
# API Contracts

## Bot Commands
| Command | Description | Response |
|---------|-------------|----------|
| /start | Welcome message | Text + inline keyboard |
| /link_instagram | Start pairing flow | Pairing code |
| /help | Usage instructions | Text |

## Error Codes (used in error responses)
| Code | Description |
|------|-------------|
| MEDIA_TOO_LARGE | File exceeds size limit |
| PLATFORM_UNAVAILABLE | Instagram/Telegram API unreachable |
```

### 9.4 Changelog and Versioning `[REQUIRED]`

```
RULE: CHANGELOG.md in "Keep a Changelog" format (https://keepachangelog.com).
RULE: Update BEFORE every commit.
RULE: Categories: Added, Changed, Deprecated, Removed, Fixed, Security.
RULE: Semantic Versioning (https://semver.org): MAJOR.MINOR.PATCH.
RULE: Git tags for releases: v1.2.0. Push: git push origin v1.2.0.
RULE: Pre-releases: v1.2.0-beta.1, v1.2.0-rc.1.
```

**Monorepo versioning:**
```
RULE: Each service is versioned independently: service-a-v1.2.0, service-b-v3.0.1.
RULE: Each service has its own CHANGELOG.md.
RULE: Shared packages follow their own version: shared-utils-v0.5.0.
```

### 9.5 Internationalization (i18n) `[RECOMMENDED]`

```
RULE: Never hardcode user-facing strings. Extract to locale files.
RULE: Locale structure: locales/{lang_code}/messages.json or .po/.mo files.
RULE: Default locale must be complete. Other locales can be partial (fall back to default).
RULE: For Telegram bots: store user's preferred language in DB, send messages in their language.
```

```python
# Simple i18n for bot projects
import json
from pathlib import Path

_translations: dict[str, dict[str, str]] = {}

def load_translations(locales_dir: Path) -> None:
    for locale_dir in locales_dir.iterdir():
        if locale_dir.is_dir():
            msg_file = locale_dir / "messages.json"
            if msg_file.exists():
                _translations[locale_dir.name] = json.loads(msg_file.read_text())

def t(key: str, lang: str = "en", **kwargs: object) -> str:
    """Get translated string. Falls back to English."""
    template = _translations.get(lang, {}).get(key) or _translations["en"][key]
    return template.format(**kwargs)
```

---

## SECTION 10: GIT WORKFLOW

### 10.1 Commit Standards `[REQUIRED]`

```
RULE: Conventional Commits: <type>(<scope>): <description>
RULE: Types: feat, fix, refactor, docs, test, chore, perf, ci, build, style
RULE: Imperative mood. Max 72 chars subject. Body explains WHY.
RULE: Atomic commits — one logical change per commit.
RULE: Never commit: commented-out code, debug prints, TODO hacks, generated files.
```

### 10.2 Branch Strategy `[REQUIRED]`

```
RULE: main/master always deployable.
RULE: feat/<desc>, fix/<desc>, refactor/<desc>.
```

### 10.3 .gitignore Completeness `[CRITICAL]`

```gitignore
# Language
__pycache__/
*.py[cod]
node_modules/
.next/
dist/
build/

# Secrets
.env
.env.*
!.env.example
*.session
*.pickle
*.key
*.pem

# IDE
.idea/
.vscode/settings.json
.cursor/
*.swp

# Build
build/
dist/
*.egg-info/

# Venv
.venv/
venv/

# Analysis
.coverage
htmlcov/
.pytest_cache/
.mypy_cache/
.ruff_cache/

# Data
*.db
*.sqlite*
downloads/
media/
temp/
tmp/
logs/
*.log

# OS
.DS_Store
Thumbs.db
```

### 10.4 Code Ownership `[RECOMMENDED]`

```
# .github/CODEOWNERS
# Default owner for everything
*                       @team-lead

# Service-specific
/services/bot/          @bot-team
/services/api/          @api-team
/infra/                 @devops-team

# Security-sensitive — require security team review
SECURITY.md             @security-team
**/auth/                @security-team
**/config.py            @security-team @team-lead
```

---

## SECTION 11: AI-SPECIFIC RULES AND PROTOCOLS

### 11.1 Pre-Commit Self-Review `[REQUIRED]`

**Tiered by change size:**

**ALL changes:**
```
□ Function signatures fully typed?
□ Exceptions caught specifically?
□ No hardcoded secrets?
□ No stub functions (pass/TODO/...)?
```

**Medium+ (new features, refactors):**
```
□ File has single responsibility?
□ No code duplication?
□ Resources cleaned up via context managers?
□ Tests exist?
□ CHANGELOG updated?
```

**Large (new modules, architecture):**
```
□ Follows layered architecture?
□ Dependencies injected?
□ No circular dependencies?
□ Public functions documented?
□ Integration tests exist?
```

### 11.2 AI Code Generation Rules `[CRITICAL]`

```
RULE: Never generate stubs without flagging them. Every pass/TODO/... must be highlighted.
RULE: Never leave functions without return type annotation.
RULE: Never mix sync/async incorrectly.
RULE: Never generate known anti-patterns (N+1, silent exception swallowing).
RULE: Always include error handling for I/O, network, parsing operations.
RULE: Always use context managers for resources.
RULE: When modifying code, preserve unrelated comments, docstrings, type hints.
RULE: When adding features, add corresponding tests.
RULE: When fixing bugs, add test reproducing the bug.
```

### 11.3 ABSOLUTE PROHIBITION: Test and Linter Circumvention `[CRITICAL]`

This is the single most dangerous AI behavior pattern. These actions are **absolutely
forbidden under all circumstances**, regardless of project mode:

```
FORBIDDEN: Weakening an assertion to make a test pass.
           (e.g., changing `assert result == 42` to `assert result is not None`
           or `assert isinstance(result, int)` when the test was checking a specific value)

FORBIDDEN: Deleting or commenting out a failing test instead of fixing the code.

FORBIDDEN: Adding @pytest.mark.skip or @unittest.skip to a failing test without:
           (a) an inline comment explaining WHY
           (b) a tracking issue number
           (c) a planned fix date

FORBIDDEN: Adding blanket `# type: ignore` or `# noqa` to suppress type/lint errors
           instead of fixing the underlying code issue.

FORBIDDEN: Modifying test fixtures or mocks to produce artificially passing results
           that don't reflect real behavior.

FORBIDDEN: Reducing test coverage by removing test cases to meet a coverage threshold.

FORBIDDEN: Changing expected values in tests to match buggy output.
```

**If a test fails after your code change, the correct action is ALWAYS:**
1. Re-read the test to understand what behavior it's asserting.
2. Fix your code to satisfy the test's contract, OR
3. If the test's expectation is genuinely wrong (requirement changed), explain to the user
   why the test needs updating, get approval, then update BOTH the test and the code.

**If a linter/type-checker reports errors after your change:**
1. Fix the actual code issue.
2. If it's a false positive from a third-party library, use targeted suppression with error code
   and explanatory comment (see Section 3.3 Tier 2/3).
3. Never suppress the rule globally or on entire files.

### 11.4 AI Response Protocol `[REQUIRED]`

```
1. STATE what you will change and why, before making changes.
2. LIST all files to be modified or created.
3. EXPLAIN design decisions and trade-offs.
4. WARN about potential breaking changes.
5. Present changes in dependency order: models → repos → services → handlers.
```

### 11.5 Hallucination Prevention `[CRITICAL]`

```
RULE: Never invent package names, function signatures, or API methods you're not certain exist.
RULE: When adding dependencies, use versions you're confident exist. If unsure:
        pip index versions <package>       # Python
        npm view <package> versions        # Node.js
RULE: Never fabricate URLs, endpoints, or config keys.
RULE: If uncertain: "I'm not certain about X. Here's my best understanding, please verify: ..."
```

### 11.6 Context Window and Large Files `[REQUIRED]`

```
RULE: For files exceeding context window:
      1. Read in sections (200 lines at a time).
      2. Identify the specific section needing change.
      3. Make targeted edits — never rewrite entire large files from memory.
RULE: For legacy god files (>500 lines):
      1. Make the requested change minimally.
      2. Flag the file as needing refactoring.
      3. Propose refactoring as a separate task.
```

### 11.7 Scope Creep Protocol `[REQUIRED]`

When encountering **unrelated** violations during a change:

```
LOW-RISK (typos, missing type hints in same block):
  Fix silently. Mention in summary.

MEDIUM-RISK (missing error handling, duplication in same file):
  DO NOT fix. Say: "I noticed X. Want me to fix separately?"

HIGH-RISK (god files, architecture, security):
  DO NOT fix. Flag prominently: "⚠️ This file has [issue]. Recommend a dedicated task."
```

### 11.8 Side Effect Prevention `[CRITICAL]`

```
RULE: When writing or running tests, NEVER execute code that:
      - Sends real messages (Telegram, email, SMS, push notifications)
      - Makes real API calls to production services
      - Modifies production databases
      - Runs real migrations without explicit user approval
      - Charges real payments
RULE: All external services in tests MUST be mocked.
RULE: Use environment detection: if config.environment == "test", disable all real I/O.
RULE: When asked to "test" something, default to unit tests, not running the actual application
      against real services. Ask the user if they want a real run.
```

### 11.9 Stale File Awareness `[RECOMMENDED]`

```
RULE: After reading a file and before writing to it, consider that the file may have been
      modified by another process (human or AI) since you read it. In agentic workflows:
      - Re-read the file immediately before writing if significant time has passed.
      - Make targeted edits (specific line replacements) rather than full file rewrites
        to minimize conflict risk.
```

---

## SECTION 12: PYTHON-SPECIFIC RULES

### 12.1 General Python `[REQUIRED]`

```
RULE: Target Python 3.11+. Use modern syntax (match/case, TaskGroup).
RULE: pathlib.Path over os.path. f-strings over .format().
RULE: dataclasses/Pydantic over plain dicts for structured data.
RULE: enum.Enum for finite constant sets.
RULE: __all__ in __init__.py for public API.
RULE: Import order: stdlib → third-party → local (ruff enforced).
RULE: No mutable default arguments.
RULE: Timezone-aware datetimes only (Section 3.5).
```

### 12.2 Async Python `[CRITICAL]`

```
RULE: Never mix sync and async I/O.
RULE: Never: time.sleep(), requests.get(), input() in async code.
RULE: asyncio.TaskGroup for concurrent operations.
RULE: asyncio.Semaphore to limit concurrency.
RULE: Timeouts on all async operations.
RULE: Background tasks tracked and cancelled during shutdown.
```

### 12.3 SQLAlchemy `[REQUIRED]`

```
RULE: Async SQLAlchemy 2.0 style (select(), insert(), update()).
RULE: Scoped sessions — one per request/operation.
RULE: All DB ops through repository classes.
RULE: Alembic for schema migrations. Never raw DDL in production.
RULE: Indexes on WHERE, JOIN, ORDER BY columns.
RULE: Explicit ON DELETE CASCADE/SET NULL.
RULE: Avoid N+1 — use joinedload, selectinload.
RULE: Bulk operations for batch inserts/updates.
```

**Alembic conflict resolution:**
```
RULE: When two branches create migrations with the same head, merge heads:
      alembic merge heads -m "merge_branch_migrations"
RULE: Always check `alembic heads` in CI — if more than 1 head exists, fail the build.
```

### 12.4 Python Security Scanning `[REQUIRED]`

```
RULE: Add pip-audit to CI:
      pip-audit --require-hashes --strict
RULE: Add bandit (via ruff's S rules) for static security analysis.
```

---

## SECTION 13: FRONTEND AND NODE.JS RULES

### 13.1 React `[REQUIRED]` (when applicable)

```
RULE: Functional components + hooks only. No class components.
RULE: PascalCase files: UserProfile.tsx. One component per file.
RULE: Collocate: Component.tsx, Component.test.tsx, Component.module.css, useComponent.ts
RULE: ~150 JSX lines max per component. Extract sub-components beyond.
RULE: State: useState (local), Context (subtree), Zustand/Redux Toolkit (app-wide).
      Never Context for high-frequency updates.
RULE: Memo/useMemo/useCallback only when profiling shows need.
RULE: useEffect with cleanup (AbortController for fetches).
RULE: Data fetching: TanStack Query, SWR, or RTK Query. Never fetch in components directly.
RULE: Type all props with TypeScript interfaces.
RULE: CSS: pick ONE approach (CSS Modules, Tailwind, styled-components).
```

### 13.2 Vue.js `[REQUIRED]` (when applicable)

```
RULE: Composition API with <script setup>. PascalCase files.
RULE: TypeScript with defineProps<T>() and defineEmits<T>().
RULE: Pinia for state. Composables (useXxx) for reusable logic.
RULE: computed() for derived state. watch() only for side effects.
RULE: Route-level code splitting.
```

### 13.3 Node.js / TypeScript `[REQUIRED]`

```
RULE: TypeScript with strict mode + noUncheckedIndexedAccess + noImplicitReturns.
RULE: ESM (import/export). const by default, let when needed. Never var.
RULE: async/await only. Promises without await must have .catch().
RULE: zod or joi for runtime input validation at API boundaries.
RULE: Never eval(), new Function(), or dynamic require() with user input.
RULE: ESLint + Prettier with consistent flat config.
RULE: npm audit in CI.
```

### 13.4 Frontend Testing `[REQUIRED]`

```
RULE: Component tests: @testing-library/react or @testing-library/vue.
      Test behavior, not implementation. Query by role/label.
RULE: Runner: Vitest (preferred) or Jest.
RULE: E2E: Playwright (preferred) or Cypress for critical flows.
RULE: ~70% coverage for interactive components.
```

### 13.5 General Frontend `[REQUIRED]`

```
RULE: API calls through api/ or services/ layer, never in components.
RULE: Handle all 3 states: loading, success, error.
RULE: Loading indicators for >200ms operations.
RULE: Client-side AND server-side form validation.
RULE: Accessibility: keyboard nav, alt text, semantic HTML.
RULE: Responsive: test mobile, tablet, desktop.
RULE: No sensitive data in localStorage. Use httpOnly cookies.
RULE: CSP headers in production.
RULE: CORS with explicit origins (Section 5.5).
```

---

## SECTION 14: TELEGRAM BOT RULES

### 14.1 Architecture `[REQUIRED]`

```
RULE: aiogram 3.x with Router-based handler organization. One router per domain.
RULE: Handlers are THIN — parse update, call service, format response.
RULE: Userbot (Telethon) runs as separate service/background task with own lifecycle.
RULE: Register handlers explicitly — no catch-all handlers.
```

### 14.2 Message Handling `[REQUIRED]`

```
RULE: Rate limiting per-user via middleware.
RULE: Long operations: send "processing..." first, edit with result.
RULE: Handle TelegramRetryAfter (429) via middleware, not in-handler sleep loops.
RULE: Inline keyboards for multi-step flows.
RULE: Register commands via set_my_commands() at startup.
RULE: Minimum commands: /start, /help, /settings.
RULE: User-facing strings via i18n (Section 9.5), not hardcoded.
```

### 14.3 File Handling `[CRITICAL]`

```
RULE: Check size BEFORE upload (50MB Bot API limit). For larger: Local Bot API or compress.
RULE: Cache file_id: URL → Telegram file_id in DB to avoid re-upload.
RULE: Temp files via tempfile with auto-cleanup.
RULE: Never store media permanently on disk unless required. Use object storage (S3/R2/GCS).
RULE: Sanitize all filenames (Section 5.2).
```

### 14.4 Session Safety `[CRITICAL]`

```
RULE: Social media sessions: configurable random delays between calls, rate tracking,
      auto-rotation on rate limit, health checks before operations.
RULE: Never input() for 2FA. Async flow: notify admin via Telegram, wait for response.
RULE: Session files (.session) NEVER in git.
RULE: Invalid session → CRITICAL log + admin notification.
```

### 14.5 Bot Database `[REQUIRED]`

```
RULE: PostgreSQL for production, SQLite for dev only. Async drivers (asyncpg, aiosqlite).
RULE: Idempotent update handling — same update_id twice must not duplicate.
RULE: Cache file_id mappings: URL → file_id.
```

---

## SECTION 15: TOOLING CONFIGURATION

### 15.1 Python Tooling `[REQUIRED]`

```toml
[tool.ruff]
target-version = "py311"
line-length = 100
src = ["src"]

[tool.ruff.lint]
select = [
    "E", "W", "F", "I", "UP", "B", "SIM", "N", "S", "A",
    "C4", "DTZ", "T20", "RET", "PTH", "ERA", "PL", "RUF", "ASYNC",
]
ignore = ["PLR0913"]

[tool.ruff.lint.per-file-ignores]
"tests/**/*.py" = ["S101"]

[tool.mypy]
python_version = "3.11"
strict = true
warn_return_any = true
disallow_untyped_defs = true
no_implicit_optional = true

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
addopts = ["-v", "--strict-markers", "--tb=short"]
markers = [
    "slow: marks tests as slow",
    "integration: marks integration tests",
    "flaky: quarantined flaky tests",
]
```

### 15.2 Pre-Commit Hooks `[REQUIRED]`

```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.6.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-toml
      - id: check-added-large-files
        args: ['--maxkb=500']
      - id: debug-statements
      - id: check-merge-conflict
      - id: detect-private-key
      - id: no-commit-to-branch
        args: ['--branch', 'main']
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.5.0
    hooks:
      - id: ruff
        args: [--fix, --exit-non-zero-on-fix]
      - id: ruff-format
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.10.0
    hooks:
      - id: mypy
        args: [--strict]
```

### 15.3 Makefile `[RECOMMENDED]`

```makefile
.PHONY: install lint format typecheck test run clean audit

install:
	poetry install
lint:
	poetry run ruff check src/ tests/
format:
	poetry run ruff format src/ tests/
	poetry run ruff check --fix src/ tests/
typecheck:
	poetry run mypy src/
test:
	poetry run pytest tests/
test-cov:
	poetry run pytest tests/ --cov=src --cov-report=term-missing
audit:
	poetry run pip-audit
run:
	poetry run python src/bot/main.py
clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	rm -rf htmlcov/ .coverage .pytest_cache/ .mypy_cache/ .ruff_cache/
```

---

## SECTION 16: ANTI-PATTERNS BLACKLIST

### 16.1 Critical Anti-Patterns (real bugs/security) `[CRITICAL]`

```
SECURITY:  Hardcoded secrets | SQL concat | unsanitized file paths | eval(user_input)
           | disabled SSL | HTTP without timeouts
ERROR:     bare except | except Exception: pass | suppress(Exception)
           | catching CancelledError without re-raise
ASYNC:     time.sleep() in async | requests.get() in async | input() in servers
           | unmonitored create_task | bare while True
DATA:      N+1 queries | locks across network calls | unbounded queries
AI:        Test weakening to pass | linter suppression to pass | deleting failing tests
```

### 16.2 Quality Anti-Patterns (tech debt) `[REQUIRED]`

```
God files | circular imports | star imports | mutable defaults | global mutable state |
commented-out code in git | print() in production | debug scripts in root | .bak files |
untyped functions | copy-pasted code (3+ lines, 2+ places) | shadowing builtins
```

### 16.3 Code Smells — Flag and Propose `[RECOMMENDED]`

```
Boolean flag param → split function | Static-method-only class → module functions
try/except >10 lines → narrow | >2 nesting levels → extract helper
Identical error handling → middleware | dict as domain type → dataclass
```

---

## SECTION 17: PERFORMANCE

### 17.1 Database `[REQUIRED]`

Connection pooling. Bulk ops. Indexes on WHERE/JOIN/ORDER BY. Pagination.
Avoid SELECT *. EXPLAIN ANALYZE slow queries.

### 17.2 Concurrency `[REQUIRED]`

Semaphore for concurrent I/O. TaskGroup for parallel ops. Connection pooling.
No locks across await.

### 17.3 Memory `[REQUIRED]`

Generators for large datasets. Streaming for large files. Cache size bounds.

---

## SECTION 18: DEPLOYMENT, CI/CD, AND OPERATIONS

### 18.1 CI Pipeline `[REQUIRED]`

```yaml
# .github/workflows/ci.yml
name: CI
on:
  push: { branches: [main, develop] }
  pull_request: { branches: [main] }
jobs:
  quality:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.11' }
      - run: pip install poetry && poetry install
      - run: poetry run ruff check src/ tests/
      - run: poetry run ruff format --check src/ tests/
      - run: poetry run mypy src/
      - run: poetry run pytest tests/
      - run: poetry run pip-audit
      # Validate project mode
      - name: Check project mode
        run: |
          if [ -f .project-mode ]; then
            MODE=$(cat .project-mode | tr -d '[:space:]')
            [[ "$MODE" == "prototype" || "$MODE" == "production" ]] || exit 1
          fi
      # Check Alembic heads (no forks)
      - name: Check migration heads
        run: |
          HEADS=$(poetry run alembic heads 2>/dev/null | wc -l)
          [ "$HEADS" -le 1 ] || { echo "Multiple Alembic heads detected!"; exit 1; }
        if: hashFiles('alembic.ini') != ''
```

### 18.2 CD Pipeline `[REQUIRED]` (production projects)

```yaml
# .github/workflows/cd.yml
name: CD
on:
  push: { tags: ['v*'] }
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    steps:
      - uses: actions/checkout@v4
      - name: Build Docker image
        run: docker build -t app:${{ github.ref_name }} -f docker/Dockerfile .
      - name: Scan image for vulnerabilities
        uses: aquasecurity/trivy-action@master
        with:
          image-ref: app:${{ github.ref_name }}
          exit-code: '1'
          severity: 'CRITICAL,HIGH'
      - name: Push to registry
        run: |
          docker tag app:${{ github.ref_name }} $REGISTRY/app:${{ github.ref_name }}
          docker push $REGISTRY/app:${{ github.ref_name }}
      - name: Deploy
        run: |
          # Your deployment command here (kubectl, ssh, platform CLI)
          echo "Deploying ${{ github.ref_name }}"
      - name: Post-deploy smoke test
        run: |
          sleep 10
          curl -f https://your-app.com/health || exit 1
```

### 18.3 Docker Rules `[REQUIRED]`

```
RULE: Multi-stage builds. Specific base image tags (never :latest).
RULE: Deps first, then source (layer caching). Non-root user.
RULE: HEALTHCHECK instruction. System packages: accept distro default with comment,
      or pin to specific distro version.
```

```dockerfile
FROM python:3.11.9-slim AS builder
WORKDIR /app
RUN pip install --no-cache-dir poetry==1.8.3
COPY pyproject.toml poetry.lock ./
RUN poetry config virtualenvs.in-project true \
    && poetry install --only main --no-interaction

FROM python:3.11.9-slim AS runtime
# ffmpeg version pinned by Debian bookworm packages in this base image
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home appuser
WORKDIR /app
COPY --from=builder /app/.venv .venv
COPY src/ src/
USER appuser
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/src PYTHONUNBUFFERED=1
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import sys; sys.exit(0)"
CMD ["python", "src/bot/main.py"]
```

### 18.4 Database Migrations `[REQUIRED]`

```
RULE: Migrations must be backward-compatible (expand-contract pattern):
      Phase 1 (expand): Add new column/table, keep old. Deploy new code that writes to both.
      Phase 2 (migrate): Backfill data from old to new.
      Phase 3 (contract): Remove old column/table. Deploy code that only uses new.
RULE: Never rename a column or drop a table in a single deployment.
RULE: Test rollback: alembic downgrade -1 must work without data loss.
RULE: CI checks for multiple Alembic heads (see 18.1).
```

### 18.5 Rollback and Incident Response `[REQUIRED]`

```
RULE: Every deployment reversible. Document rollback in docs/deployment.md.
RULE: Keep previous 2 release images available for instant rollback.
```

**Break-glass protocol for production incidents:**
```
1. Create branch: hotfix/<desc>
2. Minimum: fix bug, add reproducing test, update CHANGELOG.
3. Skip: full code review, comprehensive test suite (run relevant tests only).
4. Deploy after self-approval (or peer for team projects).
5. Post-incident: write postmortem, submit proper PR, backfill tests/docs.
```

**Postmortem template:**
```markdown
# Incident: [Title]
**Date:** YYYY-MM-DD | **Duration:** X hours | **Severity:** P1/P2/P3

## Summary
One paragraph: what happened, impact.

## Timeline
- HH:MM — Issue detected (how?)
- HH:MM — Investigation started
- HH:MM — Root cause identified
- HH:MM — Fix deployed
- HH:MM — Confirmed resolved

## Root Cause
What specifically broke and why.

## Impact
Users affected, data impact, financial impact.

## Action Items
| Action | Owner | Deadline |
|--------|-------|----------|
| Add monitoring for X | @person | YYYY-MM-DD |
| Improve test coverage for Y | @person | YYYY-MM-DD |
```

### 18.6 Environment Separation `[REQUIRED]`

```
RULE: Separate configs for: development, testing, staging, production.
RULE: Never use production credentials in dev/test.
```

---

## SECTION 19: WORKSPACE HYGIENE

### 19.1 File Hygiene `[CRITICAL]`

```
RULE: No orphan files in project root. Scripts → scripts/. Tests → tests/.
RULE: No .bak, .tmp, debug scripts committed.
RULE: No data files (*.db, *.log, media) committed.
RULE: No session/token files committed.
```

### 19.2 Root Cleanliness `[REQUIRED]`

```
ALLOWED: Config files, dot-files, README, CHANGELOG, SECURITY.md, LICENSE,
         Dockerfile, src/, tests/, docs/, scripts/, locales/,
         ai_workspace_roadmap.md
FORBIDDEN: Python/JS scripts, data files, sessions, backups, media, temp files
```

---

## SECTION 20: DOCUMENT GOVERNANCE

### 20.1 About This Document

This is a **meta-configuration file for AI assistants**. It is intentionally comprehensive
and serves as a single reference. Source code file size rules (Section 2.2) apply to
**source code files**, not documentation.

### 20.2 Versioning

```
MAJOR: Changes to [CRITICAL] rules.
MINOR: New sections or [REQUIRED] rules.
PATCH: Clarifications, typos, [RECOMMENDED]/[OPTIONAL] changes.
Include date and description at file top.
```

### 20.3 Conflict Resolution

```
1. Higher enforcement level wins.
2. Specific exception/clarification wins over general rule.
3. Appendix E (prototype/production) overrides Section body for mode-specific behavior.
4. When genuinely ambiguous: prefer correctness/safety over style.
5. Flag conflict to user and propose resolution.
```

---

## APPENDIX A: FILE SIZE GUIDELINES

| Category | Guideline | Notes |
|----------|-----------|-------|
| Function body | ~50 lines | Exceeding OK when cohesive |
| Class | ~200 lines | Extract collaborating classes |
| Source file | ~300 lines | Split by responsibility |
| Test file | ~500 lines | Split by category |
| Config file | ~150 lines | Split into modules |
| Docs/migrations/generated | No limit | — |

## APPENDIX B: NAMING PATTERNS

| Pattern | Convention | Example |
|---------|-----------|---------|
| Python file | `snake_case.py` | `user_service.py` |
| Python class | `PascalCase` | `UserService` |
| Function/variable | `snake_case` | `get_active_users` |
| Constant | `UPPER_SNAKE_CASE` | `MAX_FILE_SIZE` |
| Private | `_underscore` | `_validate` |
| React component | `PascalCase.tsx` | `UserProfile.tsx` |
| Vue component | `PascalCase.vue` | `UserProfile.vue` |
| Test function | `test_<unit>_<scenario>_<expected>` | `test_download_invalid_url_raises` |

## APPENDIX C: IMPORT ORDER (Python)

```python
# 1. Standard library
import asyncio
import logging
from pathlib import Path

# 2. Third-party
from aiogram import Bot, Router
from pydantic import BaseModel

# 3. Local
from bot.config import config
from bot.exceptions import NotFoundError
```

## APPENDIX D: DECISION TREE — WHEN TO SPLIT

```
Is the file a single cohesive responsibility?
├── NO → Split regardless of size
└── YES → Is it >300 lines?
    ├── YES → Can sub-responsibilities be identified?
    │   ├── YES → Split
    │   └── NO → Document why, keep
    └── NO → ✅ OK
```

## APPENDIX E: PROJECT MODE REFERENCE

| Aspect | `prototype` | `production` |
|--------|-------------|--------------|
| Type annotations | Param types required, return types recommended | Full annotations required (Section 3.3 applies fully) |
| Docstrings | Module-level only | All public APIs |
| Tests | Smoke tests for critical paths | Comprehensive (unit + integration) |
| Error handling | Log and continue acceptable | Full exception hierarchy |
| CHANGELOG | Not required | Required every commit |
| Code review | Self-review | Peer review for medium+ changes |
| CI/CD | Lint only | Full pipeline |
| Coverage target | None | ~80% guideline for critical modules |
| File size limits | Relaxed (document violations) | Enforced (split when exceeded) |
| Security scanning | Not required | pip-audit, npm audit, Trivy |

**Note:** The `prototype` relaxations for type annotations (return types recommended vs required)
are the ONLY override to Section 3.3's `[REQUIRED]` enforcement. All other `[REQUIRED]` rules
remain enforced unless explicitly listed in this table.

---

**END OF DOCUMENT — v4.0**

*Every rule exists because someone shipped a bug that could have been prevented.
Update this document as engineering standards evolve.*
