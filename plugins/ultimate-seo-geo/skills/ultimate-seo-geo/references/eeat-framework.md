<!-- Updated: 2026-11-30 | Review: 2027-05-30 -->

# E-E-A-T Evaluation Framework
## Updated per Google's helpful-content and generative AI guidance (checked 2026-11-30) and the Quality Rater Guidelines (Sept 2025; Dec 10, 2026)

---


**Contents:** Overview · E-E-A-T on every competitive page · What Google's Own Page Says · Main Content: the Four Rater Attributes · Deceptive Authorship · AI-Generated Content: Review Before Publishing · YMYL (Your Money or Your Life) · Experience (Weight: 20%) · Expertise (Weight: 25%) · Authoritativeness (Weight: 25%) · Trustworthiness (Weight: 30%) · September 2025 QRG Updates · Overall Scoring Guide · Improvement Recommendations by Score · Quick E-E-A-T Audit Checklist · E-E-A-T Scoring Framework · Content Quality Minimums · Readability Scoring · 2025 Spam Categories (QRG September 2025)

## Overview

E-E-A-T = **E**xperience, **E**xpertise, **A**uthoritativeness, **T**rustworthiness

**Trustworthiness** is the most important factor — assessed based on the other three plus direct trust indicators.

## E-E-A-T on every competitive page

> **This skill scores E-E-A-T on every competitive page, not only YMYL pages.**

That is this skill's audit practice, based on what sites reported after the December 2025 and May 2026 core updates: anonymous and generic content lost ground outside health and finance too. It is not a Google statement. Google has never said a core update "extended E-E-A-T" to all queries, and it does not describe what any core update targets beyond its pre-announcement notes. Do not tell a client that Google penalizes anonymous authorship; say that clear, accurate authorship is what Google's guidance asks for (see below).

## What Google's Own Page Says

Source: [Creating helpful, reliable, people-first content](https://developers.google.com/search/docs/fundamentals/creating-helpful-content) (checked 2026-11-30). When a third-party claim conflicts with this page, the page wins.

- **E-E-A-T is not itself a ranking factor.** Google's systems look for a mix of signals that align with it.
- **Trust is the most important element.** Experience, expertise and authoritativeness support trust, and a page need not show all of them.
- **More weight on YMYL topics**: health, financial stability, safety, and the welfare of society.
- **Quality raters do not control rankings**, and their ratings are not used directly in ranking.
- **Word count is not a signal.** Asked whether Google prefers a word count, the page answers no. Changing dates or adding and removing text to look fresh does not help either.
- **Who, How, Why.** Who created it (a byline that leads to background on the author), how it was made (including whether automation or AI was used, where a reader would reasonably ask), and why (to help people, not mainly to attract search visits).

## Main Content: the Four Rater Attributes

Google's page defines **main content** as any part of the page that directly helps it achieve its purpose. That includes the primary text and media, interactive features (calculators, tools, search), user contributions such as reviews and forum posts when they serve the purpose, tabbed or expandable sections, and the title and headings.

Raters are trained to judge main content on four attributes. Use them as the frame for a page-level content review; they are the attributes Google names, and any longer list of "signals" from a tool vendor is that vendor's own rubric.

| Attribute | What Google describes | Low example Google gives | What to check on the page |
|---|---|---|---|
| **Effort** | How much human work went into the content or the system behind it | Pages auto-generated from feeds; large amounts of generative AI text with no manual oversight or curation. Attribution does not replace original effort | Original analysis, testing, data, custom tools or media. Evidence a person curated and checked it |
| **Originality** | Unique information or perspective not already on other sites | Rewrites and summaries of other pages | What this page says that the top results do not |
| **Talent or skill** | Clear writing, well-produced video, tools that work | | Whether it is well made. Specialist credentials are not always needed: Google's example is someone sharing how they cleared snow from a driveway |
| **Accuracy** | Informational pages should be factually accurate | Easily verified factual errors | Facts, figures and dates against primary sources. YMYL content must be highly accurate and consistent with expert consensus |

`scripts/main_content_attributes.py` counts the evidence for each attribute in a page's HTML (0–3 each) and lists the claims to fact-check. It is display-only: originality and accuracy cannot be read from markup, so its output is where a human review starts, not a rating.

These four sit under Trust and do not replace the E-E-A-T weights below. When reporting, name the weakest attribute for the page and the specific addition that would raise it.

## Deceptive Authorship

Google's page names **AI-generated headshots, made-up names and false credentials** used to make content look written by human experts as deception. It says deception makes a page untrustworthy and is a signal of a low-quality page.

- **Never recommend inventing an author, persona or credential** to fill an authorship gap. A page with no named author is weaker than one with a real author, and stronger than one with a fake author.
- Acceptable fixes for a missing author: a real named person with a bio that can be checked, a real reviewer ("reviewed by"), or honest organizational authorship with an editorial policy.
- When auditing author pages, check that the person can be found outside the site (LinkedIn, publications, professional registers) and that listed credentials match. No script can verify identity, so report an unverifiable author as an open question for the owner, not as a confirmed fake.
- A stock or generated portrait is not proof on its own. Raise it only together with other signs: no external footprint, credentials that cannot be found, one "author" across unrelated topics.

## AI-Generated Content: Review Before Publishing

Source: [Google Search's guidance on using generative AI content](https://developers.google.com/search/docs/fundamentals/using-gen-ai-content) (updated October 1, 2026 with material from the rater guidelines; checked 2026-11-30).

- Using generative AI for research and structure is fine. Generating many pages without adding value may violate the scaled content abuse policy.
- **All AI-generated content should be manually fact-checked and reviewed before publishing.** Models predict likely text and can state things that are false.
- **The review covers metadata too**: title elements, meta descriptions, structured data and image alt text. Validate generated structured data against the feature's guidelines.
- Give readers context on how automation was used where they would expect it.
- **Ecommerce**: Merchant Center requires AI-generated images to carry IPTC `DigitalSourceType` `TrainedAlgorithmicMedia`, and AI-generated titles and descriptions to be labeled as such.
- The guide points to rater guideline sections 4.6.5 (scaled content abuse) and 4.6.6 (main content with little or no effort, originality or added value).

Apply this to the skill's own output: any title, description, schema or alt text this skill drafts is AI-generated, so hand it to the user as a draft to check, with facts marked for verification.

**Note on E-E-A-T weights:** Google publishes no numeric E-E-A-T weights, only that "trust is the most important" dimension. The weights below (20/25/25/30) are this skill's internal scoring model for consistency, not Google's published values.

---

## YMYL (Your Money or Your Life)

Topics requiring HIGHEST E-E-A-T standards (though E-E-A-T now matters everywhere):
- Health and safety
- Financial advice and transactions
- Legal information
- News and current events
- **Elections and civic trust** (added Sept 2025)
- **Democratic processes** (added Sept 2025)
- Groups of people (potential for harm)

---

## Experience (Weight: 20%)

First-hand knowledge and personal involvement with the topic.

**Why Experience is critical post-Dec 2025**: AI can generate expertise-sounding content but cannot fabricate genuine experience. This is the primary differentiator.

### Signals to Check
- [ ] Author has demonstrable first-hand experience with the topic
- [ ] Content includes original photos, screenshots, or data
- [ ] Case studies or real-world examples with specific, verifiable details
- [ ] Personal process documentation ("I did X, then Y, and found Z")
- [ ] Before/after results or outcome data with real numbers
- [ ] Specific anecdotes that couldn't be fabricated
- [ ] "I" statements and first-person narrative

### Scoring
- **Strong**: Multiple first-hand experience signals, original content, specific examples
- **Moderate**: Some personal experience evident, occasional first-hand signals
- **Weak**: Generic information, no personal touch, third-person only
- **None**: Clearly AI-generated or scraped content with no unique perspective

---

## Expertise (Weight: 25%)

Formal qualifications, training, and demonstrated knowledge depth.

### Signals to Check
- [ ] Author credentials relevant to topic (bio, certifications, degrees)
- [ ] Technical accuracy and depth appropriate for the target audience
- [ ] Claims supported by evidence or authoritative sources
- [ ] Specialized vocabulary used correctly and naturally
- [ ] Content is current with recent developments in the field
- [ ] Byline with author name and credentials visible on every piece

### Scoring
- **Strong**: Verified credentials, deep technical accuracy, cites primary research
- **Moderate**: Demonstrable knowledge, some credentials mentioned
- **Weak**: Surface-level information, no credentials, generic coverage
- **None**: Factual errors, misinformation, obviously inexpert coverage

---

## Authoritativeness (Weight: 25%)

Recognition by others as a go-to source.

### Signals to Check
- [ ] Site recognized as authority in its specific niche
- [ ] Author cited/mentioned by other authoritative sources
- [ ] Content has earned backlinks from relevant authoritative sites
- [ ] Industry awards, certifications, or accreditations visible
- [ ] Consistent publication history in the topic area
- [ ] Featured in recognized media outlets (interviews, quotes, mentions)
- [ ] Professional affiliations and memberships
- [ ] Speaker/conference presence in the field

### Scoring
- **Strong**: Widely recognized authority, cited by others, industry recognition
- **Moderate**: Growing recognition, some external validation
- **Weak**: No external recognition, little presence outside own site
- **None**: Negative reputation, known for misinformation

---

## Trustworthiness (Weight: 30%)

Most important factor — overall reliability, transparency, and honesty.

### Signals to Check
- [ ] Clear contact information (phone, email, or contact form)
- [ ] Physical address visible (especially for YMYL/local)
- [ ] Privacy policy and terms of service present and current
- [ ] HTTPS with valid SSL certificate and no mixed content
- [ ] Transparent about who creates content and editorial standards
- [ ] Customer reviews, testimonials, or social proof
- [ ] Corrections and update history visible when content changes
- [ ] No deceptive practices (hidden ads, clickbait, misleading claims)
- [ ] Clear distinction between paid content and editorial
- [ ] Return/refund policy (for e-commerce)

### Scoring
- **Strong**: Full transparency, verified business, positive external reputation
- **Moderate**: Good trust signals, minor gaps in transparency
- **Weak**: Missing key trust signals, limited transparency
- **None**: Deceptive practices, scam indicators, negative reviews dominant

---

## December 10, 2026 QRG (minor)
Google: no change to rating guidance. Reported additions: "Mildly Misleading Main Content" (5.2.3),
multi-part queries, Highly Meets+. Old content is not low quality by itself; a fake "updated" date is.

## September 2025 QRG Updates

### AI Content Assessment (NEW in Sept 2025)
Google raters now formally evaluate whether content appears AI-generated:
- AI content is **acceptable** if it demonstrates genuine E-E-A-T
- Low-quality AI content (generic, no unique value) is penalized

### Markers of Low-Quality AI Content (Penalized)
- Generic phrasing without specificity
- Lack of original insight or unique perspective
- No first-hand experience signals
- Factual inaccuracies or outdated information
- Repetitive structure across multiple pages
- No author attribution or expertise signals
- Sentences that "feel" like AI: "It's worth noting that...", "In today's world...", "As an AI language model..."

### New Spam Categories (Penalized)
- **Expired domain abuse**: Buying expired domains for their backlinks
- **Site reputation abuse**: Using reputable site to host low-quality content. Since August 28, 2026, enforcement differs inside the European Economic Area (see the table at the end of this file)
- **Scaled content abuse**: Mass-producing content without unique value

### Elections and Civic Trust (NEW — Sept 2025)
Added as YMYL category — content about elections, voting, democratic processes requires highest trust standards.

---

## Overall Scoring Guide

| Score | Description |
|---|---|
| 90-100 | Exceptional E-E-A-T — authority site, recognized expert, full transparency |
| 70-89 | Strong E-E-A-T — demonstrated expertise, good trust signals, some recognition |
| 50-69 | Moderate E-E-A-T — some signals present, meaningful room for improvement |
| 30-49 | Weak E-E-A-T — minimal signals, significant gaps to address |
| 0-29 | Very low E-E-A-T — no visible signals, potential trust issues or penalties |

---

## Improvement Recommendations by Score

### 0-29 (Critical — Fix Immediately)
1. Add contact information and about page with real identity
2. Establish author identity with name and credentials
3. Implement HTTPS
4. Remove any deceptive elements

### 30-49 (Major Gaps)
1. Add author bios with credentials on every article
2. Include first-hand experience signals (case studies, examples)
3. Seek external citations/mentions from relevant sources
4. Add customer testimonials or social proof

### 50-69 (Meaningful Improvement)
1. Deepen content with original research and proprietary data
2. Build topical authority through content clusters
3. Pursue industry recognition (speaking, publications)
4. Document processes and methodologies explicitly

### 70-89 (Optimization)
1. Maintain freshness with regular content updates
2. Expand author presence across platforms (LinkedIn, industry publications)
3. Pursue speaking and writing opportunities in your niche
4. Add video/multimedia demonstrating hands-on expertise

### 90-100 (Maintenance)
1. Continue publishing high-quality, original content
2. Monitor and respond to reputation issues promptly
3. Keep credentials and certifications current
4. Maintain active presence in your professional community

---

## Quick E-E-A-T Audit Checklist

### Author Page
- [ ] Author page exists at `/about/` or `/author/[name]/`
- [ ] Photo of the author (real, professional)
- [ ] Job title and relevant credentials
- [ ] Years of experience in the field
- [ ] Notable past employers or clients
- [ ] Published works or notable content
- [ ] External links: LinkedIn, professional website, publications
- [ ] Schema markup: Person schema with sameAs array

### Article Level
- [ ] Author byline visible above content
- [ ] Publication date visible
- [ ] Last-updated date visible (if content has been refreshed)
- [ ] Author bio blurb at bottom of article
- [ ] First-hand experience signals in body text
- [ ] External citations to primary sources (at least 3-5)
- [ ] Any original data, research, or unique insights

### Site Level
- [ ] Contact page with real contact method
- [ ] Privacy policy
- [ ] About page with organization description
- [ ] HTTPS enforced
- [ ] Editorial standards page (for publishers)

---

## E-E-A-T Scoring Framework

| Factor | Weight | Primary Signal | Fix If Absent |
|---|---|---|---|
| **Experience** | 20% | First-hand examples, original photos, real case studies | Add "I did X, found Y" sections; original screenshots |
| **Expertise** | 25% | Author credentials, technical accuracy, byline on every post | Add author bio with credentials and external links to their work |
| **Authoritativeness** | 25% | External citations, industry recognition, authoritative backlinks | Build mentions in niche publications; get quoted by journalists |
| **Trustworthiness** | 30% | Contact info, privacy policy, HTTPS, transparent corrections | Add contact page, privacy policy, clear editorial policy |

**Scoring formula**: Apply each factor weight to its 0–100 score, then sum.
Example: A page scoring 80/25/50/70 = (80×0.20) + (25×0.25) + (50×0.25) + (70×0.30) = 56/100.

## Content Quality Minimums

| Page Type | Word Floor | Keyword Placement |
|---|---|---|
| Blog post | 1,500+ words | Title, H1, first 100 words |
| Service page | 800+ words | Title, H1, first 100 words |
| Homepage | 500+ words | Primary value proposition above fold |
| Product page | 300+ words | Product name in title + H1 + first paragraph |

**Note**: Google explicitly states there is no minimum or maximum word count. These are floors — cover the topic comprehensively. Never pad content to hit a target.

## Readability Scoring

Flesch-Kincaid Grade Level is useful as a content quality diagnostic — not an SEO metric.

| Audience | Target FK Grade | Guideline |
|---|---|---|
| General consumer | Grade 7–9 | Short sentences, plain language, no jargon |
| SMB / professional | Grade 9–12 | Professional tone, some industry vocabulary |
| Technical / developer | Grade 12+ | Accurate terminology expected; don't simplify |

**How to check**: Paste into hemingwayapp.com or use Flesch-Kincaid in MS Word / Google Docs → Tools → Word count.

**Important**: Google does NOT use readability scores as a ranking factor (confirmed by John Mueller). Optimize for your audience's comprehension level, not to hit a grade-level number.

## 2025 Spam Categories (QRG September 2025)

Three new scalable spam categories added to the Quality Rater Guidelines:

| Category | Description | Risk |
|---|---|---|
| **Expired domain abuse** | Buying expired domains for backlink equity, publishing unrelated content | Manual action risk |
| **Site reputation abuse** | Using a reputable site's subdomain/subdirectory to host low-quality third-party content | Manual action risk |
| **Scaled content abuse** | Mass-producing content (AI or human) without genuine value to manipulate rankings | Algorithmic demotion |

**Site reputation policy in the EEA** (updated August 28, 2026): inside the European Economic Area, pages that fall under this policy may be treated as separate from the main domain and are not subject to manual action; earlier EEA manual actions under it are being lifted, and EEA sites have their own reconsideration process. Outside the EEA, manual action remains possible. For a site serving both, state which market a risk applies to.

**Spam policies cover AI answers** (since May 15, 2026): attempts to manipulate generative AI responses in Google Search are spam. See § 19 rule 10c.
