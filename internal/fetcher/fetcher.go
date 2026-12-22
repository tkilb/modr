package fetcher

import (
	"archive/zip"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"

	"rimworld-mods/internal/config"
	"rimworld-mods/internal/manifest"
)

// FetchResult represents status of fetching a mod.
type FetchResult struct {
	ModID   string
	Status  string
	Message string
}

// ResolveVendorDir returns the vendor mod cache directory for a game, falling back to games/rimworld or mods/vendor.
func ResolveVendorDir(env *config.Environment, gameName string) string {
	if gameName != "" {
		return filepath.Join(env.RepoRoot, "games", gameName, "mods", "vendor")
	}
	rw := filepath.Join(env.RepoRoot, "games", "rimworld", "mods", "vendor")
	if fi, err := os.Stat(rw); err == nil && fi.IsDir() {
		return rw
	}
	return filepath.Join(env.RepoRoot, "mods", "vendor")
}

// ValidateCache checks whether a cached vendor mod directory exists, is non-empty,
// contains an About/About.xml, and matches its declared source type.
func ValidateCache(env *config.Environment, modID string, entry manifest.ModEntry) (bool, string) {
	return ValidateCacheInDir(ResolveVendorDir(env, ""), modID, entry, true)
}

// ValidateCacheInDir checks whether a cached vendor mod directory exists, is non-empty,
// and matches its declared source type. If requireAboutXML is true, it also checks for About/About.xml.
func ValidateCacheInDir(vendorDir, modID string, entry manifest.ModEntry, requireAboutXML bool) (bool, string) {
	destDir := filepath.Join(vendorDir, modID)
	fi, err := os.Stat(destDir)
	if err != nil || !fi.IsDir() {
		return false, "directory missing"
	}

	entries, err := os.ReadDir(destDir)
	if err != nil || len(entries) == 0 {
		return false, "directory empty"
	}

	// Source-specific integrity check
	source := entry.Source
	if source == "" {
		source = "steam_workshop"
	}

	if source == "steam_workshop" {
		// A steam workshop mod must NOT be a raw git repository clone
		if gitFi, err := os.Stat(filepath.Join(destDir, ".git")); err == nil && gitFi.IsDir() {
			return false, "source mismatch (found .git repo in steam_workshop cache)"
		}
	} else if source == "git" {
		if gitFi, err := os.Stat(filepath.Join(destDir, ".git")); err != nil || !gitFi.IsDir() {
			return false, "source mismatch (expected git repository)"
		}
	}

	// About/About.xml presence check if required
	if requireAboutXML {
		aboutPath := filepath.Join(destDir, "About", "About.xml")
		if _, err := os.Stat(aboutPath); err != nil {
			return false, "missing About/About.xml"
		}
	}

	return true, "valid"
}

// FindMissingMods returns a list of mod IDs declared in manifest but missing or invalid in vendor directory.
func FindMissingMods(env *config.Environment, mf *manifest.Manifest) []string {
	return FindMissingModsInDir(ResolveVendorDir(env, ""), mf, true)
}

// FindMissingModsInDir returns a list of mod IDs declared in manifest but missing or invalid in the given vendor directory.
func FindMissingModsInDir(vendorDir string, mf *manifest.Manifest, requireAboutXML bool) []string {
	var missing []string

	for modID, entry := range mf.Mods {
		if !entry.IsEnabled() {
			continue
		}
		if entry.IsCustom() || entry.IsForked() {
			continue
		}

		valid, _ := ValidateCacheInDir(vendorDir, modID, entry, requireAboutXML)
		if !valid {
			missing = append(missing, modID)
		}
	}

	return missing
}

// FetchMod downloads a single mod natively in Go based on its declared source into the default vendor directory.
func FetchMod(env *config.Environment, modID string, entry manifest.ModEntry, dryRun bool) error {
	return FetchModToDir(env, ResolveVendorDir(env, ""), modID, entry, dryRun)
}

// FetchModToDir downloads a single mod natively in Go based on its declared source into a specified vendor directory.
func FetchModToDir(env *config.Environment, vendorDir, modID string, entry manifest.ModEntry, dryRun bool) error {
	source := entry.Source
	if source == "" {
		source = "steam_workshop"
	}

	destDir := filepath.Join(vendorDir, modID)

	switch source {
	case "steam_workshop":
		if entry.WorkshopID == "" {
			return fmt.Errorf("mod '%s' has source steam_workshop but missing workshop_id", modID)
		}
		return FetchSteamWorkshop(env, modID, entry.WorkshopID, destDir, dryRun)

	case "github_release":
		if entry.Repo == "" {
			return fmt.Errorf("mod '%s' has source github_release but missing repo", modID)
		}
		return FetchGitHubRelease(modID, entry.Repo, entry.Tag, entry.Asset, destDir, dryRun)

	case "git":
		if entry.URL == "" {
			return fmt.Errorf("mod '%s' has source git but missing url", modID)
		}
		return FetchGitRepo(modID, entry.URL, entry.Branch, destDir, dryRun)

	case "archive", "local_archive", "manual":
		if fi, err := os.Stat(destDir); err == nil && fi.IsDir() {
			if entries, err := os.ReadDir(destDir); err == nil && len(entries) > 0 {
				return nil
			}
		}
		if entry.URL != "" {
			expanded := entry.URL
			if strings.HasPrefix(expanded, "~/") {
				if home, err := os.UserHomeDir(); err == nil {
					expanded = filepath.Join(home, strings.TrimPrefix(expanded, "~/"))
				}
			}
			if _, err := os.Stat(expanded); err == nil {
				if dryRun {
					fmt.Printf("  [DRY-RUN] Would unpack archive %s into %s\n", expanded, destDir)
					return nil
				}
				if strings.HasSuffix(strings.ToLower(expanded), ".zip") {
					_ = os.RemoveAll(destDir)
					_ = os.MkdirAll(destDir, 0755)
					if err := UnzipToDir(expanded, destDir); err != nil {
						return err
					}
					NormalizePluginDirs(destDir)
					return nil
				}
			}
		}
		return fmt.Errorf("mod '%s' is an archive-based mod missing from cache %s (re-import with 'modr import <archive.zip>')", modID, destDir)

	case "custom", "local", "fork", "forked":
		return nil

	default:
		return fmt.Errorf("unknown source type '%s' for mod '%s'", source, modID)
	}
}

// FetchSteamWorkshop invokes steamcmd to download an item and cleanly replaces the vendor directory.
func FetchSteamWorkshop(env *config.Environment, modID, workshopID, destDir string, dryRun bool) error {
	steamcmd := env.SteamCMDBin
	if steamcmd == "" {
		steamcmd = "steamcmd"
	}
	if _, err := exec.LookPath(steamcmd); err != nil {
		return fmt.Errorf("steamcmd executable not found in PATH: %w", err)
	}

	if dryRun {
		fmt.Printf("  [DRY-RUN] Would run steamcmd to download workshop item %s into %s\n", workshopID, destDir)
		return nil
	}

	tempDir, err := os.MkdirTemp("", "rimmod-steamcmd-*")
	if err != nil {
		return fmt.Errorf("failed to create temp directory: %w", err)
	}
	defer func() { _ = os.RemoveAll(tempDir) }()

	fmt.Printf("  ==> Downloading Steam Workshop item %s via steamcmd...\n", workshopID)
	cmd := exec.Command(steamcmd,
		"+force_install_dir", tempDir,
		"+login", "anonymous",
		"+workshop_download_item", "294100", workshopID, "validate",
		"+quit",
	)
	cmd.Stdout = os.Stdout
	cmd.Stderr = os.Stderr

	if err := cmd.Run(); err != nil {
		return fmt.Errorf("steamcmd execution failed for workshop ID %s: %w", workshopID, err)
	}

	downloadDir := filepath.Join(tempDir, "steamapps", "workshop", "content", "294100", workshopID)
	if fi, err := os.Stat(downloadDir); err != nil || !fi.IsDir() {
		return fmt.Errorf("downloaded files not found at expected path: %s", downloadDir)
	}

	// Cleanly replace destination directory
	if err := os.RemoveAll(destDir); err != nil {
		return fmt.Errorf("failed to remove old cache at %s: %w", destDir, err)
	}
	if err := os.MkdirAll(filepath.Dir(destDir), 0755); err != nil {
		return fmt.Errorf("failed to create parent dir: %w", err)
	}

	if err := CopyDir(downloadDir, destDir); err != nil {
		return fmt.Errorf("failed to copy downloaded files to %s: %w", destDir, err)
	}

	// Some workshop authors inadvertently upload their local .git folder to Steam Workshop; prune it
	_ = os.RemoveAll(filepath.Join(destDir, ".git"))

	return nil
}

// GitHubReleaseAsset represents a downloadable release asset returned by the GitHub Releases API.
type GitHubReleaseAsset struct {
	Name               string `json:"name"`
	BrowserDownloadURL string `json:"browser_download_url"`
}

// isDirectModAsset reports whether a non-archive release asset filename is a directly deployable mod artifact.
func isDirectModAsset(name string) bool {
	lower := strings.ToLower(name)
	for _, ext := range []string{".dll", ".nobp", ".pak"} {
		if strings.HasSuffix(lower, ext) {
			return true
		}
	}
	return false
}

// SelectGitHubReleaseAssets chooses the release asset(s) to download from a GitHub release.
// If assetPattern is provided, it prefers an exact filename match before falling back to substring match.
// Otherwise, it prefers a .zip archive, falling back to direct binary mod assets (.dll, .nobp, .pak).
func SelectGitHubReleaseAssets(assets []GitHubReleaseAsset, assetPattern string) []GitHubReleaseAsset {
	if assetPattern != "" {
		for _, asset := range assets {
			if asset.Name == assetPattern {
				return []GitHubReleaseAsset{asset}
			}
		}
		for _, asset := range assets {
			if strings.Contains(asset.Name, assetPattern) {
				return []GitHubReleaseAsset{asset}
			}
		}
		return nil
	}

	for _, asset := range assets {
		if strings.HasSuffix(strings.ToLower(asset.Name), ".zip") {
			return []GitHubReleaseAsset{asset}
		}
	}

	var direct []GitHubReleaseAsset
	for _, asset := range assets {
		if isDirectModAsset(asset.Name) {
			direct = append(direct, asset)
		}
	}
	return direct
}

// FetchGitHubRelease downloads and stages a GitHub release asset (.zip archive or direct mod binary such as .dll/.nobp).
func FetchGitHubRelease(modID, repo, tag, assetName, destDir string, dryRun bool) error {
	apiURL := fmt.Sprintf("https://api.github.com/repos/%s/releases/latest", repo)
	if tag != "" && tag != "latest" {
		apiURL = fmt.Sprintf("https://api.github.com/repos/%s/releases/tags/%s", repo, tag)
	}

	client := &http.Client{Timeout: 30 * time.Second}
	req, err := http.NewRequest("GET", apiURL, nil)
	if err != nil {
		return err
	}
	req.Header.Set("Accept", "application/vnd.github.v3+json")
	req.Header.Set("User-Agent", "RimWorldMonorepo/1.0")

	resp, err := client.Do(req)
	if err != nil {
		return fmt.Errorf("failed to query GitHub API for %s: %w", repo, err)
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		return fmt.Errorf("GitHub API returned status %d for %s", resp.StatusCode, repo)
	}

	var releaseData struct {
		TagName    string               `json:"tag_name"`
		Assets     []GitHubReleaseAsset `json:"assets"`
		ZipballURL string               `json:"zipball_url"`
	}

	if err := json.NewDecoder(resp.Body).Decode(&releaseData); err != nil {
		return fmt.Errorf("failed to decode GitHub release json: %w", err)
	}

	type downloadTarget struct {
		name  string
		url   string
		isZip bool
	}

	var targets []downloadTarget
	selected := SelectGitHubReleaseAssets(releaseData.Assets, assetName)
	if len(selected) > 0 {
		for _, a := range selected {
			targets = append(targets, downloadTarget{
				name:  a.Name,
				url:   a.BrowserDownloadURL,
				isZip: strings.HasSuffix(strings.ToLower(a.Name), ".zip"),
			})
		}
	} else if assetName != "" {
		return fmt.Errorf("no release asset matching %q found for GitHub release %s (%s)", assetName, repo, releaseData.TagName)
	} else if releaseData.ZipballURL != "" {
		targets = append(targets, downloadTarget{
			name:  fmt.Sprintf("%s-%s.zip", strings.ReplaceAll(repo, "/", "-"), releaseData.TagName),
			url:   releaseData.ZipballURL,
			isZip: true,
		})
	}

	if len(targets) == 0 {
		return fmt.Errorf("no download asset found for GitHub release %s", repo)
	}

	if dryRun {
		for _, t := range targets {
			fmt.Printf("  [DRY-RUN] Would download %s into %s\n", t.url, destDir)
		}
		return nil
	}

	stageDir, err := os.MkdirTemp("", "rimmod-gh-stage-*")
	if err != nil {
		return fmt.Errorf("failed to create staging directory: %w", err)
	}
	defer func() { _ = os.RemoveAll(stageDir) }()

	dlClient := &http.Client{Timeout: 5 * time.Minute}
	unpackedZip := false

	for _, t := range targets {
		fmt.Printf("  ==> Downloading GitHub release asset from %s...\n", t.url)
		tempFile, err := os.CreateTemp("", "rimmod-gh-asset-*")
		if err != nil {
			return err
		}

		dlReq, err := http.NewRequest("GET", t.url, nil)
		if err != nil {
			_ = tempFile.Close()
			_ = os.Remove(tempFile.Name())
			return err
		}
		dlReq.Header.Set("User-Agent", "RimWorldMonorepo/1.0")

		dlResp, err := dlClient.Do(dlReq)
		if err != nil {
			_ = tempFile.Close()
			_ = os.Remove(tempFile.Name())
			return fmt.Errorf("failed to download release asset %s: %w", t.name, err)
		}

		if dlResp.StatusCode != http.StatusOK {
			_ = dlResp.Body.Close()
			_ = tempFile.Close()
			_ = os.Remove(tempFile.Name())
			return fmt.Errorf("download returned HTTP %d for release asset %s", dlResp.StatusCode, t.name)
		}

		_, copyErr := io.Copy(tempFile, dlResp.Body)
		_ = dlResp.Body.Close()
		_ = tempFile.Close()
		if copyErr != nil {
			_ = os.Remove(tempFile.Name())
			return fmt.Errorf("failed to write release asset %s: %w", t.name, copyErr)
		}

		if t.isZip {
			if err := UnzipToDir(tempFile.Name(), stageDir); err != nil {
				_ = os.Remove(tempFile.Name())
				return err
			}
			unpackedZip = true
		} else {
			destFile := filepath.Join(stageDir, filepath.Base(t.name))
			if err := copyFile(tempFile.Name(), destFile, 0644); err != nil {
				_ = os.Remove(tempFile.Name())
				return fmt.Errorf("failed to stage release asset %s: %w", t.name, err)
			}
		}
		_ = os.Remove(tempFile.Name())
	}

	if unpackedZip {
		NormalizePluginDirs(stageDir)
	}

	if err := os.RemoveAll(destDir); err != nil {
		return err
	}
	if err := os.MkdirAll(destDir, 0755); err != nil {
		return err
	}

	return CopyDir(stageDir, destDir)
}

// FetchGitRepo clones or pulls a git repository.
func FetchGitRepo(modID, url, branch, destDir string, dryRun bool) error {
	if branch == "" {
		branch = "main"
	}

	if dryRun {
		fmt.Printf("  [DRY-RUN] Would clone/pull git repo %s (%s) to %s\n", url, branch, destDir)
		return nil
	}

	if _, err := os.Stat(filepath.Join(destDir, ".git")); err == nil {
		fmt.Printf("  ==> Pulling latest git updates for %s...\n", modID)
		cmd := exec.Command("git", "-C", destDir, "pull", "--ff-only")
		cmd.Stdout = os.Stdout
		cmd.Stderr = os.Stderr
		return cmd.Run()
	}

	_ = os.RemoveAll(destDir)
	_ = os.MkdirAll(filepath.Dir(destDir), 0755)

	fmt.Printf("  ==> Cloning git repository for %s (%s)...\n", modID, branch)
	cmd := exec.Command("git", "clone", "--depth", "1", "-b", branch, url, destDir)
	cmd.Stdout = os.Stdout
	cmd.Stderr = os.Stderr
	return cmd.Run()
}

// CopyDir recursively copies directory contents from src to dst.
func CopyDir(src, dst string) error {
	return filepath.Walk(src, func(path string, info os.FileInfo, err error) error {
		if err != nil {
			return err
		}

		relPath, err := filepath.Rel(src, path)
		if err != nil {
			return err
		}

		targetPath := filepath.Join(dst, relPath)

		if info.IsDir() {
			return os.MkdirAll(targetPath, info.Mode())
		}

		if (info.Mode() & os.ModeSymlink) != 0 {
			linkTarget, err := os.Readlink(path)
			if err != nil {
				return err
			}
			return os.Symlink(linkTarget, targetPath)
		}

		return copyFile(path, targetPath, info.Mode())
	})
}

func copyFile(src, dst string, mode os.FileMode) error {
	in, err := os.Open(src)
	if err != nil {
		return err
	}
	defer in.Close()

	if err := os.MkdirAll(filepath.Dir(dst), 0755); err != nil {
		return err
	}

	out, err := os.OpenFile(dst, os.O_CREATE|os.O_WRONLY|os.O_TRUNC, mode)
	if err != nil {
		return err
	}
	defer out.Close()

	_, err = io.Copy(out, in)
	return err
}

// UnzipToDir extracts a zip archive to the target directory.
func UnzipToDir(zipPath, dst string) error {
	r, err := zip.OpenReader(zipPath)
	if err != nil {
		return err
	}
	defer r.Close()

	// Detect if all files share a common single root folder inside zip
	prefix := ""
	if len(r.File) > 0 {
		first := strings.Split(filepath.ToSlash(r.File[0].Name), "/")[0]
		allMatch := true
		for _, f := range r.File {
			slash := filepath.ToSlash(f.Name)
			if !strings.HasPrefix(slash, first+"/") && slash != first {
				allMatch = false
				break
			}
		}
		if allMatch {
			prefix = first + "/"
		}
	}

	for _, f := range r.File {
		cleanName := filepath.ToSlash(f.Name)
		if prefix != "" && strings.HasPrefix(cleanName, prefix) {
			cleanName = strings.TrimPrefix(cleanName, prefix)
		}
		if cleanName == "" {
			continue
		}

		target := filepath.Join(dst, filepath.FromSlash(cleanName))

		if f.FileInfo().IsDir() {
			if err := os.MkdirAll(target, f.Mode()); err != nil {
				return err
			}
			continue
		}

		if err := os.MkdirAll(filepath.Dir(target), 0755); err != nil {
			return err
		}

		rc, err := f.Open()
		if err != nil {
			return err
		}

		outFile, err := os.OpenFile(target, os.O_WRONLY|os.O_CREATE|os.O_TRUNC, f.Mode())
		if err != nil {
			rc.Close()
			return err
		}

		_, err = io.Copy(outFile, rc)
		outFile.Close()
		rc.Close()
		if err != nil {
			return err
		}
	}

	return nil
}
