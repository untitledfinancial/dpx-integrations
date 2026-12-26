# DPX Protocol — Agent Platform Integrations

This repo contains integration configs, tool definitions, and setup guides for connecting DPX to every major AI agent and automation platform.

**DPX** is a programmable settlement rail for AI agents and institutional treasuries — oracle-stabilised, ESG-scored, and live on Base mainnet.

## Integrations

| Platform | Directory | Type | Status |
|---|---|---|---|
| OpenAI GPT Actions | `gpt-actions/` | OpenAPI import | ✅ Ready |
| OpenAI Assistants API | `openai-assistants/` | Function calling | ✅ Ready |
| Amazon Bedrock | `amazon-bedrock/` | Action Group | ✅ Ready |
| Google Vertex AI | `google-vertex/` | Extension / Agent Builder | ✅ Ready |
| Vapi | `vapi/` | Custom tool functions | ✅ Ready |
| ElevenLabs | Starter kit available on request | Conversational AI | ✅ Live |
| LangChain | [PyPI: dpx-langchain](https://pypi.org/project/dpx-langchain/) | Python package | ✅ Live |
| CrewAI | [PyPI: dpx-crewai](https://pypi.org/project/dpx-crewai/) | Python package | ✅ Live |
| Python SDK | [PyPI: dpx-sdk](https://pypi.org/project/dpx-sdk/) | Python package | ✅ Live |
| Agent toolkit | [npm: @untitledfinancial/dpx-agent-toolkit](https://www.npmjs.com/package/@untitledfinancial/dpx-agent-toolkit) | npm package | ✅ Live |
| x402 payments | [npm: @untitledfinancial/dpx-x402](https://www.npmjs.com/package/@untitledfinancial/dpx-x402) | npm package | ✅ Live |
| Stripe | `stripe/` | Webhook bridge Worker + agent toolkit | ✅ Live |
| n8n | `n8n/` | HTTP nodes | ✅ Ready |
| Relevance AI | `relevance-ai/` | API tools | ✅ Ready |
| Microsoft Power Automate | `power-automate/` | HTTP connector | ✅ Ready |
| Salesforce Agentforce | `salesforce/` | External Services + Flow | ✅ Ready |
| MCP (Model Context Protocol) | `mcp.untitledfinancial.com/mcp` · [npm: @untitledfinancial/dpx-mcp](https://www.npmjs.com/package/@untitledfinancial/dpx-mcp) | 113 live tools | ✅ Live |

## Core endpoints

| Endpoint | URL |
|---|---|
| Oracle stability | `https://stability.untitledfinancial.com/reliability` |
| Fee quote | `https://stability.untitledfinancial.com/quote` |
| ESG score | `https://esg.untitledfinancial.com/esg-score` |
| Rail health | `https://stability.untitledfinancial.com/rail-status` |
| OpenAPI spec | `https://api.untitledfinancial.com/openapi.json` |
| MCP server | `https://mcp.untitledfinancial.com/mcp` |

All intelligence endpoints are public and require no API key. Settlement execution requires authentication — contact [case@untitledfinancial.com](mailto:case@untitledfinancial.com).

## Standard agent workflow

Every DPX-integrated agent should follow this settlement pattern:

```
1. Check oracle stability → proceed only if STABLE
2. Get ESG score for counterparty (if wallet known)
3. Get fee quote (amount + FX flag + ESG score)
4. Present breakdown: fee rate, net amount, quote expiry
5. Execute settlement on confirmation (authenticated)
```

## Quick start for developers

```bash
# Python (LangChain)
pip install dpx-langchain

# Python (CrewAI)
pip install dpx-crewai

# MCP (Claude, Cursor, Windsurf, etc.)
# Add to MCP config:
# { "url": "https://mcp.untitledfinancial.com/mcp" }

# OpenAI GPT — import OpenAPI from:
# https://api.untitledfinancial.com/openapi.json
```

## Settlement Authorization Clearance

New integrations go through a $0.01 USDC Settlement Authorization Clearance — a live handshake that confirms wallet connectivity and rails access before production traffic.

Start via MCP: `integration.verify` tool, or via API: `POST https://api.untitledfinancial.com/integration/verify`
