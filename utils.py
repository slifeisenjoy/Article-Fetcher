# utils.py - Enhanced utility functions
import re
from urllib.parse import urlparse
from datetime import datetime
import hashlib


def is_valid_url(url: str) -> bool:
    """
    Check if a given string is a valid URL.
    
    Args:
        url (str): URL string to validate
        
    Returns:
        bool: True if valid URL, False otherwise
    """
    try:
        parsed = urlparse(url)
        # Check if scheme (http/https) and netloc (domain) exist
        is_valid = all([parsed.scheme in ['http', 'https'], parsed.netloc])
        
        # Additional validation: check for common URL patterns
        if is_valid:
            # Check if netloc has at least one dot (domain.com)
            has_domain = '.' in parsed.netloc
            # Check if netloc doesn't start or end with dot
            valid_format = not (parsed.netloc.startswith('.') or parsed.netloc.endswith('.'))
            return has_domain and valid_format
        
        return False
    except Exception as e:
        print(f"URL validation error: {e}")
        return False


def clean_text(text: str) -> str:
    """
    Clean and normalize raw text by removing excessive spaces, newlines, and symbols.
    
    Args:
        text (str): Raw text to clean
        
    Returns:
        str: Cleaned and normalized text
    """
    if not text:
        return ""
    
    # Remove HTML-like tags (in case something slipped through BeautifulSoup)
    text = re.sub(r"<[^>]+>", " ", text)
    
    # Remove excessive newlines (3+ newlines become 2)
    text = re.sub(r"\n{3,}", "\n\n", text)
    
    # Remove multiple spaces
    text = re.sub(r" {2,}", " ", text)
    
    # Remove tabs
    text = text.replace("\t", " ")
    
    # Remove weird Unicode characters (optional - keeps most accents)
    # Keep common punctuation and letters
    text = re.sub(r"[^\w\s.,!?;:()\-'\"\n]", " ", text)
    
    # Clean up spaces around punctuation
    text = re.sub(r"\s+([.,!?;:])", r"\1", text)
    
    # Remove excessive punctuation
    text = re.sub(r"([.!?]){3,}", "...", text)
    
    # Remove leading/trailing whitespace
    text = text.strip()
    
    return text


def trim_text(text: str, max_length: int = 4000) -> str:
    """
    Trim overly long text while preserving whole sentences.
    
    Args:
        text (str): Text to trim
        max_length (int): Maximum character length (default: 4000)
        
    Returns:
        str: Trimmed text ending at sentence boundary
    """
    if len(text) <= max_length:
        return text

    # Split by sentence endings
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    trimmed = []
    total_len = 0

    for sentence in sentences:
        # Check if adding this sentence would exceed limit
        if total_len + len(sentence) + 1 > max_length:
            break
        trimmed.append(sentence)
        total_len += len(sentence) + 1  # +1 for space

    result = " ".join(trimmed).strip()
    
    # If we trimmed anything, add ellipsis
    if len(result) < len(text):
        result += "..."
    
    return result


def extract_domain(url: str) -> str:
    """
    Extract and return the domain name from a URL.
    
    Args:
        url (str): Full URL
        
    Returns:
        str: Domain name (e.g., 'example.com')
    """
    try:
        parsed = urlparse(url)
        domain = parsed.netloc
        
        # Remove 'www.' prefix if present
        if domain.startswith('www.'):
            domain = domain[4:]
        
        return domain
    except Exception:
        return "unknown"


def generate_unique_id(text: str) -> str:
    """
    Generate a unique ID hash for text content.
    
    Args:
        text (str): Text to hash
        
    Returns:
        str: Unique hash ID
    """
    # Create MD5 hash of text
    hash_object = hashlib.md5(text.encode())
    return hash_object.hexdigest()[:12]  # First 12 chars


def format_file_size(size_bytes: int) -> str:
    """
    Convert bytes to human-readable file size.
    
    Args:
        size_bytes (int): Size in bytes
        
    Returns:
        str: Formatted size (e.g., '1.5 MB')
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"


def get_timestamp() -> str:
    """
    Get current timestamp in readable format.
    
    Returns:
        str: Formatted timestamp
    """
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def sanitize_filename(filename: str) -> str:
    """
    Remove potentially dangerous characters from filename.
    
    Args:
        filename (str): Original filename
        
    Returns:
        str: Sanitized filename
    """
    # Remove path separators and dangerous characters
    filename = re.sub(r'[/\\:*?"<>|]', '_', filename)
    
    # Limit length
    name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
    if len(name) > 100:
        name = name[:100]
    
    return f"{name}.{ext}" if ext else name


def count_words(text: str) -> int:
    """
    Count words in text accurately.
    
    Args:
        text (str): Text to count
        
    Returns:
        int: Word count
    """
    # Split by whitespace and filter empty strings
    words = [word for word in text.split() if word.strip()]
    return len(words)


def count_sentences(text: str) -> int:
    """
    Count sentences in text.
    
    Args:
        text (str): Text to analyze
        
    Returns:
        int: Sentence count
    """
    # Split by sentence endings
    sentences = re.split(r'[.!?]+', text)
    # Filter out empty strings
    sentences = [s for s in sentences if s.strip()]
    return len(sentences)


def estimate_reading_time(text: str, wpm: int = 200) -> str:
    """
    Estimate reading time for text.
    
    Args:
        text (str): Text to analyze
        wpm (int): Words per minute reading speed (default: 200)
        
    Returns:
        str: Formatted reading time (e.g., '5 min')
    """
    word_count = count_words(text)
    minutes = word_count / wpm
    
    if minutes < 1:
        return "< 1 min"
    elif minutes < 60:
        return f"{int(minutes)} min"
    else:
        hours = int(minutes / 60)
        mins = int(minutes % 60)
        return f"{hours}h {mins}m"


def calculate_readability(text: str) -> dict:
    """
    Calculate readability metrics for text.
    
    Args:
        text (str): Text to analyze
        
    Returns:
        dict: Readability metrics
    """
    words = count_words(text)
    sentences = count_sentences(text)
    
    if sentences == 0 or words == 0:
        return {
            "score": 0,
            "level": "N/A",
            "avg_sentence_length": 0,
            "avg_word_length": 0
        }
    
    # Calculate average sentence length
    avg_sentence_length = words / sentences
    
    # Calculate average word length
    word_list = text.split()
    avg_word_length = sum(len(word) for word in word_list) / len(word_list) if word_list else 0
    
    # Simplified Flesch Reading Ease
    score = 206.835 - 1.015 * avg_sentence_length - 84.6 * (avg_word_length / 5)
    
    # Determine reading level
    if score >= 90:
        level = "Very Easy (5th grade)"
    elif score >= 80:
        level = "Easy (6th grade)"
    elif score >= 70:
        level = "Fairly Easy (7th grade)"
    elif score >= 60:
        level = "Standard (8th-9th grade)"
    elif score >= 50:
        level = "Fairly Difficult (10th-12th grade)"
    elif score >= 30:
        level = "Difficult (College)"
    else:
        level = "Very Difficult (College graduate)"
    
    return {
        "score": round(score, 1),
        "level": level,
        "avg_sentence_length": round(avg_sentence_length, 1),
        "avg_word_length": round(avg_word_length, 1)
    }


def validate_text_quality(text: str) -> tuple:
    """
    Validate if text is suitable for rephrasing.
    
    Args:
        text (str): Text to validate
        
    Returns:
        tuple: (is_valid: bool, message: str)
    """
    if not text or not text.strip():
        return False, "Text is empty"
    
    word_count = count_words(text)
    
    if word_count < 10:
        return False, "Text too short (minimum 10 words)"
    
    if word_count > 10000:
        return False, "Text too long (maximum 10,000 words)"
    
    # Check if text is mostly gibberish
    char_count = len(text)
    space_count = text.count(' ')
    
    if space_count / char_count < 0.1:  # Less than 10% spaces
        return False, "Text appears to be invalid (too few spaces)"
    
    return True, "Text is valid"


def highlight_differences(text1: str, text2: str, context: int = 3) -> list:
    """
    Find and highlight differences between two texts.
    
    Args:
        text1 (str): Original text
        text2 (str): Modified text
        context (int): Number of words around differences to include
        
    Returns:
        list: List of difference dictionaries
    """
    words1 = text1.lower().split()
    words2 = text2.lower().split()
    
    # Find words only in text1 (removed)
    removed = set(words1) - set(words2)
    
    # Find words only in text2 (added)
    added = set(words2) - set(words1)
    
    return {
        "removed_words": list(removed)[:10],  # Top 10
        "added_words": list(added)[:10],
        "total_removed": len(removed),
        "total_added": len(added)
    }


# Test function
if __name__ == "__main__":
    # Test URL validation
    test_urls = [
        "https://www.example.com/article",
        "http://example.com",
        "not-a-url",
        "ftp://example.com",
        "https://",
        "example.com"
    ]
    
    print("URL Validation Tests:")
    print("=" * 50)
    for url in test_urls:
        result = is_valid_url(url)
        print(f"{url:<40} → {result}")
    
    # Test text cleaning
    print("\n\nText Cleaning Test:")
    print("=" * 50)
    dirty_text = "This  is   a    test    text.\n\n\n\nWith multiple    spaces."
    clean = clean_text(dirty_text)
    print(f"Original: {repr(dirty_text)}")
    print(f"Cleaned: {repr(clean)}")
    
    # Test readability
    print("\n\nReadability Test:")
    print("=" * 50)
    sample = "This is a test. It has multiple sentences. Some are longer than others."
    metrics = calculate_readability(sample)
    print(f"Text: {sample}")
    print(f"Metrics: {metrics}")