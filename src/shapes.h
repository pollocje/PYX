// Low-poly, flat-shaded unit shapes for models (all centered, fitting in a 1x1x1 box).
#pragma once
#include "raylib.h"

enum Shape { SH_BOX, SH_WEDGE, SH_CYL, SH_CONE, SH_PYR, SH_BALL, SH_COUNT };

inline const char* SHAPE_NAMES[SH_COUNT] = {"box", "wedge", "cyl", "cone", "pyr", "ball"};

Mesh buildShape(Shape s);
int shapeFromName(const char* name);  // -1 if unknown
