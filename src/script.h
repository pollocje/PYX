// Python (pocketpy) scripting: binds the `pyx` API and runs disc callbacks.
#pragma once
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
}  // namespace script
