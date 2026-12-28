using UnityEngine;

namespace WildGuess
{
    /// <summary>The bronze gong at the ruined shrine. Anybody can ring it, and the whole island hears it.</summary>
    public class Gong : MonoBehaviour, IInteractable, IMonkeyUse
    {
        public static Gong Instance { get; private set; } public Transform disc; float ring;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() => Instance = null;
        void OnEnable() => Instance = this; void OnDisable() { if (Instance == this) Instance = null; }
        public string Prompt => IslandState.Instance && ring <= .15f ? "Ring the gong" : null; public void Interact(HunterAvatar who) => IslandState.Instance.GongRpc(); public string PromptFor(MonkeyAvatar who) => Prompt; public void Use(MonkeyAvatar who) => IslandState.Instance.GongRpc();
        public void Ring() { ring = 1; Sfx.Play(GameConfig.Get.gong, disc.position, 1, 170, 0); }
        void Update() { if (ring <= 0) return; ring = Mathf.Max(0, ring - Time.deltaTime * .16f); disc.localRotation = Quaternion.Euler(Mathf.Sin(Time.time * 7) * 22 * ring * ring, 0, 0); }
    }
}
