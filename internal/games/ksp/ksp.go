package ksp

import (
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"

	"rimworld-mods/internal/config"
	"rimworld-mods/internal/core/workspace"
	"rimworld-mods/internal/games"
	"rimworld-mods/internal/linker"
	"rimworld-mods/internal/manifest"
)

const (
	ckanInstanceName = "modr-ksp"
)

var (
	// protectedGameDataEntries are never modified, overwritten, or deleted by modr.
	protectedGameDataEntries = map[string]bool{
		"squad":          true,
		"squadexpansion": true,
		"ckan":           true,
	}

	// moduleManagerCacheFiles are cleared on PostApply when mods change so MM rebuilds cleanly.
	moduleManagerCacheFiles = []string{
		"ModuleManager.ConfigCache",
		"ModuleManager.ConfigSHA",
		"ModuleManager.Physics",
		"ModuleManager.TechTree",
	}
)

func init() {
	driver := NewDriver(nil)
	games.RegisterDriver(driver)
	games.RegisterDriver(&namedKSPDriver{KSPDriver: driver, name: "kerbal-space-program"})
	games.RegisterDriver(&namedKSPDriver{KSPDriver: driver, name: "kerbalspaceprogram"})
}

type namedKSPDriver struct {
	*KSPDriver
	name string
}

func (n *namedKSPDriver) Name() string {
	return n.name
}

// KSPDriver provides hybrid CKAN + overlay symlink management for Kerbal Space Program (1).
type KSPDriver struct {
	runner           CommandRunner
	lastApplyMutated bool
}

// NewDriver constructs a KSPDriver with an optional CommandRunner (defaults to os/exec).
func NewDriver(runner CommandRunner) *KSPDriver {
	if runner == nil {
		runner = execRunner{}
	}
	return &KSPDriver{runner: runner}
}

func (k *KSPDriver) Name() string {
	return "ksp"
}

func (k *KSPDriver) DisplayName() string {
	return "Kerbal Space Program"
}

func (k *KSPDriver) ResolvePaths(env *config.Environment, ws *workspace.Workspace) (*games.GamePaths, error) {
	if env.Machine == "steam-deck" && (ws == nil || !ws.SupportsSteamDeck()) {
		return nil, fmt.Errorf("kerbal space program is not supported on Steam Deck")
	}

	home, _ := os.UserHomeDir()

	for _, envKey := range []string{"MODR_KSP_MODS_DIR", "MODR_KERBAL_SPACE_PROGRAM_MODS_DIR"} {
		if val := os.Getenv(envKey); val != "" {
			modsDir := expandPath(val, home)
			return &games.GamePaths{
				GameDir: filepath.Dir(modsDir),
				ModsDir: modsDir,
			}, nil
		}
	}

	if ws != nil && ws.Spec != nil && ws.Spec.Paths != nil {
		machineKey := env.Machine
		aliases := []string{machineKey}
		if machineKey == "linux-box" {
			aliases = append(aliases, "desktop")
		} else if machineKey == "linux-book" {
			aliases = append(aliases, "laptop")
		}

		for _, alias := range aliases {
			if mp, ok := ws.Spec.Paths[alias]; ok {
				gDir := expandPath(mp["game_dir"], home)
				mDir := expandPath(mp["mods_dir"], home)
				if mDir == "" && gDir != "" {
					mDir = filepath.Join(gDir, "GameData")
				}
				if gDir == "" && mDir != "" {
					gDir = filepath.Dir(mDir)
				}
				if mDir != "" {
					return &games.GamePaths{
						GameDir: gDir,
						ModsDir: mDir,
					}, nil
				}
			}
		}
	}

	return nil, fmt.Errorf("no GameData/mods directory path configured for Kerbal Space Program on machine %s", env.Machine)
}

func (k *KSPDriver) PreApply(env *config.Environment, ws *workspace.Workspace, mf *manifest.Manifest, dryRun bool) error {
	k.lastApplyMutated = false

	paths, err := k.ResolvePaths(env, ws)
	if err != nil {
		return err
	}

	metapackagePath := ResolveMetapackagePath(ws)
	desired, err := LoadMetapackage(metapackagePath)
	if err != nil {
		if errors.Is(err, os.ErrNotExist) {
			fmt.Printf("  \033[33m[NOTE]\033[0m No CKAN metapackage found at %s; skipping CKAN reconciliation.\n", metapackagePath)
			return nil
		}
		return err
	}

	installedPath := InstalledMetapackagePath(paths.GameDir)
	installed, err := LoadMetapackage(installedPath)
	if err != nil && !errors.Is(err, os.ErrNotExist) {
		return fmt.Errorf("failed reading installed CKAN state at %s: %w", installedPath, err)
	}

	diff := DiffMetapackages(desired, installed)
	ckanBin := ResolveCKANBinary(ws)

	if dryRun {
		if _, lookErr := k.runner.LookPath(ckanBin); lookErr != nil {
			fmt.Printf("  \033[33m[DRY-RUN WARN]\033[0m CKAN binary %q not found in PATH (install ckan-bin before running apply)\n", ckanBin)
		}
		fmt.Printf("  \033[36m[DRY-RUN]\033[0m CKAN metapackage %s: %d up-to-date, %d to install, %d to remove, %d version drift\n",
			filepath.Base(metapackagePath), len(diff.UpToDate), len(diff.ToInstall), len(diff.ToRemove), len(diff.VersionDrift))
		for _, dep := range diff.ToRemove {
			fmt.Printf("    \033[33m- Would remove (CKAN):\033[0m %s\n", dep.Name)
		}
		for _, dep := range diff.ToInstall {
			fmt.Printf("    \033[32m+ Would install (CKAN):\033[0m %s\n", dep.Name)
		}
		for _, drift := range diff.VersionDrift {
			fmt.Printf("    \033[33m~ Would reconcile version (CKAN):\033[0m %s (%s -> %s)\n",
				drift.Name, drift.InstalledVersion, drift.DesiredVersion)
		}
		return nil
	}

	if !diff.HasChanges() {
		fmt.Printf("  \033[32mCKAN metapackage is up-to-date (%d mods).\033[0m\n", len(diff.UpToDate))
		return nil
	}

	if _, err := k.runner.LookPath(ckanBin); err != nil {
		return fmt.Errorf("ckan binary %q not found in PATH (install ckan-bin from AUR or set ckan.binary in game.yaml): %w", ckanBin, err)
	}

	if err := k.ensureCKANInstance(ckanBin, paths.GameDir, ws); err != nil {
		return err
	}

	// 1. Remove mods dropped from the metapackage
	if len(diff.ToRemove) > 0 {
		args := []string{"remove", "--headless"}
		for _, dep := range diff.ToRemove {
			args = append(args, dep.Name)
		}
		fmt.Printf("  ==> Removing %d CKAN mod(s)...\n", len(diff.ToRemove))
		if err := k.runner.Run(ckanBin, args...); err != nil {
			return fmt.Errorf("ckan remove failed: %w", err)
		}
		k.lastApplyMutated = true
	}

	// 2. Install missing mods or reconcile pinned versions
	if len(diff.ToInstall) > 0 || len(diff.VersionDrift) > 0 {
		fmt.Printf("  ==> Updating CKAN registry metadata...\n")
		if err := k.runner.Run(ckanBin, "update", "--headless"); err != nil {
			return fmt.Errorf("ckan update failed: %w", err)
		}

		installArgs := []string{"install", "--headless"}
		if NoRecommends(ws) {
			installArgs = append(installArgs, "--no-recommends")
		}
		installArgs = append(installArgs, "-c", metapackagePath)

		fmt.Printf("  ==> Installing CKAN metapackage %s (%d new, %d version changes)...\n",
			filepath.Base(metapackagePath), len(diff.ToInstall), len(diff.VersionDrift))
		if err := k.runner.Run(ckanBin, installArgs...); err != nil {
			return fmt.Errorf("ckan install failed: %w", err)
		}
		k.lastApplyMutated = true
	}

	return nil
}

func (k *KSPDriver) ensureCKANInstance(ckanBin, gameDir string, ws *workspace.Workspace) error {
	out, err := k.runner.Output(ckanBin, "instance", "list")
	if err != nil || !strings.Contains(string(out), ckanInstanceName) {
		if addErr := k.runner.Run(ckanBin, "instance", "add", ckanInstanceName, gameDir); addErr != nil {
			return fmt.Errorf("failed registering CKAN instance %q at %s: %w", ckanInstanceName, gameDir, addErr)
		}
	}

	if err := k.runner.Run(ckanBin, "instance", "default", ckanInstanceName); err != nil {
		return fmt.Errorf("failed selecting default CKAN instance %q: %w", ckanInstanceName, err)
	}

	if compat := CompatVersions(ws); len(compat) > 0 {
		args := append([]string{"compat", "set"}, compat...)
		if err := k.runner.Run(ckanBin, args...); err != nil {
			return fmt.Errorf("failed setting CKAN compatible versions: %w", err)
		}
	}

	return nil
}

// DeployLinks reconciles non-CKAN overlay mods (mods.yaml + mods/custom + mods/forked) into GameData/.
// Base game directories (Squad, SquadExpansion), CKAN metadata, and CKAN-managed mods are never modified or deleted.
func (k *KSPDriver) DeployLinks(env *config.Environment, ws *workspace.Workspace, mf *manifest.Manifest, paths *games.GamePaths, dryRun bool) ([]linker.LinkResult, error) {
	if env.Machine == "steam-deck" && (ws == nil || !ws.SupportsSteamDeck()) {
		return nil, fmt.Errorf("kerbal space program is not supported on Steam Deck")
	}

	gameDataDir := paths.ModsDir
	if gameDataDir == "" {
		return nil, fmt.Errorf("GameData directory is not configured for Kerbal Space Program")
	}
	if !dryRun {
		if err := os.MkdirAll(gameDataDir, 0755); err != nil {
			return nil, fmt.Errorf("failed creating GameData directory %s: %w", gameDataDir, err)
		}
	}

	// Build desired overlay links: destName -> absSrcPath
	desiredLinks, conflictResults := collectOverlayLinks(ws, mf)

	repoRoots := []string{
		cleanAbs(ws.VendorDir),
		cleanAbs(ws.CustomDir),
		cleanAbs(ws.ForkedDir),
	}

	var results []linker.LinkResult
	results = append(results, conflictResults...)

	// 1. Remove stale symlinks inside GameData/ that point into our workspace but are no longer desired
	if entries, err := os.ReadDir(gameDataDir); err == nil {
		for _, e := range entries {
			name := e.Name()
			if isProtectedGameDataEntry(name) {
				continue
			}
			destPath := filepath.Join(gameDataDir, name)
			fi, err := os.Lstat(destPath)
			if err != nil || (fi.Mode()&os.ModeSymlink) == 0 {
				continue
			}

			absTarget := resolveSymlinkTarget(gameDataDir, destPath)
			if !isManagedByWorkspace(absTarget, repoRoots) {
				continue
			}

			if _, stillDesired := desiredLinks[name]; !stillDesired {
				if dryRun {
					results = append(results, linker.LinkResult{
						ModID:      name,
						SourcePath: absTarget,
						DestPath:   destPath,
						Status:     linker.StatusUnlinked,
						Message:    "[DRY-RUN] Would remove stale overlay symlink",
					})
				} else {
					if err := os.Remove(destPath); err != nil {
						results = append(results, linker.LinkResult{
							ModID:    name,
							DestPath: destPath,
							Status:   linker.StatusError,
							Message:  fmt.Sprintf("failed to remove stale symlink: %v", err),
						})
					} else {
						k.lastApplyMutated = true
						results = append(results, linker.LinkResult{
							ModID:      name,
							SourcePath: absTarget,
							DestPath:   destPath,
							Status:     linker.StatusUnlinked,
							Message:    "Removed stale overlay symlink",
						})
					}
				}
			}
		}
	}

	// 2. Create/update desired overlay symlinks (never clobber non-symlink files/dirs)
	var names []string
	for name := range desiredLinks {
		names = append(names, name)
	}
	sort.Strings(names)

	for _, name := range names {
		srcPath := desiredLinks[name]
		if isProtectedGameDataEntry(name) {
			results = append(results, linker.LinkResult{
				ModID:      name,
				SourcePath: srcPath,
				Status:     linker.StatusSkipped,
				Message:    "Protected KSP base directory",
			})
			continue
		}

		destPath := filepath.Join(gameDataDir, name)
		fi, err := os.Lstat(destPath)
		if err == nil {
			if (fi.Mode() & os.ModeSymlink) != 0 {
				absTarget := resolveSymlinkTarget(gameDataDir, destPath)
				if absTarget == filepath.Clean(srcPath) {
					results = append(results, linker.LinkResult{
						ModID:      name,
						SourcePath: srcPath,
						DestPath:   destPath,
						Status:     linker.StatusUpToDate,
						Message:    "Overlay symlink up-to-date",
					})
					continue
				}
				if dryRun {
					results = append(results, linker.LinkResult{
						ModID:      name,
						SourcePath: srcPath,
						DestPath:   destPath,
						Status:     linker.StatusUpdated,
						Message:    "[DRY-RUN] Would update overlay symlink",
					})
					continue
				}
				if err := os.Remove(destPath); err != nil {
					results = append(results, linker.LinkResult{
						ModID:    name,
						DestPath: destPath,
						Status:   linker.StatusError,
						Message:  fmt.Sprintf("failed removing old symlink: %v", err),
					})
					continue
				}
				if err := os.Symlink(srcPath, destPath); err != nil {
					results = append(results, linker.LinkResult{
						ModID:    name,
						DestPath: destPath,
						Status:   linker.StatusError,
						Message:  err.Error(),
					})
					continue
				}
				k.lastApplyMutated = true
				results = append(results, linker.LinkResult{
					ModID:      name,
					SourcePath: srcPath,
					DestPath:   destPath,
					Status:     linker.StatusUpdated,
					Message:    "Updated overlay symlink",
				})
				continue
			}

			// Non-symlink exists (e.g. CKAN-managed mod or manual install): never overwrite!
			results = append(results, linker.LinkResult{
				ModID:      name,
				SourcePath: srcPath,
				DestPath:   destPath,
				Status:     linker.StatusError,
				Message:    "destination exists as non-symlink (possibly CKAN-managed); refusing to overwrite",
			})
			continue
		}

		if dryRun {
			results = append(results, linker.LinkResult{
				ModID:      name,
				SourcePath: srcPath,
				DestPath:   destPath,
				Status:     linker.StatusCreated,
				Message:    "[DRY-RUN] Would create overlay symlink",
			})
			continue
		}

		if err := os.Symlink(srcPath, destPath); err != nil {
			results = append(results, linker.LinkResult{
				ModID:    name,
				DestPath: destPath,
				Status:   linker.StatusError,
				Message:  err.Error(),
			})
			continue
		}
		k.lastApplyMutated = true
		results = append(results, linker.LinkResult{
			ModID:      name,
			SourcePath: srcPath,
			DestPath:   destPath,
			Status:     linker.StatusCreated,
			Message:    "Linked overlay",
		})
	}

	return results, nil
}

func (k *KSPDriver) PostApply(env *config.Environment, ws *workspace.Workspace, mf *manifest.Manifest, dryRun bool) (*games.ApplyResult, error) {
	paths, err := k.ResolvePaths(env, ws)
	if err != nil {
		return nil, err
	}

	res := &games.ApplyResult{}
	if !k.lastApplyMutated {
		return res, nil
	}

	// Clear ModuleManager cache files so KSP rebuilds patches cleanly after mod changes
	for _, cacheName := range moduleManagerCacheFiles {
		cachePath := filepath.Join(paths.ModsDir, cacheName)
		if _, err := os.Stat(cachePath); err != nil {
			continue
		}
		if dryRun {
			fmt.Printf("  \033[36m[DRY-RUN]\033[0m Would clear ModuleManager cache: %s\n", cacheName)
		} else {
			if err := os.Remove(cachePath); err != nil {
				res.Warnings = append(res.Warnings, fmt.Sprintf("failed to remove %s: %v", cacheName, err))
			} else {
				fmt.Printf("  \033[90mCleared ModuleManager cache: %s\033[0m\n", cacheName)
			}
		}
	}

	return res, nil
}

// PrintStatus implements games.StatusReporter to display CKAN metapackage state in `modr status`.
func (k *KSPDriver) PrintStatus(env *config.Environment, ws *workspace.Workspace, paths *games.GamePaths) error {
	ckanBin := ResolveCKANBinary(ws)
	metapackagePath := ResolveMetapackagePath(ws)
	installedPath := InstalledMetapackagePath(paths.GameDir)

	fmt.Printf("\n\033[1mCKAN Metapackage Status:\033[0m\n")
	if resolved, err := k.runner.LookPath(ckanBin); err == nil {
		fmt.Printf("  CKAN Binary:         \033[32m%s\033[0m\n", resolved)
	} else {
		fmt.Printf("  CKAN Binary:         \033[33mnot found (%s)\033[0m\n", ckanBin)
	}
	fmt.Printf("  Metapackage:         %s\n", metapackagePath)

	if compat := CompatVersions(ws); len(compat) > 0 {
		fmt.Printf("  Compat Versions:     %s\n", strings.Join(compat, ", "))
	}

	desired, err := LoadMetapackage(metapackagePath)
	if err != nil {
		if errors.Is(err, os.ErrNotExist) {
			fmt.Printf("  Pack State:          \033[33mNot configured (no %s yet)\033[0m\n", filepath.Base(metapackagePath))
			return nil
		}
		return err
	}

	installed, err := LoadMetapackage(installedPath)
	if err != nil && !errors.Is(err, os.ErrNotExist) {
		return err
	}

	diff := DiffMetapackages(desired, installed)
	if !diff.HasChanges() {
		fmt.Printf("  Pack State:          \033[32mSynced (%d mods installed)\033[0m\n", len(diff.UpToDate))
	} else {
		fmt.Printf("  Pack State:          \033[33mDrifted (%d up-to-date, %d missing, %d extra, %d version mismatch)\033[0m\n",
			len(diff.UpToDate), len(diff.ToInstall), len(diff.ToRemove), len(diff.VersionDrift))
	}
	return nil
}

// Update implements games.CustomUpdater to run CKAN registry & mod upgrades during `modr update`.
func (k *KSPDriver) Update(env *config.Environment, ws *workspace.Workspace, paths *games.GamePaths, targetMod string, dryRun bool) (*games.UpdateSummary, error) {
	summary := &games.UpdateSummary{}

	metapackagePath := ResolveMetapackagePath(ws)
	if _, err := os.Stat(metapackagePath); errors.Is(err, os.ErrNotExist) {
		return summary, nil
	}

	ckanBin := ResolveCKANBinary(ws)
	if dryRun {
		if targetMod != "" {
			fmt.Printf("  \033[36m[DRY-RUN]\033[0m Would run: %s update --headless && %s upgrade --headless %s\n", ckanBin, ckanBin, targetMod)
		} else {
			fmt.Printf("  \033[36m[DRY-RUN]\033[0m Would run: %s update --headless && %s upgrade --headless --all\n", ckanBin, ckanBin)
		}
		return summary, nil
	}

	if _, err := k.runner.LookPath(ckanBin); err != nil {
		return nil, fmt.Errorf("ckan binary %q not found in PATH: %w", ckanBin, err)
	}

	if err := k.ensureCKANInstance(ckanBin, paths.GameDir, ws); err != nil {
		return nil, err
	}

	if err := k.runner.Run(ckanBin, "update", "--headless"); err != nil {
		return nil, fmt.Errorf("ckan update failed: %w", err)
	}

	upgradeArgs := []string{"upgrade", "--headless"}
	if targetMod != "" {
		upgradeArgs = append(upgradeArgs, targetMod)
	} else {
		upgradeArgs = append(upgradeArgs, "--all")
	}

	if err := k.runner.Run(ckanBin, upgradeArgs...); err != nil {
		return nil, fmt.Errorf("ckan upgrade failed: %w", err)
	}

	summary.Updated = append(summary.Updated, "ckan-metapackage")
	return summary, nil
}

// collectOverlayLinks gathers desired GameData/ symlinks from mods.yaml, mods/custom, and mods/forked.
// If a mod directory contains a nested GameData/ folder, its immediate children are linked into GameData/;
// otherwise the mod directory itself is linked as GameData/<modID>.
func collectOverlayLinks(ws *workspace.Workspace, mf *manifest.Manifest) (map[string]string, []linker.LinkResult) {
	candidates := make(map[string]string) // modID -> modRootDir
	disabled := make(map[string]bool)

	if mf != nil {
		for modID, entry := range mf.Mods {
			if !entry.IsEnabled() {
				disabled[modID] = true
				continue
			}
			var p string
			if entry.IsCustom() {
				p = filepath.Join(ws.CustomDir, modID)
			} else if entry.IsForked() {
				p = filepath.Join(ws.ForkedDir, modID)
			} else {
				p = filepath.Join(ws.VendorDir, modID)
			}
			if fi, err := os.Stat(p); err == nil && fi.IsDir() {
				candidates[modID] = p
			}
		}
	}

	for _, dir := range []string{ws.CustomDir, ws.ForkedDir} {
		entries, err := os.ReadDir(dir)
		if err != nil {
			continue
		}
		for _, e := range entries {
			if !e.IsDir() || strings.HasPrefix(e.Name(), ".") {
				continue
			}
			if disabled[e.Name()] {
				continue
			}
			if _, exists := candidates[e.Name()]; !exists {
				candidates[e.Name()] = filepath.Join(dir, e.Name())
			}
		}
	}

	var modIDs []string
	for id := range candidates {
		modIDs = append(modIDs, id)
	}
	sort.Strings(modIDs)

	desired := make(map[string]string)
	var conflicts []linker.LinkResult

	for _, modID := range modIDs {
		modDir := candidates[modID]
		nestedGameData := filepath.Join(modDir, "GameData")
		if fi, err := os.Stat(nestedGameData); err == nil && fi.IsDir() {
			children, err := os.ReadDir(nestedGameData)
			if err != nil {
				continue
			}
			for _, child := range children {
				if strings.HasPrefix(child.Name(), ".") {
					continue
				}
				childSrc := cleanAbs(filepath.Join(nestedGameData, child.Name()))
				if prev, dup := desired[child.Name()]; dup {
					conflicts = append(conflicts, linker.LinkResult{
						ModID:      child.Name(),
						SourcePath: childSrc,
						Status:     linker.StatusError,
						Message:    fmt.Sprintf("overlay collision with %s", prev),
					})
					continue
				}
				desired[child.Name()] = childSrc
			}
		} else {
			absMod := cleanAbs(modDir)
			if prev, dup := desired[modID]; dup {
				conflicts = append(conflicts, linker.LinkResult{
					ModID:      modID,
					SourcePath: absMod,
					Status:     linker.StatusError,
					Message:    fmt.Sprintf("overlay collision with %s", prev),
				})
				continue
			}
			desired[modID] = absMod
		}
	}

	return desired, conflicts
}

func isProtectedGameDataEntry(name string) bool {
	return protectedGameDataEntries[strings.ToLower(strings.TrimSpace(name))]
}

func cleanAbs(path string) string {
	if path == "" {
		return ""
	}
	abs, err := filepath.Abs(path)
	if err != nil {
		return filepath.Clean(path)
	}
	return filepath.Clean(abs)
}

func resolveSymlinkTarget(baseDir, linkPath string) string {
	target, err := os.Readlink(linkPath)
	if err != nil {
		return ""
	}
	if filepath.IsAbs(target) {
		return filepath.Clean(target)
	}
	return filepath.Clean(filepath.Join(baseDir, target))
}

func isManagedByWorkspace(absTarget string, repoRoots []string) bool {
	if absTarget == "" {
		return false
	}
	for _, root := range repoRoots {
		if root == "" {
			continue
		}
		if absTarget == root || strings.HasPrefix(absTarget, root+string(filepath.Separator)) {
			return true
		}
	}
	return false
}

func expandPath(path, home string) string {
	if path == "" {
		return ""
	}
	path = os.ExpandEnv(path)
	if home != "" && (path == "~" || strings.HasPrefix(path, "~/")) {
		return filepath.Join(home, strings.TrimPrefix(path, "~/"))
	}
	return path
}
