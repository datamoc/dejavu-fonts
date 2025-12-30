#!/usr/bin/env python
"""
Calculate RGB values for colors with equal perceived luminance.

Uses the ITU-R BT.601 luma formula:
    L = 0.299 * R + 0.587 * G + 0.114 * B

This script calculates RGB values for bordeaux, marine (navy), sapin (forest green),
and pourpre (purple) colors that all have the same perceived luminance.
"""

import colorsys
import math


def rgb_to_luminance(r, g, b):
    """
    Calculate perceived luminance using ITU-R BT.601 formula.

    Args:
        r, g, b: RGB values (0-255)

    Returns:
        Luminance value (0-255)
    """
    return 0.299 * r + 0.587 * g + 0.114 * b


def hsl_to_rgb(h, s, l):
    """
    Convert HSL to RGB.

    Args:
        h: Hue (0-360 degrees)
        s: Saturation (0-1)
        l: Lightness (0-1)

    Returns:
        Tuple (r, g, b) with values 0-255
    """
    # Normalize hue to 0-1 range for colorsys
    h_normalized = h / 360.0

    # Convert HSL to RGB (returns 0-1 range)
    r, g, b = colorsys.hls_to_rgb(h_normalized, l, s)

    # Scale to 0-255
    return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))


def find_rgb_for_luminance(hue, target_luminance, saturation=0.6):
    """
    Find RGB values for a given hue that match the target luminance.

    Uses binary search on the lightness parameter in HSL color space.

    Args:
        hue: Target hue (0-360 degrees)
        target_luminance: Target perceived luminance (0-255)
        saturation: Saturation level (0-1), default 0.6 for vibrant colors

    Returns:
        Tuple (r, g, b, actual_luminance)
    """
    # Binary search for the right lightness value
    lightness_min = 0.0
    lightness_max = 1.0
    tolerance = 0.1  # Luminance tolerance

    best_rgb = None
    best_luminance = None
    best_diff = float('inf')

    # Iterate to find the best lightness value
    for _ in range(100):  # Max 100 iterations
        lightness = (lightness_min + lightness_max) / 2.0

        r, g, b = hsl_to_rgb(hue, saturation, lightness)
        actual_luminance = rgb_to_luminance(r, g, b)

        diff = abs(actual_luminance - target_luminance)

        if diff < best_diff:
            best_diff = diff
            best_rgb = (r, g, b)
            best_luminance = actual_luminance

        if diff < tolerance:
            break

        if actual_luminance < target_luminance:
            lightness_min = lightness
        else:
            lightness_max = lightness

    return (*best_rgb, best_luminance)


def calculate_color_palette(target_luminance=70):
    """
    Calculate the complete color palette with equal luminance.

    Args:
        target_luminance: Target luminance for all colors (default 70)

    Returns:
        Dictionary with color names and RGB tuples
    """
    colors = {
        'bordeaux': 350,   # Wine red
        'marine': 220,     # Navy blue
        'sapin': 140,      # Forest green
        'pourpre': 280     # Purple
    }

    palette = {}

    print(f"Target Luminance: {target_luminance}")
    print(f"Formula: L = 0.299*R + 0.587*G + 0.114*B")
    print()

    for color_name, hue in colors.items():
        r, g, b, actual_lum = find_rgb_for_luminance(hue, target_luminance)
        palette[color_name] = (r, g, b)

        print(f"{color_name.capitalize():10} (H={hue:3}): RGB({r:3}, {g:3}, {b:3}) -> L = {actual_lum:6.2f}")

    return palette


def export_python_constants(palette):
    """
    Export palette as Python constants for use in add_color_tables.py

    Args:
        palette: Dictionary of color name → RGB tuple
    """
    print()
    print("=" * 60)
    print("Python constants for add_color_tables.py:")
    print("=" * 60)
    print()
    print("COLORS = {")
    for color_name, (r, g, b) in palette.items():
        print(f"    '{color_name}': ({r}, {g}, {b}),")
    print("}")
    print()
    print("PALETTES = {")
    print("    'black': [(0, 0, 0, 255)],")
    print(f"    'bordeaux': [({palette['bordeaux'][0]}, {palette['bordeaux'][1]}, {palette['bordeaux'][2]}, 255)],")
    print("    'multicolor': [")
    print(f"        ({palette['bordeaux'][0]}, {palette['bordeaux'][1]}, {palette['bordeaux'][2]}, 255),  # lowercase")
    print(f"        ({palette['marine'][0]}, {palette['marine'][1]}, {palette['marine'][2]}, 255),    # uppercase")
    print(f"        ({palette['sapin'][0]}, {palette['sapin'][1]}, {palette['sapin'][2]}, 255),     # digits")
    print(f"        ({palette['pourpre'][0]}, {palette['pourpre'][1]}, {palette['pourpre'][2]}, 255)   # special")
    print("    ]")
    print("}")


if __name__ == '__main__':
    print("DejaVu Color Font Calculator")
    print("Calculating RGB values with equal perceived luminance")
    print()

    # Calculate palette with target luminance of 70
    palette = calculate_color_palette(target_luminance=70)

    # Export as Python constants
    export_python_constants(palette)

    # Verify luminance equality
    print()
    print("=" * 60)
    print("Verification:")
    print("=" * 60)
    luminances = []
    for color_name, (r, g, b) in palette.items():
        lum = rgb_to_luminance(r, g, b)
        luminances.append(lum)
        print(f"{color_name.capitalize():10}: L = {lum:6.2f}")

    avg_lum = sum(luminances) / len(luminances)
    max_diff = max(abs(lum - avg_lum) for lum in luminances)

    print()
    print(f"Average luminance: {avg_lum:.2f}")
    print(f"Maximum deviation: {max_diff:.2f}")
    print()

    if max_diff < 1.0:
        print("[OK] All colors have equal luminance (within tolerance)")
    else:
        print("[WARNING] Luminance variance exceeds tolerance")
