from anyio import from_thread
from fastapi import FastAPI, Depends, HTTPException
from contextlib import asynccontextmanager
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.db.session import get_db
from app.events.producer import usage_producer
from app.auth.api import router as auth_router
from app.users.api import router as users_router
from app.tenants.api import router as tenants_router
from app.tenants.api_settings import router as tenant_settings_router
from app.tenants.api_configuration import router as tenant_configuration_router
from app.organizations.api import router as organizations_router
from app.ProductMaster.api import router as product_master_router
from app.CustomerMaster.api import router as customer_master_router
from app.SupplierMaster.api import router as supplier_master_router
from app.CountryMaster.api import router as country_master_router
from app.TradeDocumentMaster.api import router as trade_document_master_router
from app.documents.api import router as documents_router
from app.ocr.api import router as ocr_router
from app.extraction.api import router as extractions_router
from app.validation.api import router as validations_router
from app.generation.api import router as generation_router
from app.roles.api import router as roles_router
from app.scim.api import router as scim_router
from app.meters.api import router as meters_router
from app.packs.api import router as packs_router
from app.declarations.api import router as declarations_router
from app.ContainerType.api import router as container_type_router
from app.PartyMaster.api import router as party_master_router
from app.Category.api import router as category_router
from app.Item.api import router as item_router
from app.BulkEnrichment.api import router as bulk_enrichment_router
from app.Node.api import router as node_router
from app.Content.api import router as content_router
from app.QualityScore.api import router as quality_score_router
from app.Contract.api import router as contract_router
from app.ReferenceDataSource.api import router as reference_data_source_router
from app.ExchangeRate.api import router as exchange_rate_router
from app.Uqc.api import router as uqc_router
from app.DangerousGoods.api import router as dangerous_goods_router
from app.WorkingCalendar.api import router as working_calendar_router
from app.Dedup.api import router as dedup_router
from app.routing.api import router as routing_router

import app.models  # Ensures all models are loaded into SQLAlchemy registry

# Load Country Packs
from app.packs.registry import pack_registry
import app.packs.jurisdictions.india_v0

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Connect Kafka Producer on Startup
    await usage_producer.start()
    yield
    # Disconnect on Shutdown
    await usage_producer.stop()

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Enterprise EXIM Backend",
    description="Backend Foundation for Enterprise EXIM Platform",
    version="1.0.0",
    lifespan=lifespan,
)

from app.config import settings

# Add CORS Middleware to allow React Frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.FRONTEND_CORS_ORIGINS.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(users_router, prefix="/users", tags=["users"])
app.include_router(tenants_router, prefix="/tenants", tags=["tenants"])
app.include_router(tenant_settings_router, prefix="/tenants", tags=["tenants"])
app.include_router(tenant_configuration_router, prefix="/tenants", tags=["tenants"])
app.include_router(organizations_router, prefix="/organizations", tags=["organizations"])
app.include_router(product_master_router, prefix="/product-masters", tags=["product-masters"])
app.include_router(customer_master_router, prefix="/customer-masters", tags=["customer-masters"])
app.include_router(supplier_master_router, prefix="/supplier-masters", tags=["supplier-masters"])
app.include_router(country_master_router, prefix="/country-masters", tags=["country-masters"])
app.include_router(trade_document_master_router, prefix="/trade-document-masters", tags=["trade-document-masters"])
app.include_router(documents_router, prefix="/documents", tags=["documents"])
app.include_router(ocr_router, tags=["OCR & Document Intelligence"])
app.include_router(extractions_router, tags=["Document Intelligence & Extraction"])
app.include_router(validations_router, tags=["Compliance & Validation Rules Engine"])
app.include_router(generation_router, tags=["Trade Document Generation & PDF Engine (E2-S5)"])
app.include_router(roles_router, prefix="/roles", tags=["roles"])
app.include_router(scim_router, prefix="/scim/v2", tags=["scim"])
app.include_router(meters_router, prefix="/meters", tags=["meters"])
app.include_router(packs_router, prefix="/tenants", tags=["packs"])
app.include_router(declarations_router, prefix="/tenants", tags=["declarations"])
app.include_router(container_type_router, prefix="/container-types", tags=["Container Types"])
app.include_router(party_master_router, prefix="/parties", tags=["Parties"])
app.include_router(category_router, prefix="/categories", tags=["Categories"])
app.include_router(item_router, prefix="/items", tags=["Items"])
app.include_router(bulk_enrichment_router, prefix="/bulk-enrichment-runs", tags=["Bulk Enrichment"])
app.include_router(node_router, prefix="/nodes", tags=["Nodes"])
app.include_router(content_router, tags=["Trade Content"])
app.include_router(contract_router, prefix="/contracts", tags=["Contracts"])
app.include_router(reference_data_source_router, prefix="/reference-data-sources", tags=["Reference Data"])
app.include_router(exchange_rate_router, prefix="/exchange-rates", tags=["Exchange Rates"])
app.include_router(uqc_router, prefix="/uqc", tags=["UQC"])
app.include_router(dangerous_goods_router, prefix="/dangerous-goods", tags=["Dangerous Goods"])
app.include_router(working_calendar_router, prefix="/working-calendars", tags=["Working Calendars"])
app.include_router(dedup_router, prefix="/dedup", tags=["Dedup"])
app.include_router(quality_score_router, prefix="/quality-scores", tags=["Data Quality"])
from app.sanctions.api import router as sanctions_router
app.include_router(sanctions_router)
app.include_router(routing_router, prefix="/routing", tags=["Routing & Transportation Planning (E10)"])


@app.get("/")
async def root():
    return {
        "application": "Enterprise EXIM Backend",
        "status": "Running",
        "version": "1.0.0"
    }


@app.get("/health")
async def health(db: Session = Depends(get_db)):
    try:
        # Test DB connection
        db.execute(text("SELECT 1"))
        db_status = "Connected"
    except Exception as e:
        db_status = f"Disconnected: {str(e)}"

    return {
        "status": "Healthy",
        "database": db_status
    }
