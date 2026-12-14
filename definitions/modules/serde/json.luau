-- JSON values are dynamically structured by design.
type Json = {
    --- Frozen JSON null sentinel. Compare decoded values with json.null.
    null: {},
    --- Compact JSON with sorted object keys.
    encode: (value: any) -> string,
    --- Two-space indentation with a final newline.
    pretty: (value: any) -> string,
    --- Strict JSON, with an optional byte limit (default 2 MiB).
    decode: (text: string, limit: number?) -> any,
    --- Create a table that encodes as {} even when empty.
    emptyObject: () -> {[string]: any},
    --- Test whether a value has the shape of a JSON object.
    object: (value: any) -> boolean,
    --- Test whether a value is a dense JSON array.
    isArray: (value: any) -> boolean,
}
local json: Json = nil :: any
return json
