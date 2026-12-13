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
    std::string archetype;      // "fps", "3p", "side", "tabletop", or ""
    std::string verb;           // WarioWare verb flash text
    std::string tagline;        // Back-of-box blurb for Hub 2.0
    std::string created;        // YYYY-MM-DD creation date
};

// Reads metadata for a disc located at "../<folder>".
DiscMeta readDiscMeta(const std::string& folder);

// Paints a 128x128 CD label texture (using textures/disc.png if present, else procedural).
Texture2D makeDiscLabel(const std::string& folder);

// Paints 128x180 DVD front & back box covers for Hub 2.0 (Blockbuster shelves).
Texture2D makeCoverFront(const DiscMeta& m, Texture2D discLabel);
Texture2D makeCoverBack(const DiscMeta& m, int bestScore = 0);
