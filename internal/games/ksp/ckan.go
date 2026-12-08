package ksp

import (
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"sort"
	"strings"

	"rimworld-mods/internal/core/workspace"
)

// CKANMetapackage represents a CKAN .ckan JSON metapackage (e.g. modpack.ckan or installed-default.ckan).
type CKANMetapackage struct {
	SpecVersion string           `json:"spec_version,omitempty"`
	Identifier  string           `json:"identifier,omitempty"`
	Name        string           `json:"name,omitempty"`
	Kind        string           `json:"kind,omitempty"`
	Version     string           `json:"version,omitempty"`
	Depends     []CKANDependency `json:"depends,omitempty"`
}

// CKANDependency represents a single mod entry in a CKAN metapackage's depends list.
type CKANDependency struct {
	Name       string `json:"name"`
	Version    string `json:"version,omitempty"`
	MinVersion string `json:"min_version,omitempty"`
	MaxVersion string `json:"max_version,omitempty"`
}

// VersionDrift represents a mod installed at a different version than pinned in the metapackage.
type VersionDrift struct {
	Name             string
	DesiredVersion   string
	InstalledVersion string
}

// CKANDiff summarizes the difference between a desired metapackage and currently installed CKAN mods.
type CKANDiff struct {
	ToInstall    []CKANDependency
	ToRemove     []CKANDependency
	VersionDrift []VersionDrift
	UpToDate     []CKANDependency
}

// HasChanges returns true if any CKAN installs, removals, or version reconciliations are needed.
func (d *CKANDiff) HasChanges() bool {
	if d == nil {
		return false
	}
	return len(d.ToInstall) > 0 || len(d.ToRemove) > 0 || len(d.VersionDrift) > 0
}

// CommandRunner abstracts external CLI invocation (primarily `ckan`) for testability.
type CommandRunner interface {
	LookPath(file string) (string, error)
	Run(name string, args ...string) error
	Output(name string, args ...string) ([]byte, error)
}

type execRunner struct{}

func (execRunner) LookPath(file string) (string, error) {
	return exec.LookPath(file)
}

func (execRunner) Run(name string, args ...string) error {
	cmd := exec.Command(name, args...)
	cmd.Stdout = os.Stdout
	cmd.Stderr = os.Stderr
	return cmd.Run()
}

func (execRunner) Output(name string, args ...string) ([]byte, error) {
	cmd := exec.Command(name, args...)
	return cmd.CombinedOutput()
}

// LoadMetapackage reads and unmarshals a CKAN .ckan JSON file.
func LoadMetapackage(path string) (*CKANMetapackage, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var mp CKANMetapackage
	if err := json.Unmarshal(data, &mp); err != nil {
		return nil, fmt.Errorf("failed parsing CKAN metapackage %s: %w", path, err)
	}
	return &mp, nil
}

// DiffMetapackages computes the deterministic delta between desired and installed CKAN metapackages.
func DiffMetapackages(desired, installed *CKANMetapackage) *CKANDiff {
	diff := &CKANDiff{}

	desiredMap := make(map[string]CKANDependency)
	if desired != nil {
		for _, dep := range desired.Depends {
			name := strings.TrimSpace(dep.Name)
			if name == "" {
				continue
			}
			dep.Name = name
			desiredMap[name] = dep
		}
	}

	installedMap := make(map[string]CKANDependency)
	if installed != nil {
		for _, dep := range installed.Depends {
			name := strings.TrimSpace(dep.Name)
			if name == "" {
				continue
			}
			dep.Name = name
			installedMap[name] = dep
		}
	}

	var desiredNames []string
	for name := range desiredMap {
		desiredNames = append(desiredNames, name)
	}
	sort.Strings(desiredNames)

	for _, name := range desiredNames {
		want := desiredMap[name]
		got, ok := installedMap[name]
		if !ok {
			diff.ToInstall = append(diff.ToInstall, want)
			continue
		}
		if want.Version != "" && got.Version != "" && want.Version != got.Version {
			diff.VersionDrift = append(diff.VersionDrift, VersionDrift{
				Name:             name,
				DesiredVersion:   want.Version,
				InstalledVersion: got.Version,
			})
			continue
		}
		diff.UpToDate = append(diff.UpToDate, want)
	}

	var installedNames []string
	for name := range installedMap {
		installedNames = append(installedNames, name)
	}
	sort.Strings(installedNames)

	for _, name := range installedNames {
		if _, ok := desiredMap[name]; !ok {
			diff.ToRemove = append(diff.ToRemove, installedMap[name])
		}
	}

	return diff
}

// ResolveCKANBinary returns the configured CKAN executable name/path, defaulting to "ckan".
func ResolveCKANBinary(ws *workspace.Workspace) string {
	if ws != nil && ws.Spec != nil && ws.Spec.CKAN != nil && strings.TrimSpace(ws.Spec.CKAN.Binary) != "" {
		return strings.TrimSpace(ws.Spec.CKAN.Binary)
	}
	return "ckan"
}

// ResolveMetapackagePath returns the absolute path to the workspace's tracked .ckan metapackage.
func ResolveMetapackagePath(ws *workspace.Workspace) string {
	if ws == nil {
		return ""
	}
	rel := filepath.Join("manifests", "modpack.ckan")
	if ws.Spec != nil && ws.Spec.CKAN != nil && strings.TrimSpace(ws.Spec.CKAN.Metapackage) != "" {
		cfgPath := strings.TrimSpace(ws.Spec.CKAN.Metapackage)
		if filepath.IsAbs(cfgPath) {
			return cfgPath
		}
		rel = cfgPath
	}
	return filepath.Join(ws.RootDir, rel)
}

// InstalledMetapackagePath returns the CKAN installed metapackage path inside a KSP game directory.
// It prefers installed-modr-ksp.ckan (matching ckanInstanceName), then falls back to
// installed-default.ckan or any installed-*.ckan file in <gameDir>/CKAN/.
func InstalledMetapackagePath(gameDir string) string {
	if gameDir == "" {
		return ""
	}
	ckanDir := filepath.Join(gameDir, "CKAN")
	preferred := filepath.Join(ckanDir, "installed-"+ckanInstanceName+".ckan")
	if _, err := os.Stat(preferred); err == nil {
		return preferred
	}
	fallback := filepath.Join(ckanDir, "installed-default.ckan")
	if _, err := os.Stat(fallback); err == nil {
		return fallback
	}
	if matches, err := filepath.Glob(filepath.Join(ckanDir, "installed-*.ckan")); err == nil && len(matches) > 0 {
		sort.Strings(matches)
		return matches[0]
	}
	return preferred
}

// NoRecommends returns whether CKAN installs should pass --no-recommends (defaults to true).
func NoRecommends(ws *workspace.Workspace) bool {
	if ws != nil && ws.Spec != nil && ws.Spec.CKAN != nil && ws.Spec.CKAN.NoRecommends != nil {
		return *ws.Spec.CKAN.NoRecommends
	}
	return true
}

// CompatVersions returns configured CKAN compatible KSP versions.
func CompatVersions(ws *workspace.Workspace) []string {
	if ws != nil && ws.Spec != nil && ws.Spec.CKAN != nil {
		return ws.Spec.CKAN.CompatVersions
	}
	return nil
}
