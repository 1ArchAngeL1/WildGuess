using UnityEngine;

namespace WildGuess
{
    /// <summary>Two beams that sweep across the island.</summary>
    public class LighthouseLamp : MonoBehaviour
    {
        public Material beam; public float secondsPerTurn = 14, range = 150, power = 900;

        void Start()
        {
            for (int i = 0; i < 2; i++)
            {
                var g = new GameObject("Beam " + (i + 1)).transform; g.SetParent(transform, false); g.localRotation = Quaternion.Euler(7f, i * 180, 0); g.localPosition = g.localRotation * Vector3.forward * .4f;
                var l = g.gameObject.AddComponent<Light>(); l.type = LightType.Spot; l.range = range; l.spotAngle = 15; l.innerSpotAngle = 6; l.color = new Color(1, .90f, .70f); l.intensity = power; l.shadows = LightShadows.None; LightBeam.Make(g, 125, 13, beam);
            }
        }

        void Update() => transform.localRotation = Quaternion.Euler(0, (float)(Time.timeAsDouble * 360 / secondsPerTurn % 360), 0);
    }
}
