import os


class ModelClient:
    def complete(self, system, user):
        raise NotImplementedError


class MockClient(ModelClient):
    """Returns a scripted reply. Used ONLY to test the pipeline around the model."""
    def __init__(self, reply):
        self.reply = reply
        self.calls = []

    def complete(self, system, user):
        self.calls.append((system, user))
        return self.reply


class ClaudeClient(ModelClient):
    """Live model call. NOT TESTED in the build environment (no API key available there).
    Needs: pip install anthropic; env vars ANTHROPIC_API_KEY and ANTHROPIC_MODEL."""
    def __init__(self):
        self.model = os.environ.get("ANTHROPIC_MODEL")
        if not os.environ.get("ANTHROPIC_API_KEY") or not self.model:
            raise RuntimeError("Set ANTHROPIC_API_KEY and ANTHROPIC_MODEL environment variables.")
        import anthropic
        self.client = anthropic.Anthropic()

    def complete(self, system, user):
        msg = self.client.messages.create(
            model=self.model, max_tokens=500, system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
