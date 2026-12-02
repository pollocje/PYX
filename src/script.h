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
void shutdown();
}  // namespace script
