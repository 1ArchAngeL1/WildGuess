using System;
using UnityEngine;

namespace WildGuess
{
    /// <summary>One set of light, air and sky colours.</summary>
    [Serializable]
    public struct Look
    {
        [Tooltip("Direction of the moonlight")] public Vector3 angles; public Color light; public float power, shadow; public Color sky, equator, ground, fog; public float fogDensity; public Color zenith, middle, horizon, cloud; public float cover;
    }

    /// <summary>It is always night on the island. Monkeys see better in it than people do, so the light depends on who is looking.</summary>
    [DefaultExecutionOrder(-20)]
    public class NightSky : MonoBehaviour
    {
        public Light moon; public Look look; [Tooltip("Extra brightness for players who are monkeys: they have no flashlight")] public float monkeyEyes = 1.9f; public float menuEyes = 1.45f;
        float eyes = -1; /// <summary>How much more light a telescope or a scope gathers than bare eyes.</summary>
        public static float Lens { get; set; } = 1; static readonly int dark = Shader.PropertyToID("_WGNight");

        void OnEnable() => Shader.SetGlobalFloat(dark, 1); void OnDestroy() => Shader.SetGlobalFloat(dark, 0);
        void Update()
        {
            float to = (MonkeyAvatar.Local ? monkeyEyes : HunterAvatar.Local ? Lens : menuEyes) * Settings.Brightness; if (Mathf.Abs(eyes - to) < .004f) return;
            eyes = eyes < 0 ? to : Mathf.Lerp(eyes, to, 1 - Mathf.Exp(-9 * Time.unscaledDeltaTime)); Apply(eyes);
        }
        public void Apply(float bright)
        {
            moon.transform.rotation = Quaternion.Euler(look.angles); moon.color = look.light; moon.intensity = look.power * bright; moon.shadowStrength = look.shadow;
            RenderSettings.ambientSkyColor = look.sky * bright; RenderSettings.ambientEquatorColor = look.equator * bright; RenderSettings.ambientGroundColor = look.ground * bright; RenderSettings.fogColor = look.fog * Mathf.Lerp(1, bright, .4f); RenderSettings.fogDensity = look.fogDensity;
        }
    }
}
