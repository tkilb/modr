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
    private const string Key = "vagabond", Name = "FS-53 Vagabond", Code = "FS-53", Version = "0.29.0";
    private const string Folder = "Assets/Blueprinter/Mods/Vagabond";
    private const string Game = "Assets/Blueprinter/_donotship";
    private const string StockDefinition = Game + "/MonoBehaviour/VTOLTrainer1_PLACEHOLDER.asset";
    private const string StockPrefab = Game + "/GameObject/VTOLTrainer1_PLACEHOLDER.prefab";
    private const string CanopyPrefab = Game + "/GameObject/SmallFighter1_PLACEHOLDER.prefab";     // the Vortex

    private const string MeshFile = "Git/modr/games/nuclear-option/mods/custom/vagabond/plugin/vagabond.mesh";

    private const string VtolFile = "Git/modr/games/nuclear-option/mods/custom/vagabond/plugin/vagabond_vtol.bin";
    private const string HoverNozzle = "nozzle_FL";               // as tools/gear/VagabondGear.cs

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
        Tune(prefab, definition);
        PrefabUtility.SavePrefabAsset(prefab);
        Debug.Log($"VAGABOND relinked {relinked} references in the prefab to the new definition");

        // objects can only be added to a prefab while its contents are open, not to the loaded asset
        var contents = PrefabUtility.LoadPrefabContents(prefabPath);
        var parts = Dress(contents);
        PrefabUtility.SaveAsPrefabAsset(contents, prefabPath);
        PrefabUtility.UnloadPrefabContents(contents);
        var saved = Load<GameObject>(prefabPath).transform.Find("VagabondModel");
        if (saved == null || saved.GetComponentsInChildren<MeshFilter>(true).Count(f => f.sharedMesh != null && f.name.StartsWith("part")) != parts)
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

    // First pass at the flight model: Vagrant handling, Revoker performance. Every part stays where the Vagrant has
    // it and mass, wing area, joints, gear and hover jets grow together, which keeps turn and roll response close.
    // Masses in kg, thrust in N. The turbofan stays for the hover
    // jets' sake; AddAfterburners puts Burner on top of it.
    private const float EmptyMass = 13000f, Fuel = 6000f, WingArea = 85f, Thrust = 200000f, DragScale = 1.4f;
    private const float MaxWeight = 22000f, GLimit = 9f, AlphaLimit = 20f, MaxSpeed = 400f;     // m/s
    private const string RevokerPrefab = Game + "/GameObject/Fighter1_PLACEHOLDER.prefab";

    private static void Tune(GameObject aircraft, ScriptableObject definition)
    {
        var parts = aircraft.GetComponentsInChildren<Component>(true).Where(c => c != null).ToArray();
        float Total(string field) => parts.Sum(c => Floats(new SerializedObject(c)).Where(p => p.name == field).Sum(p => p.floatValue));

        var mass = EmptyMass / Total("mass");
        var fuel = Fuel / Total("fuelCapacity");
        var wing = WingArea / Total("wingArea");
        var thrust = Thrust / Total("staticThrust");

        var scales = new Dictionary<string, float>
        {
            { "mass", mass }, { "breakForce", mass }, { "breakTorque", mass }, { "springRate", mass },
            { "dampingRate", mass }, { "thrustMin", mass }, { "thrustMax", mass },
            { "fuelCapacity", fuel }, { "fuelConsumptionMin", fuel }, { "fuelConsumptionMax", fuel },
            { "wingArea", wing }, { "dragArea", DragScale }, { "staticThrust", thrust },
        };
        var values = new Dictionary<string, float> { { "gLimitPositive", GLimit }, { "alphaLimiter", AlphaLimit } };

        // the Revoker's engine keeps its thrust higher up and faster than the Vagrant's
        var altitude = Load<GameObject>(RevokerPrefab).GetComponentsInChildren<Component>(true).Where(c => c != null)
            .Select(c => new SerializedObject(c).FindProperty("altitudeThrust")).First(p => p != null).animationCurveValue;

        foreach (var part in parts)
        {
            var data = new SerializedObject(part);
            foreach (var property in Floats(data))
            {
                if (scales.TryGetValue(property.name, out var scale)) property.floatValue *= scale;
                else if (values.TryGetValue(property.name, out var value)) property.floatValue = value;
            }
            var ducted = data.FindProperty("thrustAtAirspeed");
            if (ducted != null) ducted.animationCurveValue = Scaled(ducted.animationCurveValue, thrust);
            var lapse = data.FindProperty("altitudeThrust");
            if (lapse != null) lapse.animationCurveValue = altitude;
            var speed = data.FindProperty("speedThrust");
            if (speed != null) speed.animationCurveValue = AnimationCurve.Constant(0f, 600f, 1f);
            data.ApplyModifiedPropertiesWithoutUndo();
        }

        var unit = new SerializedObject(definition);
        Number(unit, "mass", EmptyMass);
        Number(unit, "aircraftInfo.emptyWeight", EmptyMass);
        Number(unit, "aircraftInfo.maxWeight", MaxWeight);
        Number(unit, "aircraftInfo.maxSpeed", MaxSpeed * 3.6f);
        // the height it spawns at: where the hanging wheels just touch. The Vagrant's 1.7 would put ours in the ground
        var spawn = unit.FindProperty("spawnOffset") ?? throw new MissingFieldException("spawnOffset");
        var lowest = Mathf.Max(MainRadius - MainWheel.y, NoseRadius - NoseWheel.y);
        spawn.vector3Value = new Vector3(spawn.vector3Value.x, lowest + 0.01f, spawn.vector3Value.z);
        Debug.Log($"VAGABOND spawn height {spawn.vector3Value.y:0.00}");
        unit.ApplyModifiedPropertiesWithoutUndo();

        var parameters = new SerializedObject(unit.FindProperty("aircraftParameters").objectReferenceValue);
        if (!AssetDatabase.GetAssetPath(parameters.targetObject).StartsWith(Folder))
            throw new InvalidOperationException("the parameters asset is still the Vagrant's");
        Number(parameters, "aircraftGLimit", GLimit);
        Number(parameters, "maxSpeed", MaxSpeed);
        parameters.ApplyModifiedPropertiesWithoutUndo();

        Debug.Log($"VAGABOND flight: mass x{mass:0.00}, fuel x{fuel:0.00}, wing x{wing:0.00}, thrust x{thrust:0.00}");
    }

    private static IEnumerable<SerializedProperty> Floats(SerializedObject data)
    {
        var property = data.GetIterator();
        while (property.Next(true))
            if (property.propertyType == SerializedPropertyType.Float)
                yield return property;
    }

    private static AnimationCurve Scaled(AnimationCurve curve, float scale) => new AnimationCurve(curve.keys
        .Select(k => new Keyframe(k.time, k.value * scale, k.inTangent * scale, k.outTangent * scale)).ToArray());

    private static void Number(SerializedObject data, string field, float value)
    {
        var property = data.FindProperty(field) ?? throw new MissingFieldException(field);
        if (property.propertyType == SerializedPropertyType.Integer) property.intValue = Mathf.RoundToInt(value);
        else property.floatValue = value;
    }

    // Our model hangs on the fuselage root, and the Vagrant's airframe is switched off under it. Its gear,
    // cockpit inside and pylons stay, and so do hit boxes. Tune changes how it flies.
    private static int Dress(GameObject aircraft)
    {
        SingleSeat(aircraft.transform);
        MoveCockpit(aircraft.transform);
        MoveGear(aircraft.transform);

        var keep = new Regex("_int(_|$)|tacscreen|throttle|joystick|wingPylon|pylon_fuselage");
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
            // the gear doors, placed earlier by MoveGear, wear the skin's paint: that of the model part with the most triangles
            var skin = model.GetComponentsInChildren<MeshFilter>().OrderByDescending(f => f.sharedMesh.triangles.Length)
                .First().GetComponent<MeshRenderer>().sharedMaterial;
            var doors = aircraft.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.name.StartsWith($"{Key}_well_door")).ToArray();
            if (doors.Length != 6) throw new InvalidOperationException($"expected six gear doors, found {doors.Length}");
            foreach (var door in doors) door.sharedMaterial = skin;
            AddHoverParts(aircraft.transform, model.transform, shader);
            AddVectoring(aircraft.transform);          // first: the burners copy the main nozzle's thrust line
            AddAfterburners(aircraft.transform, model.transform);
            model.transform.localPosition = new Vector3(0f, 0f, Forward);
            VortexSounds(aircraft.transform, Load<GameObject>(CanopyPrefab));
            Debug.Log($"VAGABOND model: {groups} parts, {hidden} Vagrant renderers switched off");
            return groups;
        }
    }

    // The Vagrant's weight sits well ahead of where this airframe's belongs. Rather than move its mass, lift and
    // thrust (and so upset the hover), everything seen is moved this far forward over them.
    private const float Forward = 1.71f;

    // The nose leg hangs on cockpit_R, so it has no joint of its own to strengthen; only its spring and damper are
    // firmer than the scaled Vagrant's.
    private const float NoseSpring = 1.3f, NoseDamper = 1.6f;

    // Our gear's mounts, on the aircraft's axes with Forward counted in (docs/gear_in_game.md). The wheel centres are with the
    // strut hanging, .12 (main) and .10 (nose) below where it stands.
    private static readonly Vector3 MainHinge = new Vector3(0.84f, -0.48f, -1.89f), MainWheel = new Vector3(1.533f, -1.60f, -1.89f);
    private static readonly Vector3 NoseHinge = new Vector3(0f, -0.62f, 5.18f), NoseWheel = new Vector3(0f, -1.67f, 5.18f);
    private const float MainRadius = 0.368f, NoseRadius = 0.28f;
    private const string GearFile = "Git/modr/games/nuclear-option/mods/custom/vagabond/plugin/vagabond_gear.bin";

    // The game's three legs take our hinges, wheel centres and radii, and wear our parts (tools/gear_bin.py). They still
    // fold as the Vagrant's do: our own sequence needs the plugin.
    private static void MoveGear(Transform aircraft)
    {
        var parts = ReadGear();
        var shader = Shader.Find("Universal Render Pipeline/Lit") ?? throw new MissingReferenceException("URP Lit shader");
        Material Paint(string name, float shade)
        {
            var material = new Material(shader);
            material.SetColor("_BaseColor", new Color(shade, shade, shade));
            material.SetFloat("_Cull", 0f);
            AssetDatabase.CreateAsset(material, $"{Folder}/{Key}_{name}.mat");
            return material;
        }
        var metal = Paint("gear_metal", 0.5f);

        var moved = 0;
        var worn = 0;
        foreach (var component in aircraft.GetComponentsInChildren<Component>(true).Where(c => c != null).ToArray())
        {
            var data = new SerializedObject(component);
            var hinge = data.FindProperty("gearHinge")?.objectReferenceValue as Transform;
            if (data.FindProperty("foldDegrees") == null || hinge == null) continue;

            var nose = Mathf.Abs(aircraft.InverseTransformPoint(hinge.position).x) < 0.5f;
            var side = nose ? 0f : Mathf.Sign(aircraft.InverseTransformPoint(hinge.position).x);
            Vector3 Place(Vector3 v) => aircraft.TransformPoint(new Vector3(side * v.x, v.y, v.z));
            Transform Field(string name) => data.FindProperty(name)?.objectReferenceValue switch
            {
                Transform t => t,
                Component c => c.transform,
                GameObject g => g.transform,
                _ => throw new MissingFieldException(name),
            };

            var offset = Place(nose ? NoseHinge : MainHinge) - hinge.position;
            hinge.position += offset;
            var arms = data.FindProperty("movingParts");                // what the drag struts point at
            for (var i = 0; arms != null && i < arms.arraySize; i++)
                if (arms.GetArrayElementAtIndex(i).FindPropertyRelative("target").objectReferenceValue is Transform target
                    && !target.IsChildOf(hinge))
                    target.position += offset;

            Transform unsprung = Field("unsprung"), bumpStop = Field("bumpStop"), axle = Field("axle");
            var down = Place(nose ? NoseWheel : MainWheel) - axle.position;
            bumpStop.position += down;
            if (!unsprung.IsChildOf(bumpStop)) unsprung.position += down;
            data.FindProperty("wheelRadius").floatValue = nose ? NoseRadius : MainRadius;
            if (nose)                                                    // tougher for hard VTOL touchdowns
            {
                data.FindProperty("springRate").floatValue *= NoseSpring;
                data.FindProperty("dampingRate").floatValue *= NoseDamper;
            }
            // our fold: the nose 90 degrees forward, the mains 90 degrees out. The game turns a hinge about its own x,
            // so a main hinge goes under a frame whose x points forward
            var frame = new GameObject("vagabond_fold").transform;
            frame.SetParent(hinge.parent, false);
            frame.SetPositionAndRotation(hinge.position, aircraft.rotation * Quaternion.Euler(0f, nose ? 0f : -90f, 0f));
            var children = hinge.Cast<Transform>().ToArray();
            foreach (var child in children) child.SetParent(frame, true);
            hinge.SetParent(frame, false);
            hinge.localPosition = Vector3.zero;
            hinge.localRotation = Quaternion.identity;
            foreach (var child in children) child.SetParent(hinge, true);
            var fold = nose ? -90f : side * 90f;
            data.FindProperty("foldDegrees").floatValue = fold;
            data.FindProperty("hingeFoldMotion").vector3Value = Vector3.zero;
            data.FindProperty("strutRotation").floatValue = 0f;               // the Vagrant twists its wheels flat; ours do not
            data.FindProperty("strutRotationTransform").objectReferenceValue = null;
            data.ApplyModifiedPropertiesWithoutUndo();
            moved++;
            // for the gear plugin (tools/gear): the aircraft's frame as this leg's mount sees it, and under it where each
            // part stands with the gear down. The game splits the aircraft into its parts, so nothing can hang on the root
            var home = new GameObject("vagabond_home").transform;
            home.SetParent(frame, false);
            home.SetPositionAndRotation(aircraft.position, aircraft.rotation);
            void Rest(string name, Transform piece)
            {
                var mark = new GameObject(name).transform;
                mark.SetParent(home, false);
                mark.SetPositionAndRotation(piece.position, piece.rotation);
            }
            hinge.localEulerAngles = new Vector3(fold, 0f, 0f);
            Debug.Log($"VAGABOND fold x {side}: wheel up at {aircraft.InverseTransformPoint(axle.position):0.00}");
            hinge.localRotation = Quaternion.identity;

            // the wheels are the Revoker's own, textured, at our radius, in place of our unpainted copies
            var donor = Load<GameObject>(RevokerPrefab).GetComponentsInChildren<Component>(true).Where(c => c != null)
                .Select(c => new SerializedObject(c))
                .Where(d => d.FindProperty("gearHinge")?.objectReferenceValue is Transform h && d.FindProperty("wheels") != null
                    && Mathf.Abs(h.root.InverseTransformPoint(h.position).x) > 0.5f
                    && Mathf.Sign(h.root.InverseTransformPoint(h.position).x) == (side < 0f ? -1f : 1f))
                .First();
            Transform As(UnityEngine.Object o) => o is GameObject g ? g.transform : ((Component)o).transform;
            var wheel = As(data.FindProperty("wheels").GetArrayElementAtIndex(0).objectReferenceValue);
            var theirs = As(donor.FindProperty("wheels").GetArrayElementAtIndex(0).objectReferenceValue);
            Wear(wheel, theirs);
            wheel.localScale = theirs.localScale * ((nose ? NoseRadius : MainRadius) / donor.FindProperty("wheelRadius").floatValue);
            wheel.GetComponent<MeshRenderer>().enabled = true;
            var wheelName = nose ? "nose_wheel" : side < 0f ? "main_wheel-1" : "main_wheel1";
            wheel.name = $"vagabond_{wheelName}";
            Rest(wheelName, wheel);

            var attached = Field("attachedPart");
            foreach (var part in parts)
            {
                var name = part.Key;
                if (name.Contains("wheel")) continue;
                var door = name.StartsWith("well_door");
                var onNose = name.StartsWith("nose_") || name.StartsWith("well_door_nose");
                if (onNose != nose || (!nose && name.EndsWith("-1") != side < 0f)) continue;
                var under = name.Contains("wheel") || name.Contains("strut") || name.Contains("link_low") ? unsprung
                    : name.Contains("_ram_") || door ? attached : hinge;
                var corners = part.Value.Select(v => aircraft.TransformPoint(v + new Vector3(0f, 0f, Forward))).ToArray();
                var piece = new GameObject($"vagabond_{name}") { layer = aircraft.gameObject.layer };
                piece.transform.SetParent(under, false);
                var mesh = new Mesh
                {
                    vertices = corners.Select(piece.transform.InverseTransformPoint).ToArray(),
                    triangles = Enumerable.Range(0, corners.Length).ToArray(),
                };
                mesh.RecalculateNormals();
                mesh.RecalculateBounds();
                AssetDatabase.CreateAsset(mesh, $"{Folder}/{Key}_{name}.asset");
                piece.AddComponent<MeshFilter>().sharedMesh = mesh;
                piece.AddComponent<MeshRenderer>().sharedMaterial = metal;        // the doors are repainted with the model
                Rest(name, piece.transform);
                worn++;
            }
        }
        if (moved != 3) throw new InvalidOperationException($"expected three gear legs, moved {moved}");
        if (worn != parts.Keys.Count(n => !n.Contains("wheel"))) throw new InvalidOperationException($"{parts.Count} gear parts, {worn} hung on a leg");
        Debug.Log($"VAGABOND gear: moved to our mounts, {worn} parts on");
    }

    private static Dictionary<string, Vector3[]> ReadGear()
    {
        var source = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), GearFile);
        using var reader = new BinaryReader(File.OpenRead(source));
        var parts = new Dictionary<string, Vector3[]>();
        for (var i = reader.ReadInt32(); i > 0; i--)
        {
            var name = reader.ReadString();
            var corners = new Vector3[reader.ReadInt32()];
            for (var v = 0; v < corners.Length; v++) corners[v] = new Vector3(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle());
            parts.Add(name, corners);
        }
        return parts;
    }

    // The cockpit's inside, pilot, canopy and ladder go forward with the model. The cockpit parts themselves carry
    // mass, lift and hit boxes, and stay.
    private static void MoveCockpit(Transform aircraft)
    {
        bool Physical(Transform t) => t.GetComponents<Component>().Where(c => c != null).Any(c =>
        {
            var data = new SerializedObject(c);
            return data.FindProperty("wingArea") != null || data.FindProperty("dragArea") != null;
        });
        var front = Child(aircraft, "cockpit_R/cockpit_F");
        var seen = Child(aircraft, "cockpit_R").Cast<Transform>().Concat(front.Cast<Transform>())
            .Where(t => t != front && !Physical(t)).Append(Child(aircraft, "ladder")).ToArray();
        foreach (var t in seen) t.position += aircraft.TransformVector(new Vector3(0f, 0f, Forward));
        Debug.Log($"VAGABOND cockpit: moved forward {string.Join(" ", seen.Select(t => t.name))}");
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
        FrontHinge(aircraft, frame, vortex);
        VortexCockpit(aircraft, frame, vortex);
    }

    // The Vagrant's canopy swings to the side. Ours turns about the Vortex's pivot instead, ahead of the frame, so it
    // lifts from the back. The game turns the inner of the two hinges, which follows the outer one.
    private static void FrontHinge(Transform aircraft, Transform frame, Transform vortexFrame)
    {
        var outer = Child(aircraft, "cockpit_R/cockpit_F/canopyHinge_F1");
        Vector3 place = frame.position;
        var turn = frame.rotation;
        outer.SetPositionAndRotation(frame.TransformPoint(vortexFrame.InverseTransformPoint(vortexFrame.parent.position)),
            turn * Quaternion.Inverse(vortexFrame.rotation) * vortexFrame.parent.rotation);
        frame.SetPositionAndRotation(place, turn);

        SerializedProperty Angle(SerializedObject data) => data.FindProperty("canopyHinges")?.GetArrayElementAtIndex(0).FindPropertyRelative("hingeAngle");
        var angle = vortexFrame.GetComponents<Component>().Select(c => Angle(new SerializedObject(c))).First(a => a != null).floatValue;
        foreach (var component in frame.GetComponents<Component>())
        {
            var data = new SerializedObject(component);
            var property = Angle(data);
            if (property == null) continue;
            property.floatValue = angle;
            data.ApplyModifiedPropertiesWithoutUndo();
            Debug.Log($"VAGABOND canopy: front hinge, opens {angle} degrees");
        }
    }

    // The Vortex's panel, screen, controls, seat and pilot, each as far from our canopy as it is from the Vortex's.
    // The view follows the pilot's head.
    private static void VortexCockpit(Transform aircraft, Transform frame, Transform vortexFrame)
    {
        var ours = Child(aircraft, "cockpit_R/cockpit_F");
        var theirs = Child(Load<GameObject>(CanopyPrefab).transform, "liftFan/cockpit");

        Transform Move(string to, string from)     // a parent has to be moved before its children
        {
            Transform part = Child(ours, to), source = Child(theirs, from);
            part.localScale = source.localScale;
            part.SetPositionAndRotation(frame.TransformPoint(vortexFrame.InverseTransformPoint(source.position)),
                frame.rotation * Quaternion.Inverse(vortexFrame.rotation) * source.rotation);
            return part;
        }
        void Swap(string to, string from) => Wear(Move(to, from), Child(theirs, from));

        Swap("cockpit_F_int", "cockpit_int");
        Swap("cockpit_F_int/tacscreen", "cockpit_int/tacScreen");
        Swap("cockpit_F_int/joystick", "cockpit_int/joystick");
        Move("cockpit_F_int/throttlePivot", "cockpit_int/throttlePivot");
        Swap("cockpit_F_int/throttlePivot/throttle", "cockpit_int/throttlePivot/throttle");
        Swap("cockpit_F_int/warningLights", "cockpit_int/warningLights");
        Swap("cockpit_F_int/warningLightsTerrain", "cockpit_int/warningLightsTerrain");
        Swap("cockpit_F_int_simple", "cockpit_int_simple");
        var pilot = Move("pilot", "pilot");
        // the two pilots' skeletons differ, so line up the eyes, not the pilots
        Transform Eye(Transform root) => (Transform)root.GetComponentsInChildren<Component>(true).Where(c => c != null)
            .Select(c => new SerializedObject(c).FindProperty("cockpitViewPoint")).First(p => p != null).objectReferenceValue;
        pilot.position += frame.TransformPoint(vortexFrame.InverseTransformPoint(Eye(vortexFrame.root).position)) - Eye(aircraft).position;
        Swap("pilot/EjectionSeat", "pilot/EjectionSeat");


        // the screen's layout goes with its panel; it is the game's own, so nothing of it is copied
        UnityEngine.Object Layout(Transform panel) => panel.GetComponents<Component>()
            .Select(c => new SerializedObject(c).FindProperty("tacScreenUIPrefab")).First(p => p != null).objectReferenceValue;
        var layout = Layout(Child(theirs, "cockpit_int"));
        foreach (var component in Child(ours, "cockpit_F_int").GetComponents<Component>())
        {
            var data = new SerializedObject(component);
            var property = data.FindProperty("tacScreenUIPrefab");
            if (property == null) continue;
            property.objectReferenceValue = layout;
            data.ApplyModifiedPropertiesWithoutUndo();
        }
    }

    // TEST (0.17.0): does the Vagrant's turbofan honour thrust vectoring? Pitch only, the Ifrit's numbers. The thrust
    // line becomes a child of the swivelling transform, so vectoring and the hover swivel do not overwrite each other.
    // tools/probe logs the child's angle.
    // The lift fan's and hover vents' moving parts, shut. The gear plugin (tools/gear) opens them as far as the game has
    // swivelled its hover nozzle from the rest kept here. They hang with the still skin, so they break as it does
    private static void AddHoverParts(Transform aircraft, Transform model, Shader shader)
    {
        var nozzle = aircraft.GetComponentsInChildren<Transform>(true).First(t => t.name == HoverNozzle);
        var home = new GameObject("vagabond_vtol").transform;
        home.SetParent(model, false);
        var rest = new GameObject("vtol_rest").transform;
        rest.SetParent(home, false);
        rest.localRotation = nozzle.localRotation;
        var paints = new Dictionary<string, Material>();
        var source = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), VtolFile);
        using var reader = new BinaryReader(File.OpenRead(source));
        var count = reader.ReadInt32();
        for (var p = 0; p < count; p++)
        {
            var name = reader.ReadString();
            var vertices = new List<Vector3>();
            var normals = new List<Vector3>();
            var submeshes = new List<int[]>();
            var materials = new List<Material>();
            var groups = reader.ReadInt32();
            for (var g = 0; g < groups; g++)
            {
                var paint = new[] { reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle() };
                var key = string.Join(" ", paint);
                if (!paints.TryGetValue(key, out var material))
                {
                    material = new Material(shader);
                    material.SetColor("_BaseColor", new Color(paint[0], paint[1], paint[2]).gamma);
                    material.SetFloat("_Metallic", paint[3]);
                    material.SetFloat("_Smoothness", 1f - paint[4]);
                    material.SetFloat("_Cull", 0f);
                    AssetDatabase.CreateAsset(material, $"{Folder}/{Key}_vtol_paint{paints.Count}.mat");
                    paints[key] = material;
                }
                materials.Add(material);
                var first = vertices.Count;
                var here = reader.ReadInt32();
                for (var v = 0; v < here; v++)
                {
                    vertices.Add(new Vector3(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle()));
                    normals.Add(new Vector3(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle()));
                }
                var triangles = new int[reader.ReadInt32()];
                for (var t = 0; t < triangles.Length; t++) triangles[t] = first + reader.ReadInt32();
                submeshes.Add(triangles);
            }
            var mesh = new Mesh { indexFormat = IndexFormat.UInt32 };
            mesh.SetVertices(vertices);
            mesh.SetNormals(normals);
            mesh.subMeshCount = submeshes.Count;
            for (var g = 0; g < submeshes.Count; g++) mesh.SetTriangles(submeshes[g], g);
            mesh.RecalculateBounds();
            AssetDatabase.CreateAsset(mesh, $"{Folder}/{Key}_vtol_{name}.asset");
            var piece = new GameObject($"vtol_{name}") { layer = aircraft.gameObject.layer };
            piece.transform.SetParent(home, false);
            piece.AddComponent<MeshFilter>().sharedMesh = mesh;
            piece.AddComponent<MeshRenderer>().sharedMaterials = materials.ToArray();
        }
        Debug.Log($"VAGABOND vtol: {count} moving parts, opened by {nozzle.name}");
    }

    private static void AddVectoring(Transform aircraft)
    {
        var parts = aircraft.GetComponentsInChildren<Component>(true).Where(c => c != null).ToArray();
        var engine = new SerializedObject(parts.Single(c => new SerializedObject(c).FindProperty("thrustVectoringMaxAirspeed") != null
            && new SerializedObject(c).FindProperty("staticThrust") != null));
        var main = new SerializedObject(parts.Single(c => c.name.StartsWith("nozzle_main") && new SerializedObject(c).FindProperty("thrustProportion") != null));
        var line = (Transform)main.FindProperty("thrustTransform").objectReferenceValue;

        var tip = new GameObject("vagabondVector").transform;
        tip.SetParent(line, false);
        main.FindProperty("thrustTransform").objectReferenceValue = tip;
        main.ApplyModifiedPropertiesWithoutUndo();

        engine.FindProperty("thrustVectoring").vector3Value = new Vector3(15f, 0f, 0f);
        engine.FindProperty("thrustVectoringGain").vector3Value = new Vector3(2f, 0f, 0f);
        engine.FindProperty("thrustVectoringMaxAirspeed").floatValue = 250f;
        var turned = engine.FindProperty("vectoringTransforms");
        turned.arraySize = 1;
        turned.GetArrayElementAtIndex(0).objectReferenceValue = tip;
        engine.ApplyModifiedPropertiesWithoutUndo();
        Debug.Log($"VAGABOND vectoring: {tip.name} under {line.name}");
    }

    // An afterburner is lit by a turbojet's nozzle, and the Vagrant has a turbofan, which its hover jets need. So a
    // second engine with no thrust of its own, a copy of the Vortex's, only drives two burners beside the real one.
    // Their thrust leaves through the rear nozzle's transform, so it swivels with it; the flames stay on our exits
    // (src/build.py prints where).
    private const float Burner = 20000f;
    private static readonly Vector3 Exit = new Vector3(0.57f, -0.07f, -8.13f);

    private static void AddAfterburners(Transform aircraft, Transform model)
    {
        var vortex = Load<GameObject>(CanopyPrefab);
        Component[] With(Transform root, string field) => root.GetComponentsInChildren<Component>(true)
            .Where(c => c != null && new SerializedObject(c).FindProperty(field) != null).ToArray();

        var donorJet = With(vortex.transform, "turbineSpoolAudio").First();
        var donor = With(vortex.transform, "afterburners").Select(c => new SerializedObject(c).FindProperty("afterburners"))
            .First(list => list.arraySize > 0).GetArrayElementAtIndex(0);
        var main = With(aircraft, "afterburners").First(c => c.name.StartsWith("nozzle_main"));
        var part = (Component)new SerializedObject(main).FindProperty("part").objectReferenceValue;

        var holder = new GameObject("burnerDriver") { layer = main.gameObject.layer };
        holder.transform.SetParent(part.transform, false);
        AudioSource Silent()
        {
            var sound = holder.AddComponent<AudioSource>();
            sound.playOnAwake = false;
            sound.mute = true;
            return sound;
        }
        var jet = holder.AddComponent(donorJet.GetType());
        EditorUtility.CopySerialized(donorJet, jet);
        var nozzle = holder.AddComponent(main.GetType());
        EditorUtility.CopySerialized(main, nozzle);

        var engine = new SerializedObject(jet);
        SerializedProperty Field(SerializedObject of, string name) => of.FindProperty(name) ?? throw new MissingFieldException(name);
        void Refs(SerializedObject of, string field, params UnityEngine.Object[] values)
        {
            var list = Field(of, field);
            list.arraySize = values.Length;
            for (var i = 0; i < values.Length; i++) list.GetArrayElementAtIndex(i).objectReferenceValue = values[i];
        }
        Field(engine, "maxThrust").floatValue = 1f;
        Field(engine, "maxSpeed").floatValue = 2000f;
        foreach (var name in new[] { "fuelConsumptionMin", "fuelConsumptionMax", "turbineAudioVolume" })
            Field(engine, name).floatValue = 0f;
        Field(engine, "turbineSpoolAudio").objectReferenceValue = Silent();
        Field(engine, "turbineIntakeAudio").objectReferenceValue = Silent();
        Refs(engine, "nozzles", nozzle);
        Refs(engine, "vectoringTransforms");
        Refs(engine, "criticalParts", part);
        engine.ApplyModifiedPropertiesWithoutUndo();

        var wiring = new SerializedObject(nozzle);
        Field(wiring, "turbojet").objectReferenceValue = jet;
        Field(wiring, "engine").objectReferenceValue = null;
        Field(wiring, "thrustProportion").floatValue = 1f;
        Field(wiring, "pitchThrust").floatValue = 0f;
        var burners = Field(wiring, "afterburners");
        burners.arraySize = 2;
        for (var i = 0; i < 2; i++)
        {
            var burner = burners.GetArrayElementAtIndex(i);
            burner.boxedValue = donor.boxedValue;
            var exit = aircraft.TransformPoint(new Vector3(i == 0 ? -Exit.x : Exit.x, Exit.y, Exit.z));
            Renderer Flame(string field, float scale)
            {
                var source = (Renderer)donor.FindPropertyRelative(field).objectReferenceValue;
                var copy = UnityEngine.Object.Instantiate(source.gameObject, model);
                copy.name = source.name + (i == 0 ? "_L" : "_R");
                copy.transform.SetPositionAndRotation(exit, aircraft.rotation);
                copy.transform.localScale = Vector3.Scale(source.transform.localScale, new Vector3(scale, scale, 1f));
                return copy.GetComponent<Renderer>();
            }
            AudioSource Sound(string field)
            {
                var speaker = new GameObject($"{field}_{i}");
                speaker.transform.SetParent(model, false);
                speaker.transform.position = exit;
                var sound = speaker.AddComponent<AudioSource>();
                EditorUtility.CopySerialized(donor.FindPropertyRelative(field).objectReferenceValue, sound);
                return sound;
            }
            burner.FindPropertyRelative("flameRenderer").objectReferenceValue = Flame("flameRenderer", 0.55f);
            burner.FindPropertyRelative("nozzleGlowRenderer").objectReferenceValue = Flame("nozzleGlowRenderer", 0.45f);
            burner.FindPropertyRelative("source").objectReferenceValue = Sound("source");
            burner.FindPropertyRelative("distantSource").objectReferenceValue = Sound("distantSource");
            burner.FindPropertyRelative("thrustDirection").objectReferenceValue = Field(wiring, "thrustTransform").objectReferenceValue;
            burner.FindPropertyRelative("thrust").floatValue = Burner / 2;
            burner.FindPropertyRelative("afterburnerVolume").floatValue /= 2;
        }
        wiring.ApplyModifiedPropertiesWithoutUndo();
        Debug.Log("VAGABOND afterburners added, the turbofan kept");
    }

    // The Vortex's jet and fan sounds on the Vagrant's engine and thrust system.
    private static void VortexSounds(Transform aircraft, GameObject vortex)
    {
        string Plain(UnityEngine.Object clip) => clip.name.Replace("_PLACEHOLDER", "");
        var clips = AssetDatabase.GetDependencies(AssetDatabase.GetAssetPath(vortex))
            .Select(path => AssetDatabase.LoadAssetAtPath<AudioClip>(path)).Where(c => c != null)
            .GroupBy(Plain).ToDictionary(g => g.Key, g => g.First());
        // the Vagrant's two front posts sound as the Vortex's lift fan
        var fans = new Dictionary<string, string>
        {
            { "medusa_thrust", "Jet_Bougie_Fan_Exhaust" }, { "medusa_intake", "Jet_Bougie_Fan_Intake" },
            { "Jet_Beef1_Turbine_Intake", "Jet_Bougie_Turbine_Intake" },
        };
        var swapped = 0;
        foreach (var component in aircraft.GetComponentsInChildren<Component>(true).Where(c => c != null))
        {
            var data = new SerializedObject(component);
            foreach (var property in References(data))
            {
                if (!(property.objectReferenceValue is AudioClip clip)) continue;
                var name = Plain(clip);
                if (!fans.TryGetValue(name, out var other)) other = name.Replace("Jet_Common_", "Jet_Bougie_");
                if (other == name || !clips.TryGetValue(other, out var replacement)) continue;
                property.objectReferenceValue = replacement;
                swapped++;
            }
            data.ApplyModifiedPropertiesWithoutUndo();
        }
        Debug.Log($"VAGABOND sounds: {swapped} clips are the Vortex's");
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
        if (displays.Length != 3) throw new InvalidOperationException($"expected the screen and both HUDs, found {displays.Length} displays");
        foreach (var path in displays)
        {
            var copy = (GameObject)Own(path, holders);
            FitThrottle(AssetDatabase.GetAssetPath(copy));
            foreach (var gauge in Gauges(AssetDatabase.GetAssetPath(copy)))
            {
                var data = new SerializedObject(gauge);
                Set(data, "sourceName", Key);
                // never fade; tools/hud hides it at 0 degrees, finding it by the label's name
                var fade = data.FindProperty("fade");
                var label = (data.FindProperty("label") ?? data.FindProperty("nozzleText"))?.objectReferenceValue as Component;
                if (fade != null && label != null)
                {
                    fade.boolValue = false;
                    var faded = data.FindProperty("fadeRenderers");     // the Vortex's cockpit gauge lists none
                    if (faded != null) faded.arraySize = 0;
                    label.gameObject.name = "vagabondNozzleText";
                    EditorUtility.SetDirty(label.gameObject);
                }
                data.ApplyModifiedPropertiesWithoutUndo();
            }
            // the builder cannot link to a part inside these of the game's prefabs, so the mod carries its own
            var parts = copy.GetComponentsInChildren<Component>(true).Where(c => c != null).Cast<UnityEngine.Object>().ToList();
            foreach (var inner in Referenced(parts).Where(p => Path.GetFileName(p).StartsWith(Unlinkable))) Own(inner, parts);
            PrefabUtility.SavePrefabAsset(copy);
        }
    }

    // Teaches a HUD's throttle gauge the Vortex's DRY, MIL and AFTERBURNER ranges. The gauge itself stays the
    // Vagrant's: the flat and cockpit HUDs both draw one, and only the Vagrant's two line up as one.
    private static void FitThrottle(string path)
    {
        Component Throttle(GameObject root) => root.GetComponentsInChildren<Component>(true)
            .FirstOrDefault(c => c != null && new SerializedObject(c).FindProperty("throttleRegions") != null);

        var contents = PrefabUtility.LoadPrefabContents(path);
        try
        {
            var ours = Throttle(contents);
            if (ours == null) return;                                       // the cockpit screen
            var kind = contents.name.Contains("Physical") ? "PhysicalHUDExtras" : "HUDExtras";
            var theirs = new SerializedObject(Throttle(Load<GameObject>($"{Game}/GameObject/SmallFighter1_{kind}_PLACEHOLDER.prefab")));
            var data = new SerializedObject(ours);
            data.CopyFromSerializedProperty(theirs.FindProperty("afterburner"));
            data.CopyFromSerializedProperty(theirs.FindProperty("throttleRegions"));
            var pivot = data.FindProperty("throttleBoundaryPivot");       // the flat gauge has none to mark MIL with
            if (pivot.objectReferenceValue == null)
            {
                var source = (Transform)theirs.FindProperty("throttleBoundaryPivot").objectReferenceValue;
                var copy = UnityEngine.Object.Instantiate(source.gameObject, ours.transform);
                copy.name = source.name;
                pivot.objectReferenceValue = copy.transform;
            }
            data.ApplyModifiedPropertiesWithoutUndo();
            PrefabUtility.SaveAsPrefabAsset(contents, path);
            Debug.Log($"VAGABOND throttle: afterburner ranges on {contents.name}");
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(contents);
        }
    }

    private const string Unlinkable = "Physical";     // the cockpit HUD's gauges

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
            // by field, not class: the cockpit's own HUD has another kind of gauge
            .Where(c => c != null && !string.IsNullOrEmpty(new SerializedObject(c).FindProperty("sourceName")?.stringValue));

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
