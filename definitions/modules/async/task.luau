type Task = {
    wait:(seconds:number?)->number,
    spawn:<T...>(callback:(T...)->(),T...)->thread,
    defer:<T...>(callback:(T...)->(),T...)->thread,
    delay:<T...>(seconds:number,callback:(T...)->(),T...)->thread,
}
local task:Task=nil::any
return task
