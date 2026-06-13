"""
API 3 (EXPORT) - Singing Bowl Buyer Email Finder & Gmail Sender
================================================================
STEP 1: Search for email IDs of buyers/purchasers of singing bowls
        from platforms like Google, Facebook, LinkedIn
STEP 2: Send them a presentation email via Gmail API

SETUP INSTRUCTIONS:
-------------------
1. Install dependencies:
   pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client requests beautifulsoup4 serpapi

2. Gmail API Setup:
   - Go to https://console.cloud.google.com/
   - Create a project → Enable Gmail API
   - Create OAuth 2.0 credentials → Download as 'credentials.json'
   - Place credentials.json in the same folder as this script

3. SerpAPI Setup (for Google search):
   - Sign up at https://serpapi.com/ (free tier: 100 searches/month)
   - Get your API key and paste it below

4. Add your presentation file path below
"""

import os
import base64
import json
import time
import re
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

# ─── CONFIG - FILL THESE IN ───────────────────────────────────────────────────

SERP_API_KEY = "5e581cd6685092085767803ba18128a463f6725b5fc30bf5c369021d66b4bfac"          # from serpapi.com
SENDER_EMAIL = "akshayzone46@gmail.com"            # your Gmail address
SENDER_NAME  = "Akshay Choudhary"                       # your name
PRESENTATION_FILE = "SingingBowl_Presentation_AkshayChoudhary.pdf"  # path to your file

# ─── SEARCH QUERIES ───────────────────────────────────────────────────────────

SEARCH_QUERIES = [
    'singing bowl buyers email contact site:linkedin.com',
    'wholesale singing bowl purchasers email',
    'singing bowl importer buyer email USA',
    'tibetan singing bowl distributor contact email',
    'crystal singing bowl shop owner email',
]

# ─── EMAIL TEMPLATE ───────────────────────────────────────────────────────────

EMAIL_SUBJECT = "Exclusive Singing Bowl Collection - Wholesale Inquiry"

EMAIL_BODY = """Dear Singing Bowl Enthusiast,

I hope this message finds you well.

I am reaching out to share our exclusive collection of handcrafted Tibetan and 
Crystal Singing Bowls, perfect for wellness centers, meditation studios, and 
retail stores.

We offer:
✓ Premium quality hand-hammered singing bowls
✓ Competitive wholesale pricing
✓ Bulk order discounts
✓ Fast international shipping

Please find our product presentation attached. I would love to discuss how we 
can meet your requirements and explore a mutually beneficial partnership.

Looking forward to hearing from you.

Warm regards,
{sender_name}
{sender_email}
""".format(sender_name=SENDER_NAME, sender_email=SENDER_EMAIL)


# ─── STEP 1: FIND EMAILS ──────────────────────────────────────────────────────

def extract_emails_from_text(text):
    """Extract email addresses from any text using regex."""
    pattern = r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}'
    return list(set(re.findall(pattern, text)))


def search_emails_with_serpapi(query):
    """Use SerpAPI to search Google and extract emails from results."""
    try:
        from serpapi.google_search import GoogleSearch
        params = {
            "q": query,
            "api_key": SERP_API_KEY,
            "num": 10,
        }
        search = GoogleSearch(params)
        results = search.get_dict()

        emails = []
        # Check organic results
        for result in results.get("organic_results", []):
            text = result.get("snippet", "") + " " + result.get("link", "")
            emails.extend(extract_emails_from_text(text))

        print(f"  Query: '{query[:50]}...' → Found {len(emails)} emails")
        return emails

    except Exception as e:
        print(f"  SerpAPI error: {e}")
        return []


def collect_all_emails():
    """Run all search queries and collect unique emails."""
    print("\n" + "="*60)
    print("STEP 1: SEARCHING FOR SINGING BOWL BUYER EMAILS")
    print("="*60)

    all_emails = set()

    for query in SEARCH_QUERIES:
        emails = search_emails_with_serpapi(query)
        all_emails.update(emails)
        time.sleep(1)  # polite delay between requests

    # Filter out common non-buyer emails
    exclude = ['example.com', 'sentry.io', 'noreply', 'support@', 'info@google']
    filtered = [e for e in all_emails if not any(x in e for x in exclude)]

    print(f"\n✅ Total unique emails found: {len(filtered)}")

    # Save to file
    with open("found_emails.txt", "w") as f:
        for email in filtered:
            f.write(email + "\n")

    print("📄 Saved to found_emails.txt")
    return filtered


# ─── STEP 2: GMAIL SETUP ──────────────────────────────────────────────────────

def get_gmail_service():
    """Authenticate and return Gmail API service."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    SCOPES = ['https://www.googleapis.com/auth/gmail.send']
    creds = None

    # Load saved token if exists
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)

    # If no valid credentials, login
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())

    service = build('gmail', 'v1', credentials=creds)
    print("✅ Gmail login successful!")
    return service


def create_email_with_attachment(to_email):
    """Create an email message with attachment."""
    msg = MIMEMultipart()
    msg['From']    = f"{SENDER_NAME} <{SENDER_EMAIL}>"
    msg['To']      = to_email
    msg['Subject'] = EMAIL_SUBJECT

    # Add body
    msg.attach(MIMEText(EMAIL_BODY, 'plain'))

    # Attach presentation file if it exists
    if os.path.exists(PRESENTATION_FILE):
        with open(PRESENTATION_FILE, 'rb') as f:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header(
            'Content-Disposition',
            f'attachment; filename="{os.path.basename(PRESENTATION_FILE)}"'
        )
        msg.attach(part)
    else:
        print(f"  ⚠️  Presentation file not found: {PRESENTATION_FILE}")

    # Encode to base64 for Gmail API
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    return {'raw': raw}


def send_emails(service, email_list):
    """Send emails to all found buyers."""
    print("\n" + "="*60)
    print("STEP 2: SENDING EMAILS VIA GMAIL")
    print("="*60)

    sent     = []
    failed   = []

    for i, email in enumerate(email_list, 1):
        try:
            message = create_email_with_attachment(email)
            service.users().messages().send(
                userId='me', body=message
            ).execute()

            print(f"  [{i}/{len(email_list)}] ✅ Sent to: {email}")
            sent.append(email)
            time.sleep(2)  # avoid Gmail rate limits

        except Exception as e:
            print(f"  [{i}/{len(email_list)}] ❌ Failed: {email} → {e}")
            failed.append(email)

    # Summary
    print(f"\n{'='*60}")
    print(f"📊 SUMMARY")
    print(f"{'='*60}")
    print(f"✅ Successfully sent : {len(sent)}")
    print(f"❌ Failed            : {len(failed)}")

    # Save log
    with open("email_log.json", "w") as f:
        json.dump({"sent": sent, "failed": failed}, f, indent=2)
    print("📄 Log saved to email_log.json")


# ─── MAIN ─────────────────────────────────────────────────────────────────────

def main():
    print("🎵 API 3 - SINGING BOWL BUYER EMAIL TOOL")
    print("=" * 60)

    # STEP 1: Find emails
    emails = collect_all_emails()

    if not emails:
        print("\n⚠️  No emails found. Try different search queries.")
        return

    # Preview before sending
    print(f"\nPreview of emails to contact:")
    for e in emails[:5]:
        print(f"  • {e}")
    if len(emails) > 5:
        print(f"  ... and {len(emails)-5} more")

    confirm = input(f"\nProceed to send emails to {len(emails)} contacts? (yes/no): ")
    if confirm.lower() != 'yes':
        print("Aborted. Emails saved in found_emails.txt for review.")
        return

    # STEP 2: Setup Gmail and send
    service = get_gmail_service()
    send_emails(service, emails)

    print("\n🎉 Done! Check email_log.json for details.")


if __name__ == "__main__":
    main()