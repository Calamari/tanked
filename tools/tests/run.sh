#!/bin/sh
# usage: tools/tests/run.sh [path to luau binary]
# Inlines Destruction.luau, because the command line require() cannot resolve script.Parent.
cd "$(dirname "$0")/../.." && t=tools/tests/.run.luau
{ echo 'local function LOAD_DESTRUCTION(env) local game, Vector3, CFrame, Instance, Enum, task = env.game, env.Vector3, env.CFrame, env.Instance, env.Enum, env.task'
  sed -e 's/require(script.Parent.Support)/require("..\/..\/game\/Support")/' -e 's/require(script.Parent.DesertCatalog)/require("..\/..\/game\/DesertCatalog")/' -e 's/: Model?//; s/: BasePart//' game/Destruction.luau
  echo 'end'; grep -v '^for k, v in env do getfenv' tools/tests/destruction_test.luau; } > $t
"${1:-luau}" $t; r=$?; rm -f $t; exit $r
