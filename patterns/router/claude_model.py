"""Plug a real model into the router: a ``LanguageModel`` backed by Claude.

Optional. Install the extra and sign in first:

    pip install -e ".[llm]"
    ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart

Then:

    from patterns.router.claude_model import ClaudeModel
    from patterns.router.support_router import DEFAULT_HANDLERS, SupportRouter

    router = SupportRouter(ClaudeModel(), DEFAULT_HANDLERS)
    print(router.handle("My parcel says delivered but it never arrived"))

The router still validates whatever comes back, so the model can only
ever choose from the closed list of intents.
"""

from __future__ import annotations


class ClaudeModel:
    def __init__(self, model: str = "claude-opus-5-6", client=None) -> None:
        if client is None:
            import anthropic  # imported lazily so the tests never need it

            client = anthropic.Anthropic()
        self.client = client
        self.model = model

    def complete(self, prompt: str) -> str:
        response = self.client.beta.messages.create(
            model=self.model,
            max_tokens=2000,
            # Classification is a simple task, so low effort keeps it fast and cheap.
            output_config={"effort": "low"},
            # If a request is declined, let the API retry it on a fallback model.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            messages=[{"role": "user", "content": prompt}],
        )
        if response.stop_reason == "refusal":
            return ""  # fails validation, so the router falls back to "unclear"
        return "".join(block.text for block in response.content if block.type == "text")
