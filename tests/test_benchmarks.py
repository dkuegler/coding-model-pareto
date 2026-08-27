from codingpareto.collectors import OpenRouterAA
from codingpareto.collectors.benchmarks import (
    extract_aa_rows, clean_model_id, tbench_records, swebench_data,
    livecodebench_rows, benchlm_rows, rsc_array, llm_stats_catalog,
    llm_stats_rows, LlmStatsCodeIndex, LlmStatsSweBenchPro)


def test_extract_aa_rows():
    models = [
        {"id": "openai/gpt-5.6-sol",
         "benchmarks": {"artificial_analysis": {"coding_index": 77.4}}},
        {"id": "anthropic/claude-opus-5:batch",
         "benchmarks": {"artificial_analysis": {"coding_index": 78.0}}},
        {"id": "bigtech/no-score",
         "benchmarks": {"artificial_analysis": {"coding_index": None}}},
        {"id": "bigtech/no-bench"},
    ]
    rows = extract_aa_rows(models, OpenRouterAA())
    assert len(rows) == 2
    assert rows[0]["model"] == "openai/gpt-5.6-sol"
    assert rows[0]["score"] == 77.4
    assert rows[0]["benchmark"] == "aa_coding_index"
    assert rows[0]["source"] == "openrouter_aa"
    # :batch variant cleaned and deduplicated away
    assert rows[1]["model"] == "anthropic/claude-opus-5"


def test_clean_model_id():
    assert clean_model_id("openai/gpt-5:batch") == "openai/gpt-5"
    assert clean_model_id("openai/gpt-5") == "openai/gpt-5"
    assert clean_model_id("openai/gpt-5:cpx") == "openai/gpt-5"


def test_tbench_records():
    import json
    rec = {"id": "x", "rank": 1, "metadata": {
        "agent_display": {"label": "Codex"},
        "model_display": {"label": "GPT-5.5"}},
        "metrics": {"accuracy": 83.15, "total_cost_usd": 2059.19, "n_trials": 445}}
    blob = json.dumps(rec)
    # simulate an RSC chunk that embeds the record as escaped JSON text
    escaped = blob.replace("\\", "\\\\").replace('"', '\\"')
    html = '<script>self.__next_f.push([1,"' + escaped + '"])</script>'
    recs = tbench_records(html)
    assert len(recs) == 1
    assert recs[0]["metrics"]["accuracy"] == 83.15
    assert recs[0]["metadata"]["agent_display"]["label"] == "Codex"


def test_swebench_data():
    import json as j
    fake_page = "<script>const a=1;</script><script>" + j.dumps([
        {"name": "Other", "results": []},
        {"name": "Verified", "results": [
            {"name": "Model A (high)", "resolved": 76.8, "cost": 300.0,
             "per_instance_details": {f"i{i}": {} for i in range(500)}}]}]) + "</script>"
    data = swebench_data(fake_page)
    assert [c["name"] for c in data] == ["Other", "Verified"]
    assert data[1]["results"][0]["resolved"] == 76.8


def test_livecodebench_rows():
    payload = {
        "models": [{"model_name": "deepseek-chat", "model_repr": "DeepSeek-V3"}],
        "performances": [
            {"model": "DeepSeek-V3", "pass@1": 100.0, "difficulty": "easy"},
            {"model": "DeepSeek-V3", "pass@1": 60.0, "difficulty": "hard"},
            {"model": "Other", "pass@1": None},
            {"model": "", "pass@1": 50.0},
        ],
    }
    rows = livecodebench_rows(payload)
    assert len(rows) == 1
    assert rows[0]["model"] == "DeepSeek-V3"
    assert rows[0]["score"] == 80.0
    assert rows[0]["n_tests"] == 2


def test_benchlm_rows():
    data = {
        "models": [
            {"model": "A", "categoryScores": {"coding": 81.41, "reasoning": 40}},
            {"model": "B", "categoryScores": {"coding": None}},
            {"model": "C", "categoryScores": {}},
        ],
    }
    rows = benchlm_rows(data)
    assert rows == [{"model": "A", "score": 81.41}]


def test_rsc_array():
    import json as j
    rec = {"model": "Claude Opus 5 (High)", "avgScore": {"value": 0.12}}
    escaped = j.dumps({"rows": [rec]}).replace("\\", "\\\\").replace('"', '\\"')
    html = '<script>self.__next_f.push([1,"' + escaped + '"])</script>'
    arr = rsc_array(html, '"rows"')
    assert arr == [rec]


def test_llm_stats_catalog():
    import json as j
    recs = [
        {"model_id": "gpt-5", "name": "GPT-5", "swe_bench_verified_score": 0.8},
        {"model_id": "claude-fable-5", "name": "Claude Fable 5",
         "swe_bench_verified_score": 0.95},
    ]
    escaped = j.dumps(recs).replace("\\", "\\\\").replace('"', '\\"')
    html = '<script>self.__next_f.push([1,"' + escaped + '"])</script>'
    cat = llm_stats_catalog(html)
    assert cat == recs


def test_llm_stats_catalog_ignores_non_catalog_arrays():
    import json as j
    other = [{"foo": 1}, {"foo": 2}]
    recs = [{"model_id": "gpt-5", "name": "GPT-5", "index_code": 42.0}]
    esc = lambda v: j.dumps(v).replace("\\", "\\\\").replace('"', '\\"')
    html = ('<script>self.__next_f.push([1,"' + esc(other) + '"])</script>'
            '<script>self.__next_f.push([1,"' + esc(recs) + '"])</script>')
    assert llm_stats_catalog(html) == recs


def test_llm_stats_rows_frac_scales_to_percent():
    recs = [
        {"model_id": "gpt-5", "name": "GPT-5", "swe_bench_pro_score": 0.8},
        {"model_id": "claude-fable-5", "name": "Claude Fable 5",
         "swe_bench_pro_score": None},
        {"no_id": 1, "swe_bench_pro_score": 0.5},
    ]
    rows = llm_stats_rows(recs, "swe_bench_pro_score", frac=True)
    assert rows == [{"model": "gpt-5", "score": 80.0}]


def test_llm_stats_rows_index_code_not_rescaled():
    recs = [{"model_id": "gpt-5", "name": "GPT-5", "index_code": 33.1}]
    rows = llm_stats_rows(recs, "index_code")
    assert rows == [{"model": "gpt-5", "score": 33.1}]


def test_llm_stats_sources_metadata():
    assert LlmStatsCodeIndex().benchmark == "llmstats_index_code"
    assert LlmStatsSweBenchPro().field == "swe_bench_pro_score"
    assert LlmStatsSweBenchPro().source_url.startswith("https://llm-stats.com")