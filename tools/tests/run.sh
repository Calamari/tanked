#!/bin/sh
# usage: tools/tests/run.sh [path to luau binary]
# Inlines Destruction.luau, because the command line require() cannot resolve script.Parent.
cd "$(dirname "$0")/../.." && t=tools/tests/.run.luau
{ echo 'local function LOAD_DESTRUCTION(env) local game, Vector3, CFrame, Instance, Enum, task, workspace = env.game, env.Vector3, env.CFrame, env.Instance, env.Enum, env.task, env.workspace'
  sed -e 's/require(script.Parent.Support)/require("..\/..\/game\/Support")/' -e 's/require(script.Parent.\(Desert\|Village\)Catalog)/require("..\/..\/game\/\1Catalog")/' -e 's/: Model?//; s/: BasePart//; s/: CFrame//g' game/Destruction.luau
  echo 'end'; echo 'local function LOAD_MAPBUILDER(env, D) local CFrame, Vector3, Instance, Enum, task, workspace, Color3, Region3 = env.CFrame, env.Vector3, env.Instance, env.Enum, env.task, env.workspace, env.Color3, env.Region3'
  sed -e 's/require(script.Parent.Destruction)/D/' -e 's/require(script.Parent.\(Desert\|Village\)Map)/require("..\/..\/game\/\1Map")/' -e 's/: CFrame//g; s/: Instance//g; s/: Folder//; s/: Model?//' game/MapBuilder.luau; echo 'end'; grep -v '^for k, v in env do getfenv' tools/tests/destruction_test.luau; } > $t
# one process per kit
for k in Desert Village; do "${1:-luau}" $t -a $k > $t.$k 2>&1 & done; wait
r=0; for k in Desert Village; do echo "== $k"; cat $t.$k; grep -q "ALL PASSED" $t.$k || r=1; rm -f $t.$k; done; rm -f $t; exit $r
