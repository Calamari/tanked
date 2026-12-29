--!strict
-- The tanks to shoot at, in the order they appear. Each destroyed one makes room for the next.
-- Destroying one gives research on its parts, so together they show every kind of part.
local function tank(name: string, more: { [string]: string }): { [string]: string }
	more.Base, more.Hull = "Base_" .. name, "Hull_" .. name
	return more
end

return {
	tank("A7V", {
		Turret = "Turret_A7V",
		["Hull/Gun_1"] = "Gun_Nordenfelt57",
		["Turret/Gun_1"] = "Gun_Puteaux37",
		["Hull/MG_1"] = "MG_MG08",
	}),
	tank("LKII", { Turret = "Turret_LKII", ["Turret/Gun_1"] = "Gun_Nordenfelt57", ["Hull/MG_1"] = "MG_MG08" }),
	tank("Schneider", {
		Turret = "Turret_Girod",
		["Hull/Gun_1"] = "Gun_Schneider75",
		["Turret/Gun_1"] = "Gun_Puteaux37",
		["Hull/MG_1"] = "MG_Lewis",
	}),
	tank("Whippet", { ["Hull/MG_1"] = "MG_Vickers", ["Hull/MG_2"] = "MG_Lewis", ["Hull/MG_3"] = "MG_Lewis" }),
	tank("SaintChamond", {
		Turret = "Turret_Girod",
		["Hull/Gun_1"] = "Gun_FieldGun75",
		["Turret/Gun_1"] = "Gun_Flamethrower",
		["Hull/MG_1"] = "MG_Browning",
	}),
	tank("MarkIV", {
		Turret = "Turret_Lincoln",
		SponsonL = "Sponson_MarkIVMale_L",
		SponsonR = "Sponson_MarkIVFemale_R",
		["Turret/Gun_1"] = "Gun_6pdr57",
		["SponsonL/Gun_1"] = "Gun_6pdr57",
		["Hull/MG_1"] = "MG_Vickers",
	}),
	tank("Fiat2000", {
		Turret = "Turret_Fiat2000",
		["Turret/Gun_1"] = "Gun_Fiat65",
		["Hull/MG_1"] = "MG_Fiat14",
		["Hull/MG_2"] = "MG_Fiat14",
	}),
	tank("MarkVIII", {
		SponsonL = "Sponson_MarkVIII_L",
		SponsonR = "Sponson_KWagen_R",
		["SponsonL/Gun_1"] = "Gun_Krupp77",
		["SponsonR/Gun_1"] = "Gun_TrenchMortar",
		["Hull/MG_1"] = "MG_Browning",
	}),
	tank("Char2C", {
		Turret = "Turret_Char2C",
		Turret2 = "Turret_Char2CRear",
		SponsonL = "Sponson_A7VU_L",
		SponsonR = "Sponson_A7VU_R",
		["Turret/Gun_1"] = "Gun_Krupp77",
		["Turret2/Gun_1"] = "Gun_Puteaux37",
		["Hull/MG_1"] = "MG_Schwarzlose",
	}),
	tank("Sherman", {
		Turret = "Turret_Sherman",
		["Turret/Gun_1"] = "Gun_M3_75",
		["Turret/MG_1"] = "MG_M1919",
		["Turret/Top"] = "Top_M2Browning",
		["Hull/MG_1"] = "MG_M1919",
	}),
	tank("T34", {
		Turret = "Turret_T34_85",
		["Turret/Gun_1"] = "Gun_ZiS85",
		["Turret/Top"] = "Top_DShK",
		["Hull/MG_1"] = "MG_DT",
	}),
	tank("Churchill", {
		Turret = "Turret_Churchill",
		["Turret/Gun_1"] = "Gun_QF75",
		["Turret/MG_1"] = "MG_Besa",
		["Turret/Top"] = "Top_Calliope",
		["Hull/MG_1"] = "MG_Besa",
	}),
	tank("Panther", {
		Turret = "Turret_Panther",
		["Turret/Gun_1"] = "Gun_KwK42_75",
		["Turret/MG_1"] = "MG_MG34",
		["Turret/Top"] = "Top_MG34AA",
		["Hull/MG_1"] = "MG_MG34",
	}),
	tank("KV", {
		Turret = "Turret_KV2",
		["Turret/Gun_1"] = "Gun_M10_152",
		["Turret/MG_1"] = "MG_DT",
		["Hull/MG_1"] = "MG_DT",
	}),
	tank("Tiger", {
		Turret = "Turret_Tiger",
		["Turret/Gun_1"] = "Gun_KwK36_88",
		["Turret/MG_1"] = "MG_MG34",
		["Hull/MG_1"] = "MG_MG34",
	}),
}
