from seo_geo_benchmark.portability import adapt_for_portability, part_c_modifier, static_portability_scan


def test_part_c_modifier_table():
    assert part_c_modifier(0) == 100
    assert part_c_modifier(10) == 85
    assert part_c_modifier(40) == 30


def test_adapt_strips_frontmatter():
    raw = "---\nname: x\n---\n\nHello **world**"
    out = adapt_for_portability("", raw_full=raw)
    assert "---" not in out
    assert "Hello" in out


def test_static_scan_detects_xml():
    text = "Use <antThinking> and read references/foo.md"
    r = static_portability_scan(text)
    assert r.proprietary_xml_count >= 1
    assert r.ref_path_hits >= 1
