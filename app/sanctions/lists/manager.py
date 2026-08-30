import hashlib
import json
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.sanction import SanctionsList, SanctionsEntry, SanctionsAlias
from app.sanctions.lists.benchmark_data import BENCHMARK_SANCTIONS_LISTS, BENCHMARK_SANCTIONS_ENTRIES


class SanctionsListManager:
    """
    Manages ingestion, checksumming, version tracking, and delta identification for global watchlists.
    """

    @classmethod
    def calculate_payload_checksum(cls, entries: List[Dict[str, Any]]) -> str:
        serialized = json.dumps(entries, sort_keys=True, default=str)
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    @classmethod
    def seed_benchmark_lists(cls, db: Session) -> Dict[str, Any]:
        """
        Seeds initial benchmark lists and entries into the database if not present.
        """
        lists_created = 0
        entries_created = 0

        # 1. Create Watchlists
        for list_meta in BENCHMARK_SANCTIONS_LISTS:
            existing = db.query(SanctionsList).filter(SanctionsList.list_code == list_meta["list_code"]).first()
            if not existing:
                s_list = SanctionsList(
                    list_id=uuid.uuid4(),
                    list_code=list_meta["list_code"],
                    list_name=list_meta["list_name"],
                    issuing_authority=list_meta["issuing_authority"],
                    jurisdiction=list_meta["jurisdiction"],
                    version=list_meta["version"],
                    source_url=list_meta.get("source_url"),
                    total_entries=0,
                    checksum="INITIAL_BENCHMARK_SEED",
                    is_active=True,
                )
                db.add(s_list)
                lists_created += 1
        db.commit()

        # 2. Ingest Benchmark Entries
        for entry_data in BENCHMARK_SANCTIONS_ENTRIES:
            w_list = db.query(SanctionsList).filter(SanctionsList.list_code == entry_data["list_code"]).first()
            if not w_list:
                continue

            existing_entry = (
                db.query(SanctionsEntry)
                .filter(
                    SanctionsEntry.list_id == w_list.list_id,
                    SanctionsEntry.primary_name == entry_data["primary_name"],
                )
                .first()
            )

            if not existing_entry:
                new_entry = SanctionsEntry(
                    entry_id=uuid.uuid4(),
                    list_id=w_list.list_id,
                    entity_type=entry_data.get("entity_type", "ENTITY"),
                    primary_name=entry_data["primary_name"],
                    original_script_name=entry_data.get("original_script_name"),
                    transliterated_name=entry_data.get("transliterated_name"),
                    nationality=entry_data.get("nationality"),
                    country_code=entry_data.get("country_code"),
                    programs=entry_data.get("programs", []),
                    identifiers=entry_data.get("identifiers", {}),
                    addresses=entry_data.get("addresses", []),
                    remarks=entry_data.get("remarks"),
                    is_active=True,
                )
                db.add(new_entry)
                db.flush()

                # Add aliases
                for alias in entry_data.get("aliases", []):
                    new_alias = SanctionsAlias(
                        alias_id=uuid.uuid4(),
                        entry_id=new_entry.entry_id,
                        alias_name=alias["alias_name"],
                        alias_type=alias.get("alias_type", "A.K.A."),
                    )
                    db.add(new_alias)

                entries_created += 1

        # Update totals
        for s_list in db.query(SanctionsList).all():
            count = db.query(func.count(SanctionsEntry.entry_id)).filter(SanctionsEntry.list_id == s_list.list_id).scalar()
            s_list.total_entries = count or 0

        db.commit()

        return {
            "status": "SUCCESS",
            "lists_seeded": lists_created,
            "entries_seeded": entries_created,
            "total_active_lists": db.query(SanctionsList).filter(SanctionsList.is_active == True).count(),
        }

    @classmethod
    def ingest_list_update(
        cls,
        db: Session,
        list_code: str,
        list_name: str,
        issuing_authority: str,
        jurisdiction: str,
        version: str,
        entries: List[Dict[str, Any]],
        source_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Ingests a new version of a watchlist and identifies newly added delta entries.
        """
        checksum = cls.calculate_payload_checksum(entries)

        s_list = db.query(SanctionsList).filter(SanctionsList.list_code == list_code).first()
        is_new_list = False
        if not s_list:
            is_new_list = True
            s_list = SanctionsList(
                list_id=uuid.uuid4(),
                list_code=list_code,
                list_name=list_name,
                issuing_authority=issuing_authority,
                jurisdiction=jurisdiction,
                version=version,
                source_url=source_url,
                total_entries=0,
                checksum=checksum,
                is_active=True,
            )
            db.add(s_list)
            db.flush()
        else:
            s_list.version = version
            s_list.checksum = checksum
            s_list.source_url = source_url or s_list.source_url
            s_list.updated_at = datetime.now(timezone.utc)

        new_entries_count = 0
        updated_entries_count = 0
        delta_entry_ids = []

        for entry_data in entries:
            name = entry_data["primary_name"].strip().upper()
            existing_entry = (
                db.query(SanctionsEntry)
                .filter(
                    SanctionsEntry.list_id == s_list.list_id,
                    SanctionsEntry.primary_name == name,
                )
                .first()
            )

            if not existing_entry:
                new_entry = SanctionsEntry(
                    entry_id=uuid.uuid4(),
                    list_id=s_list.list_id,
                    entity_type=entry_data.get("entity_type", "ENTITY"),
                    primary_name=name,
                    original_script_name=entry_data.get("original_script_name"),
                    transliterated_name=entry_data.get("transliterated_name"),
                    nationality=entry_data.get("nationality"),
                    country_code=entry_data.get("country_code"),
                    programs=entry_data.get("programs", []),
                    identifiers=entry_data.get("identifiers", {}),
                    addresses=entry_data.get("addresses", []),
                    remarks=entry_data.get("remarks"),
                    is_active=True,
                )
                db.add(new_entry)
                db.flush()

                for alias in entry_data.get("aliases", []):
                    new_alias = SanctionsAlias(
                        alias_id=uuid.uuid4(),
                        entry_id=new_entry.entry_id,
                        alias_name=alias["alias_name"].strip().upper(),
                        alias_type=alias.get("alias_type", "A.K.A."),
                    )
                    db.add(new_alias)

                new_entries_count += 1
                delta_entry_ids.append(str(new_entry.entry_id))
            else:
                existing_entry.programs = entry_data.get("programs", existing_entry.programs)
                existing_entry.identifiers = entry_data.get("identifiers", existing_entry.identifiers)
                existing_entry.addresses = entry_data.get("addresses", existing_entry.addresses)
                existing_entry.updated_at = datetime.now(timezone.utc)
                updated_entries_count += 1
                delta_entry_ids.append(str(existing_entry.entry_id))

        count = db.query(func.count(SanctionsEntry.entry_id)).filter(SanctionsEntry.list_id == s_list.list_id).scalar()
        s_list.total_entries = count or 0

        db.commit()

        return {
            "list_code": list_code,
            "version": version,
            "checksum": checksum,
            "total_entries": s_list.total_entries,
            "new_entries_inserted": new_entries_count,
            "entries_updated": updated_entries_count,
            "delta_entry_ids_count": len(delta_entry_ids),
        }
