import os
from datetime import datetime, timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from app.generation.schemas import (
    AnnexureGenerationRequest,
    COOGenerationRequest,
    DeliveryOrderGenerationRequest,
    InvoiceGenerationRequest,
    PackingListGenerationRequest,
)


class TradePDFGenerator:
    @staticmethod
    def generate_invoice_pdf(req: InvoiceGenerationRequest, output_path: str, invoice_number: str) -> int:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        doc = SimpleDocTemplate(output_path, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        styles = getSampleStyleSheet()
        story = []

        # Title
        title_style = ParagraphStyle("TitleStyle", parent=styles["Heading1"], fontSize=18, leading=22, textColor=colors.HexColor("#1A365D"), alignment=1)
        story.append(Paragraph("COMMERCIAL INVOICE", title_style))
        story.append(Spacer(1, 10))

        # Header Info Table
        inv_date = req.invoice_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        header_data = [
            [
                Paragraph(f"<b>EXPORTER / SHIPPER:</b><br/>{req.exporter.name}<br/>{req.exporter.address}<br/><b>Country:</b> {req.exporter.country}<br/><b>Tax/GSTIN:</b> {req.exporter.tax_id or 'N/A'}<br/><b>IEC:</b> {req.exporter.iec_code or 'N/A'}", styles["Normal"]),
                Paragraph(f"<b>INVOICE NO:</b> {invoice_number}<br/><b>DATE:</b> {inv_date}<br/><b>INCOTERMS:</b> {req.incoterms}<br/><b>CURRENCY:</b> {req.currency}<br/><b>PAYMENT:</b> {req.payment_terms}", styles["Normal"]),
            ],
            [
                Paragraph(f"<b>CONSIGNEE / IMPORTER:</b><br/>{req.importer.name}<br/>{req.importer.address}<br/><b>Country:</b> {req.importer.country}<br/><b>Tax ID:</b> {req.importer.tax_id or 'N/A'}", styles["Normal"]),
                Paragraph(f"<b>PORT OF LOADING:</b> {req.port_of_loading}<br/><b>PORT OF DISCHARGE:</b> {req.port_of_discharge}<br/><b>VESSEL / VOYAGE:</b> {req.vessel_name} / {req.voyage_no}", styles["Normal"]),
            ],
        ]
        header_table = Table(header_data, colWidths=[270, 270])
        header_table.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#CBD5E1")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(header_table)
        story.append(Spacer(1, 14))

        # Line Items Table (Supports Product Code / SKU Column dynamically)
        has_prod_code = any(bool(item.product_code) for item in req.line_items)

        if has_prod_code:
            item_headers = ["Item #", "Product Code", "HS Code", "Product Description", "Qty", "Unit", f"Price ({req.currency})", f"Total ({req.currency})"]
            col_widths = [35, 70, 65, 140, 50, 45, 65, 70]
        else:
            item_headers = ["Item #", "HS Code", "Product Description", "Qty", "Unit", f"Price ({req.currency})", f"Total ({req.currency})"]
            col_widths = [40, 75, 185, 55, 45, 65, 75]

        item_data = [item_headers]
        total_sum = 0.0

        for item in req.line_items:
            total_sum += item.total_price
            row = [str(item.item_no)]
            if has_prod_code:
                row.append(item.product_code or "-")
            row.extend([
                item.hs_code or "-",
                Paragraph(item.description, styles["Normal"]),
                f"{item.quantity:,.2f}",
                item.unit,
                f"{item.unit_price:,.2f}",
                f"{item.total_price:,.2f}",
            ])
            item_data.append(row)

        # Total Row
        tot_row = [""]
        if has_prod_code:
            tot_row.append("")
        tot_row.extend(["", Paragraph("<b>TOTAL INVOICE VALUE</b>", styles["Normal"]), "", "", "", Paragraph(f"<b>{req.currency} {total_sum:,.2f}</b>", styles["Normal"])])
        item_data.append(tot_row)

        line_table = Table(item_data, colWidths=col_widths)
        line_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("ALIGN", (0, 0), (-1, 0), "CENTER"),
            ("ALIGN", (3, 1), (-1, -1), "RIGHT"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#F1F5F9")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(line_table)
        story.append(Spacer(1, 14))

        # Dynamic Bank & Signatory Footer Table
        bank_info_text = (
            f"<b>BANK WIRE INSTRUCTIONS:</b><br/>Bank: {req.bank_name}<br/>A/C No: {req.bank_account_no}<br/>SWIFT Code: {req.bank_swift_code}<br/><br/><b>Remarks:</b> {req.remarks or 'N/A'}"
            if req.bank_name and req.bank_account_no
            else f"<b>PAYMENT TERMS & REMARKS:</b><br/><b>Payment Terms:</b> {req.payment_terms or 'Standard Export Terms'}<br/><b>Remarks:</b> {req.remarks or 'Goods manufactured under international export compliance.'}"
        )
        sig_text = req.authorized_signatory or "Authorized Signatory"

        footer_data = [
            [
                Paragraph(bank_info_text, styles["Normal"]),
                Paragraph(f"<b>FOR {req.exporter.name.upper()}:</b><br/><br/><br/>___________________________________<br/><b>{sig_text}</b><br/>Authorized Signatory & Company Stamp", styles["Normal"]),
            ]
        ]
        footer_table = Table(footer_data, colWidths=[300, 240])
        footer_table.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(footer_table)

        doc.build(story)
        return os.path.getsize(output_path)

    @staticmethod
    def generate_packing_list_pdf(req: PackingListGenerationRequest, output_path: str, pl_number: str) -> int:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        doc = SimpleDocTemplate(output_path, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        styles = getSampleStyleSheet()
        story = []

        title_style = ParagraphStyle("TitleStyle", parent=styles["Heading1"], fontSize=18, leading=22, textColor=colors.HexColor("#1A365D"), alignment=1)
        story.append(Paragraph("EXPORT PACKING LIST", title_style))
        story.append(Spacer(1, 10))

        pl_date = req.packing_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        header_data = [
            [
                Paragraph(f"<b>EXPORTER:</b><br/>{req.exporter.name}<br/>{req.exporter.address}", styles["Normal"]),
                Paragraph(f"<b>PACKING LIST NO:</b> {pl_number}<br/><b>DATE:</b> {pl_date}<br/><b>INV REF:</b> {req.invoice_reference}", styles["Normal"]),
            ],
            [
                Paragraph(f"<b>CONSIGNEE:</b><br/>{req.importer.name}<br/>{req.importer.address}", styles["Normal"]),
                Paragraph(f"<b>CONTAINER NO:</b> {req.container_number or 'N/A'}<br/><b>SEAL NO:</b> {req.seal_number or 'N/A'}<br/><b>POL / POD:</b> {req.port_of_loading} / {req.port_of_discharge}", styles["Normal"]),
            ],
        ]
        header_table = Table(header_data, colWidths=[270, 270])
        header_table.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#CBD5E1")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(header_table)
        story.append(Spacer(1, 14))

        item_headers = ["Item #", "HS Code", "Description", "Pkgs / Cartons", "Qty / Units", "Net Wt (KG)", "Gross Wt (KG)"]
        item_data = [item_headers]

        tot_pkgs = 0
        tot_gw = 0.0
        tot_nw = 0.0

        for item in req.line_items:
            pkgs = item.packages_count or 1
            gw = item.gross_weight or (item.quantity * 1.05)
            nw = item.net_weight or item.quantity
            tot_pkgs += pkgs
            tot_gw += gw
            tot_nw += nw
            item_data.append([
                str(item.item_no),
                item.hs_code,
                Paragraph(item.description, styles["Normal"]),
                f"{pkgs} {item.package_type or 'CTN'}",
                f"{item.quantity:,.1f} {item.unit}",
                f"{nw:,.2f}",
                f"{gw:,.2f}",
            ])

        tot_qty = sum(item.quantity for item in req.line_items)
        unit_label = req.line_items[0].unit if req.line_items else "PCS"

        item_data.append([
            "",
            "",
            Paragraph("<b>TOTALS</b>", styles["Normal"]),
            Paragraph(f"<b>{tot_pkgs} PKGS</b>", styles["Normal"]),
            Paragraph(f"<b>{tot_qty:,.1f} {unit_label}</b>", styles["Normal"]),
            Paragraph(f"<b>{tot_nw:,.2f} KG</b>", styles["Normal"]),
            Paragraph(f"<b>{tot_gw:,.2f} KG</b>", styles["Normal"]),
        ])

        line_table = Table(item_data, colWidths=[35, 70, 175, 70, 70, 60, 60])
        line_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#F1F5F9")),
            ("ALIGN", (3, 1), (-1, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(line_table)
        story.append(Spacer(1, 20))

        story.append(Paragraph(f"<b>AUTHORIZED SIGNATURE:</b> {req.authorized_signatory} &nbsp;&nbsp;&nbsp;&nbsp; <b>DATE:</b> {pl_date}", styles["Normal"]))
        doc.build(story)
        return os.path.getsize(output_path)

    @staticmethod
    def generate_coo_pdf(req: COOGenerationRequest, output_path: str, coo_number: str) -> int:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        doc = SimpleDocTemplate(output_path, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        styles = getSampleStyleSheet()
        story = []

        title_style = ParagraphStyle("TitleStyle", parent=styles["Heading1"], fontSize=18, leading=22, textColor=colors.HexColor("#065F46"), alignment=1)
        story.append(Paragraph("CERTIFICATE OF ORIGIN", title_style))
        story.append(Paragraph(f"<b>Issued by:</b> {req.chamber_of_commerce_name}", ParagraphStyle("Sub", alignment=1, fontSize=10, textColor=colors.gray)))
        story.append(Spacer(1, 12))

        header_data = [
            [
                Paragraph(f"<b>1. GOODS CONSIGNED FROM (Exporter):</b><br/>{req.exporter.name}<br/>{req.exporter.address}<br/><b>Country:</b> {req.country_of_origin}", styles["Normal"]),
                Paragraph(f"<b>CERTIFICATE NO:</b> {coo_number}<br/><b>INVOICE NO:</b> {req.invoice_number}<br/><b>DATE:</b> {req.invoice_date}", styles["Normal"]),
            ],
            [
                Paragraph(f"<b>2. GOODS CONSIGNED TO (Importer):</b><br/>{req.importer.name}<br/>{req.importer.address}<br/><b>Destination:</b> {req.country_of_destination}", styles["Normal"]),
                Paragraph(f"<b>3. TRANSPORT & ROUTE:</b><br/>{req.transport_details}", styles["Normal"]),
            ],
        ]
        header_table = Table(header_data, colWidths=[270, 270])
        header_table.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#065F46")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#A7F3D0")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F0FDF4")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(header_table)
        story.append(Spacer(1, 14))

        item_headers = ["Item #", "HS Tariff Code", "Description of Originating Goods", "Quantity & Unit"]
        item_data = [item_headers]
        for item in req.line_items:
            item_data.append([str(item.item_no), item.hs_code, Paragraph(item.description, styles["Normal"]), f"{item.quantity:,.2f} {item.unit}"])

        item_table = Table(item_data, colWidths=[50, 100, 270, 120])
        item_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#065F46")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#A7F3D0")),
        ]))
        story.append(item_table)
        story.append(Spacer(1, 20))

        story.append(Paragraph(f"<b>DECLARATION BY EXPORTER:</b><br/>The undersigned hereby declares that the above details and statements are correct and that all goods were produced in <b>{req.country_of_origin}</b>.<br/><br/><b>CHAMBER CERTIFICATION & SEAL:</b> Certified by {req.chamber_of_commerce_name}.", styles["Normal"]))
        doc.build(story)
        return os.path.getsize(output_path)

    @staticmethod
    def generate_delivery_order_pdf(req: DeliveryOrderGenerationRequest, output_path: str, do_number: str) -> int:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        doc = SimpleDocTemplate(output_path, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        styles = getSampleStyleSheet()
        story = []

        title_style = ParagraphStyle("TitleStyle", parent=styles["Heading1"], fontSize=18, leading=22, textColor=colors.HexColor("#831843"), alignment=1)
        story.append(Paragraph("OCEAN CARRIER DELIVERY ORDER", title_style))
        story.append(Spacer(1, 10))

        header_data = [
            [
                Paragraph(f"<b>CARRIER:</b> {req.carrier_name}<br/><b>CONSIGNEE:</b> {req.consignee.name}<br/>{req.consignee.address}", styles["Normal"]),
                Paragraph(f"<b>DELIVERY ORDER NO:</b> {do_number}<br/><b>B/L NUMBER:</b> {req.bl_number}<br/><b>VESSEL / VOYAGE:</b> {req.vessel_name} / {req.voyage_no}<br/><b>TERMINAL:</b> {req.terminal_location or 'Main Terminal'}", styles["Normal"]),
            ]
        ]
        header_table = Table(header_data, colWidths=[270, 270])
        header_table.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#BE185D")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FDF2F8")),
        ]))
        story.append(header_table)
        story.append(Spacer(1, 14))

        container_list_str = "<br/>".join([f"• Container: <b>{c}</b>" for c in req.container_numbers])
        story.append(Paragraph(f"<b>AUTHORIZED CONTAINERS FOR CARGO RELEASE:</b><br/>{container_list_str}<br/><br/><b>Cargo Description:</b> {req.cargo_description}<br/><br/><b>PORT TERMINAL INSTRUCTION:</b> Please deliver the above listed containers to the authorized consignee or their appointed clearing agent upon settlement of all landing charges.", styles["Normal"]))
        story.append(Spacer(1, 25))

        story.append(Paragraph(f"<b>ISSUED BY:</b> {req.carrier_name} &nbsp;&nbsp;&nbsp;&nbsp; <b>AGENT:</b> {req.authorized_signatory}", styles["Normal"]))
        doc.build(story)
        return os.path.getsize(output_path)

    @staticmethod
    def generate_annexure_pdf(req: AnnexureGenerationRequest, output_path: str, ann_number: str) -> int:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        doc = SimpleDocTemplate(output_path, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        styles = getSampleStyleSheet()
        story = []

        title_style = ParagraphStyle("TitleStyle", parent=styles["Heading1"], fontSize=16, leading=20, textColor=colors.HexColor("#1E293B"), alignment=1)
        story.append(Paragraph(req.annexure_title.upper(), title_style))
        story.append(Spacer(1, 14))

        story.append(Paragraph(f"<b>ANNEXURE NO:</b> {ann_number} &nbsp;&nbsp;&nbsp;&nbsp; <b>INVOICE REF:</b> {req.invoice_number}<br/><b>CUSTOMS STATION:</b> {req.customs_station}<br/><b>EXPORTER:</b> {req.exporter.name} ({req.exporter.address})", styles["Normal"]))
        story.append(Spacer(1, 14))

        story.append(Paragraph(f"<b>STATUTORY DECLARATION:</b><br/>{req.declaration_text}", styles["Normal"]))
        story.append(Spacer(1, 25))

        story.append(Paragraph(f"<b>AUTHORIZED SIGNATORY:</b> {req.authorized_signatory}<br/><b>DATE:</b> {datetime.now(timezone.utc).strftime('%Y-%m-%d')}", styles["Normal"]))
        doc.build(story)
        return os.path.getsize(output_path)
