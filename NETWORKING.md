# How online play works

| | |
|---|---|
| Netcode | Netcode for GameObjects 2.14.0, one player's computer hosts and is in charge |
| Transport | Unity Transport 2.7.4 |
| Matchmaking | Unity Multiplayer Services 2.6.0: sessions with quick join, plus Relay |
| Players | up to 10, tick rate 30 |

## Three ways to play

- **Find a game** (`Matchmaker.cs`): Unity's servers send the player to a public game with room, or open a new one. Relay carries the traffic, so no router setup and no addresses. There is no paid game server: the player who opened the game runs it.
- **Host a game** (`Matchmaker.cs`): opens a private game on the same servers and shows a six-character code. Friends type it under "A friend's game code", from anywhere. Private games never appear in a search, and Relay carries the traffic, so players do not see each other's address. The code stays the same until the host leaves.
- **Practice**: the same as hosting, but closed to others. It uses any free port, so it also starts while another copy of the game is open.

A player whose game crashed can join again with the same code. A copy with another version number is turned away with an explanation.

The page "Match setup" in the menu holds the rules for hosting and practice (`MatchRules.cs`). The host's choice is sent to everybody. Public games always use the standard rules.

## Rules of a public game (`MatchManager.cs`)

- Rounds start by themselves: 15 seconds after the second player arrives.
- A lone player warms up against a bot. When somebody joins, the warm-up stops and a real round is prepared.
- People who arrive while the others are hiding play that round. During a hunt the game is closed, so nobody is sent into it.
- Two lone hosts find each other: the newer game moves into the older one.
- When the host leaves, the others are sent to a new game automatically.
- Only copies with the same version number (Player Settings, Version) meet. Raise it when a change makes old and new copies incompatible.

## The online service

The project is linked to the Unity Cloud project "WildGuess", so "Find a game" works in every copy built since version 0.2.0. If the button ever says that online search is not switched on, the link was lost: Edit > Project Settings > Services, then build again.

One thing is still open there: whether the game is aimed at children under 13. It is set to "unspecified". Answer it in the Unity Cloud dashboard, in the project's settings, before the game goes to the public.

## Who decides what

The host's computer decides everything that matters: which furniture is open, who has the drum rifle, tracker readings, bananas on faces, telescope verdicts and the clock. A player's own computer only moves that player's body and asks for the rest.

Shots are the exception: the shooter's own computer decides what a bullet or the knife touched, on exactly the picture the shooter saw (`HitMesh.cs`, `Ballistics.cs`). The host then checks that such a shot was really fired and that the animal was in reach, and works out the damage (`HunterArsenal.HitRpc`, `Huntable.Strike`).

- `IslandState.cs`: opened furniture, how far a nailed crate is pried, picked banana plants, the radio, the gong.
- `Item.cs`: things to grab, placed anew every round by `MatchManager.Things()`. The drum rifle is one of them: on the ground, carried by a monkey, flying, or in the sea until the tide brings it back.
- `HunterAvatar.cs`: the host works out every tracker reading and sends the rough direction only to that hunter.
- `FlyingBanana.cs`: every computer draws the flight, only the host judges the hit.
- `WeaponRig.cs`: a reload is announced once and every computer plays it by itself.

## Testing

- `-friends` hosts a private game, `-code <code>` joins one.
- `-host` and `-join <address>` connect directly on UDP port 7777. They are for tests only; the menu never shows or asks for an address.
- `-public -host` (in this order) runs a hosted game by the public rules, without the servers. Join it with `-join 127.0.0.1`.
- Test new rules as a guest too, not only on the host.
- `-find -profile a` and `-find -profile b` let two copies on one computer count as different players.
