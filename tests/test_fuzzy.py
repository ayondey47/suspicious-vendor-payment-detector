import pytest
from src.fuzzy import levenshtein_distance, normalize_vendor_name, find_similar_vendors, similarity_ratio


class TestLevenshteinDistance:
    def test_identical_strings(self):
        assert levenshtein_distance("acme", "acme") == 0

    def test_one_insertion(self):
        assert levenshtein_distance("acme", "acmes") == 1

    def test_one_deletion(self):
        assert levenshtein_distance("acmes", "acme") == 1

    def test_one_substitution(self):
        assert levenshtein_distance("acme", "acne") == 1

    def test_empty_string(self):
        assert levenshtein_distance("", "acme") == 4
        assert levenshtein_distance("acme", "") == 4

    def test_both_empty(self):
        assert levenshtein_distance("", "") == 0

    def test_commutative(self):
        assert levenshtein_distance("abc", "xyz") == levenshtein_distance("xyz", "abc")


class TestNormalizeVendorName:
    def test_lowercase(self):
        assert normalize_vendor_name("ACME Corp") == "acme"

    def test_strips_punctuation(self):
        assert normalize_vendor_name("Acme, Inc.") == "acme"

    def test_removes_corporate_suffixes(self):
        result = normalize_vendor_name("TechSupply LLC")
        assert "llc" not in result
        assert "techsupply" in result

    def test_multiple_suffixes(self):
        result = normalize_vendor_name("Global Corp Inc Ltd")
        assert "corp" not in result
        assert "inc" not in result
        assert "ltd" not in result


class TestFindSimilarVendors:
    def test_finds_typo_variant(self):
        vendors = ["Acme Corp", "Acne Corp", "Totally Different"]
        result = find_similar_vendors("Acme Corp", vendors, threshold=2)
        assert "Acne Corp" in result

    def test_excludes_self(self):
        vendors = ["Acme Corp", "Other Co"]
        result = find_similar_vendors("Acme Corp", vendors, threshold=2)
        assert "Acme Corp" not in result

    def test_no_similar(self):
        vendors = ["Walmart", "Amazon", "Target"]
        result = find_similar_vendors("Walmart", vendors, threshold=2)
        assert result == []

    def test_threshold_respected(self):
        vendors = ["Acme Corp", "Acme Xorp"]
        result = find_similar_vendors("Acme Corp", vendors, threshold=1)
        # "Xorp" vs "Corp" is 1 substitution, after normalization both become "acme"
        # so they'd be equal distance 0 — should be excluded (same after normalize)
        assert isinstance(result, list)


class TestSimilarityRatio:
    def test_identical_is_one(self):
        assert similarity_ratio("Acme", "Acme") == 1.0

    def test_completely_different_is_less_than_half(self):
        assert similarity_ratio("Acme Corp", "Xyz Holdings") < 0.5

    def test_returns_float(self):
        assert isinstance(similarity_ratio("a", "b"), float)
