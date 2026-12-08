// Unit shapes for models (all centered, fitting in a 1x1x1 box). Most are low-poly and
// flat-shaded; "tube" and "orb" are rounder and smooth-shaded, for people and other soft things.
#pragma once
#include "raylib.h"

enum Shape { SH_BOX, SH_WEDGE, SH_CYL, SH_CONE, SH_PYR, SH_BALL, SH_TUBE, SH_ORB, SH_COUNT };

inline const char* SHAPE_NAMES[SH_COUNT] = {"box", "wedge", "cyl", "cone", "pyr", "ball", "tube", "orb"};

Mesh buildShape(Shape s);
int shapeFromName(const char* name);  // -1 if unknown
