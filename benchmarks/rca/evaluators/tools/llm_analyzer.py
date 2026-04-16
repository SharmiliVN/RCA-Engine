import os
import requests
from groq import Groq
import logging

logger = logging.getLogger(__name__)

DEEPINFRA_API_KEY = os.getenv("DEEPINFRA_API_KEY")
DEEPINFRA_URL = os.getenv("DEEPINFRA_URL", "https://api.deepinfra.com/v1/openai/chat/completions")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_API_URL = os.getenv("GROQ_API_URL", "https://api.groq.com/openai/v1/chat/completions")

DEFAULT_MODEL = "microsoft/Phi-3-small-8k-instruct"


def analyze_with_llm(prompt, cfg):
    """
    Safe LLM analyzer:
    - Uses DeepInfra if API key available
    - Falls back to Groq if available
    - Falls back to MOCK response if no APIs
    """

    temperature = cfg.get("temperature", 0.1)
    max_tokens = cfg.get("max_tokens", 500)

    full_prompt = f"{cfg.get('guardrails', '')}\n\n{prompt}"

    logger.info(f"LLM prompt length: {len(full_prompt)}")

    # ✅ 1. Try DeepInfra (if API key exists)
    if DEEPINFRA_API_KEY:
        try:
            logger.info("Using DeepInfra LLM")

            response = requests.post(
                DEEPINFRA_URL,
                headers={"Authorization": f"Bearer {DEEPINFRA_API_KEY}"},
                json={
                    "model": DEFAULT_MODEL,
                    "messages": [{"role": "user", "content": full_prompt}],
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
                timeout=30
            )

            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]

        except Exception as e:
            logger.warning(f"DeepInfra failed: {e}")

    # ✅ 2. Try Groq (if API key exists)
    if GROQ_API_KEY:
        try:
            logger.info("Using Groq LLM")

            client = Groq(api_key=GROQ_API_KEY)

            response = client.chat.completions.create(
                model="llama3-8b-8192",
                messages=[{"role": "user", "content": full_prompt}],
                temperature=temperature,
                max_tokens=max_tokens
            )

            return response.choices[0].message.content

        except Exception as e:
            logger.warning(f"Groq failed: {e}")

    # ✅ 3. FINAL FALLBACK (IMPORTANT)
    logger.warning("No LLM available → using mock response")

    return f"""

    
STATUS: ⚠️ MOCK ANALYSIS

SUMMARY:
LLM service not configured. Returning deterministic RCA summary.

DETAILS:
- Pipeline executed successfully
- Validation results should be used for RCA
- Configure DEEPINFRA_API_KEY or GROQ_API_KEY for full analysis
"""