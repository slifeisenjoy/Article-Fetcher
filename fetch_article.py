import requests
from bs4 import BeautifulSoup
import re


def fetch_and_clean(url):
    """Fetch and clean article content from any site quickly."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        }
        resp = requests.get(url, headers=headers, timeout=10)
        if resp.status_code != 200:
            print(f"⚠️ Failed to fetch ({resp.status_code})")
            return None

        soup = BeautifulSoup(resp.text, "html.parser")

        # Remove scripts and styles
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form"]):
            tag.decompose()

        # Try extracting main article content
        article_tags = soup.find_all(["p", "article", "section"])
        text = " ".join(tag.get_text(separator=" ", strip=True) for tag in article_tags)

        # Clean text
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'\[[^\]]*\]', '', text)
        return text.strip()

    except Exception as e:
        print(f"⚠️ Fetch error: {e}")
        return None
