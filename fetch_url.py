from newspaper import Article
from bs4 import BeautifulSoup
import requests
from readability import Document

def fetch_article_text(url):
    """
    Fetch the main text content from a URL.
    Tries newspaper3k first, then readability, then raw text.
    """
    # --- 1️⃣ Try newspaper3k ---
    try:
        article = Article(url)
        article.download()
        article.parse()
        if article.text.strip():
            return article.text
    except Exception as e:
        print(f"Newspaper error: {e}")

    # --- 2️⃣ Try readability-lxml ---
    try:
        resp = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'})
        doc = Document(resp.text)
        content = doc.summary()
        soup = BeautifulSoup(content, 'html.parser')
        text = soup.get_text(separator="\n")
        if text.strip():
            return text
    except Exception as e:
        print(f"Readability error: {e}")

    # --- 3️⃣ Fallback failed ---
    return None


def clean_text(text, min_len=50):
    """
    Cleans the text: removes short lines (likely menus, ads, footers)
    """
    lines = [line.strip() for line in text.split("\n") if len(line.strip()) >= min_len]
    return "\n".join(lines)


def fetch_and_clean(url):
    text = fetch_article_text(url)
    if not text:
        return None
    return clean_text(text)
