"""
Shared MongoDB query-fragment helpers.
"""
import re



def case_insensitive_exact(value: str) -> dict:
    """Query fragment for an exact, case-insensitive string match."""
    return {"$regex": f"^{re.escape(value)}$", "$options": "i"}


def case_insensitive_contains(value: str) -> dict:
    """Match every meaningful word in a search phrase, case-insensitively.

    A model may turn ``"Slim Fit Blue Jeans"`` into ``"Slim Fit Jeans"``.
    A plain substring regex would miss the stored name because ``"Blue"`` is
    between ``"Fit"`` and ``"Jeans"``. Lookaheads keep the search precise
    while allowing words to be separated or reordered in a product name.
    """
    words = [word for word in value.split() if word]
    if not words:
        return {"$regex": ".*", "$options": "i"}

    required_words = "".join(f"(?=.*{re.escape(word)})" for word in words)
    return {"$regex": f"{required_words}.*", "$options": "i"}


def price_range_filter(min_price: int = None, max_price: int = None) -> dict:
    """Query fragment for a price range; empty dict if neither bound is given."""
    price_query = {}
    if min_price is not None:
        price_query["$gte"] = min_price
    if max_price is not None:
        price_query["$lte"] = max_price
    return price_query
