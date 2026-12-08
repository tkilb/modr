package games

import (
	"fmt"
	"sync"

	"rimworld-mods/internal/config"
	"rimworld-mods/internal/core/workspace"
	"rimworld-mods/internal/linker"
	"rimworld-mods/internal/manifest"
)

// GamePaths holds resolved filesystem locations for a game on the current machine
type GamePaths struct {
	GameDir   string
	ModsDir   string
	ConfigDir string
}

// ApplyResult contains post-apply metadata such as configured files and active items
type ApplyResult struct {
	ConfigPath string
	ActiveMods []string
	Warnings   []string
}

// GameDriver defines the behavior for game-specific mod management and configuration
type GameDriver interface {
	Name() string
	DisplayName() string
	ResolvePaths(env *config.Environment, ws *workspace.Workspace) (*GamePaths, error)
	PreApply(env *config.Environment, ws *workspace.Workspace, mf *manifest.Manifest, dryRun bool) error
	PostApply(env *config.Environment, ws *workspace.Workspace, mf *manifest.Manifest, dryRun bool) (*ApplyResult, error)
}

// CustomLinkDeployer allows a game driver to handle mod file deployment and symlinking
// (e.g. for games like Helldivers 2 that share base data directories and require patch index sequencing).
type CustomLinkDeployer interface {
	DeployLinks(env *config.Environment, ws *workspace.Workspace, mf *manifest.Manifest, paths *GamePaths, dryRun bool) ([]linker.LinkResult, error)
}

// StatusReporter allows a game driver to render additional game-specific status information
// during `modr status` (e.g. CKAN metapackage state for Kerbal Space Program).
type StatusReporter interface {
	PrintStatus(env *config.Environment, ws *workspace.Workspace, paths *GamePaths) error
}

// UpdateSummary summarizes driver-managed upstream updates.
type UpdateSummary struct {
	Updated   []string
	Unchanged []string
	Errors    []string
}

// CustomUpdater allows a game driver to run game-specific upstream update logic
// alongside standard manifest updates (e.g. CKAN upgrades for Kerbal Space Program).
type CustomUpdater interface {
	Update(env *config.Environment, ws *workspace.Workspace, paths *GamePaths, targetMod string, dryRun bool) (*UpdateSummary, error)
}

var (
	registryMu sync.RWMutex
	drivers    = make(map[string]GameDriver)
)

// RegisterDriver registers a driver implementation
func RegisterDriver(driver GameDriver) {
	registryMu.Lock()
	defer registryMu.Unlock()
	drivers[driver.Name()] = driver
}

// GetDriver retrieves a driver by name. Empty name defaults to generic;
// explicitly named unknown drivers fail closed instead of falling back to generic.
func GetDriver(name string) (GameDriver, error) {
	registryMu.RLock()
	defer registryMu.RUnlock()

	if name == "" {
		name = "generic"
	}
	if d, ok := drivers[name]; ok {
		return d, nil
	}

	return nil, fmt.Errorf("no driver registered for %q", name)
}
