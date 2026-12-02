#include "sound.h"
#include "audio.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <sstream>

std::string soundPath(const std::string& name) { return "sounds/" + name + ".txt"; }

std::string noteName(int pitch) {
    static const char* N[12] = {"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"};
    return std::string(N[((pitch % 12) + 12) % 12]) + std::to_string(pitch / 12 - 1);
}

// ---------- synth ----------
namespace {
constexpr float PI2 = 6.28318530718f;

// Envelope level while the key is held (t seconds after the note starts).
float heldLevel(const SoundDef& s, float t) {
    if (t < s.attack) return s.attack > 0 ? t / s.attack : 1;
    t -= s.attack;
    if (t < s.decay) return 1 - (1 - s.sustain) * (s.decay > 0 ? t / s.decay : 1);
    return s.sustain;
}

// Renders one note (gate = how long the key is held) into `out` starting at sample `start`.
// With loop, samples past `wrap` fold back to the beginning.
void renderNote(const SoundDef& s, int pitch, float gate, size_t start, std::vector<float>& out, bool loop, size_t wrap,
                unsigned seed) {
    const float SR = (float)audio::SAMPLE_RATE;
    float freq = 440.0f * std::pow(2.0f, (pitch - 69) / 12.0f);
    float rel = std::max(s.release, 0.005f);
    size_t n = (size_t)((gate + rel) * SR);
    float gateLevel = heldLevel(s, gate);
    float fc = 80.0f * std::pow(2.0f, s.cutoff * 8.3f);
    float alpha = s.cutoff >= 0.999f ? 1.0f : 1.0f - std::exp(-PI2 * fc / SR);
    float phase = 0, lp = 0, noise = 0;
    unsigned rng = seed * 2654435761u + 12345u;
    for (size_t i = 0; i < n; i++) {
        float t = i / SR;
        float env = t < gate ? heldLevel(s, t) : gateLevel * (1 - (t - gate) / rel);
        // click-free start
        if (i < 64) env *= i / 64.0f;
        float f = freq * (1 + s.vibrato * 0.03f * std::sin(PI2 * 5.5f * t));
        float prev = phase;
        phase += f / SR;
        phase -= std::floor(phase);
        float x;
        switch (s.wave) {
            case W_PULSE: x = phase < 0.25f ? 1.f : -1.f; break;
            case W_TRI: x = 4 * std::fabs(phase - 0.5f) - 1; break;
            case W_SAW: x = 2 * phase - 1; break;
            case W_SINE: x = std::sin(PI2 * phase); break;
            case W_NOISE:
                if (phase < prev || i == 0) {  // new random level each cycle: higher notes = hissier
                    rng = rng * 1664525u + 1013904223u;
                    noise = ((rng >> 8) & 0xffff) / 32767.5f - 1;
                }
                x = noise;
                break;
            default: x = phase < 0.5f ? 1.f : -1.f; break;
        }
        lp += alpha * (x - lp);
        size_t idx = start + i;
        if (loop) idx %= wrap;
        else if (idx >= out.size()) break;
        out[idx] += lp * env * s.vol * 0.3f;
    }
}
}  // namespace

std::vector<float> SoundDef::render(bool loop) const {
    size_t body = std::max<size_t>(1, (size_t)(steps * stepSeconds() * audio::SAMPLE_RATE));
    size_t total = loop ? body : body + (size_t)((release + 0.05f) * audio::SAMPLE_RATE);
    std::vector<float> out(total, 0.0f);
    unsigned seed = 1;
    for (const Note& n : notes) {
        if (n.step < 0 || n.step >= steps) continue;
        size_t start = (size_t)(n.step * stepSeconds() * audio::SAMPLE_RATE);
        renderNote(*this, n.pitch, n.len * stepSeconds(), start, out, loop, body, seed++);
    }
    return out;
}

std::vector<float> SoundDef::renderSingle(int pitch, float seconds) const {
    std::vector<float> out((size_t)((seconds + release + 0.05f) * audio::SAMPLE_RATE), 0.0f);
    renderNote(*this, pitch, seconds, 0, out, false, out.size(), 7);
    return out;
}

// ---------- file format (plain text) ----------
//   pyxsound 1
//   synth <wave> <vol> <attack> <decay> <sustain> <release> <vibrato> <cutoff>
//   pattern <steps> <bpm>
//   note <step> <pitch> <len>
bool SoundDef::load(const std::string& path) {
    *this = SoundDef{};
    std::ifstream f(path, std::ios::binary);
    if (!f) return false;
    std::string line;
    while (std::getline(f, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        std::istringstream ss(line);
        std::string kind;
        ss >> kind;
        if (kind == "synth") {
            std::string w;
            ss >> w >> vol >> attack >> decay >> sustain >> release >> vibrato >> cutoff;
            for (int i = 0; i < W_COUNT; i++)
                if (w == WAVE_NAMES[i]) wave = i;
        } else if (kind == "pattern") {
            ss >> steps >> bpm;
        } else if (kind == "note") {
            Note n;
            ss >> n.step >> n.pitch >> n.len;
            notes.push_back(n);
        }
    }
    steps = std::clamp(steps, 1, 64);
    bpm = std::clamp(bpm, 20.0f, 600.0f);
    return true;
}

bool SoundDef::save(const std::string& path) const {
    std::filesystem::create_directories(std::filesystem::path(path).parent_path());
    std::ofstream f(path, std::ios::binary);
    if (!f) return false;
    char buf[200];
    f << "pyxsound 1\n";
    std::snprintf(buf, sizeof buf, "synth %s %g %g %g %g %g %g %g\n", WAVE_NAMES[wave], vol, attack, decay, sustain,
                  release, vibrato, cutoff);
    f << buf;
    std::snprintf(buf, sizeof buf, "pattern %d %g\n", steps, bpm);
    f << buf;
    for (const Note& n : notes) {
        std::snprintf(buf, sizeof buf, "note %d %d %d\n", n.step, n.pitch, n.len);
        f << buf;
    }
    return true;
}
