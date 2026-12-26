# DPX — GPT Actions Integration

Puts DPX inside ChatGPT as a Custom GPT with Actions: price settlements, check oracle status, score ESG risk and run settlements from a ChatGPT conversation. Users need ChatGPT Plus, Team or Enterprise to use Custom GPTs with Actions.

## Setup

1. Go to [chatgpt.com](https://chatgpt.com) → **Explore GPTs** → **Create** → **Configure**.
2. **Instructions:** paste the contents of [`gpt-instructions.md`](./gpt-instructions.md).
3. **Actions** → **Create new action** → paste the contents of [`openapi-action.yaml`](./openapi-action.yaml) into the schema editor, or import it from its raw GitHub URL.
4. **Authentication:** None. The oracle endpoints are public; settlement execution is sandbox by default.
5. Save, then try in the Preview pane:
   - "What's the fee to settle $500,000 USD to EUR?"
   - "Is the oracle stable right now?"
   - "Get the ESG score for 0x742d35Cc6634C0532925a3b8D4C9C9a5b3e0b0c2"

## What's in this folder

| File | What it is |
|---|---|
| `openapi-action.yaml` | GPT-optimized OpenAPI spec (v2): oracle status, fee quote, fee schedule, ESG score and settlement |
| `gpt-instructions.md` | System instructions for the Custom GPT |

## Links

- [ChatGPT GPT Builder](https://chatgpt.com/gpts/editor)
- [OpenAI Actions documentation](https://platform.openai.com/docs/actions)
- [DPX docs: GPT Actions](https://docs.untitledfinancial.com/integrations/gpt-actions/)
