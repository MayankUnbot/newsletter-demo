"""
send_email.py — Send newsletter via Resend API

Usage:
    python tools/send_email.py \
        --html .tmp/newsletter_2026-03-14.html \
        --to "recipient@example.com" \
        --subject "Your AI just got a to-do list" \
        --from-name "The Signal"

Setup (one time):
    1. Sign up at https://resend.com (free — 3,000 emails/month)
    2. Go to API Keys → Create API Key
    3. Add to .env: RESEND_API_KEY=re_xxxxxxxxxxxx
    4. (Optional for business) Verify your domain in Resend → Domains
       Until then, use from: onboarding@resend.dev for testing
"""

import argparse
import base64
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

RESEND_API_URL = "https://api.resend.com/emails"


class HTMLStripper(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fed = []
        self._skip = False

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script"):
            self._skip = True

    def handle_endtag(self, tag):
        if tag in ("style", "script"):
            self._skip = False
        if tag in ("p", "br", "div", "tr", "h1", "h2", "h3", "h4", "li"):
            self.fed.append("\n")

    def handle_data(self, d):
        if not self._skip:
            self.fed.append(d)

    def get_data(self):
        text = "".join(self.fed)
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"[ \t]+", " ", text)
        return text.strip()


def extract_and_replace_images(html: str) -> tuple[str, list[dict]]:
    """
    Extract base64 data URIs from HTML, replace with cid: references.
    Returns (modified_html, list of Resend attachment dicts with content_id).
    Gmail and all major clients block data URIs — CID inline attachments are the standard fix.
    """
    attachments = []
    counter = [0]

    def replacer(match):
        mime_type = match.group(1)   # e.g. image/png
        b64_data   = match.group(2)   # the base64 string
        ext = mime_type.split("/")[-1]
        cid = f"img{counter[0]}"
        filename = f"{cid}.{ext}"
        counter[0] += 1

        attachments.append({
            "filename": filename,
            "content": b64_data,          # already base64
            "content_type": mime_type,
            "content_id": f"<{cid}>",     # Resend CID field
            "inline": True,
        })
        return f'src="cid:{cid}"'

    modified = re.sub(
        r'src="data:(image/[^;]+);base64,([^"]+)"',
        replacer,
        html,
    )
    return modified, attachments


def main():
    parser = argparse.ArgumentParser(description="Send newsletter via Resend API")
    parser.add_argument("--html", required=True, help="Path to HTML newsletter file")
    parser.add_argument("--to", required=True, help="Recipient email(s), comma-separated")
    parser.add_argument("--subject", required=True, help="Email subject line")
    parser.add_argument("--from-name", default="Newsletter", help="Sender display name")
    parser.add_argument("--from-email", default=None,
                        help="Sender email (default: onboarding@resend.dev for testing)")
    args = parser.parse_args()

    api_key = os.getenv("RESEND_API_KEY", "").strip()
    if not api_key:
        print("ERROR: RESEND_API_KEY not set in .env\nGet one free at: https://resend.com", file=sys.stderr)
        sys.exit(1)

    html_path = Path(args.html)
    if not html_path.exists():
        print(f"ERROR: HTML file not found: {args.html}", file=sys.stderr)
        sys.exit(1)

    html_content = html_path.read_text(encoding="utf-8")

    # Extract base64 images → CID inline attachments (required for Gmail compatibility)
    html_for_email, attachments = extract_and_replace_images(html_content)
    print(f"  Extracted {len(attachments)} inline image(s) as CID attachments")

    # Plain text fallback
    stripper = HTMLStripper()
    stripper.feed(html_for_email)
    plain_text = stripper.get_data()

    # From address
    from_email = args.from_email
    if not from_email:
        configured = os.getenv("RESEND_FROM_EMAIL", "").strip()
        # Strip inline comments that may be in the .env value
        configured = configured.split("#")[0].strip()
        from_email = configured if configured and "@" in configured and "yourdomain" not in configured else "onboarding@resend.dev"

    from_address = f"{args.from_name} <{from_email}>"
    recipients = [r.strip() for r in args.to.split(",") if r.strip()]

    print(f"Sending newsletter")
    print(f"  From:    {from_address}")
    print(f"  To:      {', '.join(recipients)}")
    print(f"  Subject: {args.subject}")

    payload = {
        "from": from_address,
        "to": recipients,
        "subject": args.subject,
        "html": html_for_email,
        "text": plain_text,
    }

    if attachments:
        payload["attachments"] = attachments

    response = requests.post(
        RESEND_API_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=60,
    )

    if response.status_code in (200, 201):
        data = response.json()
        print(f"Email sent successfully! ID: {data.get('id', 'unknown')}")
    else:
        try:
            error = response.json()
        except Exception:
            error = response.text
        print(f"ERROR: Resend API returned {response.status_code}: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
