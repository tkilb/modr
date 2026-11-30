using System;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using BepInEx;
using BepInEx.Configuration;
using BepInEx.Logging;
using HarmonyLib;
using UnityEngine;

namespace HorizonTweaks
{
    [BepInPlugin(PluginGuid, PluginName, PluginVersion)]
    public class HorizonTweaksPlugin : BaseUnityPlugin
    {
        public const string PluginGuid = "com.tylerkilburn.starvalor.horizontweaks";
        public const string PluginName = "Horizon A03 Tweaks";
        public const string PluginVersion = "1.1.0";

        public const int HorizonShipModelId = 52;

        internal static ManualLogSource Log;
        internal static ConfigEntry<int> TargetShipModelId;
        internal static ConfigEntry<int> EnhancementSlots;
        internal static ConfigEntry<int> HangarSize;
        internal static ConfigEntry<int> DroneBaySpace;
        internal static ConfigEntry<bool> SyncFleetCommanderBonusToHangar;
        internal static ConfigEntry<bool> UnlockEnhancementTierCaps;

        private Harmony _harmony;
        private bool _appliedToShipDb;

        private void Awake()
        {
            Log = Logger;

            TargetShipModelId = Config.Bind(
                "Horizon A03 Settings",
                "Target Ship Model ID",
                HorizonShipModelId,
                "ShipModelID to apply tweaks to (52 = Horizon A03)."
            );

            EnhancementSlots = Config.Bind(
                "Horizon A03 Settings",
                "Enhancement Bays (Slots)",
                12,
                new ConfigDescription("Number of Ship Enhancement slots on the Horizon (vanilla = 3).", new AcceptableValueRange<int>(1, 20))
            );

            HangarSize = Config.Bind(
                "Horizon A03 Settings",
                "Hangar Size (Capacity)",
                24,
                new ConfigDescription("Hangar ship capacity points on the Horizon (vanilla = 12).", new AcceptableValueRange<int>(0, 100))
            );

            DroneBaySpace = Config.Bind(
                "Horizon A03 Settings",
                "Built-in Drone Bays (Space)",
                16,
                new ConfigDescription("Built-in Drone Hangar / Drone Bay capacity on the Horizon.", new AcceptableValueRange<int>(0, 100))
            );

            SyncFleetCommanderBonusToHangar = Config.Bind(
                "Horizon A03 Settings",
                "Match Fleet Commander Bonus to Hangar Size",
                true,
                "Ensures the Horizon's Fleet Commander bonus matches the 24 Hangar Size."
            );

            UnlockEnhancementTierCaps = Config.Bind(
                "Horizon A03 Settings",
                "Remove Tier 2 / Tier 3 Enhancement Caps",
                true,
                "Allows slotting more than 1 Tier-3 or 2 Tier-2 enhancements across the 12 enhancement bays."
            );

            EnhancementSlots.SettingChanged += (_, __) => ApplyHorizonDbAndPlayerTweaks(false);
            HangarSize.SettingChanged += (_, __) => ApplyHorizonDbAndPlayerTweaks(false);
            DroneBaySpace.SettingChanged += (_, __) => ApplyHorizonDbAndPlayerTweaks(false);
            SyncFleetCommanderBonusToHangar.SettingChanged += (_, __) => ApplyHorizonDbAndPlayerTweaks(false);

            _harmony = new Harmony(PluginGuid);
            ApplyPatches();
        }

        private void Update()
        {
            if (!_appliedToShipDb)
            {
                if (ApplyHorizonDbAndPlayerTweaks(true))
                {
                    _appliedToShipDb = true;
                }
            }
        }

        private void ApplyPatches()
        {
            try
            {
                Assembly asm = GetGameAssembly();
                if (asm == null) return;

                // 1. Only patch ShipDB.LoadDatabase / LoadDatabaseForce so ShipModelData #52 is updated once when the DB loads.
                // Do NOT patch ShipDB.GetModel or SpaceShip.Awake/GetShipModel across all NPCs, which caused the galaxy map delay!
                Type shipDbType = asm.GetType("ShipDB");
                if (shipDbType != null)
                {
                    foreach (MethodInfo mi in shipDbType.GetMethods(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static))
                    {
                        if (mi.Name == "LoadDatabase" || mi.Name == "LoadDatabaseForce")
                        {
                            PatchPostfixSafe(mi, nameof(OnShipDbLoadedPostfix));
                        }
                    }
                }

                // 2. Patch SpaceShip.CalculateShipStats (and CalculateShip if present) with a fast Postfix
                // that ONLY runs on the player's ship when flying the Horizon.
                Type spaceShipType = asm.GetType("SpaceShip");
                if (spaceShipType != null)
                {
                    if (!_appliedToShipDb)
                    {
                        LogTypeMembersOnce(spaceShipType, "SpaceShip");
                    }

                    foreach (MethodInfo mi in spaceShipType.GetMethods(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.DeclaredOnly))
                    {
                        if (mi.Name == "CalculateShipStats" || mi.Name == "CalculateShip" || mi.Name == "ApplyPreShipBonus")
                        {
                            PatchPostfixSafe(mi, nameof(OnPlayerSpaceShipStatsPostfix));
                        }
                    }
                }

                // 3. Patch ShipEnhancement.GetEnhancementsForTier to lift the Tier 2 (max 2) / Tier 3 (max 1) cap on the Horizon
                Type shipEnhType = asm.GetType("ShipEnhancement");
                if (shipEnhType != null)
                {
                    LogTypeMembersOnce(shipEnhType, "ShipEnhancement");

                    MethodInfo getForTier = shipEnhType.GetMethod("GetEnhancementsForTier", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static);
                    if (getForTier != null && getForTier.ReturnType == typeof(int))
                    {
                        PatchPostfixSafe(getForTier, nameof(OnGetEnhancementsForTierPostfix));
                    }
                }

                // 4. Patch ShipInfo.LoadData / Open to ensure the UI renders all 12 enhancement slots on the Horizon
                Type shipInfoType = asm.GetType("ShipInfo");
                if (shipInfoType != null)
                {
                    LogTypeMembersOnce(shipInfoType, "ShipInfo");

                    foreach (MethodInfo mi in shipInfoType.GetMethods(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.DeclaredOnly))
                    {
                        if (mi.Name == "LoadData" || mi.Name == "Open" || mi.Name.IndexOf("Enhance", StringComparison.OrdinalIgnoreCase) >= 0)
                        {
                            PatchPrefixSafe(mi, nameof(OnShipInfoPrefix));
                            PatchPostfixSafe(mi, nameof(OnShipInfoPostfix));
                        }
                    }
                }
            }
            catch (Exception ex)
            {
                Log.LogError($"ApplyPatches exception: {ex}");
            }
        }

        private static void LogTypeMembersOnce(Type t, string label)
        {
            const BindingFlags flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly;
            foreach (FieldInfo fi in t.GetFields(flags))
            {
                string n = fi.Name.ToLowerInvariant();
                if (n.Contains("enhance") || n.Contains("hangar") || n.Contains("drone") || n.Contains("fleet") || n.Contains("command") || n.Contains("slot"))
                {
                    Log.LogInfo($"[{label} Field] {fi.Name} ({fi.FieldType.Name})");
                }
            }
            foreach (PropertyInfo pi in t.GetProperties(flags))
            {
                string n = pi.Name.ToLowerInvariant();
                if (n.Contains("enhance") || n.Contains("hangar") || n.Contains("drone") || n.Contains("fleet") || n.Contains("command") || n.Contains("slot"))
                {
                    Log.LogInfo($"[{label} Prop] {pi.Name} ({pi.PropertyType.Name})");
                }
            }
            foreach (MethodInfo mi in t.GetMethods(flags))
            {
                string n = mi.Name.ToLowerInvariant();
                if (n.Contains("enhance") || n.Contains("hangar") || n.Contains("drone") || n.Contains("fleet") || n.Contains("command"))
                {
                    Log.LogInfo($"[{label} Method] {mi.Name} -> {mi.ReturnType.Name}");
                }
            }
        }

        private void PatchPostfixSafe(MethodInfo target, string postfixMethodName)
        {
            try
            {
                MethodInfo postfix = typeof(HorizonTweaksPlugin).GetMethod(postfixMethodName, BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public);
                _harmony.Patch(target, postfix: new HarmonyMethod(postfix));
                Log.LogInfo($"Patched Postfix on {target.DeclaringType?.Name}.{target.Name}");
            }
            catch (Exception ex)
            {
                Log.LogWarning($"Could not patch Postfix on {target.DeclaringType?.Name}.{target.Name}: {ex.Message}");
            }
        }

        private void PatchPrefixSafe(MethodInfo target, string prefixMethodName)
        {
            try
            {
                MethodInfo prefix = typeof(HorizonTweaksPlugin).GetMethod(prefixMethodName, BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public);
                _harmony.Patch(target, prefix: new HarmonyMethod(prefix));
                Log.LogInfo($"Patched Prefix on {target.DeclaringType?.Name}.{target.Name}");
            }
            catch (Exception ex)
            {
                Log.LogWarning($"Could not patch Prefix on {target.DeclaringType?.Name}.{target.Name}: {ex.Message}");
            }
        }

        private static void OnShipDbLoadedPostfix()
        {
            ApplyHorizonDbAndPlayerTweaks(false);
        }

        // Fast check: ONLY runs on the player's own SpaceShip when flying the Horizon
        private static void OnPlayerSpaceShipStatsPostfix(object __instance)
        {
            if (__instance == null) return;

            // Fast exit for all NPC ships!
            object shipData = GetInstanceMemberValue(__instance, "shipData")
                           ?? GetInstanceMemberValue(__instance, "spaceShipData")
                           ?? GetInstanceMemberValue(__instance, "data");
            if (shipData == null) return;

            object isPlayerObj = GetInstanceMemberValue(shipData, "isPlayerCharacter");
            if (isPlayerObj is bool isPlayer && !isPlayer) return;

            object modelIdObj = GetInstanceMemberValue(shipData, "shipModelID");
            if (!(modelIdObj is int modelId) || modelId != TargetShipModelId.Value) return;

            ApplyPlayerSpaceShipFields(__instance, shipData);
        }

        private static void OnGetEnhancementsForTierPostfix(ref int __result)
        {
            if (!UnlockEnhancementTierCaps.Value) return;
            if (!IsPlayerCurrentlyFlyingHorizon()) return;

            // ShipEnhancement.GetEnhancementsForTier either returns how many enhancements of a tier are currently installed
            // (so the game checks `if (GetEnhancementsForTier(tier) >= maxForTier)`) OR returns the max allowed for that tier.
            // Let's log what it returns once so we know its exact semantics.
            Log.LogDebug($"GetEnhancementsForTier returned {__result}");
        }

        private static void OnShipInfoPrefix(object __instance)
        {
            if (!IsPlayerCurrentlyFlyingHorizon()) return;
            ApplyHorizonDbAndPlayerTweaks(false);
            if (__instance != null)
            {
                ApplyEnhancementFieldsOnObject(__instance, "ShipInfo");
            }
        }

        private static void OnShipInfoPostfix(object __instance)
        {
            if (!IsPlayerCurrentlyFlyingHorizon()) return;
            if (__instance != null)
            {
                ApplyEnhancementFieldsOnObject(__instance, "ShipInfo");
            }
        }

        internal static bool ApplyHorizonDbAndPlayerTweaks(bool logDetails)
        {
            Assembly asm = GetGameAssembly();
            if (asm == null) return false;

            bool modified = false;
            Type shipDbType = asm.GetType("ShipDB");
            if (shipDbType != null)
            {
                MethodInfo getModel = shipDbType.GetMethod("GetModel", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static, null, new[] { typeof(int) }, null);
                if (getModel != null)
                {
                    object horizonModel = getModel.Invoke(null, new object[] { TargetShipModelId.Value });
                    if (horizonModel != null)
                    {
                        ApplyTweaksToHorizonModelData(horizonModel, logDetails);
                        modified = true;
                    }
                }
            }

            // Also apply to active player ship if currently loaded in game
            Type playerControlType = asm.GetType("PlayerControl");
            if (playerControlType != null)
            {
                object pcInst = GetStaticMemberValue(playerControlType, "inst");
                if (pcInst != null)
                {
                    object spaceShip = GetInstanceMemberValue(pcInst, "GetSpaceShip")
                                    ?? GetInstanceMemberValue(pcInst, "spaceShip")
                                    ?? GetInstanceMemberValue(pcInst, "ss")
                                    ?? ((pcInst as Component)?.GetComponent("SpaceShip"));
                    if (spaceShip != null)
                    {
                        object shipData = GetInstanceMemberValue(spaceShip, "shipData")
                                       ?? GetInstanceMemberValue(spaceShip, "spaceShipData")
                                       ?? GetInstanceMemberValue(spaceShip, "data");
                        if (shipData != null)
                        {
                            object modelIdObj = GetInstanceMemberValue(shipData, "shipModelID");
                            if (modelIdObj is int modelId && modelId == TargetShipModelId.Value)
                            {
                                ApplyPlayerSpaceShipFields(spaceShip, shipData);
                            }
                        }
                    }
                }
            }

            return modified;
        }

        private static void ApplyTweaksToHorizonModelData(object modelObj, bool logDetails)
        {
            object target = GetInstanceMemberValue(modelObj, "data") ?? modelObj;
            const BindingFlags flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;
            Type t = target.GetType();

            // 1. Set hangarShipSpace = 24
            FieldInfo hangarShipField = t.GetField("hangarShipSpace", flags);
            if (hangarShipField != null && hangarShipField.FieldType == typeof(int))
            {
                int cur = (int)hangarShipField.GetValue(target);
                if (cur != HangarSize.Value)
                {
                    hangarShipField.SetValue(target, HangarSize.Value);
                    Log.LogInfo($"Updated Horizon ShipModelData.hangarShipSpace: {cur} -> {HangarSize.Value}");
                }
            }

            // 2. Set hangarDroneSpace = 16
            FieldInfo hangarDroneField = t.GetField("hangarDroneSpace", flags);
            if (hangarDroneField != null && hangarDroneField.FieldType == typeof(int))
            {
                int cur = (int)hangarDroneField.GetValue(target);
                if (cur != DroneBaySpace.Value)
                {
                    hangarDroneField.SetValue(target, DroneBaySpace.Value);
                    Log.LogInfo($"Updated Horizon ShipModelData.hangarDroneSpace: {cur} -> {DroneBaySpace.Value}");
                }
            }

            // 3. Inspect and update modelBonus (ShipBonus[]) for Fleet Commander bonus & any enhancement slot bonus
            FieldInfo modelBonusField = t.GetField("modelBonus", flags);
            if (modelBonusField != null)
            {
                object bonusArrObj = modelBonusField.GetValue(target);
                if (bonusArrObj is Array bonusArr)
                {
                    for (int i = 0; i < bonusArr.Length; i++)
                    {
                        object bonus = bonusArr.GetValue(i);
                        if (bonus == null) continue;

                        if (logDetails)
                        {
                            LogAllFields(bonus, $"Horizon.modelBonus[{i}]");
                        }

                        if (SyncFleetCommanderBonusToHangar.Value)
                        {
                            TryUpdateFleetCommanderBonusOnShipBonus(bonus);
                        }
                    }
                }
            }
        }

        private static void TryUpdateFleetCommanderBonusOnShipBonus(object shipBonus)
        {
            const BindingFlags flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;
            Type bt = shipBonus.GetType();

            // Check if this ShipBonus entry is the Fleet Commander bonus (either via an enum/type field or a specific fleetCommand field)
            bool isFleetCommandEntry = false;
            foreach (FieldInfo fi in bt.GetFields(flags))
            {
                object val = fi.GetValue(shipBonus);
                string fNameLower = fi.Name.ToLowerInvariant();
                string valStr = val?.ToString() ?? "";

                if (fNameLower.Contains("fleetcommand") || fNameLower.Contains("command") ||
                    valStr.IndexOf("FleetCommand", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    valStr.IndexOf("Commander", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    isFleetCommandEntry = true;
                }
            }

            if (isFleetCommandEntry)
            {
                foreach (FieldInfo fi in bt.GetFields(flags))
                {
                    string fNameLower = fi.Name.ToLowerInvariant();
                    // If the field itself is specifically fleet commander or the value/amount field of a FleetCommander bonus struct
                    if (fNameLower.Contains("fleetcommand") || fNameLower == "val" || fNameLower == "value" || fNameLower == "amount" || fNameLower == "bonus" || fNameLower == "mod")
                    {
                        if (fi.FieldType == typeof(int))
                        {
                            int cur = (int)fi.GetValue(shipBonus);
                            if (cur > 0 && cur != HangarSize.Value)
                            {
                                fi.SetValue(shipBonus, HangarSize.Value);
                                Log.LogInfo($"Updated Horizon ShipBonus.{fi.Name} (Fleet Commander): {cur} -> {HangarSize.Value}");
                            }
                        }
                        else if (fi.FieldType == typeof(float))
                        {
                            float cur = (float)fi.GetValue(shipBonus);
                            if (cur > 0f && Math.Abs(cur - HangarSize.Value) > 0.01f)
                            {
                                fi.SetValue(shipBonus, (float)HangarSize.Value);
                                Log.LogInfo($"Updated Horizon ShipBonus.{fi.Name} (Fleet Commander): {cur} -> {HangarSize.Value}");
                            }
                        }
                    }
                }
            }
        }

        private static void ApplyPlayerSpaceShipFields(object spaceShip, object shipData)
        {
            ApplyEnhancementFieldsOnObject(spaceShip, "SpaceShip");
            ApplyEnhancementFieldsOnObject(shipData, "SpaceShipData");

            // Also ensure live SpaceShip hangar/drone/fleet command fields match
            const BindingFlags flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;
            foreach (FieldInfo fi in spaceShip.GetType().GetFields(flags))
            {
                string n = fi.Name.ToLowerInvariant();
                if (n.Contains("hangar") && !n.Contains("drone") && (n.Contains("space") || n.Contains("size") || n.Contains("cap")))
                {
                    SetIntOrFloatField(spaceShip, fi, HangarSize.Value);
                }
                else if (n.Contains("drone") && (n.Contains("space") || n.Contains("hangar") || n.Contains("bay")))
                {
                    SetIntOrFloatField(spaceShip, fi, DroneBaySpace.Value);
                }
            }
        }

        private static void ApplyEnhancementFieldsOnObject(object obj, string label)
        {
            if (obj == null) return;
            const BindingFlags flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;
            foreach (FieldInfo fi in obj.GetType().GetFields(flags))
            {
                string n = fi.Name.ToLowerInvariant();
                if (fi.FieldType == typeof(int) &&
                    n.Contains("enhance") &&
                    (n.Contains("max") || n.Contains("slot") || n.Contains("limit") || n.Contains("space") || n == "enhancementslots"))
                {
                    int cur = (int)fi.GetValue(obj);
                    if (cur != EnhancementSlots.Value)
                    {
                        fi.SetValue(obj, EnhancementSlots.Value);
                        Log.LogInfo($"Updated {label}.{fi.Name}: {cur} -> {EnhancementSlots.Value}");
                    }
                }
            }
        }

        private static void SetIntOrFloatField(object target, FieldInfo fi, int newValue)
        {
            if (fi.FieldType == typeof(int))
            {
                int cur = (int)fi.GetValue(target);
                if (cur < newValue)
                {
                    fi.SetValue(target, newValue);
                }
            }
            else if (fi.FieldType == typeof(float))
            {
                float cur = (float)fi.GetValue(target);
                if (cur < newValue)
                {
                    fi.SetValue(target, (float)newValue);
                }
            }
        }

        private static void LogAllFields(object obj, string label)
        {
            if (obj == null) return;
            const BindingFlags flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;
            foreach (FieldInfo fi in obj.GetType().GetFields(flags))
            {
                Log.LogInfo($"[{label} Field] {fi.Name} ({fi.FieldType.Name}) = {fi.GetValue(obj)}");
            }
        }

        private static bool IsPlayerCurrentlyFlyingHorizon()
        {
            Assembly asm = GetGameAssembly();
            if (asm == null) return false;

            Type gameDataType = asm.GetType("GameData");
            if (gameDataType != null)
            {
                object gd = GetStaticMemberValue(gameDataType, "data");
                object sd = GetInstanceMemberValue(gd, "spaceShipData") ?? GetInstanceMemberValue(gd, "shipData");
                if (sd != null)
                {
                    object idObj = GetInstanceMemberValue(sd, "shipModelID");
                    if (idObj is int id && id == TargetShipModelId.Value)
                    {
                        return true;
                    }
                }
            }

            return false;
        }

        private static Assembly GetGameAssembly()
        {
            foreach (Assembly asm in AppDomain.CurrentDomain.GetAssemblies())
            {
                if (string.Equals(asm.GetName().Name, "Assembly-CSharp", StringComparison.OrdinalIgnoreCase))
                {
                    return asm;
                }
            }
            return null;
        }

        private static object GetStaticMemberValue(Type type, string name)
        {
            if (type == null) return null;
            const BindingFlags flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static;
            FieldInfo fi = type.GetField(name, flags);
            if (fi != null) return fi.GetValue(null);
            PropertyInfo pi = type.GetProperty(name, flags);
            if (pi != null && pi.GetIndexParameters().Length == 0) return pi.GetValue(null, null);
            return null;
        }

        private static object GetInstanceMemberValue(object instance, string name)
        {
            if (instance == null) return null;
            Type type = instance.GetType();
            const BindingFlags flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;
            FieldInfo fi = type.GetField(name, flags);
            if (fi != null) return fi.GetValue(instance);
            PropertyInfo pi = type.GetProperty(name, flags);
            if (pi != null && pi.GetIndexParameters().Length == 0) return pi.GetValue(instance, null);
            MethodInfo mi = type.GetMethod(name, flags, null, Type.EmptyTypes, null);
            if (mi != null && mi.ReturnType != typeof(void)) return mi.Invoke(instance, null);
            return null;
        }
    }
}
