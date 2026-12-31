"""Detección de duplicidad con normalización de texto."""
import re
import unicodedata
from typing import List, Tuple

class DuplicateDetector:
    def normalize_text(self, text: str) -> str:
        text = unicodedata.normalize('NFKD', text)
        text = text.encode('ascii', 'ignore').decode('ascii')
        text = text.lower()
        text = re.sub(r'[^\w\s]', '', text)
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def detect_duplicates(self, requirements: List[str], threshold: float = 0.85) -> List[Tuple[int, int]]:
        normalized = [self.normalize_text(r) for r in requirements]
        duplicates = []
        for i in range(len(normalized)):
            for j in range(i + 1, len(normalized)):
                if normalized[i] == normalized[j]:
                    duplicates.append((i, j))
        return duplicates
