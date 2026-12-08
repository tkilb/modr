package ksp

import (
	"errors"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"rimworld-mods/internal/config"
	"rimworld-mods/internal/core/workspace"
	"rimworld-mods/internal/games"
	"rimworld-mods/internal/linker"
	"rimworld-mods/internal/manifest"
)

type fakeRunner struct {
	lookPathErr error
	outputResp  string
	calls       [][]string
}

func (f *fakeRunner) LookPath(file string) (string, error) {
	if f.lookPathErr != nil {
		return "", f.lookPathErr
	}
	return "/usr/bin/" + file, nil
}

func (f *fakeRunner) Run(name string, args ...string) error {
	f.calls = append(f.calls, append([]string{name}, args...))
	return nil
}

func (f *fakeRunner) Output(name string, args ...string) ([]byte, error) {
	f.calls = append(f.calls, append([]string{name}, args...))
	return []byte(f.outputResp), nil
}

func boolPtr(b bool) *bool { return &b }

func TestKSPDriver_ResolvePaths(t *testing.T) {
	drv := NewDriver(&fakeRunner{})
	ws := &workspace.Workspace{
		GameName: "kerbal-space-program",
		Spec: &workspace.GameSpec{
			Name:           "ksp",
			Driver:         "ksp",
			AllowSteamDeck: boolPtr(false),
			Paths: map[string]map[string]string{
				"desktop": {
					"game_dir": "/mnt/gaming/KSP",
					"mods_dir": "/mnt/gaming/KSP/GameData",
				},
			},
		},
	}

	// Desktop resolves cleanly
	paths, err := drv.ResolvePaths(&config.Environment{Machine: "linux-box"}, ws)
	if err != nil {
		t.Fatalf("unexpected error on desktop: %v", err)
	}
	if paths.GameDir != "/mnt/gaming/KSP" || paths.ModsDir != "/mnt/gaming/KSP/GameData" {
		t.Errorf("unexpected paths: %+v", paths)
	}

	// Steam Deck is blocked
	if _, err := drv.ResolvePaths(&config.Environment{Machine: "steam-deck"}, ws); err == nil {
		t.Fatalf("expected error on steam-deck, got nil")
	}

	// Laptop (linux-book) is rejected when only desktop is configured
	if _, err := drv.ResolvePaths(&config.Environment{Machine: "linux-book"}, ws); err == nil {
		t.Fatalf("expected error on linux-book without laptop path, got nil")
	}
}

func TestKSPDriver_PreApply_ReconcilesCKAN(t *testing.T) {
	tmp := t.TempDir()
	wsRoot := filepath.Join(tmp, "ws")
	gameDir := filepath.Join(tmp, "game")
	gameDataDir := filepath.Join(gameDir, "GameData")
	_ = os.MkdirAll(filepath.Join(wsRoot, "manifests"), 0755)
	_ = os.MkdirAll(filepath.Join(gameDir, "CKAN"), 0755)
	_ = os.MkdirAll(gameDataDir, 0755)

	desiredJSON := `{"kind":"metapackage","depends":[{"name":"ModuleManager","version":"4.2.3"},{"name":"Parallax"}]}`
	installedJSON := `{"kind":"metapackage","depends":[{"name":"ModuleManager","version":"4.2.3"},{"name":"OldMod"}]}`
	_ = os.WriteFile(filepath.Join(wsRoot, "manifests", "modpack.ckan"), []byte(desiredJSON), 0644)
	_ = os.WriteFile(filepath.Join(gameDir, "CKAN", "installed-default.ckan"), []byte(installedJSON), 0644)

	ws := &workspace.Workspace{
		GameName: "kerbal-space-program",
		RootDir:  wsRoot,
		Spec: &workspace.GameSpec{
			Name:           "ksp",
			Driver:         "ksp",
			AllowSteamDeck: boolPtr(false),
			CKAN: &workspace.CKANSpec{
				CompatVersions: []string{"1.12", "1.11"},
			},
			Paths: map[string]map[string]string{
				"desktop": {"game_dir": gameDir, "mods_dir": gameDataDir},
			},
		},
	}
	env := &config.Environment{Machine: "linux-box"}

	// Dry-run should not invoke Run even if ckan is missing
	missingRunner := &fakeRunner{lookPathErr: errors.New("not found")}
	dryDrv := NewDriver(missingRunner)
	if err := dryDrv.PreApply(env, ws, &manifest.Manifest{}, true); err != nil {
		t.Fatalf("dry-run PreApply should succeed when ckan missing: %v", err)
	}
	if len(missingRunner.calls) != 0 {
		t.Errorf("expected 0 CLI calls in dry-run, got %d", len(missingRunner.calls))
	}

	// Real apply invokes instance add/default, compat set, remove OldMod, update, install -c
	runner := &fakeRunner{outputResp: ""}
	drv := NewDriver(runner)
	if err := drv.PreApply(env, ws, &manifest.Manifest{}, false); err != nil {
		t.Fatalf("PreApply failed: %v", err)
	}
	if !drv.lastApplyMutated {
		t.Errorf("expected lastApplyMutated=true after CKAN changes")
	}

	var joined []string
	for _, c := range runner.calls {
		joined = append(joined, strings.Join(c, " "))
	}
	all := strings.Join(joined, "\n")
	for _, want := range []string{
		"ckan instance add modr-ksp " + gameDir,
		"ckan instance default modr-ksp",
		"ckan compat set 1.12 1.11",
		"ckan remove --headless OldMod",
		"ckan update --headless",
		"ckan install --headless --no-recommends -c " + filepath.Join(wsRoot, "manifests", "modpack.ckan"),
	} {
		if !strings.Contains(all, want) {
			t.Errorf("expected command %q in calls:\n%s", want, all)
		}
	}
}

func TestKSPDriver_DeployLinks_ProtectsBaseAndCKAN(t *testing.T) {
	tmp := t.TempDir()
	wsRoot := filepath.Join(tmp, "ws")
	vendorDir := filepath.Join(wsRoot, "mods", "vendor")
	customDir := filepath.Join(wsRoot, "mods", "custom")
	forkedDir := filepath.Join(wsRoot, "mods", "forked")
	gameDir := filepath.Join(tmp, "game")
	gameDataDir := filepath.Join(gameDir, "GameData")

	// Protected base dirs & CKAN-managed dir
	for _, d := range []string{"Squad", "SquadExpansion", "CKAN", "CKANManagedMod"} {
		_ = os.MkdirAll(filepath.Join(gameDataDir, d), 0755)
	}
	// ModuleManager cache files
	_ = os.WriteFile(filepath.Join(gameDataDir, "ModuleManager.ConfigCache"), []byte("cache"), 0644)
	_ = os.WriteFile(filepath.Join(gameDataDir, "ModuleManager.ConfigSHA"), []byte("sha"), 0644)

	// Overlay 1: Nested GameData/ mod (like Volumetric Clouds)
	_ = os.MkdirAll(filepath.Join(vendorDir, "volumetric-clouds", "GameData", "EnvironmentalVisualEnhancements"), 0755)
	_ = os.MkdirAll(filepath.Join(vendorDir, "volumetric-clouds", "GameData", "StockVolumetricClouds"), 0755)

	// Overlay 2: Flat custom mod
	_ = os.MkdirAll(filepath.Join(customDir, "my-mm-patches"), 0755)

	// Stale symlink from an earlier overlay in our workspace
	_ = os.MkdirAll(filepath.Join(customDir, "removed-mod"), 0755)
	_ = os.Symlink(filepath.Join(customDir, "removed-mod"), filepath.Join(gameDataDir, "removed-mod"))
	_ = os.RemoveAll(filepath.Join(customDir, "removed-mod"))

	// External symlink NOT pointing into our workspace (must not be touched)
	extTarget := filepath.Join(tmp, "external-dir")
	_ = os.MkdirAll(extTarget, 0755)
	_ = os.Symlink(extTarget, filepath.Join(gameDataDir, "ExternalMod"))

	// Conflicting overlay targeting an existing non-symlink CKAN-managed dir
	_ = os.MkdirAll(filepath.Join(vendorDir, "CKANManagedMod"), 0755)

	ws := &workspace.Workspace{
		GameName:  "kerbal-space-program",
		RootDir:   wsRoot,
		VendorDir: vendorDir,
		CustomDir: customDir,
		ForkedDir: forkedDir,
		Spec: &workspace.GameSpec{
			Name:           "ksp",
			Driver:         "ksp",
			AllowSteamDeck: boolPtr(false),
			Paths: map[string]map[string]string{
				"desktop": {"game_dir": gameDir, "mods_dir": gameDataDir},
			},
		},
	}

	mf := &manifest.Manifest{
		Mods: map[string]manifest.ModEntry{
			"volumetric-clouds": {Source: "manual", Enabled: boolPtr(true)},
			"CKANManagedMod":    {Source: "manual", Enabled: boolPtr(true)},
		},
	}

	env := &config.Environment{Machine: "linux-box"}
	paths := &games.GamePaths{GameDir: gameDir, ModsDir: gameDataDir}
	drv := NewDriver(&fakeRunner{})

	results, err := drv.DeployLinks(env, ws, mf, paths, false)
	if err != nil {
		t.Fatalf("DeployLinks failed: %v", err)
	}

	// Protected & CKAN-managed dirs must remain intact as real directories
	for _, d := range []string{"Squad", "SquadExpansion", "CKAN", "CKANManagedMod"} {
		fi, err := os.Lstat(filepath.Join(gameDataDir, d))
		if err != nil {
			t.Fatalf("protected/CKAN dir %s was removed: %v", d, err)
		}
		if (fi.Mode() & os.ModeSymlink) != 0 {
			t.Errorf("protected/CKAN dir %s was replaced with a symlink", d)
		}
	}

	// External symlink must remain untouched
	if _, err := os.Lstat(filepath.Join(gameDataDir, "ExternalMod")); err != nil {
		t.Errorf("external symlink was unexpectedly removed: %v", err)
	}

	// Stale workspace symlink must be removed
	if _, err := os.Lstat(filepath.Join(gameDataDir, "removed-mod")); !os.IsNotExist(err) {
		t.Errorf("stale workspace symlink should have been removed")
	}

	// Nested GameData children & flat custom mod must be linked
	for _, linked := range []string{"EnvironmentalVisualEnhancements", "StockVolumetricClouds", "my-mm-patches"} {
		fi, err := os.Lstat(filepath.Join(gameDataDir, linked))
		if err != nil {
			t.Fatalf("expected symlink %s to exist: %v", linked, err)
		}
		if (fi.Mode() & os.ModeSymlink) == 0 {
			t.Errorf("expected %s to be a symlink", linked)
		}
	}

	// Conflicting CKANManagedMod should report StatusError
	foundConflictErr := false
	for _, r := range results {
		if r.ModID == "CKANManagedMod" && r.Status == linker.StatusError {
			foundConflictErr = true
		}
	}
	if !foundConflictErr {
		t.Errorf("expected StatusError for conflicting non-symlink CKANManagedMod")
	}

	// PostApply should clear ModuleManager cache files since DeployLinks mutated GameData
	if _, err := drv.PostApply(env, ws, mf, false); err != nil {
		t.Fatalf("PostApply failed: %v", err)
	}
	for _, cacheFile := range []string{"ModuleManager.ConfigCache", "ModuleManager.ConfigSHA"} {
		if _, err := os.Stat(filepath.Join(gameDataDir, cacheFile)); !os.IsNotExist(err) {
			t.Errorf("expected %s to be cleared by PostApply", cacheFile)
		}
	}
}
