--!strict
-- Keeps buildings from blinking when they are hit. A building is one mesh until then, and its pieces take up to a
-- second to be drawn if they are new to the graphics card. So warm() keeps one of each loaded, high above the map, and
-- the whole building only disappears once its pieces are there. Destruction tags it "Broken" and removes it later.
local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")

local Pieces = {}

local HEIGHT = 1200 -- so high that no camera ever sees them
local PATIENCE = 1 -- seconds to wait for the pieces at most
local QUIET = 0.15 -- no new pieces for this long: the missing ones were smashed right away

local store: Folder? = nil

-- Loads all pieces of a kit until the next call. Without a kit it only lets go of the last one.
function Pieces.warm(kit: Instance?, over: Vector3?)
	if store then
		store:Destroy()
		store = nil
	end
	if not kit or not over then
		return
	end
	local folder = Instance.new("Folder")
	folder.Name = "PieceStore"
	folder.Parent = workspace
	store = folder
	for _, model in kit:GetChildren() do
		local copy = model:Clone()
		for _, part in copy:GetDescendants() do
			if part:IsA("BasePart") then
				part.Anchored = true
				part.CanCollide = false
				part.CanQuery = false
				part.CanTouch = false
				part.CastShadow = false
			end
		end
		if copy:IsA("PVInstance") then
			copy:PivotTo(CFrame.new(over + Vector3.new(0, HEIGHT, 0)))
		end
		copy.Parent = folder
		task.wait() -- one model per frame, so the game doesn't stutter
		if store ~= folder then
			return -- the player has left
		end
	end
end

local function count(model: Instance): number
	local n = 0
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			n += 1
		end
	end
	return n
end

local function swap(whole: Instance)
	local model = whole.Parent
	if not model or not whole:IsA("BasePart") then
		return
	end
	local wanted = (whole:GetAttribute("Pieces") or 0) :: number
	local started, changed, last = os.clock(), os.clock(), 0
	while os.clock() - started < PATIENCE do
		local now = count(model) - 1
		if now ~= last then
			last, changed = now, os.clock()
		end
		if now >= wanted or now > 0 and os.clock() - changed > QUIET then
			break
		end
		RunService.PreRender:Wait()
	end
	RunService.PreRender:Wait() -- they are drawn from the next frame on
	RunService.PreRender:Wait()
	whole.Transparency = 1
	whole.CastShadow = false
end
CollectionService:GetInstanceAddedSignal("Broken"):Connect(swap)

return Pieces
