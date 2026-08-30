import os
import uuid
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.documents import service as doc_service
from app.generation.numbering import NumberingSeriesService
from app.generation.pdf_generator import TradePDFGenerator
from app.generation.repository import GenerationRepository
from app.generation.schemas import (
    AnnexureGenerationRequest,
    COOGenerationRequest,
    DeliveryOrderGenerationRequest,
    GeneratedDocumentResponse,
    InvoiceGenerationRequest,
    PackingListGenerationRequest,
)
from app.models.user import User


class GenerationService:
    @staticmethod
    def generate_commercial_invoice(
        db: Session, req: InvoiceGenerationRequest, current_user: User
    ) -> GeneratedDocumentResponse:
        inv_num = req.invoice_number or NumberingSeriesService.get_next_number(
            db, current_user.tenant_id, "COMMERCIAL_INVOICE"
        )
        storage_dir = os.path.join("storage", "documents", str(current_user.tenant_id))
        os.makedirs(storage_dir, exist_ok=True)
        file_name = f"{inv_num}_Commercial_Invoice.pdf"
        output_path = os.path.join(storage_dir, file_name)

        file_size = TradePDFGenerator.generate_invoice_pdf(req, output_path, inv_num)

        with open(output_path, "rb") as f:
            content_bytes = f.read()
        content_hash = doc_service.calculate_sha256(content_bytes)

        total_val = sum([item.total_price for item in req.line_items])

        extracted_data = {
            "document_type": {
                "document_type_id": "COMMERCIAL_INVOICE",
                "document_type_name": "Commercial Invoice",
                "confidence": 1.0,
                "indicators_matched": ["canonical_generated"],
            },
            "header": {
                "invoice_number": inv_num,
                "invoice_date": req.invoice_date or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                "currency": req.currency,
                "total_amount": f"{total_val:,.2f}",
                "incoterms": req.incoterms,
                "shipper_name": req.exporter.name,
                "consignee_name": req.importer.name,
                "port_of_loading": req.port_of_loading,
                "port_of_discharge": req.port_of_discharge,
            },
            "line_items": [item.model_dump() for item in req.line_items],
            "total_line_items": len(req.line_items),
        }

        org_id = doc_service.get_effective_organization_id(db, current_user)

        doc = GenerationRepository.create_generated_document(
            db=db,
            tenant_id=current_user.tenant_id,
            organization_id=org_id,
            shipment_id=req.shipment_id,
            document_number=inv_num,
            document_type_id="COMMERCIAL_INVOICE",
            file_name=file_name,
            file_path=output_path,
            file_size=file_size,
            content_hash=content_hash,
            uploaded_by=current_user.user_id,
            extracted_data=extracted_data,
        )

        return GeneratedDocumentResponse(
            document_id=doc.document_id,
            shipment_id=doc.shipment_id,
            document_number=doc.document_number,
            document_type_id=doc.document_type_id,
            file_name=doc.file_name,
            file_path=doc.file_path,
            file_size=doc.file_size,
            content_hash=doc.content_hash,
            total_amount=total_val,
            currency=req.currency,
            download_url=f"/documents/generated/{doc.document_id}/download",
            created_at=doc.created_at,
        )

    @staticmethod
    def generate_packing_list(
        db: Session, req: PackingListGenerationRequest, current_user: User
    ) -> GeneratedDocumentResponse:
        pl_num = req.packing_list_number or NumberingSeriesService.get_next_number(
            db, current_user.tenant_id, "PACKING_LIST"
        )
        storage_dir = os.path.join("storage", "documents", str(current_user.tenant_id))
        os.makedirs(storage_dir, exist_ok=True)
        file_name = f"{pl_num}_Packing_List.pdf"
        output_path = os.path.join(storage_dir, file_name)

        file_size = TradePDFGenerator.generate_packing_list_pdf(req, output_path, pl_num)

        with open(output_path, "rb") as f:
            content_bytes = f.read()
        content_hash = doc_service.calculate_sha256(content_bytes)

        extracted_data = {
            "document_type": {
                "document_type_id": "PACKING_LIST",
                "document_type_name": "Packing List",
                "confidence": 1.0,
                "indicators_matched": ["canonical_generated"],
            },
            "header": {
                "packing_list_number": pl_num,
                "invoice_number": req.invoice_reference,
                "shipper_name": req.exporter.name,
                "consignee_name": req.importer.name,
                "total_packages": req.total_packages or sum(item.packages_count or 1 for item in req.line_items),
                "gross_weight": f"{(req.total_gross_weight or 0.0):,.2f}",
                "net_weight": f"{(req.total_net_weight or 0.0):,.2f}",
            },
            "line_items": [item.model_dump() for item in req.line_items],
            "total_line_items": len(req.line_items),
        }

        org_id = doc_service.get_effective_organization_id(db, current_user)

        doc = GenerationRepository.create_generated_document(
            db=db,
            tenant_id=current_user.tenant_id,
            organization_id=org_id,
            shipment_id=req.shipment_id,
            document_number=pl_num,
            document_type_id="PACKING_LIST",
            file_name=file_name,
            file_path=output_path,
            file_size=file_size,
            content_hash=content_hash,
            uploaded_by=current_user.user_id,
            extracted_data=extracted_data,
        )

        return GeneratedDocumentResponse(
            document_id=doc.document_id,
            shipment_id=doc.shipment_id,
            document_number=doc.document_number,
            document_type_id=doc.document_type_id,
            file_name=doc.file_name,
            file_path=doc.file_path,
            file_size=doc.file_size,
            content_hash=doc.content_hash,
            download_url=f"/documents/generated/{doc.document_id}/download",
            created_at=doc.created_at,
        )

    @staticmethod
    def generate_coo(
        db: Session, req: COOGenerationRequest, current_user: User
    ) -> GeneratedDocumentResponse:
        coo_num = req.coo_number or NumberingSeriesService.get_next_number(
            db, current_user.tenant_id, "CERTIFICATE_OF_ORIGIN"
        )
        storage_dir = os.path.join("storage", "documents", str(current_user.tenant_id))
        os.makedirs(storage_dir, exist_ok=True)
        file_name = f"{coo_num}_Certificate_Of_Origin.pdf"
        output_path = os.path.join(storage_dir, file_name)

        file_size = TradePDFGenerator.generate_coo_pdf(req, output_path, coo_num)

        with open(output_path, "rb") as f:
            content_bytes = f.read()
        content_hash = doc_service.calculate_sha256(content_bytes)

        extracted_data = {
            "document_type": {
                "document_type_id": "CERTIFICATE_OF_ORIGIN",
                "document_type_name": "Certificate of Origin",
                "confidence": 1.0,
            },
            "header": {
                "coo_number": coo_num,
                "invoice_number": req.invoice_number,
                "country_of_origin": req.country_of_origin,
                "country_of_destination": req.country_of_destination,
                "chamber_name": req.chamber_of_commerce_name,
            },
            "line_items": [item.model_dump() for item in req.line_items],
        }

        org_id = doc_service.get_effective_organization_id(db, current_user)

        doc = GenerationRepository.create_generated_document(
            db=db,
            tenant_id=current_user.tenant_id,
            organization_id=org_id,
            shipment_id=req.shipment_id,
            document_number=coo_num,
            document_type_id="CERTIFICATE_OF_ORIGIN",
            file_name=file_name,
            file_path=output_path,
            file_size=file_size,
            content_hash=content_hash,
            uploaded_by=current_user.user_id,
            extracted_data=extracted_data,
        )

        return GeneratedDocumentResponse(
            document_id=doc.document_id,
            shipment_id=doc.shipment_id,
            document_number=doc.document_number,
            document_type_id=doc.document_type_id,
            file_name=doc.file_name,
            file_path=doc.file_path,
            file_size=doc.file_size,
            content_hash=doc.content_hash,
            download_url=f"/documents/generated/{doc.document_id}/download",
            created_at=doc.created_at,
        )

    @staticmethod
    def generate_delivery_order(
        db: Session, req: DeliveryOrderGenerationRequest, current_user: User
    ) -> GeneratedDocumentResponse:
        do_num = req.delivery_order_number or NumberingSeriesService.get_next_number(
            db, current_user.tenant_id, "DELIVERY_ORDER"
        )
        storage_dir = os.path.join("storage", "documents", str(current_user.tenant_id))
        os.makedirs(storage_dir, exist_ok=True)
        file_name = f"{do_num}_Delivery_Order.pdf"
        output_path = os.path.join(storage_dir, file_name)

        file_size = TradePDFGenerator.generate_delivery_order_pdf(req, output_path, do_num)

        with open(output_path, "rb") as f:
            content_bytes = f.read()
        content_hash = doc_service.calculate_sha256(content_bytes)

        extracted_data = {
            "document_type": {
                "document_type_id": "DELIVERY_ORDER",
                "document_type_name": "Delivery Order",
                "confidence": 1.0,
            },
            "header": {
                "delivery_order_number": do_num,
                "bl_number": req.bl_number,
                "carrier_name": req.carrier_name,
                "vessel_name": req.vessel_name,
                "voyage_no": req.voyage_no,
                "consignee_name": req.consignee.name,
                "containers": req.container_numbers,
            },
        }

        org_id = doc_service.get_effective_organization_id(db, current_user)

        doc = GenerationRepository.create_generated_document(
            db=db,
            tenant_id=current_user.tenant_id,
            organization_id=org_id,
            shipment_id=req.shipment_id,
            document_number=do_num,
            document_type_id="DELIVERY_ORDER",
            file_name=file_name,
            file_path=output_path,
            file_size=file_size,
            content_hash=content_hash,
            uploaded_by=current_user.user_id,
            extracted_data=extracted_data,
        )

        return GeneratedDocumentResponse(
            document_id=doc.document_id,
            shipment_id=doc.shipment_id,
            document_number=doc.document_number,
            document_type_id=doc.document_type_id,
            file_name=doc.file_name,
            file_path=doc.file_path,
            file_size=doc.file_size,
            content_hash=doc.content_hash,
            download_url=f"/documents/generated/{doc.document_id}/download",
            created_at=doc.created_at,
        )

    @staticmethod
    def generate_annexure(
        db: Session, req: AnnexureGenerationRequest, current_user: User
    ) -> GeneratedDocumentResponse:
        ann_num = NumberingSeriesService.get_next_number(
            db, current_user.tenant_id, "ANNEXURE"
        )
        storage_dir = os.path.join("storage", "documents", str(current_user.tenant_id))
        os.makedirs(storage_dir, exist_ok=True)
        file_name = f"{ann_num}_Customs_Annexure.pdf"
        output_path = os.path.join(storage_dir, file_name)

        file_size = TradePDFGenerator.generate_annexure_pdf(req, output_path, ann_num)

        with open(output_path, "rb") as f:
            content_bytes = f.read()
        content_hash = doc_service.calculate_sha256(content_bytes)

        org_id = doc_service.get_effective_organization_id(db, current_user)

        doc = GenerationRepository.create_generated_document(
            db=db,
            tenant_id=current_user.tenant_id,
            organization_id=org_id,
            shipment_id=req.shipment_id,
            document_number=ann_num,
            document_type_id="ANNEXURE",
            file_name=file_name,
            file_path=output_path,
            file_size=file_size,
            content_hash=content_hash,
            uploaded_by=current_user.user_id,
            extracted_data={"annexure_title": req.annexure_title, "invoice_number": req.invoice_number},
        )

        return GeneratedDocumentResponse(
            document_id=doc.document_id,
            shipment_id=doc.shipment_id,
            document_number=doc.document_number,
            document_type_id=doc.document_type_id,
            file_name=doc.file_name,
            file_path=doc.file_path,
            file_size=doc.file_size,
            content_hash=doc.content_hash,
            download_url=f"/documents/generated/{doc.document_id}/download",
            created_at=doc.created_at,
        )
