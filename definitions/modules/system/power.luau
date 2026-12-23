export type Status={ac:boolean?,hasBattery:boolean?,charging:boolean?,percent:number?,secondsRemaining:number?}
local power:{supported:()->boolean,status:()->Status?}=nil::any
return power
