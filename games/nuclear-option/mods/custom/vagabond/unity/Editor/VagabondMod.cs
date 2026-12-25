// Makes the FS-53 Vagabond as its own aircraft, a copy of the VT-7 Vagrant wearing our model, and builds
// the .nobp. The model is plugin/vagabond.mesh, which ./build.sh writes (src/poc_mesh.py). Run through VagabondSetup: -executeMethod VagabondSetup.BuildMod
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using Blueprinter;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class VagabondMod
{
    private const string Key = "vagabond", Name = "FS-53 Vagabond", Code = "FS-53", Version = "0.3.1";
    private const string Folder = "Assets/Blueprinter/Mods/Vagabond";
    private const string Game = "Assets/Blueprinter/_donotship";
    private const string StockDefinition = Game + "/MonoBehaviour/VTOLTrainer1_PLACEHOLDER.asset";
    private const string StockPrefab = Game + "/GameObject/VTOLTrainer1_PLACEHOLDER.prefab";
    private const string CanopyPrefab = Game + "/GameObject/SmallFighter1_PLACEHOLDER.prefab";     // the Vortex

    private const string MeshFile = "Git/modr/games/nuclear-option/mods/custom/vagabond/plugin/vagabond.mesh";

    public static void Build()
    {
        var stock = Load<ScriptableObject>(StockDefinition);
        BlueprinterAssets.EnsureFolder(Folder);

        // made afresh each time, so the script stays the whole record of what differs from the Vagrant
        var definitionPath = $"{Folder}/{Key}.asset";
        var prefabPath = $"{Folder}/{Key}.prefab";
        Copy(StockDefinition, definitionPath);
        Copy(StockPrefab, prefabPath);
        var definition = Load<ScriptableObject>(definitionPath);
        var prefab = Load<GameObject>(prefabPath);

        var data = new SerializedObject(definition);
        Set(data, "m_Name", Key);
        Set(data, "jsonKey", Key);
        Set(data, "unitName", Name);
        Set(data, "code", Code);
        Set(data, "WorkshopTag", Name);
        data.FindProperty("unitPrefab").objectReferenceValue = prefab;
        data.ApplyModifiedPropertiesWithoutUndo();

        var relinked = prefab.GetComponentsInChildren<Component>(true)
            .Where(c => c != null)
            .Sum(c => Replace(new SerializedObject(c), stock, definition));
        CopyNozzleDisplays(prefab, definition);
        PrefabUtility.SavePrefabAsset(prefab);
        Debug.Log($"VAGABOND relinked {relinked} references in the prefab to the new definition");

        // objects can only be added to a prefab while its contents are open, not to the loaded asset
        var contents = PrefabUtility.LoadPrefabContents(prefabPath);
        var parts = Dress(contents);
        PrefabUtility.SaveAsPrefabAsset(contents, prefabPath);
        PrefabUtility.UnloadPrefabContents(contents);
        var saved = Load<GameObject>(prefabPath).transform.Find("VagabondModel");
        if (saved == null || saved.GetComponentsInChildren<MeshFilter>(true).Count(f => f.sharedMesh != null) != parts)
            throw new InvalidOperationException("the model was not saved in the prefab");

        AddToHangars(stock);
        AssetDatabase.SaveAssets();
        OpReferenceIndex.Refresh();

        var output = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".local/share/unity/nuclear-option/build");
        Directory.CreateDirectory(output);
        // Build() only logs when it fails, so no earlier file may be left to pass for this one's output
        foreach (var old in Directory.GetFiles(output, "*.nobp")) File.Delete(old);
        ModBuilder.Build("Vagabond", Name, Version, output);
        var built = Directory.GetFiles(output, "*.nobp");
        if (built.Length == 0) throw new InvalidOperationException("no .nobp was built");
        foreach (var file in built) Debug.Log($"VAGABOND built {file} ({new FileInfo(file).Length} bytes)");
    }

    // Our model hangs on the fuselage root, and the Vagrant's airframe is switched off under it. Its gear,
    // cockpit inside and pylons stay, and so do hit boxes and flight model.
    private static int Dress(GameObject aircraft)
    {
        SingleSeat(aircraft.transform);

        var keep = new Regex("gear_|wheel|_int(_|$)|tacscreen|throttle|joystick|wingPylon|pylon_fuselage");
        var hidden = 0;
        foreach (var renderer in aircraft.GetComponentsInChildren<Renderer>(true))
        {
            var mesh = renderer is SkinnedMeshRenderer skinned ? skinned.sharedMesh
                : renderer.TryGetComponent<MeshFilter>(out var filter) ? filter.sharedMesh : null;
            var name = mesh == null ? "" : mesh.name.Replace("_PLACEHOLDER", "");
            if (!name.StartsWith("VTOLTrainer1_") || keep.IsMatch(name)) continue;
            renderer.enabled = false;
            hidden++;
        }

        var model = new GameObject("VagabondModel");
        model.transform.SetParent(aircraft.transform, false);
        var shader = Shader.Find("Universal Render Pipeline/Lit") ?? throw new MissingReferenceException("URP Lit shader");
        var source = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), MeshFile);
        using (var reader = new BinaryReader(File.OpenRead(source)))
        {
            var groups = reader.ReadInt32();
            for (var i = 0; i < groups; i++)
            {
                var material = new Material(shader);
                material.SetColor("_BaseColor", new Color(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle()).gamma);
                material.SetFloat("_Metallic", reader.ReadSingle());
                material.SetFloat("_Smoothness", 1f - reader.ReadSingle());
                material.SetFloat("_Cull", 0f);     // both sides: the intake and nozzle tubes are seen from inside

                var vertices = new Vector3[reader.ReadInt32()];
                var normals = new Vector3[vertices.Length];
                for (var v = 0; v < vertices.Length; v++)
                {
                    vertices[v] = new Vector3(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle());
                    normals[v] = new Vector3(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle());
                }
                var triangles = new int[reader.ReadInt32()];
                for (var t = 0; t < triangles.Length; t++) triangles[t] = reader.ReadInt32();

                var part = new Mesh { indexFormat = IndexFormat.UInt32, vertices = vertices, normals = normals, triangles = triangles };
                part.RecalculateBounds();
                AssetDatabase.CreateAsset(part, $"{Folder}/{Key}_mesh{i}.asset");
                AssetDatabase.CreateAsset(material, $"{Folder}/{Key}_paint{i}.mat");

                var piece = new GameObject($"part{i}") { layer = aircraft.layer };
                piece.transform.SetParent(model.transform, false);
                piece.AddComponent<MeshFilter>().sharedMesh = part;
                piece.AddComponent<MeshRenderer>().sharedMaterial = material;
            }
            Debug.Log($"VAGABOND model: {groups} parts, {hidden} Vagrant renderers switched off");
            return groups;
        }
    }

    // One seat: the Vagrant's back seat, its crew member and rear canopy are switched off, and the front canopy
    // becomes the Vortex's. The Vortex parts take the place of the Vagrant's front ones, so they hang on its hinge.
    private static void SingleSeat(Transform aircraft)
    {
        Child(aircraft, "cockpit_R/WSO").gameObject.SetActive(false);
        Child(aircraft, "cockpit_R/canopyHinge_R").gameObject.SetActive(false);
        Child(aircraft, "cockpit_R/cockpit_R_int_simple").gameObject.SetActive(false);   // stood up through the spine

        var frame = Child(aircraft, "cockpit_R/cockpit_F/canopyHinge_F1/canopyHinge_F2/canopyFrame_F");
        var vortex = Child(Load<GameObject>(CanopyPrefab).transform, "liftFan/cockpit/canopyHinge/canopyFrame");
        Wear(frame, vortex);
        Wear(Child(frame, "canopy_F"), Child(vortex, "canopy"));
        Wear(Child(frame, "canopy_F_int"), Child(vortex, "canopy_int"));
        Wear(Child(frame, "canopyFrame_F_int"), Child(vortex, "canopyFrame_int"));
        Wear(Child(frame, "canopyFrame_F_int_simple"), Child(vortex, "canopyFrame_int"));
        frame.GetComponent<MeshCollider>().sharedMesh = vortex.GetComponent<MeshCollider>().sharedMesh;

        // the Vortex's place for it (0, 0.05, 4.63), seated on our nose as src/front.py does: up by the model's
        // lift (0.22, src/poc_mesh.py), down and tipped nose first by CANOPY_DROP and CANOPY_TILT
        frame.SetPositionAndRotation(aircraft.TransformPoint(new Vector3(0f, 0.061f, 4.63f)),
            aircraft.rotation * Quaternion.Euler(0.97f, 0f, 0f));
    }

    private static void Wear(Transform part, Transform from)
    {
        part.GetComponent<MeshFilter>().sharedMesh = from.GetComponent<MeshFilter>().sharedMesh;
        part.GetComponent<MeshRenderer>().sharedMaterials = from.GetComponent<MeshRenderer>().sharedMaterials;
    }

    private static Transform Child(Transform parent, string path) =>
        parent.Find(path) ?? throw new MissingReferenceException($"{parent.name} has no {path}");

    // The cockpit screen and HUD find the thrust nozzles by aircraft name ("sourceName" on NozzleGauge), so the
    // Vagrant's displays find nothing on a renamed copy and fail every frame. The Vagabond gets its own.
    // One display is named by the aircraft prefab, the other by its parameters asset, so that is copied as well.
    private static void CopyNozzleDisplays(GameObject aircraft, ScriptableObject definition)
    {
        var holders = aircraft.GetComponentsInChildren<Component>(true).Where(c => c != null)
            .Cast<UnityEngine.Object>().Append(definition).ToList();
        foreach (var path in Referenced(holders).Where(path => path.EndsWith(".asset")))
        {
            var asset = AssetDatabase.LoadMainAssetAtPath(path) as ScriptableObject;
            if (asset == null || !Referenced(new[] { asset }).Any(IsDisplay)) continue;
            var copy = Own(path, holders);
            holders.Add(copy);
            OwnPaint((ScriptableObject)copy);
        }

        var displays = Referenced(holders).Where(IsDisplay).ToArray();
        if (displays.Length != 2) throw new InvalidOperationException($"expected the screen and HUD, found {displays.Length} displays");
        foreach (var path in displays)
        {
            var copy = (GameObject)Own(path, holders);
            foreach (var gauge in Gauges(AssetDatabase.GetAssetPath(copy)))
            {
                var data = new SerializedObject(gauge);
                Set(data, "sourceName", Key);
                data.ApplyModifiedPropertiesWithoutUndo();
            }
            PrefabUtility.SavePrefabAsset(copy);
        }
    }

    // The Vagrant's paint schemes are links the builder cannot pack into a mod. The game needs at least one for
    // the player's faction (its Fly button fails without), so the Vagabond gets a flat grey one of its own for
    // each faction the Vagrant has.
    private static void OwnPaint(ScriptableObject parameters)
    {
        var texturePath = $"{Folder}/{Key}_grey.png";
        var texture = new Texture2D(4, 4);
        texture.SetPixels32(Enumerable.Repeat(new Color32(89, 95, 102, 255), 16).ToArray());
        File.WriteAllBytes(texturePath, texture.EncodeToPNG());
        AssetDatabase.ImportAsset(texturePath, ImportAssetOptions.ForceUpdate);

        var paintPath = $"{Folder}/{Key}_livery.asset";
        AssetDatabase.DeleteAsset(paintPath);
        var paint = ScriptableObject.CreateInstance("LiveryData") ?? throw new MissingMemberException("LiveryData");
        var look = new SerializedObject(paint);
        look.FindProperty("Texture").objectReferenceValue = Load<Texture2D>(texturePath);
        look.FindProperty("Glossiness").floatValue = 0.6f;
        look.ApplyModifiedPropertiesWithoutUndo();
        AssetDatabase.CreateAsset(paint, paintPath);

        var data = new SerializedObject(parameters);
        var liveries = data.FindProperty("liveries") ?? throw new MissingFieldException("liveries");
        var factions = new HashSet<UnityEngine.Object>();
        for (var i = 0; i < liveries.arraySize; i++)
            if (!factions.Add(liveries.GetArrayElementAtIndex(i).FindPropertyRelative("faction").objectReferenceValue))
                liveries.DeleteArrayElementAtIndex(i--);
        for (var i = 0; i < liveries.arraySize; i++)
        {
            var entry = liveries.GetArrayElementAtIndex(i);
            entry.FindPropertyRelative("name").stringValue = "Vagabond Grey";
            entry.FindPropertyRelative("assetReference.m_AssetGUID").stringValue = AssetDatabase.AssetPathToGUID(paintPath);
        }
        data.ApplyModifiedPropertiesWithoutUndo();
        Debug.Log($"VAGABOND paint: {liveries.arraySize} faction entries");
    }

    // copies a game asset into the mod and moves the holders' references over to the copy
    private static UnityEngine.Object Own(string path, IEnumerable<UnityEngine.Object> holders)
    {
        var copyPath = $"{Folder}/{Key}_{Path.GetFileName(path).Replace("_PLACEHOLDER", "")}";
        Copy(path, copyPath);
        // a copied asset keeps its local file ids, which pairs each old object with its twin
        var twins = AssetDatabase.LoadAllAssetsAtPath(copyPath).ToDictionary(LocalId);
        var count = 0;
        foreach (var holder in holders)
        {
            var data = new SerializedObject(holder);
            foreach (var property in References(data))
            {
                var old = property.objectReferenceValue;
                if (old == null || AssetDatabase.GetAssetPath(old) != path) continue;
                property.objectReferenceValue = twins[LocalId(old)];
                count++;
            }
            data.ApplyModifiedPropertiesWithoutUndo();
        }
        Debug.Log($"VAGABOND own copy {Path.GetFileName(copyPath)}: {count} references moved to it");
        return AssetDatabase.LoadMainAssetAtPath(copyPath);
    }

    private static string[] Referenced(IEnumerable<UnityEngine.Object> holders) =>
        holders.SelectMany(h => References(new SerializedObject(h)).Select(p => p.objectReferenceValue == null ? "" : AssetDatabase.GetAssetPath(p.objectReferenceValue)).ToArray())
            .Where(path => path.StartsWith(Game)).Distinct().ToArray();

    private static bool IsDisplay(string path) => path.EndsWith(".prefab") && Gauges(path).Any();

    private static IEnumerable<Component> Gauges(string prefabPath) =>
        Load<GameObject>(prefabPath).GetComponentsInChildren<Component>(true)
            .Where(c => c != null && c.GetType().Name == "NozzleGauge" && new SerializedObject(c).FindProperty("sourceName").stringValue != "");

    private static long LocalId(UnityEngine.Object asset)
    {
        AssetDatabase.TryGetGUIDAndLocalFileIdentifier(asset, out _, out long id);
        return id;
    }

    // every hangar that offers the Vagrant offers the Vagabond too
    private static void AddToHangars(UnityEngine.Object stock)
    {
        var targets = new Dictionary<string, List<string>>();
        foreach (var guid in AssetDatabase.FindAssets("t:ScriptableObject", new[] { Game + "/MonoBehaviour" }))
        {
            var unit = AssetDatabase.LoadMainAssetAtPath(AssetDatabase.GUIDToAssetPath(guid));
            if (unit == null) continue;
            var data = new SerializedObject(unit);
            var key = data.FindProperty("jsonKey")?.stringValue;
            var prefab = data.FindProperty("unitPrefab")?.objectReferenceValue as GameObject;
            if (string.IsNullOrEmpty(key) || prefab == null) continue;
            foreach (var hangar in prefab.GetComponentsInChildren<Component>(true))
            {
                if (hangar == null || hangar.GetType().Name != "Hangar" || !Refers(new SerializedObject(hangar), stock)) continue;
                if (!targets.TryGetValue(key, out var names)) targets[key] = names = new List<string>();
                names.Add(hangar.name.Replace("_PLACEHOLDER", ""));
            }
        }
        if (targets.Count == 0) throw new InvalidOperationException("no hangar offers the Vagrant");

        var path = Folder + "/OpAddAircraftToHangars.asset";
        AssetDatabase.DeleteAsset(path);
        var op = ScriptableObject.CreateInstance<OpAddAircraftToHangars>();
        op.aircraftJsonKey = Key;
        op.hangars = targets.Select(t => new OpAddAircraftToHangars.HangarTarget { hangarUnitJsonKey = t.Key, hangarNames = t.Value }).ToList();
        AssetDatabase.CreateAsset(op, path);
        foreach (var t in targets) Debug.Log($"VAGABOND hangars: {t.Key}: {string.Join(", ", t.Value)}");
    }

    private static T Load<T>(string path) where T : UnityEngine.Object =>
        AssetDatabase.LoadAssetAtPath<T>(path) ?? throw new FileNotFoundException(path);

    private static void Copy(string from, string to)
    {
        AssetDatabase.DeleteAsset(to);
        if (!AssetDatabase.CopyAsset(from, to)) throw new IOException($"could not copy {from}");
    }

    private static void Set(SerializedObject data, string field, string value)
    {
        var property = data.FindProperty(field) ?? throw new MissingFieldException(field);
        property.stringValue = value;
    }

    private static IEnumerable<SerializedProperty> References(SerializedObject data)
    {
        var property = data.GetIterator();
        while (property.Next(true))
            if (property.propertyType == SerializedPropertyType.ObjectReference)
                yield return property;
    }

    private static bool Refers(SerializedObject data, UnityEngine.Object target) =>
        References(data).Any(p => p.objectReferenceValue == target);

    private static int Replace(SerializedObject data, UnityEngine.Object from, UnityEngine.Object to)
    {
        var count = 0;
        foreach (var property in References(data))
        {
            if (property.objectReferenceValue != from) continue;
            property.objectReferenceValue = to;
            count++;
        }
        data.ApplyModifiedPropertiesWithoutUndo();
        return count;
    }
}
