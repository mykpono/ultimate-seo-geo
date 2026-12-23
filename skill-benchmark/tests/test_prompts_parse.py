from seo_geo_benchmark.judge import extract_prompt_section_md
from seo_geo_benchmark.prompts_parse import L5_PROMPT_INDICES, load_layer4_prompts, load_l5_prompts


def test_layer4_loads_twenty():
    ps = load_layer4_prompts()
    assert len(ps) == 20
    assert [p.index for p in ps] == list(range(1, 21))
    assert all(p.user_message for p in ps)


def test_prompt_section_stops_at_next_prompt():
    sec = extract_prompt_section_md(1)
    assert "llms.txt" in sec and "## Prompt 2" not in sec
    assert "## Prompt type summary" not in extract_prompt_section_md(19)


def test_l5_subset():
    l5 = load_l5_prompts()
    assert [p.index for p in l5] == list(L5_PROMPT_INDICES)
