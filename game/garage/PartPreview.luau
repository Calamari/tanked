--!strict
-- A small picture of a tank part, for menus.
-- height: of the picture. It is as wide as its parent.
return function(kit: Instance, partName: string, parent: Instance, height: number)
	local source = kit:FindFirstChild(partName)
	if not source or not source:IsA("Model") then
		return
	end
	local view = Instance.new("ViewportFrame")
	view.BackgroundTransparency = 1
	view.Position = UDim2.fromOffset(6, 6)
	view.Size = UDim2.new(1, -12, 0, height)
	view.Ambient = Color3.fromRGB(150, 145, 135)
	view.LightColor = Color3.fromRGB(255, 240, 215)
	view.LightDirection = Vector3.new(0.6, -1, 0.7)
	view.Parent = parent
	local copy = source:Clone()
	copy:PivotTo(CFrame.identity)
	for _, mesh in copy:GetDescendants() do
		-- ViewportFrames don't draw SurfaceAppearances, but they do draw the plain texture. Game scripts can't read
		-- it from the SurfaceAppearance, so tools/import_tank_kit.luau leaves it in an attribute.
		local texture = mesh:GetAttribute("Texture")
		if texture and mesh:IsA("MeshPart") then
			mesh.TextureID = texture
			mesh:ClearAllChildren()
		end
	end
	copy.Parent = view
	local box, size = copy:GetBoundingBox()
	local camera = Instance.new("Camera")
	camera.FieldOfView = 25
	camera.Parent = view
	-- From the front right and a bit above. The card is wider than high, so the height decides the distance.
	local distance = math.max(size.Y, size.Magnitude * 0.62) / 2 / math.tan(math.rad(12.5))
	camera.CFrame = CFrame.lookAt(box.Position + Vector3.new(0.75, 0.45, -0.8).Unit * distance, box.Position)
	view.CurrentCamera = camera
end
