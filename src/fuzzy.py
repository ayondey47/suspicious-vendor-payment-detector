import re
from difflib import SequenceMatcher

CORPORATE_SUFFIXES = {"inc", "llc", "ltd", "corp", "co", "company", "limited", "lp", "plc"}


def normalize_vendor_name(name: str) -> str:
    """Lowercase, strip punctuation and common corporate suffixes."""
    name = name.lower()
    name = re.sub(r"[^\w\s]", "", name)
    tokens = name.split()
    tokens = [t for t in tokens if t not in CORPORATE_SUFFIXES]
    return " ".join(tokens).strip()


def levenshtein_distance(s1: str, s2: str) -> int:
    """Compute character-level edit distance between two strings."""
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)

    prev_row = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1):
        curr_row = [i + 1]
        for j, c2 in enumerate(s2):
            curr_row.append(min(
                prev_row[j + 1] + 1,   # deletion
                curr_row[j] + 1,       # insertion
                prev_row[j] + (c1 != c2)  # substitution
            ))
        prev_row = curr_row
    return prev_row[-1]


def find_similar_vendors(vendor_name: str, all_vendors: list, threshold: int = 2) -> list:
    """Return vendors with edit distance <= threshold from vendor_name (after normalization)."""
    norm_name = normalize_vendor_name(vendor_name)
    similar = []
    for v in all_vendors:
        if v == vendor_name:
            continue
        norm_v = normalize_vendor_name(v)
        if norm_name == norm_v:
            continue
        if levenshtein_distance(norm_name, norm_v) <= threshold:
            similar.append(v)
    return similar


def similarity_ratio(s1: str, s2: str) -> float:
    """Return 0–1 similarity using SequenceMatcher on normalized names."""
    return SequenceMatcher(None, normalize_vendor_name(s1), normalize_vendor_name(s2)).ratio()
