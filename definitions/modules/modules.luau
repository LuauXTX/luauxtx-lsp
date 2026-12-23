local modules:{
    resolve:(specifier:string)->string,isLoaded:(specifier:string)->boolean,loaded:()->{string},
    dependencies:(specifier:string)->{string},dependents:(specifier:string)->{string},
    invalidate:(specifier:string,recursive:boolean?)->number,reload:(specifier:string,recursive:boolean?)->any,
}=nil::any
return modules
