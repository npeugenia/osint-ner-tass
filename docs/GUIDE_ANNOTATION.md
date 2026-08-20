# Guide d'annotation — WEAPON / MIL_UNIT / MIL_ORG

Version 1.0 — figée avant le début de l'annotation.

## Principe directeur

On annote ce qui a une valeur de renseignement identifiable : un système d'armes
nommé, une formation combattante identifiée, une organisation militaire nommée.
Jamais un nom commun générique non désigné.

## WEAPON — systèmes et matériels

Désignation **nommée** d'un système, d'une plateforme ou d'une munition.

| Texte | Span annoté |
|---|---|
| "Kalibr cruise missiles" | `Kalibr` |
| "S-400 air defense systems" | `S-400` |
| "Su-34 fighter-bombers" | `Su-34` |
| "Storm Shadow missiles" | `Storm Shadow` |
| "T-90M tanks" | `T-90M` |

On n'annote pas : `tank`, `missile`, `drone`, `152mm shells` employés seuls ;
le nom de type qui suit ; l'adjectif de nationalité qui précède.

Les navires et aéronefs désignés sont des WEAPON (`Varyag`, `Admiral Tributs`).
Les lanceurs spatiaux et satellites ne le sont pas.

## MIL_UNIT — unités combattantes

Formation de combat identifiée : brigade, bataillon, régiment, division,
corps d'armée, groupement opérationnel.

| Texte | Span annoté |
|---|---|
| "the 72nd Mechanized Brigade" | `72nd Mechanized Brigade` |
| "the 2nd Army Corps" | `2nd Army Corps` |
| "Battlegroup Center reported" | `Battlegroup Center` |
| "the Azov regiment" | `Azov` |

Le numéro ordinal est inclus, `the` est exclu, le nom de type est **inclus**.
On n'annote pas : `troops`, `forces`, `servicemen`, `units` employés seuls.

## MIL_ORG — organisations de haut niveau

| Sous-catégorie | Exemples |
|---|---|
| Ministères, états-majors | Defense Ministry, General Staff, Pentagon |
| Forces et armées de service | Russian Armed Forces, Aerospace Forces, Navy |
| Flottes, districts militaires | Black Sea Fleet, Southern Military District |
| Services de renseignement | FSB, SBU, Main Intelligence Directorate |
| Gardes et forces intérieures | National Guard, Rosgvardia |
| Alliances | NATO, CSTO |
| SMP | Wagner |
| Industrie de défense (extension) | Rostec, Rosoboronexport, Almaz-Antey |

On n'annote pas : les États (`Russia`, `Ukraine`, `the Kremlin`), les
organisations civiles (`UN`, `IAEA`).

> Extension assumée : le cours définit MIL_ORG comme « organisations de haut
> niveau ». Nous y incluons l'industrie de défense, très présente dans le corpus
> TASS et porteuse de valeur de renseignement sur les capacités de production.

## Cas limites — tranchés une fois pour toutes

| Cas | Décision |
|---|---|
| National Guard / Rosgvardia | MIL_ORG |
| Wagner | MIL_ORG |
| Azov | MIL_UNIT |
| Battlegroup Center | MIL_UNIT |
| Black Sea Fleet | MIL_ORG |
| 103rd Territorial Defense Brigade | MIL_UNIT |
| Kalibr vs Kalibr missiles | `Kalibr` |
| 72nd Mechanized Brigade | span complet |
| Entité répétée dans l'article | annotée à chaque occurrence |