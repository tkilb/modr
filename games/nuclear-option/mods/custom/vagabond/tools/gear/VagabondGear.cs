using System.Collections.Generic;
using System.IO;
using System.Linq;
using BepInEx;
using UnityEngine;

namespace VagabondGear
{
    // Plays the Vagabond's own gear motion. The game only swings each leg's hinge; how far it has swung is read as the
    // progress, and every leg part, wheel and door is put where the Blender timeline has it at that progress. With the
    // gear down nothing is touched, so suspension, steering and wheel spin stay the game's.
    [BepInPlugin("tylerkilburn.nuclearoption.vagabondgear", "Vagabond gear", "0.4.0")]
    public class VagabondGearPlugin : BaseUnityPlugin
    {
        private void Awake()
        {
            // the game destroys the plugin's own object, so a hidden one does the ticking
            var host = new GameObject("VagabondGear") { hideFlags = HideFlags.HideAndDontSave };
            DontDestroyOnLoad(host);
            host.AddComponent<Player>().Load(Logger);
            Logger.LogInfo("Vagabond gear loaded.");
        }

        private class Part
        {
            internal Transform Piece, Rest, Hinge;
            internal Matrix4x4[] Frames;
            internal Vector3 HomePosition;
            internal Quaternion HomeRotation;
            internal bool Driven;
            internal float Radius;                                   // of a wheel, otherwise 0
            internal Quaternion Held;                                // a wheel's turn when it last touched the ground
        }

        private class Player : MonoBehaviour
        {
            private const float Forward = 1.71f, Fold = 90f;          // as unity/Editor/VagabondMod.cs
            private const float NoseRadius = .28f, MainRadius = .368f, Gap = .15f;
            private const string HoverNozzle = "nozzle_FL";           // as unity/Editor/VagabondMod.cs
            private const float HoverStart = 3f, HoverSeconds = 1.5f;  // degrees of swivel that open the doors, and how long they take
            private readonly Dictionary<string, Matrix4x4[]> _vtolFrames = new Dictionary<string, Matrix4x4[]>();
            private readonly Dictionary<Transform, Hover> _hovers = new Dictionary<Transform, Hover>();
            private const float Reach = 4f;                           // further than any part travels, nearer than the next aircraft
            private readonly Dictionary<string, Matrix4x4[]> _frames = new Dictionary<string, Matrix4x4[]>();
            private readonly Dictionary<Transform, List<Part>> _legs = new Dictionary<Transform, List<Part>>();
            private BepInEx.Logging.ManualLogSource _log;
            private float _next;

            internal void Load(BepInEx.Logging.ManualLogSource log)
            {
                _log = log;
                Read("frames", _frames);
                Read("vtol", _vtolFrames);
            }

            private static void Read(string resource, Dictionary<string, Matrix4x4[]> into)
            {
                var shift = Matrix4x4.Translate(new Vector3(0f, 0f, Forward));    // model space to the aircraft's
                using var reader = new BinaryReader(typeof(Player).Assembly.GetManifestResourceStream(resource));
                var count = reader.ReadInt32();
                var steps = reader.ReadInt32();
                for (var p = 0; p < count; p++)
                {
                    var name = reader.ReadString();
                    var frames = new Matrix4x4[steps];
                    for (var i = 0; i < steps; i++)
                    {
                        var m = Matrix4x4.identity;
                        for (var r = 0; r < 3; r++)
                            for (var c = 0; c < 4; c++) m[r, c] = reader.ReadSingle();
                        frames[i] = shift * m * shift.inverse;
                    }
                    into[name] = frames;
                }
            }

            private void OnEnable() => Application.onBeforeRender += Apply;
            private void OnDisable() => Application.onBeforeRender -= Apply;

            // the hover's doors: all of one aircraft's hang under its own "vagabond_vtol"
            private class Hover
            {
                internal Transform Rest, Nozzle;
                internal float Open, Shown = -1f;                        // 0 shut, 1 as in the hover
                internal List<(Transform Piece, Matrix4x4[] Frames)> Parts;
            }

            private void AdoptHover(Transform home)
            {
                var nozzle = FindObjectsOfType<Transform>(true).Where(t => t.name == HoverNozzle)
                    .OrderBy(t => (t.position - home.position).sqrMagnitude).FirstOrDefault();
                var rest = home.Find("vtol_rest");
                if (nozzle == null || rest == null)
                {
                    _log.LogWarning("hover doors: no nozzle to follow");
                    return;
                }
                var parts = new List<(Transform, Matrix4x4[])>();
                foreach (Transform piece in home)
                    if (piece.name.StartsWith("vtol_") && _vtolFrames.TryGetValue(piece.name.Substring(5), out var frames))
                        parts.Add((piece, frames));
                _hovers[home] = new Hover { Rest = rest, Nozzle = nozzle, Parts = parts };
                _log.LogInfo($"moving {parts.Count} hover doors with {nozzle.name}");
            }

            private void Swing()
            {
                foreach (var hover in _hovers.Values)
                {
                    if (hover.Nozzle == null || hover.Rest == null) continue;
                    var target = Quaternion.Angle(hover.Rest.localRotation, hover.Nozzle.localRotation) > HoverStart ? 1f : 0f;
                    hover.Open = Mathf.MoveTowards(hover.Open, target, Time.deltaTime / HoverSeconds);
                    if (Mathf.Approximately(hover.Open, hover.Shown)) continue;
                    hover.Shown = hover.Open;
                    foreach (var (piece, frames) in hover.Parts)
                    {
                        if (piece == null) continue;
                        var at = hover.Open * (frames.Length - 1);
                        var i = Mathf.Min((int)at, frames.Length - 2);
                        Matrix4x4 a = frames[i], b = frames[i + 1];
                        piece.localPosition = Vector3.Lerp(a.GetColumn(3), b.GetColumn(3), at - i);
                        piece.localRotation = Quaternion.Slerp(a.rotation, b.rotation, at - i);
                    }
                }
            }

            private void LateUpdate()
            {
                Swing();
                Apply();
                if (Time.unscaledTime < _next) return;
                _next = Time.unscaledTime + 1f;
                foreach (var gone in _legs.Keys.Where(h => h == null).ToArray()) _legs.Remove(gone);
                foreach (var gone in _hovers.Keys.Where(h => h == null).ToArray()) _hovers.Remove(gone);
                foreach (var home in FindObjectsOfType<Transform>().Where(t => t.name == "vagabond_vtol" && !_hovers.ContainsKey(t)).ToArray())
                    AdoptHover(home);
                var fresh = FindObjectsOfType<Transform>().Where(t => t.name == "vagabond_home" && !_legs.ContainsKey(t)).ToArray();
                if (fresh.Length == 0) return;
                var pieces = FindObjectsOfType<Transform>(true).Where(t => t.name.StartsWith("vagabond_")).ToLookup(t => t.name);
                foreach (var home in fresh) Adopt(home, pieces);
            }

            // one leg with its doors. The game splits the aircraft into parts, so a piece is found by its name, nearest to
            // where it stands with the gear down: that one is this aircraft's
            private void Adopt(Transform home, ILookup<string, Transform> pieces)
            {
                var hinge = home.parent.Cast<Transform>().FirstOrDefault(t => t.name.StartsWith("gearHinge"));
                var parts = new List<Part>();
                foreach (Transform rest in home)
                {
                    var name = rest.name;
                    var piece = pieces[$"vagabond_{name}"].OrderBy(t => (t.position - rest.position).sqrMagnitude)
                        .FirstOrDefault(t => Vector3.Distance(t.position, rest.position) < Reach);
                    if (piece == null || hinge == null || !_frames.TryGetValue(name, out var frames))
                    {
                        _log.LogWarning($"gear part {name} not found");
                        continue;
                    }
                    parts.Add(new Part
                    {
                        Piece = piece, Rest = rest, Hinge = hinge, Frames = frames,
                        HomePosition = piece.localPosition, HomeRotation = piece.localRotation,
                        Radius = !name.Contains("wheel") ? 0f : name.StartsWith("nose") ? NoseRadius : MainRadius, Held = piece.localRotation,
                    });
                }
                _legs[home] = parts;
                _log.LogInfo($"moving {parts.Count} gear parts and doors at {hinge?.name}");
            }

            private void Apply()
            {
                foreach (var pair in _legs)
                {
                    var home = pair.Key;                                    // the aircraft's frame, riding this leg's mount
                    if (home == null) continue;
                    foreach (var part in pair.Value)
                    {
                        if (part.Piece == null || part.Hinge == null) continue;
                        var progress = Mathf.Clamp01(Quaternion.Angle(Quaternion.identity, part.Hinge.localRotation) / Fold);
                        if (progress < 0.002f)
                        {
                            // the game keeps a wheel turning in the air: hold it there, unless the ground is just under it
                            if (part.Radius > 0f && !part.Driven)
                            {
                                if (Physics.Raycast(part.Piece.position, -home.up, part.Radius + Gap, ~0, QueryTriggerInteraction.Ignore))
                                    part.Held = part.Piece.localRotation;
                                else part.Piece.localRotation = part.Held;
                            }
                            if (!part.Driven) continue;
                            part.Piece.localPosition = part.HomePosition;
                            part.Piece.localRotation = part.HomeRotation;
                            part.Driven = false;
                            continue;
                        }
                        var at = progress * (part.Frames.Length - 1);
                        var i = Mathf.Min((int)at, part.Frames.Length - 2);
                        Matrix4x4 a = part.Frames[i], b = part.Frames[i + 1];
                        var position = Vector3.Lerp(a.GetColumn(3), b.GetColumn(3), at - i);
                        var rotation = Quaternion.Slerp(a.rotation, b.rotation, at - i);
                        part.Piece.SetPositionAndRotation(
                            home.TransformPoint(position + rotation * part.Rest.localPosition),
                            home.rotation * rotation * part.Rest.localRotation);
                        part.Driven = true;
                    }
                }
            }
        }
    }
}
