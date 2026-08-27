from codingpareto.merge import merge_rows
from codingpareto.normalize import canonical, family_of


def test_canonical_normalizes():
    assert canonical("gpt-5 (high)") == "gpt-5"
    assert canonical("OpenAI/GPT-5") == "openai-gpt-5"
    assert canonical("deepseek-v3.2-exp (Chat)") == "deepseek-v3-2-exp"


def test_family_detection():
    assert family_of("claude-sonnet-4-5") == "anthropic"
    assert family_of("qwen3-coder") == "alibaba"
    assert family_of("gpt-oss-120b") == "openai"


def test_merge_joins_on_canonical():
    bench = [{"model": "gpt-5 (high)", "benchmark": "polyglot", "score": 88.0,
              "cost_per_task": 0.13, "source": "aider"}]
    price = [{"model": "openai/gpt-5", "provider": "openai", "size_b": None,
              "price_in": 2.0, "price_out": 10.0, "source": "openrouter"}]
    out = merge_rows(bench, price)
    assert len(out) == 1
    assert out[0]["price_out"] == 10.0
    assert out[0]["family"] == "openai"


def test_merge_without_price():
    bench = [{"model": "mystery-model", "benchmark": "polyglot", "score": 50.0,
              "cost_per_task": 0.5, "source": "aider"}]
    out = merge_rows(bench, [])
    assert out[0]["price_out"] is None
    assert out[0]["cost_per_task"] == 0.5
