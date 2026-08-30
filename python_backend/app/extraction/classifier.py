from typing import Dict, List, Optional
from pydantic import BaseModel


class DocumentClassificationResult(BaseModel):
    document_type_id: str
    document_type_name: str
    confidence: float
    indicators_matched: List[str]


class LogicalSubDocument(BaseModel):
    document_type_id: str
    document_type_name: str
    start_page: int
    end_page: int
    confidence: float
    matched_indicators: List[str]


CLASSIFICATION_KEYWORDS: Dict[str, Dict[str, float]] = {
    "COMMERCIAL_INVOICE": {
        "commercial invoice": 0.50,
        "invoice no": 0.25,
        "invoice date": 0.20,
        "total amount": 0.20,
        "consignee": 0.15,
        "incoterms": 0.15,
        "unit price": 0.15,
        "tax invoice": 0.30,
    },
    "BILL_OF_LADING": {
        "bill of lading": 0.50,
        "ocean bill of lading": 0.50,
        "b/l no": 0.35,
        "port of loading": 0.25,
        "port of discharge": 0.25,
        "vessel": 0.20,
        "container no": 0.20,
        "shipper": 0.15,
        "notify party": 0.20,
    },
    "PACKING_LIST": {
        "packing list": 0.55,
        "gross weight": 0.35,
        "net weight": 0.35,
        "total packages": 0.25,
        "dimensions": 0.20,
        "cartons": 0.25,
        "measurement": 0.20,
        "pallet": 0.20,
    },
    "CERTIFICATE_OF_ORIGIN": {
        "certificate of origin": 0.55,
        "country of origin": 0.35,
        "chamber of commerce": 0.30,
        "declaration by exporter": 0.25,
        "preferential origin": 0.25,
    },
    "SHIPPING_BILL": {
        "shipping bill": 0.55,
        "customs copy": 0.30,
        "port of export": 0.25,
        "let export order": 0.35,
        "fob value": 0.25,
        "drawback": 0.25,
    },
    "BILL_OF_ENTRY": {
        "bill of entry": 0.55,
        "boe no": 0.35,
        "customs duty": 0.30,
        "assessable value": 0.30,
        "port of import": 0.25,
        "home consumption": 0.30,
        "bonded warehouse": 0.25,
    },
    "DELIVERY_ORDER": {
        "delivery order": 0.55,
        "d/o no": 0.35,
        "release cargo": 0.35,
        "carrier delivery order": 0.40,
        "consignee delivery": 0.25,
        "demurrage": 0.20,
    },
    "INSURANCE_CERT": {
        "insurance certificate": 0.55,
        "marine insurance": 0.50,
        "policy number": 0.35,
        "sum insured": 0.35,
        "underwriter": 0.30,
        "institute cargo clauses": 0.35,
    },
    "INSPECTION_CERT": {
        "certificate of inspection": 0.55,
        "inspection report": 0.45,
        "sgs": 0.30,
        "intertek": 0.30,
        "quality certificate": 0.35,
        "seal number": 0.25,
        "sample tested": 0.25,
    },
}


class DocumentClassifier:
    @staticmethod
    def classify(raw_text: str) -> DocumentClassificationResult:
        normalized_text = raw_text.lower()
        best_type = "COMMERCIAL_INVOICE"
        best_score = 0.0
        best_indicators: List[str] = []

        for doc_type, keywords in CLASSIFICATION_KEYWORDS.items():
            score = 0.0
            matched: List[str] = []
            for keyword, weight in keywords.items():
                if keyword in normalized_text:
                    score += weight
                    matched.append(keyword)

            confidence = min(0.99, score)
            if confidence > best_score:
                best_score = confidence
                best_type = doc_type
                best_indicators = matched

        if best_score == 0.0:
            best_score = 0.60
            best_type = "COMMERCIAL_INVOICE"
            best_indicators = ["default_fallback"]

        readable_name = best_type.replace("_", " ").title()
        return DocumentClassificationResult(
            document_type_id=best_type,
            document_type_name=readable_name,
            confidence=round(best_score, 3),
            indicators_matched=best_indicators,
        )

    @staticmethod
    def split_logical_documents(pages_text: List[str]) -> List[LogicalSubDocument]:
        """
        Multi-Document PDF stream boundary detection.
        Splits a multi-page PDF into logical trade sub-documents (e.g. Pages 1-3 = Invoice, Pages 4-5 = Packing List).
        """
        if not pages_text:
            return []

        sub_docs: List[LogicalSubDocument] = []
        current_type = None
        start_page = 1
        current_indicators = []
        current_confidence = 0.0

        for page_idx, page_raw in enumerate(pages_text, start=1):
            page_class = DocumentClassifier.classify(page_raw)

            if current_type is None:
                current_type = page_class.document_type_id
                start_page = page_idx
                current_indicators = page_class.indicators_matched
                current_confidence = page_class.confidence
            elif page_class.document_type_id != current_type and page_class.confidence >= 0.70:
                # Boundary detected! Close previous sub-document
                sub_docs.append(
                    LogicalSubDocument(
                        document_type_id=current_type,
                        document_type_name=current_type.replace("_", " ").title(),
                        start_page=start_page,
                        end_page=page_idx - 1,
                        confidence=current_confidence,
                        matched_indicators=current_indicators,
                    )
                )
                current_type = page_class.document_type_id
                start_page = page_idx
                current_indicators = page_class.indicators_matched
                current_confidence = page_class.confidence

        # Append final sub-document
        if current_type:
            sub_docs.append(
                LogicalSubDocument(
                    document_type_id=current_type,
                    document_type_name=current_type.replace("_", " ").title(),
                    start_page=start_page,
                    end_page=len(pages_text),
                    confidence=current_confidence,
                    matched_indicators=current_indicators,
                )
            )

        return sub_docs
