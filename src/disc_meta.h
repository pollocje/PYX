// Shared disc metadata (disc.txt + main.py title) and CD label texture loader.
#pragma once
#include "raylib.h"
#include <string>

struct DiscMeta {
    std::string folder;
    std::string title;
    std::string creator;
    bool highscore = false;
    bool simple = false;
    std::string challengeType;  // "quick", "endurance", "simple", or ""
    std::string created;        // YYYY-MM-DD creation date
};

// Reads metadata for a disc located at "../<folder>".
DiscMeta readDiscMeta(const std::string& folder);

// Paints a 128x128 CD label texture (using textures/disc.png if present, else procedural).
Texture2D makeDiscLabel(const std::string& folder);
