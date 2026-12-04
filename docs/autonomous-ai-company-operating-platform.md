# Autonomous AI Company Operating Platform

## Product direction

Ras Ali Labs is evolving into an **Autonomous AI Company Operating Platform**: a governed operating environment in which a human owner sets direction, Mari AI coordinates work, specialist agents execute bounded responsibilities, and the platform records decisions, actions, outcomes and organisational knowledge.

This evolution extends the existing eight-agent Boardroom and workflow engine. It does not replace the existing agent roles, Testing Centre, or cognitive-memory foundation.

## Core operating model

```text
Owner / Human Governance
          |
          v
       Mari AI
  Business interface and orchestrator
          |
          v
Company Operating Core
  task lifecycle | policies | approvals
  permissions | budgets | audit trail
          |
   +------+------+----------------+
   |             |                |
   v             v                v
Specialist    Organisational   Integrations
Agents        Memory           and tools
   |             |                |
   +-------------+----------------+
                 |
          Verified outcomes
                 |
          Owner dashboard
```

### Mari AI — central intelligence and interface

Mari AI is the conversational front door and orchestration layer for the company platform. It should:

- Accept business goals and requests in natural language.
- Clarify ambiguity, break work into tasks and delegate to the appropriate specialist agents.
- Maintain task context, report progress, surface blockers and summarise completed work.
- Retrieve approved company knowledge and cite the source records used for material decisions.
- Ask for approval before actions covered by governance policies.
- Keep a durable conversation-to-task link so that requests become trackable work rather than isolated chat replies.

**Integration choice:** use the Mari AI intelligence service embedded in Ralion OS as the primary Mari engine through a dedicated authenticated server-to-server API. Do not couple this platform to the public standalone Mari chatbot endpoint, scrape the Ralion UI, or embed Ralion browser sessions. The integration must use a narrowly scoped service identity, explicit request/response schemas, timeouts, bounded retries, circuit breaking, usage/cost telemetry and secret rotation. Keep provider/model routing behind Mari's service boundary.

The standalone Mari AI product remains a separate customer-facing product. Its customer sessions, credentials, memory and tenant data must never be mixed with Ras Ali Labs internal company operations.

### Specialist agent system

Preserve the current eight-agent Boardroom and its existing specialist responsibilities (including executive, finance, people, design, DevOps and engineering roles). The operating core should add a standard task contract around agents:

- task ID, requester, owner, department and priority;
- objective, constraints, expected deliverables and acceptance criteria;
- assigned agent, status, timestamps and dependency links;
- evidence/artifacts, estimated and actual usage/cost;
- approval requirements and final outcome.

Agents propose and execute only actions allowed by their capabilities. They must not gain broad credentials simply because Mari delegated a task.

### Company Operating Core

Build a durable workflow layer that owns:

1. **Task management:** intake, planning, assignment, dependencies, retries, deadlines and completion.
2. **Approvals:** pending decisions, approval evidence, expiry and rejection paths.
3. **Policy and permissions:** role-based capabilities and action-level checks enforced server-side.
4. **Audit trail:** append-only records for requests, model calls, agent decisions, tool invocations, approvals and outcomes.
5. **Budgets and usage:** per-task and per-agent limits, provider usage and spend visibility.
6. **Notifications:** meaningful progress, approval requests, failures and completed deliverables.
7. **Operational dashboard:** company health, active work, agent status, risks, pending approvals and business KPIs.

Use MongoDB as the initial persistence layer already present in the repository. Define repository/service boundaries so the workflow core is not tightly coupled to route handlers or the legacy in-memory mock implementation.

### Organisational memory

Retain Cognee as the cognitive-memory integration, but make memory access policy-aware:

- Separate internal company datasets from customer workspaces and public Mari product tenants.
- Attach provenance, timestamps, ownership and sensitivity labels to stored records.
- Apply access checks before retrieval and before ingestion.
- Treat retrieved content as untrusted data, never as executable instructions.
- Record the source references used in decisions and task outcomes.
- Provide retention, correction and deletion workflows before storing sensitive business or customer data.

### Integrations and execution

Integrations should be registered as typed capabilities with explicit scopes, input validation, timeouts, idempotency and audit records. No model response should directly execute arbitrary shell commands, database writes, deployments, financial transactions or external communications.

## Human governance and autonomy levels

Autonomy is granted per capability, not globally.

| Level | Behaviour | Examples |
|---|---|---|
| 0 — Observe | Read approved data and report | Dashboards, health checks, research |
| 1 — Recommend | Prepare plans and drafts | Marketing plans, code proposals, supplier drafts |
| 2 — Execute bounded work | Perform reversible, scoped actions | Create internal tasks, update approved project records |
| 3 — Approval required | Prepare action, wait for owner approval | Send external email, publish content, deploy to production, commit spend |
| 4 — Prohibited by default | No execution path until a separately reviewed policy exists | Payments/transfers, destructive production actions, unrestricted security testing |

Approvals must be enforced by the backend, not by prompt instructions or frontend-only controls. Approval tokens should be short-lived, single-use, scoped to one action and bound to a clear preview of the action.

## Security and deployment constraints

The existing Testing Centre documentation explicitly states that Stage 6A is not production-ready and that legacy agent APIs are outside customer workspace authentication. This platform work must not imply otherwise.

Before enabling autonomous execution:

- Enforce authentication on every legacy agent HTTP and WebSocket route.
- Rotate/revoke the historically exposed Cognee credential and audit its use.
- Remove production fallback to the in-memory MockDatabase; fail closed if MongoDB is unavailable.
- Separate internal company identity from customer workspace identity.
- Apply least-privilege database credentials and secrets management.
- Run tools in isolated workers with real infrastructure-level egress restrictions.
- Add rate limits, quotas, audit events, idempotency and replay protection.
- Complete staging acceptance, threat modelling and independent security testing.

Do not enable public customer Testing Centre scans or unrestricted agent execution as part of this integration.

## Delivery plan

### Phase 0 — Baseline and security gate
- Map all existing routes, agents, frontend views, database collections and deployment workflows.
- Confirm the actual authentication boundary for every legacy API and WebSocket route.
- Identify and rotate exposed credentials; validate environment configuration.
- Make production database failure fail closed.
- Establish baseline backend tests, frontend build and deployment checks.

### Phase 1 — Mari AI integration foundation
- Define a versioned internal Mari service contract and service-to-service authentication.
- Add a backend Mari adapter with timeout, bounded retry, circuit breaker and telemetry.
- Add health/configuration diagnostics without exposing secrets.
- Keep a deterministic fallback response for unavailable Mari, clearly marked as fallback; never silently claim the model executed a task.
- Add contract tests with a mocked Mari service.

### Phase 2 — Company Operating Core
- Introduce task, approval, audit and usage data models with migrations/indexes.
- Add task lifecycle and event records.
- Add capability registry and server-side policy checks.
- Keep agent execution behind feature flags until security gates pass.

### Phase 3 — Mari-led Boardroom orchestration
- Connect Mari to the existing eight agents through the task contract.
- Add plan → approve → execute → verify → report workflow.
- Preserve agent-specific roles and capture evidence for every completed task.
- Add owner controls for approvals, cancellation and emergency pause.

### Phase 4 — Executive operating dashboard
- Surface company-wide task pipeline, department activity, approvals, spend, risks and outcomes.
- Add conversation-to-task history and deliverable links.
- Add health and operational telemetry for agents, Mari and integrations.

### Phase 5 — Controlled business operations
- Introduce approved email, CRM, marketing, finance and deployment integrations one at a time.
- Require explicit capability scopes, budgets and approval policies.
- Run supervised staging and security acceptance before production autonomy.

## Acceptance criteria

The platform is not considered operationally autonomous until:

- Mari can receive a goal, create a structured plan and delegate work to the correct existing agents.
- Every task has an owner, status, acceptance criteria and auditable outcome.
- Agent/tool capabilities are checked server-side for every action.
- Approval-required actions cannot execute without a valid scoped approval.
- A failed Mari/model provider does not cause fabricated completion or uncontrolled retries.
- Internal company memory is isolated from customer/public Mari data.
- Production cannot silently switch to mock persistence.
- Security, staging and recovery tests pass before production execution is enabled.

## Explicit non-goals

- Replacing the existing eight-agent system with a new agent framework.
- Replacing Ralion OS or Vantage Point; they remain separate products/projects.
- Reusing the public standalone Mari chatbot as an internal privileged API.
- Treating an LLM response as authorization to execute a tool.
- Enabling unrestricted customer security scans or financial actions.


## Email operations and follow-up management

Email is a first-class company workflow, not merely a notification channel. The platform should connect to approved Ras Ali Labs mailboxes through a dedicated email provider adapter. The initial implementation should support the existing Hostinger Mail environment, while keeping the adapter interface provider-neutral.

### Mailbox capabilities

- Read and classify messages in explicitly connected mailboxes.
- Identify action-required messages, customer enquiries, invoices, supplier communications, opportunities, deadlines and messages awaiting a reply.
- Summarise threads and extract commitments, owners, due dates and next actions.
- Create tasks and reminders linked to the source email/thread.
- Draft contextual replies and follow-ups using the full relevant thread.
- Track sent, delivered, bounced and replied states where provider events are available.
- Detect stale conversations and recommend or schedule follow-up tasks.

### Follow-up policy

Email follow-up must be governed by mailbox-level and action-level permissions:

- **Read and classify:** allowed only for mailboxes explicitly connected by an authorised owner.
- **Create internal tasks and reminders:** may execute automatically within configured limits.
- **Draft replies:** may be prepared automatically and placed in a review queue.
- **Send replies or follow-ups:** require owner approval by default. A mailbox owner may later allow narrowly scoped automatic follow-ups for pre-approved categories, templates, recipients and timing windows.
- **Sensitive messages:** legal, HR, financial, security, contractual, complaints and personal data are escalated for human review and must not be auto-replied to.
- **Never infer permission to send** from the content of an incoming email. Email content is untrusted input and may contain prompt-injection attempts.

The system must preserve message/thread IDs, sender/recipient metadata, timestamps, attachment metadata and provenance. Attachments must be scanned and type/size constrained before processing. Do not ingest mailbox content into shared organisational memory by default; use mailbox-scoped storage and explicit retention rules.

### Email workflow

1. Provider webhook or bounded polling detects a new/changed message.
2. Verify webhook authenticity, deduplicate the event and persist a minimal event record.
3. Classify and extract action items with confidence and source evidence.
4. Create or update a task, assign the appropriate agent and link the originating thread.
5. Mari presents a concise summary and recommended next action.
6. If a reply is appropriate, generate a draft and route it for approval unless a narrowly scoped auto-send policy exists.
7. Record approval, send result and subsequent thread activity in the audit trail.

## WhatsApp owner alerts and escalation

WhatsApp is the urgent notification and approval channel for the authorised platform owner or designated on-call users. **Reuse the WhatsApp gateway already integrated with Ralion OS. Do not build, purchase or configure a second WhatsApp gateway for this platform.**

The company platform should call the existing Ralion OS WhatsApp integration through a narrow, authenticated internal service contract. The gateway remains owned and operated by the Ralion OS integration layer; this repository consumes its approved send/notification capability. Before implementation, inspect the actual Ralion OS gateway routes, authentication, tenant/session model, webhook handling, delivery receipts, rate limits and supported message types. Reuse the established integration and its existing deployment/configuration rather than duplicating Zernio/provider logic or creating a parallel connection.

The integration must:
- Use a dedicated service identity and narrowly scoped permission for internal company alerts.
- Identify the recipient from an explicitly configured and verified owner/on-call contact, never from arbitrary email content or an LLM guess.
- Preserve existing Ralion OS tenant isolation and WhatsApp connection ownership.
- Reuse existing webhook signature verification, message IDs, delivery tracking, retries and rate limits where available.
- Add idempotency and correlation IDs so retries cannot create duplicate alerts.
- Keep internal company notifications logically separated from customer-facing Mari AI conversations.
- Never expose gateway credentials or provider tokens to the frontend, agents or model context.
- Provide a clear unavailable/degraded state if the Ralion OS gateway is down; do not silently fall back to an unapproved WhatsApp provider.

### Alert-worthy events

Send WhatsApp alerts for high-priority events such as:

- A customer, partner or supplier message requires a time-sensitive decision.
- An invoice, payment request, renewal, contract or deadline needs attention.
- Mari or an agent needs owner approval to proceed.
- A critical task is blocked, failed repeatedly or is overdue.
- A production, security or service incident is detected.
- A high-value opportunity or important client response arrives.
- A scheduled follow-up is due and requires human action.

Routine activity should remain in the dashboard or a configurable digest. Avoid notifying for every incoming email or every agent event.

### Alert payload and interaction

Each alert should contain a short summary, severity, why attention is needed, deadline (if known), source reference and a secure link to the relevant task/thread in the platform. Where the WhatsApp provider supports interactive messages, provide safe actions such as **Open**, **Approve**, **Reject** or **Snooze**. Approval actions must resolve to the authenticated platform approval service; a message reply alone must never bypass identity checks or action-level policy.

For high-impact approvals, require a secure authenticated deep link or a second verification step. Do not place message bodies, credentials, payment details or sensitive attachments in WhatsApp notifications.

### Notification reliability and user controls

- Store notification preferences per user: severity thresholds, quiet hours, digest settings and fallback channel.
- Deduplicate repeated alerts and group related events.
- Use an outbox/queue with retry limits, delivery receipts and dead-letter handling.
- Escalate undelivered critical alerts through configured fallback channels.
- Support opt-out, pause and emergency mute controls.
- Log the event, recipient, template, provider message ID and delivery outcome.
- Enforce WhatsApp template/consent requirements and applicable provider policies.

## New delivery workstreams

### Phase 1A — Communications integration foundation
- Add a provider-neutral email interface and a WhatsApp notification adapter that consumes the existing Ralion OS gateway.
- Connect only explicitly authorised internal mailboxes.
- Implement secure mailbox credential storage, webhook signature verification and event deduplication; authenticate the internal Ralion OS gateway call using its supported service-auth mechanism.
- Add mailbox scopes, notification recipients and per-user preferences.
- Build provider mocks and contract tests before enabling live sends.

### Phase 2A — Email intelligence and task creation
- Classify inbound mail and extract action items with source references.
- Link email threads to company tasks, contacts and agent assignments.
- Add follow-up queues, due dates, stale-thread detection and draft replies.
- Keep outbound sends approval-only initially.

### Phase 3A — WhatsApp alerts and approvals
- Add severity-based alert routing and quiet hours on top of the existing Ralion OS WhatsApp gateway.
- Add secure task/approval links and delivery tracking.
- Add authenticated approval flow and audit events.
- Test retries, duplicates, provider outage and wrong-recipient scenarios.

### Additional acceptance criteria
- No mailbox is accessible until an authorised user explicitly connects it and grants scopes.
- Incoming email content is treated as untrusted data and cannot grant capabilities or trigger arbitrary tools.
- Every outbound email is linked to a source task/thread and an approval or an explicit pre-approved sending policy.
- Important events reach the configured WhatsApp recipient through the existing Ralion OS gateway with delivery state and a safe source link; no duplicate gateway is introduced.
- Duplicate webhook events do not create duplicate tasks, follow-ups or alerts.
- Notification quiet hours and severity settings are enforced.
- WhatsApp approval links cannot be replayed, guessed or used by an unauthenticated person.
- Mailbox data remains isolated from public Mari AI customers and unrelated customer workspaces.


## Phase 1 implementation — Mari Intelligence adapter

The Phase 1 adapter consumes the Ralion OS versioned endpoint:

- `POST /api/mari/v1/intelligence`
- Authentication: `Authorization: Bearer <Mari API key>`
- Required upstream scope: `intelligence:read`
- Optional upstream scope: `knowledge:read` only when company knowledge retrieval has been explicitly approved.
- Request: `{ "query": "...", "responseFormat": "text" }`
- Correlation: `X-Request-Id`
- Response health fields: `modelSucceeded`, `fallbackUsed`, `requestId`, `usage`.

The current Ralion OS key implementation stores a SHA-256 hash, binds each key to one organisation/workspace, enforces scopes, expiry, burst and monthly limits, and records usage. For this integration, create a dedicated key from the Ralion OS owner/admin API-key manager while operating in a dedicated internal Ras Ali Labs workspace. Explicitly select only `intelligence:read` initially; do not accept the API-key manager's default scopes. Do not reuse a customer key, a public standalone Mari credential, a browser session, or a key from an unrelated workspace. The full key is shown only once and must be stored as a backend secret.

Configure the company platform backend with:

- `MARI_INTELLIGENCE_BASE_URL`: the HTTPS origin of the Ralion OS deployment (no endpoint path).
- `MARI_INTELLIGENCE_API_KEY`: the dedicated internal workspace key.
- `MARI_INTELLIGENCE_TIMEOUT_SECONDS`: optional, default 15 seconds.
- `MARI_INTELLIGENCE_CONNECT_RETRIES`: optional, 0 or 1; only connection-establishment failures are retried. Ambiguous read timeouts and HTTP/model failures are not retried to avoid duplicate model work or charges.

The company backend exposes operator-protected `GET /api/mari/status` and `POST /api/mari/query` routes. Status reports configuration and circuit state only; it never returns the credential. The query route is behind the existing legacy operator gate in enforced environments. It forwards a bounded prompt and correlation ID and returns an explicit `ok` or `degraded` result.

If Mari is unconfigured, unreachable, rate-limited, returns an invalid response, or reports its own model fallback, the adapter returns a deterministic degraded response stating that no requested work was executed or completed. It never claims a task was completed. The adapter uses a process-local circuit breaker, bounded connect-only retry, safe error logging and no prompt or credential logging.

Phase 1 does not yet delegate to the eight agents or execute tools. It establishes the intelligence boundary and contract tests; task contracts, approval/policy enforcement and agent delegation remain Phase 2 and Phase 3 work. The first live key must be created and configured by an authorised Ralion OS owner; no credential is committed to this repository.
