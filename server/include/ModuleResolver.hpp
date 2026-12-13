#pragma once
#include <filesystem>
#include <optional>
#include <string>
#include <unordered_map>
#include <vector>

namespace xtx {
namespace fs = std::filesystem;
// First spelling is canonical for auto-imports. Both map to the same definition.
inline constexpr const char* nativePrefixes[] = {"@luauxtx/", "@xtx/"};
struct Resolution { std::optional<fs::path> path; std::string native; std::string error; };
bool validPackageName(const std::string& name);
bool safeMapPath(const std::string& path);
std::optional<fs::path> resolveFile(const fs::path& path);
Resolution resolve(const fs::path& importer, const std::string& specifier, const std::vector<std::string>& natives);
std::unordered_map<std::string,fs::path> installedPackages(const fs::path& importer);
std::string canonicalPath(const fs::path& path);
void clearImportMapCache();
std::vector<fs::path> installedRoots(const fs::path& importer);
bool isInstalledPath(const fs::path& path,const std::vector<fs::path>& roots);
}
