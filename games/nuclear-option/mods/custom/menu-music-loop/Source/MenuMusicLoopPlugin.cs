using System;
using BepInEx;
using BepInEx.Configuration;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace MenuMusicLoop
{
    [BepInPlugin(PluginGuid, PluginName, PluginVersion)]
    public class MenuMusicLoopPlugin : BaseUnityPlugin
    {
        public const string PluginGuid = "tylerkilburn.nuclearoption.menumusicloop";
        public const string PluginName = "Menu Music Loop";
        public const string PluginVersion = "1.0.0";

        private ConfigEntry<bool> _enabled;
        private ConfigEntry<float> _minTrackLengthSeconds;
        private ConfigEntry<bool> _debugLogging;

        private AudioSource _menuSource;
        private AudioClip _menuClip;
        private string _activeSceneName = "";
        private float _nextScanTime;

        private void Awake()
        {
            _enabled = Config.Bind("General", "Enabled", true,
                "Loop the main menu music while in menu scenes (MainMenu / MissionsMenu).");
            _minTrackLengthSeconds = Config.Bind("General", "MinTrackLengthSeconds", 30f,
                "Minimum AudioClip length (seconds) used to identify the menu music track.");
            _debugLogging = Config.Bind("Debug", "DebugLogging", false,
                "Log scene changes and loop state changes to BepInEx/LogOutput.log.");

            SceneManager.sceneLoaded += OnSceneLoaded;
            _activeSceneName = SceneManager.GetActiveScene().name;

            Logger.LogInfo($"{PluginName} {PluginVersion} loaded.");
        }

        private void OnDestroy()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            ReleaseLoop();
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            // Ignore additive terrain/sub-scene loads
            if (mode == LoadSceneMode.Additive)
                return;

            _activeSceneName = scene.name;

            if (_debugLogging.Value)
                Logger.LogInfo($"Scene loaded: '{_activeSceneName}' (menu={IsMenuScene(_activeSceneName)})");

            if (!IsMenuScene(_activeSceneName))
            {
                ReleaseLoop();
            }
        }

        private void Update()
        {
            if (!_enabled.Value)
            {
                ReleaseLoop();
                return;
            }

            if (!IsMenuScene(_activeSceneName))
                return;

            if (Time.unscaledTime < _nextScanTime)
                return;

            _nextScanTime = Time.unscaledTime + 0.5f;

            // If we already have the menu AudioSource and it still holds the menu clip, keep loop enabled.
            if (_menuSource != null && _menuSource.clip == _menuClip)
            {
                if (!_menuSource.loop)
                {
                    _menuSource.loop = true;
                    if (_debugLogging.Value)
                        Logger.LogInfo($"Re-enabled loop on '{_menuSource.name}' ('{_menuClip.name}').");
                }
                return;
            }

            // Otherwise locate the playing menu music AudioSource (e.g. MusicAndVolume (Clone)/Music Source 1 -> 'Resurgence')
            AudioSource[] sources = FindObjectsOfType<AudioSource>();
            foreach (AudioSource src in sources)
            {
                if (src == null || !src.isPlaying || src.clip == null)
                    continue;

                if (src.clip.length < _minTrackLengthSeconds.Value)
                    continue;

                if (src.outputAudioMixerGroup != null &&
                    src.outputAudioMixerGroup.name.IndexOf("Music", StringComparison.OrdinalIgnoreCase) < 0)
                    continue;

                _menuSource = src;
                _menuClip = src.clip;
                _menuSource.loop = true;

                Logger.LogInfo($"Enabled menu loop on '{_menuSource.name}' (clip='{_menuClip.name}', len={_menuClip.length:F1}s).");
                return;
            }
        }

        private void ReleaseLoop()
        {
            if (_menuSource != null)
            {
                if (_menuSource.clip == _menuClip && _menuSource.loop)
                {
                    _menuSource.loop = false;
                    if (_debugLogging.Value)
                        Logger.LogInfo($"Disabled loop on '{_menuSource.name}' upon leaving menu.");
                }
                _menuSource = null;
            }
        }

        private static bool IsMenuScene(string sceneName)
        {
            return !string.IsNullOrEmpty(sceneName) &&
                   sceneName.IndexOf("Menu", StringComparison.OrdinalIgnoreCase) >= 0;
        }
    }
}
