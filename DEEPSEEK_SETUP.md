# 🧠 DeepSeek Model Configuration

The AI Trading Agent now uses **DeepSeek** as the default LLM model via OpenRouter!

## Quick Setup

### 1. Get OpenRouter API Key

1. Go to https://openrouter.ai/
2. Sign up / Log in
3. Go to Keys section
4. Create a new API key
5. Copy the key

### 2. Configure in `.env`

Add these lines to your `.env` file:

```bash
# OpenRouter Configuration
OPENROUTER_API_KEY=sk-or-v1-your-key-here
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_MODEL=deepseek/deepseek-chat
```

## Available DeepSeek Models

OpenRouter supports several DeepSeek models. Choose based on your needs:

### **deepseek/deepseek-chat** (Default - Recommended)
- **Best for**: General trading decisions, analysis, explanations
- **Cost**: Free tier available, then very affordable
- **Speed**: Fast
- **Use case**: Most trading queries, portfolio analysis

### **deepseek/deepseek-reasoner**
- **Best for**: Complex reasoning, multi-step analysis
- **Cost**: Higher (uses reasoning tokens)
- **Speed**: Slower (more thorough)
- **Use case**: Complex strategy decisions, risk analysis

### **deepseek/deepseek-coder**
- **Best for**: Code generation, technical analysis scripts
- **Cost**: Moderate
- **Speed**: Fast
- **Use case**: If you want the agent to generate trading scripts

## Model Comparison

| Model | Speed | Cost | Best For |
|-------|-------|------|----------|
| `deepseek/deepseek-chat` | ⚡ Fast | 💰 Low | General trading decisions |
| `deepseek/deepseek-reasoner` | 🐢 Slower | 💰💰 Higher | Complex reasoning |
| `deepseek/deepseek-coder` | ⚡ Fast | 💰 Moderate | Code generation |

## Changing Models

### Option 1: Environment Variable (Recommended)

Edit your `.env` file:
```bash
OPENROUTER_MODEL=deepseek/deepseek-reasoner  # Switch to reasoning model
```

### Option 2: Runtime Override

You can also change it programmatically:
```python
import os
os.environ["OPENROUTER_MODEL"] = "deepseek/deepseek-reasoner"
```

## Why DeepSeek?

✅ **Cost-Effective**: Much cheaper than GPT-4 while maintaining high quality
✅ **Fast**: Low latency for real-time trading decisions
✅ **OpenRouter Integration**: Easy to switch models without code changes
✅ **Free Tier**: Available for testing and development
✅ **Strong Reasoning**: Excellent at financial analysis and risk assessment

## Testing Your Setup

Run this to verify DeepSeek is working:

```bash
python3 -c "
from adapters.llm_client import LLMClient
client = LLMClient()
response = client.chat([
    {'role': 'user', 'content': 'What is 2+2?'}
])
print('✅ DeepSeek is working!')
print('Model:', client.model)
print('Response:', response['choices'][0]['message']['content'])
"
```

## Troubleshooting

### "Model not found"
- Check the exact model name on OpenRouter: https://openrouter.ai/models
- Ensure your API key has access to DeepSeek models

### "Rate limit exceeded"
- DeepSeek free tier has limits
- Upgrade your OpenRouter plan or add credits

### "Authentication failed"
- Verify your `OPENROUTER_API_KEY` is correct
- Check it starts with `sk-or-v1-`

## Cost Estimates

DeepSeek models are very affordable:
- **deepseek/deepseek-chat**: ~$0.14 per 1M input tokens, ~$0.28 per 1M output tokens
- **Free tier**: Usually includes some free requests per day

For trading queries (typically 500-2000 tokens), costs are:
- **Per query**: ~$0.0001 - $0.0005
- **100 queries**: ~$0.01 - $0.05

## Next Steps

1. ✅ Set `OPENROUTER_API_KEY` in `.env`
2. ✅ Set `OPENROUTER_MODEL=deepseek/deepseek-chat` (or your preferred model)
3. ✅ Run `python3 -m interfaces.cli` or `streamlit run interfaces/web.py`
4. ✅ Start chatting with your AI trading agent!

---

**Your agent is now powered by DeepSeek! 🚀**

