package updater

import (
	"os"
	"path/filepath"
	"testing"

	"rimworld-mods/internal/config"
	"rimworld-mods/internal/core/workspace"
)

// Uses a git source because an already-cached clone is checked without network access.
func TestUpdateWorkspaceAboutXMLRequirement(t *testing.T) {
	tests := []struct {
		driver      string
		wantUpdated int
	}{
		{driver: "rimworld", wantUpdated: 1},
		{driver: "hd2", wantUpdated: 0},
		{driver: "generic", wantUpdated: 0},
	}

	for _, tt := range tests {
		t.Run(tt.driver, func(t *testing.T) {
			dir := t.TempDir()
			if err := os.MkdirAll(filepath.Join(dir, "vendor", "loader", ".git"), 0o755); err != nil {
				t.Fatal(err)
			}
			manifestPath := filepath.Join(dir, "mods.yaml")
			content := "mods:\n  loader:\n    source: git\n    url: https://example.invalid/loader.git\n"
			if err := os.WriteFile(manifestPath, []byte(content), 0o644); err != nil {
				t.Fatal(err)
			}

			ws := &workspace.Workspace{
				Spec:         &workspace.GameSpec{Driver: tt.driver},
				ManifestPath: manifestPath,
				LockfilePath: filepath.Join(dir, "mods.lock.yaml"),
				VendorDir:    filepath.Join(dir, "vendor"),
			}

			summary, err := UpdateWorkspace(&config.Environment{}, ws, "", true)
			if err != nil {
				t.Fatal(err)
			}
			if got := len(summary.Updated); got != tt.wantUpdated {
				t.Errorf("updated = %d, want %d", got, tt.wantUpdated)
			}
		})
	}
}
