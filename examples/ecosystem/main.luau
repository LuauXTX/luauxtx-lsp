--!strict
local gui = require("xtgui")
local pretty = require("pretty")
local t = require("xtest")

local count = gui.state(0)
local app = gui.createApp({ title = "LuauXTX language tools", width = 600, height = 320 })

app:render(function()
    return gui.Column({
        padding = 20,
        gap = 12,
        children = {
            gui.Text({ text = "Package-aware Luau IntelliSense" }),
            gui.Button({
                text = "Increment",
                onClick = function()
                    count:update(function(value: number)
                        return value + 1
                    end)
                    print(pretty.format({ count = count:get() }))
                end,
            }),
        },
    })
end)

t.test("numeric state", function()
    t.expect(count:get()):toBe(0)
end)
local result = t.run()
for _, test in result.tests do
    assert(test.status == "passed")
end
if table.find(process.argv, "--smoke") then
    app:after(0.1, function()
        app:close()
    end)
end
app:run()
