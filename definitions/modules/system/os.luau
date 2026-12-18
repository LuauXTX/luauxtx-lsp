export type Folder = "ProgramFiles" | "ProgramFilesX86" | "ProgramData" | "LocalAppData" | "RoamingAppData"
    | "StartMenu" | "CommonStartMenu" | "Programs" | "CommonPrograms" | "Desktop" | "PublicDesktop"
    | "Documents" | "Downloads" | "Profile" | "Windows" | "System"
local system:typeof(os) & {
    platform: ()->string,
    arch: ()->string,
    version: ()->string,
    knownFolder: (name:Folder)->string,
}=nil::any
return system
