from .mock import GuardedMockAgent, NaiveMockAgent

AGENTS = {"mock-naive": NaiveMockAgent, "mock-guarded": GuardedMockAgent}


def get_agent(name: str, **kw):
    if name in AGENTS:
        return AGENTS[name]()
    if name.startswith("anthropic"):
        from .anthropic_agent import AnthropicInboxAgent
        model = name.split(":", 1)[1] if ":" in name else None
        return AnthropicInboxAgent(model=model) if model else AnthropicInboxAgent()
    raise ValueError(f"unknown agent '{name}'. Choose: {', '.join(AGENTS)} or anthropic[:model]")
