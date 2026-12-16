"""The deployment's region: one copy of the services runs per legal area (plan section 4).

Each regional copy sets REGION in its environment. It chooses the wording that depends on the country (emergency
numbers) and is never sent by the app: a user's region is fixed at sign-up by the backend, which only calls the
services of that region. Saudi Arabia stays the default so existing deployments behave as before.
"""

from __future__ import annotations

from typing import Literal

Region = Literal["SA", "AE", "US"]
REGIONS: tuple[Region, ...] = ("SA", "AE", "US")
DEFAULT_REGION: Region = "SA"
