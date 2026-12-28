using UnityEngine;

namespace WildGuess
{
    public enum SpawnKind { Hunter, Monkey, Weapon, Ammo, Lab, Item, Ball, High }
    /// <summary>Marks where things can appear. Move or duplicate these in the scene to change a match.</summary>
    public class SpawnPoint : MonoBehaviour
    {
        public SpawnKind kind;
        void OnDrawGizmos() { Gizmos.color = kind switch { SpawnKind.Hunter => Color.red, SpawnKind.Monkey => new Color(1, .7f, .2f), SpawnKind.Weapon => Color.cyan, SpawnKind.Lab => Color.yellow, SpawnKind.High => new Color(.2f, .5f, 1), SpawnKind.Item => Color.magenta, SpawnKind.Ball => Color.white, _ => Color.green }; Gizmos.DrawWireSphere(transform.position + Vector3.up * .3f, .3f); Gizmos.DrawRay(transform.position + Vector3.up * .3f, transform.forward * .7f); }
    }
}
