// Shared launcher utilities: disc discovery, Ctrl+Q quit prompt, and script error display.
#pragma once
#include "raylib.h"
#include <filesystem>
#include <string>
#include <vector>

class Renderer;

namespace launcher {

inline constexpr const char* MAIN_PY = "main.py";

std::string firstDisc(const std::filesystem::path& dir);
std::string findDefaultDisc();
std::string findNamedDisc(const std::string& name);
std::vector<std::string> findDiscs();

// Frozen-frame "Would you like to quit this game?" overlay for Ctrl+Q.
struct QuitPrompt {
    bool active = false;
    bool yesSelected = false;
    RenderTexture2D frozen{};

    void open(Renderer& renderer);
    void reset();
    void unload();
    // Returns 0 = still open, 1 = YES (quit), 2 = NO (resume).
    int frame(Renderer& renderer, bool justOpened);
};

// Simple readable error screen for standalone player launchers without a code editor.
void drawErrorScreen(Renderer& renderer, const std::string& err, const char* hint);

}  // namespace launcher
