using System.Collections.Generic;
using UnityEngine;

namespace WildGuess
{
    /// <summary>Poses a skeleton in character space, whatever axes the bones were exported with.</summary>
    public class PoseRig
    {
        public class Bone { public Transform t; public Quaternion rest; public Vector3 restPos, localPos; }
        public readonly Transform root; readonly Dictionary<string, Bone> bones = new();

        public PoseRig(Transform root)
        {
            this.root = root; var inv = Quaternion.Inverse(root.rotation);
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) if (!bones.ContainsKey(t.name)) bones[t.name] = new Bone { t = t, rest = inv * t.rotation, restPos = root.InverseTransformPoint(t.position), localPos = t.localPosition };
        }

        public Bone this[string n] => bones.TryGetValue(n, out var b) ? b : null;

        /// <summary>delta = rotation away from the rest pose, expressed in character space.</summary>
        public void Rotate(Bone b, Quaternion delta) => b.t.rotation = root.rotation * delta * b.rest;
        public void Move(Bone b, Vector3 charPos) => b.t.position = root.TransformPoint(charPos);

        /// <summary>Two-bone IK in world space. Overreach slides the joint a little instead of popping.</summary>
        public void Reach(Bone upper, Bone lower, Bone end, Vector3 target, Vector3 pole, float slack = 0)
        {
            upper.t.localPosition = upper.localPos; Vector3 a = upper.t.position; float l1 = Vector3.Distance(a, lower.t.position), l2 = Vector3.Distance(lower.t.position, end.t.position);
            var d = target - a; float m = d.magnitude, max = (l1 + l2) * .998f; if (m > max && slack > 0) { a += d / m * Mathf.Min(slack, m - max); upper.t.position = a; d = target - a; m = d.magnitude; }
            float len = Mathf.Clamp(m, Mathf.Abs(l1 - l2) + .01f, max); var dir = m > 1e-4f ? d / m : root.forward; var side = Vector3.ProjectOnPlane(pole, dir); side = side.sqrMagnitude > 1e-5f ? side.normalized : Vector3.ProjectOnPlane(root.up, dir).normalized;
            float cos = Mathf.Clamp((l1 * l1 + len * len - l2 * l2) / (2 * l1 * len), -1, 1); var elbow = a + dir * (l1 * cos) + side * (l1 * Mathf.Sqrt(1 - cos * cos));
            upper.t.rotation = Quaternion.FromToRotation(lower.t.position - a, elbow - a) * upper.t.rotation;
            lower.t.rotation = Quaternion.FromToRotation(end.t.position - lower.t.position, a + dir * len - lower.t.position) * lower.t.rotation;
        }

        /// <summary>Puts the wrist on a target with the forearm coming from a chosen direction. The shoulder, out of sight, slides to where it is needed.</summary>
        public void Lead(Bone upper, Bone lower, Bone end, Vector3 target, Vector3 toElbow)
        {
            upper.t.localPosition = upper.localPos; Vector3 a = upper.t.position, e = lower.t.position, w = end.t.position; float l1 = Vector3.Distance(a, e), l2 = Vector3.Distance(e, w); var elbow = target + toElbow.normalized * l2; var d = (elbow - a).normalized;
            upper.t.rotation = Quaternion.FromToRotation(e - a, d) * upper.t.rotation; upper.t.position = elbow - d * l1; lower.t.rotation = Quaternion.FromToRotation(end.t.position - lower.t.position, target - lower.t.position) * lower.t.rotation;
        }

        /// <summary>Sets a hand's rotation and turns the forearm part of the way with it, so the wrist never wrings.</summary>
        public void Roll(Bone fore, Bone hand, Quaternion want, float share)
        {
            var axis = (hand.t.position - fore.t.position).normalized; var d = want * Quaternion.Inverse(hand.t.rotation); float a = Mathf.DeltaAngle(0, 2 * Mathf.Atan2(d.x * axis.x + d.y * axis.y + d.z * axis.z, d.w) * Mathf.Rad2Deg); fore.t.rotation = Quaternion.AngleAxis(a * share, axis) * fore.t.rotation; hand.t.rotation = want;
        }

        /// <summary>Points an end bone: rest directions (fingers, palm) in character space map onto wanted world directions.</summary>
        public void Aim(Bone b, Vector3 restFwd, Vector3 restUp, Vector3 fwd, Vector3 up)
        {
            if (fwd.sqrMagnitude < 1e-6f) return; b.t.rotation = Quaternion.LookRotation(fwd, up) * Quaternion.Inverse(Quaternion.LookRotation(restFwd, restUp)) * b.rest;
        }
    }
}
