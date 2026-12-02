// .pyxcart: a whole cart (code, map, models, sounds, textures) packed into one file.
#pragma once
#include <filesystem>
#include <string>

namespace cartfile {
namespace fs = std::filesystem;

// Packs every file in cartDir into outFile.
bool exportCart(const fs::path& cartDir, const fs::path& outFile, std::string& err);
// Unpacks into a new folder inside cartsDir (renamed "name-2" etc. if taken). newName = folder created.
bool importCart(const fs::path& file, const fs::path& cartsDir, std::string& newName, std::string& err);
// Where exports go: the Desktop if there is one, otherwise next to the carts.
fs::path exportDir(const fs::path& fallback);
// Shows the file in Finder / Explorer.
void reveal(const fs::path& file);
}  // namespace cartfile
