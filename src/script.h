// Python (pocketpy) scripting: binds the `pyx` API and runs disc callbacks.
#pragma once
#include <cstdint>
#include <string>

class Renderer;

namespace script {
void init(Renderer* r);
// (Re)loads main.py from the current directory. Returns false on error.
bool load(const std::string& path);
bool update();
bool draw();
const std::string& error();
// Gives the cursor back if the game locked it (the game stopped, or the editor is showing).
void releaseMouse();
// The quit prompt: stops game time and sound and frees the cursor; pause(false) puts it all back.
void pause(bool on);
void shutdown();
// The game is being left (stopped, restarted, switched away from, or PYX is closing): calls its
// _quit() if it has one, once, so it can save.
void quit();

// High Score Challenge mode state shared with the running disc script.
void setChallenge(bool active, uint32_t seed);
bool challengeActive();
bool challengeSubmitted();
int challengeScore();
const std::string& challengeDetail();
}  // namespace script
