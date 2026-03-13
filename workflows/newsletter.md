# Newsletter Automation Workflow

## Objective
Given a topic and newsletter name, produce a publication-ready HTML newsletter with AI-generated infographics, data charts, subject line options, preview text, estimated read time, and editorial suggestions.

## Inputs

| Input | Required | Default | Notes |
|---|---|---|---|
| `topic` | Yes | — | E.g. "AI regulation 2025" — be specific, not broad |
| `newsletter_name` | Yes | — | E.g. "The Signal", "Qubit Weekly" |
| `audience` | No | "general professional audience" | Shapes tone and assumed knowledge level |
| `persona` | No | "Clear, direct, and insightful. No jargon." | Voice/tone instructions for Claude |
| `max_results` | No | 15 | Number of Perplexity research results to pull |

## Pre-flight Checks

Before running, verify:
1. `.env` contains `PERPLEXITY_API_KEY` (required for research)
2. `.env` contains `ANTHROPIC_API_KEY` (required for content generation)
3. `.env` contains `GEMINI_API_KEY` (required for Nano Banana 2 image generation)
4. Python packages are installed: `pip install -r requirements.txt`
5. `.tmp/` and `.tmp/infographics/` directories exist — create if not:
   ```
   mkdir -p .tmp/infographics
   ```

If API keys are missing, stop and tell the user which key is needed before proceeding.

## Execution Steps

Set `DATE` = today's date in `YYYY-MM-DD` format before running.

---

### Step 1: Research

```bash
python tools/search_web.py \
  --query "{topic}" \
  --max-results {max_results}
```

Output: `.tmp/research_{DATE}.json`

**Failure handling:**
- If result count < 3: stop, tell the user the topic returned too few results, suggest a more specific query
- If result count < 8: warn the user but continue — the newsletter may be thinner than ideal
- If `PERPLEXITY_API_KEY` is missing or invalid: stop with a clear error message
- If network error: retry once after 5 seconds; if still failing, report and stop

---

### Step 2: Generate Content

```bash
python tools/generate_content.py \
  --research .tmp/research_{DATE}.json \
  --topic "{topic}" \
  --newsletter-name "{newsletter_name}" \
  --audience "{audience}" \
  --persona "{persona}"
```

Output: `.tmp/newsletter_{DATE}.json`

**Failure handling:**
- On HTTP 429 (rate limit): wait 60 seconds, retry once
- On malformed JSON output: retry the API call once with a stricter prompt
- If retry fails: print the raw output to terminal and stop — do not proceed to Step 3
- If `word_count` in output < 600: warn the user the newsletter is shorter than ideal

---

### Step 3: Generate Infographics

```bash
python tools/generate_infographics.py \
  --content .tmp/newsletter_{DATE}.json \
  --output-dir .tmp/infographics/
```

Output:
- `.tmp/infographics/stats_{DATE}.png` — key stats bar chart (matplotlib)
- `.tmp/infographics/trend_{DATE}.png` — trend line chart (matplotlib)
- `.tmp/infographics/hero_{DATE}.png` — hero header image (Nano Banana 2)
- `.tmp/infographics/story_{DATE}.png` — lead story illustration (Nano Banana 2)
- `.tmp/infographics/glance_{DATE}.png` — at-a-glance summary card (Nano Banana 2)

**Failure handling:**
- Individual chart failures are non-blocking — the script logs a warning and skips that chart
- `render_html.py` handles missing image files gracefully (omits that section)
- If ALL five images fail: warn the user but still proceed to Step 4

---

### Step 4: Render HTML

```bash
python tools/render_html.py \
  --content .tmp/newsletter_{DATE}.json \
  --infographics-dir .tmp/infographics/ \
  --output .tmp/newsletter_{DATE}.html
```

Output: `.tmp/newsletter_{DATE}.html`

**Failure handling:**
- Almost always caused by malformed content JSON — check Step 2 output first
- Verify `jinja2` is installed: `pip install jinja2`

---

### Step 5 (Optional): Send Email

Only run if the user explicitly asks to send.

```bash
python tools/send_email.py \
  --html .tmp/newsletter_{DATE}.html \
  --to "{recipient_email}" \
  --subject "{chosen_subject_line}" \
  --from-name "{newsletter_name}"
```

**Setup (one time):**
- Sign up at https://resend.com (free — 3,000 emails/month)
- Create an API key → add as `RESEND_API_KEY` in `.env`
- For testing: emails send from `onboarding@resend.dev` (no domain needed)
- For business: verify your domain in Resend → add as `RESEND_FROM_EMAIL` in `.env`

**Failure handling:**
- 403 error: check API key is correct
- "Domain not verified" error: use sandbox mode (leave RESEND_FROM_EMAIL blank) or verify domain at resend.com

---

## Outputs

| File | Description |
|---|---|
| `.tmp/newsletter_{DATE}.html` | **Final deliverable** — open in browser to preview, or send |
| `.tmp/infographics/stats_{DATE}.png` | Key stats horizontal bar chart |
| `.tmp/infographics/trend_{DATE}.png` | Trend over time line chart |
| `.tmp/infographics/hero_{DATE}.png` | AI-generated hero header image |
| `.tmp/infographics/story_{DATE}.png` | AI-generated lead story illustration |
| `.tmp/infographics/glance_{DATE}.png` | AI-generated at-a-glance summary card |
| `.tmp/newsletter_{DATE}.json` | Structured content (reusable for re-renders) |
| `.tmp/research_{DATE}.json` | Raw research (reusable to avoid re-querying Perplexity) |

## Post-Run: Report to User

After successful completion, tell the user:
1. Path to the HTML file
2. The 3 subject line options (from `newsletter["subject_lines"]`)
3. The preview text (from `newsletter["preview_text"]`)
4. Estimated read time (from `newsletter["meta"]["estimated_read_time_minutes"]`)
5. Editorial suggestions (from `newsletter["suggestions_for_user"]`)
6. Remind them that the amber "Suggestions" section in the HTML should be removed before sending

## Edge Cases

| Scenario | Handling |
|---|---|
| Topic is too broad (e.g. "technology") | Ask user to narrow it before running Step 1 |
| Re-run with same research | Skip Step 1; pass existing `.tmp/research_{DATE}.json` to Step 2 directly |
| Re-render with different audience/persona | Skip Steps 1–3; pass existing JSONs directly to Step 4 |
| Research returns mostly non-English results | Warn user; Claude will still work but quality may vary |
| Anthropic API outage | Stop pipeline; check status.anthropic.com |
| Topic has no numeric/trend data | `trend_points` will be empty; trend chart is skipped silently |
| Newsletter runs over 2,500 words | Claude truncates at `why_it_matters` section; `word_count` field reflects actual length |
| User wants to preserve a version | Copy HTML out of `.tmp/` manually — `.tmp/` is disposable and may be overwritten |
