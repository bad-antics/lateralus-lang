def is_palindrome(s: str) -> bool:
    """Check if a string is a palindrome after case normalization."""
    normalized = s.lower()
    return normalized == normalized[::-1]