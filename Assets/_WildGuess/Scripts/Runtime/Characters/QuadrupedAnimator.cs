using UnityEngine;

namespace WildGuess
{
    /// <summary>Walk, trot, hop and graze for the deer, boar and rabbit, sized from each skeleton.</summary>
    [DefaultExecutionOrder(50)]
    public class QuadrupedAnimator : MonoBehaviour
    {
        public Transform visual; public float walkStride = 1.1f, runStride = 2.6f, runAt = 3.5f, lift = .12f, graze = 55; public bool hop; public Huntable huntable;
        PoseRig rig; PoseRig.Bone hips, chest, neck, head, eyes, tail; readonly PoseRig.Bone[,] leg = new PoseRig.Bone[4, 3]; readonly Vector3[] foot = new Vector3[4]; float phase, speed, seed, eat, down; Vector3 last, n = Vector3.up; float hipY;

        void Start()
        {
            rig = new PoseRig(visual); hips = rig["hips"]; chest = rig["chest"]; neck = rig["neck"]; head = rig["head"]; eyes = rig["eyes"]; tail = rig["tail0"]; string[] a = { "arm.L", "arm.R", "thigh.L", "thigh.R" }, b = { "fore.L", "fore.R", "shin.L", "shin.R" }, c = { "hand.L", "hand.R", "foot.L", "foot.R" };
            for (int i = 0; i < 4; i++) { leg[i, 0] = rig[a[i]]; leg[i, 1] = rig[b[i]]; leg[i, 2] = rig[c[i]]; foot[i] = leg[i, 2].restPos; } hipY = hips.restPos.y; seed = Mathf.Repeat(GetInstanceID() * .137f, 50); last = transform.position;
        }

        void LateUpdate()
        {
            float dt = Time.deltaTime; if (dt <= 0 || huntable && huntable.Body) return; var v = (transform.position - last) / dt; last = transform.position; v.y = 0; speed = Mathf.Lerp(speed, Mathf.Min(v.magnitude, 12), 1 - Mathf.Exp(-10 * dt)); float run = Mathf.InverseLerp(runAt * .6f, runAt, speed), stride = Mathf.Lerp(walkStride, runStride, run), amp = Mathf.Clamp01(speed * 2.5f), t = Time.time + seed; phase += speed / stride * dt;
            down = Mathf.MoveTowards(down, huntable && huntable.IsDown ? 1 : 0, dt * 3); float dn = Mathf.SmoothStep(0, 1, down);
            if (Physics.Raycast(transform.position + Vector3.up, Vector3.down, out var hit, 2.5f, Layers.World)) n = Vector3.Slerp(n, hit.normal, 1 - Mathf.Exp(-6 * dt)); visual.rotation = Quaternion.FromToRotation(Vector3.up, Vector3.Slerp(Vector3.up, n, .8f)) * transform.rotation * Quaternion.Euler(0, 0, 86 * dn); visual.position = transform.position + Vector3.up * (.16f * hipY * dn); if (huntable) { float since = Time.time - huntable.StruckAt; if (since < .5f) { var d = huntable.StruckDir; visual.rotation = Quaternion.AngleAxis(11 * Mathf.Sin(Mathf.Sqrt(since / .5f) * Mathf.PI), new Vector3(d.z, 0, -d.x + .01f).normalized) * visual.rotation; } if (huntable.Wounded && speed > .2f) { float limp = Mathf.Max(0, Mathf.Sin(phase * Mathf.PI * 2)); visual.position -= Vector3.up * (.05f * hipY * limp); visual.rotation *= Quaternion.Euler(3 * limp, 0, 4 * limp); } }
            float duty = Mathf.Lerp(.62f, .38f, run), S = Mathf.Min(stride * duty * .5f, hipY * .55f), hopY = hop ? Mathf.Abs(Mathf.Sin(phase * Mathf.PI * 2)) * .11f * amp : 0, bob = Mathf.Sin(phase * Mathf.PI * (run > .5f ? 2 : 4)) * hipY * Mathf.Lerp(.015f, .07f, run) * amp + hopY, flex = Mathf.Sin(phase * Mathf.PI * 2 + .7f) * (hop ? 18 : 9) * Mathf.Max(run, hop ? 1 : 0) * amp;
            eat = Mathf.MoveTowards(eat, speed < .1f && Mathf.PerlinNoise(t * .13f, 2) > .46f && dn < .1f ? 1 : 0, dt * 1.1f); float g = Mathf.SmoothStep(0, 1, eat); rig.Move(hips, hips.restPos + Vector3.up * bob); rig.Rotate(hips, Quaternion.Euler(-flex, 0, 0)); rig.Rotate(chest, Quaternion.Euler(flex * .7f + g * 6, 0, 0));
            float ly = (Mathf.PerlinNoise(t * .3f, 5) - .5f) * 90 * (1 - g) * (1 - run); rig.Rotate(neck, Quaternion.Euler(g * graze + run * 14 + Mathf.Sin(phase * Mathf.PI * 4) * 3 * amp, ly * .5f, 0)); rig.Rotate(head, Quaternion.Euler(g * graze * 1.15f + Mathf.Sin(t * 6) * 3 * g, ly, 0)); rig.Rotate(tail, Quaternion.Euler(-flex, Mathf.Sin(t * 5) * 22 * Mathf.PerlinNoise(t * .5f, 9), 0));
            for (int i = 0; i < 4; i++)
            {
                bool front = i < 2; float off = hop ? (front ? 0 : .42f) + i * .04f : Mathf.Lerp(i is 0 or 3 ? 0 : .5f, front ? i * .1f : .5f + i * .06f, run), q = Mathf.Repeat(phase + off, 1); var p = foot[i]; bool air = q >= duty;
                if (!air) p.z += Mathf.Lerp(S, -S, q / duty) * amp; else { float w = (q - duty) / (1 - duty); p.z += Mathf.Lerp(-S, S, w * w * (3 - 2 * w)) * amp; p.y += Mathf.Sin(w * Mathf.PI) * lift * amp; } p.y += hopY * .6f;
                p = Vector3.Lerp(p, foot[i] + new Vector3(0, 0, front ? .1f : -.1f) * hipY, dn); for (int k = 0; k < 3; k++) rig.Rotate(leg[i, k], Quaternion.identity); rig.Reach(leg[i, 0], leg[i, 1], leg[i, 2], visual.TransformPoint(p), visual.rotation * new Vector3(0, 0, front ? -1 : 1), .03f); float bend = air ? Mathf.Sin((q - duty) / (1 - duty) * Mathf.PI) * 42 * amp : 0; rig.Rotate(leg[i, 2], Quaternion.Euler(bend, 0, 0));
            }
            eyes.t.localScale = dn > .5f || Mathf.Repeat(t * .31f, 1) < .035f ? new Vector3(1, .15f, 1) : Vector3.one;
        }
    }
}
