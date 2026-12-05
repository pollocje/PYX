// The studio splash shown once when PYX itself opens (before the editor).
#pragma once
#include "raylib.h"
#include <string>

class Renderer;

// Renders the splash riff to a .wav, for tuning it on its own.
void exportSplashRiff(const std::string& wavPath);

class StudioSplash {
public:
    void start(Renderer* r);
    bool frame();  // true when finished; any key or click skips
    void debugTime(float t) { time = t; }

private:
    Renderer* R = nullptr;
    float time = 0;
    int voice = -1;
};
