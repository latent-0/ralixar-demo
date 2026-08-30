import uuid
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models.document import Document


class NumberingSeriesService:
    PREFIX_MAP = {
        "COMMERCIAL_INVOICE": "INV",
        "PACKING_LIST": "PL",
        "CERTIFICATE_OF_ORIGIN": "COO",
        "DELIVERY_ORDER": "DO",
        "SHIPPING_BILL": "SB",
        "BILL_OF_ENTRY": "BOE",
        "ANNEXURE": "ANN",
    }

    @classmethod
    def get_next_number(
        cls, db: Session, tenant_id: uuid.UUID, doc_type: str, custom_prefix: str = None
    ) -> str:
        current_year = datetime.now(timezone.utc).year
        prefix = custom_prefix or cls.PREFIX_MAP.get(doc_type, "DOC")
        search_pattern = f"{prefix}-{current_year}-%"

        # Query highest assigned document number for this tenant & series
        count = (
            db.query(Document)
            .filter(
                Document.tenant_id == tenant_id,
                Document.document_number.like(search_pattern),
            )
            .count()
        )

        next_seq = count + 1
        return f"{prefix}-{current_year}-{next_seq:04d}"

    @classmethod
    def detect_numbering_gaps(cls, db: Session, tenant_id: uuid.UUID, prefix: str) -> list[int]:
        """Detect missing numbers in a sequence (e.g. if 0002 is missing between 0001 and 0003)."""
        current_year = datetime.now(timezone.utc).year
        search_pattern = f"{prefix}-{current_year}-%"
        docs = (
            db.query(Document.document_number)
            .filter(
                Document.tenant_id == tenant_id,
                Document.document_number.like(search_pattern),
            )
            .all()
        )
        existing_seqs = set()
        for (doc_num,) in docs:
            if doc_num:
                try:
                    seq_str = doc_num.split("-")[-1]
                    existing_seqs.add(int(seq_str))
                except (ValueError, IndexError):
                    continue

        if not existing_seqs:
            return []

        max_seq = max(existing_seqs)
        full_range = set(range(1, max_seq + 1))
        return sorted(list(full_range - existing_seqs))
