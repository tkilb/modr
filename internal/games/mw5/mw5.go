package mw5

import (
	"encoding/binary"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
	"unicode/utf16"

	"rimworld-mods/internal/config"
	"rimworld-mods/internal/core/workspace"
	"rimworld-mods/internal/games"
	"rimworld-mods/internal/linker"
	"rimworld-mods/internal/manifest"
)

func init() {
	games.RegisterDriver(&MW5Driver{})
}

// MW5Driver manages MechWarrior 5: Mercenaries mods and generates MW5Mercs/Mods/modlist.json.
type MW5Driver struct {
	cachedGameVersion string
}

func (m *MW5Driver) Name() string {
	return "mw5"
}

func (m *MW5Driver) DisplayName() string {
	return "MechWarrior 5: Mercenaries"
}

func (m *MW5Driver) ResolvePaths(env *config.Environment, ws *workspace.Workspace) (*games.GamePaths, error) {
	if env.Machine == "steam-deck" && ws != nil && !ws.SupportsSteamDeck() {
		return nil, fmt.Errorf("game %s is not supported on Steam Deck", ws.GameName)
	}

	home, _ := os.UserHomeDir()

	for _, envKey := range []string{"MODR_MW5_MODS_DIR", "MODR_MECHWARRIOR5_MODS_DIR"} {
		if val := os.Getenv(envKey); val != "" {
			resolvedMDir := expandPath(val, home)
			return &games.GamePaths{
				GameDir: filepath.Dir(filepath.Dir(resolvedMDir)),
				ModsDir: resolvedMDir,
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
		} else if machineKey == "steam-deck" {
			aliases = append(aliases, "steamdeck")
		}

		for _, alias := range aliases {
			if mp, ok := ws.Spec.Paths[alias]; ok {
				if mDir, ok := mp["mods_dir"]; ok && mDir != "" {
					resolvedMDir := expandPath(mDir, home)
					resolvedGDir := expandPath(mp["game_dir"], home)
					if resolvedGDir == "" {
						resolvedGDir = filepath.Dir(filepath.Dir(resolvedMDir))
					}
					return &games.GamePaths{
						GameDir: resolvedGDir,
						ModsDir: resolvedMDir,
					}, nil
				}
			}
		}
	}

	return nil, fmt.Errorf("no mods directory path configured for MechWarrior 5: Mercenaries on machine %s", env.Machine)
}

func (m *MW5Driver) PreApply(env *config.Environment, ws *workspace.Workspace, mf *manifest.Manifest, dryRun bool) error {
	paths, err := m.ResolvePaths(env, ws)
	if err != nil {
		return err
	}

	// Capture gameVersion before Linker.LinkAll purges unmanaged files (including modlist.json).
	m.cachedGameVersion = detectGameVersion(paths.GameDir, filepath.Join(paths.ModsDir, "modlist.json"))
	return nil
}

// ModStatus represents an individual mod entry inside MW5's modlist.json.
type ModStatus struct {
	Enabled bool `json:"bEnabled"`
}

// ModList represents the JSON structure of MW5Mercs/Mods/modlist.json.
type ModList struct {
	GameVersion string               `json:"gameVersion"`
	ModStatus   map[string]ModStatus `json:"modStatus"`
}

func (m *MW5Driver) PostApply(env *config.Environment, ws *workspace.Workspace, mf *manifest.Manifest, dryRun bool) (*games.ApplyResult, error) {
	paths, err := m.ResolvePaths(env, ws)
	if err != nil {
		return nil, err
	}

	l := linker.NewWorkspaceLinker(env, mf, paths.ModsDir, ws.VendorDir, ws.CustomDir, ws.ForkedDir)
	candidates, err := l.DiscoverCandidates()
	if err != nil {
		return nil, fmt.Errorf("failed discovering active mods: %w", err)
	}

	var activeMods []string
	for modID := range candidates {
		activeMods = append(activeMods, modID)
	}
	sort.Strings(activeMods)

	var warnings []string
	modStatus := make(map[string]ModStatus, len(activeMods))
	for _, modID := range activeMods {
		modPath := candidates[modID]
		if _, err := os.Stat(filepath.Join(modPath, "mod.json")); err != nil {
			warnings = append(warnings, fmt.Sprintf("mod %q is missing mod.json in %s", modID, modPath))
		}
		modStatus[modID] = ModStatus{Enabled: true}
	}

	modlistPath := filepath.Join(paths.ModsDir, "modlist.json")
	gameVersion := m.cachedGameVersion
	if gameVersion == "" {
		gameVersion = detectGameVersion(paths.GameDir, modlistPath)
	}

	ml := ModList{
		GameVersion: gameVersion,
		ModStatus:   modStatus,
	}

	data, err := json.MarshalIndent(ml, "", "  ")
	if err != nil {
		return nil, fmt.Errorf("failed marshaling modlist.json: %w", err)
	}
	data = append(data, '\n')

	if !dryRun {
		if err := os.MkdirAll(paths.ModsDir, 0755); err != nil {
			return nil, fmt.Errorf("failed creating Mods directory %s: %w", paths.ModsDir, err)
		}
		if err := os.WriteFile(modlistPath, data, 0644); err != nil {
			return nil, fmt.Errorf("failed writing %s: %w", modlistPath, err)
		}
	}

	return &games.ApplyResult{
		ConfigPath: modlistPath,
		ActiveMods: activeMods,
		Warnings:   warnings,
	}, nil
}

var gameInfoVersionRe = regexp.MustCompile(`Version="([^"]+)"`)

// detectGameVersion resolves the installed MW5 game version from game_info.xml,
// falling back to an existing modlist.json if game_info.xml is unavailable.
func detectGameVersion(gameDir, modlistPath string) string {
	if gameDir != "" {
		if v := readGameInfoVersion(filepath.Join(gameDir, "game_info.xml")); v != "" {
			return v
		}
	}
	if modlistPath != "" {
		if data, err := os.ReadFile(modlistPath); err == nil {
			var existing ModList
			if err := json.Unmarshal(data, &existing); err == nil && existing.GameVersion != "" {
				return existing.GameVersion
			}
		}
	}
	return ""
}

func readGameInfoVersion(path string) string {
	raw, err := os.ReadFile(path)
	if err != nil || len(raw) == 0 {
		return ""
	}
	text := decodeText(raw)
	matches := gameInfoVersionRe.FindStringSubmatch(text)
	if len(matches) >= 2 {
		return strings.TrimSpace(matches[1])
	}
	return ""
}

// decodeText converts UTF-16 (LE or BE with BOM) or UTF-8 bytes into a Go string.
func decodeText(raw []byte) string {
	if len(raw) >= 2 {
		var order binary.ByteOrder
		if raw[0] == 0xFF && raw[1] == 0xFE {
			order = binary.LittleEndian
		} else if raw[0] == 0xFE && raw[1] == 0xFF {
			order = binary.BigEndian
		}
		if order != nil {
			body := raw[2:]
			n := len(body) / 2
			u16 := make([]uint16, n)
			for i := 0; i < n; i++ {
				u16[i] = order.Uint16(body[i*2 : i*2+2])
			}
			return string(utf16.Decode(u16))
		}
	}
	return string(raw)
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
