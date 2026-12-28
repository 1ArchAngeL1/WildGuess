using UnityEngine;

namespace WildGuess
{
    public enum Surface : byte { Earth, Sand, Wood, Stone, Metal, Cloth }

    /// <summary>What a boot lands on and a bullet goes into, and so what it sounds and looks like.</summary>
    public static class Footing
    {
        public static AudioClip Step(Vector3 p)
        {
            var c = GameConfig.Get; if (p.y < WorldShape.WaterLevel && WorldShape.Depth(p) > 0) return p.y < WorldShape.WaterLevel - .35f ? c.wade : c.splash; if (!Physics.Raycast(p + Vector3.up * .4f, Vector3.down, out var h, 1.2f, Layers.World)) return c.step;
            return Of(h.collider, p) switch { Surface.Sand => c.stepsand, Surface.Wood => c.stepwood, Surface.Stone or Surface.Metal => c.stepstone, _ => c.step };
        }
        public static Surface Of(Collider c, Vector3 p)
        {
            for (var t = c.transform; t; t = t.parent) switch (t.name)
                {
                    case "Ground": var q = new Vector2(p.x, p.z); return WorldShape.Coast(q) > -WorldShape.Sand(q) ? Surface.Sand : Surface.Earth;
                    case "Cabin": case "Shed": case "LookoutTower": case "Jetty": case "LogBench": case "Crate": case "Rowboat": case "Wreck": case "LongCrate": case "Barrel": case "Fence": case "Signpost": case "Trunk": case "Bark": case "Treehouse": case "Log": case "Stump": case "Driftwood": case "Chest": case "Cupboard": case "Drawers": case "Chair": case "TableSet": case "Books": case "BananaPlant": return Surface.Wood;
                    case "Observatory": case "Lighthouse": case "Shrine": case "Lab": case "Temple": case "Stone": case "Campfire": case "Ramp": case "PotPlant": return Surface.Stone;
                    case "LanternPost": case "Telescope_Dome": case "Telescope_Field": case "Gong": case "ZipPost": case "Globe": case "Candle": return Surface.Metal; case "Tent": case "Parasol": case "Bouncer": return Surface.Cloth;
                    default: if (t.name.StartsWith("Ruin") || t.name.StartsWith("Rock")) return Surface.Stone; if (t.name.StartsWith("Tree")) return Surface.Wood; break;
                }
            return Surface.Earth;
        }
    }
}
