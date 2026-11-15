// Single-file launcher: a zip payload is appended to this exe.
// Layout at end of file: [zip][config utf8 "cacheId|exeRelPath"][u32 configLen][u64 zipLen][8-byte magic].
// First run extracts the zip once to %LOCALAPPDATA%\NMR5_RTU_cache\<cacheId>, later runs just start the app.
// Before reuse, every file of the zip must exist there with its zip size, else the folder is extracted again.
// After the app starts, older extractions of the same app and variant (other versions) and cache dirs with the
// old app names are removed unless still in use.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include <algorithm>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>

namespace {

constexpr char kMagic[8] = {'N', 'M', 'R', '5', 'S', 'F', 'X', '1'};

[[noreturn]] void fail(const std::wstring& message) {
    MessageBoxW(nullptr, message.c_str(), L"NMR5 RTU launcher", MB_ICONERROR | MB_OK);
    ExitProcess(1);
}

std::wstring widen(const std::string& s) {
    const int n = MultiByteToWideChar(CP_UTF8, 0, s.data(), static_cast<int>(s.size()), nullptr, 0);
    std::wstring w(static_cast<size_t>(n), L'\0');
    MultiByteToWideChar(CP_UTF8, 0, s.data(), static_cast<int>(s.size()), w.data(), n);
    return w;
}

std::wstring selfPath() {
    std::wstring buf(MAX_PATH, L'\0');
    for (;;) {
        const DWORD n = GetModuleFileNameW(nullptr, buf.data(), static_cast<DWORD>(buf.size()));
        if (n == 0) fail(L"GetModuleFileNameW failed");
        if (n < buf.size()) { buf.resize(n); return buf; }
        buf.resize(buf.size() * 2);
    }
}

bool fileExists(const std::wstring& p) {
    const DWORD a = GetFileAttributesW(p.c_str());
    return a != INVALID_FILE_ATTRIBUTES;
}

void removeTree(const std::wstring& dir) {
    // Full System32 path: a bare "cmd.exe" is searched first in the launcher's own folder (e.g. Downloads).
    wchar_t sysDir[MAX_PATH];
    GetSystemDirectoryW(sysDir, MAX_PATH);
    const std::wstring cmdExe = std::wstring(sysDir) + L"\\cmd.exe";
    std::wstring cmd = L"\"" + cmdExe + L"\" /d /c rmdir /s /q \"" + dir + L"\"";
    STARTUPINFOW si{sizeof(si)};
    PROCESS_INFORMATION pi{};
    if (CreateProcessW(cmdExe.c_str(), cmd.data(), nullptr, nullptr, FALSE, CREATE_NO_WINDOW, nullptr, nullptr, &si, &pi)) {
        WaitForSingleObject(pi.hProcess, INFINITE);
        CloseHandle(pi.hThread);
        CloseHandle(pi.hProcess);
    }
}

DWORD runAndWait(std::wstring cmd) {
    STARTUPINFOW si{sizeof(si)};
    PROCESS_INFORMATION pi{};
    if (!CreateProcessW(nullptr, cmd.data(), nullptr, nullptr, FALSE, CREATE_NO_WINDOW, nullptr, nullptr, &si, &pi)) {
        fail(L"Could not start: " + cmd);
    }
    WaitForSingleObject(pi.hProcess, INFINITE);
    DWORD code = 1;
    GetExitCodeProcess(pi.hProcess, &code);
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return code;
}

void extractPayload(const std::wstring& exe, uint64_t zipStart, uint64_t zipLen, const std::wstring& finalDir) {
    const std::wstring tmpDir = finalDir + L".tmp-" + std::to_wstring(GetCurrentProcessId());
    const std::wstring zipPath = tmpDir + L".zip";
    CreateDirectoryW(tmpDir.c_str(), nullptr);

    {
        std::ifstream in(exe, std::ios::binary);
        std::ofstream out(zipPath, std::ios::binary | std::ios::trunc);
        if (!in || !out) fail(L"Could not write temporary payload: " + zipPath);
        in.seekg(static_cast<std::streamoff>(zipStart));
        std::vector<char> buf(1 << 20);
        uint64_t left = zipLen;
        while (left > 0) {
            const auto chunk = static_cast<std::streamsize>(left < buf.size() ? left : buf.size());
            in.read(buf.data(), chunk);
            if (in.gcount() != chunk) fail(L"Payload is truncated");
            out.write(buf.data(), chunk);
            left -= static_cast<uint64_t>(chunk);
        }
        if (!out) fail(L"Disk write failed while extracting");
    }

    wchar_t sysDir[MAX_PATH];
    GetSystemDirectoryW(sysDir, MAX_PATH);
    const DWORD rc = runAndWait(L"\"" + std::wstring(sysDir) + L"\\tar.exe\" -xf \"" + zipPath + L"\" -C \"" + tmpDir + L"\"");
    DeleteFileW(zipPath.c_str());
    if (rc != 0) {
        removeTree(tmpDir);
        fail(L"Extraction failed (tar.exe exit " + std::to_wstring(rc) + L")");
    }
    // Another instance may have finished first; keep its copy.
    if (!MoveFileExW(tmpDir.c_str(), finalDir.c_str(), 0)) {
        removeTree(tmpDir);
        if (!fileExists(finalDir)) fail(L"Could not finalize cache dir: " + finalDir);
    }
}

uint16_t le16(const char* p) { uint16_t v; std::memcpy(&v, p, 2); return v; }
uint32_t le32(const char* p) { uint32_t v; std::memcpy(&v, p, 4); return v; }

// True when every file listed in the payload zip's central directory exists under appDir with the
// uncompressed size the zip records. Cheap (one stat per file), catches partial or damaged extractions.
bool extractedTreeMatches(const std::wstring& exe, uint64_t zipStart, uint64_t zipLen, const std::wstring& appDir) {
    std::ifstream in(exe, std::ios::binary);
    constexpr uint64_t kEocdMin = 22;
    if (!in || zipLen < kEocdMin) return false;
    const uint64_t tailLen = std::min<uint64_t>(zipLen, kEocdMin + 0xFFFF);
    std::vector<char> tail(static_cast<size_t>(tailLen));
    in.seekg(static_cast<std::streamoff>(zipStart + zipLen - tailLen));
    in.read(tail.data(), static_cast<std::streamsize>(tailLen));
    if (!in) return false;
    size_t eocd = std::string::npos;
    for (size_t i = static_cast<size_t>(tailLen - kEocdMin) + 1; i-- > 0;) {
        if (le32(&tail[i]) == 0x06054b50) { eocd = i; break; }
    }
    if (eocd == std::string::npos) return false;
    const uint16_t entries = le16(&tail[eocd + 10]);
    const uint32_t cdSize = le32(&tail[eocd + 12]);
    const uint32_t cdOffset = le32(&tail[eocd + 16]);
    // Zip64 archives are not produced by our packaging; treat them as "cannot verify".
    if (entries == 0xFFFF || cdOffset == 0xFFFFFFFF || uint64_t{cdOffset} + cdSize > zipLen) return false;
    std::vector<char> cd(cdSize);
    in.seekg(static_cast<std::streamoff>(zipStart + cdOffset));
    in.read(cd.data(), static_cast<std::streamsize>(cdSize));
    if (!in) return false;
    size_t p = 0;
    for (uint32_t n = 0; n < entries; ++n) {
        if (p + 46 > cd.size() || le32(&cd[p]) != 0x02014b50) return false;
        const uint32_t fileSize = le32(&cd[p + 24]);
        const uint16_t nameLen = le16(&cd[p + 28]);
        const size_t next = p + 46 + nameLen + le16(&cd[p + 30]) + le16(&cd[p + 32]);
        if (p + 46 + nameLen > cd.size()) return false;
        std::wstring name = widen(std::string(&cd[p + 46], nameLen));
        p = next;
        std::replace(name.begin(), name.end(), L'/', L'\\');
        if (name.empty() || name.back() == L'\\') continue;  // directory entry
        WIN32_FILE_ATTRIBUTE_DATA fa;
        if (!GetFileAttributesExW((appDir + L"\\" + name).c_str(), GetFileExInfoStandard, &fa)) return false;
        const uint64_t have = (uint64_t{fa.nFileSizeHigh} << 32) | fa.nFileSizeLow;
        if (fileSize != 0xFFFFFFFF && have != fileSize) return false;
    }
    return true;
}

// Removes the cache dirs <cacheRoot>\<pattern> except cacheId and names starting with keepPrefix. A folder whose
// app is running cannot be renamed (its files are open), so it is kept; in-progress extractions (".tmp-") and
// links are never touched.
void removeMatching(const std::wstring& cacheRoot, const std::wstring& pattern, const std::wstring& cacheId,
                    const std::wstring& keepPrefix) {
    WIN32_FIND_DATAW fd;
    HANDLE h = FindFirstFileW((cacheRoot + L"\\" + pattern).c_str(), &fd);
    if (h == INVALID_HANDLE_VALUE) return;
    std::vector<std::wstring> old;
    do {
        const std::wstring name = fd.cFileName;
        const bool plainDir = (fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) &&
                              !(fd.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT);
        const bool kept = !keepPrefix.empty() && name.compare(0, keepPrefix.size(), keepPrefix) == 0;
        if (plainDir && !kept && name != cacheId && name.find(L".tmp-") == std::wstring::npos) old.push_back(name);
    } while (FindNextFileW(h, &fd));
    FindClose(h);
    for (const auto& name : old) {
        const std::wstring from = cacheRoot + L"\\" + name;
        const std::wstring to = from + L".tmp-old-" + std::to_wstring(GetCurrentProcessId());
        if (MoveFileExW(from.c_str(), to.c_str(), 0)) removeTree(to);
    }
}

// Removes other extractions of the same app and variant: <prefix>* where prefix is cacheId without its final
// "-<version>-<sha12>" (e.g. "nmr5-rtu-bitbyte-java-minimo" for "nmr5-rtu-bitbyte-java-minimo-7.4.0-<sha12>"),
// so two variants never remove each other. Also removes the dirs left by the names used before the rename
// (nmr5-rtu-*, which covers nmr5-rtu-pyqt-*, and BitByte-*), but never a current nmr5-rtu-bitbyte-* dir of
// another app.
void removeOldExtractions(const std::wstring& cacheRoot, const std::wstring& cacheId) {
    const size_t sha = cacheId.rfind(L'-');
    const size_t version = (sha == std::wstring::npos || sha == 0) ? std::wstring::npos : cacheId.rfind(L'-', sha - 1);
    if (version == std::wstring::npos || version == 0) return;
    removeMatching(cacheRoot, cacheId.substr(0, version) + L"*", cacheId, L"");
    removeMatching(cacheRoot, L"nmr5-rtu-*", cacheId, L"nmr5-rtu-bitbyte-");
    removeMatching(cacheRoot, L"BitByte-*", cacheId, L"");
}

}  // namespace

int WINAPI wWinMain(HINSTANCE, HINSTANCE, PWSTR, int) {
    const std::wstring exe = selfPath();
    std::ifstream in(exe, std::ios::binary | std::ios::ate);
    if (!in) fail(L"Cannot read own executable");
    const auto size = static_cast<uint64_t>(in.tellg());
    constexpr uint64_t kTail = 8 + 8 + 4;
    if (size < kTail) fail(L"No payload found");

    char magic[8];
    uint64_t zipLen = 0;
    uint32_t cfgLen = 0;
    in.seekg(static_cast<std::streamoff>(size - kTail));
    in.read(reinterpret_cast<char*>(&cfgLen), 4);
    in.read(reinterpret_cast<char*>(&zipLen), 8);
    in.read(magic, 8);
    if (!in || std::memcmp(magic, kMagic, 8) != 0) fail(L"No payload found");
    if (cfgLen == 0 || cfgLen > 4096 || zipLen + cfgLen + kTail > size) fail(L"Corrupt payload footer");

    std::string cfg(cfgLen, '\0');
    in.seekg(static_cast<std::streamoff>(size - kTail - cfgLen));
    in.read(cfg.data(), cfgLen);
    in.close();
    const auto bar = cfg.find('|');
    if (bar == std::string::npos) fail(L"Corrupt payload config");
    const std::wstring cacheId = widen(cfg.substr(0, bar));
    const std::wstring exeRel = widen(cfg.substr(bar + 1));
    if (cacheId.find_first_of(L"\\/:") != std::wstring::npos || exeRel.find(L"..") != std::wstring::npos) {
        fail(L"Unsafe payload config");
    }

    wchar_t local[MAX_PATH];
    if (GetEnvironmentVariableW(L"LOCALAPPDATA", local, MAX_PATH) == 0) fail(L"LOCALAPPDATA not set");
    const std::wstring cacheRoot = std::wstring(local) + L"\\NMR5_RTU_cache";
    CreateDirectoryW(cacheRoot.c_str(), nullptr);
    const std::wstring appDir = cacheRoot + L"\\" + cacheId;
    const std::wstring target = appDir + L"\\" + exeRel;

    const uint64_t zipStart = size - kTail - cfgLen - zipLen;
    if (!fileExists(target) || !extractedTreeMatches(exe, zipStart, zipLen, appDir)) {
        // Missing, partial or changed files (interrupted run, antivirus, manual edits): extract again.
        if (fileExists(appDir)) removeTree(appDir);
        extractPayload(exe, zipStart, zipLen, appDir);
        if (!fileExists(target)) fail(L"Executable missing after extraction: " + target);
    }

    // Pass our own arguments through to the real app.
    std::wstring cmd = L"\"" + target + L"\"";
    const wchar_t* args = GetCommandLineW();
    if (*args == L'"') { ++args; while (*args && *args != L'"') ++args; if (*args) ++args; }
    else { while (*args && *args != L' ' && *args != L'\t') ++args; }
    cmd += args;

    const std::wstring workDir = target.substr(0, target.find_last_of(L'\\'));
    STARTUPINFOW si{sizeof(si)};
    PROCESS_INFORMATION pi{};
    if (!CreateProcessW(target.c_str(), cmd.data(), nullptr, nullptr, FALSE, 0, nullptr, workDir.c_str(), &si, &pi)) {
        fail(L"Could not start " + target + L" (error " + std::to_wstring(GetLastError()) + L")");
    }
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    removeOldExtractions(cacheRoot, cacheId);
    return 0;
}
