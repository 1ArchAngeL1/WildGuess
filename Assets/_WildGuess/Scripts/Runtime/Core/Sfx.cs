using System;
using UnityEngine;

namespace WildGuess
{
    /// <summary>One-shot sounds, plus the noise events that spook animals.</summary>
    public static class Sfx
    {
        static AudioSource[] pool; static int next;
        public static void Play(AudioClip c, Vector3 p, float vol = 1, float range = 45, float pitchVar = .06f, bool flat = false)
        {
            if (!c) return; if (pool == null || !pool[0]) { var g = new GameObject("Sfx"); UnityEngine.Object.DontDestroyOnLoad(g); pool = new AudioSource[32]; for (int i = 0; i < pool.Length; i++) { pool[i] = new GameObject("Voice").AddComponent<AudioSource>(); pool[i].transform.parent = g.transform; pool[i].playOnAwake = false; pool[i].rolloffMode = AudioRolloffMode.Linear; pool[i].dopplerLevel = 0; } }
            var a = pool[next++ % pool.Length]; a.transform.position = p; a.clip = c; a.volume = vol * Settings.Effects; a.spatialBlend = flat ? 0 : 1; a.minDistance = 2; a.maxDistance = range; a.pitch = 1 + UnityEngine.Random.Range(-pitchVar, pitchVar); a.Play();
        }
        public static void Ui(AudioClip c, float vol = .7f) => Play(c, Vector3.zero, vol, 10, 0, true);
    }

    public static class Noise { public static event Action<Vector3, float> Heard; public static void Make(Vector3 p, float radius) => Heard?.Invoke(p, radius);
        /// <summary>Server only: a hunter whistled here, or threw peanuts here.</summary>
        public static event Action<Vector3> Whistled, Treats; public static void Whistle(Vector3 p) => Whistled?.Invoke(p); public static void Treat(Vector3 p) => Treats?.Invoke(p);
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() { Heard = null; Whistled = Treats = null; } }

    /// <summary>Small particle bursts and tracers built from two materials.</summary>
    public static class Fx
    {
        static ParticleSystem Make(Vector3 p, Material m, int n, float speed, float size, float life, float gravity, Color a, Color b, float radius = .1f, float spin = 0)
        {
            var g = new GameObject("Fx"); g.transform.position = p; var ps = g.AddComponent<ParticleSystem>(); ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear); var main = ps.main; main.duration = 1; main.loop = false; main.startLifetime = new ParticleSystem.MinMaxCurve(life * .5f, life); main.startSpeed = new ParticleSystem.MinMaxCurve(speed * .3f, speed); main.startSize = new ParticleSystem.MinMaxCurve(size * .5f, size); main.startColor = new ParticleSystem.MinMaxGradient(a, b); main.gravityModifier = gravity; main.simulationSpace = ParticleSystemSimulationSpace.World; main.startRotation = new ParticleSystem.MinMaxCurve(0, 6.28f); main.stopAction = ParticleSystemStopAction.Destroy;
            var e = ps.emission; e.rateOverTime = 0; e.SetBursts(new[] { new ParticleSystem.Burst(0, (short)n) }); var s = ps.shape; s.shapeType = ParticleSystemShapeType.Sphere; s.radius = radius; var c = ps.colorOverLifetime; c.enabled = true; var gr = new Gradient(); gr.SetKeys(new[] { new GradientColorKey(Color.white, 0) }, new[] { new GradientAlphaKey(1, 0), new GradientAlphaKey(.8f, .5f), new GradientAlphaKey(0, 1) }); c.color = gr;
            var z = ps.sizeOverLifetime; z.enabled = true; z.size = new ParticleSystem.MinMaxCurve(1, AnimationCurve.EaseInOut(0, .6f, 1, 1.2f)); if (spin > 0) { var r = ps.rotationOverLifetime; r.enabled = true; r.z = new ParticleSystem.MinMaxCurve(-spin, spin); } ps.GetComponent<ParticleSystemRenderer>().sharedMaterial = m; ps.Play(); return ps;
        }
        static GameConfig C => GameConfig.Get; /// <summary>A gun went off here, on every machine.</summary>
        public static event Action<Vector3> Bang; [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() { Bang = null; holes.Clear(); }
/// <summary>Something heavy lands in the dirt.</summary>
        public static void Thump(Vector3 p) => Make(p + Vector3.up * .05f, C.fxSoft, 9, 1.4f, .16f, .6f, .3f, new Color(.42f, .33f, .22f, .8f), new Color(.30f, .24f, .16f, .7f), .05f);
        /// <summary>A round goes into something solid: chips, dust or sparks of that material, the sound of it, and a mark that stays for a while.</summary>
        public static void Impact(Vector3 p, Vector3 n, Surface s, float size = 1)
        {
            var o = p + n * .03f; var (a, b) = s switch { Surface.Sand => (new Color(.78f, .66f, .45f, .85f), new Color(.62f, .52f, .36f, .8f)), Surface.Wood => (new Color(.62f, .43f, .24f, .9f), new Color(.38f, .25f, .14f, .85f)), Surface.Stone => (new Color(.60f, .60f, .58f, .85f), new Color(.40f, .40f, .40f, .8f)), Surface.Metal => (new Color(.5f, .5f, .5f, .4f), new Color(.4f, .4f, .4f, .3f)), Surface.Cloth => (new Color(.7f, .65f, .6f, .5f), new Color(.5f, .45f, .4f, .4f)), _ => (new Color(.42f, .31f, .19f, .9f), new Color(.30f, .24f, .14f, .85f)) };
            Out(Make(o, C.fxSoft, (int)(9 * size) + 2, 3.2f * size, .24f, .75f, .25f, a, b, .02f), n, 26); if (s is Surface.Wood or Surface.Earth or Surface.Sand) Out(Make(o, C.fxLeaf, (int)(9 * size) + 1, 4.4f * size, s == Surface.Wood ? .055f : .035f, .8f, 1.5f, a, b, .01f, 9), n, 34); if (s is Surface.Stone or Surface.Metal) Out(Make(o, C.fxSpark, (int)(10 * size) + 2, 6.5f, .035f, .30f, .9f, new Color(1, .80f, .40f, 1), new Color(1, .55f, .2f, 1), .01f), n, 40);
            Hole(p, n, s, size); Sfx.Play(s switch { Surface.Wood => C.hitwood, Surface.Stone => C.hitstone, Surface.Metal => C.hitmetal, _ => C.hitdirt }, p, .55f * Mathf.Sqrt(size), 42, .14f);
        }
        static void Out(ParticleSystem ps, Vector3 n, float angle) { var s = ps.shape; s.shapeType = ParticleSystemShapeType.Cone; s.angle = angle; s.radius = .01f; ps.transform.rotation = Quaternion.LookRotation(n); }
        static readonly System.Collections.Generic.Queue<GameObject> holes = new(); static Mesh dot; static Material dark;
        static void Hole(Vector3 p, Vector3 n, Surface s, float size)
        {
            if (s is Surface.Earth or Surface.Sand or Surface.Cloth) return; if (!dot) { dot = new Mesh { vertices = new Vector3[] { new(-.5f, -.5f), new(.5f, -.5f), new(.5f, .5f), new(-.5f, .5f) }, uv = new Vector2[] { new(0, 0), new(1, 0), new(1, 1), new(0, 1) }, triangles = new[] { 0, 1, 2, 0, 2, 3 }, colors = new Color[] { new(.012f, .010f, .008f, 1), new(.012f, .010f, .008f, 1), new(.012f, .010f, .008f, 1), new(.012f, .010f, .008f, 1) } }; dot.RecalculateNormals(); } if (!dark) { dark = new Material(C.fxSoft); dark.SetFloat("_Soft", 0); }
            GameObject g = null; while (holes.Count > 0 && !holes.Peek()) holes.Dequeue(); if (holes.Count >= 48) g = holes.Dequeue(); if (!g) { g = new GameObject("Bullet hole"); g.AddComponent<MeshFilter>().sharedMesh = dot; var r = g.AddComponent<MeshRenderer>(); r.sharedMaterial = dark; r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false; } g.transform.SetPositionAndRotation(p + n * .006f, Quaternion.LookRotation(-n) * Quaternion.Euler(0, 0, UnityEngine.Random.value * 360)); g.transform.localScale = Vector3.one * (Mathf.Lerp(.035f, .075f, size) * UnityEngine.Random.Range(.85f, 1.2f)); holes.Enqueue(g);
        }
        /// <summary>A round found an animal: a tuft of fur and a bright flash, so you know at once.</summary>
        public static void Fur(Vector3 p, Vector3 n) { Make(p + n * .05f, C.fxLeaf, 9, 1.9f, .07f, .8f, .4f, new Color(.55f, .36f, .20f), new Color(.80f, .62f, .40f), .06f, 5); Make(p + n * .08f, C.fxSoft, 5, .7f, .30f, .16f, 0, new Color(1, .92f, .7f, .8f), new Color(1, .8f, .4f, .7f), .02f); }
        public static void Leaves(Vector3 p, int n = 14) => Make(p, C.fxLeaf, n, 1.8f, .17f, 1.7f, .22f, new Color(.55f, .80f, .25f), new Color(.95f, .75f, .25f), .5f, 4);
        public static void Caught(Vector3 p) { Make(p, C.fxSoft, 26, 4.5f, .55f, 1.0f, 0, new Color(1, .85f, .35f, .9f), new Color(1, .50f, .55f, .9f), .25f); Leaves(p, 24); }
        public static void Splat(Vector3 p, bool dung = false) { if (dung) { Make(p, C.fxSoft, 26, 4.4f, .22f, .8f, 1.3f, new Color(.30f, .17f, .07f, .98f), new Color(.17f, .09f, .035f, .95f), .08f); Make(p, C.fxSoft, 5, .9f, .55f, .9f, -.06f, new Color(.42f, .50f, .16f, .45f), new Color(.30f, .38f, .12f, .35f), .08f); return; } Make(p, C.fxSoft, 22, 4.2f, .26f, .7f, 1.1f, new Color(1, .88f, .35f, .95f), new Color(1, .95f, .70f, .9f), .08f); Make(p, C.fxSoft, 6, 1.2f, .5f, .35f, .1f, new Color(1, .92f, .5f, .7f), new Color(1, .96f, .8f, .6f), .05f); }
        public static void Spark(Vector3 p, int n = 3, float spread = .14f) => Make(p, C.fxSpark, n, .35f, .10f, 1.1f, -.05f, new Color(1, .85f, .35f, 1), new Color(1, .97f, .75f, 1), spread, 2);
        public static void Nuts(Vector3 p) => Make(p, C.fxSoft, 30, 2.6f, .075f, 1.6f, 1.2f, new Color(.80f, .58f, .30f), new Color(.62f, .42f, .20f), .2f);
        public static void Smoke(Vector3 p) => Make(p, C.fxSoft, 4, .5f, .16f, 1.1f, -.12f, new Color(.8f, .8f, .8f, .28f), new Color(.6f, .6f, .6f, .2f), .01f);
        /// <summary>Something went into the water: a crown of drops, rings that spread, and the sound of it. Size 1 is a person jumping in.</summary>
        public static void Splash(Vector3 p, float size)
        {
            p.y = WorldShape.Surface(p) + .02f; float glow = .30f * Settings.Brightness; Color a = new(glow * .8f, glow, glow * 1.05f, .85f), b = new(glow * .5f, glow * .75f, glow * .85f, .6f); var up = Make(p, C.fxDrop, (int)(10 + 44 * size), 1.8f + 3.4f * size, .05f + .06f * size, .55f + .5f * size, 1.5f, a, b, .05f + .16f * size); var s = up.shape; s.shapeType = ParticleSystemShapeType.Cone; s.angle = 24; s.rotation = new Vector3(-90, 0, 0);
            if (size > .3f) Make(p, C.fxDrop, (int)(8 * size), .8f, .35f * size + .1f, .5f, .1f, a * new Color(1, 1, 1, .5f), b * new Color(1, 1, 1, .4f), .2f * size); WaterRipples.Stamp(p, .16f + .22f * size, .05f + .10f * size); var c = C; Sfx.Play(size > .7f ? c.bigsplash : size > .4f ? c.splash : c.plip, p, .35f + .5f * Mathf.Min(1, size), 18 + 34 * size, .12f);
        }
        /// <summary>A whiff of something, slowly rising.</summary>
        public static void Stink(Vector3 p) { Make(p, C.fxSoft, 3, .32f, .46f, 1.9f, -.05f, new Color(.40f, .54f, .16f, .34f), new Color(.28f, .40f, .10f, .24f), .16f, .6f); Make(p, C.fxSoft, 5, 1.1f, .022f, 1.1f, -.02f, new Color(.02f, .02f, .02f, 1), new Color(.05f, .05f, .04f, 1), .34f); }
        public static void Puff(Vector3 p) => Make(p, C.fxSoft, 14, 2.2f, .7f, .9f, -.05f, new Color(.9f, .92f, .95f, .7f), new Color(.75f, .8f, .85f, .6f), .2f);
        public static void Muzzle(Vector3 p, Vector3 dir)
        {
            Bang?.Invoke(p);
            Make(p, C.fxSoft, 6, 1.6f, .20f, .10f, 0, new Color(1, .85f, .4f), new Color(1, .55f, .15f), .02f); Make(p + dir * .1f, C.fxSoft, 6, 1.4f, .22f, .7f, -.1f, new Color(.8f, .8f, .8f, .35f), new Color(.6f, .6f, .6f, .3f), .03f);
            var l = new GameObject("Flash").AddComponent<Light>(); l.transform.position = p + dir * .2f; l.color = new Color(1, .7f, .3f); l.intensity = 14; l.range = 9; UnityEngine.Object.Destroy(l.gameObject, .06f);
        }
    }
}
