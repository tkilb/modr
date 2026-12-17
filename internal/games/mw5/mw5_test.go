package mw5

import (
	"encoding/binary"
	"encoding/json"
	"os"
	"path/filepath"
	"testing"
	"unicode/utf16"

	"rimworld-mods/internal/config"
	"rimworld-mods/internal/core/workspace"
	"rimworld-mods/internal/manifest"
)

func boolPtr(b bool) *bool { return &b }

func TestResolvePaths(t *testing.T) {
	drv := &MW5Driver{}
	ws := &workspace.Workspace{
		GameName: "mw5",
		Spec: &workspace.GameSpec{
			Name:           "mw5",
			Driver:         "mw5",
			AllowSteamDeck: boolPtr(false),
			Paths: map[string]map[string]string{
				"desktop": {
					"game_dir": "/mnt/gaming/SteamLibrary/steamapps/common/MechWarrior 5 Mercenaries",
					"mods_dir": "/mnt/gaming/SteamLibrary/steamapps/common/MechWarrior 5 Mercenaries/MW5Mercs/Mods",
				},
			},
		},
	}

	tests := []struct {
		name      string
		machine   string
		wantMods  string
		wantError bool
	}{
		{
			name:     "desktop resolves via linux-box alias",
			machine:  "linux-box",
			wantMods: "/mnt/gaming/SteamLibrary/steamapps/common/MechWarrior 5 Mercenaries/MW5Mercs/Mods",
		},
		{
			name:      "laptop rejected when desktop-only",
			machine:   "linux-book",
			wantError: true,
		},
		{
			name:      "steam-deck rejected when disallowed",
			machine:   "steam-deck",
			wantError: true,
		},
	}

	for _, tc := range tests {
		t.Run(tc.name, func(t *testing.T) {
			paths, err := drv.ResolvePaths(&config.Environment{Machine: tc.machine}, ws)
			if tc.wantError {
				if err == nil {
					t.Fatalf("expected error for machine %q, got nil", tc.machine)
				}
				return
			}
			if err != nil {
				t.Fatalf("unexpected error: %v", err)
			}
			if paths.ModsDir != tc.wantMods {
				t.Errorf("expected ModsDir %q, got %q", tc.wantMods, paths.ModsDir)
			}
		})
	}
}

func TestReadGameInfoVersionUTF16LE(t *testing.T) {
	tmp := t.TempDir()
	xmlContent := "<?xml version='1.0' encoding='utf-16'?>\n<Game Version=\"1.16.405\" Changelist=\"463497\" />\n"
	encoded := utf16.Encode([]rune(xmlContent))
	buf := make([]byte, 2+len(encoded)*2)
	buf[0] = 0xFF
	buf[1] = 0xFE
	for i, v := range encoded {
		binary.LittleEndian.PutUint16(buf[2+i*2:], v)
	}

	infoPath := filepath.Join(tmp, "game_info.xml")
	if err := os.WriteFile(infoPath, buf, 0644); err != nil {
		t.Fatal(err)
	}

	got := readGameInfoVersion(infoPath)
	if got != "1.16.405" {
		t.Errorf("expected version 1.16.405, got %q", got)
	}
}

func TestPostApplyGeneratesModList(t *testing.T) {
	tmp := t.TempDir()
	gameDir := filepath.Join(tmp, "MW5")
	modsDir := filepath.Join(gameDir, "MW5Mercs", "Mods")
	vendorDir := filepath.Join(tmp, "vendor")
	customDir := filepath.Join(tmp, "custom")
	forkedDir := filepath.Join(tmp, "forked")

	for _, d := range []string{modsDir, filepath.Join(vendorDir, "ModOptions"), filepath.Join(vendorDir, "NoModJson"), customDir, forkedDir} {
		if err := os.MkdirAll(d, 0755); err != nil {
			t.Fatal(err)
		}
	}
	if err := os.WriteFile(filepath.Join(vendorDir, "ModOptions", "mod.json"), []byte(`{"displayName":"Mod Options"}`), 0644); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(gameDir, "game_info.xml"), []byte(`<Game Version="1.16.405" />`), 0644); err != nil {
		t.Fatal(err)
	}

	ws := &workspace.Workspace{
		GameName:  "mw5",
		VendorDir: vendorDir,
		CustomDir: customDir,
		ForkedDir: forkedDir,
		Spec: &workspace.GameSpec{
			Name:           "mw5",
			Driver:         "mw5",
			AllowSteamDeck: boolPtr(false),
			Paths: map[string]map[string]string{
				"desktop": {
					"game_dir": gameDir,
					"mods_dir": modsDir,
				},
			},
		},
	}

	mf := &manifest.Manifest{
		Mods: map[string]manifest.ModEntry{
			"ModOptions": {Name: "Mod Options", Enabled: boolPtr(true)},
			"NoModJson":  {Name: "No Mod JSON", Enabled: boolPtr(true)},
			"Disabled":   {Name: "Disabled Mod", Enabled: boolPtr(false)},
		},
	}

	env := &config.Environment{Machine: "linux-box"}
	drv := &MW5Driver{}

	if err := drv.PreApply(env, ws, mf, false); err != nil {
		t.Fatalf("PreApply failed: %v", err)
	}

	// Dry-run must not write modlist.json
	resDry, err := drv.PostApply(env, ws, mf, true)
	if err != nil {
		t.Fatalf("PostApply dry-run failed: %v", err)
	}
	if len(resDry.ActiveMods) != 2 {
		t.Fatalf("expected 2 active mods in dry-run, got %d", len(resDry.ActiveMods))
	}
	if _, err := os.Stat(filepath.Join(modsDir, "modlist.json")); !os.IsNotExist(err) {
		t.Fatalf("dry-run should not have created modlist.json")
	}

	// Real apply writes modlist.json
	res, err := drv.PostApply(env, ws, mf, false)
	if err != nil {
		t.Fatalf("PostApply failed: %v", err)
	}
	if len(res.Warnings) != 1 {
		t.Errorf("expected 1 warning for missing mod.json, got %d: %v", len(res.Warnings), res.Warnings)
	}

	raw, err := os.ReadFile(filepath.Join(modsDir, "modlist.json"))
	if err != nil {
		t.Fatalf("failed reading generated modlist.json: %v", err)
	}
	var ml ModList
	if err := json.Unmarshal(raw, &ml); err != nil {
		t.Fatalf("invalid modlist.json: %v", err)
	}
	if ml.GameVersion != "1.16.405" {
		t.Errorf("expected gameVersion 1.16.405, got %q", ml.GameVersion)
	}
	if !ml.ModStatus["ModOptions"].Enabled || !ml.ModStatus["NoModJson"].Enabled {
		t.Errorf("expected active mods to be enabled in modlist.json, got %+v", ml.ModStatus)
	}
	if _, exists := ml.ModStatus["Disabled"]; exists {
		t.Errorf("disabled mod should not be present in modlist.json")
	}
}
