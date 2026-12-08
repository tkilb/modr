package ksp

import (
	"os"
	"path/filepath"
	"testing"
)

func TestDiffMetapackages(t *testing.T) {
	tests := []struct {
		name         string
		desired      *CKANMetapackage
		installed    *CKANMetapackage
		wantInstall  int
		wantRemove   int
		wantDrift    int
		wantUpToDate int
		wantChanges  bool
	}{
		{
			name: "fresh install with nil installed",
			desired: &CKANMetapackage{
				Depends: []CKANDependency{
					{Name: "ModuleManager", Version: "4.2.3"},
					{Name: "Parallax"},
				},
			},
			installed:    nil,
			wantInstall:  2,
			wantRemove:   0,
			wantDrift:    0,
			wantUpToDate: 0,
			wantChanges:  true,
		},
		{
			name: "fully synced",
			desired: &CKANMetapackage{
				Depends: []CKANDependency{
					{Name: "ModuleManager", Version: "4.2.3"},
					{Name: "Parallax"},
				},
			},
			installed: &CKANMetapackage{
				Depends: []CKANDependency{
					{Name: "ModuleManager", Version: "4.2.3"},
					{Name: "Parallax", Version: "2.0.8"},
				},
			},
			wantInstall:  0,
			wantRemove:   0,
			wantDrift:    0,
			wantUpToDate: 2,
			wantChanges:  false,
		},
		{
			name: "mixed install remove and version drift",
			desired: &CKANMetapackage{
				Depends: []CKANDependency{
					{Name: "ModuleManager", Version: "4.2.3"},
					{Name: "Scatterer", Version: "3:v0.0878"},
					{Name: "Kopernicus"},
				},
			},
			installed: &CKANMetapackage{
				Depends: []CKANDependency{
					{Name: "ModuleManager", Version: "4.2.3"},
					{Name: "Scatterer", Version: "3:v0.0838"},
					{Name: "OldMod", Version: "1.0"},
				},
			},
			wantInstall:  1, // Kopernicus
			wantRemove:   1, // OldMod
			wantDrift:    1, // Scatterer
			wantUpToDate: 1, // ModuleManager
			wantChanges:  true,
		},
	}

	for _, tc := range tests {
		t.Run(tc.name, func(t *testing.T) {
			got := DiffMetapackages(tc.desired, tc.installed)
			if len(got.ToInstall) != tc.wantInstall {
				t.Errorf("ToInstall = %d, want %d", len(got.ToInstall), tc.wantInstall)
			}
			if len(got.ToRemove) != tc.wantRemove {
				t.Errorf("ToRemove = %d, want %d", len(got.ToRemove), tc.wantRemove)
			}
			if len(got.VersionDrift) != tc.wantDrift {
				t.Errorf("VersionDrift = %d, want %d", len(got.VersionDrift), tc.wantDrift)
			}
			if len(got.UpToDate) != tc.wantUpToDate {
				t.Errorf("UpToDate = %d, want %d", len(got.UpToDate), tc.wantUpToDate)
			}
			if got.HasChanges() != tc.wantChanges {
				t.Errorf("HasChanges() = %v, want %v", got.HasChanges(), tc.wantChanges)
			}
		})
	}
}

func TestLoadMetapackage(t *testing.T) {
	tmp := t.TempDir()
	validPath := filepath.Join(tmp, "modpack.ckan")
	content := `{
		"spec_version": "v1.16",
		"identifier": "installed-default",
		"kind": "metapackage",
		"depends": [
			{"name": "ModuleManager", "version": "4.2.3"},
			{"name": "KerbalEngineerRedux"}
		]
	}`
	if err := os.WriteFile(validPath, []byte(content), 0644); err != nil {
		t.Fatal(err)
	}

	mp, err := LoadMetapackage(validPath)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(mp.Depends) != 2 {
		t.Fatalf("expected 2 depends, got %d", len(mp.Depends))
	}
	if mp.Depends[0].Name != "ModuleManager" || mp.Depends[0].Version != "4.2.3" {
		t.Errorf("unexpected first dependency: %+v", mp.Depends[0])
	}

	if _, err := LoadMetapackage(filepath.Join(tmp, "missing.ckan")); !os.IsNotExist(err) {
		t.Errorf("expected os.ErrNotExist for missing file, got %v", err)
	}
}
