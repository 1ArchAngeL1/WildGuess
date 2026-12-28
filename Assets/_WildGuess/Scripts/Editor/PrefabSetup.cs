using System;
using System.Collections.Generic;
using System.Linq;
using Unity.Netcode;
using Unity.Netcode.Components;
using UnityEditor;
using UnityEngine;
using UnityEngine.AI;
using static WildGuess.EditorTools.ArtSetup;
using Object = UnityEngine.Object;

namespace WildGuess.EditorTools
{
    /// <summary>Turns models into game objects: characters, animals, weapons, pickups, and the scenery pieces.</summary>
    public static class PrefabSetup
    {
        const string P = Root + "Prefabs/";

        public static GameObject Save(GameObject g, string name) { var dir = System.IO.Path.GetDirectoryName(P + name); System.IO.Directory.CreateDirectory(dir); var p = PrefabUtility.SaveAsPrefabAsset(g, $"{P}{name}.prefab"); Object.DestroyImmediate(g); return p; }
        public static GameObject Prefab(string name) => Load<GameObject>($"Prefabs/{name}.prefab");
        static GameObject Model(string path, Transform parent = null) { var g = Object.Instantiate(Load<GameObject>($"Art/Models/{path}.fbx"), parent, false); g.name = path.Split('/').Last(); foreach (var a in g.GetComponentsInChildren<Animator>(true)) Object.DestroyImmediate(a); return g; }
        static string MeshName(Renderer r) => r is SkinnedMeshRenderer s ? s.sharedMesh.name : r.GetComponent<MeshFilter>().sharedMesh.name;
        static Transform Bone(GameObject g, string n) => g.GetComponentsInChildren<Transform>(true).First(t => t.name == n);
        static void LayerAll(GameObject g, int l) { foreach (var t in g.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = l; }

        // ------------------------------------------------------------ scenery
        /// <summary>A lamp with a restless flame.</summary>
        public static Light Lamp(Transform parent, Vector3 at, float power, float range) { var l = new GameObject("Night lamp").AddComponent<Light>(); l.transform.SetParent(parent, false); l.transform.localPosition = at; l.color = new Color(1, .64f, .30f); l.intensity = power; l.range = range; var f = l.gameObject.AddComponent<Flicker>(); f.amount = .18f; return l; }
        /// <summary>A cold tube in the laboratory. Broken ones go dark now and then.</summary>
        static Light Tube(Transform parent, Vector3 at, float power, float range, Color c, float broken) { var l = Lamp(parent, at, power, range); l.name = "Tube"; l.color = c; var f = l.GetComponent<Flicker>(); f.amount = .05f; f.broken = broken; return l; }
        public static void Scenery()
        {
            foreach (var n in new[] { "Cabin", "LookoutTower", "Observatory", "Shed", "Signpost", "WeaponRack", "LogBench", "Crate", "Barrel", "Tent", "Fence", "LanternPost", "Campfire", "Lighthouse", "Rowboat", "Jetty", "Buoy", "Parasol", "Lab", "Wreck", "Temple", "Treehouse" })
            {
                var root = new GameObject(n); var m = Model("Buildings/" + n, root.transform);
                foreach (var r in m.GetComponentsInChildren<Renderer>()) { string k = MeshName(r); bool glow = k is "Glow" or "Glass" or "Slime" || k == "Leaves"; r.sharedMaterial = Mat(k switch { "Glow" => "Glow", "Glass" => "Glass", "Slime" => "Slime", "Leaves" => "Leaves", "Bark" => "Bark", _ => n == "Temple" ? "Stone" : "Built" }); if (k == "Leaves" && n == "Treehouse") { r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On; continue; } if (glow) { r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; continue; } var c = r.gameObject.AddComponent<MeshCollider>(); c.sharedMesh = r.GetComponent<MeshFilter>().sharedMesh; }
                if (n is "LanternPost" or "Campfire") { var glow = m.GetComponentsInChildren<Renderer>().First(r => MeshName(r) == "Glow"); var l = new GameObject("Light").AddComponent<Light>(); l.transform.SetParent(root.transform, false); l.transform.position = glow.bounds.center + Vector3.up * (n == "Campfire" ? .35f : 0); l.color = new Color(1, .62f, .28f); l.intensity = n == "Campfire" ? 5 : 2.6f; l.range = n == "Campfire" ? 9 : 7; l.gameObject.AddComponent<Flicker>(); }
                if (n == "Lighthouse") { var lamp = new GameObject("Lamp").AddComponent<LighthouseLamp>(); lamp.transform.SetParent(root.transform, false); lamp.transform.localPosition = Vector3.up * 20.2f; lamp.beam = Mat("Beam"); Lamp(root.transform, new Vector3(0, 2.75f, 5.95f), 3.4f, 11); Lamp(root.transform, new Vector3(-7.9f, 2.0f, .35f), 2.0f, 7); Lamp(root.transform, new Vector3(.9f, 4.4f, .6f), 3.0f, 9); Lamp(root.transform, new Vector3(.8f, 9.9f, .8f), 2.6f, 8); Lamp(root.transform, new Vector3(-.2f, 15.6f, .5f), 2.2f, 7); Lamp(root.transform, new Vector3(-3.4f, 14.2f, 3.2f), 1.8f, 7); }
                if (n == "Temple") { foreach (float sz in new[] { -1f, 1f }) foreach (float sx in new[] { -1f, 1f }) Lamp(root.transform, new Vector3(sx * 1.52f, 1.95f, sz * 11.45f), 2.6f, 8); Lamp(root.transform, new Vector3(1.4f, 1.55f, 0), 2.6f, 6.5f); }
                if (n == "Treehouse") { Lamp(root.transform, new Vector3(-1.7f, 8.0f, -2.9f), 2.4f, 7); Lamp(root.transform, new Vector3(1.8f, 8.0f, 2.9f), 2.4f, 7); Lamp(root.transform, new Vector3(-3.0f, 8.0f, 1.6f), 1.8f, 6); Lamp(root.transform, new Vector3(1.4f, 2.2f, 2.3f), 2.4f, 7); }
                if (n == "Wreck") Lamp(root.transform, new Vector3(-1.0f, 3.62f, 5.55f), 3, 11);
                if (n == "Lab")
                {
                    var cold = new Color(.72f, .92f, 1); var acid = new Color(.35f, 1, .45f); Tube(root.transform, new Vector3(3.6f, 3.2f, -.4f), 2.6f, 9, cold, .42f); Tube(root.transform, new Vector3(-1.1f, 2.9f, 2.6f), 1.8f, 8, cold, .58f); foreach (float x in new[] { 4.4f, 2.7f, 1.0f }) { var l = Tube(root.transform, new Vector3(x, 1.4f, -2.6f), x == 2.7f ? 2.2f : 1.1f, 4, acid, 0); l.GetComponent<Flicker>().amount = .5f; l.GetComponent<Flicker>().speed = 1.4f; }
                    var mast = Tube(root.transform, new Vector3(-4.6f, 8.4f, 3.2f), 2.6f, 12, new Color(1, .10f, .06f), 0); mast.GetComponent<Flicker>().amount = 1.8f; mast.GetComponent<Flicker>().speed = 1.2f; var al = new GameObject("Alarm"); al.transform.SetParent(root.transform, false); al.transform.localPosition = new Vector3(0, 3.15f, 4.62f); var red = al.AddComponent<Light>(); red.type = LightType.Spot; red.spotAngle = 74; red.innerSpotAngle = 20; red.color = new Color(1, .07f, .03f); red.range = 22; red.intensity = 0; al.AddComponent<LabAlarm>();
                }
                if (n == "Jetty") Lamp(root.transform, new Vector3(-.64f, 1.38f, 10.8f), 2.6f, 9);
                if (n == "Buoy") { root.AddComponent<Floater>(); var l = Lamp(root.transform, new Vector3(0, 1.45f, 0), 2.5f, 10); l.color = new Color(1, .18f, .10f); l.GetComponent<Flicker>().amount = 1.6f; }
                Save(root, "Scenery/" + n);
            }
            foreach (var n in new[] { "Field", "Dome" })
            {
                var root = new GameObject("Telescope_" + n); var m = Model("Buildings/Telescope_" + n, root.transform); foreach (var r in m.GetComponentsInChildren<Renderer>()) r.sharedMaterial = Mat("Metalwork"); var tube = m.GetComponentsInChildren<Renderer>().First(r => MeshName(r) == "Tube").transform; bool dome = n == "Dome";
                var pivot = new GameObject("Tube pivot").transform; pivot.SetParent(root.transform, false); pivot.localPosition = Vector3.up * (dome ? 1.75f : 1.42f); tube.SetParent(pivot, false); tube.localPosition = Vector3.zero; tube.localRotation = Quaternion.identity;
                var t = root.AddComponent<Telescope>(); t.tube = pivot; t.lensDistance = dome ? 4.9f : .75f; t.yawLimit = dome ? 38 : 180; t.minPitch = dome ? -30 : -45; t.maxPitch = dome ? 34 : 30; t.minFov = dome ? 3.5f : 6; t.maxFov = dome ? 22 : 30;
                var body = root.AddComponent<CapsuleCollider>(); body.center = Vector3.up * .7f; body.height = 1.4f; body.radius = dome ? .34f : .22f; var hit = new GameObject("Use area") { layer = WildGuess.Layers.Interact }; hit.transform.SetParent(pivot, false); var bc = hit.AddComponent<BoxCollider>(); bc.isTrigger = true; bc.size = new Vector3(.7f, .7f, dome ? 2.8f : 1.4f); Save(root, "Scenery/Telescope_" + n);
            }
            var trees = JsonTrees();
            foreach (var g in AssetDatabase.FindAssets("t:Model", new[] { Root + "Art/Models/Nature" }))
            {
                string n = System.IO.Path.GetFileNameWithoutExtension(AssetDatabase.GUIDToAssetPath(g)); var root = new GameObject(n); var m = Model("Nature/" + n, root.transform); bool tree = n.StartsWith("Tree"), rock = n.StartsWith("Rock"), small = n is "Fern" or "Mushrooms" or "Shells" or "BeachGrass" || n.StartsWith("Flowers") || n.StartsWith("Plant");
                foreach (var r in m.GetComponentsInChildren<Renderer>()) { bool leaf = MeshName(r) == "Leaves"; r.sharedMaterial = Mat(leaf ? tree ? "Leaves" : "Plants" : rock || n is "Mushrooms" or "Bush_Berry" or "Shells" or "Driftwood" ? "Stone" : "Bark"); if (small || n == "Tree_Backdrop") r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; if (rock || n is "Log" or "Stump" or "Driftwood" && !leaf) r.gameObject.AddComponent<MeshCollider>().sharedMesh = r.GetComponent<MeshFilter>().sharedMesh; }
                if (trees.TryGetValue(n, out var data))
                {
                    var ct = root.AddComponent<ClimbTree>(); ct.trunk = new ClimbTree.Curve { points = data.trunk }; ct.branches = data.branches.Select(b => new ClimbTree.Curve { points = b }).ToArray(); ct.id = -1;
                    for (int i = 0; i + 1 < data.trunk.Length && data.trunk[i].y < 9; i++) { Vector3 a = data.trunk[i], b = data.trunk[i + 1]; float rad = (data.trunk[i].w + data.trunk[i + 1].w) * .5f; var c = new GameObject("Trunk").AddComponent<CapsuleCollider>(); c.transform.SetParent(root.transform, false); c.transform.localPosition = (a + b) / 2; c.transform.localRotation = Quaternion.FromToRotation(Vector3.up, b - a); c.radius = rad; c.height = Vector3.Distance(a, b) + rad * 1.2f; }
                }
                Save(root, "Nature/" + n);
            }
        }

        // ------------------------------------------------------------ furniture, ruins, bananas and fun things
        static GameObject Extra(string n, Transform parent, bool solid)
        {
            var m = Model("Extras/" + n, parent); foreach (var r in m.GetComponentsInChildren<Renderer>())
            {
                string k = MeshName(r); r.sharedMaterial = Mat(k switch { "Glow" => "Glow", "Leaves" => "Plants", "Solid" when n is "Dung" or "Smear" => "Stone", "Metal" => n is "GoldenBanana" or "Shrine" or "Gong" ? "Gold" : "Metalwork", _ => n == "Parrot" ? "Parrot" : n is "Shrine" or "Ruin_Arch" or "Ruin_Pillar" ? "Stone" : "Built" }); if (k == "Glow") r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                if (solid && k is not ("Glow" or "Leaves")) { var c = new GameObject("Solid") { layer = 0 }; c.transform.SetParent(parent, false); c.transform.SetPositionAndRotation(r.transform.position, r.transform.rotation); c.transform.localScale = r.transform.lossyScale; c.AddComponent<MeshCollider>().sharedMesh = r.GetComponent<MeshFilter>().sharedMesh; }
            } return m;
        }
        /// <summary>Hangs a part of a model on a pivot of its own, so it can swing or slide.</summary>
        static Transform Pivot(GameObject root, string part, Vector3 at, string name = null, Transform parent = null) { var r = root.GetComponentsInChildren<Renderer>().First(q => MeshName(q) == part); var p = new GameObject(name ?? part + " hinge").transform; p.SetParent(root.transform, false); p.localPosition = at; if (parent) p.SetParent(parent, true); r.transform.SetParent(p, true); return p; }
        static void Area(GameObject g, Vector3 centre, Vector3 size) { var a = new GameObject("Use area") { layer = WildGuess.Layers.Interact }; a.transform.SetParent(g.transform, false); var b = a.AddComponent<BoxCollider>(); b.isTrigger = true; b.center = centre; b.size = size; }
        public static void Extras()
        {
            GameObject New(string n, bool solid = true) { var g = new GameObject(n); Extra(n, g.transform, solid); return g; }
            foreach (var n in new[] { "TableSet", "Candle", "Chair", "Books", "PotPlant", "Globe", "Ruin_Arch", "Ruin_Pillar" }) Save(New(n), "Extras/" + n); foreach (var n in new[] { "Pictures", "Coats", "Tools", "Hammock", "Washing", "LilyPads", "ZipHandle", "Banana", "BananaHand", "Dung", "Smear", "Thermos", "Peanuts", "Parrot" }) { var g = New(n, false); if (n == "Parrot") { Pivot(g, "DoorL", new Vector3(.035f, .20f, 0)).name = "WingL"; Pivot(g, "DoorR", new Vector3(-.035f, .20f, 0)).name = "WingR"; } Save(g, "Extras/" + n); }
            Transform Anchor(Transform parent, Vector3 at) { var a = new GameObject("Contents").transform; a.SetParent(parent, false); a.position = at; return a; }
            { var g = New("Chest"); var s = g.AddComponent<Searchable>(); s.title = "chest"; s.lid = Pivot(g, "Lid", new Vector3(0, .352f, -.26f)); s.anchor = Anchor(g.transform, new Vector3(0, .16f, .02f)); Area(g, new Vector3(0, .30f, 0), new Vector3(1.0f, .62f, .66f)); Save(g, "Extras/Chest"); }
            { var g = New("LongCrate"); var s = g.AddComponent<Searchable>(); s.title = "crate"; s.pry = 2.6f; s.lid = Pivot(g, "Lid", new Vector3(0, .28f, -.22f)); s.anchor = Anchor(g.transform, new Vector3(0, .10f, 0)); Area(g, new Vector3(0, .25f, 0), new Vector3(1.5f, .6f, .75f)); Save(g, "Extras/LongCrate"); }
            { var g = New("Drawers"); var s = g.AddComponent<Searchable>(); s.title = "drawers"; s.drawer = Pivot(g, "Drawer", Vector3.zero); s.anchor = Anchor(s.drawer, new Vector3(0, .68f, .10f)); Area(g, new Vector3(0, .45f, .05f), new Vector3(1.05f, .92f, .62f)); Save(g, "Extras/Drawers"); }
            { var g = New("Cupboard"); var s = g.AddComponent<Searchable>(); s.title = "cupboard"; s.doorL = Pivot(g, "DoorL", new Vector3(.508f, 0, .24f)); s.doorR = Pivot(g, "DoorR", new Vector3(-.508f, 0, .24f)); s.anchor = Anchor(g.transform, new Vector3(0, 1.0f, .04f)); Area(g, new Vector3(0, .95f, .05f), new Vector3(1.05f, 1.9f, .62f)); Save(g, "Extras/Cupboard"); }
            { var g = new GameObject("Rounds"); foreach (var r in Model("Buildings/AmmoBox", g.transform).GetComponentsInChildren<Renderer>()) r.sharedMaterial = Mat("Built"); g.transform.GetChild(0).localScale *= .62f; Save(g, "Extras/Rounds"); }
            { var g = New("Radio", false); g.AddComponent<RadioSet>(); Area(g, new Vector3(0, .16f, 0), new Vector3(.55f, .4f, .35f)); Save(g, "Extras/Radio"); }
            { var g = New("Bouncer"); var b = g.AddComponent<Bouncer>(); b.cap = Pivot(g, "Lid", new Vector3(0, .45f, 0)); Save(g, "Extras/Bouncer"); }
            { var g = New("Gong", false); g.AddComponent<Gong>().disc = Pivot(g, "Metal", new Vector3(0, 1.62f, 0), "Disc"); Area(g, new Vector3(0, 1.3f, 0), new Vector3(1.5f, 1.6f, .7f)); foreach (float x in new[] { -.71f, .71f }) { var c = g.AddComponent<CapsuleCollider>(); c.center = new Vector3(x, .85f, 0); c.radius = .08f; c.height = 1.9f; } Save(g, "Extras/Gong"); }
            {
                var g = New("BananaPlant", false); var c = g.AddComponent<CapsuleCollider>(); c.center = Vector3.up * .95f; c.radius = .10f; c.height = 1.9f; var p = g.AddComponent<BananaPlant>(); var hang = new GameObject("Bunch").transform; hang.SetParent(g.transform, false); hang.localPosition = new Vector3(-.10f, 1.95f, -.05f); Extra("BananaBunch", hang, false); p.bunch = hang; Area(g, new Vector3(0, .8f, 0), new Vector3(.9f, 1.6f, .9f)); Save(g, "Extras/BananaPlant");
            }
            {
                var g = New("ZipPost"); Save(g, "Extras/ZipPost"); g = New("Shrine"); var s = g.AddComponent<Shrine>(); Transform Mark(string n, Vector3 at) { var m = new GameObject(n).transform; m.SetParent(g.transform, false); m.localPosition = at; return m; }
                s.torches = new[] { -160, -20, -128, -52, 152, 28 }.Select((a, i) => Mark("Torch " + (i + 1), new Vector3(-Mathf.Cos(a * Mathf.Deg2Rad) * 2.85f, 1.32f, -Mathf.Sin(a * Mathf.Deg2Rad) * 2.85f))).ToArray(); s.flame = Mat("FxFlame"); Lamp(g.transform, new Vector3(0, 1.9f, 2.0f), 2.2f, 8); Save(g, "Extras/Shrine");
            }
        }

        // nested arrays, which JsonUtility cannot read, so walk them by hand
        static Dictionary<string, object> Json(string path)
        {
            string s = Load<TextAsset>(path).text; int i = 0; void Skip() { while (i < s.Length && char.IsWhiteSpace(s[i])) i++; }
            object Val() { Skip(); if (s[i] == '{') { i++; var d = new Dictionary<string, object>(); Skip(); while (s[i] != '}') { var k = (string)Val(); Skip(); i++; d[k] = Val(); Skip(); if (s[i] == ',') i++; Skip(); } i++; return d; } if (s[i] == '[') { i++; var l = new List<object>(); Skip(); while (s[i] != ']') { l.Add(Val()); Skip(); if (s[i] == ',') i++; Skip(); } i++; return l; } if (s[i] == '"') { int e = s.IndexOf('"', i + 1); var r = s.Substring(i + 1, e - i - 1); i = e + 1; return r; } int b = i; while (i < s.Length && "+-.eE0123456789".IndexOf(s[i]) >= 0) i++; return float.Parse(s.Substring(b, i - b), System.Globalization.CultureInfo.InvariantCulture); }
            return (Dictionary<string, object>)Val();
        }
        static float[] Floats(object l) => ((List<object>)l).Cast<float>().ToArray();
        static Dictionary<string, (Vector4[] trunk, Vector4[][] branches)> JsonTrees() { Vector4[] Pts(object l) => ((List<object>)l).Select(q => { var v = Floats(q); return new Vector4(v[0], v[1], v[2], v[3]); }).ToArray(); return Json("Art/Models/Nature/trees.json").ToDictionary(kv => kv.Key, kv => { var d = (Dictionary<string, object>)kv.Value; return (Pts(d["trunk"]), ((List<object>)d["branches"]).Select(Pts).ToArray()); }); }
        static HandPose Pose(Dictionary<string, object> json, string item, string hand) { var d = (Dictionary<string, object>)((Dictionary<string, object>)json[item])[hand]; float[] p = Floats(d["pos"]), r = Floats(d["rot"]), f = Floats(d["fingers"]); return new HandPose { pos = new Vector3(p[0], p[1], p[2]), rot = new Quaternion(r[0], r[1], r[2], r[3]).normalized, elbow = d.TryGetValue("elbow", out var eb) && Floats(eb) is var u ? new Vector3(u[0], u[1], u[2]) : default, fingers = Enumerable.Range(0, 15).Select(i => new Quaternion(f[i * 4], f[i * 4 + 1], f[i * 4 + 2], f[i * 4 + 3]).normalized).ToArray() }; }

        // ------------------------------------------------------------ characters
        static void Net(GameObject g, bool owner) { g.AddComponent<NetworkObject>(); var nt = g.AddComponent<NetworkTransform>(); nt.AuthorityMode = owner ? NetworkTransform.AuthorityModes.Owner : NetworkTransform.AuthorityModes.Server; nt.SyncScaleX = nt.SyncScaleY = nt.SyncScaleZ = false; nt.SyncRotAngleX = nt.SyncRotAngleZ = false; nt.PositionThreshold = .01f; nt.RotAngleThreshold = 1; }
        static Palette Pal(string n, (float, float, float) a, (float, float, float) b, (float, float, float) c, (float, float, float) d) { Color L((float r, float g, float b) v) => Lin(v.r, v.g, v.b); return new Palette(n, L(a), L(b), L(c), L(d)); }
        static ModularCharacter.Slot Slot(GameObject m, string name, string prefix, float chance = 1) => new() { name = name, chance = chance, palettes = Array.Empty<Palette>(), options = Parts(m, prefix) };
        static Renderer[] Parts(GameObject m, string prefix) { var r = m.GetComponentsInChildren<SkinnedMeshRenderer>(true).Where(q => q.name.StartsWith(prefix)).OrderBy(q => q.name).ToArray<Renderer>(); if (r.Length == 0) throw new Exception($"No {prefix} parts in {m.name}"); return r; }
        static void Skins(GameObject m, string body = "Character") { foreach (var r in m.GetComponentsInChildren<SkinnedMeshRenderer>(true)) { r.sharedMaterial = Mat(r.name.StartsWith("Eyes") ? "Eyes" : body); r.updateWhenOffscreen = false; var b = r.localBounds; b.Expand(1.6f); r.localBounds = b; } }

        public static void Characters()
        {
            {
                var g = new GameObject("Monkey") { layer = WildGuess.Layers.Avatar }; Net(g, true); var cc = g.AddComponent<CharacterController>(); cc.height = .78f; cc.radius = .2f; cc.center = new Vector3(0, .41f, 0); cc.stepOffset = .3f; cc.slopeLimit = 52; cc.skinWidth = .03f; cc.minMoveDistance = 0;
                var m = Model("Characters/Monkey", g.transform); m.name = "Visual"; Skins(m); var h = g.AddComponent<Huntable>(); h.species = "monkey"; g.AddComponent<MonkeyMotor>(); var av = g.AddComponent<MonkeyAvatar>(); g.AddComponent<MonkeyBrain>().enabled = false; var an = g.AddComponent<MonkeyAnimator>(); an.visual = m.transform; an.avatar = av;
                var mc = g.AddComponent<ModularCharacter>(); av.modular = mc; mc.material = Mat("Character"); mc.wildColours = true; mc.mainPalettes = new[]
                {
                    Pal("Chestnut", (.42f, .20f, .07f), (.83f, .58f, .33f), (.86f, .52f, .36f), (.20f, .08f, .03f)), Pal("Ash", (.16f, .17f, .21f), (.78f, .76f, .72f), (.75f, .47f, .38f), (.02f, .02f, .03f)), Pal("Marmalade", (.74f, .33f, .07f), (.95f, .78f, .48f), (.55f, .42f, .50f), (.35f, .08f, .03f)),
                    Pal("Honey", (.66f, .43f, .15f), (.93f, .82f, .60f), (.62f, .32f, .22f), (.27f, .13f, .05f)), Pal("Cocoa", (.13f, .065f, .035f), (.50f, .32f, .19f), (.52f, .30f, .22f), (.035f, .018f, .012f)), Pal("Olive", (.27f, .24f, .10f), (.72f, .66f, .42f), (.80f, .48f, .38f), (.09f, .08f, .035f)),
                };
                var acc = Slot(m, "Accessory", "Acc_", .3f); acc.matchPalette = true; acc.palettes = new[] { Pal("Acorn", (.50f, .27f, .09f), (.80f, .58f, .28f), (0, 0, 0), (.20f, .10f, .04f)), Pal("Flower", (.90f, .25f, .45f), (1, .75f, .15f), (0, 0, 0), (0, 0, 0)), Pal("Scarf", (.62f, .07f, .06f), (.95f, .80f, .30f), (0, 0, 0), (.10f, .05f, .02f)) };
                mc.slots = new[] { Slot(m, "Body", "Body_"), Slot(m, "Head", "Head_"), Slot(m, "Ears", "Ears_"), Slot(m, "Hair", "Hair_", .8f), Slot(m, "Tail", "Tail_"), acc };
                h.centre = Bone(m, "chest"); mc.Roll(1); Save(g, "Characters/Monkey");
            }
            {
                var g = new GameObject("Hunter") { layer = WildGuess.Layers.Avatar }; Net(g, true); var cc = g.AddComponent<CharacterController>(); cc.height = 1.78f; cc.radius = .3f; cc.center = new Vector3(0, .92f, 0); cc.stepOffset = .36f; cc.slopeLimit = 52; cc.skinWidth = .03f; cc.minMoveDistance = 0;
                var m = Model("Characters/Hunter", g.transform); m.name = "Visual"; Skins(m, "Hunter_Body_Jacket"); g.AddComponent<HunterArsenal>(); var av = g.AddComponent<HunterAvatar>(); g.AddComponent<HunterBot>().enabled = false; var holder = new GameObject("Weapon holder").transform; holder.SetParent(g.transform, false); var an = g.AddComponent<HunterAnimator>(); an.visual = m.transform; an.holder = holder; an.avatar = av;
                var mc = g.AddComponent<ModularCharacter>(); av.modular = mc; mc.material = Mat("Hunter_Body_Jacket"); (float, float, float) s0 = (.70f, .36f, .22f), s1 = (.40f, .195f, .110f), s2 = (.17f, .080f, .048f), s3 = (.74f, .43f, .29f), brass = (.42f, .27f, .10f), steel = (.24f, .24f, .24f);
                ModularCharacter.Slot Dressed(string name, string prefix, params Palette[] own) { var s = Slot(m, name, prefix); s.materials = s.options.Select(o => Mat("Hunter_" + (name == "Sleeves" ? "Body_Jacket" : o.name))).ToArray(); for (int i = 0; i < s.options.Length; i++) s.options[i].sharedMaterial = s.materials[i]; s.palettes = own; return s; }
                mc.mainPalettes = new[] { Pal("Rust", (.30f, .115f, .045f), (.36f, .055f, .030f), brass, (.075f, .036f, .018f)), Pal("Pine", (.060f, .125f, .080f), (.52f, .33f, .09f), brass, (.130f, .060f, .026f)), Pal("Mustard", (.42f, .230f, .050f), (.050f, .095f, .150f), steel, (.060f, .030f, .018f)), Pal("Slate", (.085f, .120f, .175f), (.42f, .38f, .30f), steel, (.150f, .075f, .033f)) };
                var lg = Dressed("Legs", "Legs_", Pal("Olive", (.120f, .105f, .062f), (.170f, .085f, .035f), brass, (.085f, .040f, .020f)), Pal("Khaki", (.200f, .145f, .080f), (.085f, .050f, .030f), brass, (.055f, .032f, .022f)), Pal("Denim", (.060f, .070f, .100f), (.160f, .100f, .050f), steel, (.130f, .060f, .026f)), Pal("Umber", (.130f, .092f, .055f), (.060f, .068f, .050f), steel, (.050f, .034f, .027f))); lg.followMain = true;
                var hd = Dressed("Head", "Head_", Pal("Auburn", (.230f, .085f, .030f), (.170f, .062f, .024f), s0, (.42f, .13f, .09f)), Pal("Black", (.030f, .020f, .015f), (.030f, .020f, .015f), s1, (.27f, .075f, .055f)), Pal("Grey", (.190f, .180f, .170f), (.150f, .140f, .130f), s2, (.14f, .040f, .034f)), Pal("Blond", (.50f, .310f, .120f), (.34f, .200f, .080f), s3, (.52f, .16f, .12f))); hd.followMain = true;
                foreach (var h in hd.options) m.GetComponentsInChildren<SkinnedMeshRenderer>(true).First(r => r.name == h.name.Replace("Head_", "Eyes_")).transform.SetParent(h.transform, true);       // each face brings its own eyes
                var ht = Dressed("Hat", "Hat_", Pal("Field", (.150f, .085f, .036f), (.050f, .024f, .012f), (.45f, .07f, .035f), (.05f, .03f, .02f)), Pal("Ember", (.42f, .10f, .030f), (.24f, .055f, .022f), (.72f, .60f, .42f), (.05f, .03f, .02f)), Pal("Moss", (.060f, .105f, .045f), (.045f, .035f, .022f), (.62f, .42f, .12f), (.03f, .02f, .015f)), Pal("Night", (.050f, .062f, .095f), (.030f, .030f, .036f), (.60f, .56f, .46f), (.03f, .02f, .015f)));
                var gr = Dressed("Gear", "Gear_", Pal("Canvas", (.085f, .040f, .020f), (.200f, .150f, .075f), brass, (.30f, .035f, .025f)), Pal("Forest", (.130f, .060f, .026f), (.075f, .105f, .060f), steel, (.160f, .045f, .035f)));
                var hn = Dressed("Hands", "Hands_", Pal("Tan leather", (.62f, .36f, .28f), (.200f, .085f, .035f), s0, (.030f, .022f, .018f)), Pal("Dark leather", (.42f, .24f, .17f), (.075f, .040f, .025f), s1, (.026f, .020f, .017f)), Pal("Oxblood", (.24f, .130f, .095f), (.140f, .034f, .024f), s2, (.028f, .018f, .014f)), Pal("Sand", (.66f, .42f, .33f), (.280f, .175f, .085f), s3, (.055f, .036f, .022f))); hn.followMain = true;
                mc.slots = new[] { Dressed("Body", "Body_"), Dressed("Sleeves", "Sleeves_"), lg, hn, hd, ht, gr }; mc.Roll(1); Save(g, "Characters/Hunter");
            }
            Animal("Deer", 1.3f, 7.5f, 1, a => { a.walkStride = 1.25f; a.runStride = 3.2f; a.runAt = 4; a.lift = .14f; a.graze = 58; });
            Animal("Boar", 1.1f, 5.6f, .6f, a => { a.walkStride = .8f; a.runStride = 1.9f; a.runAt = 3.2f; a.lift = .08f; a.graze = 26; });
            Animal("Rabbit", .8f, 5.2f, 1.2f, a => { a.walkStride = .42f; a.runStride = 1.3f; a.runAt = 2.2f; a.lift = .05f; a.graze = 24; a.hop = true; });
        }

        /// <summary>The numbers in GameConfig.cs are the ones that count: an asset saved earlier would quietly keep the old ones.</summary>
        static void Tune(GameConfig cfg) { var code = ScriptableObject.CreateInstance<GameConfig>(); foreach (var f in typeof(GameConfig).GetFields()) if (f.FieldType == typeof(int) || f.FieldType == typeof(float) || f.FieldType == typeof(int[])) f.SetValue(cfg, f.GetValue(code)); Object.DestroyImmediate(code); }

        static void Animal(string n, float walk, float run, float fear, Action<QuadrupedAnimator> tune)
        {
            var g = new GameObject(n) { layer = WildGuess.Layers.Avatar }; Net(g, false); var m = Model("Characters/" + n, g.transform); m.name = "Visual"; Skins(m); foreach (var r in m.GetComponentsInChildren<Renderer>()) if (r.name != "Eyes") r.sharedMaterial = Mat(n);
            g.AddComponent<CoatPicker>(); var nav = g.AddComponent<NavMeshAgent>(); nav.radius = .3f; nav.height = 1; nav.speed = walk; nav.angularSpeed = 300; nav.acceleration = 14; nav.stoppingDistance = .3f; nav.enabled = false; var h = g.AddComponent<Huntable>(); h.species = n.ToLower(); var b = g.AddComponent<WildlifeBrain>(); b.walk = walk; b.run = run; b.fear = fear; var a = g.AddComponent<QuadrupedAnimator>(); a.visual = m.transform; a.huntable = h; tune(a);
            h.centre = Bone(m, "chest"); Save(g, "Characters/" + n);
        }

        // ------------------------------------------------------------ weapons, pickups, managers, config
        public static void Gameplay()
        {
            var grips = Json("Art/Models/Buildings/weapons.json"); GameObject Item(string n)
            {
                var root = new GameObject(n); foreach (var r in Model("Buildings/" + n, root.transform).GetComponentsInChildren<Renderer>()) { string k = MeshName(r); bool rifle = n == "Weapon_Sniper"; if (k == "Screen") r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.sharedMaterial = Mat(k.StartsWith("Tex_") ? rifle ? "GunRifle" : "GunPistol" : k == "Wrap" ? "GunWrap" : k == "Screen" ? "Screen" : k == "Metal_Case" ? "Gold" : k.StartsWith("Tracker") || n.StartsWith("Tracker") ? "Enamel" : k.StartsWith("Wood") ? "GunWood" : k == "Glow" ? "Lens" : k == "Hull" || n == "Flashlight" && k == "Metal" ? "Enamel" : "GunMetal"); }
                // moving parts sit on pivots: the cylinder on its crane, the ejector in the cylinder, the fore-end on the barrels
                var made = new Dictionary<string, Transform>(); foreach (var (key, at) in (Dictionary<string, object>)((Dictionary<string, object>)grips[n])["pivots"]) { var v = Floats(at); string part = root.GetComponentsInChildren<Renderer>().Any(r => MeshName(r) == "Tex_" + key) ? "Tex_" : "Metal_"; made[key] = Pivot(root, part + key, new Vector3(v[0], v[1], v[2]), key, key == "Cylinder" ? made["Crane"] : key == "Star" ? made["Cylinder"] : null); } if (made.TryGetValue("Barrels", out var br)) root.GetComponentsInChildren<Renderer>().First(r => MeshName(r) == "Wood_Fore").transform.SetParent(br, true);
                return Save(root, "Weapons/" + n.Replace("Weapon_", "")); }
            var names = new[] { "Revolver", "Shotgun", "Pistol", "Sniper", "Thunder", "Knife" }; var weapons = names.Select(n => { var v = Floats(((Dictionary<string, object>)grips["Weapon_" + n])["muzzle"]); return new WeaponDef { model = Item("Weapon_" + n), muzzle = new Vector3(v[0], v[1], v[2]), right = Pose(grips, "Weapon_" + n, "right"), left = n == "Knife" ? new HandPose() : Pose(grips, "Weapon_" + n, "left"), fire = n == "Knife" ? null : Load<AudioClip>($"Audio/shot_{n.ToLower()}.wav") }; }).ToArray();
            // hold and ads are where the gun sits in front of the eye, as seen through InHand.View; the third triple turns it a little at the hip
            void W(int i, string t, int clip, int res, float cd, float rl, float spread, float range, float fov, float recoil, int pellets, Vector3 hold, Vector3 ads, Vector3 tilt) { var w = weapons[i]; w.title = t; w.clip = clip; w.reserve = res; w.cooldown = cd; w.reload = rl; w.spread = spread; w.range = range; w.aimFov = fov; w.recoil = recoil; w.pellets = pellets; w.hold = hold; w.ads = ads; w.holdTilt = tilt; }
            W(0, "Revolver", 6, 0, .36f, 2.9f, .32f, 170, 42, 3.2f, 1, new Vector3(.135f, -.150f, .50f), new Vector3(0, -.1025f, .48f), new Vector3(-1, -5, 4)); W(1, "Shotgun", 2, 2, .50f, 2.5f, 1.35f, 60, 52, 7, 9, new Vector3(.135f, -.175f, .42f), new Vector3(0, -.122f, .36f), new Vector3(-1, -4, 3));
            W(2, "Pistol", 8, 0, .20f, 2.3f, .36f, 160, 46, 1.9f, 1, new Vector3(.135f, -.140f, .50f), new Vector3(0, -.0842f, .48f), new Vector3(-1, -5, 4)); W(3, "Sniper rifle", 5, 0, 1.40f, 3.6f, 2.2f, 340, 40, 9, 1, new Vector3(.130f, -.180f, .31f), new Vector3(0, -.120f, .22f), new Vector3(-1, -4, 3)); W(4, "Drum rifle", 50, 0, .100f, 4.0f, .95f, 150, 48, .70f, 1, new Vector3(.120f, -.175f, .36f), new Vector3(0, -.103f, .30f), new Vector3(-1, -4, 3));
            W(5, "Knife", 0, 0, .5f, 0, 0, 1.95f, 60, 0, 1, new Vector3(.165f, -.165f, .42f), new Vector3(.165f, -.165f, .42f), new Vector3(-24, -20, 14)); weapons[5].melee = true;
            // how each cartridge flies and what it does: speed at the muzzle, drag per metre, zero of the sights, damage, share of it left at the end of its range, and how hard it knocks a body over
            void B(int i, float speed, float drag, float zero, float damage, float far, float knock) { var w = weapons[i]; w.speed = speed; w.drag = drag; w.zero = zero; w.damage = damage; w.farShare = far; w.knock = knock; }
            B(0, 440, .0013f, 25, 130, .78f, 3.0f); B(1, 400, .0070f, 20, 35, .40f, 1.4f); B(2, 375, .0011f, 25, 112, .75f, 2.2f); B(3, 850, .0006f, 100, 260, .90f, 4.6f); B(4, 700, .0009f, 50, 56, .70f, 1.7f); B(5, 0, 0, 0, 105, 1, 1.6f);
            void M(int i, int box, bool two, Vector3 port, Vector3 torch, GameObject round) { var w = weapons[i]; w.box = box; w.twoHanded = two; w.port = port; w.torchMount = torch; w.round = round; w.magazineFed = i is > 1 and < 5; w.automatic = i == 4; w.scope = i == 3 ? new Vector2(6.5f, 17) : Vector2.zero; w.magazineDown = i == 2 ? new Vector3(0, -1, -.24f) : Vector3.down; }
            var small = Item("RoundShort"); M(0, 3, false, default, new Vector3(0, .030f, .185f), Item("Cartridge")); weapons[0].torchSize = weapons[2].torchSize = .50f; M(1, 2, true, default, new Vector3(0, .026f, .50f), Item("Shell")); M(2, 6, false, new Vector3(.014f, .065f, .035f), new Vector3(0, .014f, .120f), small); M(3, 2, true, new Vector3(.018f, .078f, .150f), new Vector3(0, .030f, .42f), Item("RoundLong")); M(4, 15, true, new Vector3(.022f, .080f, .130f), new Vector3(0, .012f, .40f), small);
            GameObject Pick(string n, bool ammo) { var g = new GameObject(n) { layer = WildGuess.Layers.Interact }; g.AddComponent<NetworkObject>(); var bc = g.AddComponent<BoxCollider>(); bc.isTrigger = true; bc.center = new Vector3(0, .16f, ammo ? 0 : .2f); bc.size = ammo ? new Vector3(.6f, .5f, .5f) : new Vector3(.5f, .4f, 1.2f); var d = new GameObject("Display").transform; d.SetParent(g.transform, false); var l = g.AddComponent<Loot>(); l.ammo = ammo; l.display = d; if (ammo) foreach (var r in Model("Buildings/AmmoBox", d).GetComponentsInChildren<Renderer>()) r.sharedMaterial = Mat("Built"); return Save(g, "Gameplay/" + n); }
            var wp = Pick("WeaponPickup", false); var ap = Pick("AmmoPickup", true); var mm = new GameObject("MatchManager"); mm.AddComponent<NetworkObject>(); mm.AddComponent<MatchManager>(); mm.AddComponent<IslandState>(); var mmp = Save(mm, "Gameplay/MatchManager"); var ps = new GameObject("PlayerSession"); ps.AddComponent<NetworkObject>(); ps.AddComponent<PlayerSession>(); Save(ps, "Gameplay/PlayerSession");
            var it = new GameObject("Item") { layer = WildGuess.Layers.Interact }; it.AddComponent<NetworkObject>(); var sc = it.AddComponent<SphereCollider>(); sc.isTrigger = true; sc.radius = .24f; sc.center = Vector3.up * .08f; it.AddComponent<Item>(); var itp = Save(it, "Gameplay/Item"); var pe = new GameObject("Peel"); pe.AddComponent<NetworkObject>(); pe.AddComponent<Peel>(); Extra("Peel", pe.transform, false); var pep = Save(pe, "Gameplay/Peel");
            var ba = new GameObject("BeachBall") { layer = WildGuess.Layers.Interact }; Net(ba, false); var bnt = ba.GetComponent<NetworkTransform>(); bnt.SyncRotAngleX = bnt.SyncRotAngleZ = true; ba.AddComponent<SphereCollider>().radius = .36f; var rb = ba.AddComponent<Rigidbody>(); rb.mass = .4f; rb.linearDamping = .25f; rb.angularDamping = .3f; ba.AddComponent<BeachBall>(); Extra("Ball", ba.transform, false); var bap = Save(ba, "Gameplay/BeachBall");

            string cp = Root + "Resources/GameConfig.asset"; var cfg = AssetDatabase.LoadAssetAtPath<GameConfig>(cp); if (!cfg) { cfg = ScriptableObject.CreateInstance<GameConfig>(); AssetDatabase.CreateAsset(cfg, cp); } Tune(cfg); cfg.weapons = weapons; cfg.trackerHand = Pose(grips, "Tracker_Monkey", "left"); cfg.monkeyTracker = Item("Tracker_Monkey"); cfg.rifleTracker = Item("Tracker_Rifle"); cfg.rounds = Prefab("Extras/Rounds"); cfg.fxDrop = Mat("FxDrop"); cfg.ripples = Shader.Find("WildGuess/Ripples"); cfg.relaxedRight = Pose(grips, "Relaxed", "right"); cfg.relaxedLeft = Pose(grips, "Relaxed", "left"); cfg.torchHand = Pose(grips, "Flashlight", "left"); cfg.flashlight = Item("Flashlight"); cfg.beam = Mat("Beam"); cfg.matchManager = mmp; cfg.weaponPickup = wp; cfg.ammoPickup = ap; cfg.monkey = Prefab("Characters/Monkey"); cfg.hunter = Prefab("Characters/Hunter"); cfg.deerPrefab = Prefab("Characters/Deer"); cfg.boarPrefab = Prefab("Characters/Boar"); cfg.rabbitPrefab = Prefab("Characters/Rabbit"); cfg.fxSoft = Mat("FxSoft"); cfg.fxLeaf = Mat("FxLeaf"); cfg.fxTracer = Mat("FxTracer"); cfg.fxSpark = Mat("FxSpark"); cfg.item = itp; cfg.peel = pep; cfg.ball = bap; cfg.banana = Prefab("Extras/Banana"); cfg.bananaHand = Prefab("Extras/BananaHand"); cfg.dung = Prefab("Extras/Dung"); cfg.smear = Prefab("Extras/Smear"); cfg.thermos = Prefab("Extras/Thermos"); cfg.peanuts = Prefab("Extras/Peanuts"); cfg.zipHandle = Prefab("Extras/ZipHandle");
            foreach (var f in typeof(GameConfig).GetFields()) if (f.FieldType == typeof(AudioClip)) f.SetValue(cfg, Load<AudioClip>($"Audio/{f.Name}.wav")); EditorUtility.SetDirty(cfg);

            string lp = Root + "Settings/NetworkPrefabs.asset"; var list = AssetDatabase.LoadAssetAtPath<NetworkPrefabsList>(lp); if (!list) { list = ScriptableObject.CreateInstance<NetworkPrefabsList>(); AssetDatabase.CreateAsset(list, lp); } foreach (var o in list.PrefabList.ToList()) list.Remove(o); foreach (var n in new[] { "Characters/Monkey", "Characters/Hunter", "Characters/Deer", "Characters/Boar", "Characters/Rabbit", "Gameplay/WeaponPickup", "Gameplay/AmmoPickup", "Gameplay/Item", "Gameplay/Peel", "Gameplay/BeachBall", "Gameplay/MatchManager", "Gameplay/PlayerSession" }) list.Add(new NetworkPrefab { Prefab = Prefab(n) }); EditorUtility.SetDirty(list); AssetDatabase.SaveAssets();
        }
    }
}
