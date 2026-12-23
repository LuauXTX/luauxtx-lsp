-- Native desktop graphics API; signatures audited against src/gfx/{mod,resources}.rs.
export type Color = {number}
export type Font = {dispose: (self: Font)->(), isDisposed: (self: Font)->boolean}
export type Image = {dispose: (self: Image)->(), isDisposed: (self: Image)->boolean, getSize: (self: Image)->(number,number)}
export type Transform = {x:number?,y:number?,rotation:number?,scaleX:number?,scaleY:number?}
export type Clip = {x:number?,y:number?,width:number,height:number}
export type Rectangle = Clip & {color:Color?,radius:number?,outline:boolean?,lineWidth:number?}
export type Line = {x1:number?,y1:number?,x2:number?,y2:number?,width:number?,color:Color?}
export type Text = {text:string,font:Font,x:number?,y:number?,color:Color?}
export type ImageDraw = {image:Image,x:number?,y:number?,width:number?,height:number?,color:Color?}
export type Frame = {
    deltaTime:number,
    clear:(self:Frame,r:number,g:number,b:number,a:number?)->(),
    rect:(self:Frame,options:Rectangle)->(),line:(self:Frame,options:Line)->(),
    text:(self:Frame,options:Text)->(),image:(self:Frame,options:ImageDraw)->(),
    pushClip:(self:Frame,options:Clip)->(),popClip:(self:Frame)->(),
    pushTransform:(self:Frame,options:Transform)->(),popTransform:(self:Frame)->(),
}
export type Modifiers = {shift:boolean,control:boolean,alt:boolean,super:boolean}
export type Event = {sequence:number,time:number} & (
    {type:"close"|"mouseEnter"|"mouseLeave"|"imeEnabled"|"imeDisabled"}
    | {type:"resize",width:number,height:number}
    | {type:"scale",scaleFactor:number,width:number,height:number}
    | {type:"focus",focused:boolean}
    | {type:"mouseMove",x:number,y:number}
    | {type:"rawMouseMotion",deltaX:number,deltaY:number}
    | {type:"mouseDown"|"mouseUp",button:string}
    | {type:"scroll",x:number,y:number,unit:"lines"|"pixels"}
    | {type:"keyDown"|"keyUp",key:string,code:string,["repeat"]:boolean}
    | ({type:"modifiers"} & Modifiers)
    | {type:"textInput",text:string,ime:boolean?}
    | {type:"imeComposition",text:string,cursorStart:number?,cursorEnd:number?}
)
export type Cursor = "default"|"pointer"|"text"|"crosshair"|"move"|"grab"|"grabbing"|"resize-horizontal"|"resize-vertical"|"not-allowed"|"wait"
export type Window = {
    close:(self:Window)->(),isOpen:(self:Window)->boolean,
    setTitle:(self:Window,title:string)->(),getSize:(self:Window)->(number,number),
    setSize:(self:Window,width:number,height:number)->(),getScaleFactor:(self:Window)->number,
    onFrame:(self:Window,callback:((deltaTime:number)->())?)->(),
    onEvent:(self:Window,callback:((event:Event)->())?)->(),pollEvents:(self:Window)->{Event},
    requestRedraw:(self:Window)->(),beginFrame:(self:Window)->Frame,endFrame:(self:Window)->boolean,
    setCursor:(self:Window,cursor:Cursor)->(),setCursorVisible:(self:Window,visible:boolean)->(),
    setMouseCapture:(self:Window,capture:boolean)->("locked"|"confined"|"none"),focus:(self:Window)->(),
    setImeEnabled:(self:Window,enabled:boolean)->(),
    setImePosition:(self:Window,x:number,y:number,width:number,height:number)->(),
}
export type WindowOptions = {title:string?,width:number?,height:number?,resizable:boolean?,visible:boolean?,vsync:boolean?,continuous:boolean?,maxFrameRate:number?,closeOnRequest:boolean?}
type Graphics = {
    --- Read OS clipboard text, or nil when no text is available.
    getClipboardText:()->string?,
    getClipboardImage:()->{width:number,height:number,data:buffer}?,
    setClipboardImage:(image:{width:number,height:number,data:buffer})->(),
    getClipboardFiles:()->{string}?,setClipboardFiles:(paths:{string})->(),
    --- Set the OS clipboard to UTF-8 text without NUL bytes.
    setClipboardText:(text:string)->(),
    run:(startup:()->())->(),createWindow:(options:WindowOptions)->Window,
    loadFont:(path:string?,size:number)->Font,loadImage:(path:string)->Image,
    measureText:(text:string,font:Font)->(number,number),
}
local gfx: Graphics = nil :: any
return gfx
