--!strict
-- Puts a build together from the models in TankKit. Each kit model is named like its catalog entry
-- and has its pivot at the mounting point.
local TankBuild = require(script.Parent.TankBuild)

local TankAssembly = {}

export type Tank = {
	model: Model,
	parts: { [string]: Model }, -- slot id -> placed part
	frames: { [string]: CFrame }, -- slot id -> mounting point in the world, also for empty slots
}

local function place(kit: Instance, name: string, at: CFrame, slotId: string, parent: Instance): Model
	local source = kit:FindFirstChild(name)
	assert(source and source:IsA("Model"), "TankKit has no model " .. name)
	local copy = source:Clone()
	copy.Name = slotId
	copy:SetAttribute("SlotId", slotId)
	copy:PivotTo(at)
	copy.Parent = parent
	return copy
end

function TankAssembly.assemble(build: TankBuild.Build, kit: Instance, origin: CFrame): Tank
	local model = Instance.new("Model")
	model.Name = "Tank"
	local tank: Tank = { model = model, parts = {}, frames = {} }
	for _, slot in TankBuild.slots(build) do
		local host = if slot.host then tank.frames[slot.host] else origin
		local at = host * CFrame.new(slot.pos) * CFrame.Angles(0, math.rad(slot.yaw), 0)
		tank.frames[slot.id] = at
		if slot.part then
			tank.parts[slot.id] = place(kit, slot.part, at, slot.id, model)
			if slot.riser and slot.riserPos then
				local riser = place(kit, slot.riser, host * CFrame.new(slot.riserPos), slot.id, tank.parts[slot.id])
				riser.Name = "Riser"
			end
			if slot.adapterPos then
				local ring = place(kit, TankBuild.ADAPTER, host * CFrame.new(slot.adapterPos), slot.id, tank.parts[slot.id])
				ring.Name = "Adapter"
			end
		end
	end
	return tank
end

return TankAssembly
