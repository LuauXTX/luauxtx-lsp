export type Image={width:number,height:number,data:buffer}
local clipboard:{
    readText:()->string?,writeText:(text:string)->(),readImage:()->Image?,writeImage:(image:Image)->(),
    readFiles:()->{string}?,writeFiles:(paths:{string})->(),
}=nil::any
return clipboard
