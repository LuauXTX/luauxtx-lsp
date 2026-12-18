-- Windows registry operations raise RegistryError on failure.
export type RegistryError = {code:string,osCode:number?,message:string,operation:string,path:string}
export type Kind = "string" | "dword" | "qword" | "binary" | "multiString"
export type Options = {view:number?,readOnly:boolean?}
export type Key = {
    get: (self:Key,name:string) -> (string | number | {string}, Kind),
    set: (self:Key,name:string,value:string | number | buffer | {string},kind:Kind?) -> (),
    deleteValue: (self:Key,name:string) -> (),
    keys: (self:Key) -> {string},
    values: (self:Key) -> {string},
    close: (self:Key) -> (),
}
type Registry = {
    open: (hive:string,path:string,options:Options?) -> Key,
    create: (hive:string,path:string,options:Options?) -> Key,
    deleteKey: (hive:string,path:string,options:{view:number?,recursive:boolean?}?) -> (),
}
local registry:Registry=nil::any
return registry
