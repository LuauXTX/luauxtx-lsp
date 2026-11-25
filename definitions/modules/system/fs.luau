-- Filesystem API declarations. These files are parsed, never executed.
type Promise<T> = {await: (self: Promise<T>) -> T, andThen: <U>(self: Promise<T>, fulfilled: (T)->U, rejected: ((any)->U)?) -> Promise<U>, catch: (self: Promise<T>, rejected: (any)->any) -> Promise<any>}
export type Stat = {isFile: boolean, isDirectory: boolean, size: number}
type FileSystem = {
    read: (path: string) -> Promise<string>, write: (path: string, contents: string) -> Promise<()>,
    readSync: (path: string) -> string, writeSync: (path: string, contents: string) -> (), exists: (path: string) -> boolean,
    mkdir: (path: string, recursive: boolean?) -> Promise<()>,
    copy: (source: string, destination: string, recursive: boolean?) -> Promise<()>,
    remove: (path: string, recursive: boolean?) -> Promise<()>,
    rename: (source: string, destination: string) -> Promise<()>, symlink: (target: string, path: string) -> Promise<()>,
    readDir: (path: string) -> Promise<{string}>, stat: (path: string) -> Promise<Stat>,
}
local fs: FileSystem = nil :: any
return fs
