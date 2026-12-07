#include "splash.h"
#include "audio.h"
#include "renderer.h"
#include "splash_image.h"
#include "ui.h"
#include <algorithm>
#include <cmath>
#include <string>

namespace {
constexpr float LENGTH = 3.4f, FADE = 0.8f;
constexpr int SCALE = 2;
const int BAYER[16] = {0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5};

// The opening riff, as an 8-bit tune: a 25% pulse lead with NES-style stepped volume over a stepped
// triangle bass. A bright line in D major, always climbing: five even notes with a
// hammer-on, a beat's pause, then five more from higher up, landing on a D that rings under the fade.
audio::Buffer riff() {
    static audio::Buffer cached;
    if (cached) return cached;
    const int sr = audio::SAMPLE_RATE, n = (int)(LENGTH * sr);
    std::vector<float> out(n, 0.0f);
    struct Note { int midi; float at, len; bool slide; };  // slide: hammered on from the note before
    // the same even run twice: five notes, one every 0.12 s, the last one held
    const Note lead[] = {
        {57, 0.15f, 0.10f, false}, {59, 0.27f, 0.10f, true}, {62, 0.39f, 0.10f, false}, {64, 0.51f, 0.10f, false}, {66, 0.63f, 0.30f, true},
        // pause
        {62, 1.25f, 0.10f, false}, {64, 1.37f, 0.10f, true}, {66, 1.49f, 0.10f, false}, {69, 1.61f, 0.10f, false}, {74, 1.73f, 1.56f, true},
    };
    const Note bass[] = {{38, 0.15f, 0.79f, false}, {43, 1.25f, 0.48f, false}, {38, 1.73f, 1.56f, false}};
    auto hz = [](float m) { return 440.0f * std::pow(2.0f, (m - 69) / 12.0f); };
    auto step16 = [](float v) { return std::floor(std::clamp(v, 0.0f, 1.0f) * 15) / 15; };  // 4-bit volume
    for (size_t j = 0; j < sizeof lead / sizeof *lead; j++) {
        const Note& no = lead[j];
        float from = no.slide && j ? hz(lead[j - 1].midi) : hz(no.midi), to = hz(no.midi), ph = 0;
        int i0 = (int)(no.at * sr), i1 = std::min(n, (int)((no.at + no.len) * sr));
        for (int i = i0; i < i1; i++) {
            float t = (float)(i - i0) / sr;
            float f = from + (to - from) * std::min(1.0f, t / 0.018f);
            if (t > 0.3f) f *= 1 + 0.007f * std::sin(2 * PI * 6 * t);  // held notes wobble
            ph += f / sr;
            float env = step16(std::max(0.5f, 1 - t * 3) * std::min(1.0f, (no.len - t) / 0.015f));
            out[i] += ((ph - std::floor(ph)) < 0.25f ? 1.0f : -1.0f) * env * 0.45f;
        }
    }
    for (const Note& no : bass) {
        float f = hz(no.midi), ph = 0;
        int i0 = (int)(no.at * sr), i1 = std::min(n, (int)((no.at + no.len) * sr));
        for (int i = i0; i < i1; i++) {
            float t = (float)(i - i0) / sr;
            ph += f / sr;
            float x = ph - std::floor(ph);
            float tri = std::floor((x < 0.5f ? 4 * x - 1 : 3 - 4 * x) * 8) / 8;  // stepped, like the real chip
            out[i] += tri * std::min(1.0f, (no.len - t) / 0.02f) * 0.5f;
        }
    }
    // a quiet echo, the way chip tunes faked a room
    int k = (int)(0.16f * sr);
    for (int i = n - 1; i >= k; i--) out[i] += out[i - k] * 0.22f;
    for (int i = 0; i < n; i++) out[i] *= std::clamp((LENGTH - 0.05f - (float)i / sr) / FADE, 0.0f, 1.0f);
    float peak = 0.001f;
    for (float v : out) peak = std::max(peak, std::fabs(v));
    for (float& v : out) v *= 0.0625f / peak;
    cached = std::make_shared<const std::vector<float>>(std::move(out));
    return cached;
}
}  // namespace

void exportSplashRiff(const std::string& wavPath) {
    audio::Buffer buf = riff();
    std::vector<short> pcm(buf->size());
    for (size_t i = 0; i < buf->size(); i++) pcm[i] = (short)(std::clamp((*buf)[i], -1.0f, 1.0f) * 32767);
    Wave w{(unsigned)pcm.size(), audio::SAMPLE_RATE, 16, 1, pcm.data()};
    ExportWave(w, wavPath.c_str());
}

void StudioSplash::start(Renderer* r) {
    R = r;
    time = 0;
    voice = audio::play(riff(), false);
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

    const std::string name = "notilt";
    const int step = 10;
    float k = std::clamp(std::min((time - 0.7f) / 0.5f, (LENGTH - 0.2f - time) / FADE), 0.0f, 1.0f);
    unsigned char c = (unsigned char)(225 * k);
    int tx = (SCREEN_W - (int)name.size() * step) / 2 + 1;
    for (size_t i = 0; i < name.size(); i++) R->text(std::string(1, name[i]), tx + (int)i * step, 206, Color{c, c, c, 255});
    R->flush();
    if (skip) audio::stop(voice);
    return skip || time >= LENGTH;
}
