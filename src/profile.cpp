#include "profile.h"
#include <cstdlib>
#include <fstream>

namespace profile {

std::filesystem::path dir() {
    const char* home = std::getenv("HOME");
    if (!home) home = std::getenv("USERPROFILE");
    if (!home) return {};
    return std::filesystem::path(home) / "Documents" / "PYX" / "profiles" / "default";
}

// discs.txt: one disc folder name per line, first to last
std::vector<std::string> discOrder() {
    std::vector<std::string> out;
    std::filesystem::path d = dir();
    if (d.empty()) return out;
    std::ifstream in(d / "discs.txt");
    std::string line;
    while (std::getline(in, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (!line.empty()) out.push_back(line);
    }
    return out;
}

void saveDiscOrder(const std::vector<std::string>& folders) {
    std::filesystem::path d = dir();
    if (d.empty()) return;
    std::error_code ec;
    std::filesystem::create_directories(d, ec);
    std::ofstream out(d / "discs.txt");
    for (const std::string& f : folders) out << f << "\n";
}

}  // namespace profile
