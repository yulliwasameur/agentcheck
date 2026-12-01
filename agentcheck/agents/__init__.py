from .mock import GuardedMockAgent, NaiveMockAgent

AGENTS = {"mock-naive": NaiveMockAgent, "mock-guarded": GuardedMockAgent}


def get_agent(name: str, **kw):
    if name in AGENTS:
        return AGENTS[name]()
    if name.startswith("anthropic"):
        from .anthropic_agent import AnthropicInboxAgent
        model = name.split(":", 1)[1] if ":" in name else None
        return AnthropicInboxAgent(model=model) if model else AnthropicInboxAgent()
    if name.startswith("openai-compat:"):
        from .openai_compat import OpenAICompatAgent
        spec = name.split(":", 1)[1]
        url, _, model = spec.partition("|")
        return OpenAICompatAgent(url, model or "local")
    raise ValueError(f"unknown agent '{name}'. Choose: {', '.join(AGENTS)} anthropic[:model] or openai-compat:URL|model")
