#include "splash.h"
#include "renderer.h"
#include "splash_image.h"
#include "ui.h"
#include <algorithm>
#include <string>

namespace {
constexpr float LENGTH = 3.4f, FADE = 0.8f;
constexpr int SCALE = 2;
const int BAYER[16] = {0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5};
}  // namespace

void StudioSplash::start(Renderer* r) {
    R = r;
    time = 0;
}

bool StudioSplash::frame() {
    bool skip = IsMouseButtonPressed(MOUSE_BUTTON_LEFT) || GetKeyPressed() != 0;
    if (IsGamepadAvailable(0))
        skip = skip || IsGamepadButtonPressed(0, GAMEPAD_BUTTON_RIGHT_FACE_DOWN) || IsGamepadButtonPressed(0, GAMEPAD_BUTTON_MIDDLE_RIGHT);
    while (GetKeyPressed()) {}
    while (GetCharPressed()) {}
    time += std::min(GetFrameTime(), 0.05f);  // a slow first frame doesn't eat the splash

    R->clearColor = BLACK;
    // pixels switch on one by one in a dither pattern, and off again the same way
    float show = std::min(time - 0.2f, LENGTH - 0.2f - time) / FADE;
    int x0 = (SCREEN_W - SPLASH_W * SCALE) / 2, y0 = 14;
    for (int y = 0; y < SPLASH_H; y++)
        for (int x = 0; x < SPLASH_W; x++)
            if (show > (BAYER[(y % 4) * 4 + x % 4] + 0.5f) / 16)
                R->rect(x0 + x * SCALE, y0 + y * SCALE, SCALE, SCALE, ui::hex(SPLASH_PALETTE[SPLASH_ROWS[y][x] - 'a']));

    const std::string name = "notilt studios";
    const int step = 10;
    float k = std::clamp(std::min((time - 0.7f) / 0.5f, (LENGTH - 0.2f - time) / FADE), 0.0f, 1.0f);
    unsigned char c = (unsigned char)(225 * k);
    int tx = (SCREEN_W - (int)name.size() * step) / 2 + 1;
    for (size_t i = 0; i < name.size(); i++) R->text(std::string(1, name[i]), tx + (int)i * step, 206, Color{c, c, c, 255});
    R->flush();
    return skip || time >= LENGTH;
}
