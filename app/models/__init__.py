from app.models.tenant import Tenant
from app.models.tenant_config import TenantConfiguration
from app.models.tenant_pack import TenantJurisdictionPack
from app.models.organization import Organization
from app.models.shipment import Shipment
from app.models.declaration import Declaration
from app.models.declaration_item import DeclarationItem
from app.models.user import User
from app.models.role import Role, UserRole
from app.models.audit_log import AuditLog
from app.models.user_session import UserSession

from app.models.ProductMaster import ProductMaster
# from app.models.CategoryMaster import CategoryMaster
from app.models.CustomerMaster import CustomerMaster
from app.models.CountryMaster import CountryMaster
from app.models.SupplierMaster import SupplierMaster
from app.models.TradeDocumentMaster import TradeDocumentMaster
# from app.models.itemmaster import ItemMaster
# from app.models.ItemHsCodeHistory import ItemHsCodeHistory
# from app.models.ItemAttributeEnrichment import ItemAttributeEnrichment
# from app.models.ItemErpMapping import ItemErpMapping
# from app.models.BulkEnrichmentRun import BulkEnrichmentRun
# from app.models.BulkEnrichmentRunItem import BulkEnrichmentRunItem
# from app.models.NodeMaster import NodeMaster
# from app.models.NodeDedupCandidate import NodeDedupCandidate
# from app.models.ContentVersion import ContentVersion
# from app.models.ContentItem import ContentItem
# from app.models.ContentRefreshRun import ContentRefreshRun
# from app.models.ContentChangeLog import ContentChangeLog
# from app.models.ContentVersionUsage import ContentVersionUsage
# from app.models.ContentSet import ContentSet
# from app.models.Contract import Contract
# from app.models.ContractRateLine import ContractRateLine
# from app.models.ContractSurcharge import ContractSurcharge
# from app.models.ContractAmendmentLog import ContractAmendmentLog
# from app.models.ContractBulkUpload import ContractBulkUpload
# from app.models.ReferenceDataSource import ReferenceDataSource
# from app.models.ReferenceDataSyncRun import ReferenceDataSyncRun
# from app.models.ReferenceDataSourceHealth import ReferenceDataSourceHealth
# from app.models.ExchangeRate import ExchangeRate
# from app.models.UqcUnitMapping import UqcUnitMapping
# from app.models.UqcMaster import UqcMaster
# from app.models.DangerousGoodsMaster import DangerousGoodsMaster
from app.models.ContainerTypeMaster import ContainerTypeMaster
# from app.models.WorkingCalendarMaster import WorkingCalendarMaster
# from app.models.WorkingCalendarHoliday import WorkingCalendarHoliday
# from app.models.MergeRecord import MergeRecord
# from app.models.DataQualityScore import DataQualityScore
# from app.models.CorrectionLabel import CorrectionLabel
# from app.models.QualityTrendSnapshot import QualityTrendSnapshot
# from app.models.DedupCandidate import DedupCandidate

from app.models.document import (
    Document,
    DocumentPage,
    DocumentExtraction,
    DocumentValidation,
    DocumentProcessingJob,
    DocumentVersion,
)

from app.models.sanction import (
    SanctionsList,
    SanctionsEntry,
    SanctionsAlias,
    TenantScreeningConfig,
    ScreeningRecord,
    ScreeningCase,
    ScreeningDisposition,
    SuppressionRule,
    EntityOwnership,
    CountryEmbargoRule,
    EndUseQuestionnaire,
)


# ==== CONSOLIDATED 21-TABLE MODELS ====
from app.models.party_master import PartyMaster
from app.models.party_ownership_link import PartyOwnershipLink
from app.models.category_master import CategoryMaster
from app.models.item_master import ItemMaster
from app.models.item_hs_code_history import ItemHsCodeHistory
from app.models.bulk_enrichment_run import BulkEnrichmentRun
from app.models.node_master import NodeMaster
from app.models.content_set import ContentSet
from app.models.content_version import ContentVersion
from app.models.content_item import ContentItem
from app.models.content_version_usage import ContentVersionUsage
from app.models.contract import Contract
from app.models.contract_rate_line import ContractRateLine
from app.models.reference_data_source import ReferenceDataSource
from app.models.exchange_rate import ExchangeRate
from app.models.uqc_master import UqcMaster
from app.models.dangerous_goods_master import DangerousGoodsMaster
from app.models.working_calendar_master import WorkingCalendarMaster
from app.models.dedup_candidate import DedupCandidate
from app.models.data_quality_score import DataQualityScore

# ==== E10 ROUTING & TRANSPORTATION PLANNING (Module M10) ====
from app.models.transport_leg import TransportNetworkLeg
from app.models.routing_plan import RoutingPlan
from app.models.route_option import RouteOption
from app.models.vrp_plan import VrpPlan
from app.models.vrp_trip import VrpTrip
from app.models.reroute_proposal import RerouteProposal
from app.models.slot_inventory import SlotInventory
from app.models.slot_booking import SlotBooking
