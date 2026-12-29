--!strict
-- Turns the wheels and moves the tracks of driving tanks, only on this player's screen. The kit has every track as one
-- stiff mesh. Once a tank moves, single links along the track's path and loose copies of the wheels take over from it.
-- Each side follows the ground below it, so the tracks run against each other when the tank turns on the spot.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local garage = ReplicatedStorage:WaitForChild("Garage")
local kit = garage:WaitForChild("TankKit")
local links = garage:WaitForChild("TrackLinks") -- one link per wheel base, placed like in the origin of its path
local TrackPaths = require(script.Parent:WaitForChild("TrackPaths"))

local RunningGear = {}

local NEAR = 350 -- studs. Further away nobody sees the tracks move
local STARTS = 0.02 -- studs a tank has to move before its tracks become links
local JUMP = 15 -- studs in one frame: the tank was put somewhere else

type Wheel = { part: BasePart, at: Vector3, turn: CFrame, radius: number }
type Side = { x: number, moved: number, links: { BasePart }, wheels: { Wheel } }
type Gear = {
	last: CFrame,
	anchor: BasePart, -- a part of the wheel base that says where it is
	fromAnchor: CFrame,
	name: string,
	hidden: { BasePart },
	sides: { Side }?,
	folder: Folder?,
}
local gears: { [Model]: Gear | false } = {} -- false: nothing to move

local folder = Instance.new("Folder")
folder.Name = "RunningGear"
folder.Parent = workspace

local function loose(source: BasePart, parent: Instance): BasePart
	local part = source:Clone()
	for _, item in part:GetChildren() do
		if not item:IsA("SurfaceAppearance") then
			item:Destroy()
		end
	end
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Parent = parent
	return part
end

local function find(model: Model): Gear?
	local name = model:GetAttribute("BaseName") :: string?
	local placed = model:FindFirstChild("Base")
	local source = name and kit:FindFirstChild(name)
	if not name or not placed or not source or not TrackPaths[name] or not links:FindFirstChild(name) then
		return nil
	end
	local anchor = placed:FindFirstChild(name .. "_Track_L") :: BasePart?
	if not anchor then
		return nil
	end
	local fromAnchor = (source:FindFirstChild(name .. "_Track_L") :: BasePart).CFrame:Inverse()
	return { last = anchor.CFrame * fromAnchor, anchor = anchor, fromAnchor = fromAnchor, name = name, hidden = {} }
end

local function build(model: Model, gear: Gear)
	local own = Instance.new("Folder")
	own.Name = model.Name
	own.Parent = folder
	gear.folder = own
	local path = TrackPaths[gear.name]
	local source = kit:FindFirstChild(gear.name) :: Instance
	local sides = {}
	for letter, x in { L = -path.x, R = path.x } do
		local side: Side = { x = x, moved = 0, links = {}, wheels = {} }
		for i = 1, #path.points do
			side.links[i] = loose(links:FindFirstChild(gear.name) :: BasePart, own)
		end
		for _, part in (model:FindFirstChild("Base") :: Instance):GetChildren() do
			local kind = string.match(part.Name, `_(%a+)_{letter}%d*$`)
			local original = source:FindFirstChild(part.Name)
			if part:IsA("BasePart") and original and original:IsA("BasePart") then
				if kind == "Idler" or kind == "Sprocket" or kind == "Wheel" then
					local at = original.CFrame
					table.insert(side.wheels, { part = loose(part, own), at = at.Position, turn = at.Rotation, radius = original.Size.Y / 2 })
				elseif kind ~= "Track" then
					continue
				end
				part.LocalTransparencyModifier = 1
				table.insert(gear.hidden, part)
			end
		end
		table.insert(sides, side)
	end
	gear.sides = sides
end

local function restore(gear: Gear)
	for _, part in gear.hidden do
		part.LocalTransparencyModifier = 0
	end
	table.clear(gear.hidden)
	if gear.folder then
		gear.folder:Destroy()
	end
	gear.folder, gear.sides = nil, nil
end

-- Where each link sits when the track has moved by `moved` studs. The path has one point per link, evenly spaced.
local function place(frame: CFrame, name: string, side: Side, parts: { BasePart }, frames: { CFrame })
	local path = TrackPaths[name]
	local points = path.points
	local n = #points
	local rest = (links:FindFirstChild(name) :: BasePart).CFrame
	local steps = side.moved / path.pitch
	local whole = math.floor(steps)
	local share = steps - whole
	for i, link in side.links do
		local a = points[(i - 1 + whole) % n + 1]
		local b = points[(i + whole) % n + 1]
		local c = points[(i + 1 + whole) % n + 1]
		-- from the middle of a-b to the middle of b-c
		local y0, z0, y1, z1 = (a[1] + b[1]) / 2, (a[2] + b[2]) / 2, (b[1] + c[1]) / 2, (b[2] + c[2]) / 2
		local ty = (b[1] - a[1]) * (1 - share) + (c[1] - b[1]) * share
		local tz = (b[2] - a[2]) * (1 - share) + (c[2] - b[2]) * share
		local long = math.sqrt(ty * ty + tz * tz)
		ty, tz = ty / long, tz / long
		local at = Vector3.new(side.x, y0 + (y1 - y0) * share, z0 + (z1 - z0) * share)
		table.insert(parts, link)
		table.insert(frames, frame * CFrame.fromMatrix(at, -Vector3.xAxis, Vector3.new(0, tz, -ty), Vector3.new(0, -ty, -tz)) * rest)
	end
	for _, wheel in side.wheels do
		table.insert(parts, wheel.part)
		-- the track runs backwards along the ground when the wheel turns forwards
		table.insert(frames, frame * CFrame.new(wheel.at) * CFrame.Angles(side.moved / wheel.radius, 0, 0) * wheel.turn)
	end
end

-- Call every frame for every tank, after the tanks have moved.
function RunningGear.step(model: Model)
	local gear = gears[model]
	if gear == nil then
		if not model.PrimaryPart then
			return -- still arriving
		end
		gear = find(model) or false
		gears[model] = gear
	end
	if not gear then
		return
	end
	local frame = gear.anchor.CFrame * gear.fromAnchor
	local wreck = model:GetAttribute("Health") == 0
	if wreck or (frame.Position - workspace.CurrentCamera.CFrame.Position).Magnitude > NEAR then
		if gear.sides then
			restore(gear)
		end
		gear.last = frame
		return
	end
	local change = gear.last:ToObjectSpace(frame)
	local ahead = -change.Z
	local yaw = math.atan2(-change.LookVector.X, -change.LookVector.Z)
	if not gear.sides then
		if math.abs(ahead) < STARTS and math.abs(yaw) * 4 < STARTS then
			return -- keeps `last`, so slow starts add up
		end
		build(model, gear)
	end
	gear.last = frame
	if change.Position.Magnitude > JUMP then
		ahead, yaw = 0, 0
	end
	local parts, frames = {}, {}
	for _, side in gear.sides :: { Side } do
		side.moved -= ahead + yaw * side.x -- the path runs forwards along the ground
		place(frame, gear.name, side, parts, frames)
	end
	workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
end

-- Tidies up after tanks that are gone.
function RunningGear.sweep()
	for model, gear in gears do
		if not model.Parent then
			if gear then
				restore(gear)
			end
			gears[model] = nil
		end
	end
end

return RunningGear
