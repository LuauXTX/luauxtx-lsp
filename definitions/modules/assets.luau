local Streams = require("@xtx/stream")
type XtxReadable = Streams.Readable
-- Module declarations
export type ExtractOptions = {
    overwrite:boolean?, sha256:string?, onProgress:((bytesWritten:number,totalBytes:number)->())?,
}
export type AssetStat = {path:string,size:number,storedSize:number?,compressed:boolean}
export type HashAlgorithm = "sha224" | "sha256" | "sha384" | "sha512"
export type AssetError = {operation:string,path:string,code:string,osCode:number?,message:string}
type Promise<T...> = {
    await: (self:Promise<T...>)->T...,
    andThen: <U...>(self:Promise<T...>,fulfilled:((T...)->U...)?,rejected:((AssetError)->U...)?)->Promise<U...>,
    catch: <U...>(self:Promise<T...>,rejected:(AssetError)->U...)->Promise<U...>,
}
export type Assets = {
    isBundled: ()->boolean,
    exists: (name:string)->boolean,
    stat: (name:string)->AssetStat,
    size: (name:string)->number,
    hash: (name:string,algorithm:HashAlgorithm)->string,
    reader:(name:string,chunkSize:number?)->XtxReadable,
    readRange: (name:string,offset:number,length:number)->string,
    list: ()->{string},
    read: (name:string)->string,
    extract: (name:string,outputPath:string,options:ExtractOptions?)->Promise<()>,
}
local assets:Assets=nil::any
return assets
