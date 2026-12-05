// Tiny software mixer: plays pre-rendered mono float buffers (44.1 kHz) on top of each other.
#pragma once
#include <memory>
#include <vector>

namespace audio {
constexpr int SAMPLE_RATE = 44100;
using Buffer = std::shared_ptr<const std::vector<float>>;

void init();
void shutdown();
void setMuted(bool m);  // used by --shot test runs

// Returns an id for stop()/position(). `music` instances are replaced by the next music() call.
int play(Buffer buf, bool loop, bool music = false, float vol = 1.0f, double startSeconds = 0);
void stop(int id);
void stopMusic();
void stopAll();
void setPaused(bool p);  // hold every sound where it is (the quit prompt), then carry on
bool isPlaying(int id);
double position(int id);  // seconds into the buffer, -1 if not playing
}  // namespace audio
