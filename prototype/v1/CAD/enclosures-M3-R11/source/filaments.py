"""Filament names and representative opaque sRGB values for the R11 prints."""
PALETTE = {'Black': '#202124', 'White': '#FAFAFA', 'Blue': '#1565D8', 'Red': '#D62932'}
DECK = {'Tag-300': 'Red', 'Anchor-800': 'Blue', 'Anchor-2200': 'Blue'}

def filaments(variant):
    parts = {'Base': 'Black', 'Deck': DECK[variant], 'Keeper': DECK[variant], 'Lid': 'White'}
    return {part: {'name': name, 'hex': PALETTE[name]} for part, name in parts.items()}
