# Migration & Rebuild Documentation

For complete instructions on rebuilding both MDF agents (Notice Agent + Investor Statement Agent) in your own infrastructure, see the dedicated handoff repository:

## 📖 [mdf-handoff-package](https://github.com/nuDesk/mdf-handoff-package)

---

## What's Covered

The handoff package includes 5 comprehensive documents (54,000+ words):

1. **README.md** - Handoff overview, ownership model, high-level checklist
2. **architecture-overview.md** - Technical deep dive on both agents
3. **environment-setup.md** - How to provision accounts, credentials, and Google resources
4. **rebuild-runbook.md** - Step-by-step rebuild execution guide (14-27 hours)
5. **supporting-docs-index.md** - Complete documentation catalog with 50+ existing docs

---

## Why a Separate Repository?

Migration documentation is maintained separately because:

- **One-time use** - These are handoff materials, not living operational docs
- **Clear scope** - Separates rebuild instructions from day-to-day development
- **No clutter** - Keeps code repositories focused on code
- **Equal treatment** - Both agents are covered without favoring one repo over the other

---

## Quick Start

After reviewing the handoff package, you'll:

1. **Set up infrastructure** (Phases 1-3 in rebuild runbook)
   - GCP project, Cloud Run, API Gateway
   - Google Workspace resources
   - Credentials and service accounts

2. **Deploy this backend** (mdf-notice-agent)
   - FastAPI Cloud Run service
   - Document templates
   - Python pipeline scripts

3. **Configure n8n workflows** (Phase 4)
   - Import from mdf-investor-statement-agent repository
   - Update API Gateway URLs
   - Reconnect credentials

4. **Test and validate** (Phase 5)
   - Sample CSVs provided
   - End-to-end smoke tests
   - Production cutover checklist

See **[mdf-handoff-package](https://github.com/nuDesk/mdf-handoff-package)** for complete instructions.

---

## Repository-Specific Documentation

For documentation specific to the Notice Agent (this repository):

- [README.md](./README.md) - Overview and quick start
- [CLAUDE.md](./CLAUDE.md) - Detailed backend guidance for Claude Code
- [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) - System architecture
- [docs/OPERATIONS.md](./docs/OPERATIONS.md) - Day-to-day operations
- [docs/APPROVAL_WORKFLOW.md](./docs/APPROVAL_WORKFLOW.md) - Two-step approval process
- [docs/CLOUD_RUN_REDEPLOY.md](./docs/CLOUD_RUN_REDEPLOY.md) - Redeployment guide

---

## Support

During the handoff period, contact: sean@nudesk.ai

After handoff, the documentation package enables fully independent operation.
