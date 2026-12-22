package manifest

import (
	"os"
	"sort"
	"strings"

	"gopkg.in/yaml.v3"
)

// Manifest represents the structure of manifests/mods.yaml.
type Manifest struct {
	Version int                   `yaml:"version"`
	DLCs    map[string]DLCSetting `yaml:"dlcs"`
	Mods    map[string]ModEntry   `yaml:"mods"`
}

// DLCSetting represents configuration for an official expansion.
type DLCSetting struct {
	Enabled bool
}

// UnmarshalYAML supports both scalar booleans and mapping objects.
func (d *DLCSetting) UnmarshalYAML(value *yaml.Node) error {
	if value.Kind == yaml.ScalarNode {
		var b bool
		if err := value.Decode(&b); err != nil {
			return err
		}
		d.Enabled = b
		return nil
	}
	if value.Kind == yaml.MappingNode {
		var m struct {
			Enabled *bool `yaml:"enabled"`
		}
		if err := value.Decode(&m); err != nil {
			return err
		}
		if m.Enabled != nil {
			d.Enabled = *m.Enabled
		} else {
			d.Enabled = true
		}
		return nil
	}
	return nil
}

// IsDLCEnabled checks if a DLC is enabled in the manifest.
func (m *Manifest) IsDLCEnabled(dlc string) bool {
	if m.DLCs == nil {
		return true
	}
	norm := strings.ToLower(dlc)
	short := strings.TrimPrefix(norm, "ludeon.rimworld.")

	if setting, ok := m.DLCs[short]; ok {
		return setting.Enabled
	}
	if setting, ok := m.DLCs[norm]; ok {
		return setting.Enabled
	}
	return true
}

// ModEntry represents an individual mod declared in mods.yaml.
type ModEntry struct {
	Name        string   `yaml:"name,omitempty"`
	Source      string   `yaml:"source,omitempty"`
	WorkshopID  string   `yaml:"workshop_id,omitempty"`
	PackageID   string   `yaml:"package_id,omitempty"`
	Enabled     *bool    `yaml:"enabled,omitempty"`
	Description string   `yaml:"description,omitempty"`
	OrderAfter  []string `yaml:"order_after,omitempty"`
	OrderBefore []string `yaml:"order_before,omitempty"`
	Priority    int      `yaml:"priority,omitempty"`
	Trailing    bool     `yaml:"trailing,omitempty"`
	Repo        string   `yaml:"repo,omitempty"`
	Tag         string   `yaml:"tag,omitempty"`
	Asset       string   `yaml:"asset,omitempty"`
	URL            string   `yaml:"url,omitempty"`
	Branch         string   `yaml:"branch,omitempty"`
	UpstreamRepo   string   `yaml:"upstream_repo,omitempty"`
	UpstreamBranch string   `yaml:"upstream_branch,omitempty"`
	UpstreamCommit string   `yaml:"upstream_commit,omitempty"`
	// MultiplayerSafe marks mods that are safe in multiplayer with players who
	// do not have them. Nil means not yet verified.
	MultiplayerSafe *bool `yaml:"multiplayer_safe,omitempty"`
}

// IsEnabled returns true if Enabled is nil or true.
func (m *ModEntry) IsEnabled() bool {
	if m.Enabled == nil {
		return true
	}
	return *m.Enabled
}

// IsCustom returns true if the mod is authored directly in mods/custom/.
func (m *ModEntry) IsCustom() bool {
	return m.Source == "custom" || m.Source == "local"
}

// IsForked returns true if the mod is a forked third-party mod in mods/forked/.
func (m *ModEntry) IsForked() bool {
	return m.Source == "fork" || m.Source == "forked"
}

// DisableMultiplayerUnsafe disables, in memory only, every mod not marked
// multiplayer_safe: true. localIDs names mods found on disk (custom or forked)
// that may have no manifest entry. It returns the sorted IDs of the mods that
// were enabled and are now excluded.
func (m *Manifest) DisableMultiplayerUnsafe(localIDs []string) []string {
	if m.Mods == nil {
		m.Mods = make(map[string]ModEntry)
	}
	for _, id := range localIDs {
		if _, ok := m.Mods[id]; !ok {
			m.Mods[id] = ModEntry{Source: "custom"}
		}
	}

	var excluded []string
	for id, entry := range m.Mods {
		if !entry.IsEnabled() || (entry.MultiplayerSafe != nil && *entry.MultiplayerSafe) {
			continue
		}
		disabled := false
		entry.Enabled = &disabled
		m.Mods[id] = entry
		excluded = append(excluded, id)
	}
	sort.Strings(excluded)
	return excluded
}

// LoadManifest reads and unmarshals the manifest at the given path.
func LoadManifest(path string) (*Manifest, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}

	var m Manifest
	if err := yaml.Unmarshal(data, &m); err != nil {
		return nil, err
	}

	if m.Mods == nil {
		m.Mods = make(map[string]ModEntry)
	}

	return &m, nil
}

// SaveManifest writes the manifest back to disk.
func (m *Manifest) Save(path string) error {
	data, err := yaml.Marshal(m)
	if err != nil {
		return err
	}
	return os.WriteFile(path, data, 0644)
}
