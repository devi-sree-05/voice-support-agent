"""
intent_router.py - Rule-based intent classifier.

Decides whether a user query needs an MCP tool call or falls back to RAG.
Extracts product name / search term from the query for tool parameters.

This compensates for qwen2:0.5b's weak native function-calling.
"""

import re

# ── Intent definitions ────────────────────────────────────────────────────────

# Keywords that signal a SEARCH intent (find products)
SEARCH_KEYWORDS = [
    "show", "find", "search", "list", "what", "do you have", "looking for",
    "available", "sell", "got any", "have any", "any", "products", "items",
    "recommend", "suggest", "options", "range", "which",
]

# Keywords that signal a STOCK CHECK intent
STOCK_KEYWORDS = [
    "stock", "in stock", "out of stock", "available", "availability",
    "how many", "quantity", "units", "left", "remaining",
]

# Keywords that signal a PRICE / DETAIL intent
DETAIL_KEYWORDS = [
    "price", "cost", "how much", "expensive", "cheap", "rate",
    "details", "tell me about", "describe", "specification", "spec",
    "brand", "description", "info", "information",
]

# Category name hints — maps spoken words to DB category names
CATEGORY_MAP = {
    "audio":         "Audio",
    "headphone":     "Audio",
    "headphones":    "Audio",
    "earbud":        "Audio",
    "earbuds":       "Audio",
    "speaker":       "Audio",
    "speakers":      "Audio",
    "music":         "Audio",

    "keyboard":      "Input Devices",
    "keyboards":     "Input Devices",
    "mouse":         "Input Devices",
    "mice":          "Input Devices",
    "input":         "Input Devices",
    "typing":        "Input Devices",
    "gaming mouse":  "Input Devices",

    "charger":       "Accessories",
    "chargers":      "Accessories",
    "cable":         "Accessories",
    "cables":        "Accessories",
    "hub":           "Accessories",
    "adapter":       "Accessories",
    "adapters":      "Accessories",
    "mousepad":      "Accessories",
    "mouse pad":     "Accessories",
    "accessory":     "Accessories",
    "accessories":   "Accessories",

    "monitor":       "Display",
    "monitors":      "Display",
    "webcam":        "Display",
    "webcams":       "Display",
    "camera":        "Display",
    "display":       "Display",
    "screen":        "Display",
    "capture card":  "Display",

    "storage":       "Storage",
    "ssd":           "Storage",
    "usb":           "Storage",
    "flash drive":   "Storage",
    "pendrive":      "Storage",
    "pen drive":     "Storage",
    "hard drive":    "Storage",
    "hard disk":     "Storage",
}

# Stop words to strip when extracting product search term
STOP_WORDS = {
    "i", "me", "my", "we", "you", "do", "does", "did", "is", "are", "was",
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "any", "have", "has", "get", "please", "tell", "me",
    "about", "what", "which", "how", "much", "many", "show", "find", "check",
    "your", "store", "shop", "sell", "selling", "got", "looking", "need",
    "want", "can", "could", "would", "there", "hey", "hi", "hello",
}


# ── Main router ───────────────────────────────────────────────────────────────

def route(query: str) -> dict:
    """
    Classify a transcribed query and return a routing decision.

    Returns a dict:
    {
        "intent":  "search_products" | "get_product_details" |
                   "check_stock"     | "rag_fallback",
        "params":  { "query": str } | { "query": str } | {},
        "reason":  str   # for logging/debugging
    }
    """
    q = query.lower().strip()
    words = set(re.sub(r"[^\w\s]", "", q).split())

    # ── 1. Check for stock intent ──────────────────────────────────────────
    if any(kw in q for kw in STOCK_KEYWORDS):
        term = _extract_product_term(q)
        if term:
            return {
                "intent": "check_stock",
                "params": {"query": term},
                "reason": f"stock keyword detected, term='{term}'"
            }

    # ── 2. Check for price / detail intent ────────────────────────────────
    if any(kw in q for kw in DETAIL_KEYWORDS):
        term = _extract_product_term(q)
        if term:
            return {
                "intent": "get_product_details",
                "params": {"query": term},
                "reason": f"detail/price keyword detected, term='{term}'"
            }

    # ── 3. Check for search / browse intent ───────────────────────────────
    if any(kw in q for kw in SEARCH_KEYWORDS):
        term = _extract_product_term(q)
        if term:
            return {
                "intent": "search_products",
                "params": {"query": term},
                "reason": f"search keyword detected, term='{term}'"
            }

    # ── 4. Fallback: plain product mention without explicit keyword ────────
    term = _extract_product_term(q)
    if term and len(term.split()) >= 1:
        return {
            "intent": "search_products",
            "params": {"query": term},
            "reason": f"product term detected without clear intent, term='{term}'"
        }

    # ── 5. No product signal → fall back to RAG ───────────────────────────
    return {
        "intent": "rag_fallback",
        "params": {},
        "reason": "no product/shop signal detected"
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _extract_product_term(query: str) -> str:
    """
    Extract the most meaningful product search term from a query.
    First checks for known category keywords, then falls back to
    removing stop words from the query.
    """
    q = query.lower()

    # Check for known category / product type hints (longest match first)
    for phrase in sorted(CATEGORY_MAP.keys(), key=len, reverse=True):
        if phrase in q:
            return phrase

    # Strip stop words and return remaining content words
    words = re.sub(r"[^\w\s]", "", q).split()
    meaningful = [w for w in words if w not in STOP_WORDS and len(w) > 2]

    return " ".join(meaningful[:4])  # max 4 words as search term