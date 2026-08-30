import uuid
from typing import Optional, Any, Dict, List
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.extraction.classifier import DocumentClassifier
from app.extraction.engine.header_extractor import HeaderExtractor
from app.extraction.engine.table_extractor import TableExtractor
from app.extraction.repository import ExtractionRepository
from app.models.document import DocumentExtraction
from app.models.user import User


class ExtractionService:
    @staticmethod
    def extract_document_data(
        db: Session, document_id: uuid.UUID, current_user: User
    ) -> Dict[str, Any]:
        document = ExtractionRepository.get_document_by_id(db, document_id, current_user.tenant_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")

        pages = document.pages
        if not pages:
            raise HTTPException(
                status_code=400,
                detail="No OCR pages found for document. Please run OCR step first.",
            )

        full_raw_text = "\n".join([p.ocr_raw_text or "" for p in pages])
        first_page_tokens = []
        if pages[0].bounding_box_data:
            bbox_data = pages[0].bounding_box_data
            if "tokens" in bbox_data and isinstance(bbox_data["tokens"], list):
                for t in bbox_data["tokens"]:
                    if isinstance(t, dict):
                        text = t.get("text", "")
                        bbox = t.get("bounding_box") or {}
                        if isinstance(bbox, dict):
                            first_page_tokens.append({
                                "text": text,
                                "x": bbox.get("x", 0.0),
                                "y": bbox.get("y", 0.0),
                                "width": bbox.get("width", 0.0),
                                "height": bbox.get("height", 0.0),
                            })
            elif "bounding_boxes" in bbox_data:
                bbox_dict = bbox_data["bounding_boxes"]
                if isinstance(bbox_dict, dict):
                    for text, box in bbox_dict.items():
                        if isinstance(box, dict):
                            first_page_tokens.append({
                                "text": text,
                                "x": box.get("x", 0.0),
                                "y": box.get("y", 0.0),
                                "width": box.get("width", 0.0),
                                "height": box.get("height", 0.0),
                            })
                        elif isinstance(box, (list, tuple)) and len(box) >= 4:
                            first_page_tokens.append({
                                "text": text,
                                "x": box[0],
                                "y": box[1],
                                "width": box[2],
                                "height": box[3],
                            })

        # 1. Classify Document Type
        classification = DocumentClassifier.classify(full_raw_text)
        document.document_type_id = classification.document_type_id

        # 2. Extract Headers
        header_fields = HeaderExtractor.extract_headers(full_raw_text, first_page_tokens)

        # 3. Extract Line Items Table
        line_items = TableExtractor.extract_table(full_raw_text, bounding_boxes=first_page_tokens)

        # 4. Clear Old Extractions
        ExtractionRepository.clear_document_extractions(db, document.document_id)

        # 5. Insert Header Extractions (All start as UNVERIFIED requiring human review)
        for hf in header_fields:
            ExtractionRepository.create_extraction(
                db=db,
                document_id=document.document_id,
                page_id=pages[0].page_id,
                field_category="HEADER",
                extracted_field=hf.field_name,
                extracted_value=str(hf.extracted_value) if hf.extracted_value else None,
                confidence_score=hf.confidence_score,
                bounding_box=hf.bounding_box,
                extracted_by="EXIM_INTELLIGENCE_ENGINE",
                verified_status="UNVERIFIED",
            )
            if hf.field_name == "invoice_number" and hf.extracted_value:
                document.document_number = str(hf.extracted_value)

        # 6. Insert Line Item Extractions
        for item in line_items:
            for field_name, field_val in [
                ("product_code", getattr(item, "product_code", None)),
                ("hs_code", item.hs_code),
                ("description", item.description),
                ("quantity", str(item.quantity) if item.quantity else None),
                ("unit_price", str(item.unit_price) if item.unit_price else None),
                ("line_total", str(item.line_total)),
            ]:
                if field_val is not None:
                    ExtractionRepository.create_extraction(
                        db=db,
                        document_id=document.document_id,
                        page_id=pages[0].page_id,
                        field_category="LINE_ITEM",
                        line_item_index=item.line_index,
                        extracted_field=field_name,
                        extracted_value=field_val,
                        confidence_score=item.confidence_score,
                        extracted_by="EXIM_TABLE_PARSER",
                        verified_status="UNVERIFIED",
                    )

        # 7. Save Hybrid JSONB directly on Document model
        document.extracted_data = {
            "document_type": classification.model_dump(),
            "header": {hf.field_name: hf.extracted_value for hf in header_fields},
            "line_items": [item.model_dump() for item in line_items],
            "total_line_items": len(line_items),
        }

        # Status remains strictly PENDING_REVIEW (rendered as REQUIRES REVIEW badge)
        document.processing_status = "PENDING_REVIEW"
        db.commit()

        # Record in immutable audit log
        from app.core.audit import log_audit_event
        log_audit_event(
            db=db,
            tenant_id=current_user.tenant_id,
            user_id=current_user.user_id,
            module_name="extraction",
            action="EXTRACTION_COMPLETED",
            entity_name="document",
            entity_id=document.document_id,
        )

        return {
            "document_id": str(document.document_id),
            "document_type": classification.model_dump(),
            "header_fields_extracted": len(header_fields),
            "line_items_extracted": len(line_items),
            "status": "PENDING_REVIEW",
            "extracted_data": document.extracted_data,
        }

    @staticmethod
    def get_extractions(
        db: Session, document_id: uuid.UUID, current_user: User
    ) -> List[DocumentExtraction]:
        return ExtractionRepository.get_document_extractions(db, document_id, current_user.tenant_id)

    @staticmethod
    def update_extraction(
        db: Session,
        document_id: uuid.UUID,
        extraction_id: uuid.UUID,
        corrected_value: str,
        current_user: User,
    ) -> DocumentExtraction:
        extraction = ExtractionRepository.get_extraction_by_id(
            db, extraction_id, document_id, current_user.tenant_id
        )
        if not extraction:
            raise HTTPException(status_code=404, detail="Extraction record not found")

        extraction.corrected_value = corrected_value
        extraction.verified_status = "HUMAN_VERIFIED"

        # Check if ALL extractions for this document are HUMAN_VERIFIED
        document = extraction.document
        if document:
            all_exts = document.extractions
            if all(e.verified_status == "HUMAN_VERIFIED" for e in all_exts):
                document.processing_status = "VERIFIED"
            else:
                document.processing_status = "PENDING_REVIEW"

        db.commit()
        db.refresh(extraction)

        from app.core.audit import log_audit_event
        log_audit_event(
            db=db,
            tenant_id=current_user.tenant_id,
            user_id=current_user.user_id,
            module_name="extraction",
            action="EXTRACTION_HUMAN_VERIFIED",
            entity_name="document_extraction",
            entity_id=extraction.extraction_id,
        )

        return extraction


    @staticmethod
    def upsert_extraction(
        db: Session,
        document_id: uuid.UUID,
        corrected_value: str,
        current_user: User,
        extraction_id: Optional[uuid.UUID] = None,
        line_item_index: Optional[int] = None,
        field_name: Optional[str] = None,
        field_category: str = "LINE_ITEM",
    ) -> DocumentExtraction:
        extraction = None
        if extraction_id:
            extraction = ExtractionRepository.get_extraction_by_id(
                db, extraction_id, document_id, current_user.tenant_id
            )

        if not extraction and line_item_index and field_name:
            # Search for existing extraction by (document_id, line_item_index, field_name)
            all_exts = ExtractionRepository.get_document_extractions(db, document_id, current_user.tenant_id)
            for e in all_exts:
                if e.line_item_index == line_item_index and e.extracted_field == field_name:
                    extraction = e
                    break

        if not extraction:
            # Create a brand new extraction entity for human-edited value
            doc = ExtractionRepository.get_document_by_id(db, document_id, current_user.tenant_id)
            if not doc:
                raise HTTPException(status_code=404, detail="Document not found")

            first_page_id = doc.pages[0].page_id if doc.pages else None
            extraction = ExtractionRepository.create_extraction(
                db=db,
                document_id=document_id,
                page_id=first_page_id,
                field_category=field_category,
                line_item_index=line_item_index,
                extracted_field=field_name or "custom_field",
                extracted_value=corrected_value,
                confidence_score=1.0,
                extracted_by="HUMAN_USER",
                verified_status="HUMAN_VERIFIED",
            )
            extraction.corrected_value = corrected_value
        else:
            extraction.corrected_value = corrected_value
            extraction.verified_status = "HUMAN_VERIFIED"

        document = extraction.document
        if document:
            all_exts = document.extractions
            if all(e.verified_status == "HUMAN_VERIFIED" for e in all_exts):
                document.processing_status = "VERIFIED"
            else:
                document.processing_status = "PENDING_REVIEW"

        db.commit()
        db.refresh(extraction)

        from app.core.audit import log_audit_event
        log_audit_event(
            db=db,
            tenant_id=current_user.tenant_id,
            user_id=current_user.user_id,
            module_name="extraction",
            action="EXTRACTION_HUMAN_VERIFIED",
            entity_name="document_extraction",
            entity_id=extraction.extraction_id,
        )

        return extraction
