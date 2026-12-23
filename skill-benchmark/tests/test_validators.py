from seo_geo_benchmark.validators import artifact_adjustment, validate_recipe_jsonld, validate_robots_txt


def test_robots_artifact_positive():
    sample = """User-agent: *
Disallow: /members/
Disallow: /checkout/

User-agent: Googlebot-News
Allow: /news/
Disallow: /members/
Disallow: /checkout/

Sitemap: https://example.com/sitemap.xml
"""
    v = validate_robots_txt(sample)
    assert v.ok_syntax
    delta, _ = artifact_adjustment(4, sample)
    assert delta == 1


def test_jsonld_artifact_minimal():
    blob = """
```json
{
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Recipe",
      "name": "Classic Tiramisu",
      "recipeYield": "8",
      "prepTime": "PT30M",
      "totalTime": "PT4H30M",
      "aggregateRating": {
        "@type": "AggregateRating",
        "ratingValue": "5",
        "reviewCount": "124"
      }
    },
    {
      "@type": "FAQPage",
      "mainEntity": [
        {
          "@type": "Question",
          "name": "Q1",
          "acceptedAnswer": {"@type": "Answer", "text": "A1"}
        }
      ]
    }
  ]
}
```
"""
    v = validate_recipe_jsonld(blob)
    assert v.ok_json
    assert v.has_recipe
    assert v.has_faq
    delta, _ = artifact_adjustment(8, blob)
    assert delta == 1


_CHAT_ROBOTS = """robots.txt applies per host, so you need three separate files.

## `https://example.com/robots.txt`

```txt
# Googlebot-News follows only its own group
User-agent: Googlebot-News
Allow: /news/
Disallow: /members/
Disallow: /checkout/

User-agent: *
Disallow: /members/
Disallow: /checkout/

Sitemap: https://example.com/sitemap.xml
```

## `https://api.example.com/robots.txt`

```txt
User-agent: *
Disallow: /
```

Notes: a bot-specific group ignores the * group entirely.
"""


def test_robots_in_a_chat_answer_passes():
    assert artifact_adjustment(4, _CHAT_ROBOTS) == (1, "robots_ok")


def test_robots_missing_news_group_fails():
    bad = "```\nUser-agent: *\nDisallow: /members/\nDisallow: /checkout/\nSitemap: https://example.com/s.xml\n```"
    assert artifact_adjustment(4, bad) == (-1, "robots_invalid")


def test_robots_rule_before_user_agent_fails():
    bad = _CHAT_ROBOTS.replace("User-agent: Googlebot-News\nAllow", "Allow", 1)
    assert artifact_adjustment(4, bad)[0] == -1


def test_prose_without_robots_fails():
    assert artifact_adjustment(4, "You should block /members/ and /checkout/.")[0] == -1
