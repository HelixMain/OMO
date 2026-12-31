#!/usr/bin/env python3
"""
Generate deterministic SVG identicons for NostLink directory entries.

Usage:
    python3 4-generate-identicons.py

Outputs SVG files to the same directory as this script.
"""

import hashlib
import os

SIGNAL_INK = "#0B2E35"
SIGNAL_CORAL = "#FF5A3C"
SIGNAL_TEAL = "#0E6B7A"
SIGNAL_AMBER = "#FFC24B"
SIGNAL_PAPER = "#F7F3EA"

ENTRIES = [
    ("NostLink", "NOSTLINK-001", SIGNAL_INK, SIGNAL_CORAL),
    ("Conga Boutique Hotel", "CONGA-001", SIGNAL_INK, SIGNAL_TEAL),
    ("Sarinbuana Eco Lodge", "SARINBUANA-001", SIGNAL_INK, SIGNAL_AMBER),
    ("Villa Castriota", "VILLA-CASTRIOTA-001", SIGNAL_INK, SIGNAL_CORAL),
]

def hash_pattern(text, bits=25):
    """Generate a 25-bit pattern from text hash."""
    h = hashlib.sha256(text.encode()).hexdigest()
    # Convert first 25 hex chars to bits
    val = int(h[:25], 16)
    pattern = []
    for i in range(25):
        pattern.append((val >> i) & 1)
    return pattern

def generate_svg(name, card_id, bg_color, accent_color, size=64):
    """Generate a 5x5 mirrored identicon SVG."""
    pattern = hash_pattern(card_id)
    grid = []
    for row in range(5):
        row_bits = []
        for col in range(5):
            # Mirror: left half determines right half
            mirror_col = col if col < 3 else 4 - col
            bit = pattern[row * 5 + mirror_col]
            row_bits.append(bit)
        grid.append(row_bits)

    cell_size = size // 5
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">\n'
    svg += f'  <rect width="{size}" height="{size}" fill="{SIGNAL_PAPER}"/>\n'

    for row in range(5):
        for col in range(5):
            if grid[row][col] == 1:
                x = col * cell_size
                y = row * cell_size
                # Use accent for center cell (2,2), ink for others
                color = accent_color if (row == 2 and col == 2) else bg_color
                svg += f'  <rect x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" fill="{color}"/>\n'

    svg += '</svg>'
    return svg

def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    for name, card_id, bg, accent in ENTRIES:
        svg = generate_svg(name, card_id, bg, accent)
        filename = f"identicon-{card_id.lower()}.svg"
        filepath = os.path.join(out_dir, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"Generated: {filepath}")

if __name__ == "__main__":
    main()