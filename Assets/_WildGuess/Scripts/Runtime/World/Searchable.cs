using System.Collections.Generic;
using UnityEngine;

namespace WildGuess
{
    /// <summary>Something that has to be worked on for a while: the key is held down instead of pressed.</summary>
    public interface IHold { float Seconds { get; } void Working(Unity.Netcode.NetworkObject who, float dt); }

    /// <summary>A chest, cupboard, chest of drawers or nailed crate. Hunters and monkeys can both look inside; what it holds changes every round.</summary>
    public class Searchable : MonoBehaviour, IInteractable, IMonkeyUse, IHold
    {
        public const float Bite = .55f; public int id; public string title = "chest"; [Tooltip("Seconds of prying before it opens. Zero opens at once")] public float pry; public Transform lid, drawer, doorL, doorR, anchor; float open, bite, shake; bool was; Vector3 shut; Quaternion still; static readonly Dictionary<int, Searchable> all = new();
        public static Searchable Get(int id) => all.TryGetValue(id, out var s) ? s : null; public static IEnumerable<Searchable> All => all.Values; public bool IsOpen => IslandState.Instance && IslandState.Instance.IsOpen(id); public float Seconds => pry;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() => all.Clear();
        void Awake() { if (drawer) shut = drawer.localPosition; still = transform.localRotation; } void OnEnable() => all[id] = this; void OnDisable() { if (Get(id) == this) all.Remove(id); }
        public string Prompt => IslandState.Instance && !IsOpen ? (pry > 0 ? "Hold to pry open the " : "Search the ") + title : null; public void Interact(HunterAvatar who) => IslandState.Instance.OpenRpc((byte)id, who.NetworkObject);
        public string PromptFor(MonkeyAvatar who) => Prompt; public void Use(MonkeyAvatar who) => IslandState.Instance.OpenRpc((byte)id, who.NetworkObject);
        /// <summary>On the machine of whoever is prying, every frame.</summary>
        public void Working(Unity.Netcode.NetworkObject who, float dt) { if ((bite -= dt) > 0) return; bite = Bite; IslandState.Instance.PryRpc((byte)id, who); }
        public void Creak() { shake = 1; Sfx.Play(GameConfig.Get.pry, transform.position + Vector3.up * .3f, .8f, 34, .1f); }

        void Update()
        {
            if (shake > 0) { shake = Mathf.Max(0, shake - Time.deltaTime * 3); transform.localRotation = still * Quaternion.Euler(0, 0, Mathf.Sin(Time.time * 60) * 1.4f * shake); if (lid && open == 0) lid.localRotation = Quaternion.Euler(-7 * shake, 0, 0); }
            bool on = IsOpen; if (on != was) { was = on; if (on) { var c = GameConfig.Get; Sfx.Play(pry > 0 ? c.crateopen : lid ? c.chestopen : c.drawer, transform.position + Vector3.up * .5f, .7f, pry > 0 ? 38 : 22); Fx.Smoke(anchor.position); } } float to = on ? 1 : 0; if (open == to) return;
            open = Mathf.MoveTowards(open, to, Time.deltaTime * (lid ? 1.5f : 2.4f)); float e = 1 - Mathf.Pow(1 - open, 3), over = e + Mathf.Sin(open * Mathf.PI) * .06f; if (lid) lid.localRotation = Quaternion.Euler(-108 * over, 0, 0); if (drawer) drawer.localPosition = shut + Vector3.forward * (.27f * e); if (doorL) doorL.localRotation = Quaternion.Euler(0, 112 * over, 0); if (doorR) doorR.localRotation = Quaternion.Euler(0, -104 * over, 0);
        }
    }
}
