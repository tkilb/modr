package games_test

import (
	"testing"

	"rimworld-mods/internal/config"
	"rimworld-mods/internal/core/workspace"
	"rimworld-mods/internal/games"
	_ "rimworld-mods/internal/games/generic"
	_ "rimworld-mods/internal/games/hd2"
	_ "rimworld-mods/internal/games/ksp"
	_ "rimworld-mods/internal/games/mw5"
	_ "rimworld-mods/internal/games/rimworld"
)

func TestGetDriver(t *testing.T) {
	rw, err := games.GetDriver("rimworld")
	if err != nil {
		t.Fatalf("failed to get rimworld driver: %v", err)
	}
	if rw.Name() != "rimworld" {
		t.Errorf("expected name 'rimworld', got %s", rw.Name())
	}

	gen, err := games.GetDriver("generic")
	if err != nil {
		t.Fatalf("failed to get generic driver: %v", err)
	}
	if gen.Name() != "generic" {
		t.Errorf("expected name 'generic', got %s", gen.Name())
	}

	hd, err := games.GetDriver("hd2")
	if err != nil {
		t.Fatalf("failed to get hd2 driver: %v", err)
	}
	if hd.Name() != "hd2" {
		t.Errorf("expected name 'hd2', got %s", hd.Name())
	}

	h2, err := games.GetDriver("helldivers2")
	if err != nil {
		t.Fatalf("failed to get helldivers2 driver: %v", err)
	}
	if h2.Name() != "helldivers2" {
		t.Errorf("expected name 'helldivers2', got %s", h2.Name())
	}

	kspDrv, err := games.GetDriver("ksp")
	if err != nil {
		t.Fatalf("failed to get ksp driver: %v", err)
	}
	if kspDrv.Name() != "ksp" {
		t.Errorf("expected name 'ksp', got %s", kspDrv.Name())
	}

	mw5Drv, err := games.GetDriver("mw5")
	if err != nil {
		t.Fatalf("failed to get mw5 driver: %v", err)
	}
	if mw5Drv.Name() != "mw5" {
		t.Errorf("expected name 'mw5', got %s", mw5Drv.Name())
	}

	// Empty driver name should default to generic
	defDrv, err := games.GetDriver("")
	if err != nil {
		t.Fatalf("expected empty driver name to default to generic: %v", err)
	}
	if defDrv.Name() != "generic" {
		t.Errorf("expected default to 'generic', got %s", defDrv.Name())
	}

	// Explicitly named unknown driver should fail closed
	if _, err := games.GetDriver("some_unknown_game"); err == nil {
		t.Fatalf("expected error for unregistered driver name, got nil")
	}
}

func TestGenericDriver_ResolvePaths(t *testing.T) {
	gen, err := games.GetDriver("generic")
	if err != nil {
		t.Fatal(err)
	}

	ws := &workspace.Workspace{
		GameName: "starvalor",
		Spec: &workspace.GameSpec{
			Name: "starvalor",
			Paths: map[string]map[string]string{
				"desktop": {
					"mods_dir": "/tmp/starvalor/BepInEx/plugins",
				},
			},
		},
	}

	env := &config.Environment{
		Machine: "linux-box",
	}

	paths, err := gen.ResolvePaths(env, ws)
	if err != nil {
		t.Fatalf("unexpected error resolving paths: %v", err)
	}
	if paths.ModsDir != "/tmp/starvalor/BepInEx/plugins" {
		t.Errorf("expected /tmp/starvalor/BepInEx/plugins, got %s", paths.ModsDir)
	}
}
