// Your profile: things PYX remembers about how you like it, kept in Documents/PYX/profiles/<name>/ on this
// computer (never in a disc or the project, so it isn't shared or committed). One profile, "default", for now.
#pragma once
#include <filesystem>
#include <string>
#include <vector>

namespace profile {
std::filesystem::path dir();                                    // empty if there's no home folder
std::vector<std::string> discOrder();                           // disc folder names, in the order you put them
void saveDiscOrder(const std::vector<std::string>& folders);
}  // namespace profile
