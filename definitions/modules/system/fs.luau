local Async = require("@xtx/async/promise")
type XtxPromise<T...> = Async.Promise<T...>
local Streams = require("@xtx/stream")
type XtxReadable = Streams.Readable
type XtxWritable = Streams.Writable
-- Module declarations
-- Filesystem API declarations. These files are parsed, never executed.
export type FileError = {code: string, osCode: number?, message: string, operation: string, path: string}
type Promise<T...> = {
    await: (self:Promise<T...>)->T...,
    andThen: <U...>(self:Promise<T...>,fulfilled:((T...)->U...)?,rejected:((FileError)->U...)?)->Promise<U...>,
    catch: <U...>(self:Promise<T...>,rejected:(FileError)->U...)->Promise<U...>,
}
export type Stat = {
    isFile: boolean, isDirectory: boolean, isSymlink: boolean, isReparsePoint: boolean, size: number,
    createdAt: number?, modifiedAt: number?, accessedAt: number?,
}
export type DirEntry = Stat & {name: string}
export type WriteOptions = {overwrite: boolean?, atomic: boolean?}
export type CheckOptions = {
    rejectSymlinks: boolean?, rejectReparsePoints: boolean?, allowMissing: boolean?, recursive: boolean?,
}
export type Handle = {
    read:(self:Handle,length:number?)->XtxPromise<string?>,write:(self:Handle,data:string|buffer)->XtxPromise<number>,
    seek:(self:Handle,offset:number,origin:("start"|"current"|"end")?)->XtxPromise<number>,
    truncate:(self:Handle,size:number)->XtxPromise<()>,flush:(self:Handle)->XtxPromise<()>,close:(self:Handle)->XtxPromise<()>,
}
export type Mapping = {read:(self:Mapping,offset:number,length:number)->string,size:(self:Mapping)->number,close:(self:Mapping)->()}
export type Change = {kind:"create"|"modify"|"delete"|"rename"|"rescan",path:string?,oldPath:string?,paths:{string}}
export type Watcher = {
    next:(self:Watcher)->XtxPromise<Change?>,close:(self:Watcher)->(),cancel:(self:Watcher)->(),
    onChange:(self:Watcher,callback:(Change)->())->XtxPromise<()>,done:XtxPromise<()>?,
}
type FileSystem = {
    open:(path:string,mode:("r"|"w"|"wx"|"a"|"r+"|"w+")?)->XtxPromise<Handle>,
    reader:(path:string,chunkSize:number?)->XtxPromise<XtxReadable>,
    writer:(path:string,mode:("wx"|"w"|"a")?)->XtxPromise<XtxWritable>,
    map:(path:string)->XtxPromise<Mapping>,
    watch:(path:string,options:{recursive:boolean?}?)->Watcher,
    read: (path: string) -> Promise<string>,
    --- Write raw bytes. Atomic mode stages next to the destination. Set overwrite=false for exclusive creation.
    write: (path: string, contents: string | buffer, options: WriteOptions?) -> Promise<nil>,
    readSync: (path: string) -> string, writeSync: (path: string, contents: string | buffer) -> (), exists: (path: string) -> boolean,
    mkdir: (path: string, recursive: boolean?) -> Promise<nil>,
    copy: (source: string, destination: string, recursive: boolean?) -> Promise<nil>,
    remove: (path: string, recursive: boolean?) -> Promise<nil>,
    --- Set overwrite=false to atomically refuse an existing destination on the same filesystem.
    rename: (source: string, destination: string, options: {overwrite: boolean?}?) -> Promise<nil>,
    symlink: (target: string, path: string) -> Promise<nil>,
    --- Names by default. Set metadata=true for one record per child.
    readDir: ((path: string, options: {read metadata: true, read followSymlinks: boolean?}) -> Promise<{DirEntry}>)
        & ((path: string, options: {read metadata: false?, read followSymlinks: boolean?}?) -> Promise<{string}>)
        & ((path: string, options: {read metadata: boolean?, read followSymlinks: boolean?}) -> Promise<{string} | {DirEntry}>),
    stat: (path: string, options: {followSymlinks: boolean?}?) -> Promise<Stat>,
    --- Inspect the final entry without following a symlink.
    lstat: (path: string) -> Promise<Stat>,
    --- Inspect each component. Returns false for allowed missing entries. Later operations can still race.
    checkPath: (path: string, options: CheckOptions?) -> Promise<boolean>,
    --- Resolve an existing path through links using the native filesystem.
    realpath: (path: string) -> Promise<string>,
}
local fs: FileSystem = nil :: any
return fs
