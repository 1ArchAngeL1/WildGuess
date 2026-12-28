using UnityEngine;

namespace WildGuess
{
    /// <summary>
    /// Rings on the water that spread, cross and fade: from legs, swimmers, bullets, balls and anything that falls in.
    /// A small wave simulation on the graphics card that follows the camera, and sleeps when nothing moves.
    /// </summary>
    public class WaterRipples : MonoBehaviour
    {
        const int Size = 512; const float Span = 38; const float Step = 1 / 60f; static WaterRipples it; static readonly Vector4[] queue = new Vector4[32]; static int waiting;
        RenderTexture a, b; Material sim; Vector2 centre; float awake, owed; readonly Vector4[] stamps = new Vector4[32]; static readonly int tex = Shader.PropertyToID("_WGRipple"), area = Shader.PropertyToID("_WGRippleArea"), shift = Shader.PropertyToID("_Shift"), count = Shader.PropertyToID("_Count"), list = Shader.PropertyToID("_Stamps");
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() { it = null; waiting = 0; Shader.SetGlobalVector(area, Vector4.zero); }

        /// <summary>Pushes the surface down here. Radius in metres, push in metres.</summary>
        public static void Stamp(Vector3 p, float radius, float push)
        {
            if (Settings.Quality == 0 || !Camera.main) return; if (!it) { it = new GameObject("Water ripples").AddComponent<WaterRipples>(); } var c = Camera.main.transform.position; if (new Vector2(p.x - c.x, p.z - c.z).sqrMagnitude > Span * Span * .22f) return; if (waiting < 32) queue[waiting++] = new Vector4(p.x, p.z, radius, push); it.awake = 9;
        }
        void Awake()
        {
            sim = new Material(GameConfig.Get.ripples); RenderTexture New() { var t = new RenderTexture(Size, Size, 0, RenderTextureFormat.RGHalf) { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp }; t.Create(); var was = RenderTexture.active; RenderTexture.active = t; GL.Clear(false, true, Color.clear); RenderTexture.active = was; return t; } a = New(); b = New(); centre = Snap();
        }
        void OnDestroy() { Shader.SetGlobalVector(area, Vector4.zero); if (a) a.Release(); if (b) b.Release(); if (sim) Destroy(sim); }
        static Vector2 Snap() { const float t = Span / Size; var p = Camera.main ? Camera.main.transform.position : default; return new Vector2(Mathf.Round(p.x / t) * t, Mathf.Round(p.z / t) * t); }

        void LateUpdate()
        {
            if (awake <= 0) { waiting = 0; Shader.SetGlobalVector(area, Vector4.zero); return; } awake -= Time.deltaTime; owed = Mathf.Min(owed + Time.deltaTime, Step * 3);
            while (owed >= Step)
            {
                owed -= Step; var now = Snap(); var move = (now - centre) / Span; centre = now; for (int i = 0; i < waiting; i++) { var s = queue[i]; stamps[i] = new Vector4((s.x - centre.x) / Span + .5f, (s.y - centre.y) / Span + .5f, s.z / Span, s.w); }
                sim.SetVector(shift, move); sim.SetInt(count, waiting); sim.SetVectorArray(list, stamps); waiting = 0; Graphics.Blit(a, b, sim); (a, b) = (b, a);
            }
            Shader.SetGlobalTexture(tex, a); Shader.SetGlobalVector(area, new Vector4(centre.x, centre.y, Span, Mathf.Clamp01(awake)));
        }
    }
}
