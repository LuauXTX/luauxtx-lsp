-- Filesystem API declarations. These files are parsed, never executed.
type Promise<T...> = {
    await: (self:Promise<T...>)->T...,
    andThen: <U...>(self:Promise<T...>,fulfilled:((T...)->U...)?,rejected:((any)->U...)?)->Promise<U...>,
    catch: <U...>(self:Promise<T...>,rejected:(any)->U...)->Promise<U...>,
}
export type Stat = {isFile: boolean, isDirectory: boolean, size: number}
type FileSystem = {
    read: (path: string) -> Promise<string>, write: (path: string, contents: string) -> Promise<nil>,
    readSync: (path: string) -> string, writeSync: (path: string, contents: string) -> (), exists: (path: string) -> boolean,
    mkdir: (path: string, recursive: boolean?) -> Promise<nil>,
    copy: (source: string, destination: string, recursive: boolean?) -> Promise<nil>,
    remove: (path: string, recursive: boolean?) -> Promise<nil>,
    rename: (source: string, destination: string) -> Promise<nil>, symlink: (target: string, path: string) -> Promise<nil>,
    readDir: (path: string) -> Promise<{string}>, stat: (path: string) -> Promise<Stat>,
}
local fs: FileSystem = nil :: any
return fs
