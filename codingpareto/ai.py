"""Optional AI integration.

Uses an OpenAI-compatible chat endpoint to assist the pipeline:
  * estimate missing token pricing for models not found in OpenRouter
  * write a short written analysis of the resulting frontier
  * (see vision.py for figure verification via a multimodal model)

The endpoint (provider/model/base URL/key) is resolved by the CLI (from
arguments, environment/.env, the opencode config, or an interactive picker).
"""

from __future__ import annotations

import json
import re
import urllib.request


class AIClient:
    def __init__(self, provider: str, model: str, base_url: str, api_key: str):
        self.provider = provider
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key

    def chat(self, prompt: str, system: str | None = None,
             max_tokens: int = 600, temperature: float = 0.2,
             enable_thinking: bool = True) -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        body: dict = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if not enable_thinking:
            body["chat_template_kwargs"] = {"enable_thinking": False}
        req = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Authorization": f"Bearer {self.api_key}",
                     "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.load(r)
        msg = data["choices"][0]["message"]
        text = msg.get("content") or msg.get("reasoning_content") or ""
        if not text:
            raise RuntimeError(f"No content returned from {self.provider}/{self.model}")
        return text.strip()

    def estimate_prices(self, missing: list[tuple[str, str]]) -> dict[str, float]:
        """Ask model for $/1M output-token prices for models lacking pricing."""
        if not missing:
            return {}
        lines = "\n".join(name for name, _ in missing)
        prompt = ("Give me the approximate API output price (USD per 1 million output "
                  "tokens) for each of these models, one per line, exactly as "
                  "`Model<TAB>price`. Only numbers.\n" + lines)
        max_tokens = max(1500, len(missing) * 60)
        out = self.chat(prompt, max_tokens=max_tokens, temperature=0.0,
                        enable_thinking=False)
        res: dict[str, float] = {}
        for ln in out.splitlines():
            ln = ln.strip()
            if not ln:
                continue
            parts = re.split(r"[\t|]", ln, maxsplit=1)
            if len(parts) == 2:
                name, val = parts
                try:
                    res[name.strip()] = float(re.search(r"[-\d.]+", val).group())
                    continue
                except (ValueError, AttributeError):
                    pass
            m = re.match(r"^\s*[\-\*\d\.\): ]*\s*([A-Za-z0-9][\w\-\. \(\)/]*?)\s*[\$:]?\s*([\d.]+)\s*$", ln)
            if m:
                try:
                    res[m.group(1).strip()] = float(m.group(2))
                except ValueError:
                    continue
        return res

    def write_analysis(self, frontier_rows: list[dict], benchmark: str, metric: str) -> str:
        if not frontier_rows:
            return "# Frontier analysis\n\n(No frontier points available.)\n"
        lines = "\n".join(
            f"- {r.get('model')}: score={r.get('score')}%  {metric}={r.get(metric, '')}"
            for r in frontier_rows)
        prompt = (f"Benchmark: {benchmark}. Price metric: {metric}. Benchmark is "
                  "reported as error (100 - score %, lower better). "
                  f"The Pareto frontier (best value: low cost, low benchmark error) is:\n{lines}\n\n"
                  "Write a concise 3-5 sentence market analysis of coding-model value, "
                  "highlighting the frontier models and any surprising omissions.")
        return self.chat(prompt, max_tokens=700, temperature=0.5)
