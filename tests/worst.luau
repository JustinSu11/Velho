local L = require("./load")
L.native = (require("@lune/process").args[1] == "native")
local Sim, Rooms = L.mod("Sim"), L.mod("Rooms")
math.randomseed(3)
local T, A = {}, 0
for _, k in { "Timber", "Cistern", "Cellar", "Works", "Arena" } do
	local s = Rooms.build(k, 1).sim
	for t = 1, 200 do
		if t == 5 then
			s:blob(14, 13, 24, 5, 3)
			s:blob(36, 13, 24, 5, 4)
			s:blob(25, 13, 34, 4, 6)
		end
		if t == 35 then
			s:ignite(14, 2, 24, 4)
			s:explode(25, 15, 26, 6)
			s:explode(9, 15, 15, 6)
		end
		local a = os.clock()
		s:step()
		table.insert(T, (os.clock() - a) * 1000)
		A = math.max(A, #s.awake)
	end
end
table.sort(T)
print(
	L.native and "native" or "plain",
	string.format(
		"median %.2f ms  p95 %.2f  worst %.2f ms, most awake cells %d",
		T[#T // 2],
		T[#T * 95 // 100],
		T[#T],
		A
	)
)
