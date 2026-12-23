export type Node={name:string,attributes:{[string]:string}?,children:{Node|string}?}
local xml:{encode:(node:Node)->string,decode:(document:string)->Node}=nil::any
return xml
