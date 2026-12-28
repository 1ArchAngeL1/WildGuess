using System;
using UnityEngine;

namespace WildGuess
{
    /// <summary>How one hand holds something, in the held object's own space. Made by ArtSource/weapons.py, which closes the fingers on the real model.</summary>
    [Serializable] public class HandPose { public Vector3 pos; public Quaternion rot = Quaternion.identity; [Tooltip("Thumb to little finger, three joints each")] public Quaternion[] fingers; [Tooltip("From the wrist towards the elbow, so the forearm comes in at a natural angle")] public Vector3 elbow; }

    [Serializable]
    public class WeaponDef
    {
        public const int Revolver = 0, Shotgun = 1, Pistol = 2, Sniper = 3, Drum = 4, Knife = 5;
        public string title; public GameObject model; public Sprite icon; public int clip = 5, reserve = 5; [Tooltip("Rounds in one ammunition box")] public int box = 3; public float cooldown = 1, reload = 2, spread, range = 150, aimFov = 40, recoil = 4; public int pellets = 1; [Tooltip("A blade: no rounds, only reach")] public bool melee; [Tooltip("Metres per second at the muzzle")] public float speed = 380; [Tooltip("Share of its speed a round loses per metre of air")] public float drag = .0016f; [Tooltip("Metres at which the sights are exact; closer rounds land a little high, further ones low")] public float zero = 25; [Tooltip("A healthy animal has 100. Head counts 1.7 times, an arm or leg half, a tail next to nothing")] public float damage = 105; [Tooltip("What is left of that at the end of its range"), Range(0, 1)] public float farShare = .6f; [Tooltip("How hard it knocks a body over, in metres per second")] public float knock = 2.4f;
        public Vector3 muzzle, hold = new(.14f, -.19f, .30f), ads = new(0, -.10f, .24f); [Tooltip("How the gun is turned while it is held at the hip")] public Vector3 holdTilt; [Tooltip("Where the flashlight clips on, and how large it is there")] public Vector3 torchMount; public float torchSize = .82f; public bool twoHanded; [Tooltip("Keeps firing while the trigger is held")] public bool automatic; [Tooltip("Whole magazines instead of single rounds")] public bool magazineFed; [Tooltip("Looks through a scope when aiming: narrowest and widest view in degrees")] public Vector2 scope; [Tooltip("Which way a magazine leaves the gun")] public Vector3 magazineDown = Vector3.down; [Tooltip("Where empty cases fly out")] public Vector3 port; [Tooltip("One round, shown in the chambers and in the hand while loading")] public GameObject round; public HandPose right, left; public AudioClip fire;
    }

    /// <summary>Everything a designer tunes, in one asset (Resources/GameConfig).</summary>
    [CreateAssetMenu(menuName = "WildGuess/Game Config")]
    public class GameConfig : ScriptableObject
    {
        [Header("Match")] [Tooltip("Two hunters from this many players, bots included, so nobody has to find more than four alone")] public int playersForSecondHunter = 6; public int playersForThirdHunter = 9, maxPlayers = 10; public float resultSeconds = 14;
        [Tooltip("A hunt lasts this long, plus so much for every hidden player")] public float huntSeconds = 210, huntPerMonkey = 35; [Tooltip("Two hunters get this share of that time"), Range(.5f, 1.5f)] public float pairTime = 1.04f; [Tooltip("Three or more hunters get this share"), Range(.5f, 1.5f)] public float trioTime = .80f; [Tooltip("A lone hunter has the whole island to search: this much more time, and calls this much more often")] public float soloTime = 1.20f, soloCalls = 1.6f; [Tooltip("Hunters win once they have caught this share of the hidden players"), Range(.3f, 1)] public float catchShare = .5f; [Tooltip("Seconds a hunter loses for shooting a wild animal")] public float wildPenalty = 5;
        [Tooltip("Once this share of the hunt is left, hidden players call out in turn, so nobody wins by sitting still"), Range(0, 1)] public float callFrom = .6f; [Tooltip("Seconds between calls")] public float callEvery = 15;
        [Header("Public games")] public float publicWait = 15; public float warmupWait = 6;
        [Header("Wildlife")] public int npcMonkeys = 18; [Tooltip("More wild monkeys for every hidden player")] public float npcPerMonkey = .6f; public int deer = 7, boars = 5, rabbits = 8;
        [Header("Loot")] public int ammoBoxes = 3; [Tooltip("More boxes for every hidden player")] public float boxesPerMonkey = .5f; [Tooltip("Which guns lie around, in order: 0 revolver, 1 shotgun. One per hunter, and one more. The sniper rifle always waits on high ground")] public int[] weaponSpawns = { 1, 0, 1, 0 }; [Tooltip("What every hunter starts with: 2 is the service pistol")] public int startWeapon = 2, startReserve = 8;
        [Header("Bananas")] public int bananasCarried = 3; public float throwSpeed = 16, throwWait = .8f, regrow = 40, splatSeconds = 4.2f, slipSeconds = 1.25f; [Tooltip("Seconds a monkey needs before it can go again")] public float dungWait = 13, dungSeconds = 3.4f, stinkSeconds = 16;
        [Header("Hunter tools")] public float whistleWait = 24, whistleRadius = 24, whistleHold = 3.2f, treatRadius = 22, treatSeconds = 9, coffeeSeconds = 20, coffeeBoost = 1.25f, studySeconds = 4, studyMark = 10, wildMark = 40;
        [Header("Trackers")] [Tooltip("Seconds of use before the battery is flat")] public float trackerBattery = 60; [Tooltip("Seconds between two readings")] public float trackerEvery = 1; [Tooltip("How far off the dot can be, in degrees either way. It drifts slowly, it never jumps")] public float monkeyError = 12, rifleError = 6;
        [Header("The drum rifle")] [Tooltip("Seconds of prying at the crate it is nailed into")] public float prySeconds = 2.6f; public float rifleThrow = 12.5f, rifleSlow = .86f, washAshore = 18;
        [Header("Swimming")] [Tooltip("Seconds before a swimmer is exhausted and the current takes them back")] public float swimSeconds = 17; public float hunterSwim = 2.3f, monkeySwim = 2.7f;
        public WeaponDef[] weapons; [Header("Hands and flashlight")] public HandPose relaxedRight; public HandPose relaxedLeft, torchHand, trackerHand; public GameObject flashlight, monkeyTracker, rifleTracker; public Material beam;
        [Header("Prefabs")] public GameObject matchManager, monkey, hunter, deerPrefab, boarPrefab, rabbitPrefab, weaponPickup, ammoPickup, item, peel, ball; [Header("Small things")] public GameObject banana, dung, smear, bananaHand, thermos, peanuts, rounds, zipHandle;
        [Header("Effects")] public Material fxSoft, fxLeaf, fxTracer, fxSpark, fxDrop; public Shader ripples;
        [Header("Sounds")] public AudioClip dry, pickup, hit, wrong, rustle, leap, land, chirp1, chirp2, chirp3, step, win, lose, tick, owl, howl, twig, heart, click, splash,
            jump, thud, gear, breath, pant, stepwood, stepsand, stepstone, draw, aim, slip, whistle, slurp, cock, cylopen, cylclose, spin, insert, casings, breakopen, breakclose, hulls, shellin, laugh, laugh2, chest, munch, throwit, whoosh, splat, snore, boing, gong, drawer, chestopen, clink, bump, zip, radio, squawk,
            magout, magin, rack, boltopen, boltclose, casing, beep, blip, nosignal, trackeron, alarm, zap, glass, pry, crateopen, clatter, stroke, wade, bigsplash, plip, vault, hold, scream1, scream2, scream3, yelp1, yelp2, hahaha1, hahaha2, hahaha3, poop, squelch, flies, ape1, ape2, ape3, thwack, ricochet, whiz, hitwood, hitstone, hitdirt, hitmetal, knifeswing, knifecut, knifedraw, yowl1, yowl2, grunt;

        /// <summary>Catching the very last player of a big group is far harder than catching a lone one, so hunters win with most of them.</summary>
        public int CatchGoal(int monkeys) => Mathf.Max(1, Mathf.FloorToInt(monkeys * catchShare + .001f));
        public float HuntSeconds(int monkeys, int hunters, in MatchRules r) => (huntSeconds + huntPerMonkey * monkeys) * (hunters > 2 ? trioTime : hunters > 1 ? pairTime : soloTime) * r.HuntFactor;
        public float CallEvery(int hunters) => hunters > 1 ? callEvery : callEvery / soloCalls;
        public int WildMonkeys(int monkeys, in MatchRules r) => Mathf.RoundToInt((npcMonkeys + npcPerMonkey * monkeys) * r.WildFactor);
        public int AmmoBoxes(int monkeys, in MatchRules r) => Mathf.RoundToInt((ammoBoxes + boxesPerMonkey * monkeys) * r.AmmoFactor);

        static GameConfig loaded; public static GameConfig Get => loaded ? loaded : loaded = Resources.Load<GameConfig>("GameConfig");
    }
}
