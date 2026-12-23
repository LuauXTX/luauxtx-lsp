export type Monitor={name:string,primary:boolean,x:number,y:number,width:number?,height:number?,refreshRate:number?,dpi:number?,scale:number?}
local monitor:{supported:()->boolean,list:()->{Monitor}}=nil::any
return monitor
