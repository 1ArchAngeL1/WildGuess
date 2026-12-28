using System.Collections.Generic;
using UnityEngine;

namespace WildGuess
{
    /// <summary>A body that has been hit falls under its own weight, knocked over from the side the shot came from. Made on every machine at the moment it goes down.</summary>
    public class Ragdoll : MonoBehaviour
    {
        class Piece { public int part; public Transform bone; public Rigidbody body; }
        readonly List<Piece> pieces = new(); float age; bool wet;

        /// <summary>Which bones move on their own, and which move along with them.</summary>
        static readonly (string bone, string towards, string along, float mass, float swing, float bend)[] Plan =
        {
            ("hips", "chest", "spine", .28f, 0, 0), ("chest", "neck", "", .26f, 16, 24), ("head", "", "neck eyes", .12f, 28, 36), ("arm.L", "fore.L", "", .035f, 55, 60), ("arm.R", "fore.R", "", .035f, 55, 60), ("fore.L", "hand.L", "hand.L", .03f, 10, 52), ("fore.R", "hand.R", "hand.R", .03f, 10, 52),
            ("thigh.L", "shin.L", "", .05f, 45, 55), ("thigh.R", "shin.R", "", .05f, 45, 55), ("shin.L", "foot.L", "foot.L", .035f, 8, 50), ("shin.R", "foot.R", "foot.R", .035f, 8, 50), ("tail0", "tail2", "tail1", .015f, 40, 40), ("tail2", "tail4", "tail3", .01f, 40, 40), ("tail4", "tail5", "tail5", .008f, 40, 40),
        };

        /// <summary>moving: how fast the whole animal was going. blow: speed given to the part that was hit.</summary>
        public static Ragdoll Drop(Huntable h, Transform visual, Vector3 moving, Vector3 blow, int part, Vector3 point)
        {
            var bones = new Dictionary<string, Transform>(); foreach (var t in visual.GetComponentsInChildren<Transform>(true)) bones.TryAdd(t.name, t); if (!bones.ContainsKey("hips") || !bones.ContainsKey("chest")) return null; float weight = h.Weight; var rag = visual.gameObject.AddComponent<Ragdoll>(); var right = visual.right;
            foreach (var (bone, towards, along, mass, swing, bend) in Plan)
            {
                if (!bones.TryGetValue(bone, out var b)) continue; var parts = new List<int> { System.Array.IndexOf(HitMesh.Parts, bone) }; foreach (var n in along.Split(' ')) if (n != "") parts.Add(System.Array.IndexOf(HitMesh.Parts, n));
                Vector3 axis = towards != "" && bones.TryGetValue(towards, out var end) ? end.position - b.position : b.position - bones["chest"].position; if (axis.sqrMagnitude < 1e-6f) axis = b.up; axis.Normalize(); if (!HitMesh.Measure(h, parts, b.position, axis, out var limb)) continue;
                var body = b.gameObject.AddComponent<Rigidbody>(); body.mass = Mathf.Max(.05f, weight * mass); body.linearDamping = .06f; body.angularDamping = .9f; body.maxAngularVelocity = 22; body.maxDepenetrationVelocity = 2.5f; body.solverIterations = 14; body.solverVelocityIterations = 4; body.interpolation = RigidbodyInterpolation.Interpolate; body.collisionDetectionMode = CollisionDetectionMode.ContinuousSpeculative;
                var c = new GameObject("Ragdoll " + bone) { layer = Layers.Body }; c.transform.SetPositionAndRotation(limb.centre, Quaternion.FromToRotation(Vector3.up, limb.axis)); c.transform.SetParent(b, true); var cap = c.AddComponent<CapsuleCollider>(); cap.radius = limb.radius * .92f; cap.height = Mathf.Max(cap.radius * 2, limb.half * 2); cap.sharedMaterial = Fur;
                var piece = new Piece { part = parts[0], bone = b, body = body }; foreach (int i in parts) rag.owner[i] = rag.pieces.Count; rag.pieces.Add(piece); if (rag.pieces.Count == 1) continue; Rigidbody up = null; for (var t = b.parent; t && !up; t = t.parent) up = t.GetComponent<Rigidbody>(); if (!up) continue;
                var j = b.gameObject.AddComponent<CharacterJoint>(); j.connectedBody = up; j.anchor = Vector3.zero; j.axis = b.InverseTransformDirection(right); j.swingAxis = b.InverseTransformDirection(axis); j.enableProjection = true; j.projectionDistance = .02f; j.enablePreprocessing = false; j.lowTwistLimit = new SoftJointLimit { limit = -bend }; j.highTwistLimit = new SoftJointLimit { limit = bend }; j.swing1Limit = j.swing2Limit = new SoftJointLimit { limit = swing };
            }
            foreach (var p in rag.pieces) p.body.linearVelocity = moving + blow * .38f + Vector3.up * .5f; if (rag.owner.TryGetValue(part, out int hitOn)) { var b = rag.pieces[hitOn].body; b.AddForceAtPosition(blow * (b.mass + weight * .16f), point, ForceMode.Impulse); }
            foreach (var r in visual.GetComponentsInChildren<SkinnedMeshRenderer>()) r.updateWhenOffscreen = true; if (bones.TryGetValue("eyes", out var eyes)) eyes.localScale = new Vector3(1, .12f, 1); return rag;
        }
        readonly Dictionary<int, int> owner = new(); static PhysicsMaterial fur; static PhysicsMaterial Fur => fur ? fur : fur = new PhysicsMaterial("Fur") { dynamicFriction = .75f, staticFriction = .85f, bounciness = .05f };

        void FixedUpdate()
        {
            age += Time.fixedDeltaTime; foreach (var p in pieces) { var at = p.body.worldCenterOfMass; if (at.y > WorldShape.WaterLevel + .3f || WorldShape.Depth(at) <= .02f) continue; float deep = WorldShape.Surface(at) - at.y; if (deep <= 0) continue; if (!wet) { wet = true; if (p.body.linearVelocity.y < -2) Fx.Splash(at, .9f); } p.body.AddForce(Vector3.up * (Mathf.Clamp01(deep / .16f) * 12.5f) - p.body.linearVelocity * 2.6f, ForceMode.Acceleration); p.body.AddTorque(p.body.angularVelocity * -2.5f, ForceMode.Acceleration); }
        }
    }
}
