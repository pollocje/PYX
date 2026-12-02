// .pyxdisc: a whole disc (code, map, models, sounds, textures) packed into one file.
#pragma once
#include <filesystem>
#include <string>

namespace discfile {
namespace fs = std::filesystem;

// Packs every file in discDir into outFile.
bool exportDisc(const fs::path& discDir, const fs::path& outFile, std::string& err);
// Unpacks into a new folder inside discsDir (renamed "name-2" etc. if taken). newName = folder created.
bool importDisc(const fs::path& file, const fs::path& discsDir, std::string& newName, std::string& err);
// Where exports go: the Desktop if there is one, otherwise next to the discs.
fs::path exportDir(const fs::path& fallback);
// Shows the file in Finder / Explorer.
void reveal(const fs::path& file);
}  // namespace discfile
