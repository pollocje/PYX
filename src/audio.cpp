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
    int layer = -1;      // music layer (0 = the plain music() track), -1 for sound effects
    float target = 1.0f; // layers glide toward this volume, so music_vol() never clicks
};

std::mutex mtx;
std::vector<Instance> instances;
int nextId = 1;
size_t musicClock = 0;  // samples since the current music started: every layer loops in step with it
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
    const float glide = 1.0f / (0.12f * SAMPLE_RATE);  // a volume change takes about 0.12 s
    for (Instance& in : instances) {
        const std::vector<float>& b = *in.buf;
        if (b.empty()) continue;
        for (unsigned i = 0; i < frames; i++) {
            if (in.pos >= b.size()) {
                if (!in.loop) break;
                in.pos = 0;
            }
            if (in.layer >= 0 && in.vol != in.target)
                in.vol = in.vol < in.target ? std::min(in.target, in.vol + glide) : std::max(in.target, in.vol - glide);
            o[i] += b[in.pos++] * in.vol;
        }
    }
    musicClock += frames;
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

Buffer loadWav(const std::string& path) {
    Wave w = LoadWave(path.c_str());
    if (!w.data || w.frameCount == 0) return nullptr;
    WaveFormat(&w, SAMPLE_RATE, 32, 1);
    float* samples = LoadWaveSamples(w);
    if (!samples) {
        UnloadWave(w);
        return nullptr;
    }
    auto buf = std::make_shared<std::vector<float>>(samples, samples + w.frameCount);
    UnloadWaveSamples(samples);
    UnloadWave(w);
    return buf;
}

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

int playLayer(Buffer buf, int layer, float vol) {
    if (!ready || !buf || buf->empty()) return 0;
    std::lock_guard<std::mutex> lock(mtx);
    instances.erase(std::remove_if(instances.begin(), instances.end(),
                                   [layer](const Instance& in) { return in.music && in.layer == layer; }),
                    instances.end());
    bool others = std::any_of(instances.begin(), instances.end(), [](const Instance& in) { return in.music; });
    if (!others) musicClock = 0;  // the first layer starts the song from the top
    int id = nextId++;
    Instance in{id, std::move(buf), 0, true, true, vol, layer, vol};
    in.pos = musicClock % in.buf->size();  // join the others on the beat
    instances.push_back(std::move(in));
    return id;
}

void stopLayer(int layer) {
    std::lock_guard<std::mutex> lock(mtx);
    instances.erase(std::remove_if(instances.begin(), instances.end(),
                                   [layer](const Instance& in) { return in.music && in.layer == layer; }),
                    instances.end());
}

void layerVolume(int layer, float vol) {
    std::lock_guard<std::mutex> lock(mtx);
    for (Instance& in : instances)
        if (in.music && in.layer == layer) in.target = vol;
}

double musicTime() {
    std::lock_guard<std::mutex> lock(mtx);
    return (double)musicClock / SAMPLE_RATE;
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
