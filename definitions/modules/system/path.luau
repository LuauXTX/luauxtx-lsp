type Path={join:(...string)->string,normalize:(value:string)->string,isAbsolute:(value:string)->boolean,basename:(value:string)->string,dirname:(value:string)->string,extname:(value:string)->string}
local path:Path=nil::any
return path
