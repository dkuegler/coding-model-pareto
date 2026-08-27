"""Figure verification delegated to a multimodal coding model.

The rendered PNG is sent to a vision-capable model so the model can confirm the
chart shows a scatter of points, a Pareto frontier overlay, a log cost axis, a
score axis and legible model labels. The endpoint (provider/model/base URL/key)
is resolved by the CLI; if a multimodal model is not selected, calls will fail.
"""

from __future__ import annotations

import base64
import json
import re
import urllib.request
from pathlib import Path

VERIFY_QUESTIONS = [
    ("scatter", "Is this a scatter or point chart of many models?"),
    ("frontier", "Is there a red Pareto frontier curve overlaid on the points?"),
    ("legend", "Are the points colored/legend-grouped by model family or provider?"),
    ("log_cost", "Is the x-axis a cost axis on a logarithmic scale?"),
    ("score", "Is the y-axis a benchmark metric shown as a percentage?"),
    ("labels", "Are individual model names labeled on the plot?"),
]


def _post(base_url: str, api_key: str, model: str, payload: dict, timeout: int = 300) -> dict:
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def verify_figure(path: str | Path, provider: str, model: str,
                  base_url: str | None = None, api_key: str | None = None) -> dict:
    path = Path(path)
    b64 = base64.b64encode(path.read_bytes()).decode()
    if not base_url:
        raise ValueError("verify_figure requires a base_url (resolution is done by the CLI)")
    if not api_key:
        raise ValueError("verify_figure requires an api_key (resolution is done by the CLI)")

    qa_lines = "\n".join(
        f"Q{i + 1}. {text}" for i, (_, text) in enumerate(VERIFY_QUESTIONS))
    prompt = (
        "You are verifying a data visualization. Examine the chart in the image.\n"
        "Answer EACH question on its own line, exactly:\n"
        "`Q<n><TAB>YES|NO<TAB>short reason`\n\n"
        f"{qa_lines}\n"
        "Q7. In one sentence, describe what this chart shows.\n"
    )
    payload = {
        "model": model,
        "temperature": 0.0,
        "max_tokens": 2000,
        "chat_template_kwargs": {"enable_thinking": False},  # deterministic answers
        "messages": [{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url",
                 "image_url": {"url": f"data:image/png;base64,{b64}"}},
            ],
        }],
    }
    text = ""
    for attempt in range(3):
        try:
            data = _post(base_url, api_key, model, payload)
        except urllib.error.HTTPError:
            # some OpenAI-compatible endpoints reject chat_template_kwargs
            if "chat_template_kwargs" in payload:
                payload.pop("chat_template_kwargs")
                continue
            raise
        text = data["choices"][0]["message"].get("content") or ""
        answers = _parse_answers(text)
        if any(answers.values()):
            break
        text = ""  # model replied with nothing usable; retry
    else:
        answers = _parse_answers(text)
    if not text:
        answers = {name: None for name, _ in VERIFY_QUESTIONS}

    description = " ".join(text.splitlines()[-3:])[-600:] or text[:600]
    checks = [(name, answers[name] == "YES", q, answers[name]) for name, q in
              [(n, q) for n, q in VERIFY_QUESTIONS]]
    passed = {name: (answers[name] == "YES") for name, _ in VERIFY_QUESTIONS}
    critical_ok = passed.get("scatter") and passed.get("frontier")
    verdict = "PASS" if critical_ok else "WARN"

    return {
        "provider": provider,
        "model": model,
        "image": str(path),
        "verdict": verdict,
        "checks": checks,
        "answers": answers,
        "description": description,
    }


def _parse_answers(text: str) -> dict:
    answers = {name: None for name, _ in VERIFY_QUESTIONS}
    for i, (name, _) in enumerate(VERIFY_QUESTIONS, start=1):
        m = re.search(rf"Q{i}\s*[:.\-]?\s*(YES|NO)", text or "", flags=re.IGNORECASE)
        if m:
            answers[name] = m.group(1).upper()
    return answers