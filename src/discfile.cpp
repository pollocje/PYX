#include "discfile.h"
#include <cctype>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <vector>

// File format:
//   PYXDISC 1 <disc name>\n
//   file <size> <relative/path>\n <size raw bytes>\n      (repeated)
//   end\n
namespace discfile {
namespace {
constexpr size_t MAX_FILES = 4000;
constexpr uintmax_t MAX_TOTAL = 200ull * 1024 * 1024;  // 200 MB

bool safeName(const std::string& s) {
    if (s.empty() || s == "." || s == "..") return false;
    for (char c : s)
        if (!(std::isalnum((unsigned char)c) || c == '_' || c == '-' || c == '.' || c == ' ')) return false;
    return true;
}

// A path inside the archive must stay inside the disc: relative, no "..", plain names only.
bool safeRelPath(const std::string& p) {
    if (p.empty() || p[0] == '/' || p[0] == '\\' || p.find(':') != std::string::npos) return false;
    std::stringstream ss(p);
    std::string part;
    while (std::getline(ss, part, '/'))
        if (!safeName(part)) return false;
    return true;
}

std::string cleanDiscName(const std::string& s) {
    std::string out;
    for (char c : s)
        if (std::isalnum((unsigned char)c) || c == '_' || c == '-') out += c;
    return out.empty() ? "disc" : out;
}
}  // namespace

bool exportDisc(const fs::path& discDir, const fs::path& outFile, std::string& err) {
    std::error_code ec;
    std::vector<fs::path> files;
    for (auto it = fs::recursive_directory_iterator(discDir, ec); !ec && it != fs::recursive_directory_iterator();
         it.increment(ec)) {
        if (!it->is_regular_file(ec)) continue;
        fs::path rel = fs::relative(it->path(), discDir, ec);
        std::string r = rel.generic_string();
        if (r.empty() || r[0] == '.' || r.find("/.") != std::string::npos) continue;  // skip hidden (.DS_Store...)
        if (!safeRelPath(r)) continue;
        files.push_back(rel);
    }
    if (ec) { err = "couldn't read the disc folder"; return false; }

    std::ofstream out(outFile, std::ios::binary);
    if (!out) { err = "couldn't write " + outFile.string(); return false; }
    std::string name = cleanDiscName(discDir.filename().string());
    out << "PYXDISC 1 " << name << "\n";
    for (const fs::path& rel : files) {
        std::ifstream in(discDir / rel, std::ios::binary);
        std::string data((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
        out << "file " << data.size() << " " << rel.generic_string() << "\n";
        out.write(data.data(), (std::streamsize)data.size());
        out << "\n";
    }
    out << "end\n";
    if (!out) { err = "couldn't finish writing the file"; return false; }
    return true;
}

bool importDisc(const fs::path& file, const fs::path& discsDir, std::string& newName, std::string& err) {
    std::ifstream in(file, std::ios::binary);
    if (!in) { err = "couldn't open the file"; return false; }
    std::string line;
    std::getline(in, line);
    // "PYXCART" is what these were called before they were discs
    if (line.rfind("PYXDISC 1", 0) != 0 && line.rfind("PYXCART 1", 0) != 0) { err = "that isn't a .pyxdisc file"; return false; }
    std::string base = cleanDiscName(line.size() > 10 ? line.substr(10) : "");

    // read everything first, so a broken file never leaves a half-made disc behind
    std::vector<std::pair<std::string, std::string>> entries;
    uintmax_t total = 0;
    bool sawEnd = false;
    while (std::getline(in, line)) {
        if (line == "end") { sawEnd = true; break; }
        if (line.rfind("file ", 0) != 0) { err = "the file is damaged"; return false; }
        std::istringstream ss(line.substr(5));
        uintmax_t size = 0;
        ss >> size;
        std::string path;
        std::getline(ss, path);
        if (!path.empty() && path[0] == ' ') path.erase(0, 1);
        if (!safeRelPath(path)) { err = "the file contains an unsafe path"; return false; }
        total += size;
        if (total > MAX_TOTAL || entries.size() >= MAX_FILES) { err = "the disc is too big"; return false; }
        std::string data(size, '\0');
        in.read(data.data(), (std::streamsize)size);
        if ((uintmax_t)in.gcount() != size) { err = "the file is cut off"; return false; }
        in.get();  // newline after the data
        entries.emplace_back(path, std::move(data));
    }
    if (!sawEnd) { err = "the file is cut off"; return false; }

    bool hasMain = false;
    for (auto& e : entries) hasMain |= e.first == "main.py";
    if (!hasMain) { err = "no main.py in that disc"; return false; }

    std::error_code ec;
    std::string name = base;
    for (int i = 2; fs::exists(discsDir / name, ec); i++) name = base + "-" + std::to_string(i);
    fs::path dest = discsDir / name;
    for (auto& [path, data] : entries) {
        fs::path target = dest / fs::path(path);
        fs::create_directories(target.parent_path(), ec);
        std::ofstream out(target, std::ios::binary);
        if (!out) { err = "couldn't write " + path; return false; }
        out.write(data.data(), (std::streamsize)data.size());
    }
    newName = name;
    return true;
}

fs::path exportDir(const fs::path& fallback) {
    const char* home = std::getenv("HOME");
    if (!home) home = std::getenv("USERPROFILE");
    std::error_code ec;
    if (home && fs::is_directory(fs::path(home) / "Desktop", ec)) return fs::path(home) / "Desktop";
    return fallback;
}

void reveal(const fs::path& file) {
    std::string p = file.string();
    for (char c : p)
        if (c == '"') return;  // never pass odd paths to the shell
#if defined(_WIN32)
    std::string cmd = "explorer /select,\"" + p + "\"";
#elif defined(__APPLE__)
    std::string cmd = "open -R \"" + p + "\"";
#else
    std::string cmd = "xdg-open \"" + file.parent_path().string() + "\"";
#endif
    std::system(cmd.c_str());
}
}  // namespace discfile
