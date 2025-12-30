#!/usr/bin/env python
"""
Add COLR/CPAL color tables to DejaVuSansMono TTF fonts.

This script creates color font variants by adding OpenType COLR (Color) and
CPAL (Color Palette) tables to compiled TrueType font files.

Usage:
    python add_color_tables.py <input.ttf> <output.ttf> <variant>

Variants:
    black      - All characters in black
    bordeaux   - All characters in bordeaux (wine red)
    multicolor - Four colors: lowercase=bordeaux, uppercase=marine,
                 digits=sapin, special=pourpre

Color values calculated by color_calculator.py with equal perceived luminance.
"""

import sys
import unicodedata
from fontTools.ttLib import TTFont
from fontTools.colorLib.builder import buildCOLR, buildCPAL


# Color palette definitions (calculated with equal luminance ~70, except orange ~150)
COLORS = {
    'bordeaux': (143, 36, 54),      # L~70
    'marine': (36, 73, 145),        # L~70
    'sapin': (24, 98, 49),          # L~70
    'pourpre': (108, 36, 145),      # L~70
    'orange_vif': (253, 127, 0),    # L~150 (VERY BRIGHT warning for non-Latin)
}

# Color palettes with RGBA values normalized to 0-1 range
PALETTES = {
    'black': [(0.0, 0.0, 0.0, 1.0)],
    'bordeaux': [(143/255, 36/255, 54/255, 1.0)],
    'multicolor': [
        (143/255, 36/255, 54/255, 1.0),   # Index 0: bordeaux (lowercase Latin)
        (36/255, 73/255, 145/255, 1.0),   # Index 1: marine (uppercase Latin)
        (24/255, 98/255, 49/255, 1.0),    # Index 2: sapin (digits)
        (108/255, 36/255, 145/255, 1.0),  # Index 3: pourpre (special chars)
        (253/255, 127/255, 0/255, 1.0)    # Index 4: orange TRES vif (non-Latin)
    ]
}

# Variant display names
VARIANT_NAMES = {
    'black': 'Black',
    'bordeaux': 'Bordeaux',
    'multicolor': 'Multicolor'
}


def is_latin_letter(codepoint):
    """
    Check if a codepoint is a Latin letter (not Cyrillic, Greek, etc.)

    Latin Unicode blocks:
    - Basic Latin: U+0041-U+005A, U+0061-U+007A
    - Latin-1 Supplement: U+00C0-U+00FF
    - Latin Extended-A: U+0100-U+017F
    - Latin Extended-B: U+0180-U+024F
    - Latin Extended Additional: U+1E00-U+1EFF
    - Latin Extended-C: U+2C60-U+2C7F
    - Latin Extended-D: U+A720-U+A7FF
    - Latin Extended-E: U+AB30-U+AB6F
    """
    return (
        (0x0041 <= codepoint <= 0x005A) or  # A-Z
        (0x0061 <= codepoint <= 0x007A) or  # a-z
        (0x00C0 <= codepoint <= 0x00FF) or  # Latin-1 Supplement
        (0x0100 <= codepoint <= 0x017F) or  # Latin Extended-A
        (0x0180 <= codepoint <= 0x024F) or  # Latin Extended-B
        (0x1E00 <= codepoint <= 0x1EFF) or  # Latin Extended Additional
        (0x2C60 <= codepoint <= 0x2C7F) or  # Latin Extended-C
        (0xA720 <= codepoint <= 0xA7FF) or  # Latin Extended-D
        (0xAB30 <= codepoint <= 0xAB6F)     # Latin Extended-E
    )


def classify_codepoint(codepoint):
    """
    Classify a Unicode codepoint into character type.

    Args:
        codepoint: Unicode code point (integer)

    Returns:
        String: 'lowercase', 'uppercase', 'digit', 'non_latin_letter', or 'special'
    """
    try:
        char = chr(codepoint)
        category = unicodedata.category(char)

        if category == 'Ll':  # Letter, lowercase
            if is_latin_letter(codepoint):
                return 'lowercase'
            else:
                return 'non_latin_letter'  # Cyrillic, Greek, etc.
        elif category == 'Lu':  # Letter, uppercase
            if is_latin_letter(codepoint):
                return 'uppercase'
            else:
                return 'non_latin_letter'  # Cyrillic, Greek, etc.
        elif category == 'Nd':  # Number, decimal digit
            return 'digit'
        else:  # Everything else (punctuation, symbols, etc.)
            return 'special'

    except (ValueError, OverflowError):
        # Invalid codepoint
        return 'special'


def build_color_layers(font, variant):
    """
    Build the COLR color layers dictionary for all glyphs.

    Args:
        font: TTFont object
        variant: Variant name ('black', 'bordeaux', or 'multicolor')

    Returns:
        COLR table object
    """
    cmap = font.getBestCmap()
    if not cmap:
        raise ValueError("Font has no character map (cmap table)")

    color_layers = {}

    for codepoint, glyph_name in cmap.items():
        # Determine palette index based on variant
        if variant in ['black', 'bordeaux']:
            # Single color for all characters
            palette_idx = 0
        else:  # multicolor
            char_type = classify_codepoint(codepoint)
            palette_idx = {
                'lowercase': 0,           # Latin lowercase -> bordeaux
                'uppercase': 1,           # Latin uppercase -> marine
                'digit': 2,               # Digits -> sapin
                'special': 3,             # Special chars -> pourpre
                'non_latin_letter': 4     # Non-Latin letters -> orange vif
            }[char_type]

        # Each glyph has one solid-color layer
        # Format: glyph_name -> [(layer_glyph, palette_index), ...]
        color_layers[glyph_name] = [(glyph_name, palette_idx)]

    return buildCOLR(color_layers)


def update_font_names(font, variant):
    """
    Update font name table entries to reflect the color variant.

    Args:
        font: TTFont object
        variant: Variant name
    """
    name_table = font['name']
    variant_display = VARIANT_NAMES[variant]

    # Update name table entries
    # nameID 1 = Font Family name
    # nameID 2 = Font Subfamily name (e.g., Regular, Bold)
    # nameID 4 = Full font name
    # nameID 6 = PostScript name

    for record in name_table.names:
        if record.nameID == 1:  # Family name
            # Convert bytes to string if necessary
            if isinstance(record.string, bytes):
                try:
                    old_name = record.string.decode('utf-16-be' if record.isUnicode() else 'latin-1')
                except:
                    old_name = "DejaVu Sans Mono"
            else:
                old_name = record.string

            new_name = f"DejaVu Sans Mono {variant_display}"
            record.string = new_name.encode('utf-16-be') if record.isUnicode() else new_name.encode('latin-1')

        elif record.nameID == 4:  # Full name
            new_name = f"DejaVu Sans Mono {variant_display}"
            record.string = new_name.encode('utf-16-be') if record.isUnicode() else new_name.encode('latin-1')

        elif record.nameID == 6:  # PostScript name
            new_name = f"DejaVuSansMono-{variant_display}"
            # PostScript names must be ASCII, no spaces
            record.string = new_name.encode('latin-1')


def add_color_tables(input_path, output_path, variant):
    """
    Main function: Load TTF, add COLR/CPAL tables, save output.

    Args:
        input_path: Path to input TTF file
        output_path: Path to output TTF file
        variant: Variant name ('black', 'bordeaux', or 'multicolor')
    """
    if variant not in PALETTES:
        raise ValueError(f"Unknown variant '{variant}'. Valid: {list(PALETTES.keys())}")

    print(f"Loading font: {input_path}")
    font = TTFont(input_path)

    print(f"Building COLR table for variant '{variant}'...")
    font['COLR'] = build_color_layers(font, variant)

    print(f"Building CPAL table...")
    font['CPAL'] = buildCPAL([PALETTES[variant]])

    print(f"Updating font names...")
    update_font_names(font, variant)

    print(f"Saving color font: {output_path}")
    font.save(output_path)

    print(f"[OK] Created: {output_path}")

    # Print statistics
    cmap = font.getBestCmap()
    if variant == 'multicolor':
        stats = {'lowercase': 0, 'uppercase': 0, 'digit': 0, 'special': 0, 'non_latin_letter': 0}
        for codepoint in cmap.keys():
            char_type = classify_codepoint(codepoint)
            stats[char_type] += 1

        print()
        print("Character classification statistics:")
        print(f"  Latin lowercase:   {stats['lowercase']} glyphs (bordeaux)")
        print(f"  Latin uppercase:   {stats['uppercase']} glyphs (marine)")
        print(f"  Digits:            {stats['digit']} glyphs (sapin)")
        print(f"  Special chars:     {stats['special']} glyphs (pourpre)")
        print(f"  NON-LATIN letters: {stats['non_latin_letter']} glyphs (ORANGE VIF - WARNING!)")
        print(f"  Total:             {sum(stats.values())} glyphs")


if __name__ == '__main__':
    if len(sys.argv) != 4:
        print("Usage: add_color_tables.py <input.ttf> <output.ttf> <variant>")
        print()
        print("Variants:")
        print("  black      - All characters in black")
        print("  bordeaux   - All characters in bordeaux (wine red)")
        print("  multicolor - Four colors by character type")
        print()
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2]
    variant = sys.argv[3]

    try:
        add_color_tables(input_file, output_file, variant)
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)
