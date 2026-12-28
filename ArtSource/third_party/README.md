# Third-party art

## Hands and people

`hand_stylized.npz` and `person_stylized.npz` are cut-down copies of the stylised hand, bodies and heads from Blender Studio's
**Human Base Meshes bundle v1.4.1** (https://download.blender.org/demo/asset-bundles/human-base-meshes/), released under **CC0**
(public domain): free for commercial use, no credit required.

`hands.py` rigs the hand, mirrors it and adds nails, gloves and cuffs. `hunter.py` shapes the people and makes everything they wear:
the cloth is simulated on the body, and all colours and bumps are painted by `wg_tex.py`. Hair, clothes, hats, gloves and gear are our own.

## Guns

`polyhaven/service_pistol.npz` and `polyhaven/bolt_action_rifle.npz` are cut-down copies of two models from **Poly Haven**
(https://polyhaven.com/a/service_pistol and https://polyhaven.com/a/bolt_action_rifle_7_62), released under **CC0**: free for
commercial use, no credit required. `weapons.py` splits them into moving parts (slide, magazine, bolt) and adds the scope.
Their pictures are in `Assets/_WildGuess/Art/Textures/Guns`. The revolver, the shotgun, the drum rifle and both trackers are our own.

## Gunshots

The shots are mixed from recordings of the **Free Firearm Sound Library**
(https://opengameart.org/content/the-free-firearm-sound-library), recorded by Ben Jaszczak, Brian Nelson, Kevin Heras and
Matthew Nanney, released under **CC0**. All other sounds are made by the scripts in this folder's parent.

## Voices

`voices/voices.npz` holds short pieces of two recordings, both released under **CC0** (public domain):
"Male Grunt/Yelling sounds" by HaelDB (https://opengameart.org/content/male-gruntyelling-sounds) and
"Monkey Sounds" by AntumDeluge (https://opengameart.org/content/monkey-sounds).
`sounds_voices.py` turns them into the hunter's screams, the monkeys' laughs and their calls. The squelch, the flies and the rest are our own.
