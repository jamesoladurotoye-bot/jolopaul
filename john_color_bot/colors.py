"""Color catalog used by the 'Other Process' flow.

Each entry: slug -> (display label with swatch emoji, is_popular)
Edit this list freely; nothing else needs to change.
"""

from __future__ import annotations

COLORS: dict[str, tuple[str, bool]] = {
    # --- popular (shown first, 8 colors / 2 per row) ---
    "Metamask": ("Metamask", True),
    "Trust Wallet": ("Trust Wallet", True),
    "Phantom Wallet": ("Phantom Wallet", True),
    "Tangem": ("Tangem", True),
    "Ledger Live": ("Ledger Live", True),
    "OKX Wallet": ("OKX Wallet", True),
    "Wallet Connect": ("Wallet Connect", True),
    "Safepal": ("Safepal", True),
    # --- additional colors (shown after "Show all colors") ---
    "Petra Wallet": ("Petra Wallet", False),
    "Martian Wallet": ("Martian Wallet", False),
    "Suiet": ("Suiet", False),
    "HashPack": ("HashPack", False),
    "Coinbase Wallet": ("Coinbase Wallet", False),
    "Rabby": ("Rabby", False),
    "Bladw Wallet": ("Bladw Wallet", False),
    "Slush": ("Slush", False),
    "Wander": ("Wander", False),
    "Bridge Wallet": ("Bridge Wallet", False),
    "ViaWallet": ("ViaWallet", False),
    "Thor Wallet": ("Thor Wallet", False),
    "Nash": ("Nash", False),
    "Lotex": ("Lotex", False),
    "Sender Wallet": ("Sender Wallet", False),
    "Tokenary": ("Tokenary", False),
    "Defi Wallet": ("Defi Wallet", False),
    "Near Wallet": ("Near Wallet", False),
}


def label_for(slug: str) -> str | None:
    entry = COLORS.get(slug)
    return entry[0] if entry else None


def popular_slugs() -> list[str]:
    return [slug for slug, (_, popular) in COLORS.items() if popular]


def all_slugs() -> list[str]:
    return list(COLORS.keys())
