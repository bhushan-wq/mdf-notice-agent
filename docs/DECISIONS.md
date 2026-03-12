# MDF Agent 2: Technical Decision Records

This document captures key architectural and technical decisions made during the development of the Troubled Loan Notice Agent, including context, alternatives considered, and rationale.

---

## ADR-001: Workflow Orchestration Platform Selection

**Date:** October 2025  
**Status:** Decided  
**Decision:** Use n8n over Stack AI

### Context

MDF needed a platform to orchestrate the multi-step workflow: receive CSV → process → human review → generate documents → create drafts. Two platforms were evaluated during Phase 1.

### Options Considered

| Platform | Pros | Cons |
|----------|------|------|
| **Stack AI** | Low-code, AI-native, good for prototyping | Limited flexibility, vendor lock-in, less control over execution flow |
| **n8n** | Open-source core, self-hostable, extensive integrations, developer-friendly | Steeper learning curve, requires more technical setup |

### Decision

Selected **n8n** for the following reasons:

1. **Long-term extensibility:** n8n's node-based architecture allows complex branching logic that Stack AI struggled with
2. **Integration depth:** Native Slack, Google Sheets, and HTTP nodes with full configuration control
3. **Cost predictability:** n8n Cloud pricing is straightforward; no per-execution AI costs
4. **Portability:** Workflows exportable as JSON; can self-host if needed
5. **MDF's tech stack:** Aligns with their preference for Google Workspace and Slack

### Consequences

- Required more initial setup time than Stack AI
- Team needed brief onboarding on n8n concepts
- Gained full control over retry logic, error handling, and webhook configurations

---

## ADR-002: Human-in-the-Loop Review Process

**Date:** October 2025  
**Status:** Decided  
**Decision:** Two-step approval workflow with Google Sheets as review interface

### Context

Collection notices have legal implications. MDF required human oversight before any borrower communication. The question was where and how to implement this review step.

### Options Considered

| Approach | Pros | Cons |
|----------|------|------|
| **Slack approval buttons** | Fast, inline with workflow | Limited data visibility, no batch review |
| **Google Sheets review** | Familiar interface, full data context, audit trail | Requires context switch from Slack |
| **Custom web UI** | Optimal UX, full control | 10-20 hours additional development |
| **Email-based approval** | Simple | Poor for batch review, no audit trail |

### Decision

Selected **Google Sheets** as the review interface:

1. **Step 1:** Process CSV → populate Review Queue sheet with all flagged loans
2. **Step 2:** Human reviews in Sheets, sets Status = APPROVED/REJECTED
3. **Step 3:** Click Slack button → generate drafts only for APPROVED records

### Rationale

- MDF team already lives in Google Sheets for loan management
- Provides full context (all columns visible) for informed decisions
- Built-in collaboration (multiple reviewers, comments)
- Automatic audit trail via sheet history
- No additional tool to learn

### Consequences

- Users must switch between Slack and Sheets (acceptable tradeoff)
- Review Queue design required careful column planning
- Added complexity in API to read/write Sheets

---

## ADR-003: Step 2 Trigger Mechanism

**Date:** February 2026  
**Status:** Decided  
**Decision:** Slack button trigger over alternatives

### Context

After human review in Google Sheets, the system needs a trigger to generate drafts. Multiple trigger mechanisms were evaluated.

### Options Considered

| Trigger | Pros | Cons |
|---------|------|------|
| **Slack button** | Explicit human control, keeps workflow in Slack, clear UX | Requires Slack interactivity setup |
| **Slack slash command** | Simple to build | Less discoverable, requires remembering command |
| **Google Sheets trigger** | Fully automated | Could trigger prematurely, harder to batch |
| **Scheduled job** | Hands-off | Delays processing, may catch incomplete reviews |

### Decision

Selected **Slack button** embedded in the Step 1 completion message.

### Rationale

- User sees processing results and "Generate Drafts" button in same message
- Explicit action required = no accidental triggers
- Maintains Slack as the "control center" for the workflow
- Block Kit provides professional, branded appearance

### Implementation Notes

- Required configuring Slack Interactivity with webhook URL
- n8n Slack node requires blocks wrapped in `{"blocks": [...]}` object (not bare array)
- Button triggers separate n8n workflow via webhook

---

## ADR-004: PDF Conversion Approach

**Date:** November 2025  
**Status:** Decided  
**Decision:** LibreOffice in container over cloud conversion APIs

### Context

Notice documents must be delivered as PDFs. Word documents (.docx) are generated from templates, then converted to PDF.

### Options Considered

| Approach | Pros | Cons |
|----------|------|------|
| **LibreOffice (local)** | Free, no API limits, full fidelity | Adds ~200MB to container, path configuration needed |
| **CloudConvert API** | Simple API, no container bloat | Per-conversion cost, external dependency |
| **Google Docs conversion** | Free tier available | Requires upload/download roundtrip, formatting loss |
| **docx2pdf Python library** | Lightweight | Windows-only, doesn't work in Linux containers |

### Decision

Selected **LibreOffice** installed directly in the Cloud Run container.

### Rationale

- Zero marginal cost per conversion
- No external API dependencies or rate limits
- Preserves exact Word formatting (headers, footers, tables)
- One-time container size increase acceptable

### Implementation Notes

```dockerfile
RUN apt-get update && apt-get install -y \
    libreoffice \
    libreoffice-writer
```

**Critical Learning:** The LibreOffice binary path in Linux containers is `/usr/bin/soffice`, which must be explicitly included in the application's path search. This caused a production bug that was resolved by updating `notices/pdf_conversion.py` to check this path.

---

## ADR-005: API Architecture (Gateway + Cloud Run)

**Date:** November 2025  
**Status:** Decided  
**Decision:** Two-layer architecture with API Gateway in front of Cloud Run

### Context

The API needed to be callable from n8n with proper authentication and timeout handling.

### Options Considered

| Architecture | Pros | Cons |
|--------------|------|------|
| **Cloud Run direct** | Simple, one fewer component | Limited auth options, no rate limiting |
| **API Gateway + Cloud Run** | Centralized auth, rate limiting, timeout config | Additional setup, two API keys |
| **Cloud Functions** | Simpler for single endpoints | Timeout limits, less flexibility |

### Decision

Selected **API Gateway + Cloud Run** architecture.

### Configuration

- **API Gateway:** Handles GCP API key validation, 300s timeout, rate limiting
- **Cloud Run:** Handles application logic, X-API-Key validation

### Rationale

- API Gateway provides enterprise-grade features (rate limiting, monitoring)
- Separates authentication concerns from application logic
- 300s timeout handles cold starts and PDF generation time
- Cloud Run can scale independently

### Consequences

- Two API keys required (GCP key in URL, app key in header)
- Slightly more complex deployment process
- Better production readiness

---

## ADR-006: Custom Chat UI vs Slack

**Date:** February 2026  
**Status:** Decided (Deferred)  
**Decision:** Continue with Slack; defer custom UI evaluation

### Context

Question arose whether a custom chat interface would provide better UX than Slack for the notice workflow.

### Analysis

| Factor | Slack | Custom UI |
|--------|-------|-----------|
| Development time | 0 (done) | 10-20 hours |
| User familiarity | High (MDF uses Slack) | Learning curve |
| Mobile support | Built-in | Would need to build |
| Notifications | Built-in | Would need to build |
| Customization | Limited | Full control |
| Maintenance | Slack handles | nuDesk responsibility |

### Decision

**Continue with Slack** for MVP. Custom UI could be built later if:
- MDF wants to white-label the tool
- Slack limitations become blockers
- Volume increases significantly

### Rationale

- Slack workflow is working and validated
- Custom UI is a "nice to have" not a blocker
- Better to prove value first, then invest in UX polish
- Core Cloud Run API is fully portable if UI changes later

---

## ADR-007: Template Management

**Date:** November 2025  
**Status:** Decided  
**Decision:** Word templates stored in container, not external storage

### Context

Three notice templates (Breach, Default, Final Notice) need to be accessible for document generation.

### Options Considered

| Approach | Pros | Cons |
|----------|------|------|
| **Templates in container** | Fast access, versioned with code | Redeploy needed for template changes |
| **Google Drive storage** | Easy to update | API calls for each generation, latency |
| **Cloud Storage bucket** | Scalable, updateable | Additional GCP configuration |

### Decision

Selected **templates in container** (copied during Docker build).

### Rationale

- Templates change infrequently (legal review required anyway)
- Eliminates external dependency during document generation
- Faster processing (no download step)
- Version control via git (template changes tracked with code)

### Consequences

- Template updates require container rebuild and redeploy
- Acceptable tradeoff given legal review requirements for template changes

---

## ADR-008: Error Handling Strategy

**Date:** January 2026  
**Status:** Decided  
**Decision:** Fail gracefully, continue processing, report aggregated results

### Context

When processing batch CSV files, some records may fail while others succeed. Need to decide how to handle partial failures.

### Options Considered

| Strategy | Behavior |
|----------|----------|
| **Fail fast** | Stop on first error, rollback all |
| **Fail graceful** | Continue processing, report failures at end |
| **Retry with backoff** | Retry failed items before reporting |

### Decision

Selected **fail graceful** approach:

1. Process each record independently
2. Catch and log errors per record
3. Continue to next record
4. Return summary with success/failure counts
5. Failed records remain in Review Queue for retry

### Rationale

- One bad record shouldn't block 99 good ones
- Human can address failed records manually
- Audit log captures what failed and why
- Simpler than distributed transaction management

### API Response Example

```json
{
  "success": true,
  "approved_records": 10,
  "successfully_processed": 8,
  "failed": 2,
  "documents_created": 8,
  "pdfs_created": 8,
  "drafts_created": 8
}
```

---

## ADR-009: Development Workflow

**Date:** February 2026  
**Status:** Learned  
**Decision:** Use Claude Code CLI locally for execution-heavy tasks

### Context

Development was split between Claude.ai chat interface and Claude Code CLI on local Mac. This created inefficiencies.

### Learning

| Task Type | Best Tool | Reason |
|-----------|-----------|--------|
| Strategic planning, documentation | Claude.ai chat | Good for discussion, iteration |
| Debugging, deployment, code changes | Claude Code CLI (local) | Direct execution, no copy/paste |
| GCP/GitHub operations | Claude Code CLI (local) | Has access to credentials |

### Recommendation

For future MDF agent development:

1. **Start in Claude Code CLI** for all coding and deployment
2. **Use Claude.ai chat** for planning, architecture discussions, and documentation
3. **Don't context-switch mid-task** - finish execution work before moving to planning

### Consequences

- Faster development cycles
- Less copy/paste errors
- Better context preservation in Claude Code CLI history

---

## Summary of Key Decisions

| Decision | Choice | Primary Rationale |
|----------|--------|-------------------|
| Orchestration platform | n8n | Flexibility, integrations, portability |
| Review interface | Google Sheets | Familiar to MDF, full context, audit trail |
| Step 2 trigger | Slack button | Explicit control, clean UX |
| PDF conversion | LibreOffice in container | Zero cost, no external dependencies |
| API architecture | Gateway + Cloud Run | Auth, rate limiting, timeout handling |
| UI approach | Slack (defer custom) | Working solution, prove value first |
| Templates | In container | Fast, versioned, no external deps |
| Error handling | Fail graceful | Partial success better than total failure |

---

*Last Updated: February 2026*
*Maintained by: nuDesk (sean@nudesk.ai)*
