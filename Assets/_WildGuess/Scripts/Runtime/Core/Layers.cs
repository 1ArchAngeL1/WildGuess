using UnityEngine;

namespace WildGuess
{
    public static class Layers
    {
        /// <summary>Bodies that have fallen: they lie on the world and touch nothing else.</summary>
        public const int Body = 8, Avatar = 9, Grass = 10, Interact = 11;
        public const int World = 1 << 0, InteractMask = (1 << 0) | (1 << Interact);
        // characters pass through one another, so nobody can block a branch or a doorway
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)] static void Setup() { Physics.IgnoreLayerCollision(Avatar, Avatar, true); for (int i = 1; i < 32; i++) Physics.IgnoreLayerCollision(Body, i, true); }
    }
}
