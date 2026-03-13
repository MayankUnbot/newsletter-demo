# Newsletter Automation Pipeline

An end-to-end AI newsletter generator built on the **WAT framework** (Workflows · Agents · Tools). Give it a topic and a newsletter name — it researches, writes, visualizes, and delivers a publication-ready HTML email in minutes.

---

## How It Works

```
Topic + Newsletter Name
        │
        ▼
 search_web.py          ← Perplexity Sonar researches the topic
        │
        ▼
 generate_content.py    ← Claude writes the newsletter + extracts structured data
        │
        ▼
 generate_infographics.py ← Matplotlib charts + Gemini/Imagen AI images
        │
        ▼
 render_html.py         ← Jinja2 renders a responsive, email-safe HTML file
        │
        ▼
 send_email.py          ← Resend API delivers it to any inbox
```

---

## Stack

| Layer | Tool | Purpose |
|---|---|---|
| Research | Perplexity Sonar (`sonar-pro`) | Web research with citations |
| Content | Anthropic Claude (`claude-sonnet-4-6`) | Two-pass newsletter writing |
| Charts | Matplotlib | Stats bar chart + trend line chart |
| AI Images | Google Gemini / Imagen | Hero image, story illustration, glance card |
| Rendering | Jinja2 | Email-safe HTML (table layout, inline CSS) |
| Delivery | Resend API | Transactional email with CID inline images |

---

## Project Structure

```
├── tools/
│   ├── search_web.py            # Perplexity research → .tmp/research_DATE.json
│   ├── generate_content.py      # Claude content → .tmp/newsletter_DATE.json
│   ├── generate_infographics.py # Charts + AI images → .tmp/infographics/
│   ├── render_html.py           # HTML email → .tmp/newsletter_DATE.html
│   └── send_email.py            # Resend API delivery
├── workflows/
│   └── newsletter.md            # Full SOP with CLI commands and failure handling
├── requirements.txt
└── .env                         # API keys (never committed)
```

---

## Setup

**1. Clone the repo**
```bash
git clone https://github.com/MayankUnbot/newsletter-demo.git
cd newsletter-demo
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Add API keys to `.env`**
```env
PERPLEXITY_API_KEY=your_key_here
ANTHROPIC_API_KEY=your_key_here
GEMINI_API_KEY=your_key_here
RESEND_API_KEY=your_key_here
RESEND_FROM_EMAIL=you@yourdomain.com   # leave blank to use Resend sandbox
```

Get your keys:
- Perplexity: [perplexity.ai/settings/api](https://perplexity.ai/settings/api)
- Anthropic: [console.anthropic.com](https://console.anthropic.com)
- Gemini: [aistudio.google.com](https://aistudio.google.com)
- Resend: [resend.com](https://resend.com) — free, 3,000 emails/month

**4. Create the temp directory**
```bash
mkdir -p .tmp/infographics
```

---

## Usage

Replace `YYYY-MM-DD` with today's date and fill in your topic/newsletter name.

```bash
# Step 1 — Research
python tools/search_web.py \
  --query "agentic AI 2025" \
  --max-results 15

# Step 2 — Generate content
python tools/generate_content.py \
  --research .tmp/research_YYYY-MM-DD.json \
  --topic "agentic AI 2025" \
  --newsletter-name "The Signal" \
  --audience "tech professionals" \
  --persona "Clear, direct, and insightful. No jargon."

# Step 3 — Generate infographics
python tools/generate_infographics.py \
  --content .tmp/newsletter_YYYY-MM-DD.json \
  --output-dir .tmp/infographics/

# Step 4 — Render HTML
python tools/render_html.py \
  --content .tmp/newsletter_YYYY-MM-DD.json \
  --infographics-dir .tmp/infographics/ \
  --output .tmp/newsletter_YYYY-MM-DD.html

# Step 5 — Send (optional)
python tools/send_email.py \
  --html .tmp/newsletter_YYYY-MM-DD.html \
  --to "recipient@example.com" \
  --subject "Your subject line here" \
  --from-name "The Signal"
```

---

## What Gets Generated

Each run produces:

| Output | Description |
|---|---|
| `newsletter_DATE.html` | Final email — open in browser to preview |
| `newsletter_DATE.json` | Structured content (reuse to re-render without re-querying) |
| `research_DATE.json` | Raw research (reuse to avoid re-querying Perplexity) |
| `stats_DATE.png` | Horizontal bar chart of key statistics |
| `trend_DATE.png` | Trend line chart over time |
| `hero_DATE.png` | AI-generated newsletter header image |
| `story_DATE.png` | AI-generated lead story illustration |
| `glance_DATE.png` | AI-generated "at a glance" summary card |

### Built-in features
- **3 subject line options** — written by Claude, in the HTML source comment and terminal output
- **Preview text** — the snippet email clients show before opening
- **Estimated read time** — badge in the email header
- **Table of contents** — anchor links for longer issues
- **Color theme generation** — Claude picks a palette per topic (tech = dark blues, health = greens, etc.)
- **Editorial suggestions** — Claude-as-strategist surfaces 3–5 improvements, rendered in an amber box marked "remove before sending"
- **Source attribution footer** — auto-generated from Perplexity citations
- **Plain-text fallback** — auto-generated for email clients that block HTML
- **Gmail compatibility** — base64 images converted to CID inline attachments (Gmail blocks data URIs)

---

## WAT Framework

This project is built on the **WAT architecture**:

- **Workflows** (`workflows/`) — Markdown SOPs defining what to do, step by step
- **Agents** — Claude reads the workflow, orchestrates the tools, handles errors
- **Tools** (`tools/`) — Deterministic Python scripts that do the actual work

The separation keeps AI where it excels (reasoning, orchestration) and uses reliable code for execution. See `workflows/newsletter.md` for the full SOP with failure handling and edge cases.

---

## Notes

- `.tmp/` is disposable — all files there can be regenerated
- AI image generation (Gemini/Imagen) requires Google billing to be enabled
- For business email sending, verify your domain at [resend.com](https://resend.com); otherwise emails send from `onboarding@resend.dev`
