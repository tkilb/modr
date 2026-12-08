# Implementation Plan: Kerbal Space Program (1) + Community Lifeboat Project (`ksp` Driver)

## Goal

Add first-class support for **Kerbal Space Program (1)** and the **Community Lifeboat Project** modpack to `modr` using **Option A (Hybrid CKAN-Wrapper Driver)**:

- **CKAN** owns the ~150+ modpack dependency/conflict graph, registry fetching, and `GameData/` extraction via a git-tracked `.ckan` metapackage (`games/kerbal-space-program/manifests/modpack.ckan`).
- **`modr`** owns declarative reconciliation (`modr apply`), machine path resolution, non-CKAN overlays/manual mods (`mods.yaml`, e.g., Blackrack's Volumetric Clouds), custom ModuleManager patches (`mods/custom/`), and `ModuleManager.ConfigCache` invalidation.

> [!WARNING]
> **Do not run `modr apply` against `kerbal-space-program` until Phase 2 (`ksp` driver) is implemented.** `GetDriver` (`internal/games/driver.go`) currently falls back to `generic` for unknown driver names, and `internal/linker/linker.go` would treat `GameData/Squad` and `GameData/SquadExpansion` as unmanaged entries.

---

## Local Environment Findings

- **Desktop install detected:** `/mnt/gaming/SteamLibrary/steamapps/common/Kerbal Space Program`
- **Build type:** Linux native (`KSP.x86_64`), already initialized (`GameData/`, `KSP.log`, `PartDatabase.cfg`, `settings.cfg` present).
- **CKAN binary:** Not currently in `PATH` (`ckan` not found).
- **Steam Deck:** Disabled (`allow_steam_deck: false`) due to Lifeboat RAM/VRAM/load-time footprint (16–32 GB RAM, 5–15+ GB `GameData/`).

---

## Phase 1: Prerequisites & Modpack Curation (User / Manual Setup)

1. **Install CKAN on Arch Linux:**
   - Install `ckan-bin` from AUR (avoids `.NET`/MSBuild source build friction) and verify `ckan --version` and `ckan instance list` work headlessly.
2. **Acquire & pin the Community Lifeboat Project `.ckan`:**
   - Pull the upstream `.ckan` metapackage into `games/kerbal-space-program/manifests/modpack.ckan`.
   - Validate a clean install on Linux native KSP 1.12.5 (`--no-recommends`), resolving any ambiguous virtual `provides` (`TooManyModsProvideKraken`) by pinning explicit provider identifiers in `modpack.ckan`.
   - Decide whether to include **Blackrack's Volumetric Clouds** (manual overlay in `mods.yaml`, excluding conflicting stock EVE/Scatterer packages from `modpack.ckan`).

---

## Phase 2: Workspace Schema & `ksp` Driver (`internal/games/ksp/`)

### 2.1 Extend `GameSpec` (`internal/core/workspace/workspace.go`)
Add an optional `CKAN` configuration struct to `GameSpec`:

```go
type CKANSpec struct {
    Binary         string   `yaml:"binary,omitempty"`          // default: "ckan"
    Metapackage    string   `yaml:"metapackage,omitempty"`     // default: "manifests/modpack.ckan"
    CompatVersions []string `yaml:"compat_versions,omitempty"` // e.g. ["1.12", "1.11", "1.10", "1.9", "1.8"]
    NoRecommends   *bool    `yaml:"no_recommends,omitempty"`   // default: true
}
```

Also prevent silent fallback to `generic` when a workspace explicitly declares a non-empty, unregistered driver name (fail closed instead of risking destructive linking).

### 2.2 Implement `KSPDriver` (`internal/games/ksp/`)
Create `internal/games/ksp/ksp.go`, `internal/games/ksp/ckan.go`, and table-driven tests (`ksp_test.go`, `ckan_test.go`):

- **Registration:** Register under `"ksp"` (and alias `"kerbal-space-program"` / `"kerbalspaceprogram"`). Import in `cmd/modr/main.go`.
- **`ResolvePaths`:**
  - Block Steam Deck (`allow_steam_deck: false`).
  - Support `MODR_KSP_MODS_DIR` env override and `game.yaml` machine paths (`desktop`/`laptop`), resolving `GameDir` and `ModsDir` (`<GameDir>/GameData`).
- **CKAN JSON parser & differ (`ckan.go`):**
  - Parse `manifests/modpack.ckan` and `<GameDir>/CKAN/installed-default.ckan` (`depends` array of `{name, version}`).
  - Compute exact sets: `toInstall`, `toRemove`, `upToDate`.
  - Enables **true `--dry-run`** previews without mutating CKAN state and fast read-only status checks.
- **`PreApply`:**
  1. Check `ckan` executable in `PATH` (or `spec.CKAN.Binary`).
  2. Ensure KSP instance is registered (`ckan instance add`/`default`) and compatible versions are set (`ckan compat set ...`).
  3. If `toRemove` is non-empty, run `ckan remove --headless <ids...>` (or print dry-run plan).
  4. If `toInstall` is non-empty, run `ckan update` followed by `ckan install --headless --no-recommends -c <modpack.ckan>` (or print dry-run plan).
  5. Track whether CKAN mutated `GameData/` for cache invalidation in `PostApply`.
- **`DeployLinks` (`CustomLinkDeployer`):**
  - Reconcile **only** `mods.yaml` overlays (`vendor`, `forked`, `custom`) into `GameData/`.
  - **Strict safety invariant:** Never delete or overwrite `Squad/`, `SquadExpansion/`, `CKAN/`, or any non-symlink entry / symlink not pointing into `ws.RootDir`.
  - Support multi-folder/file overlay mods (if a mod directory contains a nested `GameData/` folder, link its children into `<GameDir>/GameData/`).
- **`PostApply`:**
  - If CKAN or overlay symlinks changed (and not `dryRun`), remove `ModuleManager.ConfigCache`, `ModuleManager.ConfigSHA`, and `ModuleManager.physics` from `GameData/` so ModuleManager rebuilds cleanly on next launch.

---

## Phase 3: CLI Integration (`status` & `update`)

1. **Optional `StatusReporter` interface on `GameDriver`:**
   - Call from `cmd/modr/status.go` if implemented.
   - For `ksp`, print CKAN binary health, declared vs installed metapackage counts, and any drift (missing/extra CKAN mods) alongside the standard `mods.yaml` overlay table.
2. **Optional `CustomUpdater` interface (or `ckan` update hook) in `cmd/modr/update.go`:**
   - Run `ckan update` + `ckan upgrade --headless --all` (with `--dry-run` preview) and optionally re-export `installed-default.ckan` back to `manifests/modpack.ckan`.

---

## Phase 4: Verification Plan

- **Unit tests (`go test ./...`):**
  - Table-driven tests for `.ckan` JSON parsing & diffing (`toInstall`, `toRemove`, `upToDate`, version pinning).
  - Table-driven tests for `DeployLinks` verifying `Squad/`, `SquadExpansion/`, `CKAN/`, and CKAN-managed directories are never touched, while stale `modr` symlinks are cleanly removed.
  - `PostApply` test verifying `ModuleManager.ConfigCache` cleanup on change and preservation on no-op / `--dry-run`.
  - Steam Deck guard test (`allow_steam_deck: false`).
  - Fail-closed test for unknown driver names in `GetDriver`.
- **Integration checks (local):**
  - `modr use ksp && modr status`
  - `modr apply --dry-run` against `/mnt/gaming/SteamLibrary/steamapps/common/Kerbal Space Program`
  - `modr deck push --dry-run` confirming `games/kerbal-space-program/` is excluded from rsync.

---

## Open Decisions Before Phase 2

1. **Linux Native vs. Proton:** Keep the existing Linux native install (`KSP.x86_64`), or switch to Proton if any Lifeboat mod hits Linux case-sensitivity/shader bugs?
2. **Blackrack's Volumetric Clouds:** Include as a manual overlay in `mods.yaml` or stick strictly to free CKAN visual mods?
3. **`GetDriver` fail-closed change:** Confirm you want unregistered driver names to return an error instead of falling back to `generic` (recommended safety fix).
