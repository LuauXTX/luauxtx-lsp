export type Options = {endian: ("little" | "big")?, bom: boolean?, nullTerminated: boolean?}
type Utf16 = {
    --- Encode UTF-8 into a buffer. Defaults to little endian without a BOM or terminator.
    encode: (text: string, options: Options?) -> buffer,
    --- Decode complete UTF-16 units. bom=true requires a BOM. nullTerminated=true strips one final zero unit.
    decode: (data: buffer, options: Options?) -> string,
}
local utf16: Utf16 = nil :: any
return utf16
