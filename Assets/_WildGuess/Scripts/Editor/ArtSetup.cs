using System.IO;
using UnityEditor;
using UnityEngine;

namespace WildGuess.EditorTools
{
    /// <summary>Import settings, layers and materials.</summary>
    public static class ArtSetup
    {
        public const string Root = "Assets/_WildGuess/";
        public static Color Lin(float r, float g, float b) => new Color(r, g, b).gamma;
        public static T Load<T>(string path) where T : Object { var o = AssetDatabase.LoadAssetAtPath<T>(Root + path); if (!o) throw new FileNotFoundException(Root + path); return o; }
        public static Material Mat(string n) => Load<Material>($"Art/Materials/{n}.mat");

        public static void Layers()
        {
            var tm = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset")[0]); var l = tm.FindProperty("layers"); void Set(int i, string n) => l.GetArrayElementAtIndex(i).stringValue = n;
            Set(WildGuess.Layers.Body, "Body"); Set(WildGuess.Layers.Avatar, "Avatar"); Set(WildGuess.Layers.Grass, "Grass"); Set(WildGuess.Layers.Interact, "Interact"); tm.ApplyModifiedPropertiesWithoutUndo();
        }

        public static void Imports()
        {
            AssetDatabase.StartAssetEditing();
            try
            {
                foreach (var g in AssetDatabase.FindAssets("t:Model", new[] { Root + "Art/Models" }))
                {
                    var m = (ModelImporter)AssetImporter.GetAtPath(AssetDatabase.GUIDToAssetPath(g)); var rig = m.assetPath.Contains("/Characters/") ? ModelImporterAnimationType.Generic : ModelImporterAnimationType.None;   // "None" would drop the skinning
                    bool read = System.IO.Path.GetFileName(m.assetPath) is var file && (file.StartsWith("Weapon_") || file.StartsWith("Tracker_") || file is "Monkey.fbx" or "Deer.fbx" or "Boar.fbx" or "Rabbit.fbx");       // hands look for the bolt and the magazine in the mesh itself, and bullets for the skin of the animals
                    if (m.materialImportMode == ModelImporterMaterialImportMode.None && m.animationType == rig && m.isReadable == read) continue; m.isReadable = read;
                    m.materialImportMode = ModelImporterMaterialImportMode.None; m.animationType = rig; m.avatarSetup = ModelImporterAvatarSetup.NoAvatar; m.optimizeGameObjects = false; m.importAnimation = m.importBlendShapes = m.importCameras = m.importLights = m.importVisibility = false; m.importTangents = ModelImporterTangents.None; m.SaveAndReimport();
                }
                Tex("LeafAtlas", t => { t.mipMapsPreserveCoverage = true; t.alphaTestReferenceValue = .45f; t.wrapMode = TextureWrapMode.Clamp; t.anisoLevel = 4; t.textureCompression = TextureImporterCompression.CompressedHQ; }); Tex("SoftDot", t => t.wrapMode = TextureWrapMode.Clamp); Tex("Spark", t => t.wrapMode = TextureWrapMode.Clamp); Tex("LeafBit", t => t.wrapMode = TextureWrapMode.Clamp);
                foreach (var g in AssetDatabase.FindAssets("t:Texture2D", new[] { Root + "Art/Textures/Hunter" })) { var t = (TextureImporter)AssetImporter.GetAtPath(AssetDatabase.GUIDToAssetPath(g)); t.textureType = TextureImporterType.Default; t.sRGBTexture = false; t.alphaSource = TextureImporterAlphaSource.FromInput; t.alphaIsTransparency = false; t.mipmapEnabled = true; t.anisoLevel = 4; t.maxTextureSize = 2048; t.textureCompression = TextureImporterCompression.CompressedHQ; t.SaveAndReimport(); }
                foreach (var g in AssetDatabase.FindAssets("t:Texture2D", new[] { Root + "Art/Textures/Guns" })) { var t = (TextureImporter)AssetImporter.GetAtPath(AssetDatabase.GUIDToAssetPath(g)); bool bump = t.assetPath.Contains("_Normal"); t.textureType = bump ? TextureImporterType.NormalMap : TextureImporterType.Default; t.sRGBTexture = t.assetPath.Contains("_Color"); t.mipmapEnabled = true; t.anisoLevel = 4; t.maxTextureSize = 2048; t.textureCompression = TextureImporterCompression.CompressedHQ; t.SaveAndReimport(); }
                foreach (var g in AssetDatabase.FindAssets("t:AudioClip", new[] { Root + "Audio" })) { var a = (AudioImporter)AssetImporter.GetAtPath(AssetDatabase.GUIDToAssetPath(g)); var s = a.defaultSampleSettings; bool amb = a.assetPath.Contains("forest") || a.assetPath.Contains("night") || a.assetPath.Contains("sea.") || a.assetPath.Contains("shore") || a.assetPath.Contains("alarm") || a.assetPath.Contains("radio"); s.loadType = amb ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad; s.compressionFormat = amb ? AudioCompressionFormat.Vorbis : AudioCompressionFormat.ADPCM; s.quality = .6f; a.defaultSampleSettings = s; a.SaveAndReimport(); }
            }
            finally { AssetDatabase.StopAssetEditing(); }
        }
        static void Tex(string n, System.Action<TextureImporter> f) { var t = (TextureImporter)AssetImporter.GetAtPath(Root + "Art/Textures/" + n + ".png"); t.alphaIsTransparency = true; t.mipmapEnabled = true; f(t); t.SaveAndReimport(); }

        /// <summary>Every part of the hunter that has textures of its own.</summary>
        public static readonly string[] HunterParts = { "Body_Jacket", "Legs_Boots", "Hands_Fingerless", "Hands_Gloves", "Head_Beard", "Head_Ponytail", "Hat_Beanie", "Hat_Cap", "Hat_Ranger", "Gear_Backpack", "Gear_Bandolier" };
        public static void Materials()
        {
            Make("Bark", "Stylized", m => { F(m, "_Bump", .85f); F(m, "_BumpScale", 5.5f); F(m, "_Gloss", .05f); F(m, "_Rim", .30f); F(m, "_NoiseScale", 1.6f); F(m, "_NoiseAmp", .30f); F(m, "_Grain", .55f); });
            Make("Stone", "Stylized", m => { F(m, "_Bump", .55f); F(m, "_BumpScale", 6); F(m, "_Gloss", .12f); F(m, "_Rim", .35f); F(m, "_NoiseScale", 2.4f); F(m, "_NoiseAmp", .26f); });
            Make("Built", "Stylized", m => { F(m, "_Bump", .22f); F(m, "_BumpScale", 7); F(m, "_Gloss", .20f); F(m, "_Rim", .30f); F(m, "_NoiseScale", 3f); F(m, "_NoiseAmp", .16f); });
            Make("Metalwork", "Stylized", m => { F(m, "_Gloss", .72f); F(m, "_Rim", .55f); F(m, "_NoiseScale", 9f); F(m, "_NoiseAmp", .10f); F(m, "_Metal", .55f); });
            Make("GunMetal", "Hardware", m => { F(m, "_Metal", 1); F(m, "_Gloss", .84f); F(m, "_Wear", .60f); });
            Make("GunWood", "Hardware", m => { F(m, "_Wood", 1); F(m, "_Metal", .10f); F(m, "_Gloss", .56f); F(m, "_Wear", .7f); F(m, "_Rim", .35f); });
            foreach (var (n, f, bump, metal) in new[] { ("GunPistol", "Pistol", 1f, 1f), ("GunRifle", "Rifle", 1f, 1f), ("GunWrap", "Wrap", 1.2f, 0f) }) Make(n, "Gun", m => { m.SetTexture("_Color0", Load<Texture2D>($"Art/Textures/Guns/{f}_Color.jpg")); m.SetTexture("_Bumps", Load<Texture2D>($"Art/Textures/Guns/{f}_Normal.jpg")); if (metal > 0) m.SetTexture("_Arm", Load<Texture2D>($"Art/Textures/Guns/{f}_Arm.jpg")); F(m, "_Bump", bump); F(m, "_Metal", metal); F(m, "_Gloss", metal > 0 ? .9f : 0); m.SetColor("_Tint", metal > 0 ? new Color(1.25f, 1.22f, 1.18f, 1) : Color.white); });
            Make("Screen", "Screen", m => { }); Make("Glass", "Glass", m => { }); Make("Slime", "Stylized", m => { F(m, "_Emission", 1.5f); F(m, "_NoiseAmp", .25f); F(m, "_NoiseScale", 7); F(m, "_Gloss", .8f); });
            Make("Gold", "Stylized", m => { F(m, "_Gloss", .88f); F(m, "_Rim", .65f); F(m, "_NoiseScale", 6f); F(m, "_NoiseAmp", .05f); F(m, "_Metal", .85f); F(m, "_Emission", .10f); });
            Make("Enamel", "Hardware", m => { F(m, "_Metal", .35f); F(m, "_Gloss", .66f); F(m, "_Wear", .55f); F(m, "_Rim", .40f); });
            Make("Lens", "Stylized", m => { F(m, "_Gloss", .9f); F(m, "_NoiseAmp", 0); F(m, "_Emission", 0); });
            Make("Ground", "Stylized", m => { F(m, "_Bump", .60f); F(m, "_BumpScale", 9); F(m, "_Litter", 1); F(m, "_Gloss", .03f); F(m, "_Rim", .12f); F(m, "_Wrap", .30f); F(m, "_NoiseScale", 1.1f); F(m, "_NoiseAmp", .30f); });
            Make("Glow", "Stylized", m => { F(m, "_Emission", 3.2f); F(m, "_NoiseAmp", 0); });
            Make("Eyes", "Stylized", m => { F(m, "_Gloss", .95f); F(m, "_Rim", .5f); F(m, "_NoiseAmp", 0); F(m, "_Shine", 1.1f); });
            Make("Character", "Character", m => { }); 
            foreach (var n in HunterParts) Make("Hunter_" + n, "Person", m => { m.SetTexture("_Mask", Load<Texture2D>($"Art/Textures/Hunter/{n}_M.png")); m.SetTexture("_Relief", Load<Texture2D>($"Art/Textures/Hunter/{n}_N.png")); F(m, "_Skin", n.StartsWith("Head") || n == "Hands_Fingerless" ? 1 : 0); });
            var atlas = Load<Texture2D>("Art/Textures/LeafAtlas.png");
            Make("Leaves", "Foliage", m => { m.SetTexture("_Atlas", atlas); F(m, "_Trans", 1.1f); F(m, "_Bend", .09f); F(m, "_Flutter", .022f); F(m, "_Vary", .35f); });
            Make("Plants", "Foliage", m => { m.SetTexture("_Atlas", atlas); F(m, "_Trans", .9f); F(m, "_Bend", .025f); F(m, "_Flutter", .010f); F(m, "_Vary", .30f); });
            Make("Grass", "Foliage", m => { m.SetTexture("_Atlas", atlas); F(m, "_Trans", .8f); F(m, "_Bend", .10f); F(m, "_Flutter", .02f); F(m, "_WindByUV", 1); F(m, "_Vary", .15f); });
            Make("TallGrass", "Foliage", m => { m.SetTexture("_Atlas", atlas); F(m, "_Trans", .9f); F(m, "_Bend", .17f); F(m, "_Flutter", .03f); F(m, "_WindByUV", 1); F(m, "_Vary", .22f); });
            Make("Sky", "Sky", m => { }); Make("Water", "Water", m => { m.SetColor("_Shallow", Lin(.085f, .30f, .20f)); m.SetColor("_Deep", Lin(.010f, .070f, .072f)); F(m, "_Clarity", 1.1f); F(m, "_Sea", 0); });
            Make("Sea", "Water", m => { m.SetColor("_Shallow", Lin(.040f, .43f, .42f)); m.SetColor("_Deep", Lin(.004f, .070f, .170f)); F(m, "_Clarity", 3.4f); F(m, "_Sea", 1); }); Make("Beam", "Beam", m => { });
            Make("FxSoft", "Particle", m => m.SetTexture("_Tex", Load<Texture2D>("Art/Textures/SoftDot.png"))); Make("FxDrop", "Particle", m => m.SetTexture("_Tex", Load<Texture2D>("Art/Textures/SoftDot.png"))); Make("FxLeaf", "Particle", m => m.SetTexture("_Tex", Load<Texture2D>("Art/Textures/LeafBit.png"))); Make("FxSpark", "Particle", m => { m.SetTexture("_Tex", Load<Texture2D>("Art/Textures/Spark.png")); m.SetColor("_Tint", new Color(2.2f, 1.9f, 1.2f, 1)); }); Make("FxFlame", "Particle", m => { m.SetTexture("_Tex", Load<Texture2D>("Art/Textures/SoftDot.png")); m.SetColor("_Tint", new Color(2.6f, 1.7f, .9f, 1)); }); Make("FxTracer", "Particle", m => { }); Make("FxFirefly", "Particle", m => { m.SetTexture("_Tex", Load<Texture2D>("Art/Textures/SoftDot.png")); m.SetColor("_Tint", new Color(3.2f, 3.0f, 1.0f, 1)); }); Make("FxMist", "Particle", m => { m.SetTexture("_Tex", Load<Texture2D>("Art/Textures/SoftDot.png")); F(m, "_Soft", 1.6f); });
            foreach (var (n, a, b, c, d) in new[] { ("Deer", Lin(.44f, .19f, .07f), Lin(.86f, .70f, .50f), Lin(.10f, .06f, .04f), Lin(.10f, .05f, .03f)), ("Boar", Lin(.17f, .095f, .055f), Lin(.72f, .62f, .46f), Lin(.42f, .22f, .18f), Lin(.055f, .03f, .02f)), ("Rabbit", Lin(.50f, .33f, .19f), Lin(.90f, .84f, .74f), Lin(.75f, .42f, .36f), Lin(.20f, .10f, .05f)) })
                Make(n, "Character", m => { m.SetColor("_ColA", a); m.SetColor("_ColB", b); m.SetColor("_ColC", c); m.SetColor("_ColD", d); });
            Make("Parrot", "Character", m => { F(m, "_Fur", .06f); F(m, "_Gloss", .22f); F(m, "_Rim", .5f); });
            AssetDatabase.SaveAssets();
        }
        static void F(Material m, string p, float v) => m.SetFloat(p, v);
        static void Make(string name, string shader, System.Action<Material> setup)
        {
            string path = $"{Root}Art/Materials/{name}.mat"; var sh = Shader.Find("WildGuess/" + shader); if (!sh) throw new System.Exception("Missing shader " + shader); var m = AssetDatabase.LoadAssetAtPath<Material>(path); bool made = !m; if (made) m = new Material(sh); else m.shader = sh; m.enableInstancing = true; setup(m); if (made) AssetDatabase.CreateAsset(m, path); else EditorUtility.SetDirty(m);
        }
    }
}
