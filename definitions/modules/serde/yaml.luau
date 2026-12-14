local yaml: {
    --- Explicit null values share the JSON null sentinel.
    null: {},
    encode: (value: {[any]: any}, indentLevel: number?) -> string,
    decode: (text: string) -> {[any]: any},
} = nil :: any
return yaml
