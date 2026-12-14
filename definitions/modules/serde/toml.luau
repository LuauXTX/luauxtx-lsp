local toml: {
    encode: (value: {[string]: any}, prefix: string?) -> string,
    decode: (text: string) -> {[string]: any},
} = nil :: any
return toml
