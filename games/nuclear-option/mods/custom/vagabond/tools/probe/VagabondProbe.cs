using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using BepInEx;
using UnityEngine;

namespace VagabondProbe
{
    // Writes the live thrust swivel and nozzle gauge data of every aircraft to the BepInEx log, to compare the
    // Vagabond with the VT-7. Uses only Unity calls and names; nothing from the game's code. Dev mode only.
    [BepInPlugin("tylerkilburn.nuclearoption.vagabondprobe", "Vagabond probe", "0.3.0")]
    public class VagabondProbePlugin : BaseUnityPlugin
    {
        private static readonly string[] Watched = { "DuctedThrustSystem", "NozzleGauge", "ReactionControlSystem" };
        private readonly Dictionary<int, string> _last = new Dictionary<int, string>();
        private float _next;

        private void Awake()
        {
            var host = new GameObject("VagabondProbe") { hideFlags = HideFlags.HideAndDontSave };
            DontDestroyOnLoad(host);
            host.AddComponent<Watcher>().Probe = this;
            Logger.LogInfo("Vagabond probe loaded.");
        }

        // the game destroys the plugin's own object, so a hidden one does the ticking
        private class Watcher : MonoBehaviour
        {
            internal VagabondProbePlugin Probe;
            private void Update() { Probe.Vector(); Probe.Tick(); }
        }

        private float _nextVector;

        // the thrust line the vectoring test turns (unity/Editor/VagabondMod.cs), with the speed it happens at
        private void Vector()
        {
            if (Time.unscaledTime < _nextVector) return;
            _nextVector = Time.unscaledTime + .5f;
            foreach (var tip in FindObjectsOfType<Transform>())
            {
                if (tip.name != "vagabondVector") continue;
                var body = tip.GetComponentInParent<Rigidbody>();
                var angle = tip.localEulerAngles;
                Report(tip.GetInstanceID(), $"vector x={Mathf.DeltaAngle(0, angle.x):0} y={Mathf.DeltaAngle(0, angle.y):0} z={Mathf.DeltaAngle(0, angle.z):0} speed={(body ? Mathf.Round(body.velocity.magnitude / 10) * 10 : -1)}");
            }
        }

        private void Tick()
        {
            if (Time.unscaledTime < _next) return;
            _next = Time.unscaledTime + 2f;

            ProbeGauges();
            foreach (var behaviour in FindObjectsOfType<MonoBehaviour>())
            {
                var type = behaviour.GetType().Name;
                if (!Watched.Contains(type)) continue;

                var root = behaviour.transform.root;
                var text = $"{type} on {root.name}/{behaviour.name} enabled={behaviour.isActiveAndEnabled} {JsonUtility.ToJson(behaviour)}";
                var id = behaviour.GetInstanceID();
                Report(id, text);
            }
        }

        // The gauge was not among the running scripts, so look at every object of that name, hidden ones too: what is
        // on it, whether it is switched on, and what it shows.
        private void ProbeGauges()
        {
            foreach (var gauge in Resources.FindObjectsOfTypeAll<Transform>())
            {
                if (!gauge.name.StartsWith("nozzleGauge") || !gauge.gameObject.scene.IsValid()) continue;
                var parts = gauge.GetComponents<MonoBehaviour>().Select(b => b == null ? "missing script"
                    : $"{b.GetType().Name} enabled={b.enabled} {JsonUtility.ToJson(b)}");
                // Unity keeps a label's words in m_text or m_Text, so the serialized form shows them
                var shown = gauge.GetComponentsInChildren<MonoBehaviour>(true).Where(x => x != null)
                    .SelectMany(x => Regex.Matches(JsonUtility.ToJson(x), "\"m_[Tt]ext\":\"([^\"]*)\"").Cast<Match>())
                    .Select(m => m.Groups[1].Value);
                var above = string.Join("<", Enumerable.Range(0, 4).Aggregate(new List<Transform> { gauge },
                    (chain, _) => { if (chain[chain.Count - 1].parent) chain.Add(chain[chain.Count - 1].parent); return chain; })
                    .Select(t => t.name));
                Report(gauge.GetInstanceID(),
                    $"gauge {above} active={gauge.gameObject.activeInHierarchy} text=[{string.Join("|", shown)}] :: {string.Join(" ;; ", parts)}");
            }
        }

        private void Report(int id, string text)
        {
            if (_last.TryGetValue(id, out var before) && before == text) return;
            _last[id] = text;
            Logger.LogInfo("PROBE " + text);
        }
    }
}
