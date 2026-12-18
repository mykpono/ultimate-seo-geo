<!-- Updated: 2026-11-30 | Review: 2027-05-30 -->

# Google's Generative AI Controls, Attribution and Google-Agent

Load when an owner asks how to appear in, or opt out of, Google's AI answers; when an AI answer misstates or misattributes the site; or when Google-Agent is being blocked. Everything here is from Google's own pages, checked 2026-11-30.

**Contents:** Google's Generative AI Controls · How Google AI Answers Pick and Attribute Sources · Allowing Google-Agent

---

## Google's Generative AI Controls

Source: [Control how your content is used for generative AI at Google](https://developers.google.com/search/docs/fundamentals/gen-ai-controls) (added November 24, 2026; checked 2026-11-30). Google separates two uses, and each control covers only part of them:

- **Training**: content used to build foundation models.
- **Grounding**: content retrieved at answer time, which can show a link to the page.

| Control | Where it is set | What it governs | What it does not do |
|---|---|---|---|
| **Search generative AI control** | Search Console settings | Grounding and display, links included, in AI Overviews, AI Mode and Discover | Does not affect training. Not a ranking or inclusion signal elsewhere in Search |
| **Google-Extended** | robots.txt | Training of Gemini models, and grounding in Gemini Apps and Vertex AI | Does not affect Search inclusion or ranking, AI Overviews or AI Mode |
| **GoogleOther** | robots.txt | Generic crawls for non-Search uses such as research | Tied to no specific product |
| **`nosnippet`, `max-snippet`, `data-nosnippet`** | Robots meta tag, `X-Robots-Tag` header, HTML attribute | Snippets, images and previews, including in AI Overviews and AI Mode. `nosnippet` and `max-snippet` can also keep the content from being a direct input to those answers | Does not affect training |
| **`noindex`** | Robots meta tag or header | Removes the page from Search, AI features included | |

How to use this in an audit:

- **A site missing from AI Overviews or AI Mode while ranking normally**: ask the owner to check the Search generative AI control in Search Console before anything else. It is a setting, not a page signal, so no script can read it. Then run `scripts/snippet_controls.py` for `nosnippet` and `max-snippet`.
- **An owner who wants out of AI answers but not out of Search**: set the Search generative AI control to exclude the site. Do not use `noindex`, and do not expect `Google-Extended` to do it.
- **An owner who wants out of training only**: `Google-Extended` in robots.txt. Say plainly that this leaves AI Overviews and AI Mode unchanged.
- **Paywalled content**: paywalled structured data together with `data-nosnippet` or `max-snippet`.
- Google says it intends to support the shared AI-training preference signal (`User-agent: __usage_ai-training`, from the IETF AIPREF work) in early 2027, read as a `Google-Extended` disallow when the site does not name `Google-Extended` itself ([announcement](https://developers.google.com/search/blog/2026/10/ai-training-control)). Until it ships, do not recommend it as a working control.

## How Google AI Answers Pick and Attribute Sources

Source: [Attribution and factuality in Search generative AI features](https://developers.google.com/search/docs/fundamentals/gen-ai-attribution-factuality) (added November 24, 2026; checked 2026-11-30).

1. **Results come from the Search index.** For AI Overviews, the ranked results are examined and their snippets passed to the model. A page with no eligible snippet has nothing to pass.
2. **Query fan-out** runs related searches (see the next section).
3. **Grounding and corroboration**: the model cites pages that support what it wrote.
4. **Display** balances relevance and quality with layout and source diversity.

Google shows no AI answer where a response could be unsafe, breach policy or lack consensus, for example sensitive YMYL topics or breaking news with little coverage. An absent AI answer on such a query is not a site defect.

What Google asks of site owners: pages indexed and eligible for a snippet, the site included in the Search Console setting above, helpful and reliable content, and facts kept current. It warns against changing a page's date unless the content changed substantially.

**When an AI answer misattributes or misstates the site**, the documented steps are:

1. Use the Feedback link under the AI response.
2. Correct the page itself and request a recrawl.
3. For urgent cases use the Removals tool. A removal lasts about six months and applies to all of Search, so treat it as a last resort.
4. For syndicated copies, ask the partner to block indexing.
5. Limit what can be shown with `nosnippet`, `data-nosnippet` or `max-snippet`.

---

## Allowing Google-Agent

Source: [Google's guide](https://developers.google.com/crawling/docs/crawlers-fetchers/allow-google-agent), added November 17, 2026; checked 2026-11-30.

Google-Agent acts for a user: it searches the site, filters, opens detail pages, adds to a cart or books. A firewall that challenges it breaks the task. Google's checklist for a WAF or CDN:

- Verify by the `Google-Agent` user agent plus an IP in Google's [user-triggered-agents.json](https://developers.google.com/static/crawling/ipranges/user-triggered-agents.json). Google is also testing signed requests (Web Bot Auth, identity `https://agent.bot.goog`); treat that as experimental.
- Put the allow rule ahead of data-center ASN blocks, managed bot rules and "block AI agents" categories.
- Skip CAPTCHAs and JavaScript challenges for verified requests, including in-page ones on search and form submission.
- Cover the whole journey: on-site search, filters, cart, booking, and the XHR, GraphQL and API endpoints behind them.
- Exempt the verified ranges from shared-IP rate limits, and keep the client IP and user agent intact through proxies and load balancers.

`scripts/ai_bot_logs.py --verify-ips` checks Google-Agent hits against that range file. `scripts/ai_bot_access.py` sends the token from this machine's IP, so a firewall that verifies by IP may answer it differently from the real agent.
