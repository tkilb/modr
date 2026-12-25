// Blueprinter's "Project Setup" window as command line steps. Copy into <project>/Assets/Editor/, with VagabondMod.cs.
//   Unity -batchmode -nographics -projectPath <project> -executeMethod VagabondSetup.<Step> -logFile <log>
// No -quit: a step exits the editor itself. ImportAssemblies is run once, first.
//
// The game's Assembly-CSharp DLLs only resolve while Blueprinter's copies sit in Library/ScriptAssemblies,
// which Unity empties at every launch. So each later step copies them, reloads scripts, then does its work.
using System;
using System.IO;
using Blueprinter;
using UnityEditor;
using UnityEngine;

[InitializeOnLoad]
public static class VagabondSetup
{
    private const string GameVersion = "0.35.4";
    private const string Pending = "VagabondSetup.step";

    private static string Home => Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
    private static string Managed => "/mnt/gaming/SteamLibrary/steamapps/common/Nuclear Option/NuclearOption_Data/Managed";
    private static string RipAssets => Path.Combine(Home, ".local/share/unity/nuclear-option/rip/ExportedProject/Assets");

    static VagabondSetup()
    {
        if (SessionState.GetString(Pending, "") != "") EditorApplication.update += Continue;
    }

    public static void ImportAssemblies()
    {
        GameAssemblies.Import(Managed, GameVersion);
        EditorApplication.Exit(0);
    }

    public static void ImportAssets() => AfterReload(nameof(ImportAssets));
    public static void RefreshReferences() => AfterReload(nameof(RefreshReferences));
    public static void BuildGameAssets() => AfterReload(nameof(BuildGameAssets));

    public static void BuildMod() => AfterReload(nameof(BuildMod));

    private static void AfterReload(string step)
    {
        GameAssemblySync.Synchronize();
        SessionState.SetString(Pending, step);
        EditorUtility.RequestScriptReload();
    }

    private static void Continue()
    {
        EditorApplication.update -= Continue;
        var step = SessionState.GetString(Pending, "");
        SessionState.EraseString(Pending);
        try
        {
            switch (step)
            {
                case nameof(ImportAssets):
                    if (!AssetRipperImporter.IsAssetsFolder(RipAssets)) throw new DirectoryNotFoundException(RipAssets);
                    AssetRipperImporter.Import(RipAssets);
                    break;
                case nameof(RefreshReferences):
                    OpReferenceIndex.Refresh();
                    break;
                case nameof(BuildGameAssets):
                    ModBuilder.BuildGameAssets();
                    break;
                case nameof(BuildMod):
                    VagabondMod.Build();
                    break;
            }
            AssetDatabase.SaveAssets();
            EditorApplication.Exit(0);
        }
        catch (Exception e)
        {
            Debug.LogException(e);
            EditorApplication.Exit(1);
        }
    }
}
