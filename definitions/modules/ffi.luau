-- Native CLI only. Requires --allow-ffi. Libraries bypass the sandbox and can crash the runtime.
export type Abi = "c" | "cdecl" | "system" | "stdcall" | "win64" | "sysv64"
export type Scalar = "i8" | "u8" | "i16" | "u16" | "i32" | "u32" | "i64" | "u64" | "usize" | "isize" | "f32" | "f64" | "bool"
export type Struct = { struct: {Scalar} }
export type DataType = Scalar | "string" | "pointer" | "ptr" | Struct

-- Callbacks are synchronous, same-thread and valid only during the native call.
-- Separate shapes keep inline callback tables contextually typed with or without abi.
export type Callback =
    { callback: { args: {Scalar}, returns: Scalar | "void" } }
    | { callback: { args: {Scalar}, returns: Scalar | "void", abi: Abi } }
export type Signature = {
    args: {DataType | Callback},
    returns: DataType | "void",
    abi: Abi?,
}

export type Memory = {
    --- Read a binary string starting at a zero-based byte offset.
    read: (self: Memory, offset: number, length: number) -> string,
    --- Write bytes within the allocation at a zero-based byte offset.
    write: (self: Memory, offset: number, bytes: string | buffer) -> (),
    --- Release this allocation and invalidate pointers into it.
    free: (self: Memory) -> (),
}

export type Borrowed = {
    read: (self: Borrowed, offset: number, length: number) -> string,
    write: (self: Borrowed, offset: number, bytes: string | buffer) -> (),
    --- Invalidate this view and derived aliases without freeing the underlying bytes.
    release: (self: Borrowed) -> (),
}
export type Pointer = XtxFFIPointer
export type Address = Pointer | Memory | Borrowed

-- Argument and result types depend on the runtime signature and native export.
export type BoundFunction = (...any) -> ...any
export type Library = {
    --- Bind an export with a descriptor or a signature such as "(i32, i32) -> i32".
    bind: (self: Library, name: string, signature: Signature | string) -> BoundFunction,
}
export type Bindings = { [string]: Signature | string }
export type BoundLibrary = Library & { [string]: BoundFunction }
export type LayoutSpec = Scalar | "ptr" | "pointer" | "string" | {struct:{LayoutSpec}} | {array:LayoutSpec,count:number}
export type Layout = {size:number,alignment:number,offsets:{number}?,fields:{Layout}?,element:Layout?}
type FFI = {
    layout:(spec:LayoutSpec,abi:Abi?)->Layout,
    readPointer:(slot:Address,offset:number?)->Pointer?,
    writePointer:(slot:Address,value:Address?,offset:number?)->(),
    --- Load a trusted native library. Requires --allow-ffi and bypasses the Luau sandbox.
    load: ((path: string) -> Library) & ((path: string, bindings: Bindings) -> BoundLibrary),
    --- Allocate 1 byte to 64 MiB of zero-initialized native memory.
    alloc: (byteCount: number, alignment:number?) -> Memory,
    --- Copy bytes from readable memory. External memory must be live.
    read: (address: Address, offset: number, length: number) -> string,
    write: (address: Address, offset: number, bytes: string | buffer) -> (),
    --- Copy bytes between live regions, allowing overlap.
    copy: (destination: Address, source: Address, length: number) -> (),
    offset: (address: Address, bytes: number) -> Pointer,
    --- A non-owning view. The caller must guarantee the external size and lifetime.
    borrow: (address: Address, size: number) -> Borrowed,
    --- Last native call's Windows last-error code or Unix errno on this thread.
    lastError: () -> number,
}
local ffi: FFI = nil :: any
return ffi
