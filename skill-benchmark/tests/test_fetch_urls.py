from seo_geo_benchmark.fetch import _repo_paths


def test_github_repo_to_raw_urls():
    urls = _repo_paths("https://github.com/octocat/Hello-World")
    assert "https://raw.githubusercontent.com/octocat/Hello-World/main/SKILL.md" in urls
    assert "https://raw.githubusercontent.com/octocat/Hello-World/master/README.md" in urls
