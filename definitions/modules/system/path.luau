-- Lexical path operations never require the target to exist.
type Path = {
    --- Join nonempty fragments using forward slashes, then normalize.
    join: (...string) -> string,
    --- Collapse repeated separators and dot components without crossing a root.
    normalize: (value: string) -> string,
    --- Resolve against the current working directory without following symlinks.
    absolute: (value: string) -> string,
    --- Compute the path from one directory to another location. Different roots raise an error.
    relative: (from: string, to: string) -> string,
    --- Normalized components, with a root or drive prefix as the first element when present.
    parts: (value: string) -> {string},
    isAbsolute: (value: string) -> boolean,
    basename: (value: string) -> string,
    dirname: (value: string) -> string,
    extname: (value: string) -> string,
}
local path: Path = nil :: any
return path
