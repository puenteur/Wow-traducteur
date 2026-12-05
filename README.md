# WoW Traducteur (+ addon ChatFR)

> **Projet de fan, non officiel.** WoW Traducteur et ChatFR ne sont ni créés, ni soutenus, ni approuvés par Blizzard Entertainment. World of Warcraft est une marque de Blizzard Entertainment. Outil fourni tel quel, sans garantie : **utilisation sous ta responsabilité** (voir « Limites »).

Traduction en direct du tchat de **World of Warcraft: Forever** vers le français (ou une autre langue), avec réponse dans la langue de ton interlocuteur.

### ⬇️ [Télécharger WoW Traducteur](https://github.com/puenteur/Wow-traducteur/releases/latest/download/WoW-Traducteur.zip) (dernière version, en un clic)

L'addon **ChatFR** s'installe depuis CurseForge (mises à jour automatiques).

## En bref

1. Python : si tu ne l'as pas, `Lancer le traducteur.bat` propose de l'installer tout seul (réponds **O**). Sinon, installe-le depuis python.org en cochant « Add python.exe to PATH ».
2. Copie l'addon `ChatFR` dans le dossier `AddOns` de WoW Forever. Au premier lancement, ChatFR te demande comment traduire : choisis **« Avec WoW Traducteur »**.
3. Mets le jeu en mode **Fenêtré** ou **Plein écran (fenêtré)**.
4. Lance WoW, puis double-clique sur `Lancer le traducteur.bat`. Au premier lancement, un raccourci **« WoW Traducteur »** (avec son icône) est créé sur le Bureau : ensuite, lance simplement ce raccourci.
5. Attends « Pont image : OK » dans la barre de statut : les messages arrivent traduits.

Le détail de chaque étape est plus bas.

> **English:** WoW Traducteur and ChatFR are also available in English. At first launch, the translator asks *Français* or *English*: in English, the whole app is in English and the chat is translated **into English** (from French, German, Russian…). ChatFR follows your game language. Install steps are the same as above: Python, the `ChatFR` addon in `AddOns`, windowed mode, then `Lancer le traducteur.bat`. Video tutorial (in French): https://youtu.be/TS2QQybs0JI

## Ce que ça fait

**Traduction du tchat**
- Traduit en direct les messages de toutes les langues (anglais, espagnol, allemand, russe…) vers le français, ou vers la langue de ton choix.
- Tous les canaux : dire, crier, groupe, raid, guilde, chuchotements (en jeu et Battle.net), Général, Commerce, Recherche de groupe…
- Lexique de joueur : abréviations (gg, ty, lfm, pst, wts, any1…), jargon gardé tel quel (tank, heal, DPS, gank), donjons et zones en français (SFK → Donjon d'Ombrecroc), prix en pièces jamais traduits.
- Messages longs reçus en entier, liens d'objets et de quêtes colorés comme dans le jeu (liens Questie simplifiés), marqueurs de raid affichés en symboles.
- **Fiche d'objet au survol** : passe la souris sur un objet ou une quête en lien pour voir son infobulle (stats, niveau, prix), lue directement dans le jeu, comme dans WoW.
- Les messages déjà en français ne passent pas par Google.

**Répondre**
- Écris en français dans la case du bas, clique sur « Traduire + copier » : la traduction est copiée, tu la colles dans WoW (Entrée, Ctrl+V, Entrée).
- Clique sur un message pour répondre dans la langue de ce joueur (ou active la langue de réponse automatique dans les Réglages).
- Clique sur un **pseudo** : ta réponse part dans le canal de son message (`/g` en guilde, `/p` en groupe, `/2` en Commerce…). **Clic droit** sur le pseudo : `/w Pseudo`, pour lui chuchoter.
- Bouton **Bug** : décris un problème (avec des captures si tu veux) et envoie-le depuis ta propre boîte mail à wowtrad.support@proton.me.
- Le traducteur n'envoie jamais rien au jeu lui-même : c'est toujours toi qui colles.

**Remplacer le tchat du jeu (options)**
- Avec les options de l'addon (page « Messages envoyés »), tu vois aussi les PNJ, les messages système, la réputation (en bleu), l'expérience, les compétences, le butin, les ventes au marchand (en vert) et tes dépenses (en rouge), ainsi que tes propres chuchotements envoyés.

**Fenêtre**
- 12 thèmes (Sombre, Alliance, Horde, Ombre, Druide, Arcane, Sables, Clair de lune, Aurora, Beacon, Vellum, Waymark), appliqués tout de suite, chacun avec son fond de tchat moderne dessiné par le programme (lueurs, reliefs, particules).
- **Mon image de fond** et **Mon logo** : mets ta propre image dans le tchat ou dans la barre du haut (voir « Mon image de fond et mon logo » plus bas).
- Cadenas pour verrouiller la position et la taille.
- Se cache quand WoW n'est pas la fenêtre active (touche Windows, Alt+Tab, WoW réduit) et revient avec lui.
- Se ferme toute seule quand WoW se ferme. Quand une nouvelle version sort, un bouton « Mettre à jour » la télécharge et l'installe en un clic (tes réglages sont gardés). L'addon ChatFR se met à jour avec CurseForge.
- Alertes sur ton pseudo ou des mots choisis, filtre de canaux, opacité, taille du texte.

**Addon ChatFR en jeu**
- Au premier lancement, une fenêtre de bienvenue te fait choisir :
  - **ChatFR seul** : traduction mot à mot directement dans le jeu, sans Internet et sans rien à installer (dictionnaire de plus de 9 000 mots et expressions). La fenêtre ChatFR peut **remplacer le tchat de WoW**, avec un onglet **Combat** pour le journal de combat.
  - **Avec WoW Traducteur** : ChatFR envoie le tchat au traducteur (bande de cases), qui traduit les phrases entières.
- Changer de mode plus tard : réglages de ChatFR (« Changer ») ou `/cfr mode`.
- **Traduire EN** : écris en français, ChatFR traduit en anglais (sans Internet) et met la phrase dans la case du tchat ; tu relis et tu appuies sur Entrée. Une case « Traduction » permet aussi de la copier.
- Réglages modernes : thème (les mêmes 12 que le traducteur), taille du texte, couleur de chaque canal…
- Bande de cases colorées en bas à gauche (ou dans un autre coin : `/cfr pont coin`), lue par le traducteur.
- Lien de téléchargement du traducteur toujours à portée de main : `/cfr trad`.

## Téléchargement

Va sur la page [Releases](https://github.com/puenteur/Wow-traducteur/releases/latest) et télécharge **les deux fichiers** :

- `ChatFR-<version>.zip` (ex. `ChatFR-1.7.zip`) : l'addon, à décompresser
- `WoW-Traducteur-<version>.zip` (ex. `WoW-Traducteur-1.7.zip`) : le traducteur, à décompresser (il contient le dossier `Traducteur`)

Évite le bouton vert « Code → Download ZIP » : il mélange tout dans un seul dossier et ne contient pas de dossier `Traducteur`. Si tu l'utilises quand même, garde `translator.py` et `Lancer le traducteur.bat` **ensemble dans le même dossier**.

## Les deux morceaux

Deux morceaux, **tous les deux obligatoires** :

| Morceau | Où | Rôle |
| --- | --- | --- |
| Addon **ChatFR** | dans le jeu | récupère chaque message du tchat et l'affiche dans une petite bande de cases colorées en bas à gauche de l'écran (ou dans un autre coin) |
| **WoW Traducteur** (`translator.py`) | sur Windows | lit cette bande par capture d'écran, traduit avec Google Traduction et affiche le résultat dans sa fenêtre |

Pourquoi une bande de couleurs ? Un addon WoW n'a pas accès à Internet, et le client n'écrit le fichier de log du tchat qu'à la fermeture du jeu. La bande est le seul moyen de faire sortir le texte du jeu en direct. **Sans l'addon, le traducteur ne reçoit rien.**

## Prérequis

- Windows 10 ou 11
- WoW Forever en mode d'affichage **Fenêtré** ou **Plein écran (fenêtré)** — le plein écran exclusif donne une capture noire
- Python 3.9 ou plus récent depuis [python.org](https://www.python.org/downloads/windows/), avec « Add python.exe to PATH » coché (tcl/tk est inclus par défaut)
- Une connexion Internet

## Installation

1. **Python** : installe-le depuis python.org en cochant **« Add python.exe to PATH »**.
   Pour vérifier : ouvre une invite de commandes (touche Windows, tape `cmd`, Entrée) et tape `python --version`. Un numéro de version doit s'afficher. Si Windows ouvre le Microsoft Store à la place, Python n'est pas installé : installe-le depuis python.org, pas depuis le Store.
2. **Addon** : copie le dossier `ChatFR` dans `World of Warcraft\_forever_\Interface\AddOns`.
   Le chemin exact de WoW dépend de ton installation : c'est le dossier d'installation du jeu, puis `_forever_\Interface\AddOns`. Le chemin final doit être `...\AddOns\ChatFR\ChatFR.toc` (pas de dossier `ChatFR` en double).
   Au lancement de WoW, vérifie dans **AddOns** que ChatFR est coché.
3. **Affichage** : dans WoW, *Options → Graphismes → Mode d'affichage* → **Fenêtré** ou **Plein écran (fenêtré)**.
4. **Traducteur** : copie le dossier `Traducteur` dans un endroit stable (par ex. `Documents\WoW Traducteur`, pas dans `Program Files`).
   Au premier lancement de `Lancer le traducteur.bat`, un raccourci **« WoW Traducteur »** avec son icône est créé tout seul sur le Bureau et dans le dossier `Traducteur` (si tu supprimes celui du Bureau, il n'est pas remis).

## Utilisation

1. Lance WoW et entre en jeu : une bande de cases colorées apparaît près du coin bas-gauche. C'est normal, ne la recouvre pas.
2. Double-clique sur le raccourci **WoW Traducteur** (ou sur **Lancer le traducteur.bat**). Une petite fenêtre vérifie s'il y a une nouvelle version, l'installe, puis ouvre le traducteur.
3. La barre de statut doit afficher **« Pont image : OK (N messages reçus) »**. Les messages arrivent traduits en 1 à 2 secondes, avec un badge de langue (`[EN]`, `[DE]`, `[RU]`…).
4. Pour répondre : tape en français dans la case du bas (**« Écris ici en français… »**), clique sur **« Traduire + copier »**, puis **Ctrl+V** dans le tchat de WoW. Pour répondre dans la langue d'un joueur, clique d'abord sur son message (ou choisis la langue dans la liste à côté du bouton).

Un petit lexique de joueur traduit directement les messages courts (« who » → qui, « ty » → merci, « gg » → bien joué, « lfg » → cherche groupe…) et développe les abréviations anglaises avant Google (« where r u » → « where are you »). Les abréviations de donjons, raids, zones et villes sont remplacées par leur nom français (« SFK » → Donjon d'Ombrecroc, « STV » → Vallée de Strangleronce, « UC » → Fossoyeuse…). Le jargon « tank », « heal », « healer » et « DPS » reste tel quel. Tu peux ajouter tes mots dans `LEX_FULL` et `LEX_EXPAND`, et les noms de monstres ou de lieux que Google traduit à tort (« Hogger » → « porc ») dans `LEX_NAMES`, et tes abréviations de lieux dans `LEX_PLACES`, dans `translator.py`. Les prix en pièces (« 100 po », « 2 pa 50 pc ») ne sont jamais traduits.

Les liens du tchat sont colorés comme dans le jeu : quêtes en jaune, objets selon leur qualité (gris, blanc, vert, bleu, violet, orange), sorts en bleu clair, enchantements en jaune-orangé. Dans la traduction, le nom du lien est traduit par Google : cherche le nom anglais d'origine (ligne du dessus) si tu veux retrouver l'objet ou la quête.

Les marqueurs de raid du tchat (`{rt1}`…`{rt8}`) sont remplacés par des symboles : ★ étoile, ● rond, ◆ losange, ▲ triangle, ☾ lune, ■ carré, ✖ croix, ☠ crâne.

Le traducteur se ferme tout seul quelques secondes après la fermeture de WoW. La fenêtre se déplace par sa barre du haut et se redimensionne par le coin en bas à droite.

### Windows affiche « Windows a protégé votre ordinateur » ?

C'est normal pour un fichier `.bat` téléchargé. Clique sur **Informations complémentaires**, puis **Exécuter quand même**. Le fichier ne fait que lancer `lanceur.py` puis `translator.py`, le code est lisible dans ce dépôt. Certains antivirus peuvent aussi se méfier d'un programme qui capture l'écran : le traducteur ne lit que la petite bande de cases colorées, tu peux l'ajouter aux exceptions si besoin.

### Mises à jour automatiques (lanceur)

Depuis la 2.0.8, `Lancer le traducteur.bat` ouvre d'abord `lanceur.py` : une petite fenêtre qui vérifie sur GitHub s'il y a une nouvelle version, la télécharge, la teste, l'installe (l'ancienne est gardée dans `translator.py.old`), puis ouvre le traducteur.
- Si une mise à jour ne démarre pas, le lanceur revient tout seul à une version qui marche (« Mise à jour cassée », puis « Réparé ✔ ») et ne la réinstalle plus tant qu'elle n'est pas corrigée.
- Sans Internet, il ouvre simplement ta version.
- Option « Lancer WoW Forever en même temps » (Réglages → Fenêtre) : le lanceur demande aussi à Battle.net d'ouvrir WoW Forever (il faut être connecté à Battle.net).
- Ce qu'il fait est noté dans `erreurs.txt` (lignes « lanceur : »), dans `%APPDATA%\WoW-Traducteur`.

### `Lancer le traducteur.bat`

Il démarre le lanceur (ou `translator.py` s'il n'y a pas de lanceur) sans fenêtre de console, avec `pyw` (le lanceur installé avec Python) ou, à défaut, `pythonw`. Si aucun des deux n'est trouvé, il affiche un message et attend une touche. Le `.bat` lui-même ne modifie rien et n'a pas besoin des droits administrateur (les mises à jour, c'est le lanceur). Il doit rester à côté de `translator.py` et `lanceur.py`.

Pour voir les erreurs en cas de problème, lance plutôt `python translator.py` depuis un terminal ouvert dans le dossier `Traducteur`.

### Réglages

Le bouton **Réglages** de la fenêtre permet de :

- **Filtrer les canaux** : dans « Canaux masqués », écris des mots du nom des canaux à cacher, séparés par des virgules (ex. `trade,commerce,recherche`). Aucun canal n'est masqué par défaut.
- **Être alerté** : renseigne « Ton pseudo » et des « Mots surveillés » (séparés par des virgules) ; la ligne est surlignée et un son est joué quand l'un d'eux apparaît.
- **Ne voir que les messages étrangers** : décoche « Afficher aussi les messages déjà en français ».
- Régler l'opacité et la taille du texte, garder la fenêtre au premier plan, couper le son, désactiver la fermeture automatique avec WoW.
- Choisir un thème pour la fenêtre : Sombre, Alliance, Horde, Ombre, Druide, Arcane, Sables, Clair de lune, Aurora, Beacon, Vellum (clair) ou Waymark (appliqué tout de suite). Les anciens thèmes (Parchemin, Givre, Forge, Marais, Aube dorée…) sont remplacés tout seuls par le plus proche.
- **Image de fond dans le tchat** (activé par défaut) : le tchat a un fond moderne propre à chaque thème. Décoche-la pour revenir à l'ancien affichage.
- **Bouton ✓ ABC** (correcteur d'orthographe, **en bêta**) : corrige ta phrase en français et la copie **sans la traduire**, pour écrire à un joueur français. Il passe par le correcteur en ligne LanguageTool (sans compte). Relis le résultat avant d'envoyer.
- **Cacher la bande de cases colorées (essai, décoché par défaut)** : pose un petit rectangle « ChatFR » par-dessus la bande. Le traducteur la lit toujours à travers. Il faut Windows 10 à jour ou Windows 11 : sinon, le rectangle est retiré tout seul.
- **Info-bulles au survol des boutons** (activé par défaut) : une petite explication apparaît quand la souris reste sur un bouton. Les messages du traducteur (« Copié ! », erreurs…) s'affichent dans une petite bulle au-dessus de la barre d'écriture.
- **Se cacher quand WoW n'est pas la fenêtre active** (activé par défaut) : la fenêtre disparaît quand tu passes sur une autre application et revient quand tu retournes dans WoW.

Dans la barre du haut, le **cadenas** verrouille la fenêtre : un clic et elle ne peut plus être déplacée ni redimensionnée, un autre clic la libère.

Pour relire les nouveautés de chaque version, ouvre l'aide **« ? »** puis **« Nouveautés des versions »**.

### Mon image de fond et mon logo

Le traducteur ne fournit **aucune image** : tu choisis les tiennes, elles restent sur ton PC (dans `%APPDATA%\WoW-Traducteur\fond`). Utilise des images que tu as le droit d'utiliser.

- **Mon image de fond** : Réglages → Fenêtre → coche « Image de fond dans le tchat », puis « Mon image de fond » → **Choisir…** (JPG, PNG, BMP ou GIF ; un WebP doit d'abord être enregistré en PNG ou JPG). Règle le **voile** (pour que le texte reste lisible) et le **cadrage** (remplir la fenêtre, image entière ou étirée), puis Enregistrer.
- **Mon logo** (barre du haut) : même onglet, « Mon logo » → **Choisir…** Un PNG à fond transparent rend le mieux ; un fond uni (blanc…) est retiré tout seul.
- **Retirer** remet le fond dessiné ou l'emblème du thème.

La marche à suivre est aussi dans l'aide **« ? »** du traducteur, en français et en anglais.

Pour **répondre à un joueur**, clique sur son pseudo dans la fenêtre : ta réponse part dans le canal de son message (« Guilde (FR) → » copie `/g ta réponse`, « Commerce (FR) → » copie `/2 ta réponse`…). Pour lui **chuchoter**, fais un **clic droit** sur son pseudo : « À Pseudo (FR) → » copie `/w Pseudo ta réponse`. La croix à côté revient à une réponse normale. Pour un ami Battle.net, la touche **R** de WoW reste plus fiable.

### Options de l'addon pour le traducteur

Dans les réglages de ChatFR en jeu (clic sur la pastille « FR » de la minicarte), en mode « Avec WoW Traducteur », la page **« Messages envoyés »** ajoute d'autres messages dans WoW Traducteur, affichés tels quels sans traduction (ils sont déjà en français) :

- **PNJ** : ce que disent, crient et font les PNJ et les boss.
- **Messages système** : absent, invitations, émotes…
- **Butin et argent** : butin ramassé, pièces gagnées, ventes au marchand (en vert) et dépenses (en rouge).
- **Expérience**, **Réputation** (en bleu) et **Compétences** (métiers et armes qui montent).

Tes chuchotements envoyés (« À Pseudo : … ») s'affichent toujours, sans option.

Avec toutes ces cases cochées, tu peux placer WoW Traducteur par-dessus le tchat du jeu. En combat ou en ville, beaucoup de messages arrivent en même temps et peuvent avoir un léger retard.

### Commandes utiles de l'addon

| Commande | Effet |
| --- | --- |
| `/cfr pont` | affiche / masque la bande (à laisser affichée pour le traducteur) |
| `/cfr mode` | rouvre le choix « ChatFR seul » / « Avec WoW Traducteur » |
| `/cfr trad` | donne le lien de téléchargement du traducteur |
| `/en ta phrase` | traduit ta phrase en anglais dans la case du tchat (`/en /g …`, `/en /w Pseudo …`, `/en /2 …` pour choisir le canal) |
| `/cfr hide` · `/cfr show` | cache / affiche la fenêtre ChatFR en jeu |
| `/cfr` | liste toutes les commandes |

## Dépannage

| Barre de statut | Solution |
| --- | --- |
| Pont image : fenêtre WoW introuvable | lance WoW et laisse sa fenêtre ouverte |
| Pont image : signal absent, capture 0 % non noire | passe le jeu en **Fenêtré** ou **Plein écran (fenêtré)** |
| Pont image : signal absent, capture non noire | vérifie que l'addon est activé, tape `/cfr pont` si la bande a disparu, retire ce qui la recouvre ; voir `debug_pont.bmp` à côté de `translator.py` |
| Erreur traduction : … | vérifie Internet ; après une rafale de messages, attends une minute |

Les liens apparaissent sans couleur ou avec de petits carrés bizarres : l'addon et le traducteur ne sont pas de la même version. Mets à jour les deux ensemble (addon `ChatFR` et dossier `Traducteur`).

Fenêtre perdue hors de l'écran : ferme-la, supprime `translator_config.json` dans `%APPDATA%\WoW-Traducteur` (tape `%APPDATA%\WoW-Traducteur` dans la barre de l'Explorateur), relance.

Tes réglages sont rangés dans `%APPDATA%\WoW-Traducteur` (depuis la 1.9.4), pas dans le dossier `Traducteur` : tu peux remplacer ce dossier sans les perdre.
Alt+Z (masquer l'interface) cache aussi la bande : le traducteur ne reçoit plus rien tant qu'elle est masquée.

## Limites

- Traductions de Google Traduction : correctes sur les phrases simples, approximatives sur l'argot et les abréviations.
- Un message reste 0,4 s dans la bande : lors d'une très grosse rafale, un message peut être perdu. Au-delà d'environ 280 octets, il est coupé.
- Le texte des messages à traduire et ce que tu écris dans la case du bas est envoyé à Google Traduction, ou à un service de traduction de secours quand Google ne répond pas. Avec le bouton ✓ ABC, ta phrase est envoyée au correcteur LanguageTool. Rien d'autre ne quitte ton ordinateur.
- L'addon n'utilise que des fonctions normales de WoW, et le traducteur ne fait que lire une partie de ton propre écran ; il ne touche ni au clavier ni à la souris et n'envoie rien dans le tchat. Ce n'est toutefois pas une méthode prévue par Blizzard, et Blizzard ne vérifie ni ne confirme les logiciels tiers (réponse du support, novembre 2026 : [voir ma demande et la réponse complète](ticket-blizzard.md)). Projet non officiel, fourni tel quel, sans garantie : utilisation sous ta responsabilité.

## Désinstallation

Supprime `_forever_\Interface\AddOns\ChatFR` et le dossier `Traducteur`.

## Soutenir le projet

WoW Traducteur et ChatFR sont et resteront gratuits, sans fonction réservée aux donateurs. Si ces outils te rendent service et que tu veux me soutenir : [ko-fi.com/puenteur](https://ko-fi.com/puenteur)
