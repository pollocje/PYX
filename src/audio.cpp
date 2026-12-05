#include "audio.h"
#include "raylib.h"
#include <algorithm>
#include <atomic>
#include <mutex>

namespace audio {
namespace {
struct Instance {
    int id;
    Buffer buf;
    size_t pos;
    bool loop, music;
    float vol;
};

std::mutex mtx;
std::vector<Instance> instances;
int nextId = 1;
AudioStream stream{};
bool ready = false;
std::atomic<bool> muted{false};
std::atomic<bool> paused{false};
constexpr float MASTER = 0.8f;

// Runs on the audio thread: mix every playing instance into the output.
void mixCallback(void* out, unsigned int frames) {
    float* o = (float*)out;
    std::fill(o, o + frames, 0.0f);
    if (paused) return;  // silence, and nothing moves on
    std::lock_guard<std::mutex> lock(mtx);
    for (Instance& in : instances) {
        const std::vector<float>& b = *in.buf;
        if (b.empty()) continue;
        for (unsigned i = 0; i < frames; i++) {
            if (in.pos >= b.size()) {
                if (!in.loop) break;
                in.pos = 0;
            }
            o[i] += b[in.pos++] * in.vol;
        }
    }
    instances.erase(std::remove_if(instances.begin(), instances.end(),
                                   [](const Instance& in) { return !in.loop && in.pos >= in.buf->size(); }),
                    instances.end());
    float g = muted ? 0.0f : MASTER;
    for (unsigned i = 0; i < frames; i++) o[i] = std::clamp(o[i] * g, -1.0f, 1.0f);
}
}  // namespace

void init() {
    InitAudioDevice();
    if (!IsAudioDeviceReady()) return;
    SetAudioStreamBufferSizeDefault(1024);
    stream = LoadAudioStream(SAMPLE_RATE, 32, 1);  // 32-bit float, mono
    SetAudioStreamCallback(stream, mixCallback);
    PlayAudioStream(stream);
    ready = true;
}

void shutdown() {
    if (!ready) return;
    stopAll();
    UnloadAudioStream(stream);
    CloseAudioDevice();
    ready = false;
}

void setMuted(bool m) { muted = m; }
void setPaused(bool p) { paused = p; }

int play(Buffer buf, bool loop, bool music, float vol, double startSeconds) {
    if (!ready || !buf || buf->empty()) return 0;
    std::lock_guard<std::mutex> lock(mtx);
    if (music)
        instances.erase(std::remove_if(instances.begin(), instances.end(), [](const Instance& in) { return in.music; }),
                        instances.end());
    size_t start = (size_t)(std::max(0.0, startSeconds) * SAMPLE_RATE);
    if (start >= buf->size()) start = loop ? start % buf->size() : buf->size();
    int id = nextId++;
    instances.push_back({id, std::move(buf), start, loop, music, vol});
    return id;
}

void stop(int id) {
    std::lock_guard<std::mutex> lock(mtx);
    instances.erase(std::remove_if(instances.begin(), instances.end(), [id](const Instance& in) { return in.id == id; }),
                    instances.end());
}

void stopMusic() {
    std::lock_guard<std::mutex> lock(mtx);
    instances.erase(std::remove_if(instances.begin(), instances.end(), [](const Instance& in) { return in.music; }),
                    instances.end());
}

void stopAll() {
    std::lock_guard<std::mutex> lock(mtx);
    instances.clear();
}

bool isPlaying(int id) { return position(id) >= 0; }

double position(int id) {
    std::lock_guard<std::mutex> lock(mtx);
    for (const Instance& in : instances)
        if (in.id == id) return (double)in.pos / SAMPLE_RATE;
    return -1;
}
}  // namespace audio
