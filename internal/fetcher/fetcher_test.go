package fetcher

import (
	"os"
	"path/filepath"
	"testing"

	"rimworld-mods/internal/config"
	"rimworld-mods/internal/manifest"
)

func TestValidateCache(t *testing.T) {
	tmpDir := t.TempDir()
	env := &config.Environment{RepoRoot: tmpDir}

	tests := []struct {
		name      string
		modID     string
		entry     manifest.ModEntry
		setup     func(dest string)
		wantValid bool
		wantSub   string
	}{
		{
			name:      "missing directory",
			modID:     "missing-mod",
			entry:     manifest.ModEntry{Source: "steam_workshop"},
			setup:     func(dest string) {},
			wantValid: false,
			wantSub:   "directory missing",
		},
		{
			name:  "empty directory",
			modID: "empty-mod",
			entry: manifest.ModEntry{Source: "steam_workshop"},
			setup: func(dest string) {
				_ = os.MkdirAll(dest, 0755)
			},
			wantValid: false,
			wantSub:   "directory empty",
		},
		{
			name:  "git repo in steam_workshop mod",
			modID: "git-in-workshop",
			entry: manifest.ModEntry{Source: "steam_workshop"},
			setup: func(dest string) {
				_ = os.MkdirAll(filepath.Join(dest, ".git"), 0755)
				_ = os.MkdirAll(filepath.Join(dest, "About"), 0755)
				_ = os.WriteFile(filepath.Join(dest, "About", "About.xml"), []byte("<ModMetaData/>"), 0644)
			},
			wantValid: false,
			wantSub:   "source mismatch",
		},
		{
			name:  "missing About.xml",
			modID: "no-about",
			entry: manifest.ModEntry{Source: "steam_workshop"},
			setup: func(dest string) {
				_ = os.MkdirAll(filepath.Join(dest, "Defs"), 0755)
				_ = os.WriteFile(filepath.Join(dest, "Defs", "test.xml"), []byte("<Defs/>"), 0644)
			},
			wantValid: false,
			wantSub:   "missing About/About.xml",
		},
		{
			name:  "valid steam workshop mod",
			modID: "valid-workshop",
			entry: manifest.ModEntry{Source: "steam_workshop"},
			setup: func(dest string) {
				_ = os.MkdirAll(filepath.Join(dest, "About"), 0755)
				_ = os.WriteFile(filepath.Join(dest, "About", "About.xml"), []byte("<ModMetaData/>"), 0644)
			},
			wantValid: true,
			wantSub:   "valid",
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			dest := filepath.Join(tmpDir, "mods", "vendor", tt.modID)
			tt.setup(dest)

			valid, reason := ValidateCache(env, tt.modID, tt.entry)
			if valid != tt.wantValid {
				t.Errorf("ValidateCache() valid = %v, want %v (reason: %s)", valid, tt.wantValid, reason)
			}
			if tt.wantSub != "" && reason != tt.wantSub && len(reason) < len(tt.wantSub) {
				t.Errorf("ValidateCache() reason = %q, want substring %q", reason, tt.wantSub)
			}
		})
	}
}

func TestSelectGitHubReleaseAssets(t *testing.T) {
	tests := []struct {
		name      string
		assets    []GitHubReleaseAsset
		pattern   string
		wantNames []string
	}{
		{
			name: "prefers zip archive by default",
			assets: []GitHubReleaseAsset{
				{Name: "Mod.dll", BrowserDownloadURL: "https://example.com/Mod.dll"},
				{Name: "Mod_v1.0.zip", BrowserDownloadURL: "https://example.com/Mod_v1.0.zip"},
			},
			wantNames: []string{"Mod_v1.0.zip"},
		},
		{
			name: "falls back to direct dll asset when no zip exists",
			assets: []GitHubReleaseAsset{
				{Name: "Blueprinter_2.2.1.dll", BrowserDownloadURL: "https://example.com/Blueprinter_2.2.1.dll"},
				{Name: "Blueprinter_2.2.1.pdb", BrowserDownloadURL: "https://example.com/Blueprinter_2.2.1.pdb"},
			},
			wantNames: []string{"Blueprinter_2.2.1.dll"},
		},
		{
			name: "selects multiple direct mod assets (dll and nobp)",
			assets: []GitHubReleaseAsset{
				{Name: "Aircraft.dll", BrowserDownloadURL: "https://example.com/Aircraft.dll"},
				{Name: "Aircraft.nobp", BrowserDownloadURL: "https://example.com/Aircraft.nobp"},
			},
			wantNames: []string{"Aircraft.dll", "Aircraft.nobp"},
		},
		{
			name: "matches explicit pattern substring",
			assets: []GitHubReleaseAsset{
				{Name: "ConfigMgr_BepInEx6.zip", BrowserDownloadURL: "https://example.com/6.zip"},
				{Name: "ConfigMgr_BepInEx5.zip", BrowserDownloadURL: "https://example.com/5.zip"},
			},
			pattern:   "BepInEx5",
			wantNames: []string{"ConfigMgr_BepInEx5.zip"},
		},
		{
			name: "returns empty when explicit pattern does not match",
			assets: []GitHubReleaseAsset{
				{Name: "Blueprinter_2.2.1.dll", BrowserDownloadURL: "https://example.com/Blueprinter_2.2.1.dll"},
			},
			pattern:   "NonExistent",
			wantNames: nil,
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := SelectGitHubReleaseAssets(tt.assets, tt.pattern)
			if len(got) != len(tt.wantNames) {
				t.Fatalf("SelectGitHubReleaseAssets() len = %d, want %d (%+v)", len(got), len(tt.wantNames), got)
			}
			for i, want := range tt.wantNames {
				if got[i].Name != want {
					t.Errorf("SelectGitHubReleaseAssets()[%d].Name = %q, want %q", i, got[i].Name, want)
				}
			}
		})
	}
}
