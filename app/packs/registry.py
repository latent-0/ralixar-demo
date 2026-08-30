from typing import Dict, Optional
from loguru import logger
from app.packs.schemas import CountryPackManifest

class PackRegistry:
    """
    Central registry that holds all active Country Packs in memory.
    The core platform queries this registry instead of using hardcoded 'if country == X' logic.
    """
    def __init__(self):
        # Maps jurisdiction_code (e.g. 'IN') to the loaded Pack Manifest
        self._active_packs: Dict[str, CountryPackManifest] = {}

    def register_pack(self, pack: CountryPackManifest):
        """Validates and registers a country pack."""
        self._active_packs[pack.jurisdiction_code] = pack
        logger.info(f"Successfully loaded Country Pack: {pack.jurisdiction_code} v{pack.version}")

    def get_pack(self, jurisdiction_code: str) -> CountryPackManifest:
        """
        Retrieves the pack for a jurisdiction.
        Fails loudly if the jurisdiction is not loaded, preventing accidental defaults.
        """
        pack = self._active_packs.get(jurisdiction_code)
        if not pack:
            raise ValueError(f"CRITICAL ERROR: No active country pack found for jurisdiction '{jurisdiction_code}'. Cannot process request.")
        return pack

    def list_active_packs(self) -> Dict[str, str]:
        """Returns a list of loaded jurisdictions and their versions."""
        return {code: pack.version for code, pack in self._active_packs.items()}

# Global singleton registry
pack_registry = PackRegistry()
