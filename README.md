<div align="center">

# InsureAI

### AI-Powered Workbench for Insurance Underwriters, Claims Processors & End Users

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Node.js 18+](https://img.shields.io/badge/node.js-18+-green.svg)](https://nodejs.org/)
[![Azure AI Foundry](https://img.shields.io/badge/Azure-AI%20Foundry-0078D4.svg)](https://azure.microsoft.com/en-us/products/ai-studio/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**InsureAI** is a Microsoft accelerator providing a modern AI-powered workbench for **underwriters**, **claims processors**, and **end users**, combining **Azure AI Content Understanding**, **Azure AI Foundry Multi-Agent Orchestration**, and **Azure AI Evaluation SDK** to streamline document-heavy insurance workflows with full transparency and auditability.

[Business Value](#business-value) | [Architecture](#architecture) | [Features](#features) | [Quick Start](#quick-start) | [Deployment](#deployment)

</div>

---

> **Note:** This repo was based on [WorkbenchIQ](https://github.com/JawadAminMSFT/WorkbenchIQ). The agent schemas, synthetic fixtures, compatibility shims, and execution metadata were restored from the [MIT-licensed InsureAI upstream](https://github.com/alipouw13/health-underwriting/tree/e281d4452e06cfc299c714c969b0a7f28d8ba2b8).

---

## Business Value

InsureAI delivers measurable business impact across insurance operations:

### For Insurance Carriers

| Metric | Impact |
|--------|--------|
| **Application Processing Time** | 70-80% reduction (hours → minutes) |
| **Underwriting Consistency** | Standardized risk assessment with policy alignment |
| **Audit Compliance** | Full decision traceability with agent-level transparency |
| **Operational Costs** | Reduced manual review overhead |
| **Customer Experience** | Self-service applications with real-time status |

### Key Business Outcomes

- **Faster Time-to-Decision**: Automated document extraction and multi-agent risk analysis
- **Reduced Error Rates**: AI-powered validation against underwriting policies
- **Regulatory Compliance**: Complete audit trails with Cosmos DB persistence
- **Scalable Operations**: Handle volume spikes without proportional staffing
- **Quality Assurance**: Azure AI Foundry evaluations provide continuous quality scoring

---

## Architecture

![InsureAI Architecture](docs/images/arch.png)

### System Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           USER INTERFACES                                   │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐              │
│  │   Underwriter   │  │  Claims         │  │   End User      │              │
│  │   Workbench     │  │  Workbench      │  │   (Apple Health)│              │
│  └────────┬────────┘  └────────┬────────┘  └────────┬────────┘              │
│           │                    │                    │                       │
│           └────────────────────┼────────────────────┘                       │
│                                │                                            │
│                    ┌───────────▼───────────┐                                │
│                    │    Next.js 14 UI      │                                │
│                    │  (React + Tailwind)   │                                │
│                    └───────────┬───────────┘                                │
└────────────────────────────────┼────────────────────────────────────────────┘
                                 │ REST API / SSE
┌────────────────────────────────┼────────────────────────────────────────────┐
│                    ┌───────────▼───────────┐                                │
│                    │   FastAPI Backend     │                                │
│                    │    (Python 3.10+)     │                                │
│                    └───────────┬───────────┘                                │
│                                │                                            │
│    ┌───────────────────────────┼───────────────────────────┐                │
│    │                           │                           │                │
│    ▼                           ▼                           ▼                │
│ ┌──────────────┐    ┌──────────────────┐    ┌─────────────────────┐         │
│ │   Personas   │    │  Multi-Agent     │    │   End User Flow     │         │
│ │    Engine    │    │  Orchestrator    │    │   (Apple Health)    │         │
│ └──────────────┘    └────────┬─────────┘    └─────────────────────┘         │
│                              │                                              │
│         ┌────────────────────┴────────────────────┐                         │
│         │                                         │                         │
│         ▼                                         ▼                         │
│  ┌─────────────────────┐              ┌─────────────────────┐               │
│  │   Health Data       │              │   Policy Risk       │               │
│  │   Analysis Agent    │─────────────>│   Agent             │               │
│  │                     │              │   (Decision Maker)  │               │
│  └─────────────────────┘              └──────────┬──────────┘               │
│                                                  │                          │
│                                                  ▼                          │
│                                       ┌─────────────────────┐               │
│                                       │   Communication     │               │
│                                       │   Agent             │               │
│                                       └─────────────────────┘               │
│                              │                                              │
│                              ▼                                              │
│                    ┌─────────────────┐                                      │
│                    │ Foundry Evals   │                                      │
│                    │ (Quality Scores)│                                      │
│                    └─────────────────┘                                      │
│                                                                             │
│                         BACKEND SERVICES                                    │
└─────────────────────────────────────────────────────────────────────────────┘
                                 │
┌────────────────────────────────┼────────────────────────────────────────────┐
│                           AZURE AI SERVICES                                 │
│                                │                                            │
│    ┌───────────────────────────┼───────────────────────────┐                │
│    │                           │                           │                │
│    ▼                           ▼                           ▼                │
│ ┌──────────────┐    ┌──────────────────┐    ┌─────────────────────┐         │
│ │  Azure AI    │    │   Azure OpenAI   │    │   Azure AI Foundry  │         │
│ │   Content    │    │    Service       │    │      Agents         │         │
│ │Understanding │    │                  │    │                     │         │
│ │              │    │  • GPT-4.1       │    │  • Health Analysis  │         │
│ │• Doc Search  │    │  • Embeddings    │    │  • Policy Risk      │         │
│ │• OCR/Layout  │    │  • Chat          │    │  • Communication    │         │
│ │• Extraction  │    │                  │    │                     │         │
│ └──────────────┘    └──────────────────┘    └─────────────────────┘         │
│                                                                             │
│    ┌──────────────────────────────────────────────────────────────┐         │
│    │                    Azure AI Evaluation SDK                   │         │
│    │  • Groundedness • Coherence • Relevance • Fluency            │         │
│    └──────────────────────────────────────────────────────────────┘         │
└─────────────────────────────────────────────────────────────────────────────┘
                                 │
┌────────────────────────────────┼────────────────────────────────────────────┐
│                           DATA SERVICES                                     │
│    ┌───────────────────────────┼───────────────────────────┐                │
│    │                           │                           │                │
│    ▼                           ▼                           ▼                │
│ ┌──────────────┐    ┌──────────────────┐    ┌─────────────────────┐         │
│ │ Azure Blob   │    │   Azure Cosmos   │    │  Azure PostgreSQL   │         │
│ │   Storage    │    │      DB          │    │  (Optional RAG)     │         │
│ │              │    │                  │    │                     │         │
│ │• Documents   │    │• Agent Runs      │    │  • pgvector         │         │
│ │• PDFs        │    │• Token Tracking  │    │  • Policy Chunks    │         │
│ │• Metadata    │    │• Evaluations     │    │  • Semantic Search  │         │
│ └──────────────┘    └──────────────────┘    └─────────────────────┘         │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Multi-Agent Workflow

```
┌────────────┐    ┌─────────────────┐    ┌─────────────────┐    ┌─────────────┐
│  Document  │───>│  Health Data    │───>│  Policy Risk    │───>│Communication│
│  Upload    │    │  Analysis Agent │    │  Agent (Decide) │    │   Agent     │
└────────────┘    └─────────────────┘    └─────────────────┘    └──────┬──────┘
                         │                       │                     │
                         │                       │                     │
                         ▼                       ▼                     ▼
                  ┌─────────────┐         ┌─────────────┐       ┌─────────────┐
                  │  Foundry    │         │  Foundry    │       │  Foundry    │
                  │  Evaluation │         │  Evaluation │       │  Evaluation │
                  └─────────────┘         └─────────────┘       └─────────────┘
                                                                       │
                                                                       ▼
                                                            ┌─────────────────┐
                                                            │ Final Decision  │
                                                            │ + Workflow Eval │
                                                            └─────────────────┘
```

---

## Features

### Multi-Agent Underwriting Engine

- **Orchestrated Agent Workflow** - 2-agent pipeline (Health Analysis → Policy Risk) + Communication for comprehensive risk assessment
- **Azure AI Foundry Integration** - Agents deployed as Foundry AI agents with tool calling
- **Real-time Progress Streaming** - SSE-based progress updates during agent execution
- **Agent Transparency View** - Full visibility into each agent's inputs, outputs, and reasoning
- **Azure AI Evaluations** - Quality scoring (groundedness, coherence, relevance, fluency) after each agent

### End User Self-Service Flow

- **Apple Health Integration** - Mock Apple Health data import for self-service applications
- **Applicant Portal** - End users can submit applications and track status
- **Real-time Agent Progress** - Live visualization of underwriting decision process
- **Patient Summary Display** - Health metrics, lab results, family history visualization

### Underwriter Workbench

- **Document Extraction** - Azure AI Content Understanding with field-level confidence
- **AI-Powered Analysis** - LLM prompts for comprehensive document summarization
- **Policy-Driven Risk Ratings** - Automated risk assessment with auditable policy citations
- **Ask IQ Chat** - Context-aware chat with RAG-powered policy search
- **Policy Report Modal** - Full evaluation summary with PDF export

### Claims Processing

#### Life & Health Claims
- **Medical Claims Review** - ICD-10 code extraction and coverage verification
- **Document Triage** - Intelligent routing based on claim type and complexity
- **Provider Information** - Automatic extraction of healthcare provider details

#### Automotive Claims (Multimodal)
- **Multimodal Processing** - Document, image, and video analysis via Azure AI Content Understanding
- **Damage Assessment** - AI-powered vehicle damage detection from photos and video
- **Policy Engine** - Automated damage severity, liability, and fraud evaluation
- **Claims RAG Search** - Semantic search over automotive claims policies via pgvector

### Technical Capabilities

- **Azure AI Foundry Evaluations** - Per-agent and workflow-level quality metrics
- **Cosmos DB Observability** - Full agent run persistence and token tracking
- **Azure Blob Storage** - Scalable document storage with Azure AD authentication
- **PostgreSQL + pgvector** - Optional RAG for semantic policy search
- **Feature Flags** - Granular control over agent execution and evaluations
- **Large Document Processing** - Progressive summarization for documents >1.5 MB
- **Apple Health Risk Score (HKRS)** - Composite risk scoring from HealthKit data with sub-scores and age adjustment
- **Data Quality & Confidence** - Agent-level assessment of health data reliability and completeness
- **Bias & Fairness Detection** - Automated screening of underwriting decisions for discriminatory patterns
- **Application Insights Tracing** - OpenTelemetry integration for Foundry portal traces

---

## Application Overview

<table>
<tr>
<td width="50%">

**End User Flow**

![End User Flow](docs/images/user-flow.png)

*Self-service application flow for end users with Apple Health integration*

</td>
<td width="50%">

**Connect Health Data**

![Connect Health Data](docs/images/connect-data.png)

*Connect and import health data from Apple Health or other sources*

</td>
</tr>
<tr>
<td width="50%">

**Health Data Analysis**

![Health Data Analysis](docs/images/health-data.png)

*AI-powered health metrics analysis and visualization*

</td>
<td width="50%">

**Policy Risk Analysis**

![Policy Risk Analysis](docs/images/policy-risk-analysis.png)

*Policy report modal with risk evaluations and PDF export*

</td>
</tr>
<tr>
<td width="50%">

**Quote Analysis**

![Quote Analysis](docs/images/quote-analysis.png)

*Underwriting quote generation with premium calculations*

</td>
<td width="50%">

**Agent Evaluations**

![Agent Evaluations](docs/images/evals.png)

*Azure AI Foundry evaluation scores for each agent in the workflow*

</td>
</tr>
<tr>
<td width="50%">

**Agent Insights**

![Agent Insights](docs/images/agent-insights.png)

*Detailed agent transparency view showing inputs, outputs, and reasoning*

</td>
<td width="50%">

**Admin Panel**

![Admin Panel](docs/images/admin-panel.png)

*Prompt management and analyzer configuration*

</td>
</tr>
<tr>
<td width="50%">

**Review & Access**

![Review & Access](docs/images/review-access.png)

*Application review interface for underwriters*

</td>
<td width="50%">

</td>
</tr>
</table>

---

## Required Azure Resources

### Core Resources (Required)

| Resource | Purpose | SKU/Tier |
|----------|---------|----------|
| **Azure AI Content Understanding** | Document extraction, OCR, layout analysis | Standard |
| **Azure OpenAI Service** | LLM for analysis, chat, embeddings | Standard |
| **Azure Blob Storage** | Document and metadata storage | Standard LRS |
| **Azure Cosmos DB** | Agent run persistence, token tracking, evaluations | Serverless |

### AI Foundry Resources (For Multi-Agent)

| Resource | Purpose | Configuration |
|----------|---------|---------------|
| **Azure AI Foundry Project** | Agent deployment and management | Create project in AI Foundry portal |
| **Foundry Agent: HealthDataAnalysis** | Health metrics analysis | Deploy via Foundry |
| **Foundry Agent: PolicyRisk** | Policy rule validation & underwriting decision | Deploy via Foundry |
| **Foundry Agent: Communication** | Decision communication generation | Deploy via Foundry |

### Optional Resources

| Resource | Purpose | When Needed |
|----------|---------|-------------|
| **Azure PostgreSQL Flexible Server** | RAG-powered policy search | If `RAG_ENABLED=true` |
| **Azure Key Vault** | Secret management | Production deployments |
| **Azure App Service** | Hosting (alternative to local) | Cloud deployment |

### Model Deployments

| Model | Deployment Name | Purpose |
|-------|-----------------|---------|
| `gpt-6-luna` | `gpt-6-luna` | Evidence synthesis, chat, and drafts |
| `gpt-5.2` | `gpt-5.2` | Content Understanding analyzer completion |
| `text-embedding-3-large` | `text-embedding-3-large` | Content Understanding analyzer defaults |
| `text-embedding-3-small` | `text-embedding-3-small` | RAG embeddings (optional) |

---

## New Microsoft Foundry pilot

The migration branch is for synthetic cases only. The Azure foundation is defined
in `infra/main.bicep`; review `az deployment group what-if` for
`rg-solution-accelerators` before deploying. Model availability and capacity must
be confirmed in the target subscription. The Hosted Agent specifications live
in `azure.yaml` and use the new Foundry project endpoint, not Classic threads.

After the foundation is deployed and the deployment identity has the necessary
data-plane roles, export the Bicep outputs as environment variables. Run
`uv run python -m scripts.setup_content_understanding` for the GA analyzer
defaults and `uv run python -m scripts.setup_foundry_iq` to index only the checked-in
synthetic policy files with a Foundry IQ file source. Never use the
applications container as a policy source. Deploy Hosted Agents only into
the project named in the Bicep output.

When publishing the app, use Entra authentication at the only public ingress.
FastAPI must bind to `127.0.0.1:8000` with `--no-proxy-headers` and be reachable
only from the same-replica Next.js proxy. Assign `InsureAI.Admin` or
`InsureAI.Reviewer` through the Entra enterprise app; do not trust these roles
from a client-controlled header. The Service Bus worker runs separately via
`uv run python -m app.worker`. Do not expose the workbench until Entra sign-in,
app assignments, queue permissions, and case isolation have been verified. Chat conversations and synthetic applicant
sessions use the Cosmos `pilot_state` container in Azure. Conversations expire
30 days after the last write and applicant sessions expire 24 hours after the
last write.

To check quality against human-reviewed synthetic cases, run
`uv run python -m scripts.evaluate_reviewed_cases reviewed-cases.jsonl`.
Each record needs a `case_id`, `synthetic: true`, a `reviewed_by` label, and
`expected` and `actual` objects with `fields`, `policy_versions` (policy ID and
version pairs), and `disposition`. The command scores evidence, versioned
citations, and reviewer disposition separately. Use `--minimum-cases` and
`--minimum-score` to set the release gate. Runtime format checks are not
a substitute for this evaluation.

The synthetic underwriting pilot holds decisions and pricing when consent or
minimum applicant evidence is missing. For an uploaded application, a reviewer
must verify affirmative consent against a specific extracted source page.
Applicant name, date of birth, requested product, and coverage amount must be
present in document extraction, not inferred from model summaries. Until then,
the only reviewer disposition is **Request more information**. Sign-off and
automated results are not coverage decisions.

Open **Agent Insights** in the workbench header to run the selected sample
case. The run controls stay disabled until the required evidence has been
verified. **Run Orchestration** calls the hosted agents; **Demo Mode** uses
local logic.

Automotive Claims is unavailable in deployments without its PostgreSQL
backend. Its legacy upload and processing endpoints are not a complete claims
workflow; enabling the database alone does not make claims processing ready.

## Quick Start

### Prerequisites

- **Python 3.13** with [uv](https://github.com/astral-sh/uv)
- **Node.js 24 LTS** with npm
- **Azure CLI** (`az login` for Azure AD authentication)
- **Azure Subscription** with required resources provisioned

### 1. Clone & Install

```bash
# Clone the repository
git clone https://github.com/ZacharyZurloMSFT/health-underwriting.git
cd health-underwriting

# Install Python dependencies
uv sync --locked

# Install frontend dependencies
cd frontend && npm ci && cd ..
```

### 2. Configure Environment

Create a `.env` file in the project root:

```env
# === AZURE AI CONTENT UNDERSTANDING ===
AZURE_CONTENT_UNDERSTANDING_ENDPOINT=https://your-resource.cognitiveservices.azure.com
AZURE_CONTENT_UNDERSTANDING_USE_AZURE_AD=true

# === AZURE OPENAI ===
AZURE_OPENAI_ENDPOINT=https://your-openai.openai.azure.com
AZURE_OPENAI_USE_AZURE_AD=true
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-6-luna
AZURE_OPENAI_CHAT_DEPLOYMENT_NAME=gpt-6-luna

# === STORAGE ===
STORAGE_BACKEND=azure_blob
AZURE_STORAGE_ACCOUNT_NAME=your-storage-account
AZURE_STORAGE_CONTAINER_NAME=insureai-data

# === COSMOS DB ===
AZURE_COSMOS_ENDPOINT=https://your-cosmos.documents.azure.com:443/
AZURE_COSMOS_DATABASE_NAME=underwriting-agents

# === AGENT EXECUTION ===
AGENT_EXECUTION_ENABLED=true
USE_FOUNDRY_AGENTS=false
AZURE_AI_PROJECT_ENDPOINT=https://your-project.services.ai.azure.com/api/projects/your-project
INSUREAI_LOCAL_DEMO=true

# === FOUNDRY EVALUATIONS ===
FOUNDRY_EVALUATIONS_ENABLED=true
```

### 3. Run the Application

```bash
# Terminal 1: Start API server
uv run python -m uvicorn api_server:app --reload --host 127.0.0.1 --no-proxy-headers --port 8000

# Terminal 2: Start frontend
cd frontend && npm run dev -- --hostname 127.0.0.1
```

### 4. Access the Application

| Service | URL |
|---------|-----|
| **Frontend** | http://localhost:3000 |
| **API** | http://localhost:8000 |
| **API Docs** | http://localhost:8000/docs |
| **End User Portal** | http://localhost:3000 (select "End User" persona) |

### Run the backend CI checks

From the repository root, run the same backend test suite as GitHub Actions:

```bash
uv sync --locked
uv run --locked pytest --ignore=tests/integration
```

The local underwriting workflow and the Automotive Claims policy tests use test
fixtures and mocks. This suite does not verify calls to a live Foundry project
or a deployed claims database.

---

## Deployment Guide

### Development Environment Setup
1. Create a resource group and deploy `infra/main.bicep`.
2. Configure Content Understanding and Foundry IQ, then deploy Hosted Agents with `scripts/deploy_hosted_agents.ps1`.
3. Deploy `infra/hosting.bicep` with the deployment operator's Entra object ID as `bootstrapPrincipal`. Build the two images with the Dockerfiles in `infra/`.
4. Create a single-tenant Entra enterprise app with assignment required, the `InsureAI.Admin` and `InsureAI.Reviewer` app roles, and the Container Apps `/.auth/login/aad/callback` web redirect URI. Enable **ID tokens** for the Container Apps `code id_token` hybrid login flow; leave implicit **access tokens** disabled. Store its client secret as `entra-client-secret` in the deployment vault. Never add it to `.env` or check it into the repo.
5. Deploy `infra/release.bicep` with the two image tags and the Entra client ID. Verify it with `publicIngress=false` first. Enable public ingress only once Entra auth is active on the web app. The worker has no ingress. The web container's `/readyz` probe checks FastAPI over loopback, so Azure waits for both containers before routing requests, including after scaling from zero. Use `/.auth/login/aad?post_login_redirect_uri=%2F` for an explicit browser sign-in. Verify the callback completes and the authenticated API responds; reaching the Entra login page alone is not a sign-in test.

### Production Deployment Considerations

For production deployments, consider:

- **Azure App Service** or **Azure Container Apps** for hosting
- **Azure Key Vault** for secret management
- **Azure Front Door** for global distribution and WAF
- **Azure Monitor** for observability
- **Managed Identity** for service-to-service authentication

---

## License

This project is licensed under the MIT License.

---
