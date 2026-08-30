from typing import List, Dict, Any

# Curated benchmark sanctions watchlist dataset for testing and baseline seeding
BENCHMARK_SANCTIONS_LISTS: List[Dict[str, Any]] = [
    {
        "list_code": "OFAC_SDN",
        "list_name": "US OFAC Specially Designated Nationals and Blocked Persons",
        "issuing_authority": "US Department of the Treasury (OFAC)",
        "jurisdiction": "US",
        "version": "2026.08.13-v1",
        "source_url": "https://sanctionssearch.ofac.treas.gov",
    },
    {
        "list_code": "BIS_ENTITY",
        "list_name": "US BIS Entity List (Export Administration Regulations)",
        "issuing_authority": "US Department of Commerce (BIS)",
        "jurisdiction": "US",
        "version": "2026.08.10-v1",
        "source_url": "https://www.bis.doc.gov/index.php/policy-guidance/lists-of-parties-of-concern/entity-list",
    },
    {
        "list_code": "EU_CONSOLIDATED",
        "list_name": "European Union Consolidated Financial Sanctions List",
        "issuing_authority": "European External Action Service (EEAS)",
        "jurisdiction": "EU",
        "version": "2026.08.08-v1",
        "source_url": "https://eeas.europa.eu/topics/sanctions-policy",
    },
    {
        "list_code": "UN_SANCTIONS",
        "list_name": "United Nations Security Council Consolidated List",
        "issuing_authority": "UN Security Council",
        "jurisdiction": "UN",
        "version": "2026.08.01-v1",
        "source_url": "https://www.un.org/securitycouncil/content/un-sc-consolidated-list",
    },
    {
        "list_code": "UK_HMT",
        "list_name": "UK OFSI Consolidated List of Financial Sanctions Targets",
        "issuing_authority": "HM Treasury / OFSI",
        "jurisdiction": "UK",
        "version": "2026.08.05-v1",
        "source_url": "https://www.gov.uk/government/publications/financial-sanctions-consolidated-list-of-targets",
    },
    {
        "list_code": "MHA_DGFT",
        "list_name": "India MHA & DGFT Denied Entities and Banned Organizations",
        "issuing_authority": "Ministry of Home Affairs & DGFT India",
        "jurisdiction": "IN",
        "version": "2026.07.20-v1",
        "source_url": "https://dgft.gov.in/CP/?opt=denied-entities",
    }
]

BENCHMARK_SANCTIONS_ENTRIES: List[Dict[str, Any]] = [
    {
        "list_code": "OFAC_SDN",
        "entity_type": "ENTITY",
        "primary_name": "ROSNEFT OIL COMPANY",
        "original_script_name": "ПАО НК РОСНЕФТЬ",
        "transliterated_name": "PAO NK ROSNEFT",
        "nationality": "Russian",
        "country_code": "RU",
        "programs": ["RUSSIA-EO14024", "UKRAINE-EO13662"],
        "identifiers": {"tax_id": "RU7706107510", "registration": "1027700043502", "duns": "233827615"},
        "addresses": [{"country": "RU", "city": "Moscow", "street": "26/1 Sofiyskaya Embankment"}],
        "remarks": "Major state-controlled Russian energy enterprise subject to direct and sectoral blocking sanctions.",
        "aliases": [
            {"alias_name": "PAO NK ROSNEFT", "alias_type": "A.K.A."},
            {"alias_name": "ROSNEFT PJSC", "alias_type": "A.K.A."},
            {"alias_name": "RN-HOLDING", "alias_type": "A.K.A."}
        ]
    },
    {
        "list_code": "OFAC_SDN",
        "entity_type": "ENTITY",
        "primary_name": "BANK SADERAT IRAN",
        "original_script_name": "بانک صادرات ایران",
        "transliterated_name": "BANK SADERAT IRAN",
        "nationality": "Iranian",
        "country_code": "IR",
        "programs": ["IRAN-EO13846", "TERRORISM-SDGT"],
        "identifiers": {"swift": "BSIRIRTH", "registration": "3854"},
        "addresses": [{"country": "IR", "city": "Tehran", "street": "Bank Saderat Tower, Somayyeh St"}],
        "remarks": "Designated for facilitating transactions for illicit procurement networks.",
        "aliases": [
            {"alias_name": "SADERAT BANK", "alias_type": "A.K.A."},
            {"alias_name": "BSI TEHRAN", "alias_type": "A.K.A."}
        ]
    },
    {
        "list_code": "BIS_ENTITY",
        "entity_type": "ENTITY",
        "primary_name": "HUAWEI TECHNOLOGIES CO LTD",
        "original_script_name": "华为技术有限公司",
        "transliterated_name": "HUAWEI JISHU YOUXIAN GONGSI",
        "nationality": "Chinese",
        "country_code": "CN",
        "programs": ["BIS-ENTITY-LIST", "EAR-RESTRICTED"],
        "identifiers": {"registration": "914403001922038216", "duns": "528574163"},
        "addresses": [{"country": "CN", "city": "Shenzhen", "street": "Bantian, Longgang District"}],
        "remarks": "Added to the Entity List under Section 744.11 of the EAR.",
        "aliases": [
            {"alias_name": "HUAWEI TECH", "alias_type": "A.K.A."},
            {"alias_name": "HISILICON TECHNOLOGIES", "alias_type": "A.K.A."},
            {"alias_name": "HUAWEI CLOUD", "alias_type": "A.K.A."}
        ]
    },
    {
        "list_code": "OFAC_SDN",
        "entity_type": "VESSEL",
        "primary_name": "OCEAN STAR TITAN",
        "original_script_name": None,
        "transliterated_name": "OCEAN STAR TITAN",
        "nationality": "Panamanian",
        "country_code": "PA",
        "programs": ["RUSSIA-EO14024", "MARITIME-BLOCKADE"],
        "identifiers": {"imo": "9234567", "mmsi": "352001234", "call_sign": "3FEA5"},
        "addresses": [],
        "remarks": "Crude oil tanker facilitating shadow fleet STS transfers.",
        "aliases": [
            {"alias_name": "TITAN 1", "alias_type": "F.K.A."},
            {"alias_name": "NORTHERN TITAN", "alias_type": "A.K.A."}
        ]
    },
    {
        "list_code": "MHA_DGFT",
        "entity_type": "ENTITY",
        "primary_name": "AL AKBAR TRADING ENTERPRISES",
        "original_script_name": "अल अकबर ट्रेडिंग",
        "transliterated_name": "AL AKBAR TRADING",
        "nationality": "Indian / Regional",
        "country_code": "IN",
        "programs": ["MHA-UAPA", "DGFT-DENIED"],
        "identifiers": {"iec_code": "0501234567", "pan": "AACCA1234F"},
        "addresses": [{"country": "IN", "city": "Mumbai", "street": "Dockyard Road, Mazgaon"}],
        "remarks": "Denied entity blacklisted for customs fraud and illicit trade routing.",
        "aliases": [
            {"alias_name": "AKBAR EXIM GLOBAL", "alias_type": "A.K.A."},
            {"alias_name": "AL-AKBAR COMMODITIES", "alias_type": "A.K.A."}
        ]
    }
]
