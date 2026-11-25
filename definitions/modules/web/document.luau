-- Browser-host only; the desktop host has no DOM.
export type Element={setText:(self:Element,text:any)->Element,on:(self:Element,event:string,callback:(...any)->())->Element}
export type Document={get:(self:Document,selector:string)->Element}
local document:Document=nil::any
return document
