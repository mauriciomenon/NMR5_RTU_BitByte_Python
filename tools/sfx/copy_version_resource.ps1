# Copies the Windows version resource (RT_VERSION, id 1: Properties > Details) of one exe into another.
# Used by make_single_exe.ps1 so the single-file exe shows the version of the app it carries.
# Works for amd64 and arm64 files on any Windows host (the resource is read as data, not executed).
param(
    [Parameter(Mandatory = $true)] [string]$From,
    [Parameter(Mandatory = $true)] [string]$To
)
$ErrorActionPreference = "Stop"

if (-not ("Nmr5VersionResource" -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

public static class Nmr5VersionResource {
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern IntPtr LoadLibraryExW(string file, IntPtr reserved, uint flags);
    [DllImport("kernel32.dll")] static extern bool FreeLibrary(IntPtr module);
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr FindResourceW(IntPtr module, IntPtr name, IntPtr type);
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr LoadResource(IntPtr module, IntPtr res);
    [DllImport("kernel32.dll")] static extern IntPtr LockResource(IntPtr data);
    [DllImport("kernel32.dll", SetLastError = true)] static extern uint SizeofResource(IntPtr module, IntPtr res);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern IntPtr BeginUpdateResourceW(string file, bool deleteExisting);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool UpdateResourceW(IntPtr update, IntPtr type, IntPtr name, ushort language, byte[] data, uint size);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool EndUpdateResourceW(IntPtr update, bool discard);

    const uint LoadAsDataFile = 0x2, LoadAsImageResource = 0x20;
    static readonly IntPtr RtVersion = (IntPtr)16, VersionId = (IntPtr)1;

    public static void Copy(string from, string to) {
        IntPtr module = LoadLibraryExW(from, IntPtr.Zero, LoadAsDataFile | LoadAsImageResource);
        if (module == IntPtr.Zero) throw new Exception("Cannot open " + from + " (error " + Marshal.GetLastWin32Error() + ")");
        byte[] data;
        try {
            IntPtr res = FindResourceW(module, VersionId, RtVersion);
            if (res == IntPtr.Zero) throw new Exception(from + " has no version resource");
            data = new byte[SizeofResource(module, res)];
            Marshal.Copy(LockResource(LoadResource(module, res)), data, 0, data.Length);
        } finally {
            FreeLibrary(module);
        }
        IntPtr update = BeginUpdateResourceW(to, false);
        if (update == IntPtr.Zero) throw new Exception("Cannot update " + to + " (error " + Marshal.GetLastWin32Error() + ")");
        if (!UpdateResourceW(update, RtVersion, VersionId, 1033, data, (uint)data.Length)) {
            int error = Marshal.GetLastWin32Error();
            EndUpdateResourceW(update, true);
            throw new Exception("UpdateResource failed on " + to + " (error " + error + ")");
        }
        if (!EndUpdateResourceW(update, false)) throw new Exception("EndUpdateResource failed on " + to + " (error " + Marshal.GetLastWin32Error() + ")");
    }
}
'@
}
[Nmr5VersionResource]::Copy((Resolve-Path -LiteralPath $From).Path, (Resolve-Path -LiteralPath $To).Path)
