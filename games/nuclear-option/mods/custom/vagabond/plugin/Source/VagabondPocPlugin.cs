using System;
using System.IO;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using BepInEx;
using BepInEx.Logging;
using UnityEngine;
using UnityEngine.Rendering;

namespace VagabondPoc
{
    // Proof of concept: draws the Vagabond over every VT-7 Vagrant. Flight model, hit boxes, gear and
    // weapons stay the Vagrant's. Uses only Unity calls and asset names; nothing from the game's code.
    [BepInPlugin("tylerkilburn.nuclearoption.vagabondpoc", "Vagabond POC", "0.1.0")]
    public class VagabondPocPlugin : BaseUnityPlugin
    {
        private void Awake()
        {
            var host = new GameObject("VagabondPoc") { hideFlags = HideFlags.HideAndDontSave };
            DontDestroyOnLoad(host);
            var swapper = host.AddComponent<Swapper>();
            swapper.Log = Logger;
            swapper.MeshPath = Path.Combine(Path.GetDirectoryName(Info.Location), "vagabond.mesh");
            Logger.LogInfo("Vagabond POC loaded.");
        }
    }

    public class Swapper : MonoBehaviour
    {
        private const string Root = "VTOLTrainer1_fuselage";
        private const string Child = "VagabondPocModel";
        // what stays visible of the Vagrant: gear, cockpit inside and pylons
        private static readonly Regex Keep = new Regex("gear_|wheel|_int(_|$)|tacscreen|throttle|joystick|wingPylon|pylon_fuselage");

        internal ManualLogSource Log;
        internal string MeshPath;
        private List<Part> _parts;
        private readonly HashSet<int> _seen = new HashSet<int>();
        private float _next;

        private struct Part { public Mesh Mesh; public Color Color; public float Metal, Smooth; }

        private void Update()
        {
            if (Time.unscaledTime < _next) return;
            _next = Time.unscaledTime + 1f;
            try { Scan(); }
            catch (Exception e)
            {
                Log.LogError("Vagabond POC stopped: " + e);
                enabled = false;
            }
        }

        // The game does not keep the Vagrant's parts under its fuselage, so they are found by mesh name anywhere.
        // Every Vagrant is drawn over, so hiding them all is right (broken-off pieces vanish too).
        private void Scan()
        {
            foreach (var renderer in FindObjectsOfType<Renderer>())
            {
                var name = MeshName(renderer);
                if (!name.StartsWith("VTOLTrainer1_")) continue;
                if (_seen.Add(renderer.GetInstanceID()))
                    Log.LogInfo($"{(Keep.IsMatch(name) ? "keep" : "hide")} {name} at {Path_(renderer.transform)}");
                if (!Keep.IsMatch(name)) renderer.forceRenderingOff = true;
                if (name == Root && renderer.transform.Find(Child) == null) Attach(renderer);
            }
        }

        private static string Path_(Transform t) => t.parent == null ? t.name : Path_(t.parent) + "/" + t.name;

        private static string MeshName(Renderer renderer)
        {
            var mesh = renderer is SkinnedMeshRenderer skinned
                ? skinned.sharedMesh
                : renderer.TryGetComponent<MeshFilter>(out var filter) ? filter.sharedMesh : null;
            return mesh == null ? "" : mesh.name;
        }

        private void Attach(Renderer stock)
        {
            if (_parts == null) _parts = Load(MeshPath);
            var model = new GameObject(Child);
            model.transform.SetParent(stock.transform, false);

            foreach (var part in _parts)
            {
                var piece = new GameObject("part") { layer = stock.gameObject.layer };
                piece.transform.SetParent(model.transform, false);
                piece.AddComponent<MeshFilter>().sharedMesh = part.Mesh;
                piece.AddComponent<MeshRenderer>().sharedMaterial = Paint(stock.sharedMaterial, part);
            }
            var used = model.GetComponentInChildren<MeshRenderer>().sharedMaterial.shader.name;
            Log.LogInfo($"Vagabond drawn over {Path_(stock.transform)}: {_parts.Count} parts, shader '{used}'.");
        }

        // A plain lit shader if the game ships one: the Vagrant's own takes no flat colour and came out gold.
        // Otherwise a copy of the Vagrant's material with its textures taken off.
        private static Material Paint(Material stock, Part part)
        {
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            var material = lit != null ? new Material(lit) : new Material(stock);
            if (lit == null)
                foreach (var property in material.GetTexturePropertyNames()) material.SetTexture(property, null);
            material.SetColor("_BaseColor", part.Color);
            material.SetFloat("_Metallic", part.Metal);
            material.SetFloat("_Smoothness", part.Smooth);
            return material;
        }

        private static List<Part> Load(string path)
        {
            var parts = new List<Part>();
            using (var reader = new BinaryReader(File.OpenRead(path)))
            {
                for (var count = reader.ReadInt32(); count > 0; count--)
                {
                    var part = new Part
                    {
                        Color = new Color(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle()).gamma,
                        Metal = reader.ReadSingle(),
                        Smooth = 1f - reader.ReadSingle()
                    };
                    var vertices = new Vector3[reader.ReadInt32()];
                    var normals = new Vector3[vertices.Length];
                    for (var i = 0; i < vertices.Length; i++)
                    {
                        vertices[i] = new Vector3(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle());
                        normals[i] = new Vector3(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle());
                    }
                    var triangles = new int[reader.ReadInt32()];
                    for (var i = 0; i < triangles.Length; i++) triangles[i] = reader.ReadInt32();
                    part.Mesh = new Mesh { indexFormat = IndexFormat.UInt32, hideFlags = HideFlags.HideAndDontSave };
                    part.Mesh.vertices = vertices;
                    part.Mesh.normals = normals;
                    part.Mesh.triangles = triangles;
                    part.Mesh.RecalculateBounds();
                    parts.Add(part);
                }
            }
            return parts;
        }
    }
}
