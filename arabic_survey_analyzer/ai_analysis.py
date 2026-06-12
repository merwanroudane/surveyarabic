# -*- coding: utf-8 -*-
"""
Optional LLM integration for deep qualitative analysis.

The library never requires an API: any function ``f(prompt: str) -> str``
can be passed as ``llm_callable`` to ``SurveyAnalyzer.run_text_analysis``.
This module only provides convenience builders.

Privacy note (مهم): لا تُرسل بيانات حساسة إلى خدمات خارجية دون موافقة
المشاركين؛ يُفضل استخدام نموذج محلي عند التعامل مع بيانات شخصية.
"""


def make_anthropic_callable(model="claude-sonnet-4-6", api_key=None,
                            max_tokens=1500):
    """Build an ``llm_callable`` backed by the Anthropic API.

    Requires ``pip install anthropic`` and an API key (argument or the
    ``ANTHROPIC_API_KEY`` environment variable).
    """
    import anthropic
    client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()

    def call(prompt):
        msg = client.messages.create(
            model=model, max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}])
        return "".join(b.text for b in msg.content if b.type == "text")

    return call


def make_openai_compatible_callable(base_url, model, api_key="not-needed",
                                    max_tokens=1500):
    """Build an ``llm_callable`` for any OpenAI-compatible endpoint --
    including local servers (Ollama, LM Studio, vLLM) for full privacy.

    Example (local Ollama)::

        llm = make_openai_compatible_callable(
            "http://localhost:11434/v1", model="qwen2.5")
        analyzer.run_text_analysis(llm_callable=llm)
    """
    from openai import OpenAI
    client = OpenAI(base_url=base_url, api_key=api_key)

    def call(prompt):
        res = client.chat.completions.create(
            model=model, max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}])
        return res.choices[0].message.content

    return call
