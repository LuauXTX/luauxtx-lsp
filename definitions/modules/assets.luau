export type ExtractOptions = {overwrite:boolean?,sha256:string?}
export type AssetError = {operation:string,path:string,code:string,osCode:number?,message:string}
type Promise<T...> = {
    await: (self:Promise<T...>)->T...,
    andThen: <U...>(self:Promise<T...>,fulfilled:((T...)->U...)?,rejected:((AssetError)->U...)?)->Promise<U...>,
    catch: <U...>(self:Promise<T...>,rejected:(AssetError)->U...)->Promise<U...>,
}
export type Assets = {
    exists: (name:string)->boolean,
    list: ()->{string},
    read: (name:string)->string,
    extract: (name:string,outputPath:string,options:ExtractOptions?)->Promise<()>,
}
local assets:Assets=nil::any
return assets
