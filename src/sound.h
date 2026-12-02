// PYX sounds: a note pattern played by one simple synth voice. Stored as sounds/<name>.txt.
#pragma once
#include <string>
#include <vector>

enum WaveType { W_SQUARE, W_PULSE, W_TRI, W_SAW, W_SINE, W_NOISE, W_COUNT };
inline const char* WAVE_NAMES[W_COUNT] = {"square", "pulse", "tri", "saw", "sine", "noise"};

struct Note {
    int step = 0;    // which step it starts on
    int pitch = 60;  // MIDI note number (60 = middle C)
    int len = 1;     // length in steps
};

struct SoundDef {
    int wave = W_SQUARE;
    float vol = 0.7f;
    float attack = 0.01f, decay = 0.1f, sustain = 0.6f, release = 0.1f;  // seconds / level
    float vibrato = 0;  // 0..1
    float cutoff = 1;   // 0..1 brightness (1 = no filter)
    int steps = 16;
    float bpm = 120;  // 4 steps per beat
    std::vector<Note> notes;

    float stepSeconds() const { return 60.0f / bpm / 4.0f; }
    bool load(const std::string& path);
    bool save(const std::string& path) const;
    // Whole pattern as samples. loop = wrap note tails around to the start for seamless looping.
    std::vector<float> render(bool loop) const;
    std::vector<float> renderSingle(int pitch, float seconds) const;  // preview one note
};

std::string soundPath(const std::string& name);  // "sounds/<name>.txt"
std::string noteName(int pitch);                 // "C4", "F#2"...
