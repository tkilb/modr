package main

import (
	"fmt"
	"strings"

	"github.com/spf13/cobra"
	"rimworld-mods/internal/config"
	"rimworld-mods/internal/games"
	"rimworld-mods/internal/updater"
)

func newUpdateCmd(env *config.Environment) *cobra.Command {
	var dryRun bool
	var targetMod string

	cmd := &cobra.Command{
		Use:   "update [mod-id]",
		Short: "Check upstream sources and update cached vendor mods",
		Long: `Queries upstream Steam Workshop or GitHub releases for new versions,
synchronizes manifests/mods.lock.yaml, and re-fetches changed mods into cache.`,
		RunE: func(cmd *cobra.Command, args []string) error {
			ws, driver, err := resolveTargetWorkspace(env)
			if err != nil {
				return err
			}

			if len(args) > 0 {
				targetMod = args[0]
			}

			if dryRun {
				fmt.Printf("%s[DRY-RUN]%s Checking for updates (%s)...\n", colorCyan, colorReset, ws.GameName)
			} else {
				fmt.Printf("Updating declared mods for %s...\n", ws.GameName)
			}

			var customSummary *games.UpdateSummary
			if customUpdater, ok := driver.(games.CustomUpdater); ok {
				paths, err := driver.ResolvePaths(env, ws)
				if err != nil {
					return fmt.Errorf("failed resolving game paths: %w", err)
				}
				customSummary, err = customUpdater.Update(env, ws, paths, targetMod, dryRun)
				if err != nil {
					return err
				}
			}

			summary, err := updater.UpdateWorkspace(env, ws, targetMod, dryRun)
			if err != nil {
				return err
			}

			updatedCount := len(summary.Updated)
			unchangedCount := len(summary.Unchanged)
			errorCount := len(summary.Errors)
			if customSummary != nil {
				updatedCount += len(customSummary.Updated)
				unchangedCount += len(customSummary.Unchanged)
				errorCount += len(customSummary.Errors)
			}

			fmt.Println(strings.Repeat("=", 60))
			fmt.Printf("Update Summary (%s):\n", ws.GameName)
			fmt.Printf("  Updated:   %d\n", updatedCount)
			fmt.Printf("  Unchanged: %d\n", unchangedCount)
			if errorCount > 0 {
				fmt.Printf("  %sErrors:    %d%s\n", colorRed, errorCount, colorReset)
			}
			return nil
		},
	}

	cmd.Flags().BoolVarP(&dryRun, "dry-run", "n", false, "Preview updates without modifying files")
	return cmd
}
