using UnityEngine;

namespace WildGuess
{
    /// <summary>An overgrown shrine to a monkey king. A few of its torches still burn, and nobody knows who lights them.</summary>
    public class Shrine : MonoBehaviour
    {
        public Transform[] torches; public Material flame;
        void Awake()
        {
            for (int i = 0; i < torches.Length; i += 2)
            {
                var g = new GameObject("Flame"); g.transform.SetParent(torches[i], false); var ps = g.AddComponent<ParticleSystem>(); ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear); var m = ps.main; m.startLifetime = new ParticleSystem.MinMaxCurve(.35f, .75f); m.startSpeed = .9f; m.startSize = new ParticleSystem.MinMaxCurve(.16f, .34f); m.startColor = new ParticleSystem.MinMaxGradient(new Color(1, .75f, .22f, .9f), new Color(1, .38f, .08f, .8f)); m.gravityModifier = -.12f; m.simulationSpace = ParticleSystemSimulationSpace.World;
                var e = ps.emission; e.rateOverTime = 26; var s = ps.shape; s.shapeType = ParticleSystemShapeType.Cone; s.angle = 6; s.radius = .09f; s.rotation = new Vector3(-90, 0, 0); var z = ps.sizeOverLifetime; z.enabled = true; z.size = new ParticleSystem.MinMaxCurve(1, AnimationCurve.Linear(0, 1, 1, .15f)); ps.GetComponent<ParticleSystemRenderer>().sharedMaterial = flame; ps.Play();
                var l = new GameObject("Glow").AddComponent<Light>(); l.transform.SetParent(g.transform, false); l.transform.localPosition = Vector3.up * .3f; l.color = new Color(1, .60f, .24f); l.range = 7; l.intensity = 2.8f; l.gameObject.AddComponent<Flicker>();
            }
        }
    }
}
