#!/bin/sh
# usage: tools/tests/run.sh [path to luau binary]
# Inlines Destruction.luau, because the command line require() cannot resolve script.Parent.
cd "$(dirname "$0")/../.." && t=tools/tests/.run.luau
{ echo 'local function LOAD_DESTRUCTION(env) local game, Vector3, CFrame, Instance, Enum, task, workspace = env.game, env.Vector3, env.CFrame, env.Instance, env.Enum, env.task, env.workspace'
  sed -e 's/require(script.Parent.Support)/require("..\/..\/game\/Support")/' -e 's/require(script.Parent.DesertCatalog)/require("..\/..\/game\/DesertCatalog")/' -e 's/: Model?//; s/: BasePart//; s/: CFrame//g' game/Destruction.luau
  echo 'end'; echo 'local function LOAD_MAPBUILDER(env, D) local CFrame, Vector3, Instance, Enum, task, workspace = env.CFrame, env.Vector3, env.Instance, env.Enum, env.task, env.workspace'
  sed -e 's/require(script.Parent.Destruction)/D/' -e 's/require(script.Parent.DesertMap)/require("..\/..\/game\/DesertMap")/' -e 's/: CFrame//g; s/: Instance//g; s/: Folder//; s/: Model?//' game/MapBuilder.luau; echo 'end'; grep -v '^for k, v in env do getfenv' tools/tests/destruction_test.luau; } > $t
"${1:-luau}" $t; r=$?; rm -f $t; exit $r
