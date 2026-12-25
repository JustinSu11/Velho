-- Two bots climb together over a slow, lossy network, then every co-op situation in client.luau.
local process = require("@lune/process")
local res = process.exec("lune", { "run", "client", "1280", "720", "2", "", "3", "2" })
print(res.stdout)
assert(res.ok, res.stderr)
