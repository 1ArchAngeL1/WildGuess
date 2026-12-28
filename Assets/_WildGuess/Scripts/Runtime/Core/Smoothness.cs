using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace WildGuess
{
    /// <summary>Keeps frames evenly spaced: in step with the screen, and never more pixels than a laptop can fill in time. Follows what the player picked in the settings.</summary>
    public class Smoothness : MonoBehaviour
    {
        const float PixelsPerMs = 5e5f; int w, h; double hz; bool stale = true;       // measured on an M3 Pro, with some room to spare
        void OnEnable() => Settings.Changed += Again; void OnDisable() => Settings.Changed -= Again; void Again() { stale = true; Screens(); }
        void Start() { if (PlayerPrefs.HasKey(Settings.Window.key)) Screens(); }

        /// <summary>Only touches the window when the player asks for the other kind.</summary>
        static void Screens() { if (Application.isEditor) return; bool full = Settings.Window == 1; if (Screen.fullScreen == full) return; if (full) { var r = Screen.currentResolution; Screen.SetResolution(r.width, r.height, FullScreenMode.FullScreenWindow); } else Screen.SetResolution(Mathf.RoundToInt(Screen.currentResolution.width * .7f), Mathf.RoundToInt(Screen.currentResolution.height * .7f), FullScreenMode.Windowed); }

        void Update()
        {
            AudioListener.volume = Settings.Master; double now = Screen.currentResolution.refreshRateRatio.value; if (!stale && w == Screen.width && h == Screen.height && hz == now) return; stale = false; w = Screen.width; h = Screen.height; hz = now;
            int pick = Settings.Frames, skip = Mathf.Clamp(Mathf.RoundToInt((float)hz / 100), 1, 4); float rate = (float)hz / skip; if (pick == 0) { Application.targetFrameRate = -1; QualitySettings.vSyncCount = skip; } else { QualitySettings.vSyncCount = 0; rate = pick == 1 ? 60 : pick == 2 ? 30 : 120; Application.targetFrameRate = pick == 3 ? -1 : (int)rate; }       // 60 stays 60, 120 stays 120, a 175 Hz screen gets a steady 87
            QualitySettings.lodBias = Settings.Quality.Now switch { 0 => .75f, 1 => 1, _ => 1.4f }; var cam = Camera.main; if (cam) { var d = new float[32]; d[Layers.Grass] = Settings.Quality.Now switch { 0 => 26, 1 => 40, _ => 52 }; cam.layerCullDistances = d; }
            if (Application.isEditor || GraphicsSettings.currentRenderPipeline is not UniversalRenderPipelineAsset a) return;       // in the editor this would change the asset on disk
            a.renderScale = Settings.Sharp.Now switch { 1 => 1, 2 => .85f, 3 => .7f, 4 => .55f, _ => Mathf.Clamp(Mathf.Sqrt(PixelsPerMs * 1000f / Mathf.Max(30f, rate) / Mathf.Max(1f, (float)w * h)), .6f, 1) }; a.shadowDistance = Settings.Quality.Now switch { 0 => 28, 1 => 45, _ => 62 }; a.msaaSampleCount = Settings.Quality == 0 ? 1 : Settings.Quality == 1 ? 2 : 4;
        }
    }
}
