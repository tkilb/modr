using System.Collections.Generic;
using System.Linq;
using BepInEx;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace VagabondHud
{
    // Hides the Vagabond's nozzle gauges while the nozzles are straight. The game can only fade a gauge or always
    // show it, so the mod's gauges never fade and this reads their own label (named by unity/Editor/VagabondMod.cs).
    [BepInPlugin("tylerkilburn.nuclearoption.vagabondhud", "Vagabond HUD", "0.3.0")]
    public class VagabondHudPlugin : BaseUnityPlugin
    {
        private const string LabelName = "vagabondNozzleText";

        private void Awake()
        {
            // the game destroys the plugin's own object, so a hidden one does the ticking
            var host = new GameObject("VagabondHud") { hideFlags = HideFlags.HideAndDontSave };
            DontDestroyOnLoad(host);
            host.AddComponent<Watcher>().Log = Logger;
            Logger.LogInfo("Vagabond HUD loaded.");
        }

        private class Watcher : MonoBehaviour
        {
            internal BepInEx.Logging.ManualLogSource Log;
            private TMP_Text[] _labels = new TMP_Text[0];
            private readonly HashSet<string> _restored = new HashSet<string>();
            private float _next;

            // applied last, just before drawing, so nothing the game did during the frame shows through
            private void OnEnable() { Application.onBeforeRender += Apply; Canvas.willRenderCanvases += Apply; }
            private void OnDisable() { Application.onBeforeRender -= Apply; Canvas.willRenderCanvases -= Apply; }

            private void LateUpdate()
            {
                if (Time.unscaledTime < _next) return;
                _next = Time.unscaledTime + 1f;
                _labels = Resources.FindObjectsOfTypeAll<TMP_Text>()
                    .Where(t => t.name == LabelName && t.gameObject.scene.IsValid()).ToArray();
            }

            private void Apply()
            {
                foreach (var label in _labels)
                {
                    if (label == null) continue;
                    var degrees = new string(label.text.Where(char.IsDigit).ToArray());
                    Show(label, degrees.Any(d => d != '0'));
                    if (degrees.Any(d => d != '0') && Time.frameCount % 120 == 0) Describe(label);
                }
            }

            private void Show(TMP_Text label, bool show)
            {
                var gauge = label.transform.parent.gameObject;
                if (show && !gauge.activeSelf) { Note("object " + gauge.name); gauge.SetActive(true); }
                if (label is TextMeshProUGUI)
                {
                    var group = gauge.GetComponent<CanvasGroup>();
                    if (group == null) group = gauge.AddComponent<CanvasGroup>();
                    group.alpha = show ? 1f : 0f;
                    if (!show) return;
                    foreach (var graphic in gauge.GetComponentsInChildren<Graphic>(true))
                    {
                        if (!graphic.enabled) continue;       // some are off by design, such as the input marker's circle
                        if (graphic.color.a < 1f)
                        {
                            Note("colour faded " + graphic.name);
                            var colour = graphic.color;
                            colour.a = 1f;
                            graphic.color = colour;
                        }
                        if (graphic.canvasRenderer.GetAlpha() < 1f) { Note("alpha " + graphic.name); graphic.canvasRenderer.SetAlpha(1f); }
                    }
                }
                else
                    foreach (var renderer in gauge.GetComponentsInChildren<Renderer>(true))
                    {
                        if (show && !renderer.enabled) Note("renderer off " + renderer.name);
                        renderer.enabled = show;
                    }
            }

            // says in the log, once per change, what each gauge layer is drawing and how big it is on screen
            private void Describe(TMP_Text label)
            {
                var gauge = label.transform.parent;
                var camera = Camera.main;
                var layer = label is TextMeshProUGUI ? "flat" : "cockpit";
                foreach (var part in gauge.GetComponentsInChildren<Transform>(true))
                {
                    var renderer = part.GetComponent<Renderer>();
                    var graphic = part.GetComponent<Graphic>();
                    var size = "";
                    if (renderer != null && camera != null)
                    {
                        var a = camera.WorldToScreenPoint(renderer.bounds.min);
                        var b = camera.WorldToScreenPoint(renderer.bounds.max);
                        size = $"renderer {(renderer.enabled ? "on" : "off")} px {Mathf.Abs(b.x - a.x):0}x{Mathf.Abs(b.y - a.y):0}";
                    }
                    else if (graphic != null)
                    {
                        var corners = new Vector3[4];
                        graphic.rectTransform.GetWorldCorners(corners);
                        size = $"graphic {(graphic.enabled ? "on" : "off")} alpha {graphic.color.a:0.0} " +
                               $"px {Vector3.Distance(corners[0], corners[3]):0}x{Vector3.Distance(corners[0], corners[1]):0}";
                    }
                    var line = $"{layer} {part.name} active={part.gameObject.activeInHierarchy} {size}";
                    if (_restored.Add(line)) Log.LogInfo("gauge " + line);
                }
            }

            // says once in the log what the game had hidden, to find what makes a gauge flash
            private void Note(string what)
            {
                if (_restored.Add(what)) Log.LogInfo("restored " + what);
            }
        }
    }
}
