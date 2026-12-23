export type Stats={elapsed:number,processCpuSeconds:number?,vmBytes:number,gcRunning:boolean,workers:number,loadedModules:number,pendingPromises:number}
export type Measurement={seconds:number,processCpuSeconds:number?,vmDelta:number}
local diagnostics:{stats:()->Stats,collect:()->(number,number),measure:<A...,R...>(callback:(A...)->R...,A...)->(Measurement,R...)}=nil::any
return diagnostics
