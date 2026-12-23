"""Small, deterministic affine helpers for the SWF renderer.

SWF MATRIX coefficients are signed FIXED16 values and translations are in
TWIPS (20 twips per stage pixel). SWF defines:
    x' = x*ScaleX + y*RotateSkew1 + tx
    y' = x*RotateSkew0 + y*ScaleY + ty
The affine tuple convention here is (a, b, c, d, tx, ty), with:
    x' = a*x + c*y + tx
    y' = b*x + d*y + ty
This module does not parse tags, rasterize shapes, or execute AVM1.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import TypeAlias

Affine: TypeAlias = tuple[float, float, float, float, float, float]
FIXED16 = 65536
TWIPS_PER_PIXEL = 20
IDENTITY: Affine = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def matrix_to_affine_px(matrix: Mapping[str, int]) -> Affine:
    """Convert a decoded SWF MATRIX record to a pixel-space affine tuple."""
    required = (
        "scale_x_fixed", "scale_y_fixed", "rotate_skew_0_fixed",
        "rotate_skew_1_fixed", "translate_x_twips", "translate_y_twips",
    )
    if any(key not in matrix for key in required):
        raise ValueError("SWF MATRIX is missing a required decoded field")
    values = [matrix[key] for key in required]
    if any(isinstance(value, bool) or not isinstance(value, int) for value in values):
        raise ValueError("SWF MATRIX fields must be integers")
    sx, sy, r0, r1, tx, ty = values
    # SWF spec: RotateSkew0 is matrix b (y' from x);
    # RotateSkew1 is matrix c (x' from y).
    return (
        sx / FIXED16,
        r0 / FIXED16,
        r1 / FIXED16,
        sy / FIXED16,
        tx / TWIPS_PER_PIXEL,
        ty / TWIPS_PER_PIXEL,
    )


def compose_affine(parent: Affine, child: Affine) -> Affine:
    """Return parent ∘ child using x'=a*x+c*y+tx, y'=b*x+d*y+ty."""
    if len(parent) != 6 or len(child) != 6:
        raise ValueError("affine transforms must contain exactly six values")
    pa, pb, pc, pd, ptx, pty = parent
    ca, cb, cc, cd, ctx, cty = child
    return (
        pa * ca + pc * cb,
        pb * ca + pd * cb,
        pa * cc + pc * cd,
        pb * cc + pd * cd,
        pa * ctx + pc * cty + ptx,
        pb * ctx + pd * cty + pty,
    )
