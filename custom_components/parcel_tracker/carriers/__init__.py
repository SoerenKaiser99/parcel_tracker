"""Carrier adapters (no Home Assistant imports)."""

from __future__ import annotations

import aiohttp

from .base import Carrier
from .dhl import DhlCarrier
from .dpd import DpdCarrier
from .gls import GlsCarrier
from .hermes import HermesCarrier
from .hes import HesCarrier
from .post_at import PostAtCarrier


def build_carriers(
    session: aiohttp.ClientSession, dhl_api_key: str | None, country: str | None = None
) -> dict[str, Carrier]:
    """Instantiate all carriers available in this release.

    ``country`` (``de``, ``at``, ``ch``) only picks the path of the GLS lookup.
    """
    return {
        "dhl": DhlCarrier(session, dhl_api_key),
        "dpd": DpdCarrier(country),
        "hermes": HermesCarrier(session),
        "hes": HesCarrier(session),
        "gls": GlsCarrier(session, country),
        "post_at": PostAtCarrier(session),
    }
