import re
from typing import Dict, Any, List, Tuple, Optional
from app.sanctions.engine.transliteration import TransliterationEngine

# Common corporate stop-words that skew similarity calculations
CORPORATE_STOP_WORDS = {
    "LTD", "LIMITED", "LLC", "INC", "INCORPORATED", "CORP", "CORPORATION",
    "GMBH", "PJSC", "JSC", "OJSC", "SA", "SAS", "SARL", "BV", "NV", "PLC",
    "CO", "COMPANY", "GROUP", "HOLDING", "HOLDINGS", "ENTERPRISE", "ENTERPRISES",
    "INTERNATIONAL", "INTL", "TRADING", "EXIM", "SERVICES", "SOLUTIONS"
}


class PhoneticEngine:
    """
    Pure-Python implementation of Double Metaphone and Soundex for high-speed phonetic matching.
    """
    @staticmethod
    def soundex(name: str) -> str:
        if not name:
            return ""
        name = name.upper()
        name = re.sub(r'[^A-Z]', '', name)
        if not name:
            return ""
        
        first = name[0]
        mapping = {
            'B': '1', 'F': '1', 'P': '1', 'V': '1',
            'C': '2', 'G': '2', 'J': '2', 'K': '2', 'Q': '2', 'S': '2', 'X': '2', 'Z': '2',
            'D': '3', 'T': '3',
            'L': '4',
            'M': '5', 'N': '5',
            'R': '6'
        }
        
        digits = []
        prev_code = mapping.get(first, '0')
        for char in name[1:]:
            code = mapping.get(char, '0')
            if code != '0' and code != prev_code:
                digits.append(code)
            prev_code = code
            if len(digits) >= 3:
                break
                
        return (first + ''.join(digits) + '000')[:4]

    @staticmethod
    def simple_metaphone_keys(name: str) -> Tuple[str, str]:
        """
        Simplified phonetic consonant transformation producing primary and secondary keys.
        """
        if not name:
            return ("", "")
        clean = re.sub(r'[^A-Z]', '', name.upper())
        if not clean:
            return ("", "")
            
        # Common phonetic substitutions
        s = clean
        s = re.sub(r'PH', 'F', s)
        s = re.sub(r'GH', 'F', s)
        s = re.sub(r'SH|CH|SCH', 'X', s)
        s = re.sub(r'TH', '0', s)
        s = re.sub(r'CK|Q', 'K', s)
        s = re.sub(r'C(?=[EIY])', 'S', s)
        s = re.sub(r'C', 'K', s)
        s = re.sub(r'WR', 'R', s)
        s = re.sub(r'KN|GN|PN', 'N', s)
        s = re.sub(r'WH', 'W', s)
        s = re.sub(r'Z', 'S', s)
        s = re.sub(r'V', 'F', s)
        s = re.sub(r'KS|X', 'KS', s)
        
        # Remove duplicate adjacent consonants
        s = re.sub(r'([A-Z])\1+', r'\1', s)
        
        # Drop non-initial vowels
        if len(s) > 1:
            primary = s[0] + re.sub(r'[AEIOUY]', '', s[1:])
        else:
            primary = s
            
        return (primary[:6], s[:6])


class StringDistanceEngine:
    @staticmethod
    def levenshtein_distance(s1: str, s2: str) -> int:
        if len(s1) < len(s2):
            return StringDistanceEngine.levenshtein_distance(s2, s1)
        if len(s2) == 0:
            return len(s1)

        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]

    @staticmethod
    def levenshtein_ratio(s1: str, s2: str) -> float:
        if not s1 and not s2:
            return 1.0
        if not s1 or not s2:
            return 0.0
        max_len = max(len(s1), len(s2))
        dist = StringDistanceEngine.levenshtein_distance(s1, s2)
        return max(0.0, 1.0 - (dist / max_len))

    @staticmethod
    def jaro_winkler_similarity(s1: str, s2: str, p: float = 0.1) -> float:
        if s1 == s2:
            return 1.0
        len1, len2 = len(s1), len(s2)
        if len1 == 0 or len2 == 0:
            return 0.0

        match_bound = max(len1, len2) // 2 - 1
        if match_bound < 0:
            match_bound = 0

        matches1 = [False] * len1
        matches2 = [False] * len2
        matches = 0

        for i in range(len1):
            start = max(0, i - match_bound)
            end = min(i + match_bound + 1, len2)
            for j in range(start, end):
                if matches2[j] or s1[i] != s2[j]:
                    continue
                matches1[i] = True
                matches2[j] = True
                matches += 1
                break

        if matches == 0:
            return 0.0

        # Transpositions
        k = 0
        transpositions = 0
        for i in range(len1):
            if not matches1[i]:
                continue
            while not matches2[k]:
                k += 1
            if s1[i] != s2[k]:
                transpositions += 1
            k += 1

        t = transpositions / 2.0
        jaro = (matches / len1 + matches / len2 + (matches - t) / matches) / 3.0

        # Winkler prefix bonus (up to 4 chars)
        prefix = 0
        for i in range(min(4, min(len1, len2))):
            if s1[i] == s2[i]:
                prefix += 1
            else:
                break

        return min(1.0, jaro + prefix * p * (1.0 - jaro))


class SanctionsMatcher:
    """
    Multi-Tier Calibrated Sanctions Matching Engine:
    Tier 1: Exact Identifier Match (Tax ID / Passport / IMO / DUNS)
    Tier 2: Transliteration & Case-Insensitive Normalization
    Tier 3: Fuzzy Edit-Distance (Levenshtein + Jaro-Winkler)
    Tier 4: Phonetic Keys (Double Metaphone + Soundex)
    Tier 5: Token-Level Jaccard & Soft Token Matching
    """

    @classmethod
    def clean_tokens(cls, text: str) -> List[str]:
        norm = TransliterationEngine.normalize_to_latin(text)
        tokens = [t for t in norm.split() if len(t) > 1 and t not in CORPORATE_STOP_WORDS]
        return tokens if tokens else norm.split()

    @classmethod
    def token_jaccard_similarity(cls, text1: str, text2: str) -> float:
        tokens1 = set(cls.clean_tokens(text1))
        tokens2 = set(cls.clean_tokens(text2))
        if not tokens1 and not tokens2:
            return 1.0
        if not tokens1 or not tokens2:
            return 0.0

        intersection = len(tokens1 & tokens2)
        union = len(tokens1 | tokens2)
        return intersection / union if union > 0 else 0.0

    @classmethod
    def soft_token_similarity(cls, text1: str, text2: str) -> float:
        tokens1 = cls.clean_tokens(text1)
        tokens2 = cls.clean_tokens(text2)
        if not tokens1 or not tokens2:
            return 0.0

        total_score = 0.0
        for t1 in tokens1:
            best_match = max(
                (StringDistanceEngine.jaro_winkler_similarity(t1, t2) for t2 in tokens2),
                default=0.0
            )
            total_score += best_match

        return total_score / len(tokens1)

    @classmethod
    def match_party(
        cls,
        query_name: str,
        target_name: str,
        query_tax_id: Optional[str] = None,
        target_tax_id: Optional[str] = None,
        query_country: Optional[str] = None,
        target_country: Optional[str] = None,
        weights: Optional[Dict[str, float]] = None,
    ) -> Dict[str, Any]:
        """
        Executes calibrated multi-tier matching and returns detailed score breakdown.
        """
        if weights is None:
            weights = {"fuzzy": 0.40, "phonetic": 0.35, "token": 0.25}

        # 1. Check Exact Identifier Match (Tier 1)
        if query_tax_id and target_tax_id:
            clean_q_tax = re.sub(r'[^A-Z0-9]', '', query_tax_id.upper())
            clean_t_tax = re.sub(r'[^A-Z0-9]', '', target_tax_id.upper())
            if clean_q_tax and clean_q_tax == clean_t_tax:
                return {
                    "overall_score": 1.0,
                    "match_tier": "EXACT_IDENTIFIER",
                    "exact_score": 1.0,
                    "fuzzy_score": 1.0,
                    "phonetic_score": 1.0,
                    "token_score": 1.0,
                    "is_hard_hit": True,
                    "matched_name": target_name,
                }

        # 2. Transliteration & Normalization
        q_norm = TransliterationEngine.normalize_to_latin(query_name)
        t_norm = TransliterationEngine.normalize_to_latin(target_name)

        if q_norm == t_norm:
            return {
                "overall_score": 1.0,
                "match_tier": "EXACT_NAME",
                "exact_score": 1.0,
                "fuzzy_score": 1.0,
                "phonetic_score": 1.0,
                "token_score": 1.0,
                "is_hard_hit": True,
                "matched_name": target_name,
            }

        # 3. Fuzzy Edit Distance
        lev_ratio = StringDistanceEngine.levenshtein_ratio(q_norm, t_norm)
        jw_sim = StringDistanceEngine.jaro_winkler_similarity(q_norm, t_norm)
        fuzzy_score = max(lev_ratio, jw_sim)

        # 4. Phonetic Matching
        q_meta1, q_meta2 = PhoneticEngine.simple_metaphone_keys(q_norm)
        t_meta1, t_meta2 = PhoneticEngine.simple_metaphone_keys(t_norm)
        q_soundex = PhoneticEngine.soundex(q_norm)
        t_soundex = PhoneticEngine.soundex(t_norm)

        phonetic_score = 0.0
        if q_meta1 and q_meta1 == t_meta1:
            phonetic_score = 1.0
        elif q_meta2 and q_meta2 == t_meta2:
            phonetic_score = 0.90
        elif q_soundex and q_soundex == t_soundex:
            phonetic_score = 0.85
        else:
            phonetic_score = StringDistanceEngine.jaro_winkler_similarity(q_meta1, t_meta1) * 0.70

        # 5. Token & Soft Token Similarity
        jaccard_score = cls.token_jaccard_similarity(q_norm, t_norm)
        soft_token_score = cls.soft_token_similarity(q_norm, t_norm)
        token_score = max(jaccard_score, soft_token_score)

        # 6. Ensemble Weighted Score
        ensemble_score = (
            weights.get("fuzzy", 0.40) * fuzzy_score
            + weights.get("phonetic", 0.35) * phonetic_score
            + weights.get("token", 0.25) * token_score
        )

        # 7. Country Match Factor (+5% if same country, -10% if explicitly different confirmed countries)
        country_modifier = 0.0
        if query_country and target_country:
            if query_country.upper().strip() == target_country.upper().strip():
                country_modifier = 0.05
            else:
                country_modifier = -0.05

        final_score = min(1.0, max(0.0, ensemble_score + country_modifier))

        return {
            "overall_score": round(final_score, 4),
            "match_tier": "CALIBRATED_FUZZY",
            "exact_score": 0.0,
            "fuzzy_score": round(fuzzy_score, 4),
            "phonetic_score": round(phonetic_score, 4),
            "token_score": round(token_score, 4),
            "is_hard_hit": False,
            "matched_name": target_name,
        }
