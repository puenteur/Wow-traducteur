# -*- coding: utf-8 -*-
"""
Traducteur de tchat WoW  (v2)

- Lit WoWChatLog.txt (cree par /chatlog) et traduit chaque message vers le francais
  (langue d'origine detectee automatiquement : [DE], [EN], [PL]...).
- Couleurs par canal, canaux masquables (aucun masque par defaut).
- Alertes (son + surlignage) quand ton pseudo ou un mot surveille apparait.
- Zone du bas : tu ecris en francais, ca traduit dans la langue voulue et ca COPIE
  le resultat : il ne reste qu'a faire Ctrl+V dans WoW.
Aucune installation supplementaire : Python seul suffit.
"""
import base64
import binascii
import colorsys
import difflib
import ctypes
import json
import io
import shutil
import zipfile
import math
import os
import queue
import random
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
import struct
import webbrowser
from ctypes import wintypes
import tkinter as tk
from tkinter import ttk
from tkinter import font as tkfont

try:
    import winsound
except ImportError:  # pas sous Windows
    winsound = None

VERSION = "2.0.7"
# Verification de mise a jour : le fichier version.txt du depot contient le numero de la derniere version.
VERSION_URL = "https://raw.githubusercontent.com/puenteur/Wow-traducteur/main/version.txt"
KOFI_URL = "https://ko-fi.com/puenteur"
# Fiche d'un objet / d'une quete cliques dans la fenetre (recherche par nom, en francais).
# Section "Forever" de Wowhead (avant : Classic, ou les objets propres a Forever n'existent pas). Avec ChatFR 2.1.0,
# la fiche donne le numero de l'objet : on ouvre sa page directement ; sinon, recherche par nom.
WOWHEAD_BASE = "https://www.wowhead.com/forever/fr/"
WOWHEAD_SEARCH = WOWHEAD_BASE + "search?q="
RELEASE_URL = "https://github.com/puenteur/Wow-traducteur/releases/latest"
# Bouton "Bug" : le rapport part de la boite mail du joueur vers cette adresse (aucun mot de passe dans le code).
BUG_MAIL = "wowtrad.support@proton.me"

HERE = os.path.dirname(os.path.abspath(__file__))

# Liens de metier ("[Alchimie]" = liste de recettes d'un joueur) : le jeu n'en donne pas de fiche.
PROFESSIONS = set("""alchimie forge couture enchantement ingénierie ingenierie cuisine secourisme pêche peche
minage herboristerie dépeçage depecage joaillerie calligraphie alchemy blacksmithing tailoring
enchanting engineering cooking fishing mining herbalism skinning jewelcrafting inscription""".split()) | {
    "travail du cuir", "premiers soins", "leatherworking", "first aid"}

# Nouveautes affichees une fois dans la fenetre apres une mise a jour (pas au premier lancement).
NEWS = {
    "fr": ["WoW Traducteur %s" % VERSION,
           "- Nouveau en %s : cliquer sur un message ne change plus la langue de réponse (sauf si « Langue de réponse automatique » est cochée) ; les messages français sans accents (« plutot », « deja »…) et les pseudos ne sont plus traduits ; « DM » = message privé (plus les Mortemines) ; « at 35 » = au niveau 35 ; annonces de l’addon Polestar laissées telles quelles ; meilleures traductions : crochetage, « spots left », « free ur mats », portail de mage, enchanteur, messages serbes / croates / bosniens. Mets aussi ChatFR à jour." % VERSION,
           "- 2.0.6 : nouvelle barre du haut ; 12 thèmes revus (Sombre, Alliance, Horde, Ombre, Druide, Arcane, Sables, Clair de lune, Aurora, Beacon, Vellum, Waymark), les thèmes retirés (Parchemin, Givre, Forge, Marais, Aube dorée…) sont remplacés tout seuls par le plus proche ; tchat avec un fond moderne propre à chaque thème (option « Image de fond dans le tchat ») ; « Mon image de fond » et « Mon logo » : mets ta propre image dans le tchat ou dans la barre du haut (marche à suivre dans l’aide ?) ; un simple clic sur un message ne prend plus le clavier ; meilleures traductions : prix (« for 30s »), Croisé, sac de couchage, IF / @IF = Forgefer, portail de mage, « ill » = I’ll, « damn », « lf1 », crochetage, collier, fautes de frappe (Wepon, summs, Dranasus…). ChatFR 2.0.6 : fenêtre de bienvenue pour choisir « ChatFR seul » ou « Avec WoW Traducteur », nouveaux réglages, traduction FR → EN dans le jeu. Mets aussi ChatFR à jour.",
           "- 2.0.5 : avertissement au premier lancement qui explique comment marche l\u2019outil, avec un bouton pour lire ma demande au support de Blizzard et leur r\u00e9ponse ; ChatFR : cases s\u00e9par\u00e9es pour l\u2019exp\u00e9rience, la r\u00e9putation et les comp\u00e9tences ; fen\u00eatre des R\u00e9glages toujours au milieu de l\u2019\u00e9cran ; ic\u00f4nes de pi\u00e8ces aussi dans les offres de service (\u00ab 3g or free \u00bb) ; un mot seul mal tap\u00e9 n\u2019est plus traduit au hasard ; meilleures traductions : Arme flamboyante, \u00ab LFW portals \u00bb, invocation, Clairi\u00e8res de Tirisfal, Morbent Fel, \u00ab go+1 \u00bb, CD (temps de recharge), barre d\u2019arcanite, \u00ab LFW \u00bb seul. Mets aussi ChatFR \u00e0 jour.",
           "- 2.0.4 : option \u00ab Ne pas traduire \u00bb dans les R\u00e9glages pour laisser certaines langues sans traduction ; chuchotements bien visibles (mot \u00ab Chuchotement \u00bb et bande de fond) ; la fen\u00eatre revient bien apr\u00e8s un passage sur le bureau de Windows ; le cache-bande reste en place quand une info-bulle du jeu passe sur la bande ; la fiche d\u2019un objet ne cache plus la bande de cases ; messages en MAJUSCULES mieux traduits ; noms d\u2019objets entre crochets gard\u00e9s tels quels ; meilleures traductions : \u00ab Crazy \u00bb = c\u2019est dingue, \u00ab sum \u00bb = invocation, parchemin, farmer, h\u00f4tel des ventes, \u00ab /w offer \u00bb, travailleur du cuir, couturier, \u00ab no only \u00bb, portail pour Darnassus, Arme flamboyante, crochetage, Forgefer, kills, retail, \u00ab w8 \u00bb, \u00ab bsoir \u00bb.",
           "- 2.0.3 : bande de cases d\u00e9pla\u00e7able dans un des 4 coins de l\u2019\u00e9cran (/cfr pont coin ou r\u00e9glages de ChatFR) ; r\u00e9glages de ChatFR ouverts une fois au premier lancement, sans les options de l\u2019ancienne fen\u00eatre mot \u00e0 mot ; plus de place pour \u00e9crire quand tu r\u00e9ponds en priv\u00e9 ; su\u00e9dois, danois et norv\u00e9gien courts bien reconnus, et plus de fausse traduction pour le charabia ; prix coll\u00e9 \u00e0 un objet (\u00ab WTS [Objet]3g \u00bb) bien compris ; meilleures traductions : \u00ab /w me \u00bb = chuchote-moi, \u00ab ty bbye \u00bb, \u00ab cyaa \u00bb, \u00ab rerun \u00bb, \u00ab summ \u00bb = invocation, \u00ab rez \u00bb, \u00ab need repair \u00bb, \u00ab last spot \u00bb, \u00ab questing \u00bb, \u00ab LF tail \u00bb = couturier, Rouleau de lin, enchanteur, \u00ab twink \u00bb, \u00ab 29 male \u00bb, pr\u00eatre Sacr\u00e9, \u00ab rog \u00bb = voleur, \u00ab watep \u00bb = eau, \u00ab hon hon hon \u00bb, argot russe (\u00ab \u043f\u0430\u0442\u0438 \u00bb, \u00ab \u0445\u0435\u043b\u043f\u0430\u043d\u0438\u0442\u0435 \u00bb) et n\u00e9erlandais (\u00ab toedels \u00bb). Mets aussi ChatFR \u00e0 jour.",
           "- 2.0.2 : total de l\u2019argent du courrier qui s\u2019affiche maintenant \u00e0 chaque fois ; messages avec plusieurs liens ([Qu\u00eate][Objet]...) de nouveau traduits ; fen\u00eatre des nouveaut\u00e9s plus lisible (un titre par version, une puce par nouveaut\u00e9) ; fiche du joueur aussi pour les membres de guilde cit\u00e9s dans un message du jeu ; meilleures traductions : \u00ab pg \u00bb = pas grave, \u00ab LFW \u00bb = propose ses services, \u00ab wtbuy \u00bb, \u00ab port \u00bb = portail, \u00ab fiery \u00bb = Arme flamboyante, vitesse des bottes, \u00ab /w me \u00bb = chuchote-moi, \u00ab 1g a go \u00bb, \u00ab vend \u00bb = vendre au marchand, \u00ab doomer \u00bb. Mets aussi ChatFR \u00e0 jour.",
           "- 2.0.1 : bouton \u00ab Bug \u00bb pour signaler un probl\u00e8me par mail ; clic sur un pseudo = r\u00e9ponse dans le canal de son message (guilde /g, groupe /p, Commerce /2..., clic droit = chuchotement), en fran\u00e7ais si son message l'\u00e9tait ; \u00ab [FR] (Guilde) \u00bb \u00e0 la couleur du canal ; traductions en gras ; un seul traducteur ouvert \u00e0 la fois ; liens Wowhead vers la page exacte de l'objet (section Forever) ; derniers coups re\u00e7us au survol de \u00ab Vous avez succomb\u00e9 \u00bb (si le jeu le permet) ; total de l'argent r\u00e9cup\u00e9r\u00e9 au courrier ; le traducteur et la bande s'effacent quand la carte en grand ou une grande fen\u00eatre du jeu passe sur le tchat ; fiche du joueur au survol de son pseudo (option, d\u00e9sactiv\u00e9e par d\u00e9faut) ; meilleures traductions (fran\u00e7ais pris pour de l'anglais, \u00ab oom \u00bb, \u00ab chill \u00bb, \u00ab mage \u00bb, \u00ab bro \u00bb, \u00ab w/me \u00bb, \u00ab Stockade run \u00bb, eau de mage, armes de lanceur de sorts, guilde pour monter de niveau, IF / Darna, fautes de frappe...). Mets aussi ChatFR \u00e0 jour.",
           "- 2.0.0 : ic\u00f4nes de pi\u00e8ces dans les traductions (\u00ab 4 or 25 argent \u00bb) ; fen\u00eatre repli\u00e9e plus propre (bouton \u25a1 lisible, croix enti\u00e8re, sans la poign\u00e9e) ; meilleures traductions : noms des m\u00e9tiers du jeu (travailleur du cuir, d\u00e9peceur), \u00ab lfg + qu\u00eate \u00bb = je cherche un groupe pour..., \u00ab one last for \u00bb = il faut un joueur de plus pour..., \u00ab up \u00bb, \u00ab rouge \u00bb = voleur, \u00ab tips \u00bb = pourboire, coffrets verrouill\u00e9s, \u00ab macrod \u00bb, \u00ab in IF \u00bb = Forgefer.",
           "- 1.9.9 : correctif, la barre d'\u00e9criture ne se d\u00e9forme plus quand la souris passe dessus ; boutons qui s'\u00e9claircissent au survol ; plus de ligne d'info sous la barre : explications en info-bulles (d\u00e9sactivables dans les R\u00e9glages) et messages dans une petite bulle ; le tchat descend jusqu'\u00e0 la barre, sans ligne vide ; bouton \u00ab Nouveaut\u00e9s des versions \u00bb dans l'aide \u00ab ? \u00bb ; rectangle cache-bande carr\u00e9 ; meilleures traductions (\u00ab ops \u00bb = oups, \u00ab tips optional \u00bb = pourboire facultatif).",
           "- 1.9.8 : bouton \u2713 ABC pour corriger ton orthographe avant d'envoyer (en b\u00eata) ; barre d'\u00e9criture sur une ligne, fen\u00eatre et boutons aux coins arrondis, R\u00e9glages relook\u00e9s ; 7 th\u00e8mes retravaill\u00e9s et nouveaux embl\u00e8mes Alliance et Horde, le th\u00e8me change d\u00e8s qu'on le choisit ; option pour cacher la bande de cases color\u00e9es (R\u00e9glages, essai) ; quand Google bloque, Bing prend le relais et Google se repose plus longtemps ; moins de demandes \u00e0 Google ; \u00ab slt \u00bb, \u00ab lu \u00bb, \u00ab tlm \u00bb... bien traduits dans tes r\u00e9ponses ; la touche Entr\u00e9e ne traduit plus par accident ; meilleures traductions (La Prison, LFW, Arme flamboyante, Crois\u00e9, +2 Endurance, in IF = Forgefer).",
           "- 1.9.7 : si Google tombe en panne, les traducteurs de secours prennent maintenant toujours le relais ; prix des fiches d'objets avec les pi\u00e8ces, comme dans le jeu ; pings \u00ab Menace \u00bb et \u00ab Par ici \u00bb avec leur losange ; un fichier services.txt (dossier des r\u00e9glages) note quel service a traduit les messages et les pannes, sans jamais le texte des messages.",
           "- 1.9.6 : correction importante, le traducteur ne s'arr\u00eate plus d'afficher les messages apr\u00e8s une annonce de qu\u00eate de Questie ; s'il plante sur un message, il continue avec les suivants et note l'erreur dans erreurs.txt ; noms des joueurs \u00e0 la couleur de leur classe, comme dans le jeu (ton pseudo en gras) ; \u00e9motes en orange, exp\u00e9rience en bleu, changements de r\u00f4le en groupe ; la fen\u00eatre se cache quand la carte est ouverte en grand ; avertissement si ChatFR et le traducteur n'ont pas la m\u00eame version ; liens de qu\u00eate Questie nettoy\u00e9s ; \u00ab salty \u00bb traduit par \u00ab vex\u00e9 \u00bb.",
           "- 1.9.5 : le traducteur se met \u00e0 jour tout seul au lancement (avec un compte \u00e0 rebours) ; s'il manque Python, \u00ab Lancer le traducteur.bat \u00bb propose de l'installer ; symboles des pings Menace et Par ici ; marques de raid reconnues dans toutes les langues du jeu ; annonces de Questie non traduites ; la fen\u00eatre ne redescend plus quand tu lis plus haut ; case \u00ab \u00c9crire \u00bb corrig\u00e9e dans une petite fen\u00eatre ; meilleures traductions (La Prison, \u00c9olide, Comt\u00e9-du-Nord, chevalet de tannage, BS / LW + niveau, q = qu\u00eate, yo, dr, dobro do\u0161li). Mets aussi ChatFR \u00e0 jour.",
           "- 1.9.4 : mise \u00e0 jour en un clic (bouton \u00ab Mettre \u00e0 jour \u00bb) ; tes r\u00e9glages sont maintenant rang\u00e9s \u00e0 part (%APPDATA%\\WoW-Traducteur) et ne se perdent plus ; la fen\u00eatre se place sur le tchat de WoW (premier lancement, ou bouton dans les R\u00e9glages) et se cache quand un menu du jeu s'ouvre ; \u00ab \u2014 \u00bb replie la fen\u00eatre sur sa barre ; messages de l'h\u00f4tel des ventes ; meilleures traductions (WTB/WTS, prix, COD, unstuck).",
           "- La grande nouveaut\u00e9 : tout le traducteur existe en anglais. Au premier lancement, on choisit Fran\u00e7ais ou English ; en anglais, le tchat est traduit vers l'anglais. Pratique pour tes amis anglophones ! (changeable dans les R\u00e9glages)",
           "- 1.9.3 : le nom du canal devant les messages (Groupe, Guilde, Raid, Officier) ; tes messages reconnus tout seuls ; r\u00e9ponse \u00e0 un joueur fran\u00e7ais copi\u00e9e telle quelle ; phrase \u00e9crite dans une autre langue que le fran\u00e7ais bien traduite ; marques de raid ; liens de qu\u00eate Questie en texte simple (mets aussi ChatFR \u00e0 jour) ; fonctionne aussi avec une r\u00e9solution personnalis\u00e9e ou une \u00e9chelle de rendu r\u00e9duite ; le lanceur trouve mieux Python ; abr\u00e9viations mieux traduites (ty, lfr, slt, tlm...) ; ic\u00f4nes des pings (\u26a0 \u2691 \u2b07 \u2694).",
           "- 1.9.1 : cliquer sur la fen\u00eatre ne prend plus le clavier \u00e0 WoW (tu continues \u00e0 bouger et \u00e0 parler aux PNJ). Seule la zone \u00ab \u00c9crire \u00bb le prend, quand tu cliques dedans. Tes messages de groupe en bleu, comme dans le jeu. Liens de qu\u00eate Questie des autres joueurs : bonne couleur et nom dans ta langue.",
           "- Pi\u00e8ces d'or, d'argent et de cuivre en ic\u00f4nes bien visibles, m\u00eame quand le jeu \u00e9crit \u00ab 25 Cuivre \u00bb.",
           "- Langue de r\u00e9ponse : une liste qui s'ouvre vers le haut (EN, DE, ES, puis Autre langue\u2026).",
           "- Fen\u00eatre des nouveaut\u00e9s apr\u00e8s chaque mise \u00e0 jour (celle-ci !).",
           "- Meilleures traductions : lfg/lfm, wts/wtb, Deadmines, jargon russe (\u041b\u0424\u0413), mots coll\u00e9s aux liens, petits messages en espagnol ou en letton, moins d'appels inutiles \u00e0 Google."],
    "en": ["WoW Traducteur %s" % VERSION,
           "- New in %s: clicking a message no longer changes the reply language (unless \"Automatic reply language\" is checked); French messages without accents (\"plutot\", \"deja\"…) and player names are no longer translated; \"DM\" = private message (no more Deadmines); \"at 35\" = at level 35; Polestar addon announcements left as they are; better translations: lockpicking, \"spots left\", \"free ur mats\", mage portal, enchanter, Serbian / Croatian / Bosnian messages. Update ChatFR too." % VERSION,
           "- 2.0.6: new top bar; 12 reworked themes (Sombre, Alliance, Horde, Ombre, Druide, Arcane, Sables, Clair de lune, Aurora, Beacon, Vellum, Waymark), removed themes (Parchemin, Givre, Forge, Marais, Aube dorée…) are replaced by the closest one; modern chat background for each theme (\"Background image in the chat\" option); \"My background image\" and \"My logo\": put your own picture in the chat or the top bar (steps in the ? help); a simple click on a message no longer grabs the keyboard; better translations: prices (\"for 30s\"), Crusader, sleeping bag, IF / @IF = Ironforge, mage portal, \"ill\" = I'll, \"damn\", \"lf1\", lockpicking, necklace, typos (Wepon, summs, Dranasus…). ChatFR 2.0.6: welcome window to choose \"ChatFR only\" or \"With WoW Traducteur\", new settings, FR → EN translation in the game. Update ChatFR too.",
           "- 2.0.5: notice at first launch explaining how the tool works, with a button to read my request to Blizzard support and their answer; ChatFR: separate boxes for experience, reputation and skills; Settings window always in the middle of the screen; coin icons in service offers too (\"3g or free\"); a single mistyped word is no longer translated at random; better translations: Fiery Weapon, \"LFW portals\", summon, Tirisfal Glades, Morbent Fel, \"go+1\", CD (cooldown), arcanite bar, \"LFW\" alone. Update ChatFR too.",
           "- 2.0.4: \"Don't translate\" option in Settings to leave some languages untranslated; whispers easy to spot (the word \"Whisper\" and a background band); the window comes back properly after a trip to the Windows desktop; the strip cover stays in place when a game tooltip passes over the strip; an item card no longer hides the strip of squares; ALL CAPS messages translated better; item names in brackets kept as they are; better translations: \"Crazy\", \"sum\" = summon, scrolls, farming, auction house, \"/w offer\", leatherworker, tailor, \"no only\", portal to Darnassus, Fiery Weapon, lockpicking, Ironforge, kills, retail, \"w8\".",
           "- 2.0.3: strip of squares can go in any of the 4 screen corners (/cfr bridge corner or ChatFR settings); ChatFR settings open once on first launch, without the options of the old word-by-word window; more room to type when you reply in a whisper; short Swedish, Danish and Norwegian messages recognised, and no more fake translation of gibberish; price stuck to an item (\"WTS [Item]3g\") understood; better translations: \"/w me\", \"ty bbye\", \"cyaa\", \"rerun\", \"summ\", \"rez\", \"need repair\", \"last spot\", \"questing\", \"LF tail\", linen bolts, enchanter, \"twink\", \"29 male\", Holy priest, \"rog\", \"watep\", \"hon hon hon\", Russian and Dutch slang. Update ChatFR too.",
           "- 2.0.2: the mailbox money total now shows every time; messages with several links ([Quest][Item]...) translated again; clearer What's new window (one title per version, one bullet per change); player card also for guild members named in a game message; better translations: \"pg\" (French \"no big deal\"), \"LFW\", \"wtbuy\", \"port\" = portal, \"fiery\" = Fiery Weapon, boots speed, \"/w me\", \"1g a go\", \"vend\", \"doomer\". Update ChatFR too.",
           "- 2.0.1: \"Bug\" button to report a problem by email; click a name = reply in the channel of their message (guild /g, party /p, Trade /2..., right-click = whisper), in French if their message was; \"[FR] (Guild)\" in the channel color; translations in bold; only one translator open at a time; Wowhead links to the exact item page (Forever section); last hits taken when hovering \"You died\" (if the game allows it); total money collected from the mailbox; the translator and the strip step aside when the big map or a large game window covers the chat; player card when hovering a name (option, off by default); better translations (French taken for English, \"oom\", \"chill\", \"mage\", \"bro\", \"w/me\", \"Stockade run\", mage water, caster weapons, leveling guild, IF / Darna, typos...). Update ChatFR too.",
           "- 2.0.0: coin icons in translations; cleaner rolled-up window (readable \u25a1 button, full close cross, no resize grip); better translations: in-game profession names, \"lfg + quest\", \"one last for\", \"up\", \"rouge\" = rogue, \"tips\" = tip money, lockboxes, \"macrod\", \"in IF\" = Ironforge.",
           "- 1.9.9: hotfix, the write bar no longer gets garbled when the mouse moves over it; buttons light up on hover; no more info line under the bar: explanations in tooltips (can be turned off in Settings) and messages in a small bubble; the chat goes down to the bar, without an empty line; \"What's new\" button in the \"?\" help; square strip cover; better translations (\"ops\" = oops, \"tips optional\" = tip optional).",
           "- 1.9.8: \u2713 ABC button to fix your French spelling before sending (beta); write bar on one line, rounded window and buttons, restyled Settings; 7 reworked themes and new Alliance and Horde emblems, the theme changes as soon as you pick it; option to hide the strip of colored squares (Settings, test); when Google blocks, Bing takes over and Google rests longer; fewer requests to Google; Enter no longer translates by accident; better translations (The Stockade, LFW, Fiery Weapon, Crusader, +2 Stamina, in IF = Ironforge).",
           "- 1.9.7: if Google goes down, the backup translators now always take over; item tooltip prices shown with coins, like in the game; \"Threat\" and \"Look here\" pings with their diamond icon; a services.txt file (settings folder) records which service translated the messages and any outages, never the message text.",
           "- 1.9.6: important fix, the translator no longer stops showing messages after a Questie quest announcement; if it fails on a message, it carries on with the next ones and writes the error to erreurs.txt; player names in their class color, like in the game (your name in bold); emotes in orange, experience in blue, group role changes; the window hides when the world map is open full size; warning if ChatFR and the translator are not the same version; cleaner Questie quest links; \"salty\" handled in French translations.",
           "- 1.9.5: the translator now updates itself at launch (with a countdown); if Python is missing, \"Lancer le traducteur.bat\" offers to install it; Threat and Look ping symbols; raid marks recognized in every game language; Questie announcements no longer translated; the window no longer jumps down while you read older messages; \"Write\" box fixed in a small window; better translations (BS / LW + skill, q = quest, Skyborne, Northshire, Tanning Rack). Update ChatFR too.",
           "- 1.9.4: one-click update (\"Update\" button); your settings are now stored separately (%APPDATA%\\WoW-Traducteur) and are no longer lost; the window places itself over the WoW chat (first launch, or button in Settings) and hides when a game menu opens; \"\u2014\" rolls the window up to its bar; auction house messages; better translations (WTB/WTS, prices, COD, unstuck).",
           "- The big one: the whole translator is now available in English. Choose Fran\u00e7ais or English at first launch; in English, the chat is translated into English (can be changed in Settings).",
           "- 1.9.3: channel name in front of messages (Party, Guild, Raid, Officer); your own messages recognized automatically; replies in your own language copied as is; text written in another language than English translated correctly; raid marks; Questie quest links in plain text (update ChatFR too); also works with a custom resolution or a lower render scale; the launcher finds Python more reliably; better abbreviations (ty, lfr, slt, tlm...); ping icons (\u26a0 \u2691 \u2b07 \u2694).",
           "- 1.9.1: clicking the window no longer takes the keyboard away from WoW (keep moving and talking to NPCs). Only the \"Write\" box takes it, when you click in it. Your party messages in blue, like in the game. Questie quest links from other players: right color and name in your language.",
           "- Gold, silver and copper coins shown as clear icons, even when the game writes \"25 Copper\".",
           "- Reply language: a list that opens upwards (FR, DE, ES, then Other language\u2026).",
           "- A window like this one after each update.",
           "- Better translations: French gamer slang (pex, slt, tlm, \"du monde ?\"), Russian jargon, lfg/lfm, words stuck to links, and fewer useless calls to Google."],
}


def _data_dir():
    """Reglages hors du dossier du programme (%APPDATA%\\WoW-Traducteur) : on peut remplacer ou
    supprimer le dossier Traducteur a chaque mise a jour sans rien perdre."""
    base = os.environ.get("APPDATA")
    if os.name == "nt" and base:
        d = os.path.join(base, "WoW-Traducteur")
        try:
            os.makedirs(d, exist_ok=True)
            return d
        except OSError:
            pass
    return HERE


DATA_DIR = _data_dir()
ERROR_LOG = os.path.join(DATA_DIR, "erreurs.txt")


def log_error(where, item=None, tb=True):
    """Note une erreur dans erreurs.txt (dossier des reglages) : a envoyer pour qu'on corrige la cause."""
    try:
        import traceback
        if os.path.exists(ERROR_LOG) and os.path.getsize(ERROR_LOG) > 300000:
            os.replace(ERROR_LOG, ERROR_LOG + ".ancien")   # pas de fichier qui grossit sans fin
        with open(ERROR_LOG, "a", encoding="utf-8") as f:
            f.write("=== %s  WoW Traducteur %s  (%s)\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), VERSION, where))
            if item is not None:
                f.write("Message : %r\n" % (item,))
            if tb:
                f.write(traceback.format_exc())
            f.write("\n")
    except Exception:  # noqa
        pass
JOURNAL_DIR = os.path.join(DATA_DIR, "journal")


def log_journal(hhmm, chan, author, text, trans, lang):
    """Journal des traductions (option cachee, /journal dans la case Ecrire) : un fichier par jour dans
    %APPDATA%\\WoW-Traducteur\\journal, a envoyer en fin de session pour corriger les traductions."""
    try:
        os.makedirs(JOURNAL_DIR, exist_ok=True)
        path = os.path.join(JOURNAL_DIR, "journal-%s.txt" % time.strftime("%Y-%m-%d"))
        if os.path.exists(path) and os.path.getsize(path) > 3000000:
            return                                   # garde-fou : pas plus de 3 Mo par jour
        line = "%s [%s] %s (%s) : %s\n" % (hhmm, chan, author or "?", lang or "?", text)
        if trans:
            line += "      -> %s\n" % trans
        else:
            line += "      (pas de traduction)\n"
        with open(path, "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:  # noqa
        pass


for _name in ("translator_config.json", "infobulles.json"):   # 1.9.3 et avant : reglages dans le dossier
    _old, _new = os.path.join(HERE, _name), os.path.join(DATA_DIR, _name)
    if DATA_DIR != HERE and os.path.exists(_old) and not os.path.exists(_new):
        try:
            shutil.copy2(_old, _new)          # copie (l'ancien reste, au cas ou on revient en arriere)
        except OSError:
            pass
CONFIG_PATH = os.path.join(DATA_DIR, "translator_config.json")
# Mise a jour en un clic : le zip joint a la release (compte dans les telechargements de GitHub, comme un
# telechargement a la main). Secours : les memes fichiers dans le depot, au tag de la version.
UPDATE_ZIP = "https://github.com/puenteur/Wow-traducteur/releases/download/v%s/WoW-Traducteur-%s.zip"
UPDATE_RAW = "https://raw.githubusercontent.com/puenteur/Wow-traducteur/v%s/"
UPDATE_FILES = ("translator.py", "Lancer le traducteur.bat", "lanceur.py")


def _http_get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "WoW-Traducteur"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def selftest_update(code):
    """2.0.8 : lance le nouveau translator.py a part avec --selftest (il se charge puis s'arrete tout
    de suite, sans fenetre). S'il plante au chargement, on ne remplace rien (en 2.0.7, une erreur dans
    la fenetre des nouveautes faisait planter le programme au demarrage)."""
    tmp = os.path.join(HERE, "translator_test.py")
    try:
        with open(tmp, "wb") as f:
            f.write(code)
        flags = 0x08000000 if os.name == "nt" else 0          # CREATE_NO_WINDOW
        r = subprocess.run([sys.executable, tmp, "--selftest"], cwd=HERE, timeout=60, capture_output=True,
                           creationflags=flags)
        if r.returncode != 0 or b"SELFTEST OK" not in r.stdout:
            raise ValueError(_("fichier inattendu") + " (test)")
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def download_update(latest):
    """-> {nom: contenu} pour UPDATE_FILES. D'abord le zip de la release, sinon le depot."""
    try:
        z = zipfile.ZipFile(io.BytesIO(_http_get(UPDATE_ZIP % (latest, latest))))
        got = {}
        for name in UPDATE_FILES:
            member = next((m for m in z.namelist() if m.replace("\\", "/").endswith("/Traducteur/" + name)), None)
            if member:
                got[name] = z.read(member)
        if "translator.py" in got:
            return got
    except Exception:  # noqa  (zip absent ou illisible : on essaie le depot)
        pass
    got = {}
    for name in UPDATE_FILES:
        try:
            got[name] = _http_get(UPDATE_RAW % latest + urllib.parse.quote(name), timeout=20)
        except Exception:  # noqa
            if name == "translator.py":
                raise
    return got
# Taille minimale de la fenetre (pixels) : assez petite pour tenir sur un petit tchat de WoW,
# assez grande pour garder la ligne "Ecrire" entiere (380 x 300 avant : trop grand)
MIN_W, MIN_H = 320, 180
TIPS_PATH = os.path.join(DATA_DIR, "infobulles.json")     # infobulles d'objets gardees entre deux lancements

DEFAULTS = {
    "source": "pont",               # "pont" (capture de la bande de l'addon) ou "log"
    "log_path": r"D:\World of Warcraft\_forever_\Logs\WoWChatLog.txt",
    "target": "fr",                 # langue d'affichage
    "out_lang": "en",               # langue pour ce que tu ecris
    "my_name": "",                  # ton pseudo (alertes)
    "keywords": "",                 # mots surveilles, separes par des virgules
    "hidden": "",
    "no_translate": [],             # langues a ne pas traduire (ex. ["en"] : l'anglais reste tel quel)
    "chat_bg": True,                # 2.0.6 : tchat dessine avec image de fond (canevas) ; decoche ou en cas de probleme : l'ancien tk.Text
    "whisper_style": "barre",       # chuchotements : "barre" (fine barre a gauche), "bande" (fond) ou "aucun"
    "color_mode": "normal",         # couleurs pour daltoniens : "normal", "rg" (rouge-vert) ou "by" (bleu-jaune)
    "custom_colors": {},            # couleurs choisies a la main : {"party": ["#56b4e9", 100], ...}
    "sound": True,
    "topmost": True,
    "alpha": 1.0,           # 2.0.6 : opaque par defaut (avant 0.92)
    "font_size": 11,
    "show_french": True,            # afficher aussi les messages deja en francais
    "autoclose": True,              # se fermer quand WoW se ferme
    "follow_wow": True,             # se cacher quand WoW n'est pas la fenetre active (reduit, Alt+Tab...)
    # langue de reponse = langue du dernier message etranger. Desactivee par defaut depuis 1.9.3 (nouveau
    # nom de reglage : l'ancien "auto_reply_lang", active pour tout le monde, est ignore)
    "reply_lang_auto": False,
    "hide_on_menu": True,           # se cacher quand un menu du jeu s'ouvre (menu du tchat, clic droit...)
    "auto_update": True,            # au lancement, installer tout seul une nouvelle version (sinon : bouton)
    "theme": "Sombre",              # theme de la fenetre (voir THEMES)
    "locked": False,                # cadenas : fenetre verrouillee (ni deplacement ni redimensionnement)
    "help_seen": False,             # fenetre d'aide deja montree une fois (premier lancement)
    "ui_lang": "",                  # langue de l'interface : "fr" ou "en" (choisie au premier lancement)
    "hints": True,                  # info-bulles au survol des boutons
    "journal": False,               # journal des traductions (cache : /journal), pour corriger les erreurs
    "cover_band": True,             # rectangle par-dessus la bande de cases (invisible pour la capture) ; 2.0.8 : coche par defaut
    "chat_transparent": False,      # 2.0.8 : fond du tchat transparent (on voit le jeu derriere le texte)
    "launch_wow": False,            # 2.0.8 : le lanceur ouvre aussi WoW Forever (par Battle.net)
    "font_family": "Segoe UI",      # 2.0.8 : police du tchat
    "text_style": "normal",         # 2.0.8 : "normal", "gras", "italique", "gras_italique"
    "text_effect": "ombre",         # 2.0.8 : effet du texte sur fond transparent : "ombre", "contour", "aucun"
    "player_card": False,           # fiche du joueur (classe, race, niveau) au survol de son pseudo
}

BG = "#101418"
FG = "#e6e6e6"
COLORS = {
    "say": "#ffffff", "yell": "#ff5555", "party": "#7fb2ff", "raid": "#ff9a3c",
    "guild": "#5fe05f", "officer": "#40c040", "whisper": "#ff8bd8",
    "channel": "#c8c8c8", "lfg": "#ffe066", "other": "#c8c8c8",
    "npc": "#fffb9f", "system": "#ffff00", "loot": "#00c000",     # options de ChatFR (sans traduction)
    "spent": "#ff5050",                                           # argent depense chez un marchand
    "whisper_out": "#ff8bd8",                                     # tes chuchotements envoyes
    "faction": "#8080ff",                                         # reputation (bleu, comme dans WoW)
    "ping": "#7fb2ff",                                            # pings du groupe (couleur du groupe)
    "emote": "#ff8040", "temote": "#ff8040",                      # emotes (/e, /genou...) : orange, comme dans WoW
}
# Nom du canal affiche devant le pseudo, comme dans WoW : (Groupe) Nom: ...
KIND_LABEL = {"party": ("Groupe", "Party"), "raid": ("Raid", "Raid"),
              "guild": ("Guilde", "Guild"), "officer": ("Officier", "Officer"),
              "whisper": ("Chuchotement", "Whisper")}     # ecrit en toutes lettres : pas seulement la couleur
NO_TRANSLATE = ("npc", "system", "temote", "loot", "spent", "whisper_out", "faction", "ping")   # ping : texte du jeu
# Pieces dans les messages du jeu ("11 pa 32 pc") : petite icone ronde a la place de po / pa / pc.
# Seulement pour les messages du jeu : dans le tchat des joueurs, "2pc" veut souvent dire "2 pieces".
COIN_KINDS = ("loot", "spent", "system")
COIN_RE = re.compile(r"(?<=\d)(\s?)(po|pa|pc)(?![A-Za-z\u00c0-\u024f])")
# Le jeu ecrit parfois le nom de la piece ("Votre part du butin est de 25 Cuivre.") : -> "25 pc"
COIN_WORDS_RE = re.compile(r"(?<=\d)\s?(?:pi\u00e8ces?\s+(?:d'|de\s+))?(or|argent|cuivre|gold|silver|copper)s?(?![A-Za-z\u00c0-\u024f])", re.I)
COIN_WORDS = {"or": "po", "gold": "po", "argent": "pa", "silver": "pa", "cuivre": "pc", "copper": "pc"}
COIN_COLORS = {"po": ("#f2c94c", "#9c7412"), "pa": ("#d6dae2", "#7f8590"), "pc": ("#d0874e", "#7d4520")}
# ---------------------------------------------------------------------------
# Langue de l'interface (francais / anglais). Les textes sont ecrits en francais dans le code ;
# _("...") renvoie la version anglaise quand l'interface est en anglais.
UI = "fr"

EN = {
    "Image de fond dans le tchat": "Background image in the chat",
    "Texte du tchat copi\u00e9.": "Chat text copied.",
    "Mon image de fond": "My background image",
    "Mon logo (barre du haut)": "My logo (top bar)",
    "aucun (embl\u00e8me du th\u00e8me)": "none (theme emblem)",
    "Cadrage de l'image": "Image framing",
    "Remplir la fen\u00eatre (bords coup\u00e9s)": "Fill the window (edges cut)",
    "Image enti\u00e8re": "Whole image",
    "\u00c9tirer \u00e0 la taille de la fen\u00eatre": "Stretch to the window size",
    "aucune (fond dessin\u00e9)": "none (drawn background)",
    "Choisir\u2026": "Choose\u2026",
    "Retirer": "Remove",
    "Images": "Images",
    "Tous les fichiers": "All files",
    "Voile sur l'image (lisibilit\u00e9)": "Veil over the image (readability)",
    "Image de fond non lue : enregistre-la en PNG ou JPG.": "Background image not readable: save it as PNG or JPG.",
    "Fiche du joueur au survol de son pseudo (classe, niveau)": "Player card when hovering a name (class, level)",
    "R\u00e9ponse en %s : ta r\u00e9ponse sera copi\u00e9e avec %s (clic droit sur le pseudo : chuchotement)":
        "Reply in %s: your reply will be copied with %s (right-click the name: whisper)",
    "\u00c0 %s": "To %s",
    "Bug": "Bug",
    "Signaler un bug (pr\u00e9pare un mail avec ta description et tes captures).":
        "Report a bug (prepares an email with your description and screenshots).",
    "Signaler un bug": "Report a bug",
    "Qu'est-ce qui s'est pass\u00e9 ?": "What happened?",
    "Captures d'\u00e9cran (facultatif)": "Screenshots (optional)",
    "+ Ajouter": "+ Add",
    "Aucune capture": "No screenshot",
    "%d capture(s) : %s": "%d screenshot(s): %s",
    "Joindre la version et les fichiers erreurs.txt et services.txt (erreurs.txt peut contenir les messages du tchat qui ont provoqu\u00e9 une erreur).":
        "Attach the version and the erreurs.txt and services.txt files (erreurs.txt may contain the chat messages that caused an error).",
    "Tes captures peuvent montrer les pseudos et les messages d'autres joueurs. V\u00e9rifie-les avant d'envoyer.":
        "Your screenshots may show other players' names and messages. Check them before sending.",
    "Annuler": "Cancel",
    "Envoyer": "Send",
    "D\u00e9cris le probl\u00e8me avant d'envoyer.": "Describe the problem before sending.",
    "Impossible de pr\u00e9parer le rapport : %s": "Could not prepare the report: %s",
    "Comment veux-tu l'envoyer ?": "How do you want to send it?",
    "Ton rapport est pr\u00eat. Le dossier avec les fichiers vient de s'ouvrir : glisse-les dans le mail.":
        "Your report is ready. The folder with the files has just opened: drag them into the email.",
    "Ton rapport est pr\u00eat.": "Your report is ready.",
    "Ouvre Gmail dans le navigateur, mail d\u00e9j\u00e0 rempli": "Opens Gmail in the browser, email already filled in",
    "Ouvre Outlook en ligne, mail d\u00e9j\u00e0 rempli": "Opens Outlook on the web, email already filled in",
    "Mon logiciel de mail": "My email program",
    "Thunderbird, Courrier de Windows\u2026": "Thunderbird, Windows Mail\u2026",
    "Autre (Orange, Free, Yahoo\u2026)": "Other (Yahoo, ISP mail\u2026)",
    "Copie l'adresse et le texte, \u00e0 coller dans ta bo\u00eete mail": "Copies the address and the text, to paste into your mailbox",
    "Adresse": "Address",
    "Copier": "Copy",
    "\u2190 Retour": "\u2190 Back",
    "Ouvrir le dossier": "Open the folder",
    "Copi\u00e9 ! Colle-le dans ta bo\u00eete mail.": "Copied! Paste it into your mailbox.",
    "Adresse copi\u00e9e !": "Address copied!",
    "Aucun logiciel de mail trouv\u00e9 : utilise Gmail, Outlook ou Autre.": "No email program found: use Gmail, Outlook or Other.",
    "Bug WoW Traducteur %s": "Bug WoW Traducteur %s",
    "(suite dans rapport.txt)": "(more in rapport.txt)",
    "Fichiers joints": "Attached files",
    "Demarrage...": "Starting...",
    "Bienvenue dans WoW Traducteur %s !": "Welcome to WoW Traducteur %s!",
    "Le traducteur est gratuit. Pour me soutenir : ": "The translator is free. To support me: ",
    "Bouton \u2713 ABC (correcteur d'orthographe, b\u00eata)": "\u2713 ABC button (spell checker, beta)",
    "ABC (b\u00eata) : corrige et copie en fran\u00e7ais, SANS traduire. Correcteur en d\u00e9veloppement : relis avant d'envoyer.":
        "ABC (beta): corrects and copies in French, WITHOUT translating. Checker still in development: read it before sending.",
    "Cacher la bande de cases color\u00e9es (essai)": "Hide the strip of colored squares (test)",
    "Cacher la bande de cases color\u00e9es (cadre \u00ab ChatFR \u00bb par-dessus)": "Hide the strip of colored squares (\"ChatFR\" box over it)",
    "Fond du tchat transparent (on voit le jeu derri\u00e8re)": "Transparent chat background (see the game behind)",
    "Info-bulles au survol des boutons": "Tooltips when hovering buttons",
    "Nouveaut\u00e9s des versions": "What's new (all versions)",
    "Cache-bande d\u00e9sactiv\u00e9 : il emp\u00eachait de lire la bande de cases color\u00e9es.":
        "Strip cover turned off: it prevented reading the strip of colored squares.",
    "\u2713 Corriger": "\u2713 Correct",
    "ABC : corrige et copie en fran\u00e7ais, SANS traduire.":
        "ABC: corrects and copies in English, WITHOUT translating.",
    "\u2713 %d correction(s). Copi\u00e9 en fran\u00e7ais, sans traduction (Ctrl+V dans WoW)":
        "\u2713 %d correction(s). Copied in English, not translated (Ctrl+V in WoW)",
    "\u2713 Aucune faute. Copi\u00e9 en fran\u00e7ais, sans traduction (Ctrl+V dans WoW)":
        "\u2713 No mistakes. Copied in English, not translated (Ctrl+V in WoW)",
    "\u2713 %d correction(s) de base (correcteur en ligne indisponible). Copi\u00e9 en fran\u00e7ais, sans traduction":
        "\u2713 %d basic correction(s) (online checker unavailable). Copied in English, not translated",
    "\u26a0 ChatFR est en %s, le traducteur en %s : mets ChatFR \u00e0 jour (CurseForge), puis relance le jeu.":
        "\u26a0 ChatFR is %s, the translator is %s: update ChatFR (CurseForge), then restart the game.",
    "\u26a0 ChatFR est en %s, le traducteur en %s : mets le traducteur \u00e0 jour (bouton dans les R\u00e9glages).":
        "\u26a0 ChatFR is %s, the translator is %s: update the translator (button in Settings).",
    "⚙ Réglages": "⚙ Settings",
    "Effacer": "Clear",
    "Clique sur un message pour repondre dans sa langue.": "Click a message to reply in its language.",
    "Autre langue…": "Other language…",
    "À %s (%s) →": "To %s (%s) →",
    "Ecrire (%s) →": "Write (%s) →",
    "\u00c9cris ici en fran\u00e7ais\u2026": "Type here in English\u2026",
    "\u2715 : efface ta phrase (touche \u00c9chap aussi).": "\u2715: clears your sentence (Esc key too).",
    "Langue dans laquelle ta phrase sera traduite (clique pour la changer).": "Language your sentence will be translated into (click to change it).",
    "Traduit ta phrase dans la langue choisie et copie la traduction.": "Translates your sentence into the chosen language and copies it.",
    "Chuchotement à %s : ta reponse sera copiee avec /w %s": "Whisper to %s: your reply will be copied with /w %s",
    "Reponse normale (sans /w).": "Normal reply (no /w).",
    "Chuchotements": "Whispers",
    "G\u00e9n\u00e9ral": "General",
    "Traduction": "Translation",
    "Fen\u00eatre": "Window",
    "Alertes": "Alerts",
    "Avanc\u00e9": "Advanced",
    "Couleurs (daltonisme)": "Colors (color blindness)",
    "Les couleurs changent tout de suite dans le tchat.": "Colors change right away in the chat.",
    "Normales": "Normal",
    "Rouge-vert (deut\u00e9ranopie, protanopie)": "Red-green (deuteranopia, protanopia)",
    "Bleu-jaune (tritanopie)": "Blue-yellow (tritanopia)",
    "Couleurs pour daltoniens": "Color-blind colors",
    "Clique sur un rond pour choisir la couleur d'un canal :": "Click a circle to choose a channel's color:",
    "\u21ba d\u00e9faut": "\u21ba default",
    "Tout remettre par d\u00e9faut": "Reset everything",
    "Exemple : (Groupe) Malya : salut !": "Example: (Party) Malya: hi!",
    "Luminosit\u00e9": "Brightness",
    "Opacit\u00e9": "Opacity",
    "Code couleur": "Color code",
    "Barre \u00e0 gauche": "Bar on the left",
    "Bande de fond": "Background band",
    "Rien (mot en gras seulement)": "Nothing (bold word only)",
    "(haut fait : le détail est sur Wowhead)": "(achievement: details are on Wowhead)",
    "(lien de métier : clique dessus dans WoW pour voir ses recettes)":
        "(profession link: click it in WoW to see the recipes)",
    "(le jeu ne donne pas la fiche de cette quête, souvent tant qu'elle n'est pas dans ton journal : vois-la sur Wowhead)":
        "(the game doesn't send this quest's details, usually until it is in your quest log: see it on Wowhead)",
    "(fiche pas encore reçue du jeu : elle arrivera au prochain lien de cet objet)":
        "(details not received from the game yet: they will come with the next link of this item)",
    "Langue de reponse : %s": "Reply language: %s",
    "WoW Traducteur %s - ce qu'il sait faire": "WoW Traducteur %s - what it can do",
    "Fermer": "Close",
    "Reglages": "Settings",
    "Source (pont ou log)": "Source (pont or log)",
    "Fichier de log (si source=log)": "Log file (if source=log)",
    "Traduire vers (fr, en...)": "Translate into (en, fr...)",
    "Ton pseudo (alerte)": "Your character name (alert)",
    "Mots surveilles (virgules)": "Watched words (commas)",
    "Son pour les alertes": "Sound for alerts",
    "Toujours au premier plan": "Always on top",
    "Afficher aussi les messages deja dans ta langue": "Also show messages already in your language",
    "Se fermer quand WoW se ferme": "Close when WoW closes",
    "Police du tchat": "Chat font", "Style du texte": "Text style", "Appliquer": "Apply",
    "R\u00e9glages appliqu\u00e9s": "Settings applied",
    "Applique les changements sans fermer les r\u00e9glages.": "Applies the changes without closing the settings.",
    "Effet sur fond transparent": "Effect on transparent background",
    "Texte normal": "Normal text", "Gras": "Bold", "Italique": "Italic", "Gras italique": "Bold italic",
    "Ombre seule": "Shadow", "Contour noir": "Black outline", "Sans effet": "No effect",
    "Lancer WoW Forever en m\u00eame temps (par Battle.net)": "Start WoW Forever at the same time (through Battle.net)",
    "Se cacher quand WoW n'est pas la fenetre active": "Hide when WoW is not the active window",
    "Langue de reponse automatique (dernier message etranger)": "Automatic reply language (last foreign message)",
    "Opacite": "Opacity",
    "Taille du texte": "Text size",
    "Theme": "Theme",
    "Langue de l'interface": "Interface language",
    "Ne pas traduire": "Don't translate",
    "Aucune langue": "No language",
    "Enregistrer": "Save",
    "Placer sur le tchat de WoW": "Place over the WoW chat",
    "Se cacher quand un menu du jeu s'ouvre (menu du tchat, clic droit)": "Hide when a game menu opens (chat menu, right-click)",
    "Mises a jour automatiques (au lancement)": "Automatic updates (at launch)",
    "(le traducteur va se fermer puis se rouvrir tout seul)": "(the translator will close and reopen by itself)",
    "Nouvelle version %s : mise à jour automatique...": "New version %s: updating automatically...",
    "Pas encore recu de ChatFR (1.9.4 ou plus) : reessaie dans 30 s.": "Not received from ChatFR yet (1.9.4 or later): try again in 30 s.",
    "Log introuvable : %s (tape /chatlog dans WoW)": "Log not found: %s (type /chatlog in WoW)",
    "En ecoute...": "Listening...",
    "En ecoute... (%d lignes lues, %d messages)": "Listening... (%d lines read, %d messages)",
    "En ecoute... %d lignes, %d msg | log %d Ko, ecrit il y a %ds": "Listening... %d lines, %d msg | log %d KB, written %ds ago",
    "Erreur lecture : %s": "Read error: %s",
    "Pont image : fenetre WoW introuvable": "Image bridge: WoW window not found",
    "Pont image : signal absent | WoW en (%d,%d) | capture %d%% non noire, moy %s | voir debug_pont.bmp":
        "Image bridge: no signal | WoW at (%d,%d) | capture %d%% non-black, avg %s | see debug_pont.bmp",
    "Pont image : OK (%d messages recus)": "Image bridge: OK (%d messages received)",
    "Pont image : erreur %s": "Image bridge: error %s",
    "Pont image : bande illisible (cases de %.2f px au lieu de 6) | mets la Resolution du jeu = celle de l'ecran et l'Echelle de rendu a 100 %%":
        "Image bridge: strip unreadable (%.2f px cells instead of 6) | set the game Resolution = your screen's and Render Scale to 100 %%",
    "⚠ traduction impossible : %s": "⚠ translation failed: %s",
    "Mise à jour %s dispo": "Update %s available",
    "Mettre à jour (%s)": "Update (%s)",
    "Téléchargement...": "Downloading...",
    "Mise à jour impossible : ouvrir la page": "Update failed: open the page",
    "Mise à jour impossible : %s": "Update failed: %s",
    "fichier inattendu": "unexpected file",
    "Mise à jour %s terminée ✓": "Update %s done ✓",
    "Mise à jour %s terminée ✓ Redémarrage dans %d s": "Update %s done ✓ Restarting in %d s",
    "✓ Mise à jour terminée : %s → %s. Pense aussi à mettre ChatFR à jour (CurseForge).": "✓ Update done: %s → %s. Remember to update ChatFR too (CurseForge).",
    "Erreur : %s": "Error: %s",
    "Copie ! (Entree, Ctrl+V, Entree dans WoW)  %s": "Copied! (Enter, Ctrl+V, Enter in WoW)  %s",
    "Vous → ": "You → ",
    "Vous → %s ": "You → %s ",
    "→ (en français : %s)": "→ (in English: %s)",
    "Fenetre verrouillee": "Window locked",
    "Fenetre deverrouillee": "Window unlocked",
    "Traduire + copier": "Translate + copy",
    "Voir sur Wowhead \u2197": "See on Wowhead \u2197",
    "Langue de reponse : %s (auto, d'apres %s)": "Reply language: %s (auto, from %s)",
    "Traduction en cours...": "Translating...",
    "Tout ce qu'il sait faire (?)": "Everything it can do (?)",
    "Canaux masques (virgules)": "Hidden channels (commas)",
    # themes (le nom francais reste la cle enregistree dans la config)
    "Sombre": "Dark", "Parchemin": "Parchment", "Ombre": "Shadow", "Druide": "Druid", "Sables": "Sands",
    "Marais": "Swamp", "Clair de lune": "Moonlight", "Aube dorée": "Golden dawn", "Givre": "Frost",
}


ERR_EN = [("Google en pause (trop de requetes), reprise dans", "Google paused (too many requests), resuming in"),
          ("Google limite les requetes (429), pause de", "Google is limiting requests (429), pausing for"),
          ("Google ne repond pas", "Google is not responding"), ("quota du jour atteint", "daily quota reached"),
          ("MyMemory a refuse la requete", "MyMemory refused the request"),
          ("aucun serveur ne repond", "no server responds"), ("serveurs en pause", "servers paused"),
          ("reponse vide", "empty response")]


def err_text(e):
    """Message d'erreur des services de traduction, en anglais si l'interface est en anglais."""
    t = str(e)
    if UI == "en":
        for fr, en in ERR_EN:
            t = t.replace(fr, en)
    return t


def _(s):
    return EN.get(s, s) if UI == "en" else s


# Noms des langues de reponse, selon la langue de l'interface
LANG_NAMES = {
    "fr": {"en": "Anglais", "de": "Allemand", "es": "Espagnol", "ru": "Russe", "pl": "Polonais", "it": "Italien",
           "pt": "Portugais", "nl": "Néerlandais", "sv": "Suédois", "da": "Danois", "no": "Norvégien",
           "fi": "Finnois", "cs": "Tchèque", "ro": "Roumain", "hu": "Hongrois", "tr": "Turc", "el": "Grec",
           "uk": "Ukrainien", "fr": "Français"},
    "en": {"en": "English", "de": "German", "es": "Spanish", "ru": "Russian", "pl": "Polish", "it": "Italian",
           "pt": "Portuguese", "nl": "Dutch", "sv": "Swedish", "da": "Danish", "no": "Norwegian", "fi": "Finnish",
           "cs": "Czech", "ro": "Romanian", "hu": "Hungarian", "tr": "Turkish", "el": "Greek", "uk": "Ukrainian",
           "fr": "French"},
}
LANGS_ORDER = ["ru", "pl", "it", "pt", "nl", "sv", "da", "no", "fi", "cs", "ro", "hu", "tr", "el", "uk"]


def lang_lists():
    """(rapides, autres) en paires (nom, code) dans la langue de l'interface."""
    names = LANG_NAMES[UI]
    quick = ["en", "de", "es"] if UI == "fr" else ["fr", "de", "es"]
    others = [c for c in LANGS_ORDER] + (["fr"] if UI == "fr" else ["en"])
    return [(names[c], c) for c in quick], [(names[c], c) for c in others]
# Pile de pieces (or, argent, cuivre) : clair, moyen, fonce, contour.
COIN_PAL = {
    "po": ((255, 243, 168), (245, 197, 24), (184, 134, 11), (92, 61, 0)),
    "pa": ((255, 255, 255), (217, 222, 230), (143, 151, 163), (60, 65, 74)),
    "pc": ((255, 210, 174), (217, 120, 58), (154, 74, 28), (74, 31, 8)),
}


def _coin_mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _coin_pile(unit, u, v):
    """Couleur d'un point (u, v dans -1..1) d'une pile de 3 pieces vue de profil, ou None."""
    hi, mid, lo, out = COIN_PAL[unit]
    ry, th = 0.38, 0.36
    res = None
    for k in range(3):                       # de bas en haut : la piece du dessus recouvre
        top = 1 - ry - (k + 1) * th + 0.02
        e_top = u * u + ((v - top) / ry) ** 2
        e_bot = u * u + ((v - top - th) / ry) ** 2
        if abs(u) <= 1 and (top <= v <= top + th or e_bot <= 1):
            edge = abs(u) > 0.9 or (e_bot > 0.75 and v > top + th)
            res = out if edge else _coin_mix(mid, lo, 0.5 + 0.4 * u)
        if e_top <= 1:
            shine = (u + 0.35) ** 2 / 0.12 + ((v - top + 0.08) / ry) ** 2 / 0.25 < 1
            res = out if e_top > 0.72 else (hi if shine else mid)
    return res


def coin_png(unit, size, ss=4):
    """PNG (octets) d'une pile de pieces size x size, bords lisses (ss x ss echantillons par pixel)."""
    raw = bytearray()
    for y in range(size):
        raw.append(0)
        for x in range(size):
            r = g = b = n = 0
            for sy in range(ss):
                for sx in range(ss):
                    c = _coin_pile(unit, ((x + (sx + 0.5) / ss) / size * 2 - 1) * 1.02,
                                   ((y + (sy + 0.5) / ss) / size * 2 - 1) * 1.02)
                    if c is not None:
                        r += c[0]; g += c[1]; b += c[2]; n += 1
            raw += bytes((round(r / n), round(g / n), round(b / n), round(255 * n / (ss * ss)))) if n else b"\0\0\0\0"

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def make_bubble(app, text, fg, anchor_widget, wrap=420):
    """Petite bulle (fenetre sans bordure) juste au-dessus de `anchor_widget`, aux couleurs du theme.
    Ne prend jamais le clavier (WoW le garde)."""
    T = app.T
    r = 8                                   # rayon des coins arrondis
    w = tk.Toplevel(app.root)
    w.withdraw()                            # placee AVANT d'apparaitre (sinon elle surgissait en haut a gauche)
    w.overrideredirect(True)
    w.attributes("-topmost", True)
    w.configure(bg=T["bar"])
    cv = tk.Canvas(w, bg=T["bar"], highlightthickness=0, bd=0)
    lab = tk.Label(cv, text=text, bg=T["bar"], fg=fg, font=("Segoe UI", 9), justify="left", anchor="w",
                   wraplength=wrap, padx=0, pady=0)
    lab.update_idletasks()
    W, H = lab.winfo_reqwidth() + 2 * (r + 2), lab.winfo_reqheight() + 2 * 6
    cv.configure(width=W, height=H)
    cv.pack()
    pts = []                                # contour arrondi (4 quarts de cercle) + liseré du theme
    for cx, cy, a0 in ((W - 1 - r, r, -90), (W - 1 - r, H - 1 - r, 0), (r, H - 1 - r, 90), (r, r, 180)):
        for k in range(7):
            a = math.radians(a0 + k * 15)
            pts += [cx + (r - 0.5) * math.cos(a), cy + (r - 0.5) * math.sin(a)]
    cv.create_polygon(pts, fill=T["bar"], outline=T["border"], width=1)
    cv.create_window(r + 2, 6, window=lab, anchor="nw")
    for wid in (w, cv, lab):
        wid.bind("<Button-1>", lambda e: w.destroy())
    try:
        ax, ay = anchor_widget.winfo_rootx(), anchor_widget.winfo_rooty()
        x = ax
        y = ay - H - 4
        right = app.root.winfo_rootx() + app.root.winfo_width()     # ne deborde pas a droite de la fenetre
        x = max(0, min(x, right - W, w.winfo_screenwidth() - W))
        band = getattr(app, "_band_rect", None)                     # jamais sur la bande de cases colorees
        if y < 0 or (band and x < band[0] + band[2] + 6 and x + W > band[0] - 6
                     and y < band[1] + band[3] + 6 and y + H > band[1] - 6):
            y = ay + anchor_widget.winfo_height() + 4               # -> en dessous du bouton
        w.geometry("%dx%d+%d+%d" % (W, H, x, max(0, y)))
    except tk.TclError:
        pass
    w.deiconify()
    if os.name == "nt":                     # jamais le clavier, pas de bouton dans la barre des taches
        try:
            u = ctypes.windll.user32
            get = getattr(u, "GetWindowLongPtrW", None) or u.GetWindowLongW
            put = getattr(u, "SetWindowLongPtrW", None) or u.SetWindowLongW
            get.restype, get.argtypes = ctypes.c_ssize_t, [ctypes.c_void_p, ctypes.c_int]
            put.restype, put.argtypes = ctypes.c_ssize_t, [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
            u.GetParent.restype, u.GetParent.argtypes = ctypes.c_void_p, [ctypes.c_void_p]
            h = u.GetParent(w.winfo_id()) or w.winfo_id()
            put(h, -20, get(h, -20) | 0x08000000 | 0x80)
            g = ctypes.windll.gdi32                       # forme arrondie (decoupe, pas "en couches")
            g.CreateRoundRectRgn.restype = ctypes.c_void_p
            u.SetWindowRgn.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
            u.SetWindowRgn(h, g.CreateRoundRectRgn(0, 0, W + 1, H + 1, 2 * r, 2 * r), 1)
        except Exception:  # noqa
            pass
    return w


class InfoBubble:
    """Remplace l'ancienne ligne d'info sous la barre d'ecriture (meme config(text=, fg=) / cget()).
    Le message s'affiche dans une bulle au-dessus de la barre quelques secondes, seulement si tu es
    en train d'utiliser le traducteur (souris dessus ou case d'ecriture active) : en pleine partie,
    rien ne surgit a l'ecran."""

    def __init__(self, app):
        self.app, self._text, self._fg, self._win, self._job = app, "", None, None, None
        self._until = 0.0          # heure ou la bulle doit partir (filet de securite, voir check())

    def check(self):
        """Appele tres souvent : une bulle restee affichee au-dela de son temps est fermee
        (sous Windows, elle restait parfois jusqu'au clic suivant)."""
        if self._win is not None and self._until and time.time() > self._until:
            self._hide()

    def _hide(self):
        if self._job:
            try:
                self.app.root.after_cancel(self._job)
            except Exception:  # noqa
                pass
            self._job = None
        if self._win is not None:
            try:
                self._win.destroy()
            except tk.TclError:
                pass
            self._win = None

    def _in_use(self):
        app = self.app
        try:
            if app.root.focus_get() is getattr(app, "out_entry", None):
                return True
            px, py = app.root.winfo_pointerxy()
            x0, y0 = app.root.winfo_rootx(), app.root.winfo_rooty()
            return x0 <= px < x0 + app.root.winfo_width() and y0 <= py < y0 + app.root.winfo_height()
        except Exception:  # noqa
            return False

    def configure(self, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        if "fg" in kw:
            self._fg = kw["fg"]
        if "text" not in kw:
            return
        self._text = kw["text"] or ""
        self._hide()
        if not self._text.strip() or not self._in_use():
            return
        bar = getattr(self.app, "_outbar", None)
        if bar is None:
            return
        try:
            self._win = make_bubble(self.app, self._text, self._fg or self.app.T["muted"], bar)
        except tk.TclError:
            return
        if not self._text.rstrip().endswith("..."):         # "Traduction en cours..." reste jusqu'au resultat
            self._job = self.app.root.after(6000, self._hide)
            self._until = time.time() + 6.5
        else:
            self._until = time.time() + 30                    # au cas ou le resultat n'arrive jamais

    config = configure

    def cget(self, key):
        if key == "text":
            return self._text
        if key == "fg":
            return self._fg or self.app.T["muted"]
        return ""


# 2.0.6 : decor de la barre du haut selon le theme : "stars" (aurore + etoiles) ou "compass" (aurore douce
# + rose des vents a droite, pour les themes chauds ou papier). Tout est dessine par le programme.
THEME_MOTIF = {
    "Waymark": "compass", "Atlas": "compass", "Parchemin": "compass", "Sables": "compass", "Forge": "compass",
    "Vellum": "compass", "Aube dorée": "compass", "Alliance": "compass", "Druide": "compass",
}


class _Offset:
    """Dessine sur un canevas en decalant les coordonnees (pour le cadenas dans la barre)."""

    def __init__(self, canvas, ox, oy, tag):
        self.c, self.ox, self.oy, self.tag = canvas, ox, oy, tag + "_d"

    def delete(self, *_a):
        self.c.delete(self.tag)

    def _xy(self, args):
        return [v + (self.ox if i % 2 == 0 else self.oy) for i, v in enumerate(args)]

    def __getattr__(self, name):
        if not name.startswith("create_"):
            raise AttributeError(name)
        fn = getattr(self.c, name)

        def make(*args, **kw):
            kw["tags"] = (self.tag,)
            return fn(*self._xy(args), **kw)
        return make


class HButton:
    """Bouton dessine dans la barre du haut (HeaderBar) : texte, fond arrondi au survol.
    Garde les memes appels qu'un bouton tkinter (config, cget, pack...) pour le reste du programme."""
    _n = 0

    def __init__(self, bar, text, command, side, kind, font, pad, width, visible, draw):
        HButton._n += 1
        self.canvas, self.bar = bar, bar
        self.tag = "hb%d" % HButton._n
        self.text, self.command, self.side, self.kind = text, command, side, kind
        self.font, self.pad, self.fixed_w, self.visible, self.draw = font, pad, width, visible, draw
        self.state = "normal"
        self.x0 = self.w = 0
        self.y_mid = bar.H // 2
        self.hover = False

    # --- comme un bouton tkinter ---
    def config(self, **kw):
        for k in ("text", "command", "state", "font"):
            if k in kw:
                setattr(self, k, kw[k])
        self.bar.layout()
    configure = config

    def cget(self, key):
        return getattr(self, key, "")

    def winfo_manager(self):
        return "pack" if self.visible else ""

    def pack(self, **_kw):
        self.visible = True
        self.bar.layout()

    def pack_forget(self):
        self.visible = False
        self.bar.layout()

    def invoke(self):
        if self.state != "disabled" and self.command:
            return self.command()

    # --- dessin ---
    def width(self):
        if self.fixed_w:
            return self.fixed_w
        return tkfont.Font(font=self.font).measure(self.text) + 2 * self.pad

    def paint(self):
        c, T = self.canvas, self.bar.T
        c.delete(self.tag)
        if not self.visible:
            return
        y, h = self.y_mid, 22
        fill = None
        if self.kind == "accent":
            fill = T["accent_act"] if self.hover else T["accent"]
        elif self.hover and self.state != "disabled":
            fill = "#c0392b" if self.kind == "close" else T["btn"]
        if fill:
            c.create_polygon(_round_pts(self.x0, y - h / 2, self.x0 + self.w, y + h / 2, 6), smooth=True,
                             fill=fill, outline=fill, tags=(self.tag,))
        if self.draw:
            self.draw(self)
        elif self.kind == "grip":                         # poignee pour deplacer (fond transparent)
            c.create_text(self.x0 + self.w / 2 + 1, y + 1, text=self.text, fill="#000000", font=self.font, tags=(self.tag,))
            c.create_text(self.x0 + self.w / 2, y, text=self.text, fill="#e6e6e6", font=self.font, tags=(self.tag,))
        else:
            if self.kind == "accent":
                fg = T["accent_fg"]
            elif self.kind == "close" and self.hover:
                fg = "white"
            elif self.state == "disabled":
                fg = T["status"]
            else:
                fg = T["fg"] if self.hover else T["btn_fg"]
            if getattr(self.bar, "clear", False) and not fill:   # fond transparent : texte clair + ombre noire
                fg = "#f2f2f2"
                c.create_text(self.x0 + self.w / 2 + 1, y + 1, text=self.text, fill="#000000", font=self.font,
                              tags=(self.tag,))
            c.create_text(self.x0 + self.w / 2, y, text=self.text, fill=fg, font=self.font, tags=(self.tag,))


def _round_pts(x1, y1, x2, y2, r):
    """Points d'un rectangle aux coins arrondis (polygone lisse)."""
    return [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]


class HeaderBar(tk.Canvas):
    """Barre du haut : fond decore (aurore + etoiles ou rose des vents) et boutons poses dessus."""
    H = 30

    def __init__(self, master, T, motif="stars", clear=False):
        tk.Canvas.__init__(self, master, height=self.H, bg=WIN_HOLE if clear else T["bar"], highlightthickness=0, bd=0)
        self.T, self.motif, self.clear = T, motif, clear
        self.items = []                          # boutons, image et texte, dans l'ordre
        self._status = ""
        self._bg_w = None
        self._press_btn = None
        self._drag = None
        self.bind("<Configure>", lambda e: self.layout())
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", lambda e: self._set_hover(None))
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_move)
        self.bind("<ButtonRelease-1>", self._on_release)

    # --- contenu ---
    def add_button(self, text, command, side="left", kind="ghost", font=("Segoe UI", 9), pad=9, width=None,
                   visible=True, draw=None):
        b = HButton(self, text, command, side, kind, font, pad, width, visible, draw)
        self.items.append(b)
        self.layout()
        return b

    def add_image(self, img):
        b = HButton(self, "", None, "left", "image", None, 0, img.width(), True,
                    lambda bt: self.create_image(bt.x0, bt.y_mid, image=img, anchor="w", tags=(bt.tag,)))
        b.state = "disabled"
        self.items.append(b)

    def add_label(self, text, fg):
        f = ("Segoe UI", 9, "bold")
        b = HButton(self, text, None, "left", "label", f, 4, None, True,
                    lambda bt: self.create_text(bt.x0 + bt.w / 2, bt.y_mid, text=bt.text, fill=fg, font=f,
                                                tags=(bt.tag,)))
        b.state = "disabled"
        self.items.append(b)

    def set_status(self, text):
        self._status = text or ""
        self._paint_status()

    def on_drag(self, press, move, release):
        self._drag = (press, move, release)

    # --- mise en place ---
    def layout(self):
        w = self.winfo_width()
        if w <= 1:
            return
        self._paint_bg(w)
        x = 8
        for b in self.items:
            if b.side == "left" and b.visible:
                b.w = b.width()
                b.x0 = x
                x += b.w + 2
        self._left_end = x
        xr = w - 8
        for b in self.items:
            if b.side == "right" and b.visible:
                b.w = b.width()
                xr -= b.w
                b.x0 = xr
                xr -= 2
        self._right_start = xr
        for b in self.items:
            b.paint()
        self._paint_status()

    def _paint_status(self):
        self.delete("status")
        if self.clear:                           # fond transparent : pas de texte d'etat
            return
        room = getattr(self, "_right_start", 0) - getattr(self, "_left_end", 0) - 14
        full = self._status
        if room < 20 or not full:
            return
        f = tkfont.Font(font=("Segoe UI", 8))
        txt = full
        if f.measure(txt) > room:                # "OK · 12 msg" quand la place manque
            m = re.search(r"OK\D*?(\d+)", full)
            txt = ("OK · %s msg" % m.group(1)) if m else full
            while len(txt) > 2 and f.measure(txt + "…") > room:
                txt = txt[:-1]
            if txt != full and not txt.endswith("msg"):
                txt = txt.rstrip() + "…"
        self.create_text(self._right_start - 6, self.H // 2, text=txt, anchor="e", fill=self.T["status"],
                         font=f, tags=("status",))

    def _paint_bg(self, w):
        if self._bg_w == w:
            return
        self._bg_w = w
        self.delete("bg")
        if self.clear:                           # fond transparent : pas de decor
            return
        T = self.T
        if getattr(self, "_aur", None) is None:
            self._aur = _aurora_image(T, self.H, compass=(self.motif == "compass"))
        self.create_image(0, 0, image=self._aur, anchor="nw", tags=("bg",))
        BAR, light = T["bar"], bool(T["colors"])
        if self.motif == "compass":
            _draw_compass(self, w - 92, self.H // 2 + 4, 36, _mix(T["accent"], BAR, 0.3 if light else 0.26),
                          _mix(T["accent"], BAR, 0.16 if light else 0.13))
        else:                                    # petites etoiles, toujours aux memes places
            rnd = random.Random(7)
            for _i in range(max(8, w // 11)):
                x, y = rnd.uniform(0, w), rnd.uniform(2, self.H - 3)
                k = rnd.uniform(0.45, 0.95) * (1.0 - y / self.H * 0.5)     # etoiles claires, plus vives en haut
                s = 1.2 if rnd.random() < 0.15 else 0.6
                c = _mix(T["fg"], BAR, k)
                self.create_oval(x - s, y - s, x + s, y + s, fill=c, outline=c, tags=("bg",))
        self.tag_lower("bg")

    # --- souris ---
    def _btn_at(self, x):
        for b in self.items:
            if b.visible and b.command and b.state != "disabled" and b.x0 <= x <= b.x0 + b.w:
                return b
        return None

    def _set_hover(self, b):
        for it in self.items:
            on = it is b
            if it.hover != on:
                it.hover = on
                it.paint()
        self.config(cursor="hand2" if b else "")

    def _grip_at(self, x):
        for b in self.items:
            if b.visible and b.kind == "grip" and b.x0 <= x <= b.x0 + b.w:
                return b
        return None

    def _on_motion(self, e):
        if self._press_btn is None:
            b = self._btn_at(e.x)
            self._set_hover(b)
            if b is None and self._grip_at(e.x):
                self.config(cursor="fleur")

    def _on_press(self, e):
        self._press_btn = self._btn_at(e.x)
        if self._press_btn is None and self._drag:     # (fond transparent : seule la poignee recoit le clic)
            self._drag[0](e)

    def _on_move(self, e):
        if self._press_btn is None and self._drag:
            self._drag[1](e)

    def _on_release(self, e):
        b, self._press_btn = self._press_btn, None
        if b is not None:
            if self._btn_at(e.x) is b:
                b.invoke()
        elif self._drag:
            self._drag[2](e)


def _aurora_image(T, H, compass=False):
    """Fond de la barre : la couleur de la barre + voiles d'aurore (accent -> couleur des traductions)
    qui s'eteignent vers le bas. Calcule a mi-taille puis agrandi (rapide)."""
    BAR, a1, a2 = T["bar"], T["accent"], T["trans"]
    light = bool(T["colors"])
    top = (0.35 if light else 0.5) if compass else (0.5 if light else 0.85)
    W, h = 960, max(2, H // 2)
    img = tk.PhotoImage(width=W, height=h)
    cols = []
    for x in range(W):
        f = x / float(W - 1)
        wave = (0.4 + 0.6 * (0.5 + 0.5 * math.sin(f * math.pi * 5.0 + 1.0))) \
            * (0.72 + 0.28 * math.sin(x * 0.11) * math.sin(x * 0.037 + 1.3))     # voiles + douces stries
        cols.append((_mix(a2, a1, 0.5 + 0.5 * math.sin(f * math.pi * 3.0)), wave,
                     0.45 + 0.55 * (0.5 + 0.5 * math.sin(f * math.pi * 4.3 + 0.4))))
    rows = []
    for y in range(h):
        fy = (y + 0.5) / float(h)
        rows.append("{" + " ".join(_mix(c, BAR, top * wv * max(0.0, 1.0 - fy / hg) ** 1.3)
                                   for c, wv, hg in cols) + "}")
    img.put(" ".join(rows))
    return img.zoom(2, 2)


def _draw_compass(c, cx, cy, R, line, fill):
    """Rose des vents (cercles, graduations, etoile a 8 branches), en traits fins et discrets."""
    for r in (R, R * 0.8):
        c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=line, width=1, tags=("bg",))
    for i in range(36):
        a = math.radians(i * 10)
        r1 = R * (0.88 if i % 9 else 0.8)
        c.create_line(cx + math.cos(a) * r1, cy + math.sin(a) * r1, cx + math.cos(a) * R, cy + math.sin(a) * R,
                      fill=line, tags=("bg",))
    for i in range(8):
        a = math.radians(i * 45 - 90)
        L = R * (0.98 if i % 2 == 0 else 0.55)
        wa = math.radians(i * 45 - 90 + 90)
        wd = R * 0.1
        tip = (cx + math.cos(a) * L, cy + math.sin(a) * L)
        s1 = (cx + math.cos(wa) * wd, cy + math.sin(wa) * wd)
        s2 = (cx - math.cos(wa) * wd, cy - math.sin(wa) * wd)
        c.create_polygon(cx, cy, s1[0], s1[1], tip[0], tip[1], fill=fill, outline=line, tags=("bg",))
        c.create_polygon(cx, cy, s2[0], s2[1], tip[0], tip[1], fill="", outline=line, tags=("bg",))
    c.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, outline=line, fill=fill, tags=("bg",))


# ---- Projet "Fond" (a part, pas dans la 2.0.6) : tchat dessine sur un canevas, avec une image de fond ----
# Le tk.Text reste le "cerveau" (texte, tags, pieces cachees, numeros de ligne) mais n'est plus affiche :
# ChatCanvas le lit et dessine seulement les lignes visibles, par-dessus un fond dessine par le programme.
# Reglage "chat_bg" (Reglages -> Fenetre). Desactive, ou si probleme : l'ancien tk.Text est affiche.
FOND_VERSION = ""   # vide : version normale (le nom "Fond" ne servait qu'a la version de test)


CHAT_STYLE = {
    # lueurs : (x, y, rayon (part de la fenetre), couleur ou cle du theme, force)
    # motif : trait fin propre au theme ; part : particules ; topo : lignes de niveau (carte topographique)
    "Sombre": dict(glows=[(0.92, 0.05, 0.65, "accent", 0.30), (0.05, 1.0, 0.55, "trans", 0.14)],
                   part="stars", topo=0.07),
    "Ombre": dict(glows=[(0.85, -0.1, 0.75, "fg", 0.07), (0.0, 1.1, 0.6, "fg", 0.04)], part="stars", topo=0.06),
    "Beacon": dict(glows=[(0.95, -0.05, 0.60, "accent", 0.10), (0.0, 1.1, 0.5, "trans", 0.06)],
                   part="stars", topo=0.05),                  # contraste fort : decor tres leger
    "Aurora": dict(glows=[(0.15, -0.05, 0.70, "accent", 0.30), (0.90, 0.25, 0.60, "#7a5cff", 0.24),
                          (0.55, 1.1, 0.55, "trans", 0.10)], part="stars", topo=0.06, motif="ribbons"),
    "Alliance": dict(glows=[(0.85, 0.45, 0.60, "accent", 0.18), (0.05, -0.05, 0.55, "trans", 0.16)],
                     part="stars", topo=0.06, motif="shield"),
    "Horde": dict(glows=[(0.85, 0.55, 0.60, "accent", 0.32), (0.0, 1.05, 0.55, "#ff7a2a", 0.14)],
                  part="embers", topo=0.06, motif="banner"),
    "Waymark": dict(glows=[(0.90, 0.85, 0.65, "accent", 0.26), (0.05, 0.0, 0.5, "name", 0.10)],
                    part=None, topo=0.10, motif="compass"),
    "Vellum": dict(glows=[(0.95, 0.0, 0.70, "accent", 0.10), (0.0, 1.0, 0.6, "#e8c070", 0.18)],
                   part=None, topo=0.10, motif="compass"),
    "Druide": dict(glows=[(0.95, 0.95, 0.65, "accent", 0.34), (0.05, 0.05, 0.50, "trans", 0.12)],
                   part="fireflies", topo=0.08, motif="leaves"),
    "Clair de lune": dict(glows=[(0.82, 0.22, 0.42, "fg", 0.16), (0.0, 1.0, 0.6, "accent", 0.18)],
                          part="stars", topo=0.06, motif="moon"),
    "Sables": dict(glows=[(0.80, 0.30, 0.55, "accent", 0.30), (0.0, 1.0, 0.65, "name", 0.12)],
                   part=None, topo=0.12, motif="sun"),
    "Arcane": dict(glows=[(0.75, 0.50, 0.55, "accent", 0.32), (0.05, 0.05, 0.50, "trans", 0.12)],
                   part="stars", topo=0.05, motif="runes"),
}


def chat_motif(theme):
    """Style du fond du tchat (nom du theme ; Sombre si inconnu)."""
    return theme if theme in CHAT_STYLE else "Sombre"


def _rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def chat_bg_image(T, W, H, theme, k=3):
    """Fond moderne : couleur du theme + grandes lueurs douces (degrades) + leger vignettage + grain fin
    (evite les "marches" dans les degrades). Calcule en petit puis agrandi."""
    st = CHAT_STYLE.get(theme, CHAT_STYLE["Sombre"])
    light = bool(T["colors"])
    w, h = max(2, W // k + 1), max(2, H // k + 1)
    br, bgc, bb = _rgb(T["bg"])
    size = float(max(w, h))
    glows = []
    for gx, gy, gr, c, f in st["glows"]:
        col = _rgb(T[c] if c in T else c)
        glows.append((gx * w, gy * h, (gr * size) ** 2, col, f * (0.7 if light else 1.0)))
    edge = (0, 0, 0) if not light else (120, 90, 40)
    vig = 0.10 if light else 0.28
    rnd = random.Random(5)
    rows = []
    for y in range(h):
        fy = (y / float(h - 1)) * 2 - 1
        row = []
        for x in range(w):
            r, g, b = br, bgc, bb
            for cx, cy, r2, (cr, cg, cb), f in glows:
                d2 = (x - cx) ** 2 + (y - cy) ** 2
                if d2 < r2 * 4:
                    a = f * math.exp(-d2 / r2 * 1.6)
                    r, g, b = r + (cr - r) * a, g + (cg - g) * a, b + (cb - b) * a
            fx = (x / float(w - 1)) * 2 - 1
            v = vig * min(1.0, (fx * fx + fy * fy) / 2.0) ** 1.5
            r, g, b = r + (edge[0] - r) * v, g + (edge[1] - g) * v, b + (edge[2] - b) * v
            n = rnd.uniform(-1.6, 1.6)                       # grain
            row.append("#%02x%02x%02x" % (max(0, min(255, int(r + n))), max(0, min(255, int(g + n))),
                                          max(0, min(255, int(b + n)))))
        rows.append("{" + " ".join(row) + "}")
    img = tk.PhotoImage(width=w, height=h)
    img.put(" ".join(rows))
    return img.zoom(k, k)


def chat_bg_at(T, W, H, theme):
    """-> fonction (x, y) -> couleur (r, g, b) du fond a cet endroit (lueurs + vignettage, sans grain) :
    sert a donner aux traits une couleur toujours un peu plus claire que le fond qui est dessous."""
    st = CHAT_STYLE.get(theme, CHAT_STYLE["Sombre"])
    light = bool(T["colors"])
    base = _rgb(T["bg"])
    size = float(max(W, H))
    glows = [(gx * W, gy * H, (gr * size) ** 2, _rgb(T[c] if c in T else c), f * (0.7 if light else 1.0))
             for gx, gy, gr, c, f in st["glows"]]
    edge = (0, 0, 0) if not light else (120, 90, 40)
    vig = 0.10 if light else 0.28

    def at(x, y):
        r, g, b = base
        for cx, cy, r2, (cr, cg, cb), f in glows:
            a = f * math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / r2 * 1.6)
            r, g, b = r + (cr - r) * a, g + (cg - g) * a, b + (cb - b) * a
        fx, fy = (x / float(max(1, W - 1))) * 2 - 1, (y / float(max(1, H - 1))) * 2 - 1
        v = vig * min(1.0, (fx * fx + fy * fy) / 2.0) ** 1.5
        return r + (edge[0] - r) * v, g + (edge[1] - g) * v, b + (edge[2] - b) * v
    return at


def _over(at, color, a):
    """Couleur du trait : `color` posee a `a` sur le fond local, renvoyee par at(x, y) -> fonction (x, y)."""
    cr, cg, cb = _rgb(color)
    cache = {}

    def f(x, y):
        key = (int(x) // 24, int(y) // 24)
        v = cache.get(key)
        if v is None:
            r, g, b = at(key[0] * 24 + 12, key[1] * 24 + 12)
            v = cache[key] = "#%02x%02x%02x" % (int(r + (cr - r) * a), int(g + (cg - g) * a), int(b + (cb - b) * a))
        return v
    return f


def _topo_lines(c, W, H, color, strong, seed):
    """Lignes de niveau d'un relief invente (style carte topographique), en traits fins."""
    rnd = random.Random(seed)
    waves = [(rnd.uniform(0.6, 1.0), rnd.uniform(0.004, 0.011), rnd.uniform(0.004, 0.011), rnd.uniform(0, 6.3))
             for _i in range(4)]
    step = 9
    nx, ny = W // step + 2, H // step + 2

    def f(x, y):
        return sum(a * math.sin(kx * x + p) * math.cos(ky * y - p * 0.7) for a, kx, ky, p in waves) \
            + 0.5 * math.sin((x + y) * 0.006 + seed)
    grid = [[f(i * step, j * step) for i in range(nx)] for j in range(ny)]
    levels = [-1.6 + 0.32 * i for i in range(11)]
    for li, lv in enumerate(levels):
        fill = strong if li % 4 == 0 else color           # fonctions (x, y) -> couleur
        for j in range(ny - 1):
            row0, row1 = grid[j], grid[j + 1]
            y0 = j * step
            for i in range(nx - 1):
                a, b, cc, d = row0[i], row0[i + 1], row1[i + 1], row1[i]
                idx = (a > lv) | ((b > lv) << 1) | ((cc > lv) << 2) | ((d > lv) << 3)
                if idx == 0 or idx == 15:
                    continue
                x0 = i * step
                pts = []
                if (a > lv) != (b > lv):
                    pts.append((x0 + step * (lv - a) / (b - a), y0))
                if (b > lv) != (cc > lv):
                    pts.append((x0 + step, y0 + step * (lv - b) / (cc - b)))
                if (cc > lv) != (d > lv):
                    pts.append((x0 + step * (lv - d) / (cc - d), y0 + step))
                if (d > lv) != (a > lv):
                    pts.append((x0, y0 + step * (lv - a) / (d - a)))
                for p in range(0, len(pts) - 1, 2):
                    c.create_line(pts[p][0], pts[p][1], pts[p + 1][0], pts[p + 1][1],
                                  fill=fill(x0 + step / 2.0, y0 + step / 2.0), tags=("bg",))


def chat_scene(c, T, W, H, theme):
    """Decor en traits fins par-dessus les degrades : lignes de niveau, particules et motif du theme.
    Tout est invente et dessine par le programme (aucune image ni logo)."""
    st = CHAT_STYLE.get(theme, CHAT_STYLE["Sombre"])
    bg = T["bg"]
    light = bool(T["colors"])
    acc, fg, tr = T["accent"], T["fg"], T["trans"]
    rnd = random.Random(7)

    def col(c1, a):
        return _mix(c1, bg, a * (0.8 if light else 1.0))
    if st.get("topo"):
        a = st["topo"]
        # couleur des traits calculee sur le fond local : toujours un peu plus claire (jamais de traits noirs)
        at = chat_bg_at(T, W, H, theme)
        lc = "#7a5a20" if light else tr
        _topo_lines(c, W, H, _over(at, lc, a * 1.1), _over(at, lc, a * 1.9),
                    sum(map(ord, theme)) % 97)
    motif = st.get("motif")
    R = min(W, H)
    if motif == "compass":
        rr = max(40, R * 0.42)
        _draw_compass(c, W - rr * 0.80, H - rr * 0.75, rr, col(acc, 0.24 if light else 0.20), col(acc, 0.07))
    elif motif in ("shield", "banner"):
        # embleme du traducteur, en traits fins (contour seulement) : moderne et discret
        eh = min(H * 0.84, W * 0.60)
        sc = eh / 96.0
        ox, oy = W - 84 * sc - W * 0.05, (H - eh) / 2.0
        line = col(acc if motif == "banner" else "#d4ad3a", 0.30)
        for k, (pts, _cc) in enumerate(EMBLEMS[motif]):
            p = []
            for i in range(0, len(pts), 2):
                p += [ox + pts[i] * sc, oy + pts[i + 1] * sc]
            c.create_polygon(p, outline=line, fill="", width=1.4 if k < 2 else 1, tags=("bg",))
    elif motif == "runes":
        rr = R * 0.40
        cx, cy = W * 0.75, H * 0.52
        line = col(tr, 0.24)
        for r in (rr, rr * 0.88, rr * 0.55, rr * 0.30):
            c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=line, tags=("bg",))
        for rot in (-90, -30):
            pts = []
            for i in range(3):
                a = math.radians(rot + i * 120)
                pts += [cx + math.cos(a) * rr * 0.88, cy + math.sin(a) * rr * 0.88]
            c.create_polygon(pts, outline=line, fill="", tags=("bg",))
        for i in range(24):
            a = math.radians(i * 15)
            r1 = rr * (0.90 if i % 3 else 0.94)
            c.create_line(cx + math.cos(a) * r1, cy + math.sin(a) * r1, cx + math.cos(a) * rr * 0.98,
                          cy + math.sin(a) * rr * 0.98, fill=line, tags=("bg",))
    elif motif == "moon":
        rr = R * 0.15
        cx, cy = W * 0.82, H * 0.22
        pts = []                                          # croissant : arc exterieur puis arc interieur
        for i in range(25):
            a = math.radians(-110 + 220 * i / 24.0)
            pts += [cx + math.cos(a) * rr, cy + math.sin(a) * rr]
        ix, ir = cx + rr * 0.45, rr * 0.86
        for i in range(25):
            a = math.radians(110 - 220 * i / 24.0)
            pts += [ix + math.cos(a + math.pi) * ir * -1, cy + math.sin(a + math.pi) * ir * -1]
        c.create_polygon([cx * 2 - v if k % 2 == 0 else v for k, v in enumerate(pts)], fill=col(fg, 0.34),
                         outline="", smooth=True, tags=("bg",))
        for i in range(3):
            r = rr * (1.5 + i * 0.45)
            c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=col(fg, 0.09 - i * 0.02), tags=("bg",))
    elif motif == "sun":
        rr = R * 0.16
        cx, cy = W * 0.80, H * 0.30
        for i in range(4):
            r = rr * (1.0 + i * 0.45)
            c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=col(acc, 0.30 - i * 0.06), tags=("bg",))
        for i in range(36):
            a = math.radians(i * 10)
            c.create_line(cx + math.cos(a) * rr * 2.6, cy + math.sin(a) * rr * 2.6, cx + math.cos(a) * rr * 3.0,
                          cy + math.sin(a) * rr * 3.0, fill=col(acc, 0.16), tags=("bg",))
    elif motif == "crystal":
        rr = R * 0.30
        cx, cy = W * 0.80, H * 0.40
        line = col(tr, 0.24)
        for i in range(6):
            a = math.radians(i * 60 - 90)
            ex, ey = cx + math.cos(a) * rr, cy + math.sin(a) * rr
            c.create_line(cx, cy, ex, ey, fill=line, tags=("bg",))
            for t in (0.45, 0.72):
                bx, by = cx + math.cos(a) * rr * t, cy + math.sin(a) * rr * t
                for s in (-1, 1):
                    b = a + s * math.radians(40)
                    L2 = rr * (0.24 if t < 0.5 else 0.16)
                    c.create_line(bx, by, bx + math.cos(b) * L2, by + math.sin(b) * L2, fill=line, tags=("bg",))
        pts = []
        for i in range(6):
            a = math.radians(i * 60 - 90)
            pts += [cx + math.cos(a) * rr * 0.22, cy + math.sin(a) * rr * 0.22]
        c.create_polygon(pts, outline=line, fill="", tags=("bg",))
    elif motif == "leaves":
        line = col(acc, 0.40)
        for _i in range(7):                               # feuilles en traits fins, en bas a droite
            cx, cy = W * rnd.uniform(0.55, 1.0), H * rnd.uniform(0.45, 1.0)
            L2, a = R * rnd.uniform(0.10, 0.18), math.radians(rnd.uniform(-150, -30))
            tx, ty = cx + math.cos(a) * L2, cy + math.sin(a) * L2
            nx, ny = -math.sin(a) * L2 * 0.32, math.cos(a) * L2 * 0.32
            mx, my = (cx + tx) / 2, (cy + ty) / 2
            c.create_polygon(cx, cy, mx + nx, my + ny, tx, ty, mx - nx, my - ny, outline=line, fill="",
                             smooth=True, tags=("bg",))
            c.create_line(cx, cy, tx, ty, fill=line, tags=("bg",))
    elif motif == "ribbons":
        for k, (yy, amp, cc) in enumerate(((0.18, 0.10, acc), (0.28, 0.08, "#7a5cff"), (0.36, 0.06, tr))):
            pts = []
            for i in range(41):
                x = W * i / 40.0
                pts += [x, H * yy + H * amp * math.sin(i * 0.32 + k * 1.3)]
            c.create_line(pts, fill=col(cc, 0.34), width=1, smooth=True, tags=("bg",))
            c.create_line([p + (6 if j % 2 else 0) for j, p in enumerate(pts)], fill=col(cc, 0.18), width=1,
                          smooth=True, tags=("bg",))
    part = st.get("part")
    at = chat_bg_at(T, W, H, theme)

    def col(c1, a, x=None, y=None):              # particules : posees sur le fond local
        if x is None:
            return _mix(c1, bg, a * (0.8 if light else 1.0))
        return _over(at, c1, min(1.0, a * (0.8 if light else 1.0)))(x, y)
    if part == "stars":
        for _i in range(max(14, W * H // 2600)):
            x, y = rnd.uniform(0, W), rnd.uniform(0, H)
            s = 1.1 if rnd.random() < 0.12 else 0.6
            cc = col(fg, rnd.uniform(0.14, 0.40) * (1.0 - 0.4 * y / max(1, H)), x, y)
            c.create_oval(x - s, y - s, x + s, y + s, fill=cc, outline=cc, tags=("bg",))
    elif part in ("embers", "fireflies"):
        base = "#ffa040" if part == "embers" else tr
        for _i in range(max(14, W // 14)):
            x, y = rnd.uniform(0, W), rnd.uniform(H * 0.2, H)
            s = rnd.uniform(0.7, 1.6)
            a = rnd.uniform(0.40, 0.80) * (0.5 + 0.5 * y / H)    # points lumineux (jamais plus sombres que le fond)
            c.create_oval(x - s, y - s, x + s, y + s, fill=col(base, a, x, y), outline="", tags=("bg",))
    elif part == "snow":
        for _i in range(max(16, W * H // 3500)):
            x, y, s = rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(0.6, 1.5)
            cc = col(fg, rnd.uniform(0.12, 0.32), x, y)
            c.create_oval(x - s, y - s, x + s, y + s, fill=cc, outline="", tags=("bg",))


# ---- "Mon image de fond" : image choisie par le joueur sur son PC (le programme n'en fournit aucune) ----
BG_DIR = os.path.join(DATA_DIR, "fond")
BG_MODES = ("remplir", "entiere", "etirer")   # cadrage : couvrir (bords coupes), image entiere, etiree
_BG_PS = r"""
Add-Type -AssemblyName System.Drawing
$src = [System.Drawing.Image]::FromFile($env:WT_SRC)
$W = [int]$env:WT_W; $H = [int]$env:WT_H; $mode = $env:WT_MODE
$veil = [System.Drawing.Color]::FromArgb(255, [int]$env:WT_R, [int]$env:WT_G, [int]$env:WT_B)
$bmp = New-Object System.Drawing.Bitmap($W, $H)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
$g.Clear($veil)
$iw = [double]$src.Width; $ih = [double]$src.Height
if ($mode -eq "etirer") {
  $g.DrawImage($src, (New-Object System.Drawing.Rectangle(0, 0, $W, $H)))
} elseif ($mode -eq "entiere") {
  $k = [math]::Min($W / $iw, $H / $ih); $dw = [int]($iw * $k); $dh = [int]($ih * $k)
  $g.DrawImage($src, (New-Object System.Drawing.Rectangle([int](($W - $dw) / 2), [int](($H - $dh) / 2), $dw, $dh)))
} else {
  $k = [math]::Max($W / $iw, $H / $ih); $sw = $W / $k; $sh = $H / $k
  $sr = New-Object System.Drawing.RectangleF([single](($iw - $sw) / 2), [single](($ih - $sh) / 2), [single]$sw, [single]$sh)
  $g.DrawImage($src, (New-Object System.Drawing.RectangleF(0, 0, $W, $H)), $sr, [System.Drawing.GraphicsUnit]::Pixel)
}
$br = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb([int]$env:WT_A, $veil))
$g.FillRectangle($br, 0, 0, $W, $H)
$g.Dispose()
$bmp.Save($env:WT_OUT, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
$src.Dispose()
"""


def prepare_bg(src, out, W, H, veil, alpha, mode="remplir"):
    """Image du joueur -> PNG exactement a la taille du tchat (W x H), en bonne qualite, cadree selon
    `mode` (remplir / entiere / etirer), avec un voile `veil` (couleur du fond du theme) a `alpha` %.
    Pillow si present, sinon l'outil d'images de Windows (PowerShell, rien a installer). True si reussi."""
    tmp = out + ".tmp"
    r, g, b = _rgb(veil)
    try:
        from PIL import Image  # noqa
    except ImportError:
        Image = None
    try:
        if Image is not None:
            im = Image.open(src).convert("RGBA")              # garde la transparence (logos PNG)
            iw, ih = im.size
            canvas = Image.new("RGBA", (W, H), (r, g, b, 255))
            if mode == "etirer":
                canvas.alpha_composite(im.resize((W, H), Image.LANCZOS))
            elif mode == "entiere":
                k = min(W / float(iw), H / float(ih))
                dw, dh = max(1, int(iw * k)), max(1, int(ih * k))
                canvas.alpha_composite(im.resize((dw, dh), Image.LANCZOS), ((W - dw) // 2, (H - dh) // 2))
            else:
                k = max(W / float(iw), H / float(ih))
                sw, sh = W / k, H / k
                box = (max(0.0, (iw - sw) / 2), max(0.0, (ih - sh) / 2),     # (arrondis : jamais negatif,
                       min(float(iw), (iw + sw) / 2), min(float(ih), (ih + sh) / 2))  # ni plus grand que l'image)
                canvas.alpha_composite(im.resize((W, H), Image.LANCZOS, box=box))
            canvas = canvas.convert("RGB")
            if alpha:
                canvas = Image.blend(canvas, Image.new("RGB", (W, H), (r, g, b)), alpha / 100.0)
            canvas.save(tmp, "PNG")
        elif os.name == "nt":
            env = dict(os.environ, WT_SRC=src, WT_OUT=tmp, WT_W=str(W), WT_H=str(H), WT_MODE=mode,
                       WT_A=str(int(alpha * 255 / 100)), WT_R=str(r), WT_G=str(g), WT_B=str(b))
            # stdin ferme : PowerShell ne doit jamais rester bloque a attendre une saisie
            subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                            "-Command", _BG_PS], env=env, timeout=30, capture_output=True,
                           stdin=subprocess.DEVNULL, creationflags=0x08000000)
        else:
            return False
        if not os.path.exists(tmp) or os.path.getsize(tmp) < 100:
            return False
        os.replace(tmp, out)
        return True
    except Exception:  # noqa
        log_error("image de fond (preparation)")
        try:
            os.remove(tmp)
        except OSError:
            pass
        return False


def logo_cutout(raw, out, bar_color, n, px):
    """Detourage du logo : `raw` (n x n, transparent = magenta) -> `out` (px x px) sur la couleur de la barre.
    Fond retire : le magenta, et la couleur du bord si le bord est presque tout d'une couleur (fond blanc
    d'un JPG...) : on la "remplit" depuis les bords, sans toucher l'interieur du logo. Puis reduction par
    moyenne de blocs (contours lisses). Petite image : rapide, meme en Python pur."""
    img = tk.PhotoImage(file=raw)
    w, h = img.width(), img.height()
    pix = [[tuple(img.get(x, y)[:3]) for x in range(w)] for y in range(h)]

    def far(a, b, t):
        return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2]) > t
    border = [pix[0][x] for x in range(w)] + [pix[h - 1][x] for x in range(w)] + \
        [pix[y][0] for y in range(h)] + [pix[y][w - 1] for y in range(h)]
    cand = [c for c in border if far(c, (255, 0, 255), 60)]
    bgc = None
    if cand:
        q = {}
        for c in cand:
            k = (c[0] // 16, c[1] // 16, c[2] // 16)
            q[k] = q.get(k, 0) + 1
        k, cnt = max(q.items(), key=lambda kv: kv[1])
        if cnt >= 0.6 * len(cand):                    # bord presque uni : c'est un fond
            same = [c for c in cand if (c[0] // 16, c[1] // 16, c[2] // 16) == k]
            bgc = tuple(sum(v[i] for v in same) // len(same) for i in range(3))
    clear = [[not far(pix[y][x], (255, 0, 255), 60) for x in range(w)] for y in range(h)]
    if bgc is not None:                               # remplissage depuis les bords
        stack = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
        seen = set()
        while stack:
            x, y = stack.pop()
            if (x, y) in seen or not (0 <= x < w and 0 <= y < h):
                continue
            seen.add((x, y))
            if clear[y][x] or not far(pix[y][x], bgc, 90):
                clear[y][x] = True
                stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    br = _rgb(bar_color)
    f = max(1, w // px)
    res = tk.PhotoImage(width=px, height=px)
    rows, empty = [], []
    for Y in range(px):
        row = []
        for X in range(px):
            acc, na, tot = [0, 0, 0], 0, 0
            for y in range(Y * f, min(h, Y * f + f)):
                for x in range(X * f, min(w, X * f + f)):
                    tot += 1
                    if not clear[y][x]:
                        c = pix[y][x]
                        acc[0] += c[0]; acc[1] += c[1]; acc[2] += c[2]
                        na += 1
            a = na / float(tot or 1)
            if not na:
                empty.append((X, Y))
            if na:
                c = [v / na for v in acc]
            else:
                c = br
            row.append("#%02x%02x%02x" % tuple(int(round(c[i] * a + br[i] * (1 - a))) for i in range(3)))
        rows.append("{" + " ".join(row) + "}")
    res.put(" ".join(rows))
    for X, Y in empty:                                # fond : vraiment transparent (pas de carre sur la barre)
        res.transparency_set(X, Y, True)
    res.write(out, format="png")


class ChatCanvas(tk.Canvas):
    """Tchat dessine sur un canevas (image de fond derriere le texte). Le texte et ses tags restent
    dans app.text (cache) : ici on ne fait que l'afficher, comme le ferait le tk.Text, ligne par ligne.
    Seules les lignes visibles sont dessinees ; la mise en page de chaque ligne est gardee en memoire."""
    PADX, PADY, SPACING1 = 2, 1, 3            # comme le tk.Text d'avant (padx=2, spacing1=3)

    def __init__(self, master, app):
        T = app.T
        # 2.0.8 : fond transparent -> le fond prend la couleur que Windows rend invisible
        self.clear = clear_ui(app.cfg)
        # 2.0.8 : effet du texte sur fond transparent (Reglages -> Fenetre)
        self.clear_style = str(app.cfg.get("text_effect", "ombre")) if self.clear else ""
        tk.Canvas.__init__(self, master, bg=WIN_HOLE if self.clear else T["bg"], highlightthickness=0, bd=0,
                           takefocus=0)
        self.app, self.T, self.text = app, T, app.text
        self.motif = chat_motif(app.cfg.get("theme", "Sombre"))
        self.top = 0                          # defilement, en pixels
        self.lay = {}                         # numero de ligne -> mise en page
        self.ys = []                          # haut de chaque ligne (index 0 = ligne 1)
        self.total = 0
        self.W = self.H = 0
        self._bg_size, self._bg_job, self._bg_img = None, None, None
        self._fonts, self._meas, self._styles = {}, {}, {}
        self._order = None
        self._follow = True                   # rester en bas (au lancement et tant qu'on y est)
        self.sel = None                       # selection : ("ligne.col", "ligne.col")
        self._anchor = None
        self._dragged = False
        self.scrollcmd = None
        self.failed = False
        self.bind("<Configure>", self._on_configure)
        self.bind("<MouseWheel>", self._on_wheel)
        self.bind("<Button-4>", lambda e: self.scroll_px(-3 * self._unit()))
        self.bind("<Button-5>", lambda e: self.scroll_px(3 * self._unit()))
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)

    # ---- outils -------------------------------------------------------------
    def _guard(self, fn, *a):
        """Une erreur de dessin ne doit jamais casser le tchat : on note et on repasse a l'ancien."""
        if self.failed:
            return None
        try:
            return fn(*a)
        except Exception:  # noqa
            self.failed = True
            log_error("tchat avec image de fond")
            try:
                self.app.chat_failed()
            except Exception:  # noqa
                pass
            return None

    def _font(self, spec):
        f = self._fonts.get(spec)
        if f is None:
            f = tkfont.Font(root=self, font=spec)
            m = f.metrics()
            self._fonts[spec] = f = (f, m["ascent"], m["descent"])
        return f

    def _ufont(self, spec):
        """Meme police, soulignee (lien Ko-fi) : le canevas ne souligne pas tout seul."""
        key = ("u", spec)
        f = self._fonts.get(key)
        if f is None:
            base = self._font(spec)[0]
            u = tkfont.Font(root=self, **dict(base.actual(), underline=1))
            m = u.metrics()
            self._fonts[key] = f = (u, m["ascent"], m["descent"])
        return f

    def _mw(self, spec, s):
        key = (spec, s)
        v = self._meas.get(key)
        if v is None:
            v = self._font(spec)[0].measure(s)
            if len(self._meas) > 20000:
                self._meas.clear()
            self._meas[key] = v
        return v

    def _unit(self):
        return self._font(str(self.text.cget("font")))[0].metrics("linespace") + self.SPACING1

    def _bool(self, v):
        if v in ("", None):
            return None
        try:
            return bool(self.text.tk.getboolean(v))
        except (tk.TclError, ValueError):
            return None

    def _style(self, tags):
        """Style d'un morceau de texte d'apres ses tags, avec la meme priorite que le tk.Text :
        le tag le plus haut qui fixe une valeur l'emporte."""
        key = frozenset(tags)
        st = self._styles.get(key)
        if st is not None:
            return st
        t = self.text
        if self._order is None:
            self._order = {n: i for i, n in enumerate(t.tag_names())}
        order = self._order
        ordered = sorted((g for g in tags if g != "sel"), key=lambda g: order.get(g, 1 << 20))
        st = {"fg": str(t.cget("fg")), "bg": "", "font": str(t.cget("font")), "elide": False,
              "lm1": 0, "lm2": 0, "lmc": "", "ul": False}
        for g in ordered:                     # du plus bas au plus haut : le plus haut ecrase
            v = str(t.tag_cget(g, "foreground"))
            if v:
                st["fg"] = v
            v = str(t.tag_cget(g, "background"))
            if v:
                st["bg"] = v
            v = str(t.tag_cget(g, "font"))
            if v:
                st["font"] = v
            e = self._bool(t.tag_cget(g, "elide"))
            if e is not None:
                st["elide"] = e
            for opt, k in (("lmargin1", "lm1"), ("lmargin2", "lm2")):
                v = str(t.tag_cget(g, opt))
                if v:
                    try:
                        st[k] = int(round(t.winfo_fpixels(v)))
                    except (tk.TclError, ValueError):
                        pass
            try:
                v = str(t.tag_cget(g, "lmargincolor"))
                if v:
                    st["lmc"] = v
            except tk.TclError:
                pass
            u = self._bool(t.tag_cget(g, "underline"))
            if u is not None:
                st["ul"] = u
        st["key"] = (st["fg"], st["font"], st["ul"], st["bg"])
        self._styles[key] = st
        return st

    def nlines(self):
        return int(self.text.index("end-1c").split(".")[0])

    # ---- mise en page --------------------------------------------------------
    def _pieces(self, L):
        """Morceaux de la ligne L : ("t", texte, col, style) / ("i", image, col, align, padx), + style du \\n."""
        t = self.text
        active = list(t.tag_names("%d.0" % L))
        out, nl_style = [], None
        for kind, val, idx in t.dump("%d.0" % L, "%d.0" % (L + 1), text=True, tag=True, image=True):
            col = int(idx.split(".")[1])
            if kind == "tagon":
                if val not in active:
                    active.append(val)
            elif kind == "tagoff":
                if val in active:
                    active.remove(val)
            elif kind == "text":
                st = self._style(active)
                if val.endswith("\n"):
                    nl_style = st
                    val = val[:-1]
                if val and not st["elide"]:
                    out.append(("t", val, col, st))
            elif kind == "image":
                st = self._style(active)
                if st["elide"]:
                    continue
                try:
                    img = str(t.image_cget(idx, "image"))
                    al = str(t.image_cget(idx, "align"))
                    px = int(t.image_cget(idx, "padx") or 0)
                except (tk.TclError, ValueError):
                    continue
                out.append(("i", img, col, al, px, st))
        return out, nl_style

    def _layout(self, L, width):
        pieces, nl_style = self._pieces(L)
        first = next((p[3] if p[0] == "t" else p[5] for p in pieces), nl_style)
        lm1 = first["lm1"] if first else 0
        lm2 = first["lm2"] if first else 0
        lmc = first["lmc"] if first else ""
        right = max(40, width)
        rows = []
        row_ = {"items": [], "x": lm1, "lm": lm1}
        for p in pieces:
            if p[0] == "i":
                try:
                    iw, ih = int(self.tk.call("image", "width", p[1])), int(self.tk.call("image", "height", p[1]))
                except tk.TclError:
                    continue
                w = iw + 2 * p[4]
                if row_["items"] and row_["x"] + w > right:
                    rows.append(row_)
                    row_ = {"items": [], "x": lm2, "lm": lm2}
                row_["items"].append(["i", row_["x"], w, p[1], p[3], p[4], iw, ih, p[2], p[2] + 1, p[5]])
                row_["x"] += w
                continue
            _k, s, col, st = p
            spec = st["font"]
            for m in re.finditer(r"\S+\s*|\s+", s):
                tok, c0 = m.group(0), col + m.start()
                w = self._mw(spec, tok)
                core = tok.rstrip()
                wc = self._mw(spec, core) if core != tok else w
                if row_["items"] and core and row_["x"] + wc > right:     # retour a la ligne avant ce mot
                    rows.append(row_)
                    row_ = {"items": [], "x": lm2, "lm": lm2}
                while core and row_["x"] + self._mw(spec, tok.rstrip()) > right and len(tok) > 1:
                    # mot plus long que la ligne (chinois, coreen, lien...) : coupe lettre par lettre
                    n = len(tok)
                    while n > 1 and row_["x"] + self._mw(spec, tok[:n]) > right:
                        n -= 1
                    self._put(row_, tok[:n], c0, st)
                    tok, c0 = tok[n:], c0 + n
                    rows.append(row_)
                    row_ = {"items": [], "x": lm2, "lm": lm2}
                    core = tok.rstrip()
                if tok:
                    self._put(row_, tok, c0, st)
        rows.append(row_)
        # hauteur de chaque rangee : plus grande police (ou image) de la rangee
        base = self._font(str(self.text.cget("font")))
        y = self.SPACING1
        for r in rows:
            asc, desc, hmax = base[1], base[2], 0
            for it in r["items"]:
                if it[0] == "t":
                    f = self._font(it[4]["font"])
                    asc, desc = max(asc, f[1]), max(desc, f[2])
                elif it[4] == "baseline":
                    asc = max(asc, it[7])
                else:
                    hmax = max(hmax, it[7])
            r["y"], r["asc"], r["h"] = y, asc, max(asc + desc, hmax)
            y += r["h"]
        return {"rows": rows, "h": y, "lmc": lmc, "nlbg": nl_style["bg"] if nl_style else "",
                "end": len(self.text.get("%d.0" % L, "%d.end" % L))}

    def _put(self, row, tok, c0, st):
        w = self._mw(st["font"], tok)
        items = row["items"]
        last = items[-1] if items else None
        if last and last[0] == "t" and last[4]["key"] == st["key"] and last[3] + len(last[5]) == c0 \
                and abs(last[1] + last[2] - row["x"]) < 1:
            last[5] += tok                       # meme style, a la suite : un seul morceau
            last[2] += w
        else:
            items.append(["t", row["x"], w, c0, st, tok])
        row["x"] += w

    def _ensure(self, upto=None):
        """Met en page les lignes qui ne le sont pas encore et recalcule leurs positions."""
        if self.W <= 1:
            return False
        n = self.nlines()
        width = self.W - 2 * self.PADX
        ys, y = [], self.PADY
        for L in range(1, n + 1):
            lay = self.lay.get(L)
            if lay is None:
                lay = self.lay[L] = self._layout(L, width)
            ys.append(y)
            y += lay["h"]
        self.ys, self.total = ys, y + self.PADY
        return True

    # ---- appele par l'application -------------------------------------------
    def changed(self, from_line, follow):
        """Nouveau message : refait la mise en page a partir de from_line, descend si on etait en bas."""
        for L in [k for k in self.lay if k >= from_line]:
            del self.lay[L]
        self._order = None
        if follow:
            self._follow = True
        self._guard(self._refresh)

    def invalidate(self, shift=0, to_end=False):
        """Tout est a refaire (couleurs, taille du texte, Effacer, lignes anciennes retirees)."""
        keep = self.at_bottom()
        self.lay.clear()
        self._styles.clear()
        self._order = None
        self.top = max(0, self.top - shift)
        self.sel = None
        if to_end or keep:
            self._follow = True
        self._guard(self._refresh)

    def restyle(self):
        self.invalidate()

    def height_of(self, a, b):
        """Hauteur (pixels) des lignes a .. b-1 (avant de les retirer du haut)."""
        if not self.ys:
            return 0
        a, b = max(1, a), min(len(self.ys), b)
        if b <= a:
            return 0
        end = self.ys[b - 1] if b - 1 < len(self.ys) else self.total
        return end - self.ys[a - 1]

    def at_bottom(self):
        if self._follow:
            return True
        return self.top + self.H >= self.total - 2

    def see_end(self):
        self._follow = True
        self._guard(self._refresh)

    def _refresh(self):
        if not self._ensure():
            return
        if self._follow:
            self.top = max(0, self.total - self.H)
        self.top = max(0, min(self.top, max(0, self.total - self.H)))
        self._draw()

    # ---- defilement ------------------------------------------------------------
    def yview(self, *args):
        if not args:
            if self.total <= 0:
                return (0.0, 1.0)
            return (self.top / float(self.total), min(1.0, (self.top + self.H) / float(self.total)))
        if args[0] == "moveto":
            self.set_top(float(args[1]) * self.total)
        elif args[0] == "scroll":
            n, what = int(args[1]), args[2]
            step = self.H - self._unit() if what.startswith("page") else self._unit()
            self.scroll_px(n * step)
        return None

    def set_top(self, y):
        mx = max(0, self.total - self.H)
        self.top = max(0, min(int(y), mx))
        self._follow = self.top >= mx - 1
        self._guard(self._draw)

    def scroll_px(self, d):
        self.set_top(self.top + d)

    def _on_wheel(self, e):
        steps = -e.delta / 120.0 if abs(e.delta) >= 120 else (-1 if e.delta > 0 else 1)
        self.scroll_px(int(steps * 3 * self._unit()))

    # ---- dessin --------------------------------------------------------------
    def _on_configure(self, e):
        w, h = e.width, e.height
        if w <= 1 or h <= 1:
            return
        width_changed = w != self.W
        keep_end = self.at_bottom()
        self.W, self.H = w, h
        if width_changed:
            if not self.ys:
                self.lay.clear()
            else:
                # pendant qu'on tire la fenetre : seulement les lignes visibles (rapide) ; tout le
                # reste du tchat quand on a lache (remettre en page 1000 lignes prend ~0,1 s)
                import bisect
                i = max(0, bisect.bisect_right(self.ys, self.top) - 1)
                j = bisect.bisect_right(self.ys, self.top + h + 200)
                if keep_end:
                    i, j = max(0, len(self.ys) - 80), len(self.ys)
                for L in range(i + 1, j + 1):
                    self.lay.pop(L, None)
                if getattr(self, "_lay_job", None):
                    self.after_cancel(self._lay_job)
                self._lay_job = self.after(150, self._relayout_all)
        if keep_end:
            self._follow = True
        self._guard(self._refresh)
        # fond : tout de suite la premiere fois, sinon quand on a fini de tirer la fenetre
        if self._bg_size is None:
            self._guard(self._paint_bg)
        else:
            if self._bg_job:
                self.after_cancel(self._bg_job)
            self._bg_job = self.after(150, lambda: self._guard(self._paint_bg))

    def _relayout_all(self):
        self._lay_job = None
        keep_end = self.at_bottom()
        self.lay.clear()
        if keep_end:
            self._follow = True
        self._guard(self._refresh)

    def _paint_bg(self):
        self._bg_job = None
        W, H = self.W, self.H
        if (W, H) == self._bg_size or W <= 1:
            return
        self._bg_size = (W, H)
        self.delete("bg")
        T = self.T
        if self.clear:                                           # fond transparent : rien a dessiner
            return
        img = self._custom_bg(W, H)
        if img is not None:                                      # image choisie par le joueur
            self._bg_img = img
            self.create_image(W // 2, H // 2, image=img, anchor="center", tags=("bg",))
            self.tag_lower("bg")
            return
        self._bg_img = chat_bg_image(T, W, H, self.motif)         # degrades doux aux couleurs du theme
        self.create_image(0, 0, image=self._bg_img, anchor="nw", tags=("bg",))
        chat_scene(self, T, W, H, self.motif)
        self.tag_lower("bg")

    def _custom_bg(self, W, H):
        """Image du joueur, preparee a la taille exacte du tchat (arrondie a 8 px), cadree et voilee aux
        couleurs du theme. Preparation en arriere-plan (~1 s) : en attendant, l'image d'avant reste
        affichee (ou le fond dessine la toute premiere fois). Les anciennes tailles sont effacees."""
        cfg = self.app.cfg
        src = cfg.get("chat_bg_file")
        if not src or not os.path.exists(src):
            return None
        veil = int(cfg.get("chat_bg_veil", 60))
        mode = cfg.get("chat_bg_mode", "remplir")
        mode = mode if mode in BG_MODES else "remplir"
        w8, h8 = -(-W // 8) * 8, -(-H // 8) * 8
        prefix = "fond_%s_" % cfg.get("chat_bg_id", "0")
        name = prefix + "%s_%d_%s_%dx%d.png" % (self.T["bg"][1:], veil, mode, w8, h8)
        out = os.path.join(BG_DIR, name)
        if os.path.exists(out):
            try:
                img = tk.PhotoImage(file=out)
            except tk.TclError:
                return None
            self._last_custom = img
            try:                                         # on ne garde que la taille actuelle
                for f in os.listdir(BG_DIR):
                    if f.startswith("fond_") and f != name and not f.endswith(".tmp"):
                        os.remove(os.path.join(BG_DIR, f))
            except OSError:
                pass
            return img
        if getattr(self, "_bg_failed", None) == out:
            return None
        if getattr(self, "_bg_pending", None) != out:
            self._bg_pending = out
            res = {}

            def run():
                os.makedirs(BG_DIR, exist_ok=True)
                res["ok"] = prepare_bg(src, out, w8, h8, self.T["bg"], veil, mode)
            threading.Thread(target=run, daemon=True).start()

            def check():
                if "ok" not in res:
                    self.after(250, check)
                    return
                if self._bg_pending == out:
                    self._bg_pending = None
                if res["ok"]:
                    self._bg_size = None
                    self._guard(self._paint_bg)
                else:
                    self._bg_failed = out
                    try:
                        self.app.out_result.config(text=_("Image de fond non lue : enregistre-la en PNG ou JPG."),
                                                   fg=self.T["err"])
                    except Exception:  # noqa
                        pass
            self.after(250, check)
        return getattr(self, "_last_custom", None)          # en attendant : l'image d'avant

    def _draw(self):
        self.delete("txt")
        if self.scrollcmd:
            try:
                self.scrollcmd(*self.yview())
            except tk.TclError:
                pass
        if not self.ys:
            return
        import bisect
        top, H, W = self.top, self.H, self.W
        i = max(0, bisect.bisect_right(self.ys, top) - 1)
        sel = self._sel_norm()
        selc = _mix(self.T["accent"], self.T["bg"], 0.6)
        n = len(self.ys)
        while i < n and self.ys[i] < top + H:
            L = i + 1
            lay = self.lay.get(L)
            if lay is None:
                break
            self._draw_line(L, lay, self.ys[i] - top, W, sel, selc)
            i += 1
        self.tag_raise("txt")

    def _draw_line(self, L, lay, y0, W, sel, selc):
        rows = lay["rows"]
        for ri, r in enumerate(rows):
            ry = y0 + r["y"]
            rh = r["h"]
            items = r["items"]
            top_y = ry - self.SPACING1 if ri == 0 else ry      # comme le tk.Text : l'espace au-dessus compris
            last_row = ri == len(rows) - 1
            # fonds (bande des chuchotements, alertes), comme le tk.Text : le 1er morceau colore deborde
            # sur la marge a gauche, le dernier d'une rangee coupee va jusqu'au bord droit, et la fin du
            # message seulement si son retour a la ligne a le meme fond
            for k, it in enumerate(items):
                bgc = it[4]["bg"] if it[0] == "t" else it[10]["bg"]
                if not bgc:
                    continue
                x1 = 0 if k == 0 else self.PADX + it[1]
                x2 = W if (k == len(items) - 1 and not last_row) else self.PADX + it[1] + it[2]
                self.create_rectangle(x1, top_y, x2, ry + rh, fill=bgc, width=0, tags=("txt",))
            if lay["nlbg"] and last_row:
                x1 = (self.PADX + items[-1][1] + items[-1][2]) if items else 0
                self.create_rectangle(x1, top_y, W, ry + rh, fill=lay["nlbg"], width=0, tags=("txt",))
            if lay["lmc"] and r["lm"] > 0:            # barre a gauche (chuchotements), sans trou entre les lignes
                self.create_rectangle(self.PADX, top_y, self.PADX + r["lm"], ry + rh, fill=lay["lmc"], width=0,
                                      tags=("txt",))
            if sel:                                    # surlignage de la selection
                for it in items:
                    c0, c1 = (it[3], it[3] + len(it[5])) if it[0] == "t" else (it[8], it[9])
                    a, b = self._sel_cols(L, sel, c0, c1)
                    if a is None:
                        continue
                    if it[0] == "t":
                        x1 = it[1] + self._mw(it[4]["font"], it[5][:a - c0])
                        x2 = it[1] + self._mw(it[4]["font"], it[5][:b - c0])
                    else:
                        x1, x2 = it[1], it[1] + it[2]
                    self.create_rectangle(self.PADX + x1, ry, self.PADX + x2, ry + rh, fill=selc, width=0,
                                          tags=("txt",))
            for it in items:
                if it[0] == "t":
                    st = it[4]
                    f = self._ufont(st["font"]) if st["ul"] else self._font(st["font"])
                    if self.clear:                     # fond transparent : ombre decalee, ou contour noir
                        offs = (((1, 0), (-1, 0), (0, 1), (0, -1)) if self.clear_style == "contour"
                                else () if self.clear_style == "aucun" else ((1, 1),))
                        for dx, dy in offs:
                            self.create_text(self.PADX + it[1] + dx, ry + r["asc"] - f[1] + dy, text=it[5],
                                             anchor="nw", fill="#000000", font=f[0], tags=("txt",))
                    self.create_text(self.PADX + it[1], ry + r["asc"] - f[1], text=it[5], anchor="nw",
                                     fill=st["fg"], font=f[0], tags=("txt",))
                else:
                    _k, x, w, img, al, px, iw, ih = it[:8]
                    if al == "baseline":
                        iy = ry + r["asc"] - ih
                    else:
                        iy = ry + (rh - ih) / 2.0
                    self.create_image(self.PADX + x + px, iy, image=img, anchor="nw", tags=("txt",))

    # ---- position -> index (clics, survol, selection) -------------------------
    def index_at(self, x, y):
        """Comme text.index("@x,y") : "ligne.colonne" du caractere sous la souris."""
        r = self._guard(self._index_at, x, y)
        return r if r else "1.0"

    def _index_at(self, x, y):
        if not self.ys:
            self._ensure()
        if not self.ys:
            return "1.0"
        import bisect
        yy = y + self.top
        i = max(0, min(len(self.ys) - 1, bisect.bisect_right(self.ys, yy) - 1))
        L = i + 1
        lay = self.lay.get(L) or self._layout(L, self.W - 2 * self.PADX)
        rows = lay["rows"]
        ly = yy - self.ys[i]
        r = rows[-1]
        for rr in rows:
            if ly < rr["y"] + rr["h"]:
                r = rr
                break
        xx = x - self.PADX
        items = r["items"]
        if not items:
            return "%d.%d" % (L, lay["end"])
        if xx < items[0][1]:
            it = items[0]
            return "%d.%d" % (L, it[3] if it[0] == "t" else it[8])
        for it in items:
            if xx < it[1] + it[2]:
                if it[0] == "i":
                    return "%d.%d" % (L, it[8])
                s, spec = it[5], it[4]["font"]
                for n in range(1, len(s) + 1):
                    if it[1] + self._mw(spec, s[:n]) > xx:
                        return "%d.%d" % (L, it[3] + n - 1)
                return "%d.%d" % (L, it[3] + len(s) - 1)
        it = items[-1]
        if r is rows[-1]:
            return "%d.%d" % (L, lay["end"])          # apres la fin : le retour a la ligne (comme le tk.Text)
        return "%d.%d" % (L, (it[3] + len(it[5]) - 1) if it[0] == "t" else it[8])

    # ---- selection + Ctrl+C ----------------------------------------------------
    def _sel_norm(self):
        if not self.sel:
            return None
        try:
            a, b = self.text.index(self.sel[0]), self.text.index(self.sel[1])
        except tk.TclError:
            return None
        if self.text.compare(a, ">", b):
            a, b = b, a
        if self.text.compare(a, "==", b):
            return None
        return (tuple(int(v) for v in a.split(".")), tuple(int(v) for v in b.split(".")))

    @staticmethod
    def _sel_cols(L, sel, c0, c1):
        (la, ca), (lb, cb) = sel
        if L < la or L > lb:
            return None, None
        a = c0 if L > la else max(c0, ca)
        b = c1 if L < lb else min(c1, cb)
        return (a, b) if a < b else (None, None)

    def _on_press(self, e):
        self._anchor = self.index_at(e.x, e.y)
        self._press_xy = (e.x, e.y)
        self._dragged = False
        if self.sel:
            self.sel = None
            self._guard(self._draw)
        self.app.on_click(e)

    def _on_drag(self, e):
        if not self._anchor:
            return
        if e.y < 0:                                    # on sort par le haut / le bas : ca defile
            self.scroll_px(-self._unit())
        elif e.y > self.H:
            self.scroll_px(self._unit())
        px, py = getattr(self, "_press_xy", (e.x, e.y))
        if not self._dragged and abs(e.x - px) < 6 and abs(e.y - py) < 6:
            return          # simple clic (la souris a bouge d'un pixel) : pas de selection, pas de clavier pris
        cur = self.index_at(e.x, max(0, min(e.y, self.H - 1)))
        if cur != self._anchor:
            self._dragged = True
            self.sel = (self._anchor, cur)
            self._guard(self._draw)

    def _on_release(self, e):
        self._anchor = None
        if self._dragged and self._sel_norm():
            # texte selectionne : la fenetre prend le clavier, pour que Ctrl+C arrive bien ici
            try:
                self.app.take_keyboard()
            except Exception:  # noqa
                pass

    def selected_text(self):
        s = self._sel_norm()
        if not s:
            return ""
        (la, ca), (lb, cb) = s
        return self.text.get("%d.%d" % (la, ca), "%d.%d" % (lb, cb))   # avec le texte cache des pieces

    def copy(self):
        txt = self.selected_text()
        if not txt:
            return False
        self.clipboard_clear()
        self.clipboard_append(txt)
        return True


class ClearScroll(tk.Canvas):
    """2.0.8 : barre de defilement du fond transparent, dans le style de la barre pour repondre :
    petite fleche en haut et en bas (maintenir = defile en continu), contour fin arrondi et curseur clair
    qu'on attrape. (La molette ne peut pas servir : WoW la lit directement sur la souris.)"""
    W = 13
    A = 14                                            # hauteur de la zone de chaque fleche

    def __init__(self, master, chat, ring="#c8cdd2"):
        tk.Canvas.__init__(self, master, width=self.W, bg=WIN_HOLE, highlightthickness=0, bd=0, cursor="arrow")
        self.chat, self.ring = chat, ring
        self.first, self.last = 0.0, 1.0
        self._grab = None
        self._rep = None
        self.bind("<Configure>", lambda e: self._paint())
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._move)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<MouseWheel>", lambda e: self.chat._on_wheel(e))

    def set(self, first, last):
        self.first, self.last = float(first), float(last)
        self._paint()

    def _track(self):
        return self.A + 2, self.winfo_height() - self.A - 2

    def _thumb(self):
        t0, t1 = self._track()
        h = max(1, t1 - t0)
        y0 = t0 + self.first * h
        y1 = max(y0 + 16, t0 + self.last * h)
        if y1 > t1:
            y0, y1 = max(t0, t1 - (y1 - y0)), t1
        return y0, y1

    def _paint(self):
        self.delete("all")
        h = self.winfo_height()
        if h <= 2 * self.A + 10:
            return
        W, r = self.W, self.ring
        m = W / 2.0
        # fleches (avec une ombre noire, lisibles sur le jeu)
        for dx, col in ((1, "#000000"), (0, r)):
            self.create_polygon(m - 4 + dx, 10 + dx, m + 4 + dx, 10 + dx, m + dx, 4 + dx, fill=col, outline=col)
            self.create_polygon(m - 4 + dx, h - 10 + dx, m + 4 + dx, h - 10 + dx, m + dx, h - 4 + dx,
                                fill=col, outline=col)
        t0, t1 = self._track()
        self.create_polygon(_round_pts(2, t0, W - 3, t1, 4), smooth=True, fill="", outline=r)
        y0, y1 = self._thumb()
        self.create_polygon(_round_pts(4, y0 + 1, W - 5, y1 - 1, 2), smooth=True, fill=r, outline=r)

    def _step(self, n, first=False):
        self.chat.yview("scroll", n * 3, "units")
        self._rep = self.after(350 if first else 70, lambda: self._step(n))

    def _press(self, e):
        h = self.winfo_height()
        if e.y < self.A + 2:                           # fleche du haut : remonte (maintenir = en continu)
            self._step(-1, True)
            return
        if e.y > h - self.A - 2:                       # fleche du bas : descend
            self._step(1, True)
            return
        y0, y1 = self._thumb()
        if y0 <= e.y <= y1:
            self._grab = (e.y, self.first)
        else:                                          # clic a cote du curseur : une page
            self.chat.yview("scroll", -1 if e.y < y0 else 1, "pages")

    def _release(self, _e=None):
        self._grab = None
        if self._rep:
            self.after_cancel(self._rep)
            self._rep = None

    def _move(self, e):
        if self._grab is None:
            return
        t0, t1 = self._track()
        self.chat.yview("moveto", self._grab[1] + (e.y - self._grab[0]) / float(max(1, t1 - t0)))


class FlatButton(tk.Label):
    """Bouton dessine par tkinter (une etiquette cliquable) au lieu d'un vrai bouton Windows.
    Depuis les coins arrondis, la fenetre est "en couches" (couleur transparente) : les vrais boutons
    Windows s'y redessinaient mal au survol (barre coupee, zones blanches)."""

    def __init__(self, master=None, command=None, activebackground=None, activeforeground=None,
                 state="normal", **kw):
        for k in ("relief", "bd", "borderwidth", "overrelief", "default"):
            kw.pop(k, None)
        kw.setdefault("cursor", "hand2")
        kw.setdefault("highlightthickness", 0)
        tk.Label.__init__(self, master, bd=0, **kw)
        self._cmd, self._state = command, state
        self._bg, self._fg = self.cget("bg"), self.cget("fg")
        self._abg = activebackground or self._bg
        self._afg = activeforeground or self._fg
        self._in = False
        self.bind("<Enter>", self._enter, add="+")
        self.bind("<Leave>", self._leave, add="+")
        self.bind("<ButtonRelease-1>", self._release, add="+")

    def _enter(self, _e=None):
        self._in = True
        if self._state != "disabled":
            tk.Label.configure(self, bg=self._abg, fg=self._afg)

    def _leave(self, _e=None):
        self._in = False
        tk.Label.configure(self, bg=self._bg, fg=self._fg)

    def _release(self, _e=None):
        if self._in:
            self.invoke()

    def invoke(self):
        if self._state != "disabled" and self._cmd:
            return self._cmd()

    def configure(self, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        if "command" in kw:
            self._cmd = kw.pop("command")
        if "state" in kw:
            self._state = kw.pop("state")
        if "activebackground" in kw:
            self._abg = kw.pop("activebackground")
        if "activeforeground" in kw:
            self._afg = kw.pop("activeforeground")
        for k in ("relief", "bd", "borderwidth", "overrelief"):
            kw.pop(k, None)
        if "bg" in kw or "background" in kw:
            self._bg = kw.get("bg", kw.get("background"))
        if "fg" in kw or "foreground" in kw:
            self._fg = kw.get("fg", kw.get("foreground"))
        if kw:
            return tk.Label.configure(self, **kw)

    config = configure

    def cget(self, key):
        if key == "state":
            return self._state
        if key == "command":
            return self._cmd
        return tk.Label.cget(self, key)


def corner_png(r, inside, outside, corner, ring=None, ring_w=0, hard_out=False, ss=4):
    """PNG (octets) d'un coin arrondi r x r, bord lisse : `inside` dans l'arrondi, `outside` autour.
    corner = "nw", "ne", "sw" ou "se" (coin haut-gauche, haut-droit...). `ring` : liseré de `ring_w` px
    le long de l'arrondi (cadre de la fenetre). `hard_out` : bord exterieur net, sans melange avec
    `outside` (couleur rendue transparente : un melange donnerait un halo)."""
    def rgb(h):
        h = h.lstrip("#")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    ci, co = rgb(inside), rgb(outside)
    cr = rgb(ring) if ring else ci
    cx = r if corner[1] == "w" else 0
    cy = r if corner[0] == "n" else 0
    rin = (r - ring_w) if ring else r
    raw = bytearray()
    for y in range(r):
        raw.append(0)
        for x in range(r):
            n_out = n_ring = n_in = 0
            for sy in range(ss):
                for sx in range(ss):
                    d2 = (x + (sx + 0.5) / ss - cx) ** 2 + (y + (sy + 0.5) / ss - cy) ** 2
                    if d2 > r * r:
                        n_out += 1
                    elif d2 > rin * rin:
                        n_ring += 1
                    else:
                        n_in += 1
            tot = ss * ss
            if hard_out:
                if n_out * 2 >= tot:
                    raw += bytes(co)
                    continue
                tot = n_ring + n_in
                n_out = 0
            raw += bytes(round((ci[k] * n_in + cr[k] * n_ring + co[k] * n_out) / tot) for k in range(3))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", r, r, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def wow_grammar(text):
    """Codes de grammaire du client WoW : "|2 Stormwind" = "de Stormwind" / "d'Orgrimmar"."""
    if "|2" not in text:
        return text
    text = re.sub(r"\|2\s*(?=[AEIOUYHaeiouyh\u00c0-\u00c6\u00c8-\u00cf\u00d2-\u00d6\u00d9-\u00dc\u00e0-\u00e6\u00e8-\u00ef\u00f2-\u00f6\u00f9-\u00fc])", "d'", text)
    return re.sub(r"\|2\s*", "de ", text)
TRANS_COLOR = "#6fd3ff"
WIN_HOLE = "#010203"   # couleur rendue transparente (coins arrondis de la fenetre)

CHAT_FONTS = ("Segoe UI", "Arial", "Verdana", "Tahoma", "Calibri", "Trebuchet MS", "Georgia", "Consolas")


def clear_ui(cfg):
    """2.0.8 : "Fond du tchat transparent" (Windows) : fond, barre du haut et cadre deviennent invisibles."""
    return bool(cfg.get("chat_transparent")) and sys.platform.startswith("win")
NAME_COLOR = "#e8b964"      # pseudo des autres joueurs
ALERT_BG = "#5a4a00"

# Themes de la fenetre (Reglages -> Theme, applique tout de suite).
# bg/fg : fond et texte du tchat ; bar : barre du haut ; btn : boutons ; accent : bouton principal ;
# border : cadre de la fenetre ; panel/entry : zone "Ecrire" ; trans : traductions ; name : pseudos ;
# emblem : petit dessin dans la barre ("shield", "banner" ou None) ; label : texte a cote de l'emblème.
_SOMBRE = dict(bg="#101418", fg="#e6e6e6", bar="#0b0e11", btn="#1b232c", btn_act="#2a343f", btn_fg="#e6e6e6",
               accent="#1f6f9f", accent_act="#2a86bd", accent_fg="white", border="#2a343f", border_w=1,
               icon="#9aa7b4", status="#6f7c8a", panel="#171d24", entry="#0b0e11", muted="#8a97a6",
               trans="#6fd3ff", name="#e8b964", badge="#9aa7b4", scroll="#2a343f", scroll_act="#3b4856",
               emblem=None, label="", label_fg="#e6e6e6",
               me="#ffd479", err="#ff7070", ok="#7ee787", alert_bg="#5a4a00",
               colors=None, links=None)    # None = couleurs normales des canaux et des liens
THEMES = {
    "Sombre": _SOMBRE,
    "Alliance": dict(_SOMBRE, bg="#0e1a2f", fg="#e8eef8", bar="#081120", btn="#16284a", btn_act="#21386a",
                     btn_fg="#f1e3b3", accent="#c9a227", accent_act="#dcb53a", accent_fg="#081120",
                     border="#c9a227", border_w=2, icon="#c9a227", status="#8fa3c4", panel="#081120",
                     entry="#16284a", muted="#8fa3c4", trans="#7fc4ff", name="#f0c75e", badge="#8fa3c4",
                     scroll="#2c4470", scroll_act="#3d5a8f", emblem="shield", label="ALLIANCE",
                     label_fg="#e0b84a"),
    "Horde": dict(_SOMBRE, bg="#1c0c0a", fg="#f2e6dc", bar="#110605", btn="#3a1410", btn_act="#55201a",
                  btn_fg="#f0d2b0", accent="#9c2a1e", accent_act="#b83526", accent_fg="#f7e6d0",
                  border="#9c2a1e", border_w=2, icon="#d1843a", status="#a88672", panel="#110605",
                  entry="#2a0f0c", muted="#a88672", trans="#f0b070", name="#e8a24a", badge="#a88672",
                  scroll="#4a1a14", scroll_act="#6a261d", emblem="banner", label="HORDE", label_fg="#d1843a"),
    "Parchemin": dict(_SOMBRE, bg="#2b2116", fg="#f3e6c4", bar="#1f170e", btn="#3d2f1e", btn_act="#54412a",
                      btn_fg="#e6d3a8", accent="#7a5320", accent_act="#946628", accent_fg="#f3e6c4",
                      border="#a8823e", border_w=2, icon="#e6d3a8", status="#b39a6e", panel="#1f170e",
                      entry="#3d2f1e", muted="#b39a6e", trans="#f0c878", name="#ffb84d", badge="#b39a6e",
                      scroll="#54412a", scroll_act="#6b5436"),
    "Ombre": dict(_SOMBRE, bg="#0b0b0e", fg="#d8d8e0", bar="#060608", btn="#18181e", btn_act="#26262e",
                  btn_fg="#b7b7c4", accent="#2e2e3a", accent_act="#3c3c4a", accent_fg="#d8d8e0",
                  border="#26262e", icon="#7a7a8a", status="#5c5c6a", panel="#121216", entry="#060608",
                  muted="#7a7a8a", trans="#9a9ab0", name="#ffffff", badge="#6a6a7a",
                  scroll="#26262e", scroll_act="#34343e"),
    "Forge": dict(_SOMBRE, bg="#1a1310", fg="#f2e0d0", bar="#110c0a", btn="#2e211b", btn_act="#432f26",
                  btn_fg="#ffcf9a", accent="#8a3510", accent_act="#a54214", accent_fg="#ffe6cc",
                  border="#c45a1a", border_w=2, icon="#ffb366", status="#a88a72", panel="#110c0a",
                  entry="#2e211b", muted="#a88a72", trans="#ffa04a", name="#ffb366", badge="#a88a72",
                  scroll="#432f26", scroll_act="#5c4134"),
    "Druide": dict(_SOMBRE, bg="#0f1a10", fg="#e8f2dc", bar="#0a120b", btn="#1c2e1d", btn_act="#284229",
                   btn_fg="#c9e6a0", accent="#3f6b1c", accent_act="#4f8424", accent_fg="#eaf6d8",
                   border="#5c8a2e", border_w=2, icon="#c9e6a0", status="#86a06e", panel="#0a120b",
                   entry="#1c2e1d", muted="#86a06e", trans="#a7e07a", name="#f0c860", badge="#86a06e",
                   scroll="#284229", scroll_act="#375a38"),
    "Arcane": dict(_SOMBRE, bg="#170f26", fg="#ece2ff", bar="#0f0a1a", btn="#28193f", btn_act="#382458",
                   btn_fg="#d6b8ff", accent="#5a32a8", accent_act="#6c40c4", accent_fg="#f3ecff",
                   border="#7a4fd1", border_w=2, icon="#d6b8ff", status="#9a88bf", panel="#0f0a1a",
                   entry="#28193f", muted="#9a88bf", trans="#c49bff", name="#ffd37a", badge="#9a88bf",
                   scroll="#382458", scroll_act="#4a3172"),
    "Sables": dict(_SOMBRE, bg="#241a0e", fg="#f7ecd2", bar="#19120a", btn="#3a2b17", btn_act="#523d21",
                   btn_fg="#f2d28a", accent="#8a6420", accent_act="#a57828", accent_fg="#fff3d6",
                   border="#c4943a", border_w=2, icon="#f2d28a", status="#b39a6e", panel="#19120a",
                   entry="#3a2b17", muted="#b39a6e", trans="#f0c060", name="#ffa64d", badge="#b39a6e",
                   scroll="#523d21", scroll_act="#6b502c"),
    "Marais": dict(_SOMBRE, bg="#121a16", fg="#dfe8da", bar="#0c120f", btn="#1e2b24", btn_act="#2a3d33",
                   btn_fg="#a9c9a0", accent="#355a3c", accent_act="#426f4a", accent_fg="#e6f2e2",
                   border="#4f6b4a", border_w=2, icon="#a9c9a0", status="#7f9a86", panel="#0c120f",
                   entry="#1e2b24", muted="#7f9a86", trans="#8ed4a8", name="#f0c860", badge="#7f9a86",
                   scroll="#2a3d33", scroll_act="#385244"),
    "Clair de lune": dict(_SOMBRE, bg="#101626", fg="#e6ecfa", bar="#0a0f1a", btn="#1c2540", btn_act="#283458",
                          btn_fg="#c8d4f0", accent="#3e5290", accent_act="#4c64ab", accent_fg="#eef2ff",
                          border="#6a7fb8", border_w=2, icon="#c8d4f0", status="#8894b4", panel="#0a0f1a",
                          entry="#1c2540", muted="#8894b4", trans="#b0c4ff", name="#ffd37a", badge="#8894b4",
                          scroll="#283458", scroll_act="#364574"),
    # theme clair : les couleurs des canaux et des liens sont foncees pour rester lisibles
    "Aube dorée": dict(_SOMBRE, bg="#fbf6ea", fg="#2b2416", bar="#efe4c8", btn="#e4d6b0", btn_act="#d8c79a",
                       btn_fg="#3d3218", accent="#c9a227", accent_act="#b89220", accent_fg="#2b2416",
                       border="#c9a227", border_w=2, icon="#7a5a10", status="#7a6a48", panel="#efe4c8",
                       entry="#ffffff", muted="#7a6a48", trans="#8a5a00", name="#7a5a10", badge="#8a7a58",
                       scroll="#d8c79a", scroll_act="#c4b07a", me="#8a5a00", err="#c0261f", ok="#2a7a1e",
                       alert_bg="#f2dc8a",
                       colors={"say": "#2b2416", "yell": "#c0261f", "party": "#1f5fae", "raid": "#b5530e",
                               "guild": "#2a7a1e", "officer": "#1f6016", "whisper": "#a8327e",
                               "channel": "#4a3f2a", "lfg": "#8a6a00", "other": "#4a3f2a",
                               "npc": "#6a5a00", "system": "#7a6a00", "loot": "#1d7a00", "spent": "#c0261f",
                               "whisper_out": "#a8327e", "faction": "#3a3ab0", "ping": "#1f5fae",
                               "emote": "#b5530e", "temote": "#b5530e"},
                       links={"q": "#8a6a00", "q0": "#6e6e6e", "q1": "#1d7a00", "q2": "#8a6a00", "q3": "#b5530e", "q4": "#c0261f", "i0": "#6e6e6e", "i1": "#2b2416", "i2": "#1d7a00", "i3": "#0058b0",
                              "i4": "#7a2fc0", "i5": "#b85a00", "i6": "#8a7440", "i7": "#0080a8", "i8": "#0080a8",
                              "s": "#0070a8", "e": "#8a6a00", "a": "#8a7a00", "o": "#8a6a00"}),
    "Givre": dict(_SOMBRE, bg="#0f1d26", fg="#eaf8ff", bar="#09141b", btn="#173040", btn_act="#204257",
                  btn_fg="#cfeefc", accent="#2f7fa8", accent_act="#3a93c0", accent_fg="white",
                  border="#5fb6d9", border_w=2, icon="#9fd8f0", status="#7fa9bf", panel="#09141b",
                  entry="#173040", muted="#7fa9bf", trans="#9fe3ff", name="#ffd37a", badge="#7fa9bf",
                  scroll="#204257", scroll_act="#2c5873"),
}

# 1.9.8 : themes retravailles pour qu'ils ne se ressemblent plus (une couleur dominante chacun)
_THEMES_198 = {
 "Ombre": dict(bg="#050505", fg="#f2f2f2", bar="#000000", btn="#1a1a1a", btn_act="#2b2b2b", btn_fg="#f2f2f2",
      accent="#f2f2f2", accent_act="#ffffff", accent_fg="#000000", border="#3a3a3a", border_w=1, icon="#d0d0d0",
      status="#8a8a8a", panel="#0d0d0d", entry="#141414", muted="#9a9a9a", trans="#cfcfcf", name="#ffffff",
      badge="#8a8a8a", scroll="#2b2b2b", scroll_act="#3d3d3d"),
 "Horde": dict(bg="#170505", fg="#f5e3dc", bar="#0d0202", btn="#3a0d0b", btn_act="#561410", btn_fg="#f5d0b8",
      accent="#b01e16", accent_act="#cc271d", accent_fg="#fff0e6", border="#b01e16", border_w=2, icon="#e2a24a",
      status="#b08478", panel="#0d0202", entry="#2a0807", muted="#b08478", trans="#ff9a7a", name="#e8b04a",
      badge="#b08478", scroll="#561410", scroll_act="#72201a"),
 "Parchemin": dict(bg="#2a2420", fg="#ece2d0", bar="#1e1915", btn="#3b332c", btn_act="#4f453b", btn_fg="#e0d2b8",
      accent="#6b5a45", accent_act="#7f6c54", accent_fg="#f5ecdc", border="#8c7a62", border_w=2, icon="#d8c8a8",
      status="#a09078", panel="#1e1915", entry="#3b332c", muted="#a09078", trans="#e6cfa0", name="#f0c070",
      badge="#a09078", scroll="#4f453b", scroll_act="#635749"),
 "Sables": dict(bg="#3a2c14", fg="#fff4d8", bar="#2c2010", btn="#55401c", btn_act="#6e5426", btn_fg="#ffe39a",
      accent="#d9a530", accent_act="#ebb83e", accent_fg="#2c2010", border="#e8bd55", border_w=2, icon="#ffe39a",
      status="#cdb383", panel="#2c2010", entry="#55401c", muted="#cdb383", trans="#ffd768", name="#ff9f4a",
      badge="#cdb383", scroll="#6e5426", scroll_act="#86682f"),
 "Marais": dict(bg="#0c1c1c", fg="#d8ece6", bar="#071313", btn="#163030", btn_act="#204444", btn_fg="#9fd8c8",
      accent="#2d7a6a", accent_act="#36917e", accent_fg="#e6faf4", border="#3f8f7c", border_w=2, icon="#9fd8c8",
      status="#76a39a", panel="#071313", entry="#163030", muted="#76a39a", trans="#7fe0c8", name="#e8d070",
      badge="#76a39a", scroll="#204444", scroll_act="#2c5a5a"),
 "Arcane": dict(bg="#22092a", fg="#f8e6ff", bar="#16051c", btn="#3a1046", btn_act="#521862", btn_fg="#f0b8ff",
      accent="#b03ad0", accent_act="#c64ce6", accent_fg="#fff0ff", border="#d060f0", border_w=2, icon="#f0b8ff",
      status="#b08cc0", panel="#16051c", entry="#3a1046", muted="#b08cc0", trans="#ff9cf0", name="#ffd37a",
      badge="#b08cc0", scroll="#521862", scroll_act="#6a2280"),
 "Clair de lune": dict(bg="#1a1b26", fg="#eceef8", bar="#121320", btn="#2a2c3e", btn_act="#383b52", btn_fg="#d0d4ec",
      accent="#7a7fb8", accent_act="#8d92cc", accent_fg="#0f1020", border="#c0c4dc", border_w=2, icon="#d0d4ec",
      status="#9a9db8", panel="#121320", entry="#2a2c3e", muted="#9a9db8", trans="#c8ccff", name="#f2e0a0",
      badge="#9a9db8", scroll="#383b52", scroll_act="#484c68"),
}
for _k, _v in _THEMES_198.items():
    THEMES[_k] = dict(THEMES[_k], **_v)

# 2.0.6 : couleur des chuchotements propre a chaque theme, bien differente du fond, des traductions et
# des autres canaux (ex. Arcane : fond violet et traductions roses -> chuchotements turquoise)
_WHISPER_COLOR = {
    "Sombre": "#ff6fcf", "Alliance": "#ff6fcf", "Horde": "#c99bff", "Parchemin": "#ff7ac4",
    "Ombre": "#ff6fcf", "Forge": "#d98bff", "Druide": "#ff7ad0", "Arcane": "#5ff0e0", "Sables": "#ff7ad0",
    "Marais": "#ff7ad0", "Clair de lune": "#ff7ad0", "Aube dor\u00e9e": "#b0207a", "Givre": "#ff7ad0",
}


def _mix(c1, c2, a):
    """Melange de deux couleurs "#rrggbb" (a = part de c1)."""
    x = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    y = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(p * a + q * (1 - a)) for p, q in zip(x, y))


# 2.0.6 : themes d'apres les couleurs des skins de l'addon Polestar (Aurora, Beacon, Vellum, Waymark ;
# github.com/fitzforge/polestar). Seules les couleurs sont reprises (aucun code ni image).
def _ps_theme(bg, bar, alt, text, dim, muted, accent, on_accent, trans, name, border=None, border_w=1, **extra):
    btn = alt if alt else _mix(text, bg, 0.07)
    t = dict(_SOMBRE, bg=bg, fg=text, bar=bar, btn=btn, btn_act=_mix(text, btn, 0.12), btn_fg=dim,
             accent=accent, accent_act=_mix("#ffffff", accent, 0.18), accent_fg=on_accent,
             border=border or _mix(accent, bg, 0.45), border_w=border_w, icon=dim, status=muted, panel=bar,
             entry=_mix(text, bar, 0.08), muted=muted, trans=trans, name=name, badge=muted,
             scroll=_mix(text, bg, 0.14), scroll_act=_mix(text, bg, 0.24), emblem=None, label="")
    t.update(extra)
    return t


_LIGHT_COLORS = dict(THEMES["Aube dor\u00e9e"]["colors"])
_LIGHT_LINKS = dict(THEMES["Aube dor\u00e9e"]["links"])
THEMES.update({
    "Aurora": _ps_theme("#0d1127", "#05070f", "#151a37", "#f2f6ff", "#c3cce6", "#99a4c8", "#45f2c7", "#02130e",
                        "#45f2c7", "#ffd977"),
    "Beacon": _ps_theme("#000000", "#000000", "#1c1c1c", "#ffffff", "#e8e8e8", "#c9c9c9", "#ffd400", "#000000",
                        "#7ff0ff", "#ffe14d", border="#808080", border_w=2),
    "Vellum": _ps_theme("#efe5cf", "#d8c8a2", "#dccda8", "#2a1d12", "#4a3626", "#513f30", "#7b241a", "#f7efdc",
                        "#0f5a5a", "#7a4a10", border="#5a3d22", border_w=2,
                        me="#7b241a", err="#b0261f", ok="#2a6a1e", alert_bg="#e8d08a",
                        colors=_LIGHT_COLORS, links=_LIGHT_LINKS),
    "Waymark": _ps_theme("#1a150f", "#0f0c08", "#251e15", "#f5f0e5", "#d1c7b3", "#a59a83", "#e6ba66", "#15110c",
                         "#9bd3c9", "#f0c070", border="#c9a66a", border_w=2),
})
# 2.0.6 : themes presque identiques retires (on en garde un par famille de couleurs). Un ancien choix
# est remplace par le theme le plus proche.
THEME_REPLACED = {"Givre": "Sombre", "Forge": "Horde", "Marais": "Druide", "Atlas": "Waymark",
                  "Hairline": "Sombre", "Lanterns": "Waymark", "Lumen": "Sombre", "Sheen": "Sombre",
                  "Umbra": "Ombre", "Aube dor\u00e9e": "Vellum", "Parchemin": "Waymark"}
for _k in THEME_REPLACED:
    THEMES.pop(_k, None)
_WHISPER_COLOR.update({
    "Atlas": "#ff7ad0", "Aurora": "#ff7ad0", "Beacon": "#ff6fcf", "Hairline": "#ff7ad0", "Lanterns": "#ff7aa8",
    "Lumen": "#ff8ad8", "Sheen": "#ff8ad8", "Umbra": "#f08ad0", "Vellum": "#9a1f6e", "Waymark": "#ff8ad0",
})

for _k, _v in THEMES.items():
    _v["whisper"] = _WHISPER_COLOR.get(_k, "#ff6fcf")
    _v["whisper_bg"] = _mix(_v["whisper"], _v["bg"], 0.22)     # bande de fond : la meme teinte, tres attenuee


# 2.0.6 : reglages pour daltoniens (onglet "Couleurs" des Reglages).
# Palettes faites pour se distinguer malgre le daltonisme (d'apres la palette Okabe-Ito) : on joue sur
# le bleu / le jaune / la clarte pour le rouge-vert, sur le rouge / le cyan pour le bleu-jaune.
DALTON_PALETTES = {
    "rg": {   # rouge-vert : deuteranopie, protanopie (le plus frequent)
        "say": "#ffffff", "yell": "#ff6e40", "party": "#56b4e9", "raid": "#e69f00", "guild": "#f0e442",
        "officer": "#c9be2a", "whisper": "#d68cff", "whisper_out": "#d68cff", "channel": "#b4b4b4",
        "lfg": "#ffd3a0", "other": "#b4b4b4", "npc": "#fff3b0", "system": "#ffff66", "loot": "#8fd3ff",
        "spent": "#ff6e40", "faction": "#9a9aff", "ping": "#56b4e9", "emote": "#e69f00", "temote": "#e69f00",
        "trans": "#ffffff", "name": "#ffd060"},
    "by": {   # bleu-jaune : tritanopie
        "say": "#ffffff", "yell": "#ff4b4b", "party": "#30e0e0", "raid": "#ff9a80", "guild": "#5fe05f",
        "officer": "#3fb03f", "whisper": "#ff6fcf", "whisper_out": "#ff6fcf", "channel": "#bcbcbc",
        "lfg": "#ffa6c0", "other": "#bcbcbc", "npc": "#ffd6d6", "system": "#ff9a9a", "loot": "#5fe05f",
        "spent": "#ff4b4b", "faction": "#d080ff", "ping": "#30e0e0", "emote": "#ff9a80", "temote": "#ff9a80",
        "trans": "#ffffff", "name": "#ff9a80"},
}
# couleurs que l'on peut choisir soi-meme : (cle, nom FR, nom EN)
COLOR_KEYS = [
    ("say", "Dire", "Say"), ("yell", "Crier", "Yell"), ("party", "Groupe", "Party"), ("raid", "Raid", "Raid"),
    ("guild", "Guilde", "Guild"), ("officer", "Officier", "Officer"), ("whisper", "Chuchotements", "Whispers"),
    ("channel", "Canaux (G\u00e9n\u00e9ral, Commerce...)", "Channels (General, Trade...)"),
    ("lfg", "Recherche de groupe", "Looking for group"), ("npc", "PNJ", "NPCs"),
    ("system", "Messages syst\u00e8me", "System messages"), ("loot", "Butin et argent", "Loot and money"),
    ("spent", "D\u00e9penses", "Spending"), ("faction", "R\u00e9putation", "Reputation"),
    ("emote", "\u00c9motes", "Emotes"), ("trans", "Traductions", "Translations"), ("name", "Pseudos", "Names"),
]


def effective_colors(T, cfg):
    """Couleurs du tchat : theme, puis palette pour daltoniens, puis couleurs choisies a la main.
    Couleur perso = [#rrggbb, opacite 10-100] : l'opacite melange la couleur avec le fond du tchat."""
    col = dict(T["colors"] or COLORS)
    col["whisper"] = col["whisper_out"] = T.get("whisper", COLORS["whisper"])
    col["trans"], col["name"] = T["trans"], T["name"]
    pal = DALTON_PALETTES.get(str(cfg.get("color_mode", "normal")))
    if pal:
        light = bool(T["colors"])               # theme clair : palette assombrie pour rester lisible
        col.update({k: (_mix(c, "#000000", 0.55) if light else c) for k, c in pal.items()})
    for k, v in (cfg.get("custom_colors") or {}).items():
        try:
            c, a = (v[0], int(v[1])) if isinstance(v, (list, tuple)) else (v, 100)
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", c):
                continue
            c = _mix(c.lower(), T["bg"], max(10, min(100, a)) / 100.0)
        except (TypeError, ValueError, IndexError):
            continue
        col[k] = c
        if k == "whisper":
            col["whisper_out"] = c
        elif k == "emote":
            col["temote"] = c
    return col


# Fenetre "?" : ce que font le traducteur et l'addon. "# " = titre, "- " = puce.
HELP_TEXT = """# Comment ça marche
- Deux morceaux travaillent ensemble : l'addon ChatFR dans le jeu, et ce traducteur sur Windows.
- Un addon WoW n'a pas accès à Internet. ChatFR écrit donc chaque message du tchat sous forme d'une petite bande de cases colorées, en bas à gauche de l'écran (ou dans un autre coin : /cfr pont coin).
- Le traducteur fait une capture de cette bande plusieurs fois par seconde, la décode, envoie le texte à Google Traduction, puis affiche le message et sa traduction ici.
- La barre du haut indique l'état : « Pont image : OK (N messages reçus) » veut dire que tout fonctionne. Un autre message veut dire que la bande n'est pas visible (WoW réduit, fenêtre par-dessus, mode plein écran exclusif).
- Rien n'est envoyé au jeu : le traducteur lit l'écran, il ne touche ni au jeu ni au clavier.
# Pour commencer
- Lance WoW en mode Fenêtré ou Plein écran (fenêtré), puis le traducteur avec « Lancer le traducteur.bat ».
- Attends « Pont image : OK » : les messages arrivent traduits en 1 à 2 secondes, avec la langue d'origine entre crochets ([EN], [DE]...).
- Ne recouvre pas la bande de cases colorées avec une autre fenêtre : sans elle, le traducteur ne reçoit plus rien. Pour ne plus la voir : Réglages → Fenêtre → « Cacher la bande de cases colorées » (coché par défaut) : un cadre « ChatFR » se pose dessus, invisible pour la capture, et le traducteur lit la bande à travers (Windows 10 de 2020 ou plus récent).
# Traduction du tchat
- Traduit en direct les messages de toutes les langues (anglais, espagnol, allemand, russe...) vers le français, ou vers la langue choisie dans les Réglages.
- Tous les canaux : dire, crier, groupe, raid, guilde, chuchotements (en jeu et Battle.net), Général, Commerce, Recherche de groupe...
- Lexique de joueur : abréviations (gg, ty, lfm, pst, wts, any1...), jargon gardé tel quel (tank, heal, DPS, gank), donjons et zones en français (SFK -> Donjon d'Ombrecroc), prix en pièces jamais traduits.
- Liens d'objets et de quêtes colorés comme dans le jeu, marqueurs de raid affichés en symboles.
- Passe la souris sur un objet ou une quête en lien : sa fiche s'affiche (stats, niveau, prix), comme dans WoW.
- Les messages déjà en français ne passent pas par Google.
# Répondre
- Écris en français dans la case du bas puis clique sur « Traduire + copier » : la traduction est copiée. Dans WoW : Entrée, Ctrl+V, Entrée.
- Clique sur un message : ta réponse part dans son canal. Si « Langue de réponse automatique » est cochée (Réglages), la langue de réponse se règle aussi sur celle du joueur ; sinon elle reste celle que tu as choisie (anglais par défaut).
- Clique sur un pseudo : ta réponse part dans le canal de son message (guilde → /g, groupe → /p, raid → /ra, dire → /s, crier → /y, Commerce → /2…, chuchotement → /w Pseudo). Clic droit sur un pseudo : chuchotement. La croix à côté annule.
- Option (Réglages) : fiche du joueur au survol de son pseudo (classe, race, niveau si le jeu le connaît).
- Le traducteur n'envoie jamais rien au jeu : c'est toujours toi qui colles.
# Remplacer le tchat du jeu
- Dans les réglages de ChatFR en jeu (roue dentée), coche « Traducteur : PNJ », « messages système » et « butin et argent » pour voir aussi les PNJ, le système, la réputation (bleu), l'expérience, le butin, les ventes (vert) et les dépenses (rouge).
- Tes chuchotements envoyés (« À Pseudo ») s'affichent toujours.
# Fenêtre
- Réglages : thème (12 au choix), opacité, taille du texte, canaux masqués, alertes sur ton pseudo ou des mots.
- Onglet « Couleurs (daltonisme) » : couleurs adaptées au daltonisme (rouge-vert ou bleu-jaune), et couleur de chaque canal au choix (roue des couleurs, luminosité, opacité).
- Cadenas (en haut à droite) : verrouille la position et la taille de la fenêtre.
- Mon image de fond : Réglages → Fenêtre → coche « Image de fond dans le tchat », puis « Mon image de fond » → Choisir… (JPG, PNG, BMP ou GIF ; un WebP doit d'abord être enregistré en PNG ou JPG). Règle le voile (lisibilité) et le cadrage (remplir, image entière, étirer), puis Enregistrer.
- Lancer WoW Forever en même temps : Réglages → Fenêtre. En ouvrant le traducteur par « Lancer le traducteur.bat » (ou le raccourci WoW Traducteur), Battle.net ouvre aussi WoW Forever (s'il n'est pas déjà ouvert). Il faut être connecté à Battle.net ; parfois il faut cliquer sur « Jouer ».
- Fond transparent : Réglages → Fenêtre → « Fond du tchat transparent » : on voit le jeu derrière le texte (le texte a une petite ombre noire pour rester lisible). La molette fait défiler le tchat quand la souris est dessus. Les boutons du haut, les messages et la barre pour répondre restent cliquables. Pour ne plus voir le tchat de WoW derrière : dans ChatFR (/chatfr), rubrique « WoW Traducteur », coche « Cacher le tchat de WoW ».
- Mon logo (barre du haut) : même onglet, « Mon logo » → Choisir… Un PNG à fond transparent rend le mieux ; un fond uni (blanc…) est retiré tout seul. « Retirer » remet le fond dessiné ou l'emblème du thème.
- Le traducteur ne fournit aucune image : tu choisis les tiennes, elles restent sur ton PC (dossier %APPDATA%\\WoW-Traducteur\\fond). Utilise des images que tu as le droit d'utiliser, sous ta responsabilité.
- Se cache quand WoW n'est pas la fenêtre active et revient avec lui (option dans les Réglages).
- Se ferme toute seule quand WoW se ferme. Un bouton apparaît quand une nouvelle version est disponible.
- Bouton « Bug » : décris un problème, ajoute des captures si tu veux, et envoie-le par mail à wowtrad.support@proton.me (le mail part de ta propre boîte mail).
# Addon ChatFR
- La bande de cases colorées (en bas à gauche, ou dans le coin choisi) transmet le tchat au traducteur : ne la recouvre pas.
- /cfr pont : affiche ou masque la bande. /cfr : liste des commandes.
- Fenêtre de traduction hors ligne dans le jeu, facultative (/cfr show, /cfr hide).
# Soutenir le projet
- WoW Traducteur et ChatFR sont et resteront gratuits, sans fonction réservée aux donateurs.
- Si ces outils te rendent service et que tu veux me soutenir : https://ko-fi.com/puenteur
# Avertissement
- Projet de fan non officiel : ni créé, ni soutenu, ni approuvé par Blizzard Entertainment (World of Warcraft est une marque de Blizzard). Ce n'est pas une méthode prévue par Blizzard, et Blizzard ne vérifie ni ne confirme les logiciels tiers (réponse du support, novembre 2026). Fourni tel quel, sans garantie : utilisation sous ta responsabilité.
"""

HELP_TEXT_EN = """# How it works
- Two parts work together: the ChatFR addon in the game, and this translator on Windows.
- A WoW addon has no Internet access. So ChatFR writes each chat message as a small strip of colored squares at the bottom left of the screen (or another corner: /cfr bridge corner).
- The translator captures that strip several times per second, decodes it, sends the text to Google Translate, then shows the message and its translation here.
- The top bar shows the status: "Image bridge: OK (N messages received)" means everything works. Any other message means the strip is not visible (WoW minimized, a window on top, exclusive fullscreen).
- Nothing is sent to the game: the translator only reads the screen, it never touches the game or the keyboard.
# Getting started
- Run WoW in Windowed or Fullscreen (windowed) mode, then start the translator with "Lancer le traducteur.bat".
- Wait for "Image bridge: OK": messages arrive translated within 1 to 2 seconds, with the original language in brackets ([DE], [FR]...).
- Don't cover the strip of colored squares with another window: without it, the translator receives nothing. To stop seeing it: Settings → Window → "Hide the strip of colored squares" (on by default): a "ChatFR" box sits on it, invisible to the capture, and the translator reads the strip through it (Windows 10 from 2020 or newer).
# Chat translation
- Translates messages from any language (French, Spanish, German, Russian...) into English live, or into the language chosen in Settings.
- All channels: say, yell, party, raid, guild, whispers (in game and Battle.net), General, Trade, Looking for Group...
- Item and quest links colored like in the game, raid markers shown as symbols.
- Hover an item or quest link: its details show up (stats, level, price), like in WoW.
- Messages already in your language are not sent to Google.
# Replying
- Write in English in the box at the bottom then click "Translate + copy": the translation is copied. In WoW: Enter, Ctrl+V, Enter.
- Click a message: your reply goes to its channel. If "Automatic reply language" is ticked (Settings), the reply language also switches to that player's language; otherwise it stays the one you picked (English by default). You can also pick it in the list next to the button.
- Click a name: your reply goes to the channel of their message (guild → /g, party → /p, raid → /ra, say → /s, yell → /y, Trade → /2…, whisper → /w Name). Right-click a name: whisper. The cross next to it cancels.
- Option (Settings): player card when hovering a name (class, race, level when the game knows it).
- The translator never sends anything to the game: you always paste yourself.
# Replacing the game chat
- In ChatFR's settings in game (gear icon), tick "Traducteur : PNJ", "messages système" and "butin et argent" to also see NPCs, system messages, reputation, experience, loot, sales and spending.
- Your sent whispers ("To Name") are always shown.
# Window
- Settings: theme (12 to choose from), opacity, text size, hidden channels, alerts on your name or chosen words, interface language.
- "Colors (color blindness)" tab: colors suited to color blindness (red-green or blue-yellow), and any color you like for each channel (color wheel, brightness, opacity).
- Padlock (top right): locks the window position and size.
- My background image: Settings → Window → tick "Background image in the chat", then "My background image" → Choose… (JPG, PNG, BMP or GIF; save a WebP as PNG or JPG first). Adjust the veil (readability) and the framing (fill, whole image, stretch), then Save.
- Start WoW Forever at the same time: Settings → Window. When you open the translator with "Lancer le traducteur.bat" (or the WoW Traducteur shortcut), Battle.net also opens WoW Forever (if it isn't already open). You must be logged in to Battle.net; sometimes you have to click "Play".
- Transparent background: Settings → Window → "Transparent chat background": you see the game behind the text (the text has a black shadow to stay readable). The mouse wheel scrolls the chat when the mouse is over it. The top buttons, the messages and the reply bar stay clickable. To stop seeing the WoW chat behind it: in ChatFR (/chatfr), "WoW Translator" section, tick "Hide the WoW chat".
- My logo (top bar): same tab, "My logo" → Choose… A PNG with a transparent background works best; a plain background (white…) is removed automatically. "Remove" brings back the drawn background or the theme emblem.
- The translator doesn't come with any image: you choose your own, they stay on your PC (%APPDATA%\\WoW-Traducteur\\fond folder). Use images you are allowed to use, at your own risk.
- Hides when WoW is not the active window and comes back with it (option in Settings).
- Closes by itself when WoW closes. A button appears when a new version is available.
- "Bug" button: describe a problem, add screenshots if you like, and send it by email to wowtrad.support@proton.me (the email is sent from your own mailbox).
# ChatFR addon
- The strip of colored squares (bottom left, or the corner you chose) sends the chat to the translator: don't cover it.
- /cfr pont: shows or hides the strip. /cfr: list of commands.
# Support the project
- WoW Traducteur and ChatFR are and will stay free, with no donor-only features.
- If these tools help you and you'd like to support me: https://ko-fi.com/puenteur
# Disclaimer
- Unofficial fan project: not made, supported or endorsed by Blizzard Entertainment (World of Warcraft is a trademark of Blizzard). This is not a method intended by Blizzard, and Blizzard does not review or confirm third-party software (support reply, November 2026). Provided as is, without warranty: use at your own risk.
"""


def _thick(x1, y1, x2, y2, w):
    """Trait epais -> polygone (4 coins)."""
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1.0
    ox, oy = -dy / n * w / 2, dx / n * w / 2
    return [x1 + ox, y1 + oy, x2 + ox, y2 + oy, x2 - ox, y2 - oy, x1 - ox, y1 - oy]


# Emblèmes ORIGINAUX (pas les logos officiels de Blizzard) : formes en coordonnees 84 x 96, du fond vers le dessus.
EMBLEMS = {
    # ecu bleu borde d'or, chevron et etoile d'or (heraldique generique)
    "shield": [
        ([6, 6, 78, 6, 78, 46, 73, 64, 60, 79, 42, 92, 24, 79, 11, 64, 6, 46], "#d4ad3a"),
        ([13, 13, 71, 13, 71, 46, 67, 61, 56, 73, 42, 84, 28, 73, 17, 61, 13, 46], "#173a7a"),
        (_thick(21, 20, 63, 20, 3), "#2c5aa8"),
        ([13, 46, 42, 30, 71, 46, 71, 58, 42, 42, 13, 58], "#d4ad3a"),
        ([42, 50, 45.5, 59, 55, 60, 47.5, 66, 50, 75, 42, 70, 34, 75, 36.5, 66, 29, 60, 38.5, 59], "#f0d070"),
    ],
    # etendard de guerre rouge a queue fendue, haches croisees (motif generique)
    "banner": [
        ([4, 3, 80, 3, 80, 10, 4, 10], "#6a4a2a"),
        ([12, 9, 72, 9, 72, 92, 42, 74, 12, 92], "#c9a06a"),
        ([17, 13, 67, 13, 67, 83, 42, 67, 17, 83], "#9c1f16"),
        (_thick(27, 60, 57, 22, 6), "#3a2414"),
        (_thick(57, 60, 27, 22, 6), "#3a2414"),
        ([50, 17, 65, 13, 67, 29, 58, 33], "#e8d2a8"),
        ([34, 17, 19, 13, 17, 29, 26, 33], "#e8d2a8"),
    ],
}


def _in_poly(x, y, poly):
    inside = False
    n = len(poly) // 2
    j = n - 1
    for i in range(n):
        xi, yi, xj, yj = poly[2 * i], poly[2 * i + 1], poly[2 * j], poly[2 * j + 1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi:
            inside = not inside
        j = i
    return inside


def emblem_png(kind, bg, w=20, ss=4):
    """PNG lisse (bords adoucis) de l'emblème, sur le fond `bg`."""
    shapes = EMBLEMS[kind]
    h = int(round(w * 96 / 84.0))
    sx, sy = 84.0 / w, 96.0 / h

    def rgb(c):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    cols = [rgb(c) for _p, c in shapes]
    back = rgb(bg)
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            acc = [0, 0, 0]
            for j in range(ss):
                for i in range(ss):
                    px, py = (x + (i + .5) / ss) * sx, (y + (j + .5) / ss) * sy
                    c = back
                    for k in range(len(shapes) - 1, -1, -1):
                        if _in_poly(px, py, shapes[k][0]):
                            c = cols[k]
                            break
                    acc[0] += c[0]
                    acc[1] += c[1]
                    acc[2] += c[2]
            raw += bytes(round(v / (ss * ss)) for v in acc)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


# Liens du tchat (envoyes par l'addon sous la forme \x02 code \x03 [Nom] \x04) :
# couleurs comme dans le tchat officiel de WoW.
LINK_COLORS = {
    "q": "#ffd100",                                   # quete (niveau inconnu)
    "q0": "#808080", "q1": "#40c040", "q2": "#ffff00", "q3": "#ff8040", "q4": "#ff1a1a",  # quete selon ton niveau
    "i0": "#9d9d9d", "i1": "#ffffff", "i2": "#1eff00", "i3": "#0070dd",   # objets par qualite
    "i4": "#a335ee", "i5": "#ff8000", "i6": "#e6cc80", "i7": "#00ccff", "i8": "#00ccff",
    "s": "#71d5ff",                                   # sort, talent
    "e": "#ffd000",                                   # enchantement, metier
    "a": "#ffff00",                                   # haut fait
    "o": "#ffd100",                                   # autre lien
}
LINK_RE = re.compile(r"\x02([a-z0-9]+)\x03(.*?)(?:\x04|$)", re.S)
BRACKET_RE = re.compile(r"\[[^\]]*\]")


# Marqueurs de raid du tchat ({rt1}, {star}...) : la fenetre ne peut pas afficher l'image, on met un symbole.
RAID_MARKS = {
    "rt1": "\u2605", "star": "\u2605", "etoile": "\u2605", "\u00e9toile": "\u2605",
    "rt2": "\u25cf", "circle": "\u25cf", "rond": "\u25cf", "cercle": "\u25cf",
    "rt3": "\u25c6", "diamond": "\u25c6", "losange": "\u25c6",
    "rt4": "\u25b2", "triangle": "\u25b2",
    "rt5": "\u263e", "moon": "\u263e", "lune": "\u263e",
    "rt6": "\u25a0", "square": "\u25a0", "carre": "\u25a0", "carr\u00e9": "\u25a0",
    "rt7": "\u2716", "cross": "\u2716", "croix": "\u2716", "x": "\u2716",
    "rt8": "\u2620", "skull": "\u2620", "crane": "\u2620", "cr\u00e2ne": "\u2620",
    # noms des marques dans les autres langues du jeu (ru, de, es, pt, it) : "{звезда}" -> ★
    "звезда": "\u2605", "stern": "\u2605", "estrella": "\u2605", "estrela": "\u2605", "stella": "\u2605",
    "круг": "\u25cf", "kreis": "\u25cf", "círculo": "\u25cf", "circulo": "\u25cf", "cerchio": "\u25cf",
    "ромб": "\u25c6", "diamant": "\u25c6", "diamante": "\u25c6", "rombo": "\u25c6",
    "треугольник": "\u25b2", "dreieck": "\u25b2", "triángulo": "\u25b2", "triangulo": "\u25b2", "triângulo": "\u25b2", "triangolo": "\u25b2",
    "полумесяц": "\u263e", "луна": "\u263e", "mond": "\u263e", "luna": "\u263e", "lua": "\u263e",
    "квадрат": "\u25a0", "quadrat": "\u25a0", "cuadrado": "\u25a0", "quadrado": "\u25a0", "quadrato": "\u25a0",
    "крест": "\u2716", "kreuz": "\u2716", "cruz": "\u2716", "xis": "\u2716", "croce": "\u2716",
    "череп": "\u2620", "totenschädel": "\u2620", "schädel": "\u2620", "calavera": "\u2620", "caveira": "\u2620", "teschio": "\u2620",
}
_MARK_RE = re.compile(r"\{(" + "|".join(sorted(RAID_MARKS, key=len, reverse=True)) + r")\}", re.I)


# Pings du groupe (Alt + clic) : le jeu met une icone devant le texte, la fenetre ne peut pas l'afficher.
# On met un symbole de la meme couleur. (mots de debut du ping, symbole, couleur)
PING_ICONS = [
    (("avertissement", "warning"), "\u26a0", "#ff4a3d"),
    (("aide", "assist"), "\u2691", "#4cd14c"),
    (("je me dirige", "on my way"), "\u2b07", "#3fa7ff"),
    (("attaque", "attack"), "\u2694", "#ff9d3a"),
    (("pas une menace", "pas de menace", "sans danger", "non-threat", "non threat", "not a threat"), "\u25ce", "#4cd14c"),
    (("menace", "threat"), "\u25c9", "#ff4a3d"),
    (("par ici", "look", "ping"), "\u25c8", "#3fa7ff"),       # ping simple : losange bleu dans le jeu
]


# Pings dessines en petite image (plus proche du jeu qu'un caractere) : numero dans PING_ICONS -> couleurs
# (clair, moyen, fonce, contour) d'un losange avec un losange plus sombre au centre.
PING_SHAPES = {
    5: ((255, 150, 130), (226, 38, 38), (120, 10, 14), (40, 0, 4)),        # Menace : losange rouge
    6: ((170, 215, 255), (52, 150, 245), (14, 64, 140), (4, 22, 52)),       # Par ici : losange bleu
}


def _ping_diamond(cols, u, v):
    """Couleur d'un point (u, v dans -1..1) du losange de ping, ou None (transparent)."""
    hi, mid, lo, out = cols
    d = abs(u) + abs(v)
    if d > 1:
        return None
    if d > 0.84:
        return out                                   # contour
    if d > 0.5:
        return _coin_mix(hi, mid, (u + v + 1) / 2)   # bord, eclaire en haut a gauche
    if d > 0.38:
        return out
    if d > 0.16:
        return lo                                    # creux sombre au milieu
    return mid                                       # point central


def ping_png(index, size, ss=4):
    """PNG (octets) du losange d'un ping, size x size, bords lisses."""
    cols = PING_SHAPES[index]
    raw = bytearray()
    for y in range(size):
        raw.append(0)
        for x in range(size):
            r = g = b = n = 0
            for sy in range(ss):
                for sx in range(ss):
                    c = _ping_diamond(cols, (x + (sx + 0.5) / ss) / size * 2 - 1,
                                      (y + (sy + 0.5) / ss) / size * 2 - 1)
                    if c is not None:
                        r += c[0]; g += c[1]; b += c[2]; n += 1
            raw += bytes((round(r / n), round(g / n), round(b / n), round(255 * n / (ss * ss)))) if n else b"\0\0\0\0"

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def ping_icon(text):
    """-> (symbole, nom du style) pour un ping, ou None."""
    low = text.strip().lower()
    for i, (words, sym, _c) in enumerate(PING_ICONS):
        if any(low.startswith(w) for w in words):
            return sym, "ping_%d" % i
    return None


def replace_raid_marks(text):
    return _MARK_RE.sub(lambda m: RAID_MARKS[m.group(1).lower()], text)


# Liens de quete Questie : "[[18] Collecting Memories (168)]" (niveau + numero) -> "[Collecting Memories]",
# colore comme une quete. Le niveau et le numero encombraient la ligne et la traduction.
_QUESTIE_RE = re.compile(r"(?:\x02\w+\x03)?\[\[\d+[+]?\]\s*([^\[\]]+?)\s*\(\d+\)\](?:\x04)?")


def clean_questie(text):
    return _QUESTIE_RE.sub(lambda m: "\x02q\x03[%s]\x04" % m.group(1), text)


def calm_caps(t):
    """Message tout en MAJUSCULES -> minuscules (Google gardait des mots anglais : "portail TO DARN",
    "BROKE voleur VA SERRURER"). Les jetons de liens (Zl0x) sont retrouves sans tenir compte de la casse."""
    letters = [c for c in re.sub(r"Z[lq]\d+x", "", t) if c.isalpha()]
    if len(letters) < 10 or sum(c.isupper() for c in letters) < 0.8 * len(letters):
        return t
    low = re.sub(r"[a-z\u00e0-\u00ff]", lambda m: m.group(0).upper(), t.lower(), count=1)
    return re.sub(r"(?i)z([lq])(\d+)x", lambda m: "Z%s%sx" % (m.group(1).lower(), m.group(2)), low)


def split_links(text):
    """Texte de l'addon -> (texte brut sans marqueurs, [(segment, code ou None), ...])."""
    spans, pos = [], 0
    for m in LINK_RE.finditer(text):
        if m.start() > pos:
            spans.append((text[pos:m.start()], None))
        spans.append((m.group(2), m.group(1) if m.group(1) in LINK_COLORS else "o"))
        pos = m.end()
    if pos < len(text):
        spans.append((text[pos:], None))
    plain = "".join(seg for seg, _ in spans)
    return plain, spans


def color_brackets(trans, codes):
    """Colore les [liens] d'une traduction, dans l'ordre des liens du message d'origine.
    Si Google a change le nombre de crochets, on ne colore rien (mieux que de se tromper)."""
    found = list(BRACKET_RE.finditer(trans))
    if not codes or len(found) != len(codes):
        return [(trans, None)]
    out, pos = [], 0
    for m, code in zip(found, codes):
        if m.start() > pos:
            out.append((trans[pos:m.start()], None))
        out.append((m.group(0), code))
        pos = m.end()
    if pos < len(trans):
        out.append((trans[pos:], None))
    return out


def load_config():
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            cfg.update(json.load(f))
    except (OSError, ValueError):
        pass
    if cfg.get("theme") in THEME_REPLACED:      # theme retire en 2.0.6 : le plus proche a la place
        cfg["theme"] = THEME_REPLACED[cfg["theme"]]
    if not cfg.get("cover208"):                 # 2.0.8 : cache-bande active une fois pour tous (decochable)
        cfg["cover_band"], cfg["cover208"] = True, True
    return cfg


RISK_NOTICE_VER = 4   # a augmenter si le texte de l'avertissement change (il se reaffiche une fois)


def save_config(cfg):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


# --------------------------------------------------------------------------
# Lecture du log
# --------------------------------------------------------------------------
TS = re.compile(r"^\S+\s+(\d{1,2}:\d{2}):\d{2}(?:\.\d+)?\s+(.*)$")
RE_CHAN = re.compile(r"^\[(\d+)\.\s*([^\]]+)\]\s*\[?([^\]:]+?)\]?\s*:\s*(.*)$")
RE_GROUP = re.compile(r"^\[([^\]\d][^\]]*)\]\s*\[?([^\]:]+?)\]?\s*:\s*(.*)$")
RE_WHISPER = re.compile(r"^\[?([^\]\s]+)\]?\s+(?:whispers|chuchote|fl\u00fcstert|susurra)[^:]*:\s*(.*)$", re.I)
RE_SAY = re.compile(r"^\[?([^\]\s]+)\]?\s+(says|yells|dit|crie|sagt|schreit|dice|grita)[^:]*:\s*(.*)$", re.I)


def clean_name(n):
    return n.strip().strip("[]").split("-")[0]


def group_kind(label):
    l = label.lower()
    if "offic" in l:
        return "officer"
    if "guil" in l or "gilde" in l:
        return "guild"
    if "raid" in l:
        return "raid"
    return "party"


def parse(line):
    """-> (heure, type, nom_du_canal, auteur, texte) ou None"""
    line = line.strip()
    m = TS.match(line)
    if not m:
        return None
    hhmm, body = m.group(1), m.group(2)
    m = RE_CHAN.match(body)
    if m:
        chan = m.group(2)
        low = chan.lower()
        kind = "lfg" if ("looking" in low or "recherche" in low or "suche" in low) else "channel"
        return hhmm, kind, chan, clean_name(m.group(3)), m.group(4)
    m = RE_WHISPER.match(body)
    if m:
        return hhmm, "whisper", "Chuchote", clean_name(m.group(1)), m.group(2)
    m = RE_SAY.match(body)
    if m:
        kind = "yell" if m.group(2).lower() in ("yells", "crie", "schreit", "grita") else "say"
        return hhmm, kind, "Dire", clean_name(m.group(1)), m.group(3)
    m = RE_GROUP.match(body)
    if m:
        return hhmm, group_kind(m.group(1)), m.group(1), clean_name(m.group(2)), m.group(3)
    # format inconnu : on coupe au premier ": "
    mm = re.match(r"^(.*?)\s*:\s+(.+)$", body)
    if mm:
        left, text = mm.group(1), mm.group(2)
        names = re.findall(r"\[([^\]]+)\]", left)
        words = re.findall(r"[^\s\[\]]+", left)
        who = names[-1] if names else (words[-1] if words else "")
        if who and text.strip():
            return hhmm, "other", left, clean_name(who), text
    return None


# --------------------------------------------------------------------------
# Traduction (Google, sans installation)
# --------------------------------------------------------------------------
# translate.googleapis.com d'abord (c'est celle qui marche dans le navigateur), l'autre en dernier recours.
_GT_HOSTS = ("translate.googleapis.com", "translate.google.com")
# En-tete d'un vrai navigateur : avec un simple "Mozilla/5.0", Google renvoie plus vite des 429.
_GT_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36")
_gt_lock = threading.Lock()
_gt_last = [0.0]
_gt_cache = {}
_gt_pause = [0.0]          # apres un 429 : plus aucune requete jusqu'a cette heure (sinon Google prolonge le blocage)
GT_PAUSE = 120             # secondes (1er blocage)
# Pause qui s'allonge si Google rebloque peu apres (il "n'oublie" pas en 2 min) : 2, 5, 10, puis 20 min.
# Une heure sans blocage : on repart a 2 min. Pendant la pause, les secours (Bing...) traduisent.
GT_PAUSES = (120, 300, 600, 1200)
_gt_level = [-1, 0.0]      # palier de pause actuel (-1 = aucun blocage recent), heure du dernier blocage


# ---- Historique des services de traduction (services.txt) --------------------
# Par jour : combien de messages chaque service a traduits, et les incidents (Google bloque, en panne...).
# JAMAIS le texte des messages ni les pseudos : seulement des chiffres et des heures.
SERVICES_TXT = os.path.join(DATA_DIR, "services.txt")
SERVICES_JSON = os.path.join(DATA_DIR, "services.json")      # memes donnees, pour les relire au lancement
_svc_lock = threading.Lock()
_svc = {"days": {}, "events": []}
_svc_dirty = [False]
try:
    with open(SERVICES_JSON, "r", encoding="utf-8") as _f:
        _svc.update(json.load(_f))
except Exception:  # noqa
    pass


def svc_count(service):
    """Un message traduit par ce service ("google", "bing", "reverso", "yandex", "mymemory") ou "echec"."""
    day = time.strftime("%Y-%m-%d")
    with _svc_lock:
        d = _svc["days"].setdefault(day, {})
        d[service] = d.get(service, 0) + 1
        _svc_dirty[0] = True


def svc_event(text):
    """Un incident, avec la date et l'heure."""
    with _svc_lock:
        _svc["events"].append("%s  %s" % (time.strftime("%Y-%m-%d %H:%M"), text))
        del _svc["events"][:-200]                     # les 200 derniers seulement
        _svc_dirty[0] = True


def svc_save():
    """Ecrit services.json et services.txt (lisible au Bloc-notes). Appele toutes les 30 s et a la fermeture."""
    with _svc_lock:
        if not _svc_dirty[0]:
            return
        _svc_dirty[0] = False
        for old in sorted(_svc["days"])[:-30]:          # les 30 derniers jours seulement
            del _svc["days"][old]
        data = json.loads(json.dumps(_svc))
    try:
        with open(SERVICES_JSON, "w", encoding="utf-8") as f:
            json.dump(data, f)
        names = (("google", "Google"), ("bing", "Bing"), ("reverso", "Reverso"), ("yandex", "Yandex"),
                 ("mymemory", "MyMemory"), ("echec", "Echecs"))
        lines = ["WoW Traducteur %s - services de traduction utilises" % VERSION,
                 "(seulement des chiffres et des heures, jamais le texte des messages)", "",
                 "Messages traduits par jour :"]
        for day in sorted(data["days"], reverse=True):
            d = data["days"][day]
            lines.append("  %s   " % day + "   ".join("%s %d" % (lab, d.get(k, 0)) for k, lab in names))
        lines += ["", "Incidents (les plus recents en haut) :"]
        lines += ["  " + e for e in reversed(data["events"])] or ["  aucun"]
        with open(SERVICES_TXT, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except Exception:  # noqa
        pass


def _google(text, target, source="auto", timeout=8):
    """-> (traduction, langue_detectee). Google limite le nombre de requetes (erreur 429) :
    on espace les appels, on garde un cache et on reessaie apres une courte pause."""
    key = (text, target, source)
    with _gt_lock:
        if key in _gt_cache:
            return _gt_cache[key]
    reste = _gt_pause[0] - time.time()
    if reste > 0:
        raise RuntimeError("Google en pause (trop de requetes), reprise dans %d s" % reste)
    params = urllib.parse.urlencode({"client": "gtx", "sl": source, "tl": target, "dt": "t", "q": text})
    last_err = None
    for attempt in range(2):                           # 2 essais courts, puis les services de secours
        host = _GT_HOSTS[attempt]
        with _gt_lock:                                 # 0,3 s minimum entre deux requetes
            wait = 0.3 - (time.time() - _gt_last[0])
            if wait > 0:
                time.sleep(wait)
            _gt_last[0] = time.time()
        req = urllib.request.Request("https://%s/translate_a/single?%s" % (host, params),
                                     headers={"User-Agent": _GT_UA, "Accept": "*/*"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code == 429:
                break                                  # bloque : inutile d'insister, on passe au secours
            if e.code >= 500:                          # panne passagere chez Google (500, 502, 503...) :
                time.sleep(0.5)                        # on reessaie sur l'autre serveur, puis le secours
                continue
            break                                      # autre refus (400, 403...) : directement le secours
        except (urllib.error.URLError, OSError, ValueError) as e:
            # coupure reseau, delai depasse, reponse tronquee : on reessaie aussi
            last_err = e
            time.sleep(0.5)
            continue
        out = "".join(seg[0] for seg in data[0] if seg and seg[0])
        lang = data[2] if len(data) > 2 and isinstance(data[2], str) else "?"
        svc_count("google")
        with _gt_lock:
            if len(_gt_cache) > 500:
                _gt_cache.clear()
            _gt_cache[key] = (out, lang)
        return out, lang
    if getattr(last_err, "code", None) == 429:
        now = time.time()
        lvl, last = _gt_level
        if lvl < 0 or now - last > 3600:              # 1er blocage, ou une heure calme : 2 min
            lvl = 0
        elif now - _gt_pause[0] <= 900:               # rebloque moins de 15 min apres la fin de la pause
            lvl = min(lvl + 1, len(GT_PAUSES) - 1)    # -> pause plus longue
        pause = GT_PAUSES[lvl]
        _gt_level[0], _gt_level[1] = lvl, now
        _gt_pause[0] = now + pause
        svc_event("Google bloque (trop de demandes, erreur 429) : pause de %d min" % (pause // 60))
        raise RuntimeError("Google limite les requetes (429), pause de %d s" % pause)
    code = getattr(last_err, "code", None)
    raise RuntimeError("Google ne repond pas (%s)" % ("erreur %s" % code if code else
                                                      getattr(last_err, "reason", None) or last_err))


def _mymemory(text, target, source, timeout=8):
    """Service de secours gratuit (api.mymemory.translated.net), sans cle, ~5000 caracteres/jour."""
    out_lang = "?" if source == "auto" else source
    # "autodetect" d'abord ; si MyMemory le refuse : anglais (le plus courant), ou francais si on traduit vers l'anglais
    for src in ([("autodetect"), ("fr" if target == "en" else "en")] if source == "auto" else [source]):
        params = urllib.parse.urlencode({"q": text, "langpair": "%s|%s" % (src, target)})
        req = urllib.request.Request("https://api.mymemory.translated.net/get?" + params,
                                     headers={"User-Agent": _GT_UA})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
        rd = data.get("responseData") or {}
        out = (rd.get("translatedText") or "").strip()
        status = str(data.get("responseStatus"))
        if status == "200" and out and not out.upper().startswith("MYMEMORY WARNING"):
            det = rd.get("detectedLanguage") or (src if src != "autodetect" else out_lang)
            return out, str(det).lower().split("-")[0]
        if "MYMEMORY WARNING" in out.upper() or status == "429":
            raise RuntimeError("quota du jour atteint")
    raise RuntimeError("MyMemory a refuse la requete (%s)" % status)


# Secours quand Google bloque (1.9.8, essai) : Bing, Reverso, Yandex, puis MyMemory.
# Tous sans compte ni cle : on passe par l'acces qu'utilise leur propre site (comme pour Google).
# Fragile : si un service change son site ou demande un captcha, il echoue et on l'oublie 10 min.
# (Lingva retire : ses serveurs n'obtenaient plus rien de Google. Microsoft/Edge : ferme en 2026.)
import http.cookiejar
_MS_LANG = {"zh": "zh-Hans", "zh-cn": "zh-Hans", "zh-tw": "zh-Hant", "no": "nb", "iw": "he", "tl": "fil"}
_bing = {"opener": None, "ig": "", "iid": "", "key": "", "token": "", "at": 0.0, "n": 0}
_bing_lock = threading.Lock()


def _bing_setup(timeout):
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    req = urllib.request.Request("https://www.bing.com/translator", headers={"User-Agent": _GT_UA,
                                 "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8"})
    with op.open(req, timeout=timeout) as r:
        page = r.read().decode("utf-8", "replace")
    ig = re.search(r'IG:"([^"]+)"', page)
    iid = re.search(r'data-iid="([^"]+)"', page)
    ab = re.search(r'params_AbusePreventionHelper\s*=\s*\[\s*(\d+)\s*,\s*"([^"]+)"', page)
    if not (ig and ab):
        raise RuntimeError("page Bing inattendue (captcha ?)")
    _bing.update(opener=op, ig=ig.group(1), iid=(iid.group(1) if iid else "translator.5028"),
                 key=ab.group(1), token=ab.group(2), at=time.time(), n=0)


def _bing_translate(text, target, source, timeout=5):
    """Bing Traduction (moteur Microsoft) -> (traduction, langue_detectee)."""
    with _bing_lock:
        if not _bing["opener"] or time.time() - _bing["at"] > 1500:      # codes du site : refaits toutes les 25 min
            _bing_setup(timeout)
        _bing["n"] += 1
        url = "https://www.bing.com/ttranslatev3?isVertical=1&IG=%s&IID=%s.%d" % (_bing["ig"], _bing["iid"], _bing["n"])
        data = urllib.parse.urlencode({
            "fromLang": "auto-detect" if source in ("", "auto") else _MS_LANG.get(source, source),
            "to": _MS_LANG.get(target, target), "text": text, "token": _bing["token"], "key": _bing["key"],
        }).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers={
            "User-Agent": _GT_UA, "Content-Type": "application/x-www-form-urlencoded",
            "Referer": "https://www.bing.com/translator", "Origin": "https://www.bing.com"})
        try:
            with _bing["opener"].open(req, timeout=timeout) as r:
                raw = r.read().decode("utf-8", "replace")
        except Exception:
            _bing["opener"] = None                   # on recharge la page la prochaine fois
            raise
    try:
        data = json.loads(raw)
    except ValueError:
        _bing["opener"] = None
        raise RuntimeError("reponse illisible (captcha ?)")
    if isinstance(data, dict):                       # {"statusCode": 400...} : codes perimes
        _bing["opener"] = None
        raise RuntimeError("refus %s" % data.get("statusCode", "?"))
    item = data[0] if data else {}
    out = ((item.get("translations") or [{}])[0].get("text") or "").strip()
    if not out:
        raise RuntimeError("reponse vide")
    det = (item.get("detectedLanguage") or {}).get("language") or (source if source != "auto" else "?")
    return out, str(det).lower().split("-")[0]


# Reverso : codes de langue a 3 lettres, et seulement ces langues-la
_REV_LANG = {"en": "eng", "fr": "fra", "de": "ger", "es": "spa", "it": "ita", "pt": "por", "ru": "rus",
             "pl": "pol", "nl": "dut", "sv": "swe", "tr": "tur", "uk": "ukr", "ro": "rum", "ar": "ara",
             "he": "heb", "iw": "heb", "ja": "jpn", "ko": "kor", "zh": "chi", "zh-cn": "chi"}
_REV_BACK = {v: k for k, v in _REV_LANG.items()}


def _reverso(text, target, source, timeout=5):
    to = _REV_LANG.get(target)
    if not to:
        raise RuntimeError("langue %s non geree" % target)
    src = _REV_LANG.get(source) if source not in ("", "auto") else ("fra" if to == "eng" else "eng")
    if not src:
        raise RuntimeError("langue %s non geree" % source)
    body = json.dumps({"format": "text", "from": src, "to": to, "input": text,
                       "options": {"sentenceSplitter": True, "origin": "translation.web",
                                   "contextResults": False, "languageDetection": True}}).encode("utf-8")
    req = urllib.request.Request("https://api.reverso.net/translate/v1/translation", data=body, headers={
        "User-Agent": _GT_UA, "Content-Type": "application/json", "Accept": "application/json",
        "Origin": "https://www.reverso.net", "Referer": "https://www.reverso.net/"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    out = " ".join(t for t in (data.get("translation") or []) if t).strip()
    if not out:
        raise RuntimeError("reponse vide")
    det = ((data.get("languageDetection") or {}).get("detectedLanguage") or src)
    return out, _REV_BACK.get(det, det[:2])


_yandex = {"sid": "", "at": 0.0}
_yandex_lock = threading.Lock()


def _yandex_translate(text, target, source, timeout=5):
    with _yandex_lock:
        if not _yandex["sid"] or time.time() - _yandex["at"] > 1500:
            req = urllib.request.Request("https://translate.yandex.com/", headers={"User-Agent": _GT_UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                page = r.read().decode("utf-8", "replace")
            m = re.search(r"SID:\s*'([^']+)'", page) or re.search(r'"SID"\s*:\s*"([^"]+)"', page)
            if not m:
                raise RuntimeError("page Yandex inattendue (captcha ?)")
            _yandex["sid"] = ".".join(w[::-1] for w in m.group(1).split("."))
            _yandex["at"] = time.time()
        sid = _yandex["sid"]
    lang = target if source in ("", "auto") else "%s-%s" % (source, target)
    url = "https://translate.yandex.net/api/v1/tr.json/translate?" + urllib.parse.urlencode(
        {"id": sid + "-0-0", "srv": "tr-text", "lang": lang, "reason": "auto", "format": "text"})
    req = urllib.request.Request(url, data=urllib.parse.urlencode({"text": text, "options": "4"}).encode("utf-8"),
                                 headers={"User-Agent": _GT_UA, "Content-Type": "application/x-www-form-urlencoded",
                                          "Referer": "https://translate.yandex.com/"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        _yandex["sid"] = ""
        raise
    if data.get("code") != 200:
        _yandex["sid"] = ""
        raise RuntimeError("refus %s" % data.get("code"))
    out = " ".join(data.get("text") or []).strip()
    if not out:
        raise RuntimeError("reponse vide")
    det = str(data.get("lang") or "").split("-")[0] or (source if source != "auto" else "?")
    return out, det


_BACKUPS = (("bing", "Bing", _bing_translate), ("reverso", "Reverso", _reverso), ("yandex", "Yandex", _yandex_translate))
_backup_dead = {}      # service -> heure jusqu'a laquelle on ne l'essaie plus (10 min apres un echec)


def _svc_reason(e):
    """Raison courte pour l'historique : "Google en panne (erreur 500)", "Google bloque (429)"..."""
    m = re.search(r"\b(4\d\d|5\d\d)\b", str(e))
    if "en pause" in str(e) or (m and m.group(1) == "429"):
        return "Google en pause (bloque)"
    return "Google en panne (erreur %s)" % m.group(1) if m else "Google ne repond pas"


def google_translate(text, target, source="auto", timeout=8):
    """Google ; s'il bloque (429) ou ne repond pas : Bing, Reverso, Yandex, puis MyMemory."""
    try:
        return _google(text, target, source, timeout)
    except RuntimeError as e:
        paused = "en pause" in str(e) or "429" in str(e)    # Google bloque : deja note, pas un incident par message
        res, fails = None, []
        for key, name, fn in _BACKUPS:
            if _backup_dead.get(key, 0) > time.time():
                continue
            try:
                res = fn(text, target, source)
                svc_count(key)
                if not paused or fails:
                    svc_event("%s%s -> traduit par %s" % (_svc_reason(e), "".join(fails), name))
                break
            except Exception as eb:  # noqa
                _backup_dead[key] = time.time() + 600       # en panne / captcha : on l'oublie 10 min
                fails.append(", %s echoue (%s)" % (name, str(eb)[:50]))
        if res is None:
            try:
                res = _mymemory(text, target, source, 5)
                svc_count("mymemory")
                if not paused or fails:
                    svc_event("%s%s -> traduit par MyMemory" % (_svc_reason(e), "".join(fails)))
            except Exception as e2:  # noqa
                svc_count("echec")
                svc_event("ECHEC : aucun service ne repond (%s%s)" % (_svc_reason(e), "".join(fails)))
                raise RuntimeError("%s ; MyMemory : %s" % (e, e2))
        with _gt_lock:
            _gt_cache[(text, target, source)] = res
        return res


# Noms propres que Google prend pour des mots communs ("hogger" -> "porc"). Ils sont remplaces par
# un code avant l'envoi a Google puis remis tels quels dans la traduction. Ajoute les tiens ici.
LEX_NAMES = ["Hogger", "Kurzen"]       # "kurzen?" donnait "court?" (allemand)

# Donjons, raids, zones et villes (repris du Dictionary.lua de ChatFR) : masques comme LEX_NAMES,
# puis remplaces par leur nom francais (seulement quand la langue cible est le francais).
# "SFK" -> "Donjon d'Ombrecroc". Ajoute les tiens ici : "abreviation en minuscules": "nom francais".
LEX_PLACES = {
    # objets de camp de Forever (nom officiel francais, verifie en jeu)
    'tanning racks': 'chevalets de tannage', 'tanning rack': 'chevalet de tannage',
    # race de Forever (nom officiel Blizzard fr : Eolides / Eolide) et sa zone de depart ; "skybron" : faute vue en jeu
    'skyborne': '\u00c9olide', 'skyborn': '\u00c9olide', 'skybron': '\u00c9olide',
    'zephras isle': "\u00cele de Z\u00e9phras", 'zephras': 'Z\u00e9phras',
    'northshire valley': 'Vall\u00e9e de Comt\u00e9-du-Nord', 'northshire': 'Comt\u00e9-du-Nord',
    'rfc': 'Gouffre de Ragefeu', 'ragefire chasm': 'Gouffre de Ragefeu', 'wc': 'Cavernes des lamentations',
    'wailing caverns': 'Cavernes des lamentations', 'vc': 'Mortemines',
    'dm': 'Mortemines (ou Hache-tripes)', 'deadmines': 'Mortemines', 'deadmine': 'Mortemines', 'sfk': "Donjon d'Ombrecroc",
    'shadowfang keep': "Donjon d'Ombrecroc", 'bfd': 'Profondeurs de Brassenoire',
    'blackfathom deeps': 'Profondeurs de Brassenoire', 'stockades': 'La Prison', 'stocks': 'La Prison',
    'the stockade': 'La Prison', 'stockade': 'La Prison', 'gnomer': 'Gnomeregan',
    'gnomeregan': 'Gnomeregan', 'rfk': 'Kraal de Tranchebauge', 'razorfen kraul': 'Kraal de Tranchebauge',
    'sm': 'Monastère écarlate', 'scarlet monastery': 'Monastère écarlate',
    'sm gy': 'Monastère écarlate : cimetière', 'sm lib': 'Monastère écarlate : bibliothèque',
    'sm arm': 'Monastère écarlate : armurerie', 'sm cath': 'Monastère écarlate : cathédrale',
    'rfd': 'Souilles de Tranchebauge', 'razorfen downs': 'Souilles de Tranchebauge', 'uld': 'Uldaman',
    'ulda': 'Uldaman', 'uldaman': 'Uldaman', 'zf': "Zul'Farrak", "zul'farrak": "Zul'Farrak",
    'mara': 'Maraudon', 'maraudon': 'Maraudon', 'st': "Temple d'Atal'Hakkar",
    'sunken temple': "Temple d'Atal'Hakkar", "temple of atal'hakkar": "Temple d'Atal'Hakkar",
    'brd': 'Profondeurs de Blackrock', 'blackrock depths': 'Profondeurs de Blackrock',
    'lbrs': 'Pic Blackrock inférieur', 'ubrs': 'Pic Blackrock supérieur',
    'lower blackrock spire': 'Pic Blackrock inférieur', 'upper blackrock spire': 'Pic Blackrock supérieur',
    'brs': 'Pic Blackrock', 'strat': 'Stratholme', 'stratholme': 'Stratholme', 'scholo': 'Scholomance',
    'scholomance': 'Scholomance', 'dire maul': 'Hache-tripes', 'dme': 'Hache-tripes est',
    'dmw': 'Hache-tripes ouest', 'dmn': 'Hache-tripes nord', 'dm east': 'Hache-tripes est',
    'dm west': 'Hache-tripes ouest', 'dm north': 'Hache-tripes nord', 'mc': 'Cœur du Magma',
    'molten core': 'Cœur du Magma', 'bwl': "Repaire de l'Aile noire",
    'blackwing lair': "Repaire de l'Aile noire", 'zg': "Zul'Gurub", "zul'gurub": "Zul'Gurub",
    'aq20': "Ruines d'Ahn'Qiraj", 'aq40': "Temple d'Ahn'Qiraj", 'aq': "Ahn'Qiraj", 'ony': 'Onyxia',
    'onyxia': 'Onyxia', 'naxx': 'Naxxramas', 'naxxramas': 'Naxxramas', 'kara': 'Karazhan',
    'karazhan': 'Karazhan', 'gruul': 'Repaire de Gruul', 'mag': 'Magtheridon',
    'magtheridon': 'Magtheridon', 'ssc': 'Caverne du sanctuaire du Serpent', 'tk': 'Donjon de la Tempête',
    'tempest keep': 'Donjon de la Tempête', 'bt': 'Temple noir', 'black temple': 'Temple noir',
    'mh': "Sommet d'Hyjal", 'hyjal': "Sommet d'Hyjal", 'swp': 'Plateau du Puits de soleil',
    'sunwell': 'Puits de soleil', 'za': "Zul'Aman", "zul'aman": "Zul'Aman", 'ulduar': 'Ulduar',
    'toc': 'Épreuve du croisé', 'icc': 'Citadelle de la Couronne de glace', 'voa': "Caveau d'Archavon",
    'os': 'Sanctum Obsidien', 'eoe': "Œil de l'éternité", 'fl': 'Terres de Feu',
    'dragon soul': 'Âme des dragons', 'hellfire': 'Péninsule des Flammes infernales',
    'ramparts': 'Remparts des Flammes infernales', 'blood furnace': 'Fournaise du sang',
    'shattered halls': 'Salles brisées', 'slave pens': 'Les enclos aux esclaves',
    'underbog': 'Basse-tourbière', 'steamvault': 'Caveau de la vapeur', 'mana tombs': 'Tombes-mana',
    'auchenai crypts': 'Cryptes Auchenaï', 'sethekk halls': 'Salles des Sethekk',
    'shadow labyrinth': 'Labyrinthe des ombres', 'mechanar': 'Méchanar', 'botanica': 'Botanica',
    'arcatraz': 'Arcatraz', 'old hillsbrad': "Contreforts de Hautebrande d'antan",
    'black morass': 'Le Noir Marécage', 'magisters terrace': 'Terrasse des Magistères',
    'stormwind': 'Hurlevent', 'sw': 'Hurlevent', 'ironforge': 'Forgefer', 'darnassus': 'Darnassus',
    'exodar': 'Exodar', 'orgrimmar': 'Orgrimmar', 'org': 'Orgrimmar',
    'thunder bluff': 'Les Pitons-du-Tonnerre', 'tb': 'Les Pitons-du-Tonnerre', 'undercity': 'Fossoyeuse',
    'uc': 'Fossoyeuse', 'silvermoon': "Lune-d'argent", 'shattrath': 'Shattrath', 'dalaran': 'Dalaran',
    'booty bay': 'Baie-du-Butin', 'gadgetzan': 'Gadgetzan', 'ratchet': 'Cabestan', 'menethil': 'Menethil',
    'theramore': 'Theramore', 'auberdine': 'Auberdine', 'astranaar': 'Astranaar',
    'crossroads': 'Le Carrefour', 'the crossroads': 'Le Carrefour', 'xroads': 'Le Carrefour',
    'sentinel hill': 'Colline-aux-Sentinelles', 'goldshire': "Comté-de-l'Or", 'lakeshire': 'Bourg-du-Lac',
    'darkshire': 'Sombre-comté', 'southshore': 'Southshore', 'tarren mill': 'Moulin-de-Tarren',
    'brill': 'Brill', 'razor hill': 'Tranchecolline', 'valley of trials': 'Vallée des Épreuves',
    'elwynn forest': "Forêt d'Elwynn", 'elwynn': "Forêt d'Elwynn", 'westfall': "Marche de l'Ouest",
    'duskwood': 'Bois de la Pénombre', 'redridge': 'Les Carmines', 'redridge mountains': 'Les Carmines',
    'stranglethorn': 'Strangleronce', 'stranglethorn vale': 'Vallée de Strangleronce',
    'stv': 'Vallée de Strangleronce', 'sv': 'Vallée de Strangleronce', 'barrens': 'Les Tarides', 'the barrens': 'Les Tarides',
    'northern barrens': 'Tarides du nord', 'southern barrens': 'Tarides du sud', 'tanaris': 'Tanaris',
    'ungoro': "Un'Goro", "un'goro": "Un'Goro", "un'goro crater": "Cratère d'Un'Goro",
    'winterspring': "Berceau-de-l'Hiver", 'silithus': 'Silithus', 'felwood': 'Gangrebois',
    'ashenvale': 'Orneval', 'stonetalon': 'Les Serres-Rocheuses', 'desolace': 'Désolace',
    'feralas': 'Féralas', 'dustwallow': "Marécage d'Âprefange", 'dustwallow marsh': "Marécage d'Âprefange",
    'thousand needles': 'Mille pointes', 'azshara': 'Azshara', 'hillsbrad': 'Contreforts de Hautebrande',
    'hillsbrad foothills': 'Contreforts de Hautebrande', 'arathi': 'Arathi',
    'arathi highlands': "Hautes-terres d'Arathi", 'alterac': 'Alterac',
    'alterac mountains': "Montagnes d'Alterac", 'badlands': 'Terres ingrates',
    'searing gorge': 'Gorge des Vents brûlants', 'burning steppes': 'Steppes ardentes',
    'blasted lands': 'Terres foudroyées', 'swamp of sorrows': 'Marais des Chagrins',
    'deadwind pass': 'Défilé de Deuillevent', 'tirisfal': 'Clairières de Tirisfal',
    'tirisfal glades': 'Clairières de Tirisfal', 'silverpine': 'Forêt des Pins-Argentés',
    'silverpine forest': 'Forêt des Pins-Argentés', 'hinterlands': 'Les Hinterlands',
    'the hinterlands': 'Les Hinterlands', 'wetlands': 'Les Paluns', 'loch modan': 'Loch Modan',
    'dun morogh': 'Dun Morogh', 'teldrassil': 'Teldrassil', 'darkshore': 'Sombrivage',
    'moonglade': 'Reflet-de-Lune', 'mulgore': 'Mulgore', 'durotar': 'Durotar',
    'epl': "Maleterres de l'est", 'wpl': "Maleterres de l'ouest",
    'eastern plaguelands': "Maleterres de l'est", 'western plaguelands': "Maleterres de l'ouest",
    'plaguelands': 'Maleterres', 'eversong': 'Bois des Chants éternels', 'ghostlands': 'Orfraie',
    'azuremyst': 'Île de Brume-azur', 'bloodmyst': 'Île de Brume-sang',
    'hellfire peninsula': 'Péninsule des Flammes infernales', 'zangarmarsh': 'Marécage de Zangar',
    'terokkar': 'Forêt de Terokkar', 'nagrand': 'Nagrand', "blade's edge": 'Les Tranchantes',
    'blades edge': 'Les Tranchantes', 'netherstorm': 'Raz-de-Néant',
    'shadowmoon valley': "Vallée d'Ombrelune", 'northrend': 'Norfendre', 'outland': 'Outreterre',
    'kalimdor': 'Kalimdor', 'eastern kingdoms': "Royaumes de l'est", 'ek': "Royaumes de l'est",
    'azeroth': 'Azeroth', 'gg': 'bien joué',
}
# Jargon que les joueurs francais utilisent tel quel : masque comme LEX_NAMES pour que Google ne le
# traduise pas ("need heal" -> "besoin de heal", pas "besoin de soins").
LEX_KEEP = {"tank": "tank", "tanks": "tanks", "heal": "heal", "heals": "heals",
            "healer": "healer", "healers": "healers", "dps": "DPS",
            "gank": "gank", "ganked": "ganké", "ganking": "gank", "ganks": "gank",
            "boss": "boss", "bosses": "boss", "full": "full",
            "proc": "proc", "procs": "procs",   # "procs" -> "procédures" sinon
            "hunt": "hunt", "hunts": "hunts",
            "craft": "craft", "crafts": "crafts", "crafted": "crafté", "crafting": "craft",   # "artisanat" sinon
            "mob": "mob", "mobs": "mobs", "pull": "pull", "pulls": "pulls", "pulled": "pull",
            "rush": "rush", "rushes": "rushs"}   # "prison rush" : traversee rapide du donjon par un haut niveau   # chasseur, pas "chasse"   # "full for boss" -> "full pour le boss"
# Classes que Google traduit mal ("rogue" -> "voyou", "warlock" -> "sorcier") : nom francais du jeu.
LEX_CLASSES = {"holy priest": "pr\u00eatre Sacr\u00e9", "holy priests": "pr\u00eatres Sacr\u00e9", "holy pala": "paladin Sacr\u00e9",
               "holy paladin": "paladin Sacr\u00e9", "holy pally": "paladin Sacr\u00e9", "shadow priest": "pr\u00eatre Ombre",
               "disc priest": "pr\u00eatre Discipline", "resto druid": "druide Restauration", "resto shaman": "chaman Restauration",
               "enchanter": "enchanteur", "enchanters": "enchanteurs", "rogue": "voleur", "rogues": "voleurs", "warlock": "démoniste", "warlocks": "démonistes",
               "mage": "mage", "mages": "mages"}      # "mage?" donnait "magicien ?"
# "tips" = pourboire (Commerce : "tips optional") ; Google donnait "conseils facultatifs"
LEX_TIPS = {}
for _t in ("tip", "tips", "gratuity", "gratuities"):   # "tips" devient "gratuities" avant Google
    LEX_TIPS.update({_t + " optional": "pourboire facultatif", _t + " appreciated": "pourboire apprécié",
                     _t + " welcome": "pourboire bienvenu", _t + " accepted": "pourboire accepté",
                     _t + " not needed": "pas besoin de pourboire", "no " + _t + " needed": "pas besoin de pourboire",
                     _t + " not required": "pourboire pas obligatoire", "no " + _t + " required": "pourboire pas obligatoire",
                     _t + " are welcome": "pourboire bienvenu", _t + " are appreciated": "pourboire apprécié"})
# Enchantements et stats : nom francais du jeu ("Got FIERY WEP" restait en anglais, "+2 End" donnait "+2 Fin")
# Metiers : nom du jeu ("leatherworker" donnait "maroquinier")
LEX_PROFS = {"leatherworker": "travailleur du cuir", "leatherworkers": "travailleurs du cuir",
             "leatherworking": "Travail du cuir", "skinner": "dépeceur", "skinners": "dépeceurs",
             "skinning": "Dépeçage", "lockbox": "coffret verrouillé", "lockboxes": "coffrets verrouillés",
             "junkbox": "coffret", "junkboxes": "coffrets",
             # "with scroll" donnait "avec defilement" : un scroll du jeu est un parchemin
             "scroll": "parchemin", "scrolls": "parchemins", "scrol": "parchemin", "scrols": "parchemins",
             # "tailor" = couturier dans le jeu (Google : "tailleur", "LF Tailoring" -> "une confection")
             "tailor": "couturier", "tailors": "couturiers", "tailoring": "Couture",
             # "the new retail" = la version actuelle de WoW (Google : "commerce de detail")
             "retail": "retail",
             # "tethis anyone?" : le raptor Tethis (Google : "ca, ca veut dire quelqu'un ?")
             "tethis": "T\u00e9this",
             "arcanite bar": "barre d'arcanite", "arcanite bars": "barres d'arcanite",
             # "morbant fell anyone?" : Morbent Fel (Google : "quelqu'un est tombe morbant ?")
             "morbent fel": "Morbent Fel", "morbant fel": "Morbent Fel", "morbent": "Morbent Fel"}
LEX_ENCHANTS = {"fiery weapon": "Arme flamboyante", "fiery weapons": "Arme flamboyante", "crusader": "Croisé",
                "cursader": "Crois\u00e9", "crusdaer": "Crois\u00e9", "fiery": "Arme flamboyante",
                "firey weapon": "Arme flamboyante", "firey": "Arme flamboyante",   # Google : "arme a feu"
                "stamina": "Endurance", "stam": "Endurance",
                # "/w me" : le jeu dit "chuchoter" (Google : "murmure-moi")
                "whisper me": "chuchote-moi", "whisper him": "chuchote-lui", "whisper her": "chuchote-lui",
                # "twink" = perso bas niveau tres equipe, dit pareil en francais (Google : "minet")
                "twink": "twink", "twinks": "twinks", "twinking": "twink", "twinked": "twink\u00e9",
                # rouleaux d'etoffe (Google : "boulons de lin")
                "linen bolts": "Rouleau de lin", "linen bolt": "Rouleau de lin", "bolts of linen": "Rouleau de lin",
                "bolt of linen": "Rouleau de lin", "bolt of linen cloth": "Rouleau de lin",
                "wool bolts": "Rouleau de laine", "wool bolt": "Rouleau de laine", "bolt of woolen cloth": "Rouleau de laine",
                "silk bolts": "Rouleau de soie", "silk bolt": "Rouleau de soie", "bolt of silk cloth": "Rouleau de soie",
                "mageweave bolts": "Rouleau de tisse-mage", "bolt of mageweave": "Rouleau de tisse-mage",
                "runecloth bolts": "Rouleau d'\u00e9toffe runique", "bolt of runecloth": "Rouleau d'\u00e9toffe runique",
                # "lesser boots speed" : Google donnait "vitesse de demarrage moindre" (boots = demarrage)
                "lesser boots speed": "Vitesse mineure (bottes)", "minor boots speed": "Vitesse mineure (bottes)",
                "boots speed": "Vitesse mineure (bottes)", "boot speed": "Vitesse mineure (bottes)",
                "boots minor speed": "Vitesse mineure (bottes)", "minor speed boots": "Vitesse mineure (bottes)",
                "speed boots": "Vitesse mineure (bottes)", "minor speed": "Vitesse mineure",
                "boots - minor speed": "Vitesse mineure (bottes)", "boots: minor speed": "Vitesse mineure (bottes)"}
# "dm me" / "dm pls" = message prive, pas les Mortemines.
# 2.0.7 : "DM Prices", "// DM" en fin de message = message prive aussi
_PLACE_NOT_BEFORE = {"dm": r"(?!\s*(?:me|him|her|them|u|you|pls|plz|prices?|for|if|or|with)\b)",
                     # "sv hunter" = chasseur Survie, pas la Vallee de Strangleronce
                     "sv": r"(?!\s*(?:hunters?|hunts?|spec|build|talents?)\b)"}


LEX_PLACES_FOREIGN = {
    # fautes de frappe ("trisfal glades" -> "clairieres de Trisfal")
    'trisfal glades': 'Clairi\u00e8res de Tirisfal', 'trisfal': 'Clairi\u00e8res de Tirisfal',
    # noms allemands et espagnols ("TODESMINE" = Mortemines)
    'todesminen': 'Mortemines', 'todesmine': 'Mortemines', 'burg schattenfang': "Donjon d'Ombrecroc",
    'das verlies': 'La Prison', 'verlies': 'La Prison', 'h\u00f6hlen des wehklagens': 'Cavernes des lamentations',
    'tiefschwarze grotte': 'Profondeurs de Brassenoire', 'scharlachrotes kloster': 'Monast\u00e8re \u00e9carlate',
    'flammenschlund': 'Gouffre de Ragefeu', 'minas de la muerte': 'Mortemines',
    'castillo de colmillo oscuro': "Donjon d'Ombrecroc", 'las mazmorras': 'La Prison',
    'cuevas de los lamentos': 'Cavernes des lamentations', 'monasterio escarlata': 'Monast\u00e8re \u00e9carlate',
    # fautes de frappe courantes (ici : jamais reprises dans les reponses vers l'anglais)
    'stackades': 'La Prison', 'stackade': 'La Prison', 'stokades': 'La Prison', 'stockdes': 'La Prison',
    'darna': 'Darnassus', 'darnas': 'Darnassus', 'darnasus': 'Darnassus',
    'dranasus': 'Darnassus', 'darnassuss': 'Darnassus', 'darnasuss': 'Darnassus', 'iron forge': 'Forgefer',
}
LEX_PLACES_EN = dict(LEX_PLACES)        # cles anglaises seulement (pour la table francais -> anglais)
LEX_PLACES.update(LEX_PLACES_FOREIGN)


def _name_re(name):
    """Regex d'un nom propre qui tolere les lettres repetees ("hoggeer", "hoggerr")."""
    return "".join(re.escape(c) + "+" for c in name.lower())


def _protected(target):
    """{nom ou abreviation: texte remis apres Google}, les plus longs d'abord ("sm gy" avant "sm")."""
    d = {n: n for n in LEX_NAMES}
    if (target or "").lower() == "fr":
        d.update(LEX_PLACES)
        d.update(LEX_KEEP)
        d.update(LEX_CLASSES)
        d.update(LEX_ENCHANTS)
        d.update(LEX_TIPS)
        d.update(LEX_PROFS)
    return dict(sorted(d.items(), key=lambda kv: len(kv[0]), reverse=True))


def _names_pattern(target):
    names = _protected(target)
    if not names:
        return None
    return r"(?<!\w)(?:%s)(?!\w)" % "|".join(_name_re(n) + _PLACE_NOT_BEFORE.get(n.lower(), "")
                                             for n in names)


def google_translate_safe(text, target, source="auto", timeout=8):
    """Comme google_translate, mais sans laisser Google traduire les noms de LEX_NAMES / LEX_PLACES."""
    found = {}
    names = _protected(target)
    pat = _names_pattern(target)

    # 2.0.7 : message serbe / croate / polonais... : leurs petits mots ne sont pas des abreviations de WoW
    # ("za" = pour, pas Zul'Aman)
    slavic = bool(re.search("[\u010d\u0107\u0161\u017e\u0111\u010c\u0106\u0160\u017d\u0110\u0142\u0105\u0119\u0144\u015b\u017a\u017c]", text))

    def mask(m):
        if slavic and len(m.group(0)) <= 3:
            return m.group(0)
        # "... // DM" (annonce d'artisan) = ecris-moi en prive, pas les Mortemines
        if m.group(0).lower() == "dm" and re.search(r"//\s*$", m.string[:m.start()]):
            return m.group(0)
        key = "Zq%dx" % len(found)
        found[key] = next(v for n, v in names.items() if re.fullmatch(_name_re(n), m.group(0), re.I))
        return key
    if pat:
        text = re.sub(pat, mask, text, flags=re.I)
    out, lang = google_translate(text, target, source, timeout)
    for key, name in found.items():
        out = re.sub(re.escape(key), lambda _m, n=name: n, out, flags=re.I)
    return out, lang


# Quand TU ecris en francais : on garde le jargon (tank, heal...) et on remplace les donjons par leur
# nom anglais, connu de tous ("Mortemines" -> "Deadmines" et pas "mina de muerte").
OUT_JARGON = ["tank", "tanks", "heal", "heals", "healer", "healers", "dps", "pull", "mob", "mobs", "boss",
              "full", "proc", "procs", "hunt", "gank", "lfg", "lfm", "wts", "wtb", "pst", "gg", "afk", "brb"]


def _fr_to_en_places():
    best = {}
    for k, v in LEX_PLACES_EN.items():
        if "(" in v or len(k) < 5 or not re.fullmatch(r"[a-z' ]+", k) or max(len(w) for w in k.split()) < 4 \
                or k.startswith(("sm ", "dm ")):
            continue
        if len(k) > len(best.get(v.lower(), "")):
            best[v.lower()] = k
    def nice(en):          # "swamp of sorrows" -> "Swamp of Sorrows", "blade's edge" -> "Blade's Edge"
        out = []
        for i, w in enumerate(en.split()):
            if i and w in ("of", "the"):
                out.append(w)
                continue
            parts = w.split("'")
            out.append("'".join([parts[0][:1].upper() + parts[0][1:]] +
                                [q if q == "s" else q[:1].upper() + q[1:] for q in parts[1:]]))
        return " ".join(out)
    return {fr: nice(en) for fr, en in best.items()}


OUT_PLACES = _fr_to_en_places()
# Noms des donjons dans le jeu espagnol / allemand (sinon : nom anglais, compris partout)
OUT_PLACES_LANG = {
    "es": {"Deadmines": "Minas de la Muerte", "The Stockade": "Las Mazmorras",
           "Shadowfang Keep": "Castillo de Colmillo Oscuro", "Wailing Caverns": "Cuevas de los Lamentos",
           "Scarlet Monastery": "Monasterio Escarlata", "Ragefire Chasm": "Sima \u00cdgnea",
           "Dire Maul": "La Masacre", "Blackfathom Deeps": "Cavernas de Brazanegra"},
    "de": {"Deadmines": "Die Todesminen", "The Stockade": "Das Verlies", "Shadowfang Keep": "Burg Schattenfang",
           "Wailing Caverns": "Die H\u00f6hlen des Wehklagens", "Scarlet Monastery": "Das Scharlachrote Kloster",
           "Ragefire Chasm": "Der Flammenschlund", "Dire Maul": "D\u00fcsterbruch",
           "Blackfathom Deeps": "Die Tiefschwarze Grotte"},
}
_ACC = {"e": "[e\u00e9\u00e8\u00ea\u00eb]", "a": "[a\u00e0\u00e2]", "o": "[o\u00f4]", "u": "[u\u00f9\u00fb]",
        "i": "[i\u00ee\u00ef]", "c": "[c\u00e7]"}
_ACC_BASE = str.maketrans("\u00e9\u00e8\u00ea\u00eb\u00e0\u00e2\u00f4\u00f9\u00fb\u00ee\u00ef\u00e7", "eeeeaaouuiic")


def _loose(name):
    """'Hache-tripes' -> motif qui accepte 'hache tripe', 'hachetripes', 'Hache-Tripes'..."""
    words = re.split(r"[\s\-]+", name.lower().translate(_ACC_BASE))
    out = []
    for w in words:
        w = w[:-1] if len(w) > 3 and w.endswith("s") else w
        out.append("".join(_ACC.get(ch, re.escape(ch)) for ch in w) + ("s?" if len(w) > 2 else ""))
    return r"[\s\-]*".join(out)


def _out_key(w):
    """Retrouve le nom francais de la table a partir de ce que tu as tape."""
    k = re.sub(r"[\s\-]+", " ", w.lower().translate(_ACC_BASE))
    for fr in OUT_PLACES:
        if re.fullmatch(_loose(fr), w, re.I):
            return fr
    return None


_OUT_RE = re.compile(r"(?<![\w'])(" + "|".join(_loose(n) for n in sorted(list(OUT_PLACES) + OUT_JARGON, key=len, reverse=True))
                     + r")(?![\w'])", re.I)


LANGUAGETOOL_URL = "https://api.languagetool.org/v2/check"

# Fautes "au son" frequentes que le correcteur en ligne ne retrouve pas bien (mot trop loin du vrai).
# Seulement des mots SANS ambiguite : "sa" -> "ca" n'y est pas ("sa quete" est juste).
PHONETIC_FR = {
    # mots de tous les jours
    "ojourdui": "aujourd'hui", "ojourd'hui": "aujourd'hui", "aujourdui": "aujourd'hui", "ajourdui": "aujourd'hui",
    "aujourdhui": "aujourd'hui", "aujourd hui": "aujourd'hui",
    "kel": "quel", "kelle": "quelle", "kels": "quels", "kelles": "quelles", "ke": "que", "ki": "qui",
    "koi": "quoi", "keske": "qu'est-ce que", "kesk": "qu'est-ce que", "kesque": "qu'est-ce que",
    "kan": "quand", "koman": "comment", "coman": "comment", "coment": "comment", "pourkoi": "pourquoi",
    "pourquoit": "pourquoi", "conbien": "combien", "kombien": "combien",
    "quelqun": "quelqu'un", "kelkun": "quelqu'un", "quelquun": "quelqu'un", "quelquechose": "quelque chose",
    "kelke chose": "quelque chose",
    "jsui": "je suis", "jsuis": "je suis", "chui": "je suis", "chuis": "je suis", "jesui": "je suis",
    "jvais": "je vais", "jveux": "je veux", "jpeux": "je peux", "jsais": "je sais",
    "chépa": "je sais pas", "chepa": "je sais pas", "chaipa": "je sais pas", "chaipas": "je sais pas",
    "bocou": "beaucoup", "boucou": "beaucoup", "bocoup": "beaucoup", "beaucou": "beaucoup", "beaucoups": "beaucoup",
    "tanpi": "tant pis", "tempi": "tant pis", "sava": "\u00e7a va", "sa va": "\u00e7a va",
    "sa vas": "\u00e7a va", "\u00e7a vas": "\u00e7a va", "ca vas": "\u00e7a va", "dormie": "dormi",
    # "sa" devant un pronom ou "fait" ne peut pas etre "sa" (sa quete) : c'est "ca"
    "sa me": "\u00e7a me", "sa te": "\u00e7a te", "sa nous": "\u00e7a nous", "sa vous": "\u00e7a vous",
    "sa fait": "\u00e7a fait", "sai": "sais", "apel": "appelle", "apelle": "appelle", "apeler": "appeler",
    # verbe apres "tu" / "je" : jamais "peu" (tu peux), "appel moi" -> "appelle-moi" (exemples reels)
    "tu peu": "tu peux", "je peu": "je peux", "peuc": "peux", "des que": "d\u00e8s que",
    "tu va": "tu vas", "pigpompe": "ping-pong", "pingpong": "ping-pong", "pinpong": "ping-pong",
    "aux ping-pong": "au ping-pong", "aux ping pong": "au ping-pong",
    "je les depuis": "je les ai depuis", "depuis de moi": "depuis un mois", "depuis de mois": "depuis un mois",
    "apel mois": "appelle-moi", "apel moi": "appelle-moi", "apelle mois": "appelle-moi", "apelle moi": "appelle-moi",
    "appel mois": "appelle-moi", "appel moi": "appelle-moi", "appelle mois": "appelle-moi", "appelle moi": "appelle-moi",
    "mintenan": "maintenant", "maintenan": "maintenant", "maintenent": "maintenant", "mintenant": "maintenant",
    "dacor": "d'accord", "dacord": "d'accord", "daccord": "d'accord",
    "vraimen": "vraiment", "vrément": "vraiment", "vrèment": "vraiment",
    "parske": "parce que", "parsk": "parce que", "parceque": "parce que", "pasque": "parce que",
    "jamé": "jamais", "jamai": "jamais", "pluto": "plut\u00f4t", "toujour": "toujours", "toujoure": "toujours",
    "peutetre": "peut-\u00eatre", "peut etre": "peut-\u00eatre", "petetre": "peut-\u00eatre",
    "ossi": "aussi", "osi": "aussi", "oci": "aussi", "tro": "trop", "mieu": "mieux", "apré": "apr\u00e8s",
    "deja": "d\u00e9j\u00e0", "déja": "d\u00e9j\u00e0", "labas": "l\u00e0-bas", "bientot": "bient\u00f4t",
    "abientot": "\u00e0 bient\u00f4t", "orevoir": "au revoir", "aurevoir": "au revoir",
    "toutalheure": "tout \u00e0 l'heure", "enfaite": "en fait", "enfète": "en fait", "malgrès": "malgr\u00e9",
    "parmis": "parmi", "lontemps": "longtemps", "longtant": "longtemps", "bezoin": "besoin",
    "escuse": "excuse", "mersi": "merci", "desole": "d\u00e9sol\u00e9",
    # mots du jeu
    "kete": "qu\u00eate", "kète": "qu\u00eate", "kête": "qu\u00eate", "ketes": "qu\u00eates",
    "nivo": "niveau", "nivos": "niveaux", "armur": "armure", "donjont": "donjon",
}
# pas colle a une lettre, une apostrophe ou un tiret : "Ki-Ra" (un nom) reste tel quel
_PHONETIC_RE = re.compile(r"(?<![\w'-])(" + "|".join(sorted(map(re.escape, PHONETIC_FR), key=len, reverse=True))
                          + r")(?![\w'-])", re.I)


def phonetic_fix(text, done=None):
    """Remplace les fautes "au son" de la liste. -> (texte, nombre de remplacements).
    `done` (liste) recoit les mots mis a la place, pour que le correcteur en ligne n'y touche plus."""
    count = [0]

    def sub(m):
        count[0] += 1
        new = PHONETIC_FR[m.group(1).lower()]
        if done is not None:
            done.append(new)
        return new[:1].upper() + new[1:] if m.group(1)[:1].isupper() else new
    text = _PHONETIC_RE.sub(sub, text)
    return _PHONETIC_RE.sub(sub, text), count[0]     # 2e passage : "aux pigpompe" -> "aux ping-pong" -> "au ping-pong"


# Regles du correcteur en ligne qu'on ignore : la majuscule en debut de phrase (dans un tchat, personne
# n'en met, et ca n'aide pas a se faire comprendre).
_LT_SKIP_RULES = ("UPPERCASE_SENTENCE_START",)


def _wow_words():
    """Mots a ne jamais "corriger" : noms des zones, villes et donjons (francais et anglais)."""
    words = set()
    # abreviations de tchat : tapees expres, ce ne sont pas des fautes
    words.update(w.lower() for w in OUT_JARGON)
    words.update(("lol", "mdr", "ptdr", "xd", "gg", "wp", "ty", "thx", "np", "ok", "omg", "jsp", "stp", "svp",
                  "slt", "bcp", "tkt", "dsl", "cc", "bjr", "bsr", "pk", "pq", "mp", "inv", "grp", "pt", "lvl",
                  "up", "rez", "buff", "loot", "quest", "afk", "brb", "re", "wb", "bg", "pvp", "pve", "hs"))
    words.update(FR_SLANG)                 # argot francais (cv, tlm, mtn...) : "cv" devenait "cavé"
    for src in (LEX_PLACES.keys(), LEX_PLACES.values(), OUT_PLACES.keys(), OUT_PLACES.values(), LEX_NAMES):
        for v in src:
            for w in re.split(r"[\s:()]+", str(v).lower()):
                if len(w) > 2:
                    words.add(w)
    return words


_WOW_WORDS = None


def correct_text(text, lang="fr", timeout=8, keep=(), keep_phrases=()):
    """Correction d'orthographe et de grammaire (LanguageTool, gratuit, sans compte ni cle).
    Ne touche pas aux noms propres (mot avec une majuscule : Hurlevent, Ki-Ra), aux noms du jeu (meme
    ecrits en minuscules) ni aux pseudos de `keep`. -> (texte corrige, nombre de corrections)."""
    global _WOW_WORDS
    if _WOW_WORDS is None:
        _WOW_WORDS = _wow_words()
    protect = _WOW_WORDS | {k.lower() for k in keep if k}
    data = urllib.parse.urlencode({"text": text, "language": lang}).encode("utf-8")
    req = urllib.request.Request(LANGUAGETOOL_URL, data=data, headers={"User-Agent": "WoW-Traducteur"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        res = json.loads(r.read().decode("utf-8"))
    # passages deja corriges par la liste "au son" ("ça va") : on n'y touche plus ("ça va je" -> "cavé-je")
    locked = []
    for ph in set(p for p in keep_phrases if p):
        locked += [(x.start(), x.end()) for x in re.finditer(r"(?<!\w)" + re.escape(ph) + r"(?!\w)", text, re.I)]
    fixes = 0
    for m in sorted(res.get("matches", []), key=lambda m: m["offset"], reverse=True):   # de la fin au debut
        reps = m.get("replacements") or []
        if not reps:
            continue
        rule = m.get("rule") or {}
        if rule.get("id") in _LT_SKIP_RULES:
            continue
        a, n = m["offset"], m["length"]
        orig, new = text[a:a + n], reps[0]["value"]
        words = [w.lower() for w in re.findall(r"[\w'-]+", orig)]
        if rule.get("issueType") == "misspelling":
            if any(c.isupper() for c in orig):          # nom propre (Hurlevent, Ki-Ra, un pseudo) : on laisse
                continue
            if new[:1].isupper():                       # "sav" -> "Save" : proposition de nom propre, on laisse
                continue
        if any(w in protect for w in words):            # nom du jeu ou pseudo, meme en minuscules
            continue
        if any(a < e and a + n > b0 for b0, e in locked):   # chevauche un passage garde
            continue
        text = text[:a] + new + text[a + n:]
        fixes += 1
    return text, fixes


def translate_out(text, target, source):
    """Traduit ce que tu ecris, sans abimer le jargon de jeu ni les noms de donjons."""
    found = {}

    def mask(m):
        w = m.group(0)
        key = "Zq%dx" % len(found)
        fr = _out_key(w)
        en = OUT_PLACES.get(fr) if fr else None
        found[key] = OUT_PLACES_LANG.get(target, {}).get(en, en) if en else w
        return key
    masked = _OUT_RE.sub(mask, text) if source == "fr" else text
    out, lang = google_translate(masked, target, source)
    for key, val in found.items():
        out = re.sub(re.escape(key), lambda _m, v=val: v, out, flags=re.I)
    return out, lang


def has_protected_name(text, target="fr"):
    pat = _names_pattern(target)
    return bool(pat) and bool(re.search(pat, text, re.I))


# --------------------------------------------------------------------------
# Pont image : l'addon dessine une bande de cases colorees en haut a gauche de
# l'ecran de WoW (64 x 16 cases de 6 px, 3 bits par case). On la lit par capture d'ecran.
# --------------------------------------------------------------------------
B_COLS, B_ROWS, B_CELL = 64, 16, 6   # 16 lignes depuis ChatFR 1.5 (12 avant : les longs messages etaient coupes)
B_W, B_H = B_COLS * B_CELL, B_ROWS * B_CELL
B_MAGIC = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 1)]
B_SEARCH = 48     # decalage maximal cherche (pixels) : la bande est a ~12 px du coin


def _lvl(v):
    """0..255 -> 0 ou 1. L'ecran deforme les couleurs (rouge pur -> 255,26,66 ; vert -> 0,229,0) :
    deux niveaux seulement, seuil au milieu."""
    return 1 if v >= 128 else 0


def _cell(buf, width, x0, y0):
    sr = sg = sb = 0
    for dy in (0, 1):
        for dx in (0, 1):
            p = ((y0 + dy) * width + x0 + dx) * 4
            sb += buf[p]
            sg += buf[p + 1]
            sr += buf[p + 2]
    return _lvl(sr // 4), _lvl(sg // 4), _lvl(sb // 4)


B_PMIN, B_PMAX = 3.0, 10.0   # taille de case acceptee : jeu etire (resolution perso) ou echelle de rendu reduite


def _cell_at(buf, width, ox, oy, i, p=B_CELL):
    c, r = i % B_COLS, i // B_COLS
    return _cell(buf, width, int(ox + (c + 0.5) * p) - 1, int(oy + (r + 0.5) * p) - 1)


def bridge_magic_ok(buf, width, ox, oy, p=B_CELL):
    return all(_cell_at(buf, width, ox, oy, i, p) == B_MAGIC[i] for i in range(len(B_MAGIC)))


def decode_bridge(buf, width, ox=0, oy=0, p=B_CELL):
    """buf : pixels BGRA. -> (seq, payload) ou None si pas de signal / paquet corrompu.
    p : taille d'une case en pixels (6, ou autre si le jeu est etire a l'ecran)."""
    height = len(buf) // (4 * width)
    if ox < 0 or oy < 0 or int(ox + (B_COLS - 0.5) * p) >= width or int(oy + (B_ROWS - 0.5) * p) >= height:
        return None
    if not bridge_magic_ok(buf, width, ox, oy, p):
        return None
    bits = nbits = 0
    out = bytearray()
    for i in range(len(B_MAGIC), B_COLS * B_ROWS):
        r, g, b = _cell_at(buf, width, ox, oy, i, p)
        bits = (bits << 3) | (r << 2) | (g << 1) | b
        nbits += 3
        while nbits >= 8:
            nbits -= 8
            out.append((bits >> nbits) & 0xFF)
        bits &= (1 << nbits) - 1
    seq = out[0]
    n = (out[1] << 8) | out[2]
    crc = (out[3] << 8) | out[4]
    if n > len(out) - 5:
        return None
    payload = bytes(out[5:5 + n])
    if binascii.crc_hqx(payload, 0) != crc:
        return None
    return seq, payload


def find_bridge_offset(buf, width, height, maxd=None):
    """Cherche la bande (cases de 6 px) ; renvoie le decalage qui vise le CENTRE des cases (milieu
    de la plage de decalages qui reconnaissent la bande), plus sur face au flou des bords."""
    ymax, xmax = height - B_H, width - B_W
    if maxd is not None:
        ymax, xmax = min(ymax, maxd), min(xmax, maxd)
    for dy in range(0, ymax + 1):
        for dx in range(0, xmax + 1):
            if bridge_magic_ok(buf, width, dx, dy):
                dx2 = dx
                while dx2 + 1 <= xmax and bridge_magic_ok(buf, width, dx2 + 1, dy):
                    dx2 += 1
                mx = (dx + dx2) // 2
                dy2 = dy
                while dy2 + 1 <= ymax and bridge_magic_ok(buf, width, mx, dy2 + 1):
                    dy2 += 1
                return mx, (dy + dy2) // 2
    return None


def _cls(buf, width, x, y):
    """Couleur d'un pixel en 3 bits (rouge, vert, bleu allume ou non)."""
    q = (y * width + x) * 4
    return (4 if buf[q + 2] >= 128 else 0) | (2 if buf[q + 1] >= 128 else 0) | (1 if buf[q] >= 128 else 0)


def _magic_coarse(buf, width, height):
    """Repere a l'oeil les 4 cases rouge, vert, bleu, blanc, quelle que soit leur taille.
    -> (x, y, p) : bord gauche et haut de la case rouge, taille approchee d'une case."""
    want = (4, 2, 1, 7)
    for y in range(height):
        runs, prev, start = [], None, 0
        for x in range(width):
            k = _cls(buf, width, x, y)
            if k != prev:
                if prev is not None:
                    runs.append((prev, start, x - start))
                prev, start = k, x
        runs.append((prev, start, width - start))
        for i, (k, s, n) in enumerate(runs):
            if k != 4 or not 2 <= n <= B_PMAX + 3:
                continue
            found, j = [(k, s, n)], i + 1
            while len(found) < 4 and j < len(runs):
                k2, s2, n2 = runs[j]
                if k2 == want[len(found)] and n2 >= 2:
                    found.append(runs[j])
                elif n2 > 2:              # plus qu'un pixel de flou entre deux cases : rate
                    break
                j += 1
            if len(found) < 4:
                continue
            p = (found[3][1] - s) / 3.0
            if not B_PMIN <= p <= B_PMAX or any(abs(f[2] - p) > max(2.0, 0.35 * p) for f in found[:3]):
                continue
            xc, top = s + n // 2, y
            while top > 0 and _cls(buf, width, xc, top - 1) == 4:
                top -= 1
            return s, top, p
    return None


def _fit_grid(buf, width, height, x0, y0, p0):
    """Affine la taille des cases et la position de la grille avec tous les bords entre cases
    (un decalage de 0,4 px par case fait 25 px au bout d'une ligne : il faut etre precis)."""
    xs, ys = [], []
    xe = min(width, int(x0 + B_COLS * p0 * 0.97))
    ye = min(height, int(y0 + B_ROWS * p0 * 0.97))
    for r in range(B_ROWS):
        y = int(y0 + (r + 0.5) * p0)
        if y >= ye:
            break
        prev = _cls(buf, width, int(x0), y)
        for x in range(int(x0) + 1, xe):
            k = _cls(buf, width, x, y)
            if k != prev:
                xs.append(x)
                prev = k
    for c in range(B_COLS):
        x = int(x0 + (c + 0.5) * p0)
        if x >= xe:
            break
        prev = _cls(buf, width, x, int(y0))
        for y in range(int(y0) + 1, ye):
            k = _cls(buf, width, x, y)
            if k != prev:
                ys.append(y)
                prev = k
    if len(xs) < 12:
        return x0, y0, p0
    xs, ys = xs[:1500], ys[:1500]
    best = None
    p = p0 - 0.6
    while p <= p0 + 0.6:
        w = 2 * math.pi / p
        cx = sum(math.cos(w * v) for v in xs)
        sx = sum(math.sin(w * v) for v in xs)
        cy = sum(math.cos(w * v) for v in ys)
        sy = sum(math.sin(w * v) for v in ys)
        score = cx * cx + sx * sx + cy * cy + sy * sy
        if best is None or score > best[0]:
            best = (score, p, cx, sx, cy, sy)
        p += 0.004
    _, p, cx, sx, cy, sy = best
    fx = (math.atan2(sx, cx) / (2 * math.pi) * p) % p
    ox = fx + p * round((x0 - fx) / p)
    oy = y0
    if ys:
        fy = (math.atan2(sy, cy) / (2 * math.pi) * p) % p
        oy = fy + p * round((y0 - fy) / p)
    return ox, oy, p


def locate_bridge_any(buf, width, height):
    """Comme locate_bridge, mais la bande peut etre n'importe ou dans la capture (coin haut-droit,
    bas-gauche, bas-droit) : on cherche sur toute la zone et on exige un message lisible."""
    off = find_bridge_offset(buf, width, height)
    if off and decode_bridge(buf, width, off[0], off[1]) is not None:
        return off[0], off[1], float(B_CELL)
    c = _magic_coarse(buf, width, height)
    if c is None:
        return None
    ox, oy, p = _fit_grid(buf, width, height, *c)
    for dp in (0.0, -0.01, 0.01, -0.02, 0.02, -0.04, 0.04):
        for dx in (0.0, -0.5, 0.5, -1.0, 1.0):
            for dy in (0.0, -0.5, 0.5, -1.0, 1.0):
                if decode_bridge(buf, width, ox + dx, oy + dy, p + dp) is not None:
                    return ox + dx, oy + dy, p + dp
    return None


def locate_bridge(buf, width, height):
    """-> (ox, oy, p) : coin de la bande et taille d'une case en pixels, ou None si pas de bande.
    D'abord les cases normales de 6 px ; sinon (jeu etire a l'ecran) on mesure leur vraie taille."""
    off = find_bridge_offset(buf, width, height, B_SEARCH)
    if off and decode_bridge(buf, width, off[0], off[1]) is not None:
        return off[0], off[1], float(B_CELL)
    c = _magic_coarse(buf, width, height)
    if c is None:
        return (off[0], off[1], float(B_CELL)) if off else None
    ox, oy, p = _fit_grid(buf, width, height, *c)
    for dp in (0.0, -0.01, 0.01, -0.02, 0.02, -0.04, 0.04):
        for dx in (0.0, -0.5, 0.5, -1.0, 1.0):
            for dy in (0.0, -0.5, 0.5, -1.0, 1.0):
                if decode_bridge(buf, width, ox + dx, oy + dy, p + dp) is not None:
                    return ox + dx, oy + dy, p + dp
    if off:
        return off[0], off[1], float(B_CELL)
    return ox, oy, p


# Couleur de classe des joueurs, envoyee par ChatFR ("say#C69B6D") : pseudo -> "#c69b6d"
NAME_COLS = {}
SEEN_NAME_WORDS = set()   # 2.0.7 : mots des pseudos vus dans le tchat ("malya", "effluvia")
OWN_NAMES = set()      # tes propres pseudos (messages "Vous") : le correcteur ne les touche pas


CHAN_NUM = {}     # nom du canal -> son numero chez le joueur ("Commerce - Ville" -> 2)

# Clic sur un pseudo : on repond dans le canal du message (couleur), comme dans WoW.
# kind -> (commande, nom affiche FR, EN). Chuchotement : "/w Nom".
REPLY_CMD = {"guild": ("/g", "Guilde", "Guild"), "officer": ("/o", "Officier", "Officer"),
             "party": ("/p", "Groupe", "Party"), "raid": ("/ra", "Raid", "Raid"),
             "say": ("/s", "Dire", "Say"), "emote": ("/s", "Dire", "Say"), "yell": ("/y", "Crier", "Yell")}


def parse_bridge_record(payload):
    """payload = 'kind\\x1fcanal\\x1fauteur\\x1ftexte' -> tuple comme parse()."""
    try:
        kind, chan, author, text = payload.decode("utf-8", "replace").split("\x1f", 3)
    except ValueError:
        return None
    if "] [" in author and not kind.startswith("tip"):
        # ping avec le role devant ("Tank] [Lenkkah Foidefer" avec ChatFR 2.0.0) : seulement le nom
        author = author.rsplit("] [", 1)[1].strip("[] ")
    if kind == "tip":                    # infobulle d'objet : lignes dans le champ canal, nom en auteur
        wh = text.strip() if re.fullmatch(r"(?:item|quest|spell)=\d+|-", text.strip()) else ""   # "-" : sans Wowhead
        return time.strftime("%H:%M"), "tip", chan, author, wh   # wh : page Wowhead (ChatFR 2.1.0)
    if kind == "geo":                    # place du tchat de WoW (ChatFR 1.9.4) : "x,y,l,h,hauteur du jeu"
        return time.strftime("%H:%M"), "geo", chan, "", ""
    if kind == "who":                    # fiche du joueur (classe, race, niveau) : ChatFR 2.0.1
        return time.strftime("%H:%M"), "who", chan, author, ""
    if kind == "ui":                     # menu du jeu ouvert ("1") ou ferme ("0") (ChatFR 1.9.4)
        return time.strftime("%H:%M"), "ui", chan, "", ""
    if kind == "ver":                    # version de ChatFR (ChatFR 1.9.6)
        return time.strftime("%H:%M"), "ver", chan, "", ""
    if not text.strip():
        return None
    kind, _sep, ncol = kind.partition("#")
    if ncol and re.fullmatch(r"[0-9A-Fa-f]{6}", ncol) and author.strip():
        NAME_COLS[clean_name(author)] = "#" + ncol.lower()
    m = re.match(r"^(\d+)\.\s*(.+)$", chan)
    if m:                                # "2. Commerce" (ChatFR 2.1.0) : numero garde pour repondre avec /2
        chan = m.group(2)
        CHAN_NUM[chan] = int(m.group(1))
    low = chan.lower()
    if kind == "channel" and ("looking" in low or "recherche" in low or "suche" in low):
        kind = "lfg"
    return time.strftime("%H:%M"), kind, chan, clean_name(author), text


def color_name_in(spans, author, ctag):
    """Premiere apparition du pseudo dans le texte (hors liens) -> morceau avec la couleur de classe."""
    out, done = [], False
    for seg, code in spans:
        i = -1 if (done or code) else seg.find(author)
        if i < 0:
            out.append((seg, code))
            continue
        if seg[:i]:
            out.append((seg[:i], code))
        out.append((author, ctag))
        if seg[i + len(author):]:
            out.append((seg[i + len(author):], code))
        done = True
    return out


_gdi_ready = False


def _gdi_setup():
    global _gdi_ready
    if _gdi_ready:
        return
    from ctypes import c_void_p, c_int, c_uint
    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    u.GetDC.restype = c_void_p
    u.GetDC.argtypes = [c_void_p]
    u.ReleaseDC.argtypes = [c_void_p, c_void_p]
    u.FindWindowW.restype = c_void_p
    u.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
    u.ClientToScreen.argtypes = [c_void_p, ctypes.POINTER(wintypes.POINT)]
    g.CreateCompatibleDC.restype = c_void_p
    g.CreateCompatibleDC.argtypes = [c_void_p]
    g.CreateCompatibleBitmap.restype = c_void_p
    g.CreateCompatibleBitmap.argtypes = [c_void_p, c_int, c_int]
    g.SelectObject.restype = c_void_p
    g.SelectObject.argtypes = [c_void_p, c_void_p]
    g.BitBlt.argtypes = [c_void_p, c_int, c_int, c_int, c_int, c_void_p, c_int, c_int, wintypes.DWORD]
    g.GetDIBits.argtypes = [c_void_p, c_void_p, c_uint, c_uint, c_void_p, c_void_p, c_uint]
    g.DeleteObject.argtypes = [c_void_p]
    g.DeleteDC.argtypes = [c_void_p]
    _gdi_ready = True


class _BMI(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD),
                ("biCompression", wintypes.DWORD), ("biSizeImage", wintypes.DWORD),
                ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
                ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD),
                ("colors", wintypes.DWORD * 3)]


def grab(x, y, w, h):
    """Capture l'ecran (x, y, w, h en pixels) -> octets BGRA, haut en bas."""
    _gdi_setup()
    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    hdc = u.GetDC(None)
    mdc = g.CreateCompatibleDC(hdc)
    bmp = g.CreateCompatibleBitmap(hdc, w, h)
    old = g.SelectObject(mdc, bmp)
    try:
        g.BitBlt(mdc, 0, 0, w, h, hdc, x, y, 0x00CC0020)      # SRCCOPY
        bmi = _BMI()
        bmi.biSize = 40
        bmi.biWidth, bmi.biHeight = w, -h                       # hauteur negative : haut en bas
        bmi.biPlanes, bmi.biBitCount, bmi.biCompression = 1, 32, 0
        buf = ctypes.create_string_buffer(w * h * 4)
        g.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bmi), 0)
        return buf.raw
    finally:
        g.SelectObject(mdc, old)
        g.DeleteObject(bmp)
        g.DeleteDC(mdc)
        u.ReleaseDC(None, hdc)


def wow_client_origin():
    """Coin haut-gauche (en pixels ecran) de la zone de jeu de WoW, ou None."""
    _gdi_setup()
    u = ctypes.windll.user32
    hwnd = u.FindWindowW("GxWindowClass", None) or u.FindWindowW(None, "World of Warcraft")
    if not hwnd:
        return None
    pt = wintypes.POINT(0, 0)
    if not u.ClientToScreen(hwnd, ctypes.byref(pt)) or pt.x < -10000:
        return None
    return pt.x, pt.y


def wow_or_me_in_front():
    """True si la fenetre au premier plan est WoW ou le traducteur (pour montrer le cache-bande)."""
    try:
        u = ctypes.windll.user32
        fg = u.GetForegroundWindow()
        if not fg:
            return False
        if fg == (u.FindWindowW("GxWindowClass", None) or u.FindWindowW(None, "World of Warcraft")):
            return True
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(fg, ctypes.byref(pid))
        return pid.value == os.getpid()
    except Exception:  # noqa
        return True


def wow_client_size():
    """(largeur, hauteur) en pixels ecran de la zone de jeu de WoW, ou None."""
    _gdi_setup()
    u = ctypes.windll.user32
    hwnd = u.FindWindowW("GxWindowClass", None) or u.FindWindowW(None, "World of Warcraft")
    if not hwnd:
        return None
    rc = wintypes.RECT()
    u.GetClientRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.RECT)]
    if not u.GetClientRect(hwnd, ctypes.byref(rc)):
        return None
    return rc.right - rc.left, rc.bottom - rc.top


def wow_client_height():
    """Hauteur (pixels ecran) de la zone de jeu de WoW, ou None."""
    _gdi_setup()
    u = ctypes.windll.user32
    hwnd = u.FindWindowW("GxWindowClass", None) or u.FindWindowW(None, "World of Warcraft")
    if not hwnd:
        return None
    rc = wintypes.RECT()
    u.GetClientRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.RECT)]
    if not u.GetClientRect(hwnd, ctypes.byref(rc)):
        return None
    return rc.bottom - rc.top


def save_bmp(path, bgra, w, h):
    """Enregistre une capture BGRA (haut en bas) en .bmp (aucune dependance)."""
    hdr = b"BM" + (54 + w * h * 4).to_bytes(4, "little") + b"\0\0\0\0" + (54).to_bytes(4, "little")
    dib = (40).to_bytes(4, "little") + w.to_bytes(4, "little") + (-h).to_bytes(4, "little", signed=True) \
        + (1).to_bytes(2, "little") + (32).to_bytes(2, "little") + b"\0" * 24
    with open(path, "wb") as f:
        f.write(hdr + dib + bgra)


def capture_stats(buf):
    """-> (part de pixels non noirs en %, couleur moyenne R,V,B)"""
    n = len(buf) // 4
    if not n:
        return 0, (0, 0, 0)
    step = 4 * max(1, n // 4000)
    cnt = tot = sr = sg = sb = 0
    for p in range(0, len(buf) - 3, step):
        b_, g_, r_ = buf[p], buf[p + 1], buf[p + 2]
        tot += 1
        sr += r_
        sg += g_
        sb += b_
        if r_ + g_ + b_ > 24:
            cnt += 1
    return 100 * cnt // max(1, tot), (sr // tot, sg // tot, sb // tot)


def wow_window_exists():
    """True si la fenetre de WoW existe (meme reduite). None si on ne peut pas savoir."""
    if os.name != "nt":
        return None
    try:
        _gdi_setup()
        u = ctypes.windll.user32
        return bool(u.FindWindowW("GxWindowClass", None) or u.FindWindowW(None, "World of Warcraft"))
    except Exception:  # noqa
        return None


def wow_in_front():
    """True si WoW (ou le traducteur lui-meme) est la fenetre active, False si c'est une autre
    application (WoW reduit, Alt+Tab, touche Windows...), None si WoW est introuvable."""
    if os.name != "nt":
        return None
    try:
        _gdi_setup()
        u = ctypes.windll.user32
        wow = u.FindWindowW("GxWindowClass", None) or u.FindWindowW(None, "World of Warcraft")
        if not wow:
            return None
        u.GetForegroundWindow.restype = ctypes.c_void_p
        u.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD)]
        u.IsIconic.argtypes = [ctypes.c_void_p]
        if u.IsIconic(wow):
            return False
        fg = u.GetForegroundWindow()
        if not fg:
            return None                      # pas de fenetre active (verrouillage...) : ne rien changer
        pid_fg, pid_wow = wintypes.DWORD(), wintypes.DWORD()
        u.GetWindowThreadProcessId(fg, ctypes.byref(pid_fg))
        u.GetWindowThreadProcessId(wow, ctypes.byref(pid_wow))
        return pid_fg.value in (pid_wow.value, os.getpid())
    except Exception:  # noqa
        return None


def wow_running():
    """True si un processus WoW (wow*.exe) tourne. None si on ne peut pas savoir."""
    if os.name != "nt":
        return None
    try:
        out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True,
                             timeout=10, creationflags=0x08000000).stdout
    except Exception:  # noqa
        return None
    for line in out.splitlines():
        name = line.split('","')[0].strip('"').lower()
        if name.startswith("wow") and name.endswith(".exe") and "wowup" not in name:
            return True
    return False


PLAUSIBLE_LANGS = {"en", "fr", "de", "es", "pt", "it", "ru", "pl", "nl"}
FR_WORDS = set("le les une des du et est pas que qui pour avec dans sur je tu il elle nous vous ils "
               "ca mon mes ton tes oui non merci salut bonjour bonsoir cherche groupe donjon quelqu "
               "aller faire veux peux besoin ici sont suis ont mais donc".split())


def looks_french(text):
    t = text.lower()
    if re.search(r"[\u00e0\u00e2\u00e7\u00e8\u00e9\u00ea\u00eb\u00ee\u00ef\u00f4\u00f9\u00fb\u0153]", t):
        return True
    words = re.findall(r"[a-z']+", t)
    hits = sum(1 for w in words if w.split("'")[0] in FR_WORDS or "'" in w and w.split("'")[0] in ("l", "d", "j", "qu", "c", "n", "s", "m", "t"))
    return hits >= 2 or (len(words) <= 3 and hits >= 1)


# Pour ne pas interroger Google sur les messages deja en francais (moins de requetes = moins de 429).
# Mots surement francais (pas de mots partages avec l'anglais, l'espagnol ou l'italien comme "la", "de", "a").
SURE_FR = set("je j tu il elle nous vous ils elles est suis sont es ai as avons avez ont et ou mais donc "
              "le les un une des du au aux ce cet cette ces mon ma mes ton ta tes son sa ses notre votre leur "
              "pour avec dans sur sous chez pas ne plus rien jamais qui quoi quel quelle quels quand comment "
              "pourquoi combien ou oui ouais merci salut bonjour bonsoir svp stp cherche cherchons recrute "
              "vend vends achete achète groupe guilde donjon quelqu quelqu'un personne besoin veux veut peux "
              "peut faut faire avoir etre être connait connais sais quelqun qqn aller viens venir ici ça ca c qu d l m n s t y bien très tres trop aussi encore "
              "deja déjà alors voila voilà fait mort mdr ptdr bonne bon nuit dispo dispos "
              # argot de salut : seul, Google le traduisait mal ("slt" -> "salope", "lut" -> "lutin")
              "slt lut bjr bsr bsoir bjour tlm kikou coucou cv mrc mci merki dr bvn bienvenue dsl jsp jpp chepa osef tkt tqt "
              "bcp pcq psk pq pkoi koi kwa keske kestu qd qqch qqun qq1 rdv mtn auj ajd dmn tjr tjrs ptet ptetre "
              "jvais jvien jviens jreviens jarrive jsuis chui chuis jte jpense dac dacc ouep ouai frr frero "
              "bsx biz bisous bn aplus bonap trkl tranquille ptn wesh wsh tg fdp ntm xptdr pex pexe pexer "
              "donj donjs grp pg "
              # "on a finit globalement la non?" etait pris pour de l'anglais ("on", "a") et traduit n'importe comment
              "fini finit finis finie vraiment normalement franchement justement".split())
# Mots d'une autre langue : s'il y en a un, on laisse Google decider (message mixte ou etranger).
NOT_FR = set("the an is are was be been i you he she we they it my your his her our their this that "
             "these those and or but to of in at for with from by as if so not no yes any some anyone "
             "someone need needs looking want wants sell selling buy buying have has can could would will "
             "do does please pls plz thanks thx ty hi hello hey what where when who why how there here "
             "last first just all only lf lfm lfg wts wtb el los las para por hay alguien busco necesito "
             "gracias hola ich und der die das nicht ist wer sucht bitte danke per che sono cerco gilda "
             "ciao grazie voce você não obrigado".split())
_FOREIGN_CHARS = re.compile("[\u00f1\u00e3\u00f5\u00df\u00e4\u00f6\u00fc\u00e1\u00ed\u00f3\u00fa\u0105\u0119\u0142\u017c\u017a\u015b\u0107\u0144]")
_FR_ACCENTS = re.compile("[\u00e0\u00e2\u00e7\u00e8\u00e9\u00ea\u00eb\u00ee\u00ef\u00f4\u00f9\u00fb\u0153]")
# 2.0.7 : mots francais souvent ecrits sans accent ("plutot mana" etait pris pour de l'anglais -> "Pluton mana")
SURE_FR |= set("plutot plutôt deja déjà tres très apres après bientot bientôt peut-etre peut-être etre être "
               "meme même voila voilà aussi toujours vraiment".split())


# Smileys (":D", ";p", "xD"...) : le "d" de ":D" etait compte comme le "d'" francais, et
# "wow cheers :D" etait pris pour du francais (donc pas traduit).
_SMILEY = re.compile(r"(?<!\w)(?:[:;=8][-'^o]?[dDpPoO)(\]\[/\\|*3sS]+|[xX][dDpP]+)(?!\w)")


FR_AMBIG = set("bien es tu un son y ma mais ou ai ne ca c d l m n s t".split())


def sure_french(text):
    """True seulement si le message est clairement en francais (sans mot etranger)."""
    t = _SMILEY.sub(" ", text).lower()
    if not is_latin_text(t) or _FOREIGN_CHARS.search(t):
        return False
    words = [w.strip("'") for w in re.findall("[a-z\u00e0-\u00ff\u0153']+", t)]
    parts = []
    for w in words:
        parts.extend(p for p in w.split("'") if p)      # j'ai -> j, ai
    if not parts or any(p in NOT_FR for p in parts):
        return False
    hits = sum(1 for p in parts if p in SURE_FR)
    # mots aussi espagnols / italiens / portugais ("comiste bien" est de l'espagnol) : il faut au moins
    # un mot vraiment francais pour se passer de Google
    strong = sum(1 for p in parts if p in SURE_FR and p not in FR_AMBIG)
    if not strong:
        return False
    return hits >= 2 or (hits >= 1 and (len(parts) <= 3 or bool(_FR_ACCENTS.search(t))))


def is_latin_text(text):
    letters = [c for c in text if c.isalpha()]
    return bool(letters) and all(ord(c) < 0x250 for c in letters)


EN_ONLY = set("the is are was were been you he she we they my your his her our their this that these those "
              "and but to of with from by if not yes any some anyone someone need needs looking want wants "
              "sell selling buy buying have has can could would will do does please pls plz thanks thx ty "
              "hi hello hey what where when who why how there here last first just only lf lfm lfg wts wtb "
              "lol im i'm it's don't can't ok okay guys group dungeon quest a i it in on at for me go get got "
              "new now good well did doing done eat guild players player tank heal healer dps run inv cheap "
              "pst whisper come help kill boss".split())


def sure_english(text):
    """True si le message est clairement en anglais (pour ne pas payer un appel a Google en mode anglais)."""
    t = _SMILEY.sub(" ", text).lower()
    if not is_latin_text(t) or _FOREIGN_CHARS.search(t) or _FR_ACCENTS.search(t):
        return False
    words = re.findall("[a-z']+", t)
    if not words or any(w in SURE_FR and w not in FR_AMBIG and w not in EN_ONLY for w in words):
        return False
    # "on a un heal" : "un" / "une" ne sont jamais anglais (francais, espagnol, italien) -> Google decide
    if "un" in words or "une" in words:
        return False
    # adverbes francais ("globalement", "logiquement", "normalement"...) : jamais de l'anglais
    if any(re.fullmatch(r"[a-z]{3,}(?:alement|iquement|ivement|eusement|ablement|ellement)", w) for w in words):
        return False
    # jargon de jeu anglais ("oom", "lfg", "wts"...) : compte comme de l'anglais
    # ("sorry oom" etait pris pour du neerlandais : "oom" = oncle -> "desole mon oncle")
    hits = sum(1 for w in words if w in EN_ONLY or w in EN_JARGON)
    # "Lf Enchanter Cursader" (pris pour du portugais), "LF lockpicker" (allemand) : un message court qui
    # commence par LF / LFG / WTS... et sans mot francais est une annonce en anglais
    if words[0] in ("lf", "lfg", "lfm", "lfw", "wts", "wtb") and len(words) <= 6:
        return True
    return hits >= 2 and hits * 3 >= len(words)


def near_same(a, b):
    """Meme texte a la ponctuation / une lettre pres ("Welp, pack it up boys" -> "Well, pack it up, boys.")."""
    a, b = re.sub(r"\W+", "", a).lower(), re.sub(r"\W+", "", b).lower()
    if a == b:
        return True
    return len(b) >= 12 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.9


NORDIC_WORDS = set("du vi ingenting ingen inget ingeting galt fel feil svensk norsk dansk svenska norska danska svenskene svenskarna dere jer ni oss os \u00e5pner \u00f6ppnar apner helvete helvede synes syns tycker tror tenker t\u00e6nker lyder l\u00e5ter hyggelig hyggeligt koselig mysigt godt gerne gjerne g\u00e4rna bare bara lige rigtig riktig meget mye mycket ogs\u00e5 n\u00e5r n\u00e4r skal hvad hva vad hvorfor hvorfor varf\u00f6r hvor hur hvem vem jeg jag meg mig deg dig er \u00e4r \u00e6r "
                   "ikke inte ikkje og och det ett har kan vil ska skal til till p\u00e5 med betyder betyr ensom "
                   "ensam ogs\u00e5 ocks\u00e5 hej hei tak takk nej nei noen nogen n\u00e5gon hvordan "
                   "hvis om men nu n\u00e5 her h\u00e4r der d\u00e4r".split())


def mostly_unchanged(trans, src):
    """Plus de la moitie des mots de la "traduction" sont ceux du message : Google n'a rien compris."""
    a = re.findall(r"\w+", (src or "").lower())
    b = set(re.findall(r"\w+", (trans or "").lower()))
    return len(a) >= 2 and sum(w in b for w in a) * 2 > len(a)


def unreliable_detection(text, lang):
    """Google devine n'importe quelle langue sur 2-3 mots (ex. 'alor andans?' -> islandais)."""
    # lettres nordiques (a rond, a/o trema, o barre, ae) : vrai suedois / norvegien / danois
    # ("jag \u00e4r ocks\u00e5 extremt ensam" n'etait plus traduit du tout)
    if re.search("[\u00e5\u00c5\u00f8\u00d8\u00e6\u00c6]", text) or (
            (lang or "").lower().split("-")[0] in ("sv", "fi") and re.search("[\u00e4\u00f6\u00c4\u00d6]", text)):
        return False
    # danois / norvegien / suedois sans lettre speciale ("Hvad betyder elak?" -> donnait "Qu'est-ce qu'il y a
    # a faire ?") : Google dit langue nordique ET au moins 2 petits mots nordiques -> on le croit
    if (lang or "").lower().split("-")[0] in ("da", "sv", "no", "nb", "nn") and \
            sum(w in NORDIC_WORDS for w in re.findall(r"[a-z\u00e5\u00e4\u00f6\u00f8\u00e6]+", text.lower())) >= 2:
        return False
    return (len(text) < 30 and is_latin_text(text)
            and (lang or "").lower().split("-")[0] not in PLAUSIBLE_LANGS)


# --------------------------------------------------------------------------
# Petit lexique de joueur (utilise seulement quand la langue cible est le francais)
# --------------------------------------------------------------------------
# 1) Messages ENTIERS courts traduits directement, sans Google (evite "who" -> "OMS").
#    Ajoute tes propres entrees ici : "message en minuscules": "traduction".
LEX_FULL = {
    "who": "qui", "who me": "qui, moi", "me": "moi", "where": "où", "when": "quand",
    "why": "pourquoi", "what": "quoi", "how": "comment", "how much": "combien",
    "yes": "oui", "yep": "ouais", "yeah": "ouais", "ya": "ouais", "yup": "ouais",
    "no": "non", "nope": "non", "nah": "non", "ok": "ok", "okay": "ok", "k": "ok", "kk": "ok",
    "nei": "non",                           # "nei" seul = non (norvegien), pas "dans le" (italien)
    "lf lockpick": "cherche un voleur pour crocheter", "lf lockpicker": "cherche un voleur pour crocheter",
    "lf lockpicking": "cherche un voleur pour crocheter",
    "sure": "bien sûr", "maybe": "peut-être", "idk": "je ne sais pas", "dunno": "je ne sais pas",
    "ty": "merci", "thx": "merci", "thanks": "merci", "tyvm": "merci beaucoup",
    "thank you": "merci", "ty all": "merci à tous", "thanks all": "merci à tous",
    "np": "pas de souci", "no problem": "pas de souci", "yw": "de rien", "you're welcome": "de rien",
    "hi": "salut", "hello": "bonjour", "hey": "salut", "hi all": "salut tout le monde",
    "hello all": "bonjour à tous", "hey all": "salut tout le monde", "sup": "quoi de neuf",
    # "ty bbye" etait pris pour du polonais ("ty" = "tu") -> "tu es au revoir"
    # "hon hon hon" = imitation moqueuse du rire francais (pas le suedois "hon" = elle)
    "hon hon": "hon hon (rire \u00ab \u00e0 la fran\u00e7aise \u00bb)", "hon hon hon": "hon hon hon (rire \u00ab \u00e0 la fran\u00e7aise \u00bb)",
    "hon hon hon hon": "hon hon hon (rire \u00ab \u00e0 la fran\u00e7aise \u00bb)",
    # "rerun?" = on refait le donjon ? (Google : "rediffusion ?")
    "rerun": "on le refait ?", "rerun?": "on le refait ?", "re run": "on le refait ?", "another run": "on en refait un ?",
    "one more run": "on en refait un ?", "rerun pls": "on le refait, svp ?", "rerun plz": "on le refait, svp ?",
    "bbye": "au revoir", "byebye": "au revoir", "bye bye": "au revoir", "bb": "au revoir",
    "ty bye": "merci, au revoir", "ty bbye": "merci, au revoir", "ty bb": "merci, au revoir",
    "ty byebye": "merci, au revoir", "thx bye": "merci, au revoir", "thx bb": "merci, au revoir",
    "thanks bye": "merci, au revoir", "ty cya": "merci, à plus", "thx cya": "merci, à plus",
    "ty all bye": "merci à tous, au revoir", "ty gl": "merci, bonne chance", "thx gl": "merci, bonne chance",
    "bye": "au revoir", "cya": "à plus", "see ya": "à plus", "gn": "bonne nuit", "good night": "bonne nuit",
    "gm": "bonjour", "good morning": "bonjour",
    "gg": "bien joué", "gg wp": "bien joué", "gj": "bien joué", "wp": "bien joué", "ggwp": "bien joué",
    "gz": "félicitations", "grats": "félicitations", "gratz": "félicitations", "congrats": "félicitations",
    "lol": "mdr", "lmao": "mdr", "lmfao": "mdr", "rofl": "mdr", "haha": "haha", "xd": "xD",
    "brb": "je reviens", "afk": "absent (AFK)", "back": "de retour", "re": "re",   # dit aussi en francais : pas de traduction
    "un": "un",                             # seul, c'est du francais ("un" -> "ONU" par Google)
    "yo": "yo",                             # salut familier, dit pareil en francais : pas de "-> salut"
    "plop": "plop",                         # salut rigolo, dit pareil en francais (Google : "ploc")
    "omw": "j'arrive", "otw": "j'arrive", "coming": "j'arrive", "wait": "attends", "sec": "une seconde",
    "1 sec": "une seconde", "1 min": "une minute", "ready": "prêt", "rdy": "prêt", "r": "prêt",
    "go": "on y va", "lets go": "allez, on y va", "let's go": "allez, on y va",
    "inv": "invite-moi", "inv pls": "invite-moi stp", "inv plz": "invite-moi stp", "invite": "invite-moi",
    "inv me": "invite-moi", "pls inv": "invite-moi stp", "plz inv": "invite-moi stp",
    "lfw": "je propose mes services",   # "LFW [Armorsmith][...]" restait sans traduction
    "lfg": "cherche groupe", "lfm": "cherche du monde", "lfr": "cherche un raid", "lf1m": "cherche 1 joueur",
    "lf2m": "cherche 2 joueurs", "lf3m": "cherche 3 joueurs", "lf tank": "cherche un tank",
    "lf heal": "cherche un soigneur", "lf healer": "cherche un soigneur", "lf dps": "cherche des DPS",
    "wts": "je vends", "wtb": "j'achète", "wtt": "j'échange", "pst": "écris-moi en privé",
    "pm me": "écris-moi en privé", "dm me": "écris-moi en privé", "w me": "chuchote-moi",
    "sry": "désolé", "sorry": "désolé", "my bad": "ma faute", "mb": "ma faute", "oops": "oups",
    "ops": "oups", "oopsie": "oups", "whoops": "oups",      # "ops" seul donnait "operations"
    "up": "up", "up up": "up", "bump": "up",            # "up" seul = je remonte mon annonce (pas "en haut")
    "chill": "tranquille", "chill out": "d\u00e9tends-toi", "chill bro": "tranquille",   # Google : "froideur"
    "oom": "plus de mana", "pull": "j'engage", "pulling": "j'engage", "wipe": "on est tous morts",
    "rez": "ressuscite-moi", "rez pls": "ressuscite-moi stp", "res pls": "ressuscite-moi stp",
    "buff": "un buff", "buff pls": "un buff stp", "water": "de l'eau", "water pls": "de l'eau stp",
    "nice": "sympa", "cool": "cool", "wow": "waouh", "omg": "oh mon dieu", "wtf": "c'est quoi ce délire",
    # exclamation "Crazy" = c'est dingue (Google : "Fou", qui ressemble a une insulte)
    "crazy": "c'est dingue", "so crazy": "trop dingue", "thats crazy": "c'est dingue", "that's crazy": "c'est dingue",
    "insane": "c'est dingue", "thats insane": "c'est dingue", "that's insane": "c'est dingue",
    "w8": "attends", "w8 pls": "attends stp", "w8 plz": "attends stp",
    "kurzen": "Kurzen ?", "tethis": "T\u00e9this ?",   # noms seuls (Google : "court?")
    "ez": "facile", "rip": "paix à son âme (RIP)", "same": "pareil", "me too": "moi aussi",
    "agreed": "d'accord", "true": "c'est vrai", "fr": "sérieux", "ikr": "je sais, hein",
    "please": "s'il te plaît", "pls": "stp", "plz": "stp", "help": "à l'aide", "help pls": "aide-moi stp",
    "anyone": "quelqu'un ?", "any1": "quelqu'un ?", "where are you": "où es-tu", "where r u": "où es-tu",
    # groupe ("pt ?" etait traduit "pd ?" par Google)
    "pt": "on se groupe", "party": "on se groupe", "grp": "on se groupe", "group": "on se groupe",
    "inv pt": "invite-moi dans le groupe", "join": "tu rejoins", "tank": "un tank", "heal": "un soigneur",
    "healer": "un soigneur", "dps": "des DPS", "duo": "on se met en duo", "full": "groupe complet",
    "los": "ligne de vue (los)",
}

# 2) Abreviations remplacees par l'anglais complet AVANT Google (le reste de la phrase
#    passe toujours par Google, qui la comprend mieux).
LEX_EXPAND = {
    "u": "you", "r": "are", "ur": "your", "bvn": "welcome",   # "Hello bvn" (bvn = bienvenue)
    "ty": "thank you", "thx": "thanks",
    "tyvm": "thank you very much", "pls": "please", "plz": "please", "ppl": "people",
    "lfg": "looking for group", "lfm": "looking for more", "lfr": "looking for raid", "lf": "looking for",
    "wts": "want to sell", "wtb": "want to buy", "wtbuy": "want to buy", "tolet": "toilet", "toliet": "toilet", "toilett": "toilet", "toilette": "toilet", "rez": "resurrect", "rezz": "resurrect", "rerun": "run the dungeon again", "reruns": "runs of the dungeon again", "watep": "water", "watr": "water", "wter": "water", "watta": "water", "watah": "water", "wate": "water", "rog": "rogue", "rogg": "rogue", "summ": "summon", "sumon": "summon", "summo": "summon", "wtsell": "want to sell", "wtt": "want to trade", "cod": "cash on delivery", "ea": "each",
    "idk": "I don't know", "imo": "in my opinion", "btw": "by the way", "tbh": "to be honest",
    "brb": "be right back", "afk": "away from keyboard", "omw": "on my way",
    "np": "no problem", "sry": "sorry", "thru": "through", "cuz": "because", "bc": "because",
    "w/": "with", "w/o": "without", "rn": "right now", "atm": "at the moment", "nvm": "never mind",
    "dunno": "don't know", "gonna": "going to", "wanna": "want to", "gotta": "have to",
    "im": "I'm", "dont": "don't", "cant": "can't", "wont": "won't", "didnt": "didn't",
    "inv": "invite", "dmg": "damage", "lvl": "level", "lvling": "leveling", "dungeon": "dungeon",
    "dps": "DPS", "oom": "out of mana", "gz": "congratulations", "gj": "good job", "wp": "well played",
    "whisp": "whisper", "wisp": "whisper", "whis": "whisper", "pst": "whisper me",
    "pt": "group", "grp": "group",
    "any1": "anyone", "some1": "someone", "every1": "everyone",
    "mats": "materials", "mat": "material",
    "cd": "cooldown",                # "WTB Arcanite bar CD" : Google donnait "le CD de la barre"
    "lfw": "offering my services",   # "LFW your mats" : Google donnait "recherche travail vos materiaux"
    "wep": "weapon", "weap": "weapon",   # "Enchanter in SW LFW. Got FIERY WEP."
    "macrod": "done with a macro", "macroed": "done with a macro",
    "rouge": "rogue", "rouges": "rogues",      # faute courante en anglais ("LF ROUGE") : un Francais lisait la couleur   # "mustve been macrod" restait tel quel
    "comps": "components",                    # "I have comps" = j'ai les composants (materiaux)
    "copule": "couple", "cuple": "couple",   # "open copule boxes" donnait "boites de copules"
    "los": "line of sight",          # seulement pour l'anglais (en espagnol, "los" = "les")
    "w8": "wait", "agy": "agility",   # "Agy Enchants" restait "Enchants Agy"
    "matts": "materials", "mattz": "materials",       # "My matts & fee" donnait "Mes tapis et mes frais"
    "thje": "the", "teh": "the",
    # 2.0.6 (journal du 29/11 soir)
    "wepon": "weapon", "weapn": "weapon",       # "Fiery Wepon" restait "Arme flamboyante Wepon"
    "summs": "summons", "sums": "summons",      # "LF summs to SFK" donnait "recherche de sommes"
    "tp": "teleport",                           # "LF mage TO TP in Tanaris" restait "TO TP"
    "lvled": "leveled", "lvld": "leveled",      # "people lvled up" donnait "les gens se sont leves"
    "agil": "agility",
}
EN_ONLY |= {"sorry", "sorri"}     # "sorry oom" : 2 mots anglais
# Jargon de jeu anglais pour reconnaitre un message anglais ("sorry oom") : sans les mots qui existent
# aussi en francais / espagnol ("rouge", "los"...) ni les lettres seules.
EN_JARGON = {k for k in LEX_EXPAND if re.fullmatch(r"[a-z]+", k) and k not in SURE_FR and k not in FR_AMBIG
             and k not in ("los", "rouge", "rouges", "copule", "cuple", "r", "u", "pt", "ea", "mat", "bc", "dungeon")}

# Expressions entieres (regex, remplacement) appliquees avant les mots seuls : "LFM Hogger" ne doit pas
# devenir "cherche plus de Hogger", ni "whisp for inv" "fouette pour inviter".
LEX_PHRASES = [
    # --- 2.0.8 (journal du 4/12) ---
    # "LFM Princess run need tank and dps" (Google : "vous avez besoin de tank et DPS")
    (r"(?<=[a-z0-9])\s+need\s+(?:a\s+)?(tanks?|heals?|healers?|dps)\b", r", looking for \1"),
    (r"\bneed\s+(?:a\s+)?(tanks?|heals?|healers?|dps)\b", r"looking for \1"),
    (r"\bprincess\s+run\b", "Maraudon Princess run"),
    # "LF LOCK PICK 225 SW" (Google : "crocheter les serrures 225")
    (r"\blf\s+lock\s*pick(?:ing)?\s+(\d{2,3})\b", r"looking for a rogue with \1 lockpicking"),
    (r"\block\s*pick\s+(\d{2,3})\+?\s+available\b", r"lockpicking \1+ available"),
    # enchantements : "WRIST +9 Str" (POIGNET), "Mighty Heal & SP 2H Weapon", "8% MS Boots", "All Neck", "15 STR Hand"
    (r"\bwrist\b", "bracers"),
    (r"\bmighty\s+heal\s*&\s*sp\s+2h\s+weapon\b", "two-handed weapon healing and spell power"),
    (r"\b(\d{1,2})\s*%\s*ms\s+boots\b", r"boots \1% movement speed"),
    (r"\ball\s+neck\b", "all necklace enchants"),
    (r"\b(\d{1,2})\s*str\s+hand\b", r"gloves +\1 strength"),
    # "Have Mats, will tip!" (Google : "Ayez le materiel")
    (r"\bhave\s+mats\b", "I have the materials"),
    (r"\bwill\s+tip\b", "I will give a tip"),
    # "LF CZ guild" (Google : "la guilde CZ")
    (r"\bcz\s+guild\b", "Czech guild"),
    # "lf mage for 55 water" (Google : "55 d'eau")
    (r"\b(\d{2})\s+water\b", r"level \1 water"),
    # "LF Portal, IF to Darnassus" (IF restait IF)
    (r"\bportal,\s*if\s+to\b", "portal, Ironforge to"),
    # --- 2.0.7 (journal du 3/12) ---
    # "free ur mats/10g with my mats" (Google : "liberez vos materiaux")
    (r"\bfree\s+(?:ur|your|yr)\s+mats\b", "free with your materials"),
    (r"\bwith\s+my\s+mats\b", "with my materials"),
    # "LF rogue with 275 lockpick" (Google : "275 crochets")
    (r"\b(\d{2,3})\s+lockpick\b", r"\1 lockpicking skill"),
    # "LFM Enchater with Crusader" (faute de frappe + LFM = cherche)
    (r"\blfm\s+(?:enchanter|enchater|enchnater)\b", "looking for an enchanter"),
    (r"\benchater\b", "enchanter"),
    # "any mages with sw portal?" (Google : "existe-t-il un portail mages avec Hurlevent ?")
    (r"\bany\s+mages?\s+with\s+(?:an?\s+)?(sw|if|darn|org|uc|tb|stormwind|ironforge|darnassus|orgrimmar)\s+port(?:al)?s?\b",
     r"is there a mage who can open a portal to \1"),
    # "LF Enchant Weapon - Fiery Weapon" hors lien (Google : "un enchantement sur Weapon")
    (r"(?<![:\[]\s)(?<![:\[])\benchant\s+weapon\s*-\s*", "weapon enchantment "),
    # --- 2.0.7 (journal du 2/12) ---
    # "open 3 lockboxes skill 225" (Google : "ouvrir 3 competences coffrets verrouilles 225")
    (r"\blockboxes\s+skill\s+(\d{2,3})\b", r"lockboxes (lockpicking skill \1)"),
    # "my 90 gold at 35", "a few days after 60" = niveau, pas l'age (Google : "a 35 ans")
    (r"\b(at|after|before|until|till|by)\s+(?:lvl\s*|level\s+)?([1-6]\d|70)\b(?!\s*(?:g|s|c|gold|silver|copper|%|am|pm|h|hours?|min|mins|minutes?|sec|:|\.\d|,\d|ans|years?|y\.?o)\b)(?![:.,]\d)",
     r"\1 level \2"),
    # "2 spots eft" (faute de "left" ; Google : "a gauche")
    (r"\bspots?\s+eft\b", "spots left"),
    # --- 2.0.6 (journal du 29/11 soir) ---
    # "ill sing :D" en debut de message = I'll (Google : "je vais PAS chanter")
    (r"^ill\s+(?=[a-z])", "I'll "),
    # "SW/IF/Darnassus", "crusader @IF" : IF = Forgefer (Google laissait "IF")
    (r"@\s*if\b", "in Ironforge"),
    (r"(?<=/)if\b(?=\s*(?:/|$|[,.!?)]))|\bif(?=\s*/\s*(?:darn|sw|stormwind|org|uc|tb))", "Ironforge"),
    # "15agil" = 15 agilite
    (r"\b(\d+)\s*agil\b", r"\1 agility"),
    # "LF rogue lockpicking 175" = un voleur avec 175 en crochetage (Google : "du crochetage voleur 175")
    (r"\brogue\s+lock\s*pick(?:ing)?\s+(\d{2,3})\b", r"rogue with \1 lockpicking"),
    # "any mages for darn port?" / "any mage port darnasus?" (Google : "existe-t-il un mages")
    (r"\bany\s+mages?\s+(?:for\s+)?(?:a\s+)?(darn\w*|if|ironforge|sw|stormwind|org\w*)\s+port(?:al)?s?\b",
     r"is there a mage for a portal to \1"),
    (r"\bany\s+mages?\s+(?:for\s+)?port(?:al)?s?\s+(?:to\s+)?(darn\w*|if|ironforge|sw|stormwind|org\w*)\b",
     r"is there a mage for a portal to \1"),
    # "lf1 mate" = cherche 1 (Google : "compagnon lf1")
    (r"\blf(\d)m?\b", r"looking for \1"),
    # "damn" tout seul = zut (Google : "condamner")
    (r"^\s*damn\s*([!.]*)\s*$", r"darn it\1"),
    # "neck enchants" = enchantements de collier (Google : "du cou")
    (r"\bneck\s+enchants?\b", "necklace enchants"),
    # "WTS PORTAL" / "WTB Portal" : un portail de mage (Google laissait "PORTAL")
    (r"\b(wts|wtb|selling|buying)\s+portals?\b", r"\1 mage portal"),
    # --- 2.0.6 (journal du 29/11) ---
    # "[Gants] for 30s" = au prix de 30s (Google : "pendant 30s")
    (r"\bfor\s+(?=\d+\s*(?:g|s|c|gold|silver|copper)\b)", "for the price of "),
    # "LF Enchant Crusade" = Croise (faute de frappe, Google : "Enchant Crusade")
    (r"\b(enchant|ench)\s+crusade\b", r"\1 crusader"),
    # "the sleepiong bag" = sac de couchage (Google : "sac endormi")
    (r"\bsleep\w*\s*bags?\b", "sleeping bag"),
    # --- 2.0.6 (journal du 28/11) ---
    # "anyone for [Quete]" = quelqu'un pour (Google : "n'importe qui pour"), "any more for" = encore quelqu'un
    (r"\bany\s*(?:one|1)\s+(?=for\b)", "someone "),
    (r"\bany\s+more\s+(?=for\b)", "anyone else "),
    # "LF Tailor 300" = couturier avec 300 en Couture (Google : "300 tailleurs")
    (r"\b(tailor|leatherworker|blacksmith|enchanter|alchemist|engineer|lockpicker|rogue|lw|bs)s?\s+(\d{3})\b(?!\s*(?:g|gold|s|silver)\b)",
     r"\1 with \2 skill"),
    (r"\b(lf|lfm|need|any|wtb)\s+tailoring\b", r"\1 a tailor"),
    # "LF BS Thorium spikes" : BS = forgeron (sans "LF" devant, "bs" peut vouloir dire "n'importe quoi")
    (r"\b(lf|lfw|wtb|need|any)\s+bs\b", r"\1 blacksmith"),
    # "where TF is" / "so stfu" / "lmk" / "sth" : abreviations laissees telles quelles par Google
    (r"\b(where|what|who|why|how)\s+tf\b", r"\1 the hell"),
    (r"\bstfu\b", "shut up"),
    (r"\blmk\b", "let me know"),
    (r"\bsth\b", "something"),
    # "someone have a bed bag?" = sac de couchage (Google : "sac de lit")
    (r"\bbed\s*bags?\b", "sleeping bag"),
    # "morbant fell anyone?" = le boss Morbent Fel (Google : "quelqu'un est tombe morbant ?")
    (r"\bmorb[ae]nt\s+fell?\b", "Morbent Fel"),
    # "welcome to ST Vietnam" : ST = Strangleronce ici (Google : "Temple d'Atal'Hakkar Vietnam")
    (r"\bst\s+vietnam\b", "STV Vietnam"),
    # "WTS Warlock mount ID" = la sauvegarde d'instance pour la monture du demoniste (Google : "l'ID de montage")
    (r"\bwarlock\s+mount\s+id\b", "instance lockout (ID) for the warlock epic mount quest"),
    # "clearing molten core?" = faire le raid (Google : "effacer Coeur du Magma")
    (r"\bclear(?:ing)?\s+(?=(?:mc|molten\s+core|bwl|zg|ony|onyxia|ubrs|lbrs|strat|stratholme|scholo|scholomance|dm|"
     r"dire\s+maul|brd)\b)", "doing "),
    # "Chest: +10 Sta" (liste d'enchantements) = torse (Google : "Coffre :")
    (r"\bchest\s*:", "Torso:"),
    # "7 agi boots, 9 agi bracer, 5 agi cloak" = bottes +7 agi (Google : "7 bottes agi", "5 capes agi")
    (r"\b(\d{1,3})\s*(agi|agility|str|strength|sta|stam|stamina|int|intellect|spi|spirit|sp|def|defense|heal|healing)\s+"
     r"(boots|bracers?|cloak|cape|gloves|hands|chest|shield|2h|1h|weapon|wep|neck)\b", r"\3 +\1 \2"),
    # "LF lockpick" = cherche un voleur pour crocheter (Google : "je cherche un crochet")
    (r"\b(lf|lfm|need|any)\s+lock\s*pick(?:er|ing)?\b", r"\1 a rogue to pick locks"),
    # "LF enchanter Darnasus" = un enchanteur A Darnassus (et pas "pour mettre Darnassus")
    (r"\b(lf|lfm|need|needs|any|wtb)\s+(?:an?\s+)?enchanter\s+(?=(?:darna\w*|sw|stormwind|if|ironforge|org|orgrimmar|"
     r"uc|undercity|tb|thunder\s+bluff|booty\s+bay|bb|gadgetzan|shattrath|dalaran)\b)", r"\1 an enchanter in "),
    # "LF fiery enchanter" = enchanteur pour Arme flamboyante (Google : "le fougueux enchanteur")
    (r"\b(fi(?:er|re)y(?:\s+weap(?:on)?s?)?)\s+(enchanter|ench)\b", r"\2 for \1"),
    # "LFW portals, good water" = je propose portails (Google : "offrant mes portails de services")
    (r"\blfw\s+(?=(?:portals?|ports?|summons?|water|food|tps?)\b)", "offering "),
    # "WTB summon service to trisfal" = invocation (Google : "une convocation pour servir")
    (r"\bsummon\s+service\b", "summon"),
    # "[Mai'Zoth] go+1" = on y va, il en manque 1 (Google : "aller+1")
    (r"\bgo\s*\+\s*(\d)\b", r"going, need \1 more"),

    # "LF 125 PICK LOCK" = crochetage
    (r"\bpick\s*lock(?:ing)?\b", "lockpicking"),
    # "WTB darna port" = portail pour Darnassus (Google : "le port Darnassus")
    (r"\bdarn(?:a|assus)?\s+(?:port|portal|tp)\b", "portal to Darnassus"),
    # "near IF bank" = Forgefer (seulement IF en majuscules : "if" = "si")
    (r"\b(in|near|at|to|from|of)\s+(?-i:IF)\b", r"\1 Ironforge"), (r"(?-i:\bIF)\s+(?=bank\b)", "Ironforge "),
    # "bring comp" = apporte les composants
    (r"\bbring\s+(?:your\s+)?comps?\b", "bring your materials"),
    # "convert to party" = repasser en groupe (Google : "nous convertir en fete")
    (r"\bconvert\s+(?:back\s+)?(?:it\s+)?to\s+(?:a\s+)?party\b", "switch from raid back to a normal group"),
    # "no only rogues" = non, seulement les voleurs (Google : "non seulement voleurs" = le contraire)
    (r"^\s*no\s+only\b", "no, only"),
    # "Most enchants" = la plupart des enchantements (Google : "Le plus enchante")
    (r"\bmost\s+enchants\b", "most enchantments"),
    # "LF PORT TO DARN" = portail pour Darnassus (Google : "portail TO DARN")
    (r"\b(?:port|portal|tp|teleport)\s+(?:to\s+)?darna?\b", "portal to Darnassus"),
    # "Can i sum on you ?" = m'invoquer pres de toi (Google : "Puis-je resumer votre situation ?")
    (r"\b(?:sum|summ)\s+on\s+(you|u|ya|me|him|her|us)\b", r"summon myself to \1"),
    (r"\b(can|could|may|will|pls|plz|please)\s+(?:i\s+|you\s+|u\s+)?(?:sum|summ)\s+(?=(?:me|you|u|him|her|us|them)\b)",
     lambda m: m.group(0)[:m.group(0).lower().rfind("sum")] + "summon "),
    # "/w offer" = chuchote-moi ton offre (Google : "/ avec offre")
    (r"(?<![\w/])/?w\s+(?:me\s+)?(?:an?\s+|your\s+|ur\s+)?offers?\b", "whisper me your offer"),
    # "at AH" = a l'hotel des ventes (Google : "chez AH")
    (r"\b(at|on|in|from|than|to|the)\s+(?:the\s+)?ah\b",
     lambda m: ("" if m.group(1).lower() == "the" else m.group(1) + " ") + "the auction house"),
    # "are like 3silver" = environ 3 pa (Google : "sont comme 3silver")
    (r"\b(are|is|was|were|cost|costs)\s+like\s+(?=\d)", r"\1 about "),
    (r"\b(\d+)(gold|silver|copper)\b", r"\1 \2"),
    # "LF LW" / "Looking for a Leather working" = un travailleur du cuir (Google : "LW" ou "un travail du cuir")
    (r"\b(lf|lfm|need|needs|any|wtb|looking\s+for)\s+(?:an?\s+)?(?:lw|leather\s*working|leather\s*worker)\b",
     r"\1 a leatherworker"),
    # "social & leveling guild" : Google donnait "Reseau social et guilde..."
    (r"\bsocial\s*(?:&|and|/|\+)\s*(?:level+|lvl+)ing\s+guild\b", "guild to chat and level up together"),
    # "last spot for [quete]" = derniere place dans le groupe (Google : "dernier endroit")
    (r"\blast\s+spot\b", "last place in the group"),
    (r"\b(\d|one|two|three)\s+spots?\s+(left|open|free|available)\b", r"\1 places in the group \2"),
    # "gg need repair" : gg = phrase a part, need repair = reparer son equipement (Google : "bien joue a besoin d'etre repare")
    (r"^(\s*)gg\s+(?=[a-z])(?!(?:wp|all|guys|team|everyone|ez)\b)", r"\1gg. "),
    (r"\b(?:i\s+)?need\s+(?:to\s+)?(?:a\s+)?repairs?\b", "I need to repair my gear"),
    # "please rez" = ressuscite-moi (Google laissait "rez") ; "afk toilet" = absent, toilettes
    (r"\b(?:pl[sz]|please)\s+rezz?\b", "please resurrect me"), (r"\brezz?\s+(?:pl[sz]|please)\b", "resurrect me please"),
    # lettres repetees : "cyaa", "byeee", "tyyy", "thxx" (Google laissait "cyaa")
    (r"\bcya{2,}\b", "see you"), (r"\bbye{2,}\b", "bye"), (r"\bty{3,}\b", "thank you"), (r"\bthx{2,}\b", "thanks"),
    # "we questing sorry" = on fait des quetes (Google : "nous cherchons")
    (r"\b(we|we're|were|im|i'm|i\s+am|i|just|still|currently|are|r|u|you)\s+(?:are\s+|r\s+)?questing\b", r"\1 doing quests"),
    (r"\bquesting\b", "doing quests"),
    # "29 male. looking for guild" = homme de 29 ans (Google : "29 hommes")
    (r"^(\s*)(\d{2})\s*(?:yo\s+|y/?o\s+|years?\s+old\s+)?(male|female|guy|girl|dude)\b", r"\1\2 year old \3"),
    # "guild wit UK" : faute de frappe pour "with"
    (r"\b(guild|group|grp|party|play|playing|people|players?)\s+wit\b", r"\1 with"),
    # "LF Enchanter Crusader for my mace" : Google laissait "Enchanter" (lu comme le verbe francais)
    (r"\b(lf|lfm|need|needs|any|wtb)\s+(?:an?\s+)?enchanter\s+(?!(?:for|to|pls|plz|please|with|in|at|who|that|pst|asap)\b)(?=[a-z])",
     r"\1 an enchanter to put "),
    # "LF summ tanaris" = cherche une invocation (demoniste) vers Tanaris (Google : "la somme Tanaris")
    (r"\b(lf|lfm|need|needs|wtb|any|want)\s+(?:a\s+)?(?:summ|summon|summons|sum|sumon|summo)\b(?:\s+(?:to|in|at)\b)?",
     r"\1 a summoning to"),
    # liste d'enchantements sans virgules : "Weapon Necks Bracers" donnait "colliers d'armes"
    (r"\b(weapons?|weps?|necks?|necklaces?|bracers?|boots|gloves|chest|cloaks?|shields?)\s+"
     r"(?=(?:weapons?|weps?|necks?|necklaces?|bracers?|boots|gloves|chest|cloaks?|shields?)\b)", r"\1, "),
    # "LF tail to make 20 linen bolts (got mats)" : tail = couturier (Google : "queue"), got mats = j'ai les compos
    (r"\b(lf|lfm|lfw|looking\s+for|need|wtb|any|a)\s+tail\b", r"\1 tailor"),
    (r"\b(?:i\s+)?got\s+(?:the\s+|my\s+|all\s+)?mats\b", "I have the materials"),
    # "/w me 1g a go" = chuchote-moi, 1 po la fois (Google : "/ avec moi 1 po a la fois")
    (r"(?<![\w/])/?w\s+me\b", "whisper me"),
    (r"(\d+\s*(?:g|s|c|gold|silver|copper|po|pa|pc)\b)\s+(?:a|per|each)\s+go\b", r"\1 per use"),
    # "you have to have fiery" = l'enchantement Arme flamboyante (Google : "le fougueux")
    (r"\b(have|has|get|got|need|needs|want|wants|with|put|buy|sell|wts|wtb|on)\s+(a\s+|the\s+)?fiery\b"
     r"(?!\s+(?:weapons?|wep|weap|core|cores|enchant\w*|totem|shield|claymore|blade|plate|war\w*))",
     r"\1 \2fiery weapon"),
    # "wtbuy port from IF to Darnassus" : "port" = portail de mage (Google : "port", comme un port maritime)
    (r"\b(port)(s?)\b(?=\s+(?:to|from|for|in|ir|if|sw|org|uc|tb|darn\w*|stormwind|ironforge|orgrimmar)\b)", r"portal\2"),
    # "[Casque] LFW your mats + fee" = je le fabrique avec tes composants (Google : "recherche travail vos materiaux")
    # "craft" est un mot protege : Google laissait "I craft" en anglais -> "I make it" (je le fabrique)
    (r"\blfw\s+(?:with\s+)?(?:your|ur|ya)\s+mats\b", "offering my services, I make it with your materials"),
    # "i'd rather vend this" = vendre au marchand (Google : "vendre", comme a l'hotel des ventes)
    (r"\bvend(?=\s+(?:this|that|it|them|those|these|all|everything|my|the|stuff|junk|greys?|grays?|shit)\b)",
     "sell to the merchant"),
    # "fellow doomer" = pessimiste (argot internet), pas "condamne"
    (r"\bdoomers\b", "pessimists"), (r"\bdoomer\b", "pessimist"),
    (r"(?<![\w/])w/\s*(?=now\b|for inv)", "whisper "),     # "w/ now for inv" = chuchote-moi, pas "with"
    # "..., your mats + tip, w/me :)" en fin de message = chuchote-moi (Google : "avec moi")
    (r"(^|[,.;!]\s*)w/\s*me\b(?=[\s.!:;()<>pD3]*$|\s+for\s+(?:an?\s+)?inv)", r"\1whisper me"),
    (r"\blfm(?:\s+for)?\b", "looking for more players for"),
    # "bro is hilarious" (en debut de message) = "ce gars est hilarant", pas "mon frere est hilarant"
    (r"(^|\]\s*)bro\s+(?=(?:is|was|be|just|really|actually|literally|got|has|had|said|says|thinks|think|went|"
     r"wants|needs|can't|cant|didn't|didnt|doesn't|doesnt|isn't|isnt|wasn't|wasnt)\b)", r"\1this guy "),
    # "last tank prison rush" en debut de message = il manque un dernier tank (Google : "derniere ruee...")
    (r"(^|\]\s*)last\s+(tank|heal|healer|dps|spot)\b(?!\s+for\b)", r"\1need one last \2 for"),
    # "lfg carnage" (quete, sortie...) : "a la recherche d'un carnage de groupe" -> "cherche un groupe pour Carnage"
    (r"^(lfg|lfm)\s+(?!(?:for|tank|tanks|heal|heals|healer|healers|dps|pls|plz|please|any|anyone|guild|me|pst|w|"
     r"whisper|now|asap|quest|q|and|or|still|too|also|mage|mages|priest|priests|warrior|warriors|rogue|rogues|"
     r"hunter|hunters|druid|druids|warlock|warlocks|lock|paladin|paladins|pala|pally|shaman|shamans|shammy|"
     r"melee|caster|casters|ranged|more|1|2|3|4)\b)(?=[a-z])",
     lambda m: "looking for a group for " if m.group(1).lower() == "lfg" else "looking for more players for "),
    # "One last for Dwarf elite war ?" = il manque un joueur (et pas "une derniere pour...")
    (r"(^|\]\s*)(?:one|1)\s+(?:last|more)\s+for\b|(^|\]\s*)last\s+one\s+for\b",
     lambda m: (m.group(1) or m.group(2) or "") + "need one more player for"),
    # "prison rush" / "stocks run" = la Prison (le donjon), pas une prison : "rush of the stockade"
    # "a Stockade run" = (un groupe pour) La Prison ; Google : "une execution de La Prison"
    (r"\b(?:an?\s+)?(?:prison|stockades?|stocks)\s+runs?\b", "the stockade"),
    (r"\b(?:an?\s+)?(deadmines|dm|vc|sfk|rfc|wc|bfd|sm|gnomer|gnomeregan|uldaman|ulda|zf|mara|maraudon|brd|"
     r"lbrs|ubrs|strat|scholo|scholomance)\s+runs?\b", r"\1"),
    (r"\b(?:prison|stockades?|stocks)\s+(rush(?:es)?|boosts?)\b", r"\1 of the stockade"),
    (r"\blf(\d)m\b", r"looking for \1 more players"),
    # "macro'd" (avec apostrophe) = fait avec une macro
    (r"\bmacro['\u2019]d\b", "done with a macro"),
    # "in IF" en fin de message = a Forgefer (Ironforge) : "lf enchanter ... in if" donnait "... si"
    (r"\bin\s+if\b(?=\s*(?:$|[.!?,;:\[]|zl\d+x|(?:pst|pm|w|whisper|plz|pls|please)\b))", "in Ironforge"),
    # "End" = Endurance (stat) apres "+2" ou colle a "stam" : Google donnait "+2 Fin"
    (r"(\+\s*\d+\s*)(?:end|stam|stamina)(?:\s*/\s*(?:end|stam|stamina))?\b", r"\1stamina"),
    (r"\b(?:end|stam|stamina)\s*/\s*(?:end|stam|stamina)\b", "stamina"),
    (r"\b(?:whisp|wisp|whis|whisper|pst|pm|w/)\s+(?:me\s+)?for\s+(?:an?\s+)?(?:inv|invite|invites)\b",
     "whisper me for an invite"),
    (r"\bfor\s+inv\b", "for an invite"),
    # enchantement demande : "LF enchant gloves riding skill, i have mats" etait traduit
    # "je cherche des competences de conduite avec des gants enchanteurs, j'ai du materiel"
    (r"\b(lf|looking for|wtb|need|want)\s+(?:an?\s+)?(?:enchanter\s+(?:for|to)\s+)?enchant(?:ment)?s?\s+"
     r"(gloves?|boots?|bracers?|chest|cloak|weapon|2h|shield)\b", r"\1 an enchantment on \2"),
    (r"\b(gloves?)\s+(?:\+\s*\d+%?\s*)?riding(?:\s+skill)?\b", r"\1 for mount speed"),
    # "3 more slots" = places libres dans le groupe (pas "creneaux") ; "16 slot bag" reste un sac
    (r"\b(\d+|a|one|two|three|four)\s+(more\s+)?(?:slots?|spots?)\b(?!\s*bags?)", r"\1 \2places in the group"),
    (r"\b(have|got|has|with|bring)\s+(?:own\s+|my\s+|the\s+)?mats\b", r"\1 the materials"),
    # "If rogue to open..." = "lf" tape avec un I majuscule (et pas "si un voleur...")
    (r"^(\s*)if\s+(?=(?:an?\s+)?(?:rogue|tank|heal|healer|dps|mage|priest|warrior|hunter|druid|warlock|lock|"
     r"paladin|pala|shaman|enchanter|alchemist|blacksmith|tailor|lockpicker)s?\s+(?:to|for|pls|plz|please|pst|"
     r"whisper|w)\b)", r"\1looking for "),
    # "LF crusader enchant" = l'enchantement Croise (Google laissait "Croise enchant")
    (r"\b(crusader|fiery\s+weapons?|fiery)\s+(?:enchant|ench)(?:ment)?s?\b", r"the \1 enchantment"),
    # "pre-qeust" / "prequest" = quete prealable (Google : "avant la quete")
    (r"\bpre[\s-]?q(?:ue|eu|e|u)s?ts?\b", "prerequisite quest"),
    # "medium age" = le Moyen Age (calque du francais "moyen age") ; Google : "l'age moyen"
    (r"\b(?:the\s+)?(?:medium|middle)\s+ages?\b", "the Middle Ages"),
    # "Portal IF TO DARNA" : IF = Forgefer (pas "si"), quand il suit portal / to / from
    (r"\b(portals?|ports?|from|to)\s+if\b(?=\s*(?:to\b|->|>|/|,|\?|!|$))", r"\1 Ironforge"),
    # "2H Caster weapons" = armes de lanceur de sorts (Google : "armes a roulettes", caster = roulette)
    (r"\bcasters?\s+(weapons?|gear|staff|staves|items?|mace|dagger|sword|ring|cloak|set)\b", r"spellcaster \1"),
    # "Weapon Necks Bracers" : enchantements de colliers (Google oubliait le mot)
    (r"\bnecks\b", "necklaces"),
    # "leveling guild" = guilde pour monter de niveau ensemble (Google : "guilde de mise a niveau")
    (r"\b(?:level+|lvl+)ing\s+(guild|group|buddy|partner|friends?)\b", r"\1 to level up together"),
    # "wtb mage water" = eau invoquee par un mage (Google : "acheter du mage, l'eau...")
    (r"\bmages?\s+(water|food|bread|cookies?)\b", r"conjured \1"),
    # "... will tip" sans sujet = "je donnerai un pourboire" (Google : "l'eau va donner un pourboire")
    (r"(?<!\bi\s)(?<!\bwe\s)(?<!\bu\s)(?<!\byou\s)(?<!\bthey\s)(?<!\bhe\s)(?<!\bshe\s)\bwill\s+(tip|pay)\b",
     r"I will \1"),
    # voleur qui crochete : "open couple boxes" = des coffrets verrouilles (Google : "boites")
    (r"\b(open\w*\s+(?:\S+\s+){0,3}?)(?<!lock\s)(?<!junk\s)box(es)?\b", r"\1lockbox\2"),
    # question qui commence par "any" ("any group for SFK?") : Google traduit "tout groupe".
    (r"(^|\]\s*)any\s+(?!(?:one|body|1|more|way|ways|time|how)\b)", r"\1is there any "),
    # "anyone need X" sans point d'interrogation : Google traduisait "tout le monde a besoin de X".
    (r"(^|\]\s*)any(?:one|body|1)\s+(need|want|know|sell)s?\b", r"\1does anyone \2"),
    (r"(^|\]\s*)any(?:one|body|1)\s+(?:have|has|got)\b", r"\1does anyone have"),
    (r"(^|\]\s*)any(?:one|body|1)\s+(selling|going|up|around|online|here)\b", r"\1is anyone \2"),
    (r"(^|\]\s*)any(?:one|body|1)\s+(?:seen|saw)\b", r"\1has anyone seen"),
    (r"(^|\]\s*)any(?:one|body|1)\s+can\b", r"\1can anyone"),
    # "WTB Tiger Meat" : "want to buy" seul donnait "voulez acheter" (sans sujet)
    (r"^\s*wtb\b", "I want to buy"), (r"^\s*wts\b", "I want to sell"), (r"^\s*wtt\b", "I want to trade"),
]

# Prix dans un message de commerce ("2s each", "5g", "50c") : en pieces, pas "2s" laisse tel quel.
# Seulement si le message parle d'achat ou de vente ("1s" peut aussi vouloir dire "1 seconde").
_TRADE_RE = re.compile(r"(?i)\b(?:wts|wtb|wtt|want to (?:buy|sell|trade)|each|ea|per|cod|price|selling|buying)\b")
_PRICE_RE = re.compile(r"(?i)\b(\d+)\s?([gsc])\b")
_PRICE_UNIT = {"g": "gold", "s": "silver", "c": "copper"}
# Metier abrege suivi d'un niveau ("Any BS 215+ ?") -> nom entier ("blacksmith 215+"). Sans chiffre on ne touche
# a rien ("bs" = aussi "n'importe quoi" en anglais).
_PROF_ABBR = {"bs": "blacksmith", "lw": "leatherworker", "alch": "alchemist", "alchy": "alchemist",
              "engi": "engineer", "eng": "engineer", "ench": "enchanter", "tailor": "tailor"}
_PROF_RE = re.compile(r"(?i)\b(%s)(?=\s*\d{2,3}\s*\+?)" % "|".join(sorted(_PROF_ABBR, key=len, reverse=True)))
# "q" en fin de phrase apres un mot = quete ("anyone for the attack q ?") ; ailleurs ("q up") = file d'attente
_Q_END_RE = re.compile(r"(?i)(?<=[a-z\]])\s+q(?=\s*[?!.]*\s*$)")
_SERVICE_RE = re.compile(r"(?i)\b(?:lock\s*box(?:es)?|lockpick\w*|junk\s*box(?:es)?|open(?:ing|s)?|enchant\w*|"
                         r"portals?|ports?|summon\w*|craft\w*|mats|free|your mats|wts|selling|lfw)\b")
_LFG_PLACE_RE = re.compile(r"(?i)\b(lfg|lfm)\s+(?=(?:%s)\b)" % "|".join(
    re.escape(k) for k in sorted(LEX_PLACES_EN, key=len, reverse=True)))

# 3) Francais qui contient du jargon anglais ("un last tank et on part") : Google le prend pour de
#    l'anglais et traduit "tank" par "reservoir". Si la phrase contient des mots francais sans
#    ambiguite, on remplace ces expressions par leur forme francaise AVANT l'envoi a Google.
LEX_FR_MIX = [
    (r"\blast\s+(tank|heal|healer|dps)\b", r"dernier \1"),
]
_FR_ONLY_WORDS = set("un une et le les pour des du avec je tu est pas qui dans mon nous vous sur".split())


def fr_mix_fix(text):
    """Francais avec du jargon anglais -> jargon francise (pour Google seulement)."""
    if not (set(re.findall(r"[a-z\u00e0-\u00ff]+", text.lower())) & _FR_ONLY_WORDS):
        return text
    for pat, repl in LEX_FR_MIX:
        text = re.sub(pat, repl, text, flags=re.I)
    return text


_PUNCT_END = re.compile(r"[\s?!.¿¡…:;,~*]+$")
_PUNCT_START = re.compile(r"^[\s?!.¿¡…:;,~*]+")


def _lex_key(text, max_run):
    """minuscules, sans ponctuation au debut / a la fin, lettres repetees ramenees a max_run."""
    t = _PUNCT_START.sub("", _PUNCT_END.sub("", text.strip().lower()))
    t = re.sub(r"\s+", " ", t)
    return re.sub(r"(\w)\1{%d,}" % max_run, r"\1" * max_run, t)


# Jargon WoW ecrit en cyrillique ("ЛФГ ТЮРЬМА" = "LFG Prison") : Google le prend pour des mots russes
RU_SLANG = {"ищу пати": "ищу группу", "в пати": "в группу", "пати": "группа", "пате": "группе", "патю": "группу", "ищу пт": "ищу группу", "в пт": "в группу",    # "pati" = groupe (Google : "Patty")
             "хелпаните": "помогите", "хелпаните пж": "помогите пожалуйста", "хелпанете": "помогите", "хелпани": "помоги", "хелпаните плиз": "помогите пожалуйста", "хелп": "помогите", "хелпаю": "помогу", "хелпану": "помогу", "хелпанет": "поможет", "хелпанёт": "поможет",    # "helpanite" = aidez-moi (argot)
             "плюсуем": "пишите +", "плюсуйте": "пишите +",   # "plusuem" = ecrivez + pour venir
             "лфг": "LFG", "лфм": "LFM", "втс": "WTS", "втб": "WTB", "гс": "GS", "дд": "DPS", "дпс": "DPS",
            "хил": "heal", "танк": "tank", "тюрьма": "Stockade", "тюрьму": "Stockade", "тюрьмы": "Stockade",
            "дедмайны": "Deadmines", "дм": "DM", "вк": "WC", "сфк": "SFK", "ск": "SM"}
_RU_SLANG_RE = re.compile(r"(?<![\w])(" + "|".join(sorted(RU_SLANG, key=len, reverse=True)) + r")(?![\w])", re.I)


# Au revoir familier neerlandais : "toedels! fijne avond!" donnait "des caniches ! Passez une bonne soiree !"
_NL_BYE_RE = re.compile(r"(?<!\w)(?:toedels|toedeloe|toedeledoki|doeg|doei|doeii+)(?!\w)", re.I)


def nl_slang(text):
    return _NL_BYE_RE.sub("tot ziens", text)


def ru_slang(text):
    if not re.search("[\u0400-\u04ff]", text):
        return text
    return _RU_SLANG_RE.sub(lambda m: RU_SLANG[m.group(1).lower()], text)


# Argot de joueur francais, remis en mots normaux avant Google quand on traduit DEPUIS le francais
# (interface anglaise) : "groupe de pexing" -> "groupe de leveling", "slt tlm" -> "salut tout le monde"
FR_SLANG = {"pex": "leveling", "pexing": "leveling", "pexe": "monte de niveau", "pexer": "monter de niveau",
            "slt": "salut", "cc": "coucou", "bjr": "bonjour", "bsr": "bonsoir", "stp": "s'il te pla\u00eet",
            "svp": "s'il vous pla\u00eet", "qqn": "quelqu'un", "qqun": "quelqu'un", "qq1": "quelqu'un",
            "tlm": "tout le monde", "bcp": "beaucoup", "dsl": "d\u00e9sol\u00e9", "dr": "de rien", "jsp": "je ne sais pas",
            "pb": "probl\u00e8me", "pr": "pour", "mdr": "lol", "ptdr": "lol", "donj": "donjon", "donjs": "donjons",
            "grp": "groupe", "jvais": "je vais", "chui": "je suis", "chuis": "je suis", "tkt": "t'inqui\u00e8te",
            "dispo": "disponible", "dispos": "disponibles",
            "lut": "salut", "bjour": "bonjour", "kikou": "coucou", "cv": "\u00e7a va", "mrc": "merci", "mci": "merci",
            "merki": "merci", "bvn": "bienvenue", "jpp": "j'en peux plus", "chepa": "je ne sais pas",
            "osef": "on s'en fout", "tqt": "t'inqui\u00e8te", "pcq": "parce que", "psk": "parce que",
            "pq": "pourquoi", "pkoi": "pourquoi", "koi": "quoi", "kwa": "quoi", "keske": "qu'est-ce que",
            "kestu": "qu'est-ce que tu", "qd": "quand", "qqch": "quelque chose", "rdv": "rendez-vous",
            "mtn": "maintenant", "auj": "aujourd'hui", "ajd": "aujourd'hui", "dmn": "demain", "tjr": "toujours",
            "tjrs": "toujours", "ptet": "peut-\u00eatre", "ptetre": "peut-\u00eatre", "jvien": "je viens",
            "jviens": "je viens", "jreviens": "je reviens", "jsuis": "je suis", "jte": "je te", "jpense": "je pense",
            "dac": "d'accord", "dacc": "d'accord", "ouep": "ouais", "frr": "fr\u00e8re", "frero": "fr\u00e8re",
            "bsx": "bisous", "biz": "bisous", "bn": "bonne nuit", "aplus": "\u00e0 plus", "bonap": "bon app\u00e9tit",
            "trkl": "tranquille", "xptdr": "lol",
            "pg": "pas grave"}   # "hahaha pg" donnait "hahaha page"
_FR_SLANG_RE = re.compile(r"(?<![\w'])(" + "|".join(sorted(FR_SLANG, key=len, reverse=True)) + r")(?![\w'])", re.I)


def fr_slang(text):
    # "[Quete] du monde ?" = "qui vient ?" (et pas "of the world")
    text = re.sub(r"(?i)\b(?:y a |il y a )?du monde\s*(?:pour|\?)", lambda m: "quelqu'un pour" if m.group(0).lower().endswith("pour") else "qui vient ?", text)
    if not looks_french(text) and not sure_french(text) and len(_FR_SLANG_RE.findall(text)) < 2:
        return text
    return _FR_SLANG_RE.sub(lambda m: FR_SLANG[m.group(1).lower()], text)


def lexicon_full(text):
    """Traduction directe d'un message entier court, ou None."""
    if len(text) > 40:
        return None
    for run in (2, 1):                      # "yesss" -> "yess" -> "yes" ; "lolll" -> "lol"
        val = LEX_FULL.get(_lex_key(text, run))
        if val is not None:
            if "?" in text and not val.endswith("?"):
                val += " ?"
            return val
    if "/" in text:                         # "lfg/lfm" -> "cherche groupe / cherche du monde"
        parts = [p for p in text.split("/") if p.strip()]
        vals = [lexicon_full(p) for p in parts]
        if len(parts) > 1 and all(vals):
            return " / ".join(vals)
    return None


def lexicon_expand(text):
    """Remplace les abreviations par l'anglais complet (mots entiers seulement)."""
    for pat, repl in LEX_PHRASES:
        text = re.sub(pat, repl, text, flags=re.I)
    # "LFG Stockades" -> "looking for a group for Stockades" ("lfg" seul devant un nom de donjon donnait
    # "je recherche le groupe La Prison", comme si c'etait le nom du groupe)
    text = _LFG_PLACE_RE.sub(lambda m: "looking for a group for " if m.group(1).lower() == "lfg"
                             else "looking for more players for ", text)
    text = _PROF_RE.sub(lambda m: _PROF_ABBR[m.group(1).lower()], text)
    # message de service (coffrets, enchantements, portails...) : "tip(s)" = pourboire, pas "astuce"
    if _SERVICE_RE.search(text):
        text = re.sub(r"(?i)\btips\b", "gratuities", text)
        text = re.sub(r"(?i)\btip\b", "gratuity", text)
    text = _Q_END_RE.sub(lambda m: m.group(0) if re.search(
        r"(?i)\b(?:anyone|anybody|someone|who|u|you|we|i|pls|plz)$", text[:m.start()]) else " quest", text)
    # prix aussi dans une offre de service ("[Enchant...] 3g or free with your mats" : pas d'icone d'or)
    if _TRADE_RE.search(text) or _SERVICE_RE.search(text):
        text = _PRICE_RE.sub(lambda m: "%s %s" % (m.group(1), _PRICE_UNIT[m.group(2).lower()]), text)
        # "WTS [Objet]3g" : prix colle au lien -> "pour 3 gold" (Google donnait "vendre de l'or [Objet] 3")
        text = re.sub(r"(?i)(Zl\d+x)\s+(\d+\s(?:gold|silver|copper))\b", r"\1 for \2", text)

    def rep(m):
        w = m.group(0)
        full = LEX_EXPAND.get(w.lower())
        return full if full is not None else w
    return re.sub(r"(?<![\w/])[A-Za-z][A-Za-z0-9']*(?:/o|/)?(?![\w])", rep, text)


# Prix en pieces ("100 po", "2pa 50pc") : jamais traduits (po = "apres" en polonais, etc.).
_COIN_RE = re.compile(r"^(?:\s*\d+(?:[.,]\d+)?\s*k?\s*(?:po|pa|pc)(?![A-Za-z\u00c0-\u024f])[\s,.+&;!?-]*(?:et\s+)?)+$", re.I)


def is_coin_only(text):
    """True si le message ne contient que des montants en po / pa / pc (ex. '100 po')."""
    return bool(_COIN_RE.match(text.strip()))


# Mots de jeu que Google traduit dans leur sens courant. (mot du message, langue du message, remplacements
# dans la traduction). Islandais "gildi" = guilde (pas "valeur") ; "unstuck" = se debloquer (pas "se decoller").
WORD_FIXES = [
    # 2.0.8 : "FRESHLY BAKED CRUSADER ENCHANT" (Google : "fraichement cuit") ; "Insight" = Intuition
    (r"(?i)\bbaked\b", "en", [("fra\u00eechement cuite", "toute chaude"), ("fra\u00eechement cuit", "tout chaud")]),
    (r"(?i)\binsight\b", "en", [("Insight", "Intuition")]),
    # "Arcanite bar CD" : on garde le mot des joueurs, "CD", avec l'explication
    (r"(?i)\bcds?\b", "en", [("temps de recharge", "CD (temps de recharge)")]),
    # "summon" = invocation (Google : "convocation")
    (r"(?i)\bsumm?on", "en", [("convocation", "invocation"), ("convoquer", "invoquer"), ("convoque", "invoque")]),
    # "credit for kills" : un kill de monstre (Google : "meurtres")
    (r"(?i)\bkills?\b", "en", [("meurtres", "kills"), ("meurtre", "kill")]),
    # "farming for silk" = farmer (jargon de joueur) ; Google : "je cultive pour la soie"
    (r"(?i)\bfarm", "en", [("fais de l'agriculture", "farme"), ("fait de l'agriculture", "farme"),
                           ("faire de l'agriculture", "farmer"), ("cultiv", "farm")]),
    # "auction house" = hotel des ventes (HV) ; Google : "maison de vente aux encheres"
    (r"(?i)auction|\bah\b", "en", [(r"une maison des? ventes? aux ench\u00e8res", "un h\u00f4tel des ventes"),
                                    (r"la maison des? ventes? aux ench\u00e8res", "l'h\u00f4tel des ventes"),
                                    (r"maison des? ventes? aux ench\u00e8res", "h\u00f4tel des ventes"),
                                    (r"une maison des? ventes?", "un h\u00f4tel des ventes"),
                                    (r"la maison des? ventes?", "l'h\u00f4tel des ventes"),
                                    (r"maison des? ventes?", "h\u00f4tel des ventes"),
                                    (r"la salle des ventes", "l'h\u00f4tel des ventes"),
                                    (r"salle des ventes", "h\u00f4tel des ventes")]),
    (r"(?i)\bgild", "is", [("valeurs", "guildes"), ("valeur", "guilde"), ("values", "guilds"), ("value", "guild")]),
    (r"(?i)\bunstuck\b", "en", [("d\u00e9coll", "d\u00e9bloqu")]),
    # "salty" (argot de joueur) = vexe, aigri ; Google : "sale" (le gout). Les plus longs d'abord.
    (r"(?i)\bsalty\b", "en", [("sal\u00e9es", "vex\u00e9es"), ("sal\u00e9e", "vex\u00e9e"),
                              ("sal\u00e9s", "vex\u00e9s"), ("sal\u00e9", "vex\u00e9")]),
]


def fix_words(src, trans, lang):
    if not trans:
        return trans
    for pat, lg, pairs in WORD_FIXES:
        if lang != lg or not re.search(pat, src):
            continue
        for a, b in pairs:
            trans = re.sub(r"\b%s" % a, b, trans)
            trans = re.sub(r"\b%s" % a.capitalize(), b.capitalize(), trans)
    return trans


# Petites phrases etrangeres que Google traduit mal quand elles sont seules (souvent sans accents).
# (motif du message entier, langue, {langue cible: traduction})
FOREIGN_FULL = [
    # "dobro dosly" (croate / serbe / bosnien "dobro dosli" = bienvenue) -> Google : "bien joue"
    (r"dobro\s*do[s\u0161]l[iy]", "hr", {"fr": "bienvenue", "en": "welcome"}),
]


def foreign_full(text, target):
    """-> (traduction, langue) si le message entier est une de ces phrases, sinon None."""
    t = re.sub(r"[\s!?.,:;^)(*xXdDpP3<>-]+$", "", text.strip())     # smileys / ponctuation a la fin
    for pat, lang, tr in FOREIGN_FULL:
        if re.fullmatch(pat, t, flags=re.I) and target.lower() in tr:
            return tr[target.lower()], lang
    return None


# Annonces automatiques de Questie ("★ Questie : Foulard en laine rouge : 10/10 pour [La couleur du Sang] !") :
# le lien de quete est deja dans la langue du jeu et les chiffres se lisent seuls -> pas de traduction.
# Annonce de Questie ("{rt1} Questie : ..."). Nom different du motif des liens Questie plus haut :
# en 1.9.5 les deux s'appelaient _QUESTIE_RE, celui-ci remplacait l'autre et chaque annonce de Questie
# faisait planter le traitement des messages (plus rien ne s'affichait ensuite).
_QUESTIE_ANNOUNCE_RE = re.compile(r"^\s*(?:\{[^}]*\}\s*|[\u2605\u25cf\u25c6\u25b2\u263e\u25a0\u2716\u2620]\s*)*(?:Questie|Polestar)\s*:", re.I)


def is_questie(text):
    return bool(_QUESTIE_ANNOUNCE_RE.match(text or ""))


_LAUGH_RE = re.compile(r"(?i)^(?:(?:[hj]a){2,}h?|(?:h[eiu]){2,}h?|l+o+l+|x+d+|m+d+r+|k{3,}|ptdr|lmao|rofl)$")


def unknown_abbrev(text):
    """Abreviation inconnue sans voyelle ("lfr", "mm") : Google invente une langue ("lfr" pris pour de
    l'islandais -> "selon"). On l'affiche telle quelle. Les abreviations connues ("brb", "thx") passent."""
    if re.search(r"[^\sA-Za-z0-9?!.,]", text):
        return False
    words = re.findall(r"[A-Za-z]+", text)
    # les rires ne comptent pas : "hahaha pg" -> "pg" reste tel quel (Google donnait "hahaha page")
    words = [w for w in words if not _LAUGH_RE.match(w)]
    if not words or len(words) > 3:
        return False
    return all(not re.search("[aeiouyAEIOUY]", w) and w.lower() not in LEX_EXPAND and w.lower() not in LEX_FULL
               and w.lower() not in SURE_FR and w.lower() not in FR_SLANG for w in words)


def worth_translating(text):
    letters = re.sub(r"[^A-Za-z\u00c0-\u024f\u0400-\u04ff\u0600-\u06ff\u3040-\u9fff]", "", text)
    return len(letters) >= 2


# --------------------------------------------------------------------------
# Application
# --------------------------------------------------------------------------
class App:
    def __init__(self):
        self.cfg = load_config()
        self.tips = {}                       # infobulles recues de ChatFR : nom (minuscules) -> lignes
        try:
            with open(TIPS_PATH, encoding="utf-8") as f:
                self.tips = {k: v for k, v in json.load(f).items() if isinstance(v, list)}
        except (OSError, ValueError, AttributeError):
            self.tips = {}
        self._tips_dirty = False
        self.T = THEMES.get(str(self.cfg.get("theme", "")), _SOMBRE)
        self.root = tk.Tk()
        ico = os.path.join(HERE, "icone.ico")             # 2.0.8 : icone ecrite par le lanceur
        if os.name == "nt" and os.path.exists(ico):
            try:
                self.root.iconbitmap(default=ico)
            except tk.TclError:
                pass
        # erreur dans un bouton ou une minuterie de la fenetre : notee dans erreurs.txt
        def _tk_err(exc, val, tb):
            try:
                raise val
            except Exception:  # noqa
                log_error("fenetre")
        self.root.report_callback_exception = _tk_err
        self.root.title("WoW Traducteur")
        self.root.configure(bg=WIN_HOLE if clear_ui(self.cfg) else self.T["bg"])
        self.root.overrideredirect(True)      # pas de barre de titre Windows : on a la notre
        # coins arrondis de la fenetre : la fenetre est DECOUPEE en forme arrondie (SetWindowRgn).
        # (1.9.8 : couleur rendue transparente -> fenetre "en couches", ou Windows redessinait mal
        # la barre d'ecriture au survol de la souris.)
        self.root.bind("<Configure>", self._win_shape, add="+")
        geo = str(self.cfg.get("geometry", ""))
        # premier lancement : la fenetre se placera sur le tchat de WoW des que ChatFR en donne la place
        self.geo_auto, self.last_geo = not re.match(r"^\d+x\d+\+-?\d+\+-?\d+$", geo), None
        if not re.match(r"^\d+x\d+\+-?\d+\+-?\d+$", geo):     # en attendant : a peu pres sur le tchat
            sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
            gw, gh = min(540, sw), min(300, sh)                      # en bas a gauche, au-dessus des barres
            geo = "%dx%d+%d+%d" % (gw, gh, int(sw * 0.016), max(0, int(sh * 0.885) - gh))
        self.root.geometry(geo)
        self.root.configure(highlightthickness=0 if clear_ui(self.cfg) else self.T["border_w"],
                            highlightbackground=self.T["border"], highlightcolor=self.T["border"])
        self.root.minsize(MIN_W, MIN_H)
        self.inq = queue.Queue()
        self.outq = queue.Queue()
        self.stop = False
        self.nlines = 0
        self.nparsed = 0
        global UI
        if self.cfg.get("ui_lang") not in ("fr", "en"):
            if self.cfg.get("help_seen"):
                # mise a jour depuis une version francaise : on garde le francais sans rien demander
                self.cfg["ui_lang"] = "fr"
                save_config(self.cfg)
            else:
                self.ask_ui_lang()
        UI = self.cfg.get("ui_lang") or "fr"
        self.status = tk.StringVar(value=_("Demarrage..."))
        self.line_lang = {}          # numero de ligne -> langue d'origine
        self.line_chan = {}
        self.apply_window_cfg()
        self._first_run = not self.cfg.get("help_seen")
        self.build_ui()
        # cliquer sur la fenetre ne prend plus le clavier a WoW (seule la zone "Ecrire" le prend)
        self.root.bind("<FocusOut>", lambda e: self.root.after(80, self._give_back_keyboard), add="+")
        self.root.after(300, lambda: self.set_noactivate(True))
        self.show_welcome()                          # tout en haut, avant les messages
        self.root.after(1500, self.show_news)
        if self.cfg.get("risk_ack") != RISK_NOTICE_VER:   # avertissement, une fois par version du texte
            self.root.after(900, self.show_risk_notice)
        self.root.after(30000, self._svc_tick)       # historique des services : enregistre toutes les 30 s
        if os.environ.get("WOWTRAD_UPDATED"):        # relance juste apres une mise a jour en un clic
            self.root.after(300, self.show_updated)
        threading.Thread(target=self.reader, daemon=True).start()
        threading.Thread(target=self.bridge_reader, daemon=True).start()
        threading.Thread(target=self.worker, daemon=True).start()
        threading.Thread(target=self.watch_wow, daemon=True).start()
        threading.Thread(target=self.watch_front, daemon=True).start()
        if not self.cfg.get("help_seen"):            # premier lancement : on montre l'aide une fois
            self.root.after(800, self._first_help)
        threading.Thread(target=self.check_update, daemon=True).start()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(100, self.poll)

    def ask_ui_lang(self):
        """Premier lancement : Francais (premier choix) ou English. Anglais -> tchat traduit en anglais."""
        T = self.T
        self.root.withdraw()
        w = tk.Toplevel(self.root)
        w.title("WoW Traducteur")
        w.configure(bg=T["panel"])
        w.attributes("-topmost", True)
        w.resizable(False, False)
        sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
        w.geometry("360x190+%d+%d" % (max(0, (sw - 360) // 2), max(0, (sh - 190) // 2)))
        tk.Label(w, text="Choisis ta langue\nChoose your language", bg=T["panel"], fg=T["fg"],
                 font=("Segoe UI", 12, "bold"), justify="center").pack(pady=(18, 14))
        choice = {"v": "fr"}

        def pick(code):
            choice["v"] = code
            w.destroy()
        for label, code, main in (("Fran\u00e7ais", "fr", True), ("English", "en", False)):
            tk.Button(w, text=label, command=lambda c=code: pick(c), width=18,
                      bg=T["accent"] if main else T["btn"], fg=T["accent_fg"] if main else T["btn_fg"],
                      activebackground=T["accent_act"] if main else T["btn_act"], relief="flat", bd=0,
                      pady=5, cursor="hand2", font=("Segoe UI", 10, "bold" if main else "normal")).pack(pady=3)
        w.protocol("WM_DELETE_WINDOW", lambda: pick("fr"))
        w.grab_set()
        self.root.wait_window(w)
        self.set_ui_lang(choice["v"], first=True)
        self.root.deiconify()

    def set_ui_lang(self, code, first=False):
        """Change la langue de l'interface ; en passant a l'anglais, le tchat est traduit en anglais (et inversement)."""
        old = self.cfg.get("ui_lang")
        self.cfg["ui_lang"] = code
        if first or (old and old != code and self.cfg.get("target") == old):
            self.cfg["target"] = code
            if self.cfg.get("out_lang") == code:
                self.cfg["out_lang"] = "en" if code == "fr" else "fr"
        save_config(self.cfg)

    # ---- ne pas prendre le clavier a WoW ----------------------------------
    def chat_font(self, bold=False, delta=0):
        """2.0.8 : police du tchat selon les Reglages (police, gras, italique). bold : texte deja en gras
        (traductions, pseudo...). Par defaut : texte normal (+ ombre sur fond transparent)."""
        fam = str(self.cfg.get("font_family") or "Segoe UI")
        st = str(self.cfg.get("text_style") or "normal")
        opts = []
        if bold or st in ("gras", "gras_italique"):
            opts.append("bold")
        if st in ("italique", "gras_italique"):
            opts.append("italic")
        return (fam, int(self.cfg["font_size"]) + delta) + tuple(opts)

    def _wheel_catcher_loop(self):
        """2.0.8 : fond transparent -> dans le vide, Windows envoie la souris au jeu et la molette ne
        faisait plus defiler le tchat. Une fenetre presque invisible (opacite 1 %) est posee juste
        DERRIERE la zone du tchat : elle recoit la molette et fait defiler. Elle ne prend jamais le clavier."""
        try:
            want = (clear_ui(self.cfg) and getattr(self, "chat", None) is not None
                    and not getattr(self, "_rolled", None) and self.root.state() == "normal"
                    and self.root.winfo_viewable())
            cat = getattr(self, "_catcher", None)
            if want:
                if cat is None:
                    cat = self._catcher = tk.Toplevel(self.root)
                    cat.overrideredirect(True)
                    cat.configure(bg="#000000")
                    cat.attributes("-alpha", 0.01)
                    cat.attributes("-topmost", True)
                    cat.bind("<MouseWheel>", lambda e: self.chat._on_wheel(e) if getattr(self, "chat", None) else None)
                    for seq in ("<ButtonPress-1>", "<ButtonRelease-1>", "<ButtonPress-3>", "<ButtonRelease-3>"):
                        cat.bind(seq, lambda e, q=seq: self._catcher_click(e, q))
                    cat.update_idletasks()
                    self._catcher_noactivate(cat)
                    self._catcher_geo = None
                c = self.chat
                x0, y0 = c.winfo_rootx(), c.winfo_rooty()
                x1, y1 = x0 + c.winfo_width(), y0 + c.winfo_height()
                ob = getattr(self, "_outbar", None)            # + la barre pour repondre (transparente aussi)
                if ob is not None and ob.winfo_ismapped():
                    x0, x1 = min(x0, ob.winfo_rootx()), max(x1, ob.winfo_rootx() + ob.winfo_width())
                    y1 = max(y1, ob.winfo_rooty() + ob.winfo_height())
                geo = "%dx%d+%d+%d" % (x1 - x0, y1 - y0, x0, y0)
                if cat.state() != "normal":
                    cat.deiconify()
                    self._catcher_geo = None
                if geo != self._catcher_geo:
                    self._catcher_geo = geo
                    cat.geometry(geo)
                    cat.lower(self.root)                 # toujours sous le traducteur (texte et boutons cliquables)
            elif cat is not None and cat.state() == "normal":
                cat.withdraw()
        except Exception:  # noqa
            pass
        self.root.after(150, self._wheel_catcher_loop)

    def _catcher_click(self, e, seq):
        """Clic recu par la couche invisible (sur une partie transparente) : on le passe a ce qui est
        dessine a cet endroit dans le traducteur (case pour ecrire, bouton, tchat)."""
        try:
            # (pas winfo_containing : sous Windows, un point transparent "appartient" a la couche elle-meme)
            w = self.root
            while True:
                for ch in reversed(w.winfo_children()):
                    if isinstance(ch, tk.Toplevel) or not ch.winfo_ismapped():
                        continue
                    x, y = ch.winfo_rootx(), ch.winfo_rooty()
                    if x <= e.x_root < x + ch.winfo_width() and y <= e.y_root < y + ch.winfo_height():
                        w = ch
                        break
                else:
                    break
            if w is self.root:
                return
            w.event_generate(seq, x=e.x_root - w.winfo_rootx(), y=e.y_root - w.winfo_rooty(),
                             rootx=e.x_root, rooty=e.y_root)
        except tk.TclError:
            pass

    def _catcher_noactivate(self, win):
        if os.name != "nt":
            return
        try:
            u = ctypes.windll.user32
            get = getattr(u, "GetWindowLongPtrW", None) or u.GetWindowLongW
            put = getattr(u, "SetWindowLongPtrW", None) or u.SetWindowLongW
            get.restype, get.argtypes = ctypes.c_ssize_t, [ctypes.c_void_p, ctypes.c_int]
            put.restype, put.argtypes = ctypes.c_ssize_t, [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
            u.GetParent.restype, u.GetParent.argtypes = ctypes.c_void_p, [ctypes.c_void_p]
            h = u.GetParent(win.winfo_id()) or win.winfo_id()
            put(h, -20, get(h, -20) | 0x08000000 | 0x00000080)   # WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW
        except Exception:  # noqa
            pass

    def set_noactivate(self, on):
        """WS_EX_NOACTIVATE : un clic sur la fenetre (lien, defilement, bouton) ne lui donne pas le
        clavier, WoW le garde (on peut continuer a bouger, parler aux PNJ). Seule la zone "Ecrire"
        reprend le clavier quand on clique dedans (take_keyboard)."""
        if os.name != "nt":
            return
        try:
            u = ctypes.windll.user32
            get = getattr(u, "GetWindowLongPtrW", None) or u.GetWindowLongW
            put = getattr(u, "SetWindowLongPtrW", None) or u.SetWindowLongW
            get.restype, get.argtypes = ctypes.c_ssize_t, [ctypes.c_void_p, ctypes.c_int]
            put.restype, put.argtypes = ctypes.c_ssize_t, [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
            u.GetParent.restype, u.GetParent.argtypes = ctypes.c_void_p, [ctypes.c_void_p]
            h = u.GetParent(self.root.winfo_id()) or self.root.winfo_id()
            st = get(h, -20)                                 # GWL_EXSTYLE
            new = (st | 0x08000000) if on else (st & ~0x08000000)
            if new != st:
                put(h, -20, new)
        except Exception:  # noqa
            pass

    def _follow_cursor(self, _e=None):
        """Le texte defile pour que la fin (la ou on ecrit) reste visible dans la case."""
        try:
            if self.out_entry.index("insert") >= self.out_entry.index("end"):
                self.out_entry.xview_moveto(1.0)
        except tk.TclError:
            pass

    def take_keyboard(self, _e=None):
        """Clic dans "Ecrire" (ou sur un pseudo) : la fenetre prend le clavier pour que tu ecrives."""
        self.set_noactivate(False)
        try:
            self.root.focus_force()
            self.out_entry.focus_set()
        except tk.TclError:
            pass

    def _give_back_keyboard(self):
        """Tu es reparti dans WoW (ou ailleurs) : la fenetre redevient "sans clavier" au clic."""
        try:
            if self.root.focus_get() is None:
                self.set_noactivate(True)
        except (tk.TclError, KeyError):
            self.set_noactivate(True)

    # ---- interface -------------------------------------------------------
    def apply_window_cfg(self):
        self.root.attributes("-topmost", bool(self.cfg["topmost"]))
        if sys.platform.startswith("win"):          # 2.0.8 : fond du tchat transparent
            clear = clear_ui(self.cfg)
            try:
                self.root.attributes("-transparentcolor", WIN_HOLE if clear else "")
            except tk.TclError:
                pass
        try:
            self.root.attributes("-alpha", float(self.cfg["alpha"]))
        except tk.TclError:
            pass

    def build_ui(self):
        r = self.root
        T = self.T
        BAR = T["bar"]
        # 2.0.6 : barre du haut moderne, dessinee sur un canevas (comme Polestar) : une image de fond
        # aux couleurs du theme (aurore, etoiles ou rose des vents, dessinees par le programme), et
        # les boutons poses DESSUS (plats, fond arrondi seulement au survol). Voir HeaderBar.
        clear = clear_ui(self.cfg)                     # 2.0.8 : fond transparent -> barre minimale, sans decor
        bar = HeaderBar(r, T, motif=THEME_MOTIF.get(self.cfg.get("theme", "Sombre"), "stars"), clear=clear)
        self._bar = bar
        bar.pack(fill="x")
        tk.Frame(r, bg=WIN_HOLE if clear else _mix(T["accent"], BAR, 0.45), height=1).pack(fill="x")    # trait d'accent
        logo = None if clear else self._logo_image(BAR)  # "Mon logo" (image du joueur), a la place de l'embleme
        if clear:
            bar.add_button("\u2725", None, kind="grip", font=("Segoe UI Symbol", 11), pad=6)   # poignee : deplacer
        elif logo is not None:
            self._emblem_img = logo
            bar.add_image(self._emblem_img)
        elif T["emblem"]:
            self._emblem_img = tk.PhotoImage(data=base64.b64encode(emblem_png(T["emblem"], BAR)).decode("ascii"),
                                             format="png")
            bar.add_image(self._emblem_img)
        if T["label"] and not clear:
            bar.add_label(T["label"], T["label_fg"])
        bar.add_button(_("⚙ Réglages"), self.open_settings)
        self._clear_btn = bar.add_button(_("Effacer"), self.clear, visible=not clear)
        bar.add_button("?", self.open_help, visible=not clear)
        bar.add_button(_("Bug"), self.open_bug)            # (garde aussi en fond transparent)
        # bouton cache, affiche seulement si une nouvelle version existe sur GitHub
        self.update_btn = bar.add_button("", self.do_update, kind="accent", visible=False)
        bar.add_button("✕", self.on_close, side="right", kind="close", font=("Segoe UI", 10), pad=10)
        minb = bar.add_button("—", self.minimize, side="right", font=("Segoe UI", 10), pad=10)
        self._minb = minb
        if getattr(self, "_rolled", None):              # theme change pendant que la fenetre est repliee
            minb.config(text="□", font=("Segoe UI", 11))
        # cadenas : dessine (pas d'emoji, mal affiche par tkinter sous Windows)
        self.lock_cv = bar.add_button("", self.toggle_lock, side="right", width=22, pad=0,
                                      draw=lambda b: self.draw_lock())
        self._minimized = False
        r.bind("<Map>", self._on_map)
        r.bind_all("<Control-Shift-J>", lambda e: self.toggle_journal())   # cache : journal des traductions
        r.bind_all("<Control-Shift-j>", lambda e: self.toggle_journal())
        # texte d'etat : raccourci quand la place manque ("OK · 12 msg"), au lieu d'etre coupe au debut
        if getattr(self, "_stat_trace", None):
            try:
                self.status.trace_remove("write", self._stat_trace)
            except tk.TclError:
                pass
        self._stat_trace = self.status.trace_add("write", lambda *a, hb=bar: hb.set_status(self.status.get()))
        bar.set_status(self.status.get())
        # glisser la barre (hors boutons) pour deplacer la fenetre
        bar.on_drag(self._drag_start, self._drag_move, lambda e: self._save_geometry())

        mid = tk.Frame(r, bg=WIN_HOLE if clear else T["bg"])
        mid.pack(fill="both", expand=True, padx=8, pady=(2, 0))     # le tchat descend jusqu'a la barre
        self.text = tk.Text(mid, bg=T["bg"], fg=T["fg"], wrap="word", relief="flat", state="disabled",
                            font=self.chat_font(), cursor="arrow",
                            insertbackground=T["fg"], spacing1=3, padx=2, height=4, highlightthickness=0, bd=0)
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        tc = WIN_HOLE if clear else T["bg"]            # fond transparent : seul le curseur de defilement se voit
        style.configure("Dark.Vertical.TScrollbar", background=T["scroll"], troughcolor=tc, bordercolor=tc,
                        lightcolor=T["scroll"], darkcolor=T["scroll"], gripcount=0, width=7)
        style.map("Dark.Vertical.TScrollbar", background=[("active", T["scroll_act"])])
        style.layout("Dark.Vertical.TScrollbar", [("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
            ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
        # projet "Fond" : tchat dessine sur un canevas avec une image de fond (le tk.Text reste, cache,
        # il garde le texte et ses tags). Desactive ou en cas de probleme : l'ancien tk.Text, affiche.
        self.chat = None
        if ((self.cfg.get("chat_bg", True) or self.cfg.get("chat_transparent"))
                and not getattr(self, "_chat_bg_failed", False)):
            try:
                self.chat = ChatCanvas(mid, self)
            except Exception:  # noqa
                log_error("tchat avec image de fond (creation)")
                self.chat = None
        if self.chat is not None:
            if clear:                                  # fond transparent : barre fine a contour
                sb = ClearScroll(mid, self.chat)
                sb.pack(side="right", fill="y", padx=(4, 0), pady=(2, 2))
            else:
                sb = ttk.Scrollbar(mid, command=self.chat.yview, style="Dark.Vertical.TScrollbar")
                sb.pack(side="right", fill="y")
            self.chat.scrollcmd = sb.set
            self.chat.pack(side="left", fill="both", expand=True)
            self.chat.bind("<Motion>", self.on_motion)
            self.chat.bind("<Leave>", self.on_text_leave)
            self.chat.bind("<Button-3>", self.on_right_click)
        else:
            sb = ttk.Scrollbar(mid, command=self.text.yview, style="Dark.Vertical.TScrollbar")
            self.text.configure(yscrollcommand=sb.set)
            sb.pack(side="right", fill="y")
            self.text.pack(side="left", fill="both", expand=True)
        if not getattr(self, "_copy_bound", False):     # Ctrl+C : copie la selection du tchat dessine
            self._copy_bound = True
            r.bind_all("<Control-c>", self._chat_copy, add="+")
            r.bind_all("<Control-C>", self._chat_copy, add="+")
        for k, c in (T["colors"] or COLORS).items():
            self.text.tag_configure(k, foreground=c)
        for k in ("whisper", "whisper_out"):           # couleur des chuchotements propre au theme
            self.text.tag_configure(k, foreground=T.get("whisper", COLORS["whisper"]))
        # traduction en gras : c'est elle qu'on lit, elle doit ressortir plus que le message d'origine
        self.text.tag_configure("trans", foreground=T["trans"], lmargin1=18, lmargin2=18,
                                font=self.chat_font(bold=True))
        self.text.bind("<Motion>", self.on_motion)          # survol des liens -> fiche de l'objet
        self.text.bind("<Leave>", self.on_text_leave)
        # chuchotements : bande de fond + mot "Chuchotement" en gras (visible meme sans distinguer le rose)
        # style choisi dans les Reglages (barre a gauche / bande de fond / rien) : voir apply_whisper_style
        self.apply_whisper_style()
        self.text.tag_configure("wlabel", font=self.chat_font(bold=True))
        self.text.tag_configure("alert", background=T["alert_bg"])
        self.text.tag_configure("badge", foreground=T["badge"])
        self.text.tag_configure("err", foreground=T["err"])
        for unit in COIN_COLORS:                 # texte "po" / "pa" / "pc" cache derriere son icone
            self.text.tag_configure("coin_" + unit, elide=True)
        for i in PING_SHAPES:                    # symbole du ping cache derriere son image
            self.text.tag_configure("pingimg_%d" % i, elide=True)
        self.text.tag_configure("me", foreground=T["me"])
        self.text.tag_configure("name", foreground=T["name"],    # apres les canaux : la couleur du pseudo prime
                                font=self.chat_font(bold=True))
        # ton propre pseudo : en gras comme les autres, mais pas "cliquable pour repondre"
        self.text.tag_configure("myname", font=self.chat_font(bold=True))
        # lien Ko-fi du message d'accueil (au lancement du traducteur seulement, jamais dans le jeu)
        self.text.tag_configure("kofi", foreground="#6fa8ff" if not T["colors"] else "#0058b0", underline=True)
        self.text.tag_bind("kofi", "<Button-1>", lambda e: webbrowser.open(KOFI_URL))
        self.text.tag_bind("kofi", "<Enter>", lambda e: self.text.config(cursor="hand2"))
        self.text.tag_bind("kofi", "<Leave>", lambda e: self.text.config(cursor=""))
        self.text.tag_configure("news", foreground=T["name"], font=self.chat_font(bold=True))
        self.apply_colors()                      # palette pour daltoniens / couleurs choisies a la main
        for i, (_w, _s, c) in enumerate(PING_ICONS):             # icones des pings, dans leur couleur
            self.text.tag_configure("ping_%d" % i, foreground=c)
        for code, c in (T["links"] or LINK_COLORS).items():     # en dernier : la couleur du lien prime
            self.text.tag_configure("link_" + code, foreground=c)
            if code == "o":                                      # lien sans fiche : pas de main au survol
                continue
            # main au survol : un clic ouvre la fiche sur Wowhead (voir on_click)
            self.text.tag_bind("link_" + code, "<Enter>", lambda e: self.text.config(cursor="hand2"))
            self.text.tag_bind("link_" + code, "<Leave>", lambda e: self.text.config(cursor=""))
        self.text.bind("<Button-1>", self.on_click)
        self.text.bind("<Button-3>", self.on_right_click)    # clic droit sur un pseudo : chuchotement

        P = T["panel"]
        out = tk.Frame(r, bg=WIN_HOLE if clear else P)
        out.pack(side="bottom", fill="x", padx=8, pady=(0, 16 if clear else 8), before=mid)   # (transparent : la poignee ne cache pas le contour)
        # une seule barre (1.9.8) : [FR -> EN] [ta phrase] [x] | [ABC] [Traduire + copier], sur fond de case
        E = T["entry"]
        FG, MUT, NAME, ACT = T["fg"], T["muted"], T["name"], T["btn_act"]
        RING = "#c8cdd2"
        if clear:      # 2.0.8 : fond transparent -> barre transparente, juste un contour fin (le jeu se voit dedans)
            E, FG, MUT, NAME, ACT = WIN_HOLE, "#ffffff", "#e2e6ea", "#ffd34d", "#2a3038"
        BF = ("Segoe UI", 10, "bold") if clear else None   # textes de la barre : gras, un peu plus grands
        bar = tk.Frame(out, bg=E, highlightthickness=1 if clear else 0, highlightbackground=RING,
                       highlightcolor=RING)
        self._outbar = bar
        bar.grid(row=0, column=0, sticky="ew", padx=4, pady=(3, 3))
        out.columnconfigure(0, weight=1)
        bar.columnconfigure(1, weight=1)
        B = E if clear else T["btn"]
        lf = tk.Frame(bar, bg=B)
        lf.grid(row=0, column=0, sticky="ns")
        # destinataire du chuchotement (clic sur un pseudo) : "A Nom (FR) ->" + croix pour annuler
        self.reply_lbl = tk.Label(lf, text=("%s \u2192" % UI.upper()), bg=B, fg=NAME,
                                  font=BF or ("Segoe UI", 9, "bold"), padx=0)
        self.reply_lbl.pack(side="left", padx=(8, 0))
        self.reply_x = FlatButton(lf, text="\u2715", command=lambda: self.set_reply_to(None), bg=B, fg=MUT,
                                 activebackground=B, activeforeground=FG, relief="flat", bd=0,
                                 highlightthickness=0, padx=2, pady=0, cursor="hand2", font=("Segoe UI", 8))
        # width=1 : la case prend juste la place restante (avec sa largeur par defaut, dans une petite
        # fenetre, une partie passait sous les boutons et le curseur sortait de la partie visible)
        self.out_entry = tk.Entry(bar, bg=E, fg=FG, insertbackground=FG, relief="flat",
                                  highlightthickness=0, width=1)
        if BF:
            self.out_entry.configure(font=BF)
        self.out_entry.grid(row=0, column=1, sticky="ew", padx=(8, 0), ipady=4)
        # texte d'aide en gris DANS la case vide (pas du vrai texte : il n'est jamais traduit ni copie)
        self.out_ph = tk.Label(self.out_entry, text=_("\u00c9cris ici en fran\u00e7ais\u2026"), bg=E,
                               fg=MUT, anchor="w", padx=0, pady=0, bd=0, cursor="xterm")
        if BF:
            self.out_ph.configure(font=BF)
        self.out_ph.bind("<Button-1>", lambda e: (self.out_entry.focus_set(), self.take_keyboard()))
        if not getattr(self, "_ph_loop", False):        # une seule boucle, meme si la fenetre est refaite
            self._ph_loop = True
            self.root.after(150, self._ph_update)
            self.root.after(500, self._wheel_catcher_loop)
        # croix : efface vite le texte a traduire et le dernier resultat (touche Echap aussi)
        xb = FlatButton(bar, text="\u2715", command=self.clear_out, bg=E, fg=MUT,
                  activebackground=ACT, activeforeground=T["err"], relief="flat", bd=0,
                  highlightthickness=0, padx=2, pady=0, cursor="hand2",
                  font=("Segoe UI", 8))
        xb.grid(row=0, column=2, sticky="ns", padx=(0, 4))    # petite croix
        self._add_hint(xb, _("\u2715 : efface ta phrase (touche \u00c9chap aussi)."))
        self.out_lang = tk.StringVar(value=self.cfg["out_lang"])
        # langue de reponse : bouton "EN ▴" qui ouvre une liste VERS LE HAUT (la fenetre est souvent en bas)
        self.out_lang_btn = FlatButton(lf, text="", command=self.open_lang_menu, bg=B, fg=NAME,
                                      activebackground=ACT, activeforeground=NAME, relief="flat", bd=0,
                                      highlightthickness=0, padx=6, cursor="hand2", font=BF or ("Segoe UI", 9, "bold"))
        self.out_lang_btn.pack(side="left", fill="y", padx=(2, 2))
        self._add_hint(self.out_lang_btn, _("Langue dans laquelle ta phrase sera traduite (clique pour la changer)."))
        # correcteur (orthographe / grammaire) : corrige le texte de la case, sans le traduire.
        # Active par defaut seulement en francais (lexique de fautes teste en francais) ;
        # en anglais, il faut l'activer soi-meme ("correcteur": true dans les reglages).
        if self.cfg.get("correcteur", UI == "fr"):
            # petit bouton "ABC✓" (symbole des correcteurs) : la case Ecrire garde presque toute sa place
            tk.Frame(bar, bg="#6a7078" if clear else ACT, width=1).grid(row=0, column=3, sticky="ns")   # petit trait
            cb = FlatButton(bar, text="\u2713 ABC", command=self.correct_out, bg=E, fg=FG,
                           activebackground=ACT, activeforeground=FG, relief="flat", bd=0,
                           highlightthickness=0, padx=8, cursor="hand2", font=BF or ("Segoe UI", 8, "bold"))
            cb.grid(row=0, column=4, sticky="ns")
            self._add_hint(cb, _("ABC (b\u00eata) : corrige et copie en fran\u00e7ais, SANS traduire. Correcteur en d\u00e9veloppement : relis avant d'envoyer."))
        self.out_lang.trace_add("write", lambda *a: self._show_lang())
        self._show_lang()
        tb = FlatButton(bar, text=_("Traduire + copier"), command=self.send_out,
                       bg=E if clear else T["accent"], fg=NAME if clear else T["accent_fg"],
                       activebackground=ACT if clear else T["accent_act"],
                       activeforeground=NAME if clear else T["accent_fg"],
                       relief="flat", highlightthickness=0, bd=0, padx=12, font=BF or ("Segoe UI", 9, "bold"))
        tb.grid(row=0, column=5, sticky="ns")
        # coins arrondis de la barre : 4 petites images posees par-dessus les coins (tkinter n'arrondit pas)
        self._corner_imgs = []
        TBC = E if clear else T["accent"]
        for corner, inside, rx, ry in (("nw", B, 0, 0), ("sw", B, 0, 1),
                                       ("ne", TBC, 1, 0), ("se", TBC, 1, 1)):
            try:
                png = (corner_png(9, WIN_HOLE, WIN_HOLE, corner, ring=RING, ring_w=1, hard_out=True) if clear
                       else corner_png(9, inside, P, corner))
                img = tk.PhotoImage(data=base64.b64encode(png).decode("ascii"), format="png")
            except tk.TclError:
                continue
            self._corner_imgs.append(img)
            tk.Label(bar, image=img, bd=0, padx=0, pady=0, highlightthickness=0).place(
                relx=rx, rely=ry, anchor={"nw": "nw", "sw": "sw", "ne": "ne", "se": "se"}[corner],
                bordermode="outside" if clear else "inside")
        self._add_hint(tb, _("Traduit ta phrase dans la langue choisie et copie la traduction."))
        # plus de ligne d'info sous la barre : les messages ("Copie !", erreurs...) s'affichent dans une
        # petite bulle au-dessus de la barre, et les explications des boutons en info-bulle au survol
        old_info = getattr(self, "out_result", None)
        self.out_result = InfoBubble(self)
        if isinstance(old_info, InfoBubble):
            self.out_result._text, self.out_result._fg = old_info._text, old_info._fg
        # Entree ne fait rien : on clique sur "Traduire + copier" ou "ABC" (par reflexe, ca traduisait sans le vouloir)
        self.out_entry.bind("<Button-1>", self.take_keyboard, add="+")
        # tu commences a ecrire : la bulle d'info ("Reponse en Groupe...") disparait, elle a ete lue
        self.out_entry.bind("<Key>", lambda e: self.out_result._hide(), add="+")
        self.out_entry.bind("<Escape>", lambda e: self.clear_out())
        self.out_entry.bind("<KeyRelease>", self._follow_cursor, add="+")
        self.set_reply_to(getattr(self, "reply_to", None), quiet=True,      # garde le canal (theme change...)
                          kind=getattr(self, "reply_kind", None), chan=getattr(self, "reply_chan", None))

        grip = tk.Label(r, text="\u25e2", bg=WIN_HOLE if clear else T["bg"], fg=T["scroll_act"], font=("Segoe UI", 9))
        try:
            grip.configure(cursor="size_nw_se")
        except tk.TclError:
            pass
        self._grip = grip
        if not getattr(self, "_rolled", None):          # fenetre repliee : pas de poignee sur la barre
            grip.place(relx=1.0, rely=1.0, x=-3, y=-2, anchor="se")    # decale : laisse la place au coin arrondi
        self._round_window()
        grip.bind("<ButtonPress-1>", self._resize_start)
        grip.bind("<B1-Motion>", self._resize_move)
        grip.bind("<ButtonRelease-1>", lambda e: self._save_geometry())

    def _coin_image(self, unit):
        """Petite pile de pieces (or, argent, cuivre) aux bords lisses, a la taille du texte."""
        cache = self.__dict__.setdefault("_coin_imgs", {})
        try:
            px = int(self.cfg["font_size"]) * self.root.winfo_fpixels("1i") / 72.0   # taille du texte en pixels
        except Exception:  # noqa
            px = int(self.cfg["font_size"]) * 4 / 3.0
        size = max(12, int(round(px * 1.05)))     # un peu plus haut que les chiffres
        key = (unit, size)
        if key not in cache:
            data = base64.b64encode(coin_png(unit, size)).decode("ascii")
            cache[key] = tk.PhotoImage(data=data, format="png")
        return cache[key]

    def _ping_image(self, index):
        """Losange du ping (Menace, Par ici), a la taille du texte."""
        cache = self.__dict__.setdefault("_ping_imgs", {})
        try:
            px = int(self.cfg["font_size"]) * self.root.winfo_fpixels("1i") / 72.0
        except Exception:  # noqa
            px = int(self.cfg["font_size"]) * 4 / 3.0
        size = max(12, int(round(px * 1.15)))
        key = (index, size)
        if key not in cache:
            cache[key] = tk.PhotoImage(data=base64.b64encode(ping_png(index, size)).decode("ascii"), format="png")
        return cache[key]

    def _insert_with_coins(self, text, tags):
        """Insere du texte ; dans les messages du jeu, po / pa / pc deviennent une icone de piece.
        Le texte reste la (cache) : il revient au copier-coller et au changement de theme."""
        t = self.text
        tags = tuple(tags)
        ping_tag = next((g for g in tags if g.startswith("pingimg_")), None)
        if ping_tag:                             # losange du ping (et son symbole cache, pour le copier-coller)
            t.image_create("end", image=self._ping_image(int(ping_tag[8:])), padx=1, align="center")
            t.insert("end", text, tags)
            return
        unit_tag = next((g for g in tags if g.startswith("coin_")), None)
        if unit_tag:                             # restauration (changement de theme) : remettre l'icone
            t.image_create("end", image=self._coin_image(unit_tag[5:]), padx=1, align="baseline")
            t.insert("end", text, tags)
            return
        if "coins" not in tags:
            t.insert("end", text, tags)
            return
        text = COIN_WORDS_RE.sub(lambda m: " " + COIN_WORDS[m.group(1).lower()], text)
        pos = 0
        for m in COIN_RE.finditer(text):
            t.insert("end", text[pos:m.start()], tags)     # piece collee au chiffre, comme dans WoW
            t.image_create("end", image=self._coin_image(m.group(2)), padx=1, align="baseline")
            t.insert("end", m.group(2), tags + ("coin_" + m.group(2),))
            pos = m.end()
        t.insert("end", text[pos:], tags)

    def add(self, *parts):
        """parts: (texte, tag...)"""
        t = self.text
        # on ne descend tout seul que si la toute derniere ligne est visible : avant (98 % du texte),
        # avec un long historique, remonter de quelques messages comptait encore comme "en bas"
        # "end-2l" : debut du dernier message (la toute derniere ligne, vide, n'est pas toujours affichee)
        chat = getattr(self, "chat", None)
        if chat is not None:                     # tchat dessine : c'est lui qui sait si on etait en bas
            at_end = chat.at_bottom()
            first_changed = int(t.index("end-1c").split(".")[0])
        else:
            at_end = t.yview()[1] >= 0.999 or t.dlineinfo("end-2l") is not None or t.dlineinfo("end-1c") is not None
        t.configure(state="normal")
        # le retour a la ligne final d'un message est mis seulement quand le suivant arrive : sinon une
        # ligne vide restait toujours affichee entre le dernier message et la barre d'ecriture
        if getattr(self, "_nl_pending", False):
            t.insert("end", "\n")
            self._nl_pending = False
        for p in parts:
            self._insert_with_coins(p[0], p[1:])
        if t.get("end-2c", "end-1c") == "\n":
            t.delete("end-2c", "end-1c")
            self._nl_pending = True
        t.configure(state="disabled")
        if chat is not None:
            chat.changed(first_changed, at_end)
        elif at_end:
            t.see("end")
        n = int(t.index("end-1c").split(".")[0])
        if n > 1500:
            cut = chat.height_of(1, 400) if chat is not None else 0
            t.configure(state="normal")
            t.delete("1.0", "400.0")
            t.configure(state="disabled")
            self.line_lang = {}
            self.line_chan = {}
            if chat is not None:
                chat.invalidate(shift=cut)

    def _show_lang(self):
        code = (self.out_lang.get() or "en").strip().lower()
        try:
            self.out_lang_btn.config(text="%s \u25b4" % code.upper())
        except Exception:  # noqa
            pass

    def open_lang_menu(self):
        """Liste des langues de reponse : 3 rapides, puis "Autre langue..." ; s'ouvre au-dessus du bouton."""
        T = self.T
        kw = dict(tearoff=0, bg=T["entry"], fg=T["fg"], activebackground=T["accent"],
                  activeforeground=T["accent_fg"], bd=0)
        m = tk.Menu(self.root, **kw)
        sub = tk.Menu(m, **kw)
        quick, others = lang_lists()
        for name, code in quick:
            m.add_radiobutton(label="%s (%s)" % (name, code), variable=self.out_lang, value=code)
        m.add_separator()
        for name, code in others:
            sub.add_radiobutton(label="%s (%s)" % (name, code), variable=self.out_lang, value=code)
        m.add_cascade(label=_("Autre langue\u2026"), menu=sub)
        m.update_idletasks()
        b = self.out_lang_btn
        x, y = b.winfo_rootx(), b.winfo_rooty() - m.winfo_reqheight()
        try:
            m.tk_popup(x, max(0, y))
        finally:
            m.grab_release()

    def apply_colors(self):
        """Couleurs des canaux, traductions et pseudos (onglet Couleurs des Reglages), tout de suite."""
        col = effective_colors(self.T, self.cfg)
        for k, c in col.items():
            self.text.tag_configure(k, foreground=c)
        self.apply_whisper_style()
        if getattr(self, "chat", None) is not None:
            self.chat.restyle()

    def apply_whisper_style(self):
        """Chuchotements : fine barre rose a gauche, bande de fond ou rien (le mot "Chuchotement" en gras reste).
        Les lignes ont toujours les 3 marques (wbg, wbar, wpad) : changer le reglage refait aussi les anciennes."""
        T = self.T
        style = str(self.cfg.get("whisper_style", "barre"))
        pink = effective_colors(T, self.cfg)["whisper"]
        band = _mix(pink, T["bg"], 0.22)         # bande de fond : la meme teinte, tres attenuee
        t = self.text
        t.tag_configure("wbg", background=(band if style == "bande" else ""))
        try:
            if style == "barre":
                t.tag_configure("wbar", lmargin1=4, lmargin2=4, lmargincolor=pink)
            else:
                t.tag_configure("wbar", lmargin1="", lmargin2="", lmargincolor="")
        except tk.TclError:                      # Tk trop ancien (pas de lmargincolor) : bande de fond
            t.tag_configure("wbg", background=band)
            style = "bande"
        # petit espace devant "->" : la traduction reste decalee comme les autres (la barre remplace le retrait)
        t.tag_configure("wpad", elide=(style != "barre"))
        t.tag_raise("wbar")                      # la marge de la barre passe avant le retrait des traductions
        if getattr(self, "chat", None) is not None:
            self.chat.restyle()                  # les anciens chuchotements sont redessines

    def apply_theme(self, name):
        """Change de theme tout de suite : reconstruit la fenetre en gardant le tchat affiche."""
        self.T = THEMES.get(name, _SOMBRE)
        cov = getattr(self, "_cover", None)          # cache-bande refait aux couleurs du nouveau theme
        if cov is not None:
            try:
                cov.destroy()
            except tk.TclError:
                pass
            self._cover, self._cover_shown = None, False
        dump = self.text.dump("1.0", "end-1c", text=True, tag=True)
        out_lang = self.out_lang.get()
        out_msg = self.out_result.cget("text")
        upd = self.update_btn.cget("text") if self.update_btn.winfo_manager() else ""
        for wdg in self.root.winfo_children():
            if not isinstance(wdg, tk.Toplevel):
                wdg.destroy()
        clr = clear_ui(self.cfg)
        self.root.configure(bg=WIN_HOLE if clr else self.T["bg"], highlightthickness=0 if clr else self.T["border_w"],
                            highlightbackground=self.T["border"], highlightcolor=self.T["border"])
        self.build_ui()
        self.text.configure(state="normal")
        tags = []
        for kind, val, _idx in dump:
            if kind == "tagon":
                tags.append(val)
            elif kind == "tagoff":
                if val in tags:
                    tags.remove(val)
            elif kind == "text":
                self._insert_with_coins(val, tuple(tags))
        self.text.configure(state="disabled")
        self.text.see("end")
        if self.chat is not None:
            self.chat.invalidate(to_end=True)
        self.out_lang.set(out_lang)
        self.out_result._text = out_msg                 # garde le message sans rouvrir de bulle
        if upd:
            self.update_btn.config(text=upd)
            self.update_btn.pack(side="left", padx=3, pady=4, after=self._clear_btn)
        # cache-bande refait aux couleurs du theme, quelle que soit la raison de la reconstruction
        # (logo arrive en arriere-plan, retour a l'ancien tchat...) : avant, il disparaissait
        self.root.after_idle(self._update_cover)

    def clear(self):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.configure(state="disabled")
        self.line_lang = {}
        self.line_chan = {}
        self._nl_pending = False
        if getattr(self, "chat", None) is not None:
            self.chat.top = 0
            self.chat.invalidate(to_end=True)

    LOGO_PX = 22

    LOGO_RAW = 88                                   # le detourage se fait en grand (4x), puis reduit

    def _logo_image(self, bar_color):
        """Mon logo : l'image du joueur reduite a la taille de la barre (22 px). Son fond (parties
        transparentes d'un PNG, ou bord d'une seule couleur, ex. blanc) est retire et remplace par la
        couleur de la barre. Etape lente (outil d'images) en arriere-plan ; detourage rapide ici."""
        src = self.cfg.get("chat_logo_file")
        if not src or not os.path.exists(src):
            return None
        lid = self.cfg.get("chat_logo_id", "0")
        out = os.path.join(BG_DIR, "logo_%s_%s.png" % (lid, bar_color[1:]))
        raw = os.path.join(BG_DIR, "logo_%s_raw.png" % lid)
        if not os.path.exists(out) and os.path.exists(raw):
            try:
                logo_cutout(raw, out, bar_color, self.LOGO_RAW, self.LOGO_PX)
            except Exception:  # noqa
                log_error("logo (detourage)")
                return None
        if not os.path.exists(out):
            # jamais pendant la construction de la fenetre (le demarrage restait bloque) : preparation en
            # arriere-plan, puis la fenetre est refaite avec le logo ; en attendant, l'embleme du theme
            if getattr(self, "_logo_pending", None) != raw:
                self._logo_pending = raw
                res = {}

                def run():
                    os.makedirs(BG_DIR, exist_ok=True)
                    # parties transparentes -> magenta (couleur reperee puis retiree au detourage)
                    res["ok"] = prepare_bg(src, raw, self.LOGO_RAW, self.LOGO_RAW, "#ff00ff", 0, "entiere")

                def check():
                    if "ok" not in res:
                        self.root.after(300, check)
                        return
                    if res["ok"] and self._logo_pending == raw:
                        self.apply_theme(self.cfg.get("theme", "Sombre"))
                threading.Thread(target=run, daemon=True).start()
                self.root.after(300, check)
            return None
        try:
            return tk.PhotoImage(file=out)
        except tk.TclError:
            return None

    def set_custom_logo(self, path):
        """Mon logo : copie l'image dans le dossier des reglages ; None : embleme normal du theme."""
        try:
            os.makedirs(BG_DIR, exist_ok=True)
            for f in os.listdir(BG_DIR):
                if f.startswith("logo_"):                  # ancien logo (source et versions preparees)
                    try:
                        os.remove(os.path.join(BG_DIR, f))
                    except OSError:
                        pass
        except OSError:
            pass
        for k in ("chat_logo_file", "chat_logo_name"):
            self.cfg.pop(k, None)
        if path:
            try:
                dst = os.path.join(BG_DIR, "logo_source" + os.path.splitext(path)[1].lower())
                shutil.copyfile(path, dst)
                self.cfg["chat_logo_file"], self.cfg["chat_logo_name"] = dst, os.path.basename(path)
                self.cfg["chat_logo_id"] = str(int(time.time()))
            except OSError:
                log_error("logo (copie)")
        save_config(self.cfg)

    def set_custom_bg(self, path):
        """Mon image de fond : copie l'image choisie dans le dossier des reglages (elle reste meme si
        l'originale est deplacee) et efface les anciennes versions preparees. None : retour au fond dessine."""
        try:
            os.makedirs(BG_DIR, exist_ok=True)
            for f in os.listdir(BG_DIR):
                if f.startswith("fond_") or f.startswith("source."):
                    try:
                        os.remove(os.path.join(BG_DIR, f))
                    except OSError:
                        pass
        except OSError:
            pass
        for k in ("chat_bg_file", "chat_bg_name"):
            self.cfg.pop(k, None)
        if path:
            try:
                dst = os.path.join(BG_DIR, "source" + os.path.splitext(path)[1].lower())
                shutil.copyfile(path, dst)
                self.cfg["chat_bg_file"], self.cfg["chat_bg_name"] = dst, os.path.basename(path)
                self.cfg["chat_bg_id"] = str(int(time.time()))
            except OSError:
                log_error("image de fond (copie)")
        save_config(self.cfg)

    def chat_failed(self):
        """Le tchat dessine a eu un probleme (note dans erreurs.txt) : on repasse a l'ancien tk.Text,
        sans rien perdre du tchat, jusqu'au prochain lancement."""
        if getattr(self, "_chat_bg_failed", False):
            return
        self._chat_bg_failed = True
        self.root.after_idle(lambda: self.apply_theme(self.cfg.get("theme", "Sombre")))

    def _chat_copy(self, e=None):
        """Ctrl+C : copie le texte selectionne dans le tchat dessine (sauf si la case Ecrire a sa selection)."""
        chat = getattr(self, "chat", None)
        if chat is None:
            return None
        w = e.widget if e is not None else None
        try:
            if isinstance(w, tk.Entry) and w.selection_present():
                return None
        except tk.TclError:
            pass
        if chat.copy():
            self.out_result.config(text=_("Texte du tchat copi\u00e9."), fg=self.T["muted"])
            return "break"
        return None

    def _idx(self, event):
        """Index du caractere sous la souris (tchat dessine ou ancien tk.Text)."""
        chat = getattr(self, "chat", None)
        if chat is not None and event.widget is chat:
            return chat.index_at(event.x, event.y)
        return self.text.index("@%d,%d" % (event.x, event.y))

    def save_tips(self):
        self._tips_dirty = False
        try:
            tmp = TIPS_PATH + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.tips, f, ensure_ascii=False)
            os.replace(tmp, TIPS_PATH)
        except OSError:
            pass

    def close_tip(self):
        w = getattr(self, "_tip_win", None)
        if w is not None and w.winfo_exists():
            w.destroy()
        self._tip_win = None

    def show_tip(self, name, lines, color, x, y):
        """Petit cadre facon infobulle de WoW, pres de la souris. Clic dessus pour fermer."""
        self.close_tip()
        wh = next((ln[4:] for ln in lines if ln.startswith("\x01wh=")), "")    # page Wowhead (ChatFR 2.1.0)
        lines = [ln for ln in lines if not ln.startswith("\x01")]
        base = WOWHEAD_BASE if UI == "fr" else WOWHEAD_BASE.replace("/fr/", "/")
        wh_url = base + wh if wh else base + "search?q=" + urllib.parse.quote(name.strip().strip("[]"))
        w = tk.Toplevel(self.root)
        self._tip_win = w
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        w.configure(bg="#c0c0c0")                          # liseré gris clair
        f = tk.Frame(w, bg="#0a0d1c", padx=10, pady=7)
        f.pack(padx=1, pady=1)
        fs = int(self.cfg["font_size"])
        tk.Label(f, text=name, bg="#0a0d1c", fg=color, font=("Segoe UI", fs + 1, "bold"),
                 anchor="w", justify="left", wraplength=340).pack(fill="x")
        for ln in lines:
            ln = re.sub(r"\s*\|n\s*", " ", ln).strip()   # "|n" = retour a la ligne de WoW ("Composants : |nRouleau...")
            if not ln:
                continue
            low = ln.lower()
            if low.startswith(("utiliser", "équipé", "chances quand", "use:", "equip:")):
                c = "#1eff00"
            elif ln.startswith(("\"", "\u00ab", "\u201c")):
                c = "#ffd100"
            elif low.startswith(("requiert", "niveau", "level", "requires")):
                c = "#ffffff"
            else:
                c = "#e8e8e8"
            if COIN_RE.search(COIN_WORDS_RE.sub(lambda m: " " + COIN_WORDS[m.group(1).lower()], ln)):
                self._tip_coin_line(f, ln, c, fs)       # "Prix de vente : 11 pa 36 pc" -> pieces, comme dans WoW
                continue
            tk.Label(f, text=ln, bg="#0a0d1c", fg=c, font=("Segoe UI", fs), anchor="w",
                     justify="left", wraplength=340).pack(fill="x")
        more = tk.Label(f, text=_("Voir sur Wowhead \u2197"), bg="#0a0d1c", fg="#6fa8ff", cursor="hand2",
                        font=("Segoe UI", fs - 1, "underline"), anchor="w")
        if wh != "-":                                # "-" : recapitulatif de mort, rien a voir sur Wowhead
            more.pack(fill="x", pady=(6, 0))
        more.bind("<Button-1>", lambda e: (webbrowser.open(wh_url),
                                           self.close_tip()))
        for wdg in [w, f] + [c for c in f.winfo_children() if c is not more]:
            wdg.bind("<ButtonRelease-1>", lambda e: self.close_tip())
        w.bind("<Escape>", lambda e: self.close_tip())
        # se ferme aussi toute seule : quand la souris en sort, ou au bout de 8 s si on n'y va pas
        state = {"in": False}

        def enter(_e):
            state["in"] = True

        def leave(_e):
            def check():
                if self._tip_win is w and w.winfo_exists() and getattr(self, "_hover_name", None) != name:
                    px, py = w.winfo_pointerxy()
                    x0, y0 = w.winfo_rootx(), w.winfo_rooty()
                    if not (x0 <= px < x0 + w.winfo_width() and y0 <= py < y0 + w.winfo_height()):
                        self.close_tip()
            w.after(300, check)

        def timeout():
            if self._tip_win is w and w.winfo_exists() and not state["in"]:
                if getattr(self, "_hover_name", None) == name:   # souris toujours sur le lien
                    w.after(1000, timeout)
                else:
                    self.close_tip()
        w.bind("<Enter>", enter)
        w.bind("<Leave>", leave)
        w.after(8000, timeout)
        w.update_idletasks()
        tw, th = w.winfo_reqwidth(), w.winfo_reqheight()
        sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
        px = min(max(0, x + 14), sw - tw)
        py = y + 14 if y + 14 + th <= sh else max(0, y - th - 10)
        band = getattr(self, "_band_rect", None)
        if band:
            # la fiche ne doit jamais recouvrir la bande de cases (sinon "Pont image : signal absent")
            bx, by, bw, bh = band[0] - 8, band[1] - 8, band[2] + 16, band[3] + 16

            def hits(qx, qy):
                return qx < bx + bw and qx + tw > bx and qy < by + bh and qy + th > by
            if hits(px, py):
                for qx, qy in ((px, y - th - 10),                       # au-dessus de la souris
                               (bx + bw + 4, py), (bx - tw - 4, py),    # a droite / a gauche de la bande
                               (px, by - th - 4), (px, by + bh + 4)):   # au-dessus / en dessous de la bande
                    qx, qy = min(max(0, qx), sw - tw), min(max(0, qy), sh - th)
                    if not hits(qx, qy):
                        px, py = qx, qy
                        break
        w.geometry("+%d+%d" % (px, py))

    def _tip_coin_line(self, parent, ln, color, fs):
        """Ligne de fiche avec un prix : le texte, et une petite piece a la place de po / pa / pc."""
        row = tk.Frame(parent, bg="#0a0d1c")
        row.pack(fill="x", anchor="w")
        text = COIN_WORDS_RE.sub(lambda m: " " + COIN_WORDS[m.group(1).lower()], ln)
        pos = 0
        for m in COIN_RE.finditer(text):
            part = text[pos:m.start()]
            if part:
                tk.Label(row, text=part, bg="#0a0d1c", fg=color, font=("Segoe UI", fs),
                         padx=0).pack(side="left", padx=(1 if pos == 0 else 0, 0))
            tk.Label(row, image=self._coin_image(m.group(2)), bg="#0a0d1c", padx=0,
                     bd=0).pack(side="left", padx=(2, 1))      # piece collee au chiffre, comme dans WoW
            pos = m.end()
        if text[pos:].strip():
            tk.Label(row, text=text[pos:], bg="#0a0d1c", fg=color, font=("Segoe UI", fs),
                     padx=0).pack(side="left")
        for wdg in [row] + row.winfo_children():           # clic dessus : ferme la fiche, comme le reste
            wdg.bind("<ButtonRelease-1>", lambda e: self.close_tip())
        return row

    def set_reply_to(self, name, quiet=False, kind=None, chan=None):
        """Destinataire des reponses. Sans kind : chuchotement ("/w Nom texte"). Avec le canal du message
        clique (guilde, groupe, raid, dire, crier, canal numerote) : "/g texte", "/p texte", "/2 texte"..."""
        self.reply_to = name or None
        self.reply_kind, self.reply_chan = (kind, chan) if name else (None, None)
        cmd, label = None, None
        if self.reply_to and kind in REPLY_CMD:
            cmd, fr, en = REPLY_CMD[kind]
            label = en if UI == "en" else fr
        elif self.reply_to and kind in ("channel", "lfg") and CHAN_NUM.get(chan or ""):
            cmd = "/%d" % CHAN_NUM[chan]
            label = (chan.split(" - ")[0])[:16]
        if self.reply_to and not cmd:             # chuchotement (ou canal sans numero connu)
            # nom court a l'affichage (le /w garde le nom entier) : "A Taskuton Parantaja (FR)" mangeait la zone d'ecriture
            short = self.reply_to if len(self.reply_to) <= 10 else self.reply_to[:9].rstrip() + "\u2026"
            cmd, label = "/w %s" % self.reply_to, _("\u00c0 %s") % short
        self.reply_cmd, self.reply_label = cmd, label
        if self.reply_to:
            # nom du canal a sa couleur (guilde en vert, groupe en bleu...), chuchotement comme avant
            col = self.T["name"] if cmd.startswith("/w ") else (self.T["colors"] or COLORS).get(kind, self.T["name"])
            # sans "(FR)" (la case dit deja "Ecris ici en francais") : plus de place pour ecrire
            self.reply_lbl.config(text="%s \u2192" % label, fg=col)
            self.reply_x.pack(side="left", padx=(3, 0), after=self.reply_lbl)
            if not quiet:
                if cmd.startswith("/w "):
                    self.out_result.config(text=_("Chuchotement \u00e0 %s : ta reponse sera copiee avec /w %s")
                                           % (self.reply_to, self.reply_to), fg=self.T["muted"])
                else:
                    self.out_result.config(text=_("R\u00e9ponse en %s : ta r\u00e9ponse sera copi\u00e9e avec %s (clic droit sur le pseudo : chuchotement)")
                                           % (label, cmd), fg=self.T["muted"])
                self.take_keyboard()
        else:
            self.reply_lbl.config(text=("%s \u2192" % UI.upper()), fg=self.T["name"])
            self.reply_x.pack_forget()
            if not quiet:
                self.out_result.config(text=_("Reponse normale (sans /w)."), fg=self.T["muted"])

    def link_at(self, idx):
        """(tag, nom) du lien d'objet / de quete sous l'index, ou (None, "")."""
        link = next((t for t in self.text.tag_names(idx) if t.startswith("link_")), None)
        if not link:
            return None, ""
        rng = self.text.tag_prevrange(link, idx + "+1c")
        if not rng:
            return (link, "") if link != "link_o" else (None, "")
        # plusieurs liens colles ("[A][B][C]") forment une seule zone : on garde celui vise
        full = self.text.get(*rng)
        off = len(self.text.get(rng[0], idx))
        a, b = full.rfind("[", 0, off + 1), full.find("]", off)
        name = full[a + 1:b].strip() if (a != -1 and b != -1 and a < b) else full.strip().strip("[]").strip()
        if link == "link_o" and name.lower() not in self.tips:
            # autre lien du jeu sans fiche. [Vous avez succombe.] en a une avec ChatFR 2.0.1 : derniers coups recus
            return None, ""
        return link, name

    def open_link_tip(self, link, name, x, y):
        if link == "name_who":                         # fiche d'un joueur : pas de page Wowhead
            self.show_tip(name, list(self.whois.get(name.lower(), [])) + ["\x01wh=-"], self.T["name"], x, y)
            self._tip_name = name
            return
        lines = self.tips.get(name.lower())
        col = self.text.tag_cget(link, "foreground") or self.T["fg"]
        if not lines:                            # pas recue (lien d'avant la mise a jour...)
            if link == "link_a":                 # haut fait : le jeu n'envoie pas de fiche
                lines = [_("(haut fait : le détail est sur Wowhead)")]
            elif link == "link_e" and name.lower() in PROFESSIONS:   # lien de metier : pas de fiche
                lines = [_("(lien de métier : clique dessus dans WoW pour voir ses recettes)")]
            elif link.startswith("link_q"):        # quete inconnue du jeu (pas dans ton journal) : jamais recue
                lines = [_("(le jeu ne donne pas la fiche de cette quête, souvent tant qu'elle n'est pas "
                           "dans ton journal : vois-la sur Wowhead)")]
            else:
                lines = [_("(fiche pas encore reçue du jeu : elle arrivera au prochain lien de cet objet)")]
        self.show_tip(name, lines, col, x, y)
        self._tip_name = name

    def on_motion(self, event):
        """Survol d'un lien : la fiche s'affiche apres un court instant, comme dans WoW."""
        idx = self._idx(event)
        link, name = self.link_at(idx)
        tags = self.text.tag_names(idx)
        chat = getattr(self, "chat", None)
        if chat is not None:                     # main au survol des liens (le canevas n'a pas de tag_bind)
            hand = "kofi" in tags or any(g.startswith("link_") and g != "link_o" for g in tags) or bool(name)
            want = "hand2" if hand else ""
            if str(chat.cget("cursor")) != want:
                chat.config(cursor=want)
        wtag = "name" if "name" in tags else ("link_o" if "link_o" in tags else None)
        if not name and wtag and self.cfg.get("player_card", False):
            # pseudo (auteur, ou [Pseudo] dans "vient de se connecter") : sa fiche, si l'option est cochee
            rng = self.text.tag_prevrange(wtag, idx + "+1c")
            who = self.text.get(*rng).strip().strip("[]").strip() if rng else ""
            if who and who.lower() in getattr(self, "whois", {}):
                link, name = "name_who", who
        job = getattr(self, "_hover_job", None)
        if name and name == getattr(self, "_hover_name", None):
            return
        if job:
            self.root.after_cancel(job)
            self._hover_job = None
        self._hover_name = name or None
        if name:
            self._hover_job = self.root.after(250, lambda: (
                setattr(self, "_hover_job", None),
                self.open_link_tip(link, name, self.root.winfo_pointerx(), self.root.winfo_pointery())))
        elif getattr(self, "_tip_win", None) is not None:
            self.root.after(300, self._close_tip_if_away)

    def on_text_leave(self, _event):
        job = getattr(self, "_hover_job", None)
        if job:
            self.root.after_cancel(job)
            self._hover_job = None
        self._hover_name = None
        self.root.after(300, self._close_tip_if_away)

    def _close_tip_if_away(self):
        """Ferme la fiche si la souris n'est ni sur son lien ni sur la fiche elle-meme."""
        w = getattr(self, "_tip_win", None)
        if w is None or not w.winfo_exists():
            return
        if getattr(self, "_hover_name", None) == getattr(self, "_tip_name", None):
            return
        px, py = w.winfo_pointerxy()
        x0, y0 = w.winfo_rootx(), w.winfo_rooty()
        if not (x0 <= px < x0 + w.winfo_width() and y0 <= py < y0 + w.winfo_height()):
            self.close_tip()

    def on_click(self, event):
        idx = self._idx(event)
        if getattr(self, "chat", None) is not None and "kofi" in self.text.tag_names(idx):
            webbrowser.open(KOFI_URL)                    # lien Ko-fi du message d'accueil
            return
        link, name = self.link_at(idx)
        if link:                                         # clic sur un objet / une quete : sa fiche
            if name:
                self.open_link_tip(link, name, event.x_root, event.y_root)
            return
        self.close_tip()
        ln = int(idx.split(".")[0])
        if "name" in self.text.tag_names(idx):         # clic sur un pseudo : on repond dans le canal du message
            rng = self.text.tag_prevrange("name", idx + "+1c")
            if rng:
                who = self.text.get(*rng).strip()      # sur Forever les pseudos ont souvent 2 mots
                if who:
                    tags = self.text.tag_names(idx)
                    kind = next((k for k in ("guild", "officer", "party", "raid", "say", "emote", "yell",
                                              "channel", "lfg", "whisper") if k in tags), None)
                    self.set_reply_to(who, kind=kind, chan=self.line_chan.get(ln))
        for k in (ln, ln - 1):
            if k in self.line_lang:
                lang = self.line_lang[k]
                if lang is None:
                    # message deja dans ta langue (guildien francais...) : reponse sans traduction, copiee telle quelle
                    lang = self.cfg["target"]
                # 2.0.7 : seulement si "Langue de reponse automatique" est cochee. Decochee (par defaut),
                # la langue choisie (anglais) reste : un clic sur un message francais de la guilde ne la
                # remplacait plus par "fr" (reponses plus traduites), et c'etait garde pour la suite.
                if not self.cfg.get("reply_lang_auto", False):
                    return
                if lang and lang != "?" and lang != self.out_lang.get():
                    self.out_lang.set(lang)
                    self.out_result.config(text=_("Langue de reponse : %s") % lang)
                return

    def on_right_click(self, event):
        """Clic droit sur un pseudo : chuchotement (/w Nom), quel que soit le canal du message."""
        idx = self._idx(event)
        if "name" in self.text.tag_names(idx):
            rng = self.text.tag_prevrange("name", idx + "+1c")
            who = self.text.get(*rng).strip() if rng else ""
            if who:
                self.set_reply_to(who)

    def show_welcome(self):
        """Message d'accueil a chaque lancement : la version. Le lien Ko-fi seulement au premier
        lancement d'une nouvelle version (apres une mise a jour), pas tous les jours."""
        self.add((_("Bienvenue dans WoW Traducteur %s !") % VERSION + "\n", "news"))
        if self.cfg.get("journal"):
            self.add((_("Journal des traductions : activ\u00e9 (tape /journal puis \u00ab Traduire + copier \u00bb pour l'arr\u00eater).") + "\n", "badge"))
        if not self._first_run and self.cfg.get("last_version") != VERSION:
            self.add((_("Le traducteur est gratuit. Pour me soutenir : "), "badge"),
                     (KOFI_URL.replace("https://", ""), "kofi"), ("\n", "badge"))

    def toggle_journal(self):
        """/journal (ou Ctrl+Maj+J) : active / arrete le journal des traductions. A l'arret, ouvre le dossier."""
        self.cfg["journal"] = not self.cfg.get("journal")
        save_config(self.cfg)
        if self.cfg["journal"]:
            self.add((_("\u2713 Journal des traductions activ\u00e9 (tape /journal puis \u00ab Traduire + copier \u00bb pour l'arr\u00eater et ouvrir le dossier).") + "\n", "news"))
        else:
            self.add((_("Journal des traductions arr\u00eat\u00e9.") + "\n", "news"))
            try:
                os.makedirs(JOURNAL_DIR, exist_ok=True)
                os.startfile(JOURNAL_DIR)
            except Exception:  # noqa
                pass
        return "break"

    def on_chatfr_ver(self, ver):
        """ChatFR envoie sa version toutes les 30 s : si elle differe de la notre, on previent (une fois)."""
        def num(v):                                # 2.0.8 : 3 premiers numeros seulement (ChatFR 2.0.7.1 = correctif
            return tuple(int(x) for x in re.findall(r"\d+", v))[:3]     # de l'addon seul, pas une autre version)
        if ver:
            self._chatfr_ver = ver                 # pour le rapport de bug
        if not ver or num(ver) == num(VERSION) or getattr(self, "_ver_warned", None) == ver:
            return
        self._ver_warned = ver
        if num(ver) < num(VERSION):
            msg = _("\u26a0 ChatFR est en %s, le traducteur en %s : mets ChatFR \u00e0 jour (CurseForge), puis relance le jeu.")
        else:
            msg = _("\u26a0 ChatFR est en %s, le traducteur en %s : mets le traducteur \u00e0 jour (bouton dans les R\u00e9glages).")
        self.add((msg % (ver, VERSION) + "\n", "err"))

    def show_updated(self):
        old = os.environ.pop("WOWTRAD_UPDATED", "")
        self.add((_("\u2713 Mise \u00e0 jour termin\u00e9e : %s \u2192 %s. Pense aussi \u00e0 mettre ChatFR \u00e0 jour (CurseForge).")
                  % (old, VERSION) + "\n", "news"))

    def show_news(self, force=False):
        """Apres une mise a jour (jamais au premier lancement, qui montre deja l'aide) :
        une petite fenetre avec les nouveautes, une seule fois. force=True : bouton de l'aide "?",
        pour relire les notes de version quand on veut."""
        if not force:
            if self.cfg.get("last_version") == VERSION:
                return
            self.cfg["last_version"] = VERSION
            save_config(self.cfg)
            if self._first_run:
                return
        T = self.T
        lines = NEWS["en" if UI == "en" else "fr"]
        w = tk.Toplevel(self.root)
        w.title(lines[0].rstrip(" :"))
        w.configure(bg=T["panel"])
        w.attributes("-topmost", True)
        sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
        w.geometry("560x400+%d+%d" % (max(0, (sw - 560) // 2), max(0, (sh - 400) // 2)))
        fs = int(self.cfg["font_size"])
        tk.Label(w, text=lines[0], bg=T["panel"], fg=T["name"], font=("Segoe UI", fs + 2, "bold"),
                 anchor="w").pack(fill="x", padx=14, pady=(12, 6))
        bar = tk.Frame(w, bg=T["panel"])
        bar.pack(side="bottom", pady=10)
        t = tk.Text(w, bg=T["bg"], fg=T["fg"], wrap="word", relief="flat", padx=12, pady=8,
                    font=("Segoe UI", fs), highlightthickness=0, bd=0, spacing1=2, spacing3=4, cursor="arrow")
        t.pack(fill="both", expand=True, padx=12)
        # une version = un titre ("Nouveau en 2.0.1", "2.0.0") puis une puce par nouveaute (separees par " ; ")
        # avec retrait des lignes suivantes : avant, chaque version etait un seul gros paragraphe
        t.tag_configure("head", font=("Segoe UI", fs, "bold"), foreground=T["name"], spacing1=8)
        t.tag_configure("item", lmargin1=6, lmargin2=22)
        for ln in lines[1:]:
            body = ln.lstrip("- ").strip()
            m = re.match(r"^((?:Nouveau en|New in)\s+[\d.]+|[\d.]+)\s*:\s*(.*)$", body, re.S)
            if m:
                t.insert("end", m.group(1) + "\n", "head")
                parts = [p.strip() for p in re.split(r"\s*;\s+", m.group(2)) if p.strip()]
            else:
                parts = [body]
            for part in parts:
                t.insert("end", "\u2022  " + part[:1].upper() + part[1:] + "\n", "item")
        t.configure(state="disabled")

        def help_():
            w.destroy()
            self.open_help()
        tk.Button(bar, text="OK", command=w.destroy, bg=T["accent"], fg=T["accent_fg"],
                  activebackground=T["accent_act"], activeforeground=T["accent_fg"], relief="flat", bd=0,
                  padx=18, pady=3, cursor="hand2").pack(side="left", padx=6)
        tk.Button(bar, text=_("Tout ce qu'il sait faire (?)"), command=help_, bg=T["btn"], fg=T["btn_fg"],
                  activebackground=T["btn_act"], activeforeground=T["btn_fg"], relief="flat", bd=0,
                  padx=12, pady=3, cursor="hand2").pack(side="left", padx=6)

    # ---- aide ("?") --------------------------------------------------------
    def _first_help(self):
        self.cfg["help_seen"] = True
        save_config(self.cfg)
        self.open_help()

    def open_help(self):
        old = getattr(self, "_help_win", None)
        if old is not None and old.winfo_exists():
            old.deiconify()
            old.lift()
            return
        T = self.T
        w = tk.Toplevel(self.root)
        self._help_win = w
        w.title(_("WoW Traducteur %s - ce qu'il sait faire") % VERSION)
        w.configure(bg=T["panel"])
        w.attributes("-topmost", True)
        sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()         # centree a l'ecran
        w.geometry("560x520+%d+%d" % (max(0, (sw - 560) // 2), max(0, (sh - 520) // 2)))
        fs = int(self.cfg["font_size"])
        t = tk.Text(w, bg=T["bg"], fg=T["fg"], wrap="word", relief="flat", padx=12, pady=10,
                    font=("Segoe UI", fs), highlightthickness=0, bd=0, spacing1=2, spacing3=2, cursor="arrow")
        row = tk.Frame(w, bg=T["panel"])
        row.pack(side="bottom", pady=8)
        # relire les notes de version a tout moment (avant : seulement une fois, apres une mise a jour)
        nb = FlatButton(row, text=_("Nouveaut\u00e9s des versions"), command=lambda: self.show_news(force=True), bg=T["btn"], fg=T["btn_fg"],
                        activebackground=T["btn_act"], activeforeground=T["btn_fg"], padx=12, pady=3)
        nb.pack(side="left", padx=6)
        cb_ = FlatButton(row, text=_("Fermer"), command=w.destroy, bg=T["accent"], fg=T["accent_fg"],
                         activebackground=T["accent_act"], activeforeground=T["accent_fg"], padx=12, pady=3)
        cb_.pack(side="left", padx=6)
        sb = ttk.Scrollbar(w, orient="vertical", command=t.yview, style="Dark.Vertical.TScrollbar")
        t.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        t.pack(fill="both", expand=True)
        t.tag_configure("h", font=("Segoe UI", fs + 2, "bold"), foreground=T["name"], spacing1=10, spacing3=4)
        t.tag_configure("li", lmargin1=8, lmargin2=22)
        t.tag_configure("url", foreground="#6fa8ff", underline=True)
        t.tag_bind("url", "<Button-1>", lambda e: webbrowser.open(KOFI_URL))
        t.tag_bind("url", "<Enter>", lambda e: t.configure(cursor="hand2"))
        t.tag_bind("url", "<Leave>", lambda e: t.configure(cursor="arrow"))
        for line in (HELP_TEXT_EN if UI == "en" else HELP_TEXT).strip().splitlines():
            if line.startswith("# "):
                t.insert("end", line[2:] + "\n", "h")
            elif line.startswith("- ") and KOFI_URL in line:
                head = line[2:].split(KOFI_URL)[0]
                t.insert("end", "\u2022  " + head, "li")
                t.insert("end", KOFI_URL, ("li", "url"))
                t.insert("end", "\n", "li")
            elif line.startswith("- "):
                t.insert("end", "\u2022  " + line[2:] + "\n", "li")
            else:
                t.insert("end", line + "\n")
        t.configure(state="disabled")

    # ---- bouton "Bug" : rapport envoye depuis la boite mail du joueur -------------
    # Aucun mot de passe ni service avec cle : le traducteur prepare le mail (adresse, sujet, texte),
    # le joueur l'envoie lui-meme. Les captures et fichiers sont mis dans un dossier a glisser dans le mail.
    def open_bug(self):
        old = getattr(self, "_bug_win", None)
        if old is not None and old.winfo_exists():
            old.deiconify()
            old.lift()
            old.focus_force()
            return
        T = self.T
        P = T["panel"]
        w = tk.Toplevel(self.root)
        self._bug_win = w
        w.title(_("Signaler un bug"))
        w.configure(bg=P)
        w.attributes("-topmost", True)
        self._color_titlebar(w)
        sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
        w.geometry("500x560+%d+%d" % (max(0, (sw - 500) // 2), max(0, (sh - 560) // 2)))
        w.minsize(420, 480)
        st = {"shots": [], "dir": None, "subject": "", "body": ""}

        def btn(parent, text, cmd, main=False, **kw):
            b = FlatButton(parent, text=text, command=cmd,
                           bg=T["accent"] if main else T["btn"], fg=T["accent_fg"] if main else T["btn_fg"],
                           activebackground=T["accent_act"] if main else T["btn_act"],
                           activeforeground=T["accent_fg"] if main else T["btn_fg"],
                           padx=kw.pop("padx", 14), pady=kw.pop("pady", 4),
                           font=("Segoe UI", 9, "bold" if main else "normal"), **kw)
            return b

        # ---- page 1 : description + captures ----
        p1 = tk.Frame(w, bg=P)
        p2 = tk.Frame(w, bg=P)
        p1.pack(fill="both", expand=True, padx=14, pady=12)
        tk.Label(p1, text=_("Qu'est-ce qui s'est passé ?"), bg=P, fg=T["fg"],
                 font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x")
        desc = tk.Text(p1, height=8, wrap="word", bg=T["entry"], fg=T["fg"], insertbackground=T["fg"],
                       relief="flat", highlightthickness=1, highlightbackground=T["border"],
                       highlightcolor=T["accent"], font=("Segoe UI", 10), padx=8, pady=6)
        desc.pack(fill="both", expand=True, pady=(4, 10))
        tk.Label(p1, text=_("Captures d'écran (facultatif)"), bg=P, fg=T["fg"],
                 font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x")
        shots_row = tk.Frame(p1, bg=P)
        shots_row.pack(fill="x", pady=(4, 10))
        shots_lbl = tk.Label(shots_row, text=_("Aucune capture"), bg=P, fg=T["muted"], anchor="w",
                             justify="left", wraplength=300, font=("Segoe UI", 9))

        def show_shots():
            if st["shots"]:
                names = ", ".join(os.path.basename(f) for f in st["shots"])
                shots_lbl.config(text=_("%d capture(s) : %s") % (len(st["shots"]), names), fg=T["fg"])
                clr.pack(side="right", padx=(4, 0))
            else:
                shots_lbl.config(text=_("Aucune capture"), fg=T["muted"])
                clr.pack_forget()

        def add_shots():
            from tkinter import filedialog
            try:
                w.attributes("-topmost", False)          # sinon la fenetre de choix passe dessous
                files = filedialog.askopenfilenames(parent=w, title=_("Captures d'écran (facultatif)"),
                                                    filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.gif *.webp"),
                                                               ("*", "*.*")])
            finally:
                w.attributes("-topmost", True)
            for f in files or ():
                if f not in st["shots"] and len(st["shots"]) < 6:
                    st["shots"].append(f)
            show_shots()

        def clear_shots():
            st["shots"] = []
            show_shots()
        btn(shots_row, _("+ Ajouter"), add_shots, padx=10).pack(side="right")
        clr = btn(shots_row, "✕", clear_shots, padx=6)
        shots_lbl.pack(side="left", fill="x", expand=True)
        join = tk.BooleanVar(value=True)
        tk.Checkbutton(p1, text=_("Joindre la version et les fichiers erreurs.txt et services.txt (erreurs.txt peut contenir les messages du tchat qui ont provoqué une erreur)."),
                       variable=join, bg=P, fg=T["fg"], selectcolor=T["entry"], activebackground=P,
                       activeforeground=T["fg"], highlightthickness=0, wraplength=440, justify="left",
                       anchor="w", font=("Segoe UI", 9)).pack(fill="x")
        tk.Label(p1, text="⚠ " + _("Tes captures peuvent montrer les pseudos et les messages d'autres joueurs. Vérifie-les avant d'envoyer."),
                 bg=T["alert_bg"], fg="#fff2c4", wraplength=440, justify="left", anchor="w",
                 font=("Segoe UI", 9), padx=8, pady=6).pack(fill="x", pady=(8, 0))
        msg1 = tk.Label(p1, text="", bg=P, fg=T["err"], anchor="w", font=("Segoe UI", 9))
        msg1.pack(fill="x", pady=(6, 0))
        row1 = tk.Frame(p1, bg=P)
        row1.pack(fill="x", pady=(6, 0))
        btn(row1, _("Envoyer"), lambda: prepare(), main=True, padx=20).pack(side="right")
        btn(row1, _("Annuler"), w.destroy).pack(side="right", padx=8)

        # ---- page 2 : choix de la messagerie ----
        tk.Label(p2, text=_("Comment veux-tu l'envoyer ?"), bg=P, fg=T["fg"],
                 font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x")
        ready = tk.Label(p2, text="", bg=P, fg=T["ok"], wraplength=460, justify="left", anchor="w",
                         font=("Segoe UI", 9))
        ready.pack(fill="x", pady=(4, 8))
        msg2 = tk.Label(p2, text="", bg=P, fg=T["ok"], anchor="w", font=("Segoe UI", 9))

        def q(v):
            return urllib.parse.quote(v, safe="")

        def short_body():
            b = st["body"]
            if len(b) > 1500:                   # les liens trop longs sont refuses par certains navigateurs
                b = b[:1500].rstrip() + "\n… " + _("(suite dans rapport.txt)")
            return b

        def go_gmail():
            webbrowser.open("https://mail.google.com/mail/?view=cm&fs=1&to=%s&su=%s&body=%s"
                            % (q(BUG_MAIL), q(st["subject"]), q(short_body())))

        def go_outlook():
            webbrowser.open("https://outlook.live.com/mail/0/deeplink/compose?to=%s&subject=%s&body=%s"
                            % (q(BUG_MAIL), q(st["subject"]), q(short_body())))

        def go_mailto():
            url = "mailto:%s?subject=%s&body=%s" % (BUG_MAIL, q(st["subject"]), q(short_body()))
            try:
                if os.name == "nt":
                    os.startfile(url)
                else:
                    webbrowser.open(url)
                msg2.config(text="", fg=T["ok"])
            except OSError:
                msg2.config(text=_("Aucun logiciel de mail trouvé : utilise Gmail, Outlook ou Autre."), fg=T["err"])

        def copy(text, note):
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            self.root.update()
            msg2.config(text=note, fg=T["ok"])

        def go_other():
            copy("%s\n%s\n\n%s" % (BUG_MAIL, st["subject"], st["body"]),
                 _("Copié ! Colle-le dans ta boîte mail."))

        for title, sub, cmd in (("Gmail", _("Ouvre Gmail dans le navigateur, mail déjà rempli"), go_gmail),
                                ("Outlook / Hotmail", _("Ouvre Outlook en ligne, mail déjà rempli"), go_outlook),
                                (_("Mon logiciel de mail"), _("Thunderbird, Courrier de Windows…"), go_mailto),
                                (_("Autre (Orange, Free, Yahoo…)"),
                                 _("Copie l'adresse et le texte, à coller dans ta boîte mail"), go_other)):
            b = FlatButton(p2, text="%s\n%s" % (title, sub), command=cmd, bg=T["btn"], fg=T["btn_fg"],
                           activebackground=T["btn_act"], activeforeground=T["btn_fg"], justify="left",
                           anchor="w", padx=14, pady=6, font=("Segoe UI", 9))
            b.pack(fill="x", pady=3)
        msg2.pack(fill="x", pady=(4, 0))
        adr = tk.Frame(p2, bg=T["bg"])
        adr.pack(fill="x", pady=(8, 0))
        tk.Label(adr, text=_("Adresse") + " :  " + BUG_MAIL, bg=T["bg"], fg=T["fg"], anchor="w",
                 font=("Segoe UI", 10, "bold"), padx=10, pady=8).pack(side="left", fill="x", expand=True)
        btn(adr, _("Copier"), lambda: copy(BUG_MAIL, _("Adresse copiée !")), main=True,
            padx=12).pack(side="right", padx=8, pady=6)
        row2 = tk.Frame(p2, bg=P)
        row2.pack(fill="x", side="bottom", pady=(6, 0))

        def back():
            p2.pack_forget()
            p1.pack(fill="both", expand=True, padx=14, pady=12)

        def open_dir():
            if st["dir"] and os.name == "nt":
                try:
                    os.startfile(st["dir"])
                except OSError:
                    pass
        btn(row2, _("← Retour"), back).pack(side="left")
        btn(row2, _("Ouvrir le dossier"), open_dir).pack(side="right")

        def prepare():
            text = desc.get("1.0", "end").strip()
            if not text:
                msg1.config(text=_("Décris le problème avant d'envoyer."))
                desc.focus_set()
                return
            msg1.config(text="")
            try:
                folder = os.path.join(DATA_DIR, "rapports-bug", "rapport-" + time.strftime("%Y%m%d-%H%M%S"))
                os.makedirs(folder, exist_ok=True)
                names = []
                for i, f in enumerate(st["shots"], 1):
                    ext = os.path.splitext(f)[1].lower() or ".png"
                    dst = "capture%d%s" % (i, ext)
                    try:
                        shutil.copy2(f, os.path.join(folder, dst))
                        names.append(dst)
                    except OSError:
                        pass
                if join.get():
                    for src, dst in ((ERROR_LOG, "erreurs.txt"), (SERVICES_TXT, "services.txt")):
                        try:
                            if os.path.exists(src):
                                with open(src, "rb") as fi:
                                    fi.seek(max(0, os.path.getsize(src) - 100000))   # la fin suffit
                                    data = fi.read()
                                with open(os.path.join(folder, dst), "wb") as fo:
                                    fo.write(data)
                                names.append(dst)
                        except OSError:
                            pass
                info = []
                if join.get():
                    import platform
                    info = ["WoW Traducteur %s" % VERSION,
                            "ChatFR %s" % (getattr(self, "_chatfr_ver", None) or "?"),
                            "Windows : %s" % platform.platform(),
                            "Langue : %s" % UI]
                parts = info + ([_("Fichiers joints") + " : " + ", ".join(names)] if names else [])
                body = text + ("\n\n---\n" + "\n".join(parts) if parts else "")
                with open(os.path.join(folder, "rapport.txt"), "w", encoding="utf-8") as fo:
                    fo.write(body + "\n")
            except OSError as e:
                msg1.config(text=_("Impossible de préparer le rapport : %s") % err_text(e))
                return
            st["dir"], st["subject"], st["body"] = folder, _("Bug WoW Traducteur %s") % VERSION, body
            if names:
                ready.config(text=_("Ton rapport est prêt. Le dossier avec les fichiers vient de s'ouvrir : glisse-les dans le mail."))
                open_dir()
            else:
                ready.config(text=_("Ton rapport est prêt."))
            msg2.config(text="")
            p1.pack_forget()
            p2.pack(fill="both", expand=True, padx=14, pady=12)
        desc.focus_set()

    # ---- reglages --------------------------------------------------------
    def show_risk_notice(self):
        """Avertissement affiche une seule fois au premier lancement (rien dans le jeu)."""
        T = self.T
        P = T["panel"]
        w = tk.Toplevel(self.root)
        w.title(_("A savoir avant d'utiliser WoW Traducteur"))
        w.configure(bg=P)
        w.attributes("-topmost", True)
        w.resizable(False, False)
        self._color_titlebar(w)
        if UI == "en":
            head = "\u26a0 Before you use it: how it works"
            body = ("1. The ChatFR addon runs inside the game, like any addon. It receives the chat messages "
                    "the same way other addons do, and shows them as a small strip of coloured squares "
                    "in a corner of the screen.\n\n"
                    "2. WoW Traducteur is a separate Windows program. It takes a picture of that strip on the "
                    "screen, the same way a capture program like OBS or Discord screen sharing does, reads the text back, sends it to an online translation service (Google Translate...) "
                    "and shows the translation in its own window.\n\n"
                    "3. To reply, you type in WoW Traducteur. It translates your sentence and copies it. "
                    "Then you press Enter, Ctrl+V, Enter in the game yourself.\n\n"
                    "WoW Traducteur does not touch the game's memory, does not attach to the game, does not change "
                    "any game file and never sends keys: it only looks at part of the screen. Chat messages are "
                    "sent to the translation service.\n\n"
                    "The ChatFR addon follows Blizzard's rules for addons: free, no ads or donation requests "
                    "in the game, and it only uses the game's official functions. For the translator, I chose "
                    "to keep it as simple as possible: reading the screen, never acting in the game.\n\n"
                    "Blizzard's rules forbid unauthorized third-party software, and Blizzard neither approves "
                    "nor forbids this kind of tool (answer from their support). A risk of sanction therefore "
                    "cannot be ruled out. Use at your own risk.\n\n"
                    "The \"See my request to Blizzard\" button opens a copy of the request I, the developer, sent "
                    "to Blizzard support (ticket EU107154134) and their full answer, word for word.")
            btn = "I understand"
            btn2 = "See my request to Blizzard"
        else:
            head = "\u26a0 \u00c0 savoir avant d'utiliser : comment \u00e7a marche"
            body = ("1. L'addon ChatFR fonctionne dans le jeu, comme n'importe quel addon. Il re\u00e7oit les "
                    "messages du tchat de la m\u00eame fa\u00e7on que les autres addons, puis il les affiche sous "
                    "forme d'une petite bande de cases color\u00e9es dans un coin de l'\u00e9cran.\n\n"
                    "2. WoW Traducteur est un programme Windows \u00e0 part. Il prend une image de cette bande "
                    "\u00e0 l'\u00e9cran, de la m\u00eame mani\u00e8re qu'un logiciel de capture comme OBS ou le partage "
                    "d'\u00e9cran de Discord, retrouve le texte, l'envoie \u00e0 un service de traduction en ligne "
                    "(Google Traduction\u2026) et affiche la traduction dans sa propre fen\u00eatre.\n\n"
                    "3. Pour r\u00e9pondre, tu \u00e9cris en fran\u00e7ais dans le traducteur. Il traduit ta phrase "
                    "et la copie. Ensuite, c'est toi qui fais Entr\u00e9e, Ctrl+V, Entr\u00e9e dans le jeu.\n\n"
                    "Le traducteur ne touche pas \u00e0 la m\u00e9moire du jeu, ne s'attache pas au jeu, ne modifie "
                    "aucun fichier du jeu et n'envoie aucune touche : il ne fait que regarder une partie de "
                    "l'\u00e9cran. Les messages du tchat sont envoy\u00e9s au service de traduction.\n\n"
                    "L'addon ChatFR respecte les r\u00e8gles de Blizzard pour les addons : gratuit, sans publicit\u00e9 "
                    "ni demande de dons dans le jeu, et il n'utilise que les fonctions officielles du jeu. Pour le "
                    "traducteur, j'ai fait le choix de rester au plus simple : lire l'\u00e9cran, sans jamais agir "
                    "dans le jeu.\n\n"
                    "Les r\u00e8gles de Blizzard interdisent les logiciels tiers non autoris\u00e9s, et Blizzard ne "
                    "valide ni n'interdit ce type d'outil (r\u00e9ponse de leur support). Un risque de sanction "
                    "ne peut donc pas \u00eatre exclu. Utilisation sous ta responsabilit\u00e9.\n\n"
                    "Le bouton \u00ab Voir ma demande \u00e0 Blizzard \u00bb ouvre la copie de la demande que j'ai "
                    "envoy\u00e9e, moi le cr\u00e9ateur de l'outil, au support de Blizzard (ticket EU107154134), "
                    "avec leur r\u00e9ponse compl\u00e8te, mot pour mot.")
            btn = "J'ai compris"
            btn2 = "Voir ma demande \u00e0 Blizzard"
        tk.Label(w, text=head, bg=P, fg=T["fg"], font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=18, pady=(14, 6))
        tk.Label(w, text=body, bg=P, fg=T["fg"], font=("Segoe UI", 10), justify="left",
                 wraplength=500).pack(anchor="w", padx=18)

        def ok():
            self.cfg["risk_ack"] = RISK_NOTICE_VER
            save_config(self.cfg)
            w.destroy()
        row_ = tk.Frame(w, bg=P)
        row_.pack(pady=14)

        def see_ticket():
            try:
                import webbrowser
                webbrowser.open("https://github.com/puenteur/Wow-traducteur/blob/main/ticket-blizzard.md")
            except Exception:  # noqa
                pass
        b2 = tk.Button(row_, text=btn2, command=see_ticket, bg=T["entry"], fg=T["fg"],
                       activebackground=T["btn_act"], activeforeground=T["fg"],
                       relief="flat", bd=0, highlightthickness=0, padx=14, pady=6, cursor="hand2",
                       font=("Segoe UI", 10))
        b2.pack(side="left", padx=6)
        self._round(b2, 5, T["entry"], P)
        b = tk.Button(row_, text=btn, command=ok, bg=T["accent"], fg=T["accent_fg"],
                      activebackground=T["accent_act"], activeforeground=T["accent_fg"],
                      relief="flat", bd=0, highlightthickness=0, padx=18, pady=6, cursor="hand2",
                      font=("Segoe UI", 10, "bold"))
        b.pack(side="left", padx=6)
        self._round(b, 5, T["accent"], P)
        w.protocol("WM_DELETE_WINDOW", lambda: None)       # on ferme seulement avec "J'ai compris"
        try:
            w.update_idletasks()
            sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
            ww, wh = w.winfo_reqwidth(), w.winfo_reqheight()
            w.geometry("+%d+%d" % (max(0, (sw - ww) // 2), max(0, (sh - wh) // 2)))
        except tk.TclError:
            pass

    def _slider(self, parent, var, lo, hi, length, command=None):
        """Curseur moderne : barre fine arrondie (partie remplie a la couleur d'accent) + pastille ronde."""
        T = self.T
        P = parent.cget("bg")
        H, K = 20, 14                                # hauteur, diametre de la pastille
        cv = tk.Canvas(parent, width=length, height=H, bg=P, highlightthickness=0, cursor="hand2")

        def draw(*a):
            cv.delete("all")
            try:
                f = (float(var.get()) - lo) / float(hi - lo)
            except (tk.TclError, ValueError, ZeroDivisionError):
                f = 0.0
            f = max(0.0, min(1.0, f))
            x0, x1, y = K / 2, length - K / 2, H / 2
            x = x0 + f * (x1 - x0)
            cv.create_line(x0, y, x1, y, fill=T["btn_act"], width=4, capstyle="round")
            cv.create_line(x0, y, x, y, fill=T["accent"], width=4, capstyle="round")
            cv.create_oval(x - K / 2, y - K / 2, x + K / 2, y + K / 2, fill="#ffffff", outline=T["accent"], width=2)

        def move(e):
            f = max(0.0, min(1.0, (e.x - K / 2) / float(length - K)))
            var.set(lo + f * (hi - lo))
            if command:
                command()
        cv.bind("<Button-1>", move)
        cv.bind("<B1-Motion>", move)
        var.trace_add("write", draw)
        draw()
        return cv

    def _modern_menu(self, om):
        """Menu deroulant plat : sans le petit bouton gris de Windows, avec une fleche a droite."""
        T = self.T
        img = getattr(self, "_arrow_img", None)
        if img is None or getattr(self, "_arrow_fg", None) != T["fg"]:
            img = tk.PhotoImage(width=9, height=5)
            for yy in range(5):
                img.put(T["fg"], to=(yy, yy, 9 - yy, yy + 1))
            self._arrow_img, self._arrow_fg = img, T["fg"]
        om.configure(indicatoron=0, image=img, compound="right", padx=10, pady=3, cursor="hand2",
                     font=("Segoe UI", 10))

    def _switch_row(self, parent, text, var):
        """Interrupteur moderne (pastille qui glisse) + son texte ; clic sur l'un ou l'autre = bascule."""
        T = self.T
        P = parent.cget("bg")
        fr = tk.Frame(parent, bg=P, cursor="hand2")
        W, H = 34, 18
        cv = tk.Canvas(fr, width=W, height=H, bg=P, highlightthickness=0, cursor="hand2")
        cv.pack(side="left", padx=(0, 10), pady=3)
        lb = tk.Label(fr, text=text, bg=P, fg=T["fg"], cursor="hand2", anchor="w", font=("Segoe UI", 10))
        lb.pack(side="left")

        def draw(*a):
            cv.delete("all")
            on = bool(var.get())
            col = T["accent"] if on else T["btn_act"]
            cv.create_oval(0, 0, H, H, fill=col, outline=col)
            cv.create_oval(W - H, 0, W, H, fill=col, outline=col)
            cv.create_rectangle(H / 2, 0, W - H / 2, H, fill=col, outline=col)
            x = W - H + 2 if on else 2
            cv.create_oval(x, 2, x + H - 4, H - 2, fill="#ffffff", outline="#ffffff")

        def toggle(e=None):
            var.set(not var.get())
        for wdg in (fr, cv, lb):
            wdg.bind("<Button-1>", toggle)
        var.trace_add("write", draw)
        draw()
        return fr

    def _build_colors_tab(self, page, win):
        """Onglet Couleurs : palette pour daltoniens + couleur de chaque canal (roue des couleurs)."""
        T = self.T
        P = T["panel"]
        tk.Label(page, text=_("Les couleurs changent tout de suite dans le tchat."), bg=P, fg=T["muted"]).grid(
            row=0, column=0, columnspan=3, sticky="w", padx=6, pady=(4, 6))
        modes = [("normal", _("Normales")), ("rg", _("Rouge-vert (deut\u00e9ranopie, protanopie)")),
                 ("by", _("Bleu-jaune (tritanopie)"))]
        mnames = {lab: k for k, lab in modes}
        mv = tk.StringVar(value=dict(modes).get(str(self.cfg.get("color_mode", "normal")), modes[0][1]))
        tk.Label(page, text=_("Couleurs pour daltoniens"), bg=P, fg=T["fg"]).grid(row=1, column=0, sticky="w",
                                                                              padx=6, pady=3)
        om = tk.OptionMenu(page, mv, *[lab for _k, lab in modes])
        om.configure(bg=T["entry"], fg=T["fg"], activebackground=T["btn_act"], activeforeground=T["fg"],
                     relief="flat", highlightthickness=0, bd=0)
        om["menu"].configure(bg=T["entry"], fg=T["fg"], activebackground=T["btn_act"], activeforeground=T["fg"])
        self._modern_menu(om)
        om.grid(row=1, column=1, columnspan=2, sticky="w", padx=6)
        self._round(om, 4, T["entry"], P)
        tk.Label(page, text=_("Clique sur un rond pour choisir la couleur d'un canal :"), bg=P, fg=T["fg"]).grid(
            row=3, column=0, columnspan=4, sticky="w", padx=6, pady=(10, 2))
        rows = {}

        def refresh():
            col = effective_colors(self.T, self.cfg)
            custom = self.cfg.get("custom_colors") or {}
            for key, (cv, lab, rb) in rows.items():
                c = col.get(key, T["fg"])
                cv.itemconfig("dot", fill=c)
                lab.config(fg=c)
                if key in custom:
                    rb.config(text="\u21ba", state="normal", cursor="hand2", bg=T["entry"])
                else:                            # place gardee (sinon le nom bouge) mais bouton invisible
                    rb.config(text="  ", state="disabled", cursor="", bg=P)

        def changed():
            save_config(self.cfg)
            self.apply_colors()
            refresh()

        def on_mode(*a):
            self.cfg["color_mode"] = mnames.get(mv.get(), "normal")
            changed()
        mv.trace_add("write", on_mode)

        def pick(key, name):
            cur = (self.cfg.get("custom_colors") or {}).get(key)
            if isinstance(cur, (list, tuple)) and len(cur) == 2:
                c0, a0 = cur[0], int(cur[1])
            else:
                c0, a0 = effective_colors(self.T, self.cfg).get(key, "#ffffff"), 100

            def done(c, a):
                cc = dict(self.cfg.get("custom_colors") or {})
                cc[key] = [c, int(a)]
                self.cfg["custom_colors"] = cc
                changed()
            self._color_picker(win, name, c0, a0, done)

        def reset(key):
            cc = dict(self.cfg.get("custom_colors") or {})
            cc.pop(key, None)
            self.cfg["custom_colors"] = cc
            changed()
        bg_chat = T["bg"]
        for i, (key, fr_name, en_name) in enumerate(COLOR_KEYS):
            name = en_name if UI == "en" else fr_name
            half = (len(COLOR_KEYS) + 1) // 2        # 2 colonnes : la fenetre reste petite
            r = 4 + i % half
            line = tk.Frame(page, bg=P)          # rond + nom du canal + bouton "par defaut", colles
            line.grid(row=r, column=(i // half) * 2, columnspan=2, sticky="w", padx=(10, 0), pady=1)
            cv = tk.Canvas(line, width=22, height=22, bg=P, highlightthickness=0, cursor="hand2")
            cv.create_oval(2, 2, 20, 20, fill=T["fg"], outline=T["muted"], width=1, tags="dot")
            cv.pack(side="left", padx=(0, 6))
            cv.bind("<Button-1>", lambda e, k=key, n=name: pick(k, n))
            lab = tk.Label(line, text=name, bg=bg_chat, fg=T["fg"], font=("Segoe UI", 10, "bold"), padx=6,
                           cursor="hand2", anchor="w", width=24)
            lab.pack(side="left")
            lab.bind("<Button-1>", lambda e, k=key, n=name: pick(k, n))
            rb = tk.Button(line, text="\u21ba", command=lambda k=key: reset(k), bg=T["entry"],
                           fg=T["fg"], activebackground=T["btn_act"], activeforeground=T["fg"], relief="flat",
                           bd=0, highlightthickness=0, padx=6, cursor="hand2", font=("Segoe UI", 9))
            rb.pack(side="left", padx=(4, 8))      # "remettre par defaut", visible seulement si change
            rows[key] = (cv, lab, rb)

        def reset_all():
            self.cfg["custom_colors"] = {}
            self.cfg["color_mode"] = "normal"
            mv.set(modes[0][1])
            changed()
        ra = tk.Button(page, text=_("Tout remettre par d\u00e9faut"), command=reset_all, bg=T["entry"], fg=T["fg"],
                       activebackground=T["btn_act"], activeforeground=T["fg"], relief="flat", bd=0,
                       highlightthickness=0, padx=10, pady=4, cursor="hand2")
        ra.grid(row=4 + (len(COLOR_KEYS) + 1) // 2, column=0, columnspan=4, sticky="w", padx=6, pady=(8, 8))
        self._round(ra, 5, T["entry"], P)
        refresh()

    def _color_picker(self, parent, title, color, alpha, on_ok):
        """Roue des couleurs : teinte et intensite dans le rond, barres de luminosite et d'opacite."""
        T = self.T
        P = T["panel"]
        d = tk.Toplevel(parent)
        d.title(title)
        d.configure(bg=P)
        d.attributes("-topmost", True)
        d.transient(parent)
        self._color_titlebar(d)
        R = 100                                         # rayon de la roue
        try:
            r0, g0, b0 = (int(color[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
        except (ValueError, TypeError):
            r0 = g0 = b0 = 1.0
        h0, s0, v0 = colorsys.rgb_to_hsv(r0, g0, b0)
        st = {"h": h0, "s": s0}
        vv = tk.DoubleVar(value=round(v0 * 100))
        av = tk.DoubleVar(value=max(10, min(100, int(alpha))))
        hexv = tk.StringVar()
        # image de la roue (luminosite maximale ; la barre "Luminosite" assombrit l'apercu)
        img = tk.PhotoImage(width=2 * R + 1, height=2 * R + 1)
        rows_px = []
        for y in range(-R, R + 1):
            line = []
            for x in range(-R, R + 1):
                dist = math.hypot(x, y)
                if dist > R:
                    line.append(P)
                else:
                    hh = (math.atan2(-y, x) / (2 * math.pi)) % 1.0
                    rr, gg, bb = colorsys.hsv_to_rgb(hh, dist / R, 1.0)
                    line.append("#%02x%02x%02x" % (int(rr * 255), int(gg * 255), int(bb * 255)))
            rows_px.append("{" + " ".join(line) + "}")
        img.put(" ".join(rows_px))
        d._wheel_img = img                               # garder l'image en vie
        cv = tk.Canvas(d, width=2 * R + 1, height=2 * R + 1, bg=P, highlightthickness=0, cursor="crosshair")
        cv.create_image(0, 0, image=img, anchor="nw")
        cv.create_oval(0, 0, 10, 10, outline="black", width=2, tags="mark")
        cv.create_oval(0, 0, 10, 10, outline="white", width=1, tags="mark2")
        cv.grid(row=0, column=0, rowspan=4, padx=10, pady=10)
        prev = tk.Label(d, text=_("Exemple : (Groupe) Malya : salut !"), bg=T["bg"], fg=T["fg"],
                        font=("Segoe UI", 11, "bold"), padx=10, pady=8, width=28)
        prev.grid(row=0, column=1, columnspan=2, sticky="we", padx=(0, 10), pady=(10, 4))

        def current():
            rr, gg, bb = colorsys.hsv_to_rgb(st["h"], st["s"], float(vv.get()) / 100.0)
            return "#%02x%02x%02x" % (round(rr * 255), round(gg * 255), round(bb * 255))

        def update(*a, from_hex=False):
            c = current()
            prev.config(fg=_mix(c, T["bg"], float(av.get()) / 100.0))
            if not from_hex:
                hexv.set(c)
            x = R + st["s"] * R * math.cos(st["h"] * 2 * math.pi)
            y = R - st["s"] * R * math.sin(st["h"] * 2 * math.pi)
            cv.coords("mark", x - 6, y - 6, x + 6, y + 6)
            cv.coords("mark2", x - 5, y - 5, x + 5, y + 5)

        def on_wheel(e):
            x, y = e.x - R, R - e.y
            dist = min(R, math.hypot(x, y))
            st["h"] = (math.atan2(y, x) / (2 * math.pi)) % 1.0
            st["s"] = dist / R
            if float(vv.get()) < 15:                     # couleur tres sombre : on l'eclaircit pour la voir
                vv.set(100)
            update()
        cv.bind("<Button-1>", on_wheel)
        cv.bind("<B1-Motion>", on_wheel)

        def bar(row, text, var, lo, hi):
            tk.Label(d, text=text, bg=P, fg=T["fg"]).grid(row=row, column=1, sticky="w")
            fr = tk.Frame(d, bg=P)
            val = tk.Label(fr, bg=P, fg=T["fg"], width=5, anchor="w")

            def show(*a):
                val.config(text="%d %%" % round(float(var.get())))
                update()
            self._slider(fr, var, lo, hi, 160, show).pack(side="left")
            val.pack(side="left", padx=(6, 0))
            fr.grid(row=row, column=2, sticky="w", padx=(0, 10))
            show()
        bar(1, _("Luminosit\u00e9"), vv, 0, 100)
        bar(2, _("Opacit\u00e9"), av, 10, 100)
        tk.Label(d, text=_("Code couleur"), bg=P, fg=T["fg"]).grid(row=3, column=1, sticky="w")
        he = tk.Entry(d, textvariable=hexv, width=10, bg=T["entry"], fg=T["fg"], insertbackground=T["fg"],
                      relief="flat", highlightthickness=0)
        he.grid(row=3, column=2, sticky="w", ipady=2)

        def on_hex(*a):
            c = hexv.get().strip()
            if re.fullmatch(r"#?[0-9a-fA-F]{6}", c):
                c = "#" + c.lstrip("#")
                h, s_, v = colorsys.rgb_to_hsv(*(int(c[i:i + 2], 16) / 255.0 for i in (1, 3, 5)))
                st["h"], st["s"] = h, s_
                vv.set(round(v * 100))
                update(from_hex=True)
        he.bind("<Return>", on_hex)
        he.bind("<FocusOut>", on_hex)
        bf = tk.Frame(d, bg=P)
        bf.grid(row=4, column=0, columnspan=3, pady=(0, 10))

        def ok():
            on_hex()
            on_ok(current(), round(float(av.get())))
            d.destroy()
        for txt, cmd, acc in ((_("OK"), ok, True), (_("Annuler"), d.destroy, False)):
            b = tk.Button(bf, text=txt, command=cmd, bg=T["accent"] if acc else T["entry"],
                          fg=T["accent_fg"] if acc else T["fg"], activebackground=T["accent_act"] if acc else T["btn_act"],
                          activeforeground=T["accent_fg"] if acc else T["fg"], relief="flat", bd=0,
                          highlightthickness=0, padx=16, pady=4, cursor="hand2", font=("Segoe UI", 9, "bold"))
            b.pack(side="left", padx=6)
            self._round(b, 5, T["accent"] if acc else T["entry"], P)
        update()
        try:
            d.update_idletasks()
            px, py = parent.winfo_rootx(), parent.winfo_rooty()
            d.geometry("+%d+%d" % (px + 40, py + 40))
        except tk.TclError:
            pass
        d.grab_set()

    def open_settings(self):
        old = getattr(self, "_settings_win", None)
        if old is not None and old.winfo_exists():     # deja ouverte : on la ramene devant
            old.deiconify()
            old.lift()
            old.focus_force()
            return
        win = tk.Toplevel(self.root)
        self._settings_win = win
        win.title(_("Reglages"))
        T = self.T
        P = T["panel"]
        win.configure(bg=P)
        win.attributes("-topmost", True)
        self._color_titlebar(win)
        # 2.0.6 : reglages ranges par onglets (Traduction, Fenetre, Alertes, Couleurs, Avance)
        # menu a gauche (fond un peu plus sombre) + titre de la rubrique au-dessus du contenu
        SB = T["bar"]
        tabbar = tk.Frame(win, bg=SB, padx=8, pady=12)
        tabbar.grid(row=0, column=0, rowspan=3, sticky="nsw")
        head = tk.Label(win, text="", bg=P, fg=T["fg"], font=("Segoe UI", 15, "bold"), anchor="w")
        head.grid(row=0, column=1, sticky="we", padx=18, pady=(14, 8))
        pages = {nm: tk.Frame(win, bg=P, padx=12) for nm in ("trad", "fen", "alert", "col", "adv")}
        for page in pages.values():              # toutes dans la meme case : la fenetre ne change pas de taille
            page.grid(row=1, column=1, sticky="nsew")
        win.grid_columnconfigure(1, weight=1)
        prow = {nm: 0 for nm in pages}

        def nxt(nm):
            """Ligne suivante dans l'onglet nm."""
            prow[nm] += 1
            return prow[nm] - 1
        cpage = pages["col"]
        tab_btns = {}

        cur_tab = {"n": None}
        tab_titles = {}

        def paint(nm, hover=False):
            """Rubrique du menu : choisie = fond clair + barre d'accent a gauche + texte gras."""
            bar, ico, lab = tab_btns[nm]
            on = nm == cur_tab["n"]
            bgc = T["btn_act"] if on else (T["btn"] if hover else SB)
            for wdg in (bar.master, ico, lab):
                wdg.config(bg=bgc)
            bar.config(bg=T["accent"] if on else bgc)
            ico.config(fg=T["accent"] if on else T["muted"])
            lab.config(fg=T["fg"] if (on or hover) else T["muted"],
                       font=("Segoe UI", 10, "bold" if on else "normal"))

        def show_tab(name):
            cur_tab["n"] = name
            pages[name].tkraise()
            head.config(text=tab_titles[name])
            for nm in pages:
                paint(nm)
        for nm, icon, lab in (("trad", "\u21c4", _("Traduction")), ("fen", "\u25a3", _("Fen\u00eatre")),
                              ("alert", "\u266a", _("Alertes")), ("col", "\u25d0", _("Couleurs (daltonisme)")),
                              ("adv", "\u2699", _("Avanc\u00e9"))):
            tab_titles[nm] = lab
            item = tk.Frame(tabbar, bg=SB, cursor="hand2")
            item.pack(side="top", fill="x", pady=2)
            bar = tk.Frame(item, bg=SB, width=3)
            bar.pack(side="left", fill="y")
            ico = tk.Label(item, text=icon, bg=SB, fg=T["muted"], font=("Segoe UI Symbol", 11), width=2)
            ico.pack(side="left", padx=(8, 4), pady=7)
            lb = tk.Label(item, text=lab, bg=SB, fg=T["muted"], font=("Segoe UI", 10), anchor="w", width=20)
            lb.pack(side="left", padx=(0, 10))
            tab_btns[nm] = (bar, ico, lb)
            for wdg in (item, ico, lb):
                wdg.bind("<Button-1>", lambda e, n=nm: show_tab(n))
                wdg.bind("<Enter>", lambda e, n=nm: paint(n, True))
                wdg.bind("<Leave>", lambda e, n=nm: paint(n))
        self._build_colors_tab(cpage, win)
        vars_ = {}
        bv = {}

        def field(nm, lab, key, wd):
            r = nxt(nm)
            tk.Label(pages[nm], text=lab, bg=P, fg=T["fg"]).grid(row=r, column=0, sticky="w", padx=6, pady=3)
            v = tk.StringVar(value=str(self.cfg[key]))
            vars_[key] = v
            ent = tk.Entry(pages[nm], textvariable=v, width=wd, bg=T["entry"], fg=T["fg"],
                           insertbackground=T["fg"], relief="flat", highlightthickness=0)
            ent.grid(row=r, column=1, sticky="w", padx=6, pady=2, ipady=2)
            self._round(ent, 4, T["entry"], P)

        def check(nm, lab, key):
            dflt = (UI == "fr") if key == "correcteur" else DEFAULTS.get(key, True)   # correcteur : coche d'office en francais seulement
            v = tk.BooleanVar(value=bool(self.cfg.get(key, dflt)))
            bv[key] = v
            self._switch_row(pages[nm], lab, v).grid(row=nxt(nm), column=0, columnspan=2, sticky="we",
                                                     padx=6, pady=2)

        def label(nm, text):
            r = nxt(nm)
            tk.Label(pages[nm], text=text, bg=P, fg=T["fg"]).grid(row=r, column=0, sticky="w", padx=6, pady=3)
            return r
        # --- Traduction ---
        field("trad", _("Traduire vers (fr, en...)"), "target", 6)
        # --- Alertes ---
        field("alert", _("Ton pseudo (alerte)"), "my_name", 20)
        field("alert", _("Mots surveilles (virgules)"), "keywords", 40)
        field("alert", _("Canaux masques (virgules)"), "hidden", 40)
        check("alert", _("Son pour les alertes"), "sound")
        # --- Avance ---
        field("adv", _("Source (pont ou log)"), "source", 8)
        field("adv", _("Fichier de log (si source=log)"), "log_path", 52)
        check("adv", _("Mises a jour automatiques (au lancement)"), "auto_update")
        # curseurs aux couleurs du theme (avant : gris de Windows)
        st = ttk.Style()
        st.configure("Theme.Horizontal.TScale", background=T["accent"], troughcolor=T["btn_act"],
                     bordercolor=P, lightcolor=T["accent"], darkcolor=T["accent"], gripcount=0)
        st.map("Theme.Horizontal.TScale", background=[("active", T["accent_act"])])

        def slider(var, lo, hi, fmt, step, parent):
            """Curseur aux couleurs du theme + sa valeur a droite (arrondie au pas)."""
            fr = tk.Frame(parent, bg=P)
            val = tk.Label(fr, bg=P, fg=T["fg"], width=5, anchor="w")

            def show(*a):
                x = round(float(var.get()) / step) * step
                val.config(text=fmt % x)
            sc = self._slider(fr, var, lo, hi, 200, show)
            sc.pack(side="left", pady=4)
            val.pack(side="left", padx=(8, 0))
            show()
            return fr
        # --- Fenetre ---
        fw = pages["fen"]
        tv = tk.StringVar(value=str(self.cfg.get("theme", "Sombre")) if self.cfg.get("theme") in THEMES else "Sombre")
        row = label("fen", _("Theme"))
        theme_names = {_(k): k for k in THEMES}
        tshow = tk.StringVar(value=_(tv.get()))
        tshow.trace_add("write", lambda *a: tv.set(theme_names.get(tshow.get(), tv.get())))

        def theme_now(*a):
            """Theme applique des qu'on le choisit (avant : seulement apres "Enregistrer")."""
            name = tv.get()
            if name in THEMES and name != self.cfg.get("theme"):
                self.cfg["theme"] = name
                save_config(self.cfg)
                self.apply_theme(name)
                self._update_cover()
                try:
                    win.lift()                    # la fenetre Reglages reste devant
                except tk.TclError:
                    pass
        tv.trace_add("write", theme_now)
        om = tk.OptionMenu(fw, tshow, *theme_names.keys())
        om.configure(bg=T["entry"], fg=T["fg"], activebackground=T["btn_act"], activeforeground=T["fg"],
                     relief="flat", highlightthickness=0, bd=0)
        om["menu"].configure(bg=T["entry"], fg=T["fg"], activebackground=T["btn_act"], activeforeground=T["fg"])
        self._modern_menu(om)
        om.grid(row=row, column=1, sticky="w", padx=6)
        self._round(om, 4, T["entry"], P)
        av = tk.DoubleVar(value=float(self.cfg["alpha"]))
        row = label("fen", _("Opacite"))
        slider(av, 0.3, 1.0, "%.2f", 0.05, fw).grid(row=row, column=1, sticky="w", padx=6)
        def menu(nm, text, choices, cur):
            """Liste de choix (valeur enregistree, nom affiche) -> StringVar du nom affiche."""
            v = tk.StringVar(value=dict(choices).get(cur, choices[0][1]))
            rw = label(nm, text)
            mm = tk.OptionMenu(fw, v, *[n for _k, n in choices])
            mm.configure(bg=T["entry"], fg=T["fg"], activebackground=T["btn_act"], activeforeground=T["fg"],
                         relief="flat", highlightthickness=0, bd=0)
            mm["menu"].configure(bg=T["entry"], fg=T["fg"], activebackground=T["btn_act"], activeforeground=T["fg"])
            self._modern_menu(mm)
            mm.grid(row=rw, column=1, sticky="w", padx=6)
            self._round(mm, 4, T["entry"], P)
            return v
        FONT_CH = [(f, f) for f in CHAT_FONTS]
        STYLE_CH = [("normal", _("Texte normal")), ("gras", _("Gras")), ("italique", _("Italique")),
                    ("gras_italique", _("Gras italique"))]
        EFF_CH = [("ombre", _("Ombre seule")), ("contour", _("Contour noir")), ("aucun", _("Sans effet"))]
        cur_style = str(self.cfg.get("text_style") or "normal")
        fontv = menu("fen", _("Police du tchat"), FONT_CH, str(self.cfg.get("font_family") or "Segoe UI"))
        stylev = menu("fen", _("Style du texte"), STYLE_CH, cur_style)
        effv = menu("fen", _("Effet sur fond transparent"), EFF_CH, str(self.cfg.get("text_effect", "ombre")))
        fv = tk.DoubleVar(value=int(self.cfg["font_size"]))
        row = label("fen", _("Taille du texte"))
        slider(fv, 8, 20, "%d", 1, fw).grid(row=row, column=1, sticky="w", padx=6)
        # langue de l'interface
        uv = tk.StringVar(value="English" if UI == "en" else "Fran\u00e7ais")
        row = label("fen", _("Langue de l'interface"))
        um = tk.OptionMenu(fw, uv, "Fran\u00e7ais", "English")
        um.configure(bg=T["entry"], fg=T["fg"], activebackground=T["btn_act"], activeforeground=T["fg"],
                     relief="flat", highlightthickness=0, bd=0)
        um["menu"].configure(bg=T["entry"], fg=T["fg"], activebackground=T["btn_act"], activeforeground=T["fg"])
        self._modern_menu(um)
        um.grid(row=row, column=1, sticky="w", padx=6)
        self._round(um, 4, T["entry"], P)
        check("fen", _("Toujours au premier plan"), "topmost")
        check("fen", _("Se cacher quand WoW n'est pas la fenetre active"), "follow_wow")
        check("fen", _("Se cacher quand un menu du jeu s'ouvre (menu du tchat, clic droit)"), "hide_on_menu")
        check("fen", _("Se fermer quand WoW se ferme"), "autoclose")
        check("fen", _("Lancer WoW Forever en m\u00eame temps (par Battle.net)"), "launch_wow")
        check("fen", _("Info-bulles au survol des boutons"), "hints")
        check("fen", _("Cacher la bande de cases color\u00e9es (cadre \u00ab ChatFR \u00bb par-dessus)"), "cover_band")
        check("fen", _("Image de fond dans le tchat"), "chat_bg")
        check("fen", _("Fond du tchat transparent (on voit le jeu derri\u00e8re)"), "chat_transparent")
        # "Mon image de fond" : une image de ton PC (rien n'est fourni avec le programme)
        cimg = {"new": None, "remove": False}
        row = label("fen", _("Mon image de fond"))
        imf = tk.Frame(fw, bg=P)
        imf.grid(row=row, column=1, sticky="w", padx=6)
        cur_name = self.cfg.get("chat_bg_name") if self.cfg.get("chat_bg_file") else ""
        im_lbl = tk.Label(imf, text=cur_name or _("aucune (fond dessin\u00e9)"), bg=P, fg=T["muted"])

        def pick_img():
            from tkinter import filedialog
            f = filedialog.askopenfilename(parent=win, title=_("Mon image de fond"),
                                           filetypes=[(_("Images"), "*.png *.jpg *.jpeg *.bmp *.gif *.webp"),
                                                      (_("Tous les fichiers"), "*.*")])
            if f:
                cimg["new"], cimg["remove"] = f, False
                im_lbl.config(text=os.path.basename(f))

        def drop_img():
            cimg["new"], cimg["remove"] = None, True
            im_lbl.config(text=_("aucune (fond dessin\u00e9)"))
        for txt, cmd in ((_("Choisir\u2026"), pick_img), (_("Retirer"), drop_img)):
            b_ = tk.Button(imf, text=txt, command=cmd, bg=T["entry"], fg=T["fg"], activebackground=T["entry"],
                           activeforeground=T["fg"], relief="flat", bd=0, highlightthickness=0, padx=8, pady=2,
                           cursor="hand2")
            b_.pack(side="left", padx=(0, 6))
            self._round(b_, 4, T["entry"], P)
        im_lbl.pack(side="left", padx=(4, 0))
        clogo = {"new": None, "remove": False}
        row = label("fen", _("Mon logo (barre du haut)"))
        lgf = tk.Frame(fw, bg=P)
        lgf.grid(row=row, column=1, sticky="w", padx=6)
        lg_lbl = tk.Label(lgf, text=(self.cfg.get("chat_logo_name") if self.cfg.get("chat_logo_file") else "")
                          or _("aucun (embl\u00e8me du th\u00e8me)"), bg=P, fg=T["muted"])

        def pick_logo():
            from tkinter import filedialog
            f = filedialog.askopenfilename(parent=win, title=_("Mon logo (barre du haut)"),
                                           filetypes=[(_("Images"), "*.png *.jpg *.jpeg *.bmp *.gif *.ico *.webp"),
                                                      (_("Tous les fichiers"), "*.*")])
            if f:
                clogo["new"], clogo["remove"] = f, False
                lg_lbl.config(text=os.path.basename(f))

        def drop_logo():
            clogo["new"], clogo["remove"] = None, True
            lg_lbl.config(text=_("aucun (embl\u00e8me du th\u00e8me)"))
        for txt, cmd in ((_("Choisir\u2026"), pick_logo), (_("Retirer"), drop_logo)):
            b_ = tk.Button(lgf, text=txt, command=cmd, bg=T["entry"], fg=T["fg"], activebackground=T["entry"],
                           activeforeground=T["fg"], relief="flat", bd=0, highlightthickness=0, padx=8, pady=2,
                           cursor="hand2")
            b_.pack(side="left", padx=(0, 6))
            self._round(b_, 4, T["entry"], P)
        lg_lbl.pack(side="left", padx=(4, 0))
        vv = tk.DoubleVar(value=int(self.cfg.get("chat_bg_veil", 60)))
        row = label("fen", _("Voile sur l'image (lisibilit\u00e9)"))
        slider(vv, 30, 85, "%d %%", 5, fw).grid(row=row, column=1, sticky="w", padx=6)
        bmodes = [("remplir", _("Remplir la fen\u00eatre (bords coup\u00e9s)")), ("entiere", _("Image enti\u00e8re")),
                  ("etirer", _("\u00c9tirer \u00e0 la taille de la fen\u00eatre"))]
        bm_lab = dict(bmodes)
        bmv = tk.StringVar(value=bm_lab.get(self.cfg.get("chat_bg_mode", "remplir"), bmodes[0][1]))
        row = label("fen", _("Cadrage de l'image"))
        bmm = tk.OptionMenu(fw, bmv, *[lab for _k, lab in bmodes])
        bmm.configure(bg=T["entry"], fg=T["fg"], activebackground=T["btn_act"], activeforeground=T["fg"],
                      relief="flat", highlightthickness=0, bd=0)
        bmm["menu"].configure(bg=T["entry"], fg=T["fg"], activebackground=T["btn_act"], activeforeground=T["fg"])
        self._modern_menu(bmm)
        bmm.grid(row=row, column=1, sticky="w", padx=6)
        self._round(bmm, 4, T["entry"], P)
        # langues a ne pas traduire (ex. un joueur qui lit l'anglais) : liste a cocher
        names = LANG_NAMES[UI]
        quick, others = lang_lists()
        codes = [c for _n, c in quick + others if c != str(self.cfg.get("target", UI)).lower()]
        cur = {str(c).lower() for c in (self.cfg.get("no_translate") or [])}
        ntv = {c: tk.BooleanVar(value=c in cur) for c in codes}
        row = label("trad", _("Ne pas traduire"))
        nb = tk.Menubutton(pages["trad"], bg=T["entry"], fg=T["fg"], activebackground=T["btn_act"], activeforeground=T["fg"],
                           relief="flat", highlightthickness=0, bd=0, padx=8, pady=2, anchor="w")
        nm = tk.Menu(nb, tearoff=0, bg=T["entry"], fg=T["fg"], activebackground=T["btn_act"],
                     activeforeground=T["fg"], selectcolor=T["fg"])

        def nt_label(*a):
            on = [names[c] for c in codes if ntv[c].get()]
            nb.config(text=(", ".join(on) if on else _("Aucune langue")) + "  \u25be")
        for c in codes:
            nm.add_checkbutton(label=names[c], variable=ntv[c], command=nt_label)
        nb["menu"] = nm
        nt_label()
        nb.grid(row=row, column=1, sticky="w", padx=6)
        self._round(nb, 4, T["entry"], P)
        check("trad", _("Afficher aussi les messages deja dans ta langue"), "show_french")
        check("trad", _("Langue de reponse automatique (dernier message etranger)"), "reply_lang_auto")
        check("trad", _("Bouton \u2713 ABC (correcteur d'orthographe, b\u00eata)"), "correcteur")
        check("trad", _("Fiche du joueur au survol de son pseudo (classe, niveau)"), "player_card")
        # chuchotements (onglet Couleurs, ligne 2) : barre a gauche / bande de fond / rien -- tout de suite
        wstyles = [("barre", _("Barre \u00e0 gauche")), ("bande", _("Bande de fond")),
                   ("aucun", _("Rien (mot en gras seulement)"))]
        wnames = {lab: k for k, lab in wstyles}
        cur_ws = str(self.cfg.get("whisper_style", "barre"))
        wsv = tk.StringVar(value=dict(wstyles).get(cur_ws, wstyles[0][1]))
        tk.Label(cpage, text=_("Chuchotements"), bg=P, fg=T["fg"]).grid(row=2, column=0, sticky="w", padx=6, pady=3)

        def ws_now(*a):
            self.cfg["whisper_style"] = wnames.get(wsv.get(), "barre")
            save_config(self.cfg)
            self.apply_whisper_style()
        wsv.trace_add("write", ws_now)
        wm = tk.OptionMenu(cpage, wsv, *[lab for _k, lab in wstyles])
        wm.configure(bg=T["entry"], fg=T["fg"], activebackground=T["btn_act"], activeforeground=T["fg"],
                     relief="flat", highlightthickness=0, bd=0)
        wm["menu"].configure(bg=T["entry"], fg=T["fg"], activebackground=T["btn_act"], activeforeground=T["fg"])
        self._modern_menu(wm)
        wm.grid(row=2, column=1, columnspan=2, sticky="w", padx=6)
        self._round(wm, 4, T["entry"], P)

        def ok(close=True):
            """Enregistrer (ferme la fenetre) ou Appliquer (close=False : la fenetre des reglages reste ouverte)."""
            global UI
            new_ui = "en" if uv.get() == "English" else "fr"
            ui_changed = new_ui != UI
            corr_changed = bool(bv["correcteur"].get()) != bool(self.cfg.get("correcteur", UI == "fr"))
            # tchat avec image de fond active / desactive : la fenetre est refaite
            corr_changed = corr_changed or bool(bv["chat_bg"].get()) != bool(self.cfg.get("chat_bg", True))
            corr_changed = corr_changed or bool(bv["chat_transparent"].get()) != bool(self.cfg.get("chat_transparent", False))
            for key, var, ch, cur in (("font_family", fontv, FONT_CH, str(self.cfg.get("font_family") or "Segoe UI")),
                                      ("text_style", stylev, STYLE_CH,
                                       str(self.cfg.get("text_style") or "normal")),
                                      ("text_effect", effv, EFF_CH, str(self.cfg.get("text_effect", "ombre")))):
                new = {n: k for k, n in ch}.get(var.get(), cur)
                if new != cur:                         # police / style / effet change : la fenetre est refaite
                    self.cfg[key] = new
                    corr_changed = True
            # mon image de fond : nouvelle, retiree ou voile change -> le tchat est refait
            if clogo["new"] or clogo["remove"]:          # mon logo : la barre est refaite
                self.set_custom_logo(clogo["new"])
                corr_changed = True
            veil = int(round(float(vv.get()) / 5.0) * 5)
            bmode = next((k for k, lab in bmodes if lab == bmv.get()), "remplir")
            if (cimg["new"] or cimg["remove"] or veil != int(self.cfg.get("chat_bg_veil", 60))
                    or bmode != self.cfg.get("chat_bg_mode", "remplir")):
                self.cfg["chat_bg_veil"], self.cfg["chat_bg_mode"] = veil, bmode
                if cimg["new"] or cimg["remove"]:
                    self.set_custom_bg(cimg["new"])
                corr_changed = True
            for k, v in vars_.items():
                self.cfg[k] = v.get().strip()
            for k, v in bv.items():
                self.cfg[k] = bool(v.get())
            self.cfg["alpha"] = round(round(float(av.get()) / 0.05) * 0.05, 2)
            self.cfg["font_size"] = int(round(float(fv.get())))
            self.cfg["no_translate"] = [c for c in codes if ntv[c].get()]
            self.cfg["target"] = self.cfg["target"] or UI
            if ui_changed:
                self.set_ui_lang(new_ui)
                UI = new_ui
            new_theme = tv.get() != self.cfg.get("theme", "Sombre") or ui_changed or corr_changed   # refait la fenetre
            self.cfg["theme"] = tv.get()
            self.text.configure(font=self.chat_font())
            self.text.tag_configure("name", font=self.chat_font(bold=True))
            self.text.tag_configure("myname", font=self.chat_font(bold=True))
            self.text.tag_configure("trans", font=self.chat_font(bold=True))
            self.text.tag_configure("wlabel", font=self.chat_font(bold=True))
            if getattr(self, "chat", None) is not None:
                self.chat.restyle()                      # taille du texte : tout est redessine
            self.apply_window_cfg()
            save_config(self.cfg)
            # langue automatique desactivee : on retire "(auto, d'apres ...)" reste affiche sous la case
            auto_txt = _("Langue de reponse : %s (auto, d'apres %s)").split("%s")[1]
            if not self.cfg.get("reply_lang_auto") and auto_txt in str(self.out_result.cget("text")):
                self.out_result.config(text="")
            if close:
                win.destroy()
            else:                                        # Appliquer : deja pris en compte, a ne pas refaire
                clogo["new"], clogo["remove"] = None, False
                cimg["new"], cimg["remove"] = None, False
            if new_theme:
                self.apply_theme(self.cfg["theme"])
            self._update_cover()
            if not close:
                if ui_changed:                           # langue de l'interface : les reglages sont refaits
                    win.destroy()
                    self.open_settings()
                else:
                    try:
                        win.lift()
                        win.attributes("-topmost", True)
                    except tk.TclError:
                        pass
                    self.status.set(_("R\u00e9glages appliqu\u00e9s"))

        def on_chat():
            if self.place_on_chat():
                place_lbl.config(text="")
            else:
                place_lbl.config(text=_("Pas encore recu de ChatFR (1.9.4 ou plus) : reessaie dans 30 s."))
        pb = tk.Button(fw, text=_("Placer sur le tchat de WoW"), command=on_chat, bg=T["entry"], fg=T["fg"],
                       activebackground=T["entry"], activeforeground=T["fg"], relief="flat", bd=0,
                       highlightthickness=0, padx=10, pady=4, cursor="hand2")
        row = nxt("fen")
        pb.grid(row=row, column=0, sticky="w", padx=6, pady=(6, 0))
        self._round(pb, 5, T["entry"], P)
        place_lbl = tk.Label(fw, text="", bg=P, fg=T["muted"], wraplength=300, justify="left")
        place_lbl.grid(row=row, column=1, sticky="w", padx=6, pady=(6, 0))
        btf = tk.Frame(win, bg=P)
        btf.grid(row=2, column=1, sticky="e", padx=18, pady=14)
        ab_ = tk.Button(btf, text=_("Appliquer"), command=lambda: ok(close=False), bg=T["entry"], fg=T["fg"],
                        activebackground=T["btn_act"], activeforeground=T["fg"],
                        relief="flat", bd=0, highlightthickness=0, padx=14, pady=5, cursor="hand2",
                        font=("Segoe UI", 9, "bold"))
        ab_.pack(side="left", padx=(0, 8))
        self._round(ab_, 5, T["entry"], P)
        self._add_hint(ab_, _("Applique les changements sans fermer les r\u00e9glages."))
        sb_ = tk.Button(btf, text=_("Enregistrer"), command=ok, bg=T["accent"], fg=T["accent_fg"],
                        activebackground=T["accent_act"], activeforeground=T["accent_fg"],
                        relief="flat", bd=0, highlightthickness=0, padx=16, pady=5, cursor="hand2",
                        font=("Segoe UI", 9, "bold"))
        sb_.pack(side="left")
        show_tab("trad")
        self._round(sb_, 5, T["accent"], P)
        # toujours au meme endroit : au milieu de l'ecran (avant : place choisie au hasard par Windows)
        try:
            win.update_idletasks()
            sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
            ww, wh = win.winfo_reqwidth(), win.winfo_reqheight()
            win.geometry("+%d+%d" % (max(0, (sw - ww) // 2), max(0, (sh - wh) // 2)))
        except tk.TclError:
            pass

    # ---- lecture du log (thread) ------------------------------------------
    def reader(self):
        f = None
        path = None
        buf = ""
        while not self.stop:
            if str(self.cfg.get("source", "pont")).strip().lower() != "log":
                if f:
                    f.close()
                    f = None
                time.sleep(1)
                continue
            try:
                want = self.cfg["log_path"].strip().strip('"').strip()
                if f is None or want != path:
                    if f:
                        f.close()
                        f = None
                    path = want
                    if not os.path.exists(path):
                        self.outq.put(("status", _("Log introuvable : %s (tape /chatlog dans WoW)") % path))
                        time.sleep(2)
                        continue
                    f = open(path, "r", encoding="utf-8", errors="replace")
                    f.seek(0, os.SEEK_END)
                    buf = ""
                    self.outq.put(("status", _("En ecoute...")))
                chunk = f.read()
                if chunk:
                    buf += chunk
                    while "\n" in buf:
                        line, buf = buf.split("\n", 1)
                        self.nlines += 1
                        p = parse(line)
                        if p:
                            self.nparsed += 1
                            self.inq.put(p)
                        self.outq.put(("status", _("En ecoute... (%d lignes lues, %d messages)")
                                       % (self.nlines, self.nparsed)))
                else:
                    st = os.stat(path)
                    if st.st_size < f.tell():  # fichier recree
                        f.close()
                        f = None
                    now = time.time()
                    if now - getattr(self, "_last_diag", 0) >= 1:
                        self._last_diag = now
                        self.outq.put(("status", _("En ecoute... %d lignes, %d msg | log %d Ko, ecrit il y a %ds")
                                       % (self.nlines, self.nparsed, st.st_size // 1024,
                                          max(0, int(now - st.st_mtime)))))
                    time.sleep(0.25)
            except Exception as e:  # noqa
                self.outq.put(("status", _("Erreur lecture : %s") % e))
                f = None
                time.sleep(2)

    # ---- pont image : lecture de la bande de couleur par capture d'ecran ---------
    def bridge_reader(self):
        if os.name != "nt":
            return
        off, last_seq, seen_first, bad, nmsg, last_status, stuck = None, None, False, 0, 0, 0.0, 0
        band_rect = None          # place de la bande sur l'ecran (pour le cache-bande)
        lost_at = None            # bande illisible depuis (info-bulle du jeu par-dessus) : cache-bande garde 6 s
        while not self.stop:
            if str(self.cfg.get("source", "pont")).strip().lower() != "pont":
                time.sleep(1)
                continue
            try:
                org = wow_client_origin()
                if org is None:
                    if band_rect is not None:
                        band_rect = None
                        self.outq.put(("bandrect", None))
                    self.outq.put(("status", _("Pont image : fenetre WoW introuvable")))
                    off = None
                    time.sleep(1)
                    continue
                x, y = org
                if off is None:
                    sw, sh = int(B_COLS * B_PMAX) + B_SEARCH, int(B_ROWS * B_PMAX) + B_SEARCH
                    cap = grab(x, y, sw, sh)
                    off = locate_bridge(cap, sw, sh)
                    if off is None:
                        # bande deplacee dans un autre coin (/cfr pont coin) : on regarde les 3 autres.
                        # (aussi quand le traducteur est cache pour un menu : avant, il ne cherchait plus qu'en
                        # haut a gauche, ne retrouvait pas une bande en bas -> fenetre cachee jusqu'a 15 min)
                        cs = wow_client_size()
                        if cs and cs[0] > sw and cs[1] > sh:
                            for cx0, cy0 in ((cs[0] - sw, 0), (0, cs[1] - sh), (cs[0] - sw, cs[1] - sh)):
                                c2 = grab(x + cx0, y + cy0, sw, sh)
                                f2 = locate_bridge_any(c2, sw, sh)
                                if f2:
                                    off, cap = (f2[0] + cx0, f2[1] + cy0, f2[2]), c2
                                    break
                    if off is None and getattr(self, "_menu_hidden", False):
                        time.sleep(0.3)            # carte ouverte, bande cachee par ChatFR : rien d'anormal
                        continue
                    if off is None and band_rect is not None and lost_at and time.time() - lost_at > 6:
                        self.outq.put(("bandrect", None))       # toujours introuvable : cache-bande retire
                        self._cover_shown = False
                        band_rect, lost_at = None, None
                    if off is None:
                        pct, avg = capture_stats(cap)
                        try:
                            save_bmp(os.path.join(HERE, "debug_pont.bmp"), cap, sw, sh)
                        except OSError:
                            pass
                        self.outq.put(("status", _("Pont image : signal absent | WoW en (%d,%d) | capture %d%% non noire, moy %s | voir debug_pont.bmp")
                                       % (x, y, pct, avg)))
                        time.sleep(2)
                        continue
                ox, oy, p = off
                gx, gy = int(ox), int(oy)
                bw, bh = int(B_COLS * p) + 3, int(B_ROWS * p) + 3
                buf = grab(x + gx, y + gy, bw, bh)
                res = decode_bridge(buf, bw, ox - gx, oy - gy, p)
                if res is None:
                    bad += 1
                    if bad > 25 and getattr(self, "_cover_shown", False):
                        # illisible juste apres la pose du cache-bande : Windows ne l'ignore pas a la capture
                        since = time.time() - getattr(self, "_cover_since", 0)
                        if since < 8 and not getattr(self, "_cover_ok", False):           # ce que la capture a vu (noir ? le rectangle ?) pour comprendre
                            try:
                                save_bmp(os.path.join(os.path.dirname(ERROR_LOG), "debug_cache_bande.bmp"),
                                         buf, bw, bh)
                                pct, avg = capture_stats(buf)
                                log_error("cache-bande : capture illisible", "%d%% non noir, moyenne %s"
                                          % (pct, avg), tb=False)
                            except Exception:  # noqa
                                pass
                        # "fail" seulement si le rectangle n'a JAMAIS marche dans la session : un ecran de chargement
                        # ou un /reload juste apres sa pose le desactivait a tort
                        broken = since < 8 and not getattr(self, "_cover_ok", False)
                        if getattr(self, "_cover_ok", False) and not broken:
                            # le cache-bande a deja marche : bande cachee un instant (info-bulle d'un objet ou
                            # d'un joueur survole dans le tchat du jeu) -> on le laisse en place 6 s
                            lost_at = lost_at or time.time()
                            if time.time() - lost_at > 6:
                                self.outq.put(("bandrect", None))
                                self._cover_shown = False
                                band_rect, lost_at = None, None
                        else:
                            self.outq.put(("bandrect", "fail" if broken else None))
                            self._cover_shown = False
                            band_rect = None
                    if bad > 25:        # bande illisible, deplacee ou disparue : on la recherche (et on remesure les cases)
                        off, bad = None, 0
                        stuck += 1
                        if stuck >= 3:  # toujours illisible apres plusieurs recherches : on le dit
                            self.outq.put(("status", _("Pont image : bande illisible (cases de %.2f px au lieu de 6) | mets la Resolution du jeu = celle de l'ecran et l'Echelle de rendu a 100 %%") % p))
                    time.sleep(0.03)
                    continue
                stuck = 0
                bad = 0
                lost_at = None
                self._band_seen = time.time()      # bande lue (carte en grand : ChatFR 2.0.1 la cache)
                if getattr(self, "_cover_shown", False) and time.time() - getattr(self, "_cover_since", 0) > 2:
                    self._cover_ok = True       # lu a travers le rectangle : Windows le gere bien
                rect = (int(round(x + ox)), int(round(y + oy)), int(round(B_COLS * p)), int(round(B_ROWS * p)))
                # le rectangle reste meme quand un autre programme passe devant WoW ;
                # il ne part que si WoW est reduit ou ferme
                if rect != band_rect:
                    band_rect = rect
                    self.outq.put(("bandrect", rect))
                seq, payload = res
                if seq != last_seq:
                    last_seq = seq
                    if not seen_first:
                        seen_first = True      # paquet deja affiche avant le lancement : ignore
                    elif payload:
                        p = parse_bridge_record(payload)
                        if p and p[1] == "tip":
                            self.outq.put(("tip", p[3], p[2], p[4]))
                        elif p and p[1] == "geo":
                            self.outq.put(("geo", p[2], x, y))
                        elif p and p[1] == "ui":
                            self.outq.put(("wowmenu", p[2] == "1"))
                        elif p and p[1] == "ver":
                            self.outq.put(("chatfr_ver", p[2]))
                        elif p and p[1] == "who":
                            self.outq.put(("who", p[3], p[2]))
                        elif p:
                            nmsg += 1
                            self.nparsed += 1
                            self.inq.put(p)
                now = time.time()
                if now - last_status >= 1:
                    last_status = now
                    self.outq.put(("status", _("Pont image : OK (%d messages recus)") % nmsg))
                time.sleep(0.04)
            except Exception as e:  # noqa
                self.outq.put(("status", _("Pont image : erreur %s") % e))
                off = None
                time.sleep(2)

    # ---- se cacher quand WoW n'est pas la fenetre active ---------------------
    def watch_front(self):
        last, same = None, 0
        while not self.stop:
            time.sleep(0.4)
            if not self.cfg.get("follow_wow", True):
                if last is False:
                    self.outq.put(("wowfront", True))   # option coupee : on se remontre
                last = None
                continue
            f = wow_in_front()
            if f is None:
                continue
            same = same + 1 if f == last else 1
            if same == 2 or (f and same == 1 and last is False):   # 2 lectures pour cacher, 1 pour revenir
                self.outq.put(("wowfront", f))
            last = f

    # ---- fermeture automatique quand WoW se ferme ---------------------------
    def watch_wow(self):
        seen, missing = False, 0
        while not self.stop:
            time.sleep(1)
            if not self.cfg.get("autoclose", True):
                continue
            # La fenetre du jeu fait foi (le nom du .exe de Forever n'est pas fiable).
            r = wow_window_exists()
            if r is None:
                continue
            if r:
                seen, missing = True, 0
            elif seen:
                missing += 1
                if missing >= 2:      # ~2-3 s sans WoW
                    self.outq.put(("quit",))
                    return

    # ---- traduction (thread) ----------------------------------------------
    def worker(self):
        """Traite les messages un par un. Si un message fait planter le traitement, on note l'erreur
        (erreurs.txt) et on passe au suivant : avant, un seul message bloquait tout jusqu'au redemarrage."""
        while not self.stop:
            try:
                item = self.inq.get(timeout=0.5)
            except queue.Empty:
                continue
            self._busy = (time.time(), item)
            try:
                self.handle_message(*item)
            except Exception:  # noqa
                log_error("traitement du message", item)
            finally:
                self._busy = None

    def handle_message(self, hhmm, kind, chan, author, text):
        me_mark = chan.endswith("\u00a0")          # ChatFR marque tes propres messages
        chan = chan.rstrip("\u00a0")
        cfg = self.cfg
        raw = clean_questie(replace_raid_marks(wow_grammar(text)))
        text, _spans = split_links(raw)
        # crochets sans marque de lien ("[Mithril Lockbox]" tape ou recopie) : traites comme des liens,
        # sinon un nom proteg\u00e9 change le nom de l'objet ("[Mithril coffret verrouill\u00e9]")
        _sp2 = []
        for _seg, _code in _spans:
            if _code:
                _sp2.append((_seg, _code))
                continue
            _p = 0
            for _m in re.finditer(r"\[[^\[\]\n]{2,80}\]", _seg):
                if _m.start() > _p:
                    _sp2.append((_seg[_p:_m.start()], None))
                _sp2.append((_m.group(0), "txt"))
                _p = _m.end()
            if _p < len(_seg):
                _sp2.append((_seg[_p:], None))
        _spans = _sp2
        low_chan = chan.lower()
        hidden = [h.strip().lower() for h in cfg["hidden"].split(",") if h.strip()]
        if any(h in low_chan for h in hidden):
            return
        if kind in NO_TRANSLATE:
            # PNJ, systeme, butin : texte du jeu, deja dans sa langue -> affiche tel quel
            self.outq.put(("msg", hhmm, kind, chan, author, text, None, "?", False, False, raw))
            return
        me = cfg["my_name"].strip().lower()
        mine = me_mark or (bool(me) and author.lower() == me)
        if mine and author:
            OWN_NAMES.add(author)
        if author:
            SEEN_NAME_WORDS.update(w for w in author.lower().split() if len(w) > 2)
        low = text.lower()
        alert = False
        if not mine:
            if me and me in low:
                alert = True
            for kw in cfg["keywords"].split(","):
                kw = kw.strip().lower()
                if kw and kw in low:
                    alert = True
        trans, lang = None, "?"
        # Liens ([Quete], [Objet]) : leur nom est deja dans la langue du jeu. On juge la langue et on
        # traduit SANS eux ("[Controler la population des raptors] lfm" n'est pas du francais) :
        # chaque lien devient un jeton remis tel quel apres Google.
        has_links = any(c for _, c in _spans)
        outside_links = "".join(seg for seg, code in _spans if not code)
        judge = outside_links if has_links else text
        link_segs = [seg for seg, code in _spans if code]
        gtext = "".join(seg if not code else "Zl%dx" % link_segs.index(seg) for seg, code in _spans) \
            if has_links else text
        gtext = calm_caps(gtext)                   # "BROKE ROGUE WILL LOCKPICK" : Google traduit mal les majuscules
        if has_links:   # "[Enchantement]dispo" : jeton colle au mot -> Google ne lit plus "dispo"
            gtext = re.sub(r"(?<=\w)(Zl\d+x)", r" \1", re.sub(r"(Zl\d+x)(?=\w)", r"\1 ", gtext))

        def relink(t):
            if not t or not has_links:
                return t
            for i, seg in enumerate(link_segs):
                t = re.sub(r"Zl%dx" % i, lambda _m, sg=seg: sg, t, flags=re.I)
            return t
        lex = None
        if not mine and cfg["target"].lower() == "fr":
            lex = lexicon_full(judge.strip())
            outs = [seg for seg, code in _spans if not code and seg.strip()]
            if lex and has_links:
                # "[Quete] lfm" -> "[Quete] cherche du monde" (un seul morceau de texte hors liens)
                lex = relink(gtext.replace(outs[0].strip(), lex, 1)) if len(outs) == 1 else None
        skip_langs = {str(c).lower() for c in (cfg.get("no_translate") or [])}
        if is_coin_only(text):
            pass                                   # "100 po" : affiche tel quel, sans traduction
        elif has_links and not worth_translating(outside_links):
            pass                                   # seulement des liens ("[Quete] ?") : rien a traduire
        elif lex and lex.strip().lower() == judge.strip().lower():
            lang = "?"                             # "ok", "re", "plop" : mot dit pareil partout, rien a
                                                   # ajouter et pas de badge [FR] (c'etait peut-etre un Anglais)
        elif lex:
            trans, lang = lex, "en"           # lexique : pas d'appel a Google
        elif not mine and foreign_full(judge, cfg["target"]):
            trans, lang = foreign_full(judge, cfg["target"])      # "dobro dosly" -> "bienvenue"
        elif not mine and cfg["target"].lower() == "fr" and sure_french(judge):
            lang = "fr"                            # deja en francais : pas d'appel a Google
        elif not mine and cfg["target"].lower() == "en" and (lexicon_full(judge.strip()) or sure_english(judge)):
            lang = "en"                            # "lfm", "wts", "lfg/lfm" : jargon anglais, rien a traduire
        elif is_questie(judge):
            pass                                   # annonce de Questie : affichee telle quelle
        elif not mine and unknown_abbrev(judge):
            pass                                   # "lfr" : abreviation inconnue, affichee telle quelle
        elif not mine and "en" in skip_langs and cfg["target"].lower() == "fr" and sure_english(judge):
            lang = "en"                            # anglais coche dans "Ne pas traduire" : pas d'appel a Google
        elif not mine and worth_translating(judge):
            try:
                src_text = nl_slang(ru_slang(gtext))
                if cfg["target"].lower() != "fr":
                    src_text = fr_slang(src_text)      # argot francais ("pex", "slt", "tlm") avant Google
                if cfg["target"].lower() == "fr" and sure_english(judge):
                    # clairement anglais : abreviations developpees et noms proteges DES la 1re demande
                    # (avant : une demande pour apprendre "c'est de l'anglais", puis une 2e : 2x plus de 429)
                    trans, _x = google_translate_safe(lexicon_expand(gtext), cfg["target"], source="en")
                    lang, one_call = "en", True
                else:
                    trans, lang = google_translate(fr_mix_fix(src_text), cfg["target"])
                    one_call = False
                if one_call:
                    pass                               # deja traduit proprement en une seule demande
                elif lang == "en" and cfg["target"].lower() == "fr":
                    exp = lexicon_expand(gtext)
                    if exp != gtext or has_protected_name(gtext, cfg["target"]):
                        # abreviations / noms propres : on retraduit la phrase developpee
                        trans, _x = google_translate_safe(exp, cfg["target"], source="en")
                elif lang not in ("?", "") and has_protected_name(gtext, cfg["target"]):
                    trans, _x = google_translate_safe(gtext, cfg["target"], source=lang)
                # 2.0.7 : vrais mots seulement (sans "?" ni ton pseudo ni ceux des joueurs) :
                # "ezilo malya ?" = 1 mot + ton nom -> pas de "que fais-tu ?" (pris pour du zoulou)
                _names = set(me.split()) | SEEN_NAME_WORDS
                _real_words = sum(1 for w in re.findall(r"[^\W\d_]+", gtext.lower()) if w not in _names)
                if unreliable_detection(judge, lang):
                    # 2-3 mots, langue improbable (ex. "more for hogger" -> norvegien) :
                    # francais mal ecrit, sinon on reessaie en supposant de l'anglais
                    first = (trans, lang)
                    trans, lang = None, "?"
                    if looks_french(judge):
                        lang = "fr"
                    else:
                        t2, _x = google_translate_safe(lexicon_expand(gtext), cfg["target"], source="en")
                        if t2 and not near_same(t2, gtext) and not mostly_unchanged(t2, gtext):
                            # (pas juste 1 mot change : "ingenting galt med svensk da" -> "...galt avec svensk da")
                            trans, lang = t2, "en"
                        elif first[0] and first[0].strip().lower() != gtext.strip().lower() \
                                and not mostly_unchanged(first[0], gtext) and _real_words >= 2:
                            # (un seul mot : charabia aussi -- "boshoer" [AF] donnait "putain de foret",
                            # "bsoir" [GD] -> "bsor")
                            # (sinon : charabia, "thu mog raga a raga" [GD] -> "tu es mog raga raga" : rien)
                            # pas de l'anglais non plus ("A TE IR KADS LATVIETIS?" = letton) :
                            # on garde la premiere traduction de Google
                            trans, lang = first
                trans = relink(trans)
                trans = fix_words(judge, trans, lang)
            except Exception as e:  # noqa
                # affiche l'erreur sous le message (la barre d'etat est vite ecrasee par le pont)
                trans, lang = _("\u26a0 traduction impossible : %s") % err_text(e), "?"
        # comparaison SANS les liens : "[Magie des Tenebres][Tharil'zun][Avis de recherche...] LFM \ плюсуем"
        # -> "... LFM \ plus" semblait identique (les liens font presque tout le texte) : traduction cachee
        _t_cmp = trans or ""
        for _seg in (link_segs if has_links else []):
            _t_cmp = _t_cmp.replace(_seg, " ")
        if trans and not trans.startswith("\u26a0") and near_same(_t_cmp, judge):
            # "traduction" identique au message ("lfg/lfm" pris pour de l'allemand) : rien a traduire,
            # c'est deja lisible dans ta langue -> pas de ligne en double, badge de ta langue
            trans, lang = None, "?"     # pas de badge : on ne sait pas vraiment quelle langue c'etait
        if trans and not trans.startswith("\u26a0") and cfg["target"] not in ("ru", "uk", "el", "bg"):
            # "ЛДл щотп уопащшп" (lettres tapees au hasard) : Google renvoie encore du cyrillique illisible
            # au lieu d'une traduction -> pas de ligne de "traduction", seulement le message d'origine
            lets = [c for c in trans if c.isalpha()]
            if lets and sum(ord(c) >= 0x250 for c in lets) > len(lets) // 2:
                trans = None
        if lang == "en" and re.search("[\u0400-\u04ff]", judge):
            lang = "ru"                            # "ЛФГ ТЮРЬМА" : jargon remplace, mais le joueur ecrit en russe
        if trans and not mine and (lang or "").lower().split("-")[0] in skip_langs:
            trans = None                           # langue cochee dans "Ne pas traduire" : message tel quel
        if cfg.get("journal") and not mine:
            log_journal(hhmm, chan, author, text, trans, lang)
        self.outq.put(("msg", hhmm, kind, chan, author, text, trans, lang, alert, mine, raw))

    def check_update(self):
        """Une seule requete au demarrage. Sans Internet ou si GitHub ne repond pas : rien."""
        try:
            req = urllib.request.Request(VERSION_URL, headers={"User-Agent": "WoW-Traducteur"})
            with urllib.request.urlopen(req, timeout=8) as r:
                latest = r.read(32).decode("utf-8", "replace").strip()
            num = lambda v: tuple(int(x) for x in re.findall(r"\d+", v))
            if num(latest) and num(latest) > num(VERSION):
                self.outq.put(("update", latest))
        except Exception:
            pass

    def do_update(self):
        """Telecharge translator.py et le .bat de la release GitHub, les remplace (copie .old gardee)
        et relance le traducteur. Rien n'est remplace si un telechargement echoue."""
        latest = getattr(self, "latest", None)
        if not latest:
            return
        self.update_btn.config(text=_("T\u00e9l\u00e9chargement..."), state="disabled")

        def run():
            try:
                got = download_update(latest)
                code = got["translator.py"]
                # verification : bon numero de version et code Python valide, sinon on ne touche a rien
                if ('VERSION = "%s"' % latest).encode() not in code:
                    raise ValueError(_("fichier inattendu"))
                compile(code, "translator.py", "exec")
                selftest_update(code)            # 2.0.8 : le nouveau fichier doit au moins se charger
                for name, data in got.items():
                    path = os.path.join(HERE, name)
                    if os.path.exists(path):
                        shutil.copy2(path, path + ".old")
                    tmp = path + ".new"
                    with open(tmp, "wb") as f:
                        f.write(data)
                    os.replace(tmp, path)
                self.outq.put(("updated",))
            except Exception as e:  # noqa
                self.outq.put(("update_failed", err_text(e)))
        threading.Thread(target=run, daemon=True).start()

    def update_countdown(self, n):
        """Compte a rebours visible avant la relance (5, 4, 3...) : dans le bouton, la barre d'etat et
        sous la case Ecrire, pour qu'on ne croie pas a un plantage quand la fenetre se ferme."""
        self._updating = True
        if n <= 0:
            self.restart()
            return
        msg = _("Mise \u00e0 jour %s termin\u00e9e \u2713 Red\u00e9marrage dans %d s") % (getattr(self, "latest", ""), n)
        self.update_btn.config(text=msg, state="disabled")
        self.status.set(msg)
        try:
            self.out_result.config(text=msg + "  " + _("(le traducteur va se fermer puis se rouvrir tout seul)"),
                                   fg=self.T["name"])
        except tk.TclError:
            pass
        self.root.after(1000, lambda: self.update_countdown(n - 1))

    def restart(self):
        """Relance le traducteur (apres une mise a jour) puis ferme celui-ci."""
        try:
            exe = sys.executable
            w = os.path.join(os.path.dirname(exe), "pythonw.exe")
            if os.name == "nt" and not os.path.basename(exe).lower().startswith("pythonw") and os.path.exists(w):
                exe = w                                         # pas de fenetre noire (python3.12.exe...)
            env = dict(os.environ, WOWTRAD_UPDATED=VERSION)     # le nouveau traducteur dira "mis a jour"
            subprocess.Popen([exe, os.path.join(HERE, "translator.py")], cwd=HERE, env=env,
                             creationflags=0x08000000 if os.name == "nt" else 0)   # jamais de console
        except Exception:  # noqa
            pass
        self.on_close()

    # ---- affichage ---------------------------------------------------------
    def poll(self):
        try:
            while True:
                item = self.outq.get_nowait()
                try:
                    if self.poll_item(item):
                        return
                except Exception:  # noqa
                    log_error("affichage", item)
        except queue.Empty:
            pass
        self.check_stuck()
        self._poll_rest()

    def check_stuck(self):
        """Traitement bloque plus de 30 s sur le meme message (service de traduction qui ne repond
        plus...) : on le note une fois dans erreurs.txt."""
        busy = getattr(self, "_busy", None)
        if busy and time.time() - busy[0] > 30 and getattr(self, "_stuck_logged", None) is not busy:
            self._stuck_logged = busy
            log_error("traitement bloque depuis plus de 30 s", busy[1], tb=False)

    def poll_item(self, item):
        """Un element de la file d'affichage. Renvoie True si le traducteur se ferme."""
        if item[0] == "status":
            if not getattr(self, "_updating", False):   # pendant la mise a jour : on garde son message
                self.status.set(item[1])
        elif item[0] == "msg":
            self.show(*item[1:])
        elif item[0] == "quit":
            self.on_close()
            return True
        elif item[0] == "out":
            self.show_out(*item[1:])
        elif item[0] == "geo":
            self.on_geo(*item[1:])
        elif item[0] == "bandrect":
            self.on_bandrect(item[1])
        elif item[0] == "wowmenu":
            self.on_wow_menu(item[1])
        elif item[0] == "corrected":
            self.on_corrected(*item[1:])
        elif item[0] == "chatfr_ver":
            self.on_chatfr_ver(item[1])
        elif item[0] == "who":                         # classe / niveau d'un joueur, pour le survol du pseudo
            lines = [ln for ln in item[2].split("\x1e") if ln.strip()]
            nm = item[1].strip().lower()
            if not hasattr(self, "whois"):
                self.whois = {}
            for k in (nm, nm.split("-")[0]):
                self.whois.pop(k, None)
                self.whois[k] = lines
            while len(self.whois) > 2000:
                self.whois.pop(next(iter(self.whois)))
        elif item[0] == "tip":
            key = item[1].strip().lower()
            self.tips.pop(key, None)
            self.tips[key] = [l for l in item[2].split("\x1e") if l.strip()]
            if len(item) > 3 and item[3]:             # numero Wowhead, garde avec les lignes (cache)
                self.tips[key].append("\x01wh=" + item[3])
            while len(self.tips) > 3000:              # garde les plus recents
                self.tips.pop(next(iter(self.tips)))
            if not self._tips_dirty:                  # enregistre au plus toutes les 5 s
                self._tips_dirty = True
                self.root.after(5000, self.save_tips)
        elif item[0] == "wowfront":
            self.follow_wow(item[1])
        elif item[0] == "update":
            self.latest = item[1]
            self.update_btn.config(text=_("Mettre \u00e0 jour (%s)") % item[1], state="normal")
            self.update_btn.pack(side="left", padx=3, pady=4, after=self._clear_btn)
            # mise a jour automatique : seulement ici, au lancement (jamais en pleine partie)
            if self.cfg.get("auto_update", True):
                self.add((_("Nouvelle version %s : mise \u00e0 jour automatique...") % item[1] + "\n", "news"))
                self.do_update()
        elif item[0] == "updated":
            # on le dit avant de fermer : sinon la fenetre qui disparait ressemble a un plantage
            self.add((_("Mise \u00e0 jour %s termin\u00e9e \u2713") % getattr(self, "latest", "") + "\n", "news"))
            self.update_countdown(10)
        elif item[0] == "update_failed":
            self.update_btn.config(text=_("Mise \u00e0 jour impossible : ouvrir la page"), state="normal",
                                   command=lambda: webbrowser.open(RELEASE_URL))
            self.status.set(_("Mise \u00e0 jour impossible : %s") % item[1])

    def _poll_rest(self):
        # menu ferme sans qu'on le sache (ChatFR repete "ouvert" toutes les 3 s) : on revient
        try:
            now = time.time()
            if getattr(self, "_menu_hidden", False) and now - getattr(self, "_menu_last", 0) > 5:
                # bande invisible depuis 1 s : la carte est encore ouverte (ChatFR 2.0.1 cache la bande avec)
                # -> on reste cache ; au plus 15 min, au cas ou la bande ne reviendrait pas
                if now - getattr(self, "_band_seen", 0) < 1.0 or now - getattr(self, "_menu_last", 0) > 900:
                    self.end_menu_hide()
        except Exception:  # noqa
            log_error("menu du jeu")
        self.root.after(100, self.poll)

    def show(self, hhmm, kind, chan, author, text, trans, lang, alert, mine, raw=None):
        tgt = self.cfg["target"].lower()
        same = (lang or "").lower().split("-")[0] == tgt
        if same and not self.cfg["show_french"] and not alert:
            return
        tag = kind          # tes messages aussi : couleur du canal, comme dans WoW (groupe = bleu)
        badge = "[%s] " % lang.upper() if lang not in ("?", "") and not mine else ""
        tail = chan if kind in ("channel", "lfg") else KIND_LABEL.get(kind, ("", ""))[UI == "en"]
        start_line = int(self.text.index("end-1c").split(".")[0]) + (1 if getattr(self, "_nl_pending", False) else 0)
        parts = [(hhmm + " ", "badge")]
        # "[FR] (Guilde)" a la couleur du canal (vert en guilde, bleu en groupe...) : l'heure reste grise
        if badge:
            parts.append((badge, tag))
        if tail:
            parts.append(("(%s) " % tail, tag, "wlabel") if kind == "whisper" else ("(%s) " % tail, tag))
        marks = (tag, "alert") if alert else (tag,)
        ctag = self.class_tag(author)        # couleur de classe du joueur (si le jeu l'affiche)
        if author and kind != "temote":      # messages systeme / butin : pas d'auteur
            nm = ((author, *marks, "myname") if mine else (author, *marks) if kind in NO_TRANSLATE
                  else (author, *marks, "name"))
            parts.append(nm + ((ctag,) if ctag else ()))
            parts.append((" " if kind == "emote" else ": ", *marks))     # /e : "Malya danse.", comme dans WoW
        _plain, spans = split_links(raw if raw is not None else text)
        if kind == "temote" and ctag and author:   # "Malya salue Bob." : le nom colore dans la phrase
            spans = color_name_in(spans, author, ctag)
        coin = ("coins",) if kind in COIN_KINDS else ()
        icon = ping_icon(text) if kind == "ping" else None
        if icon:                                       # "Avertissement" -> "⚠ Avertissement", comme dans le jeu
            idx = int(icon[1][5:])
            if idx in PING_SHAPES:                     # Menace, Par ici : petit losange dessine, comme dans le jeu
                parts.append((icon[0], *marks, icon[1], "pingimg_%d" % idx))
                parts.append((" ", *marks))
            else:
                parts.append((icon[0] + " ", *marks, icon[1]))
        for seg, code in spans:
            if code and code.startswith("cls_"):
                parts.append((seg, *marks, code))
                continue
            parts.append((seg, *marks, "link_" + code) if code else (seg, *marks, *coin))
        parts.append(("\n", *marks))
        if trans and not same and trans.strip().lower() != text.strip().lower():
            tmarks = ("trans", "alert") if alert else ("trans",)
            if kind in ("whisper", "whisper_out"):
                parts.append(("\u2002\u2002", *tmarks, "wpad"))   # retrait quand la barre est affichee
            parts.append(("\u2192 ", *tmarks))
            codes = [c for _, c in spans if c and not c.startswith("cls_")]
            for seg, code in color_brackets(trans, codes):
                # "4 or 25 argent" dans la traduction : icones de pieces, comme dans les messages du jeu
                parts.append((seg, *tmarks, "link_" + code) if code else (seg, *tmarks, "coins"))
            parts.append(("\n", *tmarks))
        if kind in ("whisper", "whisper_out"):
            parts = [(p[0], *p[1:], "wbg", "wbar") for p in parts]   # chuchotement : barre ou fond (reglage)
        self.add(*parts)
        self.line_lang[start_line] = lang if not same else None
        self.line_chan[start_line] = chan
        if (not mine and not same and trans and lang not in ("?", "")
                and trans.strip().lower() != text.strip().lower()):
            self.auto_reply_lang(lang, author, kind)
        if alert:
            self.beep()

    def class_tag(self, author):
        """Tag de couleur de classe pour ce pseudo (cree au besoin), ou None."""
        col = NAME_COLS.get(author or "")
        if not col:
            return None
        if self.T.get("colors"):                     # theme clair : couleur assombrie pour rester lisible
            col = "#%02x%02x%02x" % tuple(int(int(col[i:i + 2], 16) * 0.55) for i in (1, 3, 5))
        tag = "cls_" + col[1:]
        self.text.tag_configure(tag, foreground=col)  # cree apres les autres : sa couleur prime
        return tag

    def auto_reply_lang(self, lang, author, kind):
        """Regle la langue de reponse sur celle du dernier message etranger recu.
        Un chuchotement reste prioritaire 60 s ; on ne change rien pendant que tu ecris."""
        if not self.cfg.get("reply_lang_auto", False) or self.out_entry.get().strip():
            return
        now = time.time()
        if kind != "whisper" and now - getattr(self, "_last_whisper", 0) < 60:
            return
        if kind == "whisper":
            self._last_whisper = now
        lang = lang.lower()
        if self.out_lang.get().strip().lower() != lang:
            self.out_lang.set(lang)
            self.out_result.config(text=_("Langue de reponse : %s (auto, d'apres %s)") % (lang, author), fg=self.T["muted"])

    def beep(self):
        if not self.cfg["sound"]:
            return
        try:
            if winsound:
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
            else:
                self.root.bell()
        except Exception:  # noqa
            pass

    # ---- ce que tu ecris --------------------------------------------------
    def clear_out(self):
        self.out_entry.delete(0, "end")
        self.out_result.config(text="", fg=self.T["muted"])
        self.out_entry.focus_set()

    def correct_out(self):
        """Bouton "Corriger" : remplace le texte de la case par sa version corrigee (pas de traduction)."""
        txt = self.out_entry.get().strip()
        if not txt:
            return
        self.out_result.config(text=_("Correction en cours..."), fg=self.T["muted"])

        def run():
            done = []
            base, n0 = phonetic_fix(txt, done) if UI == "fr" else (txt, 0)   # 1) fautes "au son" de la liste
            try:
                keep = list(NAME_COLS) + [getattr(self, "reply_to", None) or ""]  # pseudos vus dans le tchat
                keep += list(OWN_NAMES) + [self.cfg.get("my_name", "").strip()]        # + ton propre pseudo
                fixed, n = correct_text(base, UI, keep=keep, keep_phrases=done)   # 2) correcteur en ligne
                self.outq.put(("corrected", txt, fixed, n0 + n, True))
            except Exception:  # noqa
                self.outq.put(("corrected", txt, base if n0 else None, n0, False))
        threading.Thread(target=run, daemon=True).start()

    def on_corrected(self, before, fixed, n, online=True):
        if fixed is None:
            self.out_result.config(text=_("Correcteur indisponible pour le moment."), fg=self.T["err"])
            return
        if self.out_entry.get().strip() != before:      # on a retape entre-temps : on ne touche a rien
            return
        self.out_entry.delete(0, "end")
        self.out_entry.insert(0, fixed)
        # la phrase corrigee est aussi copiee : pour un joueur francais, il n'y a plus qu'a coller.
        # (pour un etranger, "Traduire + copier" remplacera ensuite la copie par la traduction)
        cmd = getattr(self, "reply_cmd", None) if getattr(self, "reply_to", None) else None
        self.root.clipboard_clear()
        self.root.clipboard_append("%s %s" % (cmd, fixed) if cmd else fixed)
        self.root.update()
        if not online:
            msg = _("\u2713 %d correction(s) de base (correcteur en ligne indisponible). Copi\u00e9 en fran\u00e7ais, sans traduction") % n
        elif n:
            msg = _("\u2713 %d correction(s). Copi\u00e9 en fran\u00e7ais, sans traduction (Ctrl+V dans WoW)") % n
        else:
            msg = _("\u2713 Aucune faute. Copi\u00e9 en fran\u00e7ais, sans traduction (Ctrl+V dans WoW)")
        self.out_result.config(text=msg, fg=self.T["ok"])

    def send_out(self):
        txt = self.out_entry.get().strip()
        lang = (self.out_lang.get() or "en").strip().lower()
        if not txt:
            return
        if txt.lower() in ("/journal", "journal"):     # commande cachee : journal des traductions
            self.out_entry.delete(0, "end")
            self.toggle_journal()
            return
        self.out_result.config(text=_("Traduction en cours..."), fg=self.T["muted"])

        def run():
            try:
                if lang == UI:      # reponse dans ta propre langue (joueur francais) : copie telle quelle
                    self.outq.put(("out", txt, txt, lang, None))
                    return
                # "coucou" seul : Google donne "cuckoo" (l'oiseau)
                m = re.fullmatch(r"(?i)\s*coucou+\s*([!.?]*)\s*", txt)
                if m and lang == "en" and UI == "fr":
                    res = ("Hi" if txt.strip()[:1].isupper() else "hi") + m.group(1)
                    self.outq.put(("out", txt, res, lang, None))
                    return
                # argot francais remis en mots normaux avant Google ("slt" donnait "pls", "lu" donnait "read")
                src = txt
                if UI == "fr" and not sure_english(txt):
                    m = re.fullmatch(r"(?i)\s*lu+\s*([!.?]*)\s*", txt)   # "lu" seul = salut (pas dans "j'ai lu")
                    src = ("salut" + m.group(1)) if m else fr_slang(txt)
                # tu ecris en francais : on le dit a Google (sinon "bonjour" seul est pris pour de l'anglais).
                # Mais une phrase clairement dans une autre langue (allemand recopie...) : detection auto,
                # sinon Google la lit comme du francais et invente une traduction.
                res = None
                native = looks_french(src) if UI == "fr" else sure_english(src)
                if not native and len(re.findall(r"\w+", src)) >= 3:
                    try:
                        r2, det = google_translate(src, lang)
                        if (det or "").lower().split("-")[0] not in ("", "?", UI):
                            res = r2
                    except Exception:  # noqa
                        res = None
                if res is None:
                    res, _x = translate_out(src, lang, UI)
                check = None
                if res.strip().lower() == txt.strip().lower():
                    res, _x = google_translate(txt, lang)   # pas dans ta langue finalement : detection auto
                    if res.strip().lower() == txt.strip().lower() and lang != UI:
                        # deja ecrit dans la langue cible ("you speak english") : on montre le sens
                        # en francais pour verifier, mais c'est bien ton texte qui est copie
                        try:
                            check, _x = google_translate(txt, UI, source=lang)
                            if check.strip().lower() == txt.strip().lower():
                                check = None
                        except Exception:  # noqa
                            check = None
                # un service de secours renvoie parfois tout en MAJUSCULES ("Merci" -> "THANKS")
                if res.isupper() and not txt.isupper():
                    res = res.lower()
                    if txt[:1].isupper():
                        res = res[:1].upper() + res[1:]
                self.outq.put(("out", txt, res, lang, None, check))
            except Exception as e:  # noqa
                self.outq.put(("out", txt, "", lang, str(e)))

        threading.Thread(target=run, daemon=True).start()

    def show_out(self, src, res, lang, err, check=None):
        if err:
            self.out_result.config(text=_("Erreur : %s") % err, fg=self.T["err"])
            return
        to = getattr(self, "reply_to", None)
        cmd = getattr(self, "reply_cmd", None) if to else None
        copy = "%s %s" % (cmd, res) if cmd else res
        self.root.clipboard_clear()
        self.root.clipboard_append(copy)
        self.root.update()
        self.out_result.config(text=_("Copie ! (Entree, Ctrl+V, Entree dans WoW)  %s") % copy, fg=self.T["ok"])
        who = _("Vous \u2192 %s ") % (self.reply_label if cmd and not cmd.startswith("/w ") else to) if to \
            else _("Vous \u2192 ")
        if check:
            self.add((who + "[%s] " % lang.upper(), "me"), (src + "\n", "me"),
                     (_("\u2192 (en fran\u00e7ais : %s)") % check + "\n", "trans"))
        elif res.strip().lower() == src.strip().lower():   # meme langue : pas de ligne en double
            self.add((who + "[%s] " % lang.upper(), "me"), (src + "\n", "me"))
        else:
            self.add((who + "[%s] " % lang.upper(), "me"), (src + "\n", "me"), ("\u2192 " + res + "\n", "trans"))
        self.out_entry.delete(0, "end")
        self.cfg["out_lang"] = lang
        save_config(self.cfg)

    # ---- fenetre sans cadre : deplacement / redimensionnement -------------
    def follow_wow(self, front):
        """WoW plus au premier plan -> on se cache ; WoW revient -> on revient (sauf si tu avais
        reduit le traducteur toi-meme avec son bouton)."""
        if not front:
            self.close_tip()
            if not self._minimized and not getattr(self, "_auto_hidden", False):
                self._save_geometry()
                self._auto_hidden = True
                self.root.withdraw()
        elif getattr(self, "_auto_hidden", False):
            self._auto_hidden = False
            if not getattr(self, "_menu_hidden", False):     # un menu du jeu est encore ouvert : on attend
                self.root.deiconify()
                self.apply_window_cfg()

    def _corner_img(self, *args, **kw):
        cache = self.__dict__.setdefault("_corner_cache", {})
        key = (args, tuple(sorted(kw.items())))
        if key not in cache:
            cache[key] = tk.PhotoImage(data=base64.b64encode(corner_png(*args, **kw)).decode("ascii"),
                                       format="png")
        return cache[key]

    def _round(self, w, r, inside, outside):
        """Arrondit les 4 coins d'un bouton : 4 petites images posees dans ses coins (tkinter n'arrondit pas)."""
        for c in ("nw", "ne", "sw", "se"):
            try:
                img = self._corner_img(r, inside, outside, c)
            except tk.TclError:
                return
            # image posee PAR-DESSUS le bouton (a cote de lui, pas dedans) : sous Windows, un vrai bouton
            # se dessine au-dessus de ce qu'il contient, les coins mis dedans restaient invisibles
            lab = tk.Label(w.master, image=img, bd=0, padx=0, pady=0, highlightthickness=0, cursor="hand2")
            lab.place(in_=w, relx=1 if c[1] == "e" else 0, rely=1 if c[0] == "s" else 0, anchor=c)
            lab.lift(w)
            if hasattr(w, "invoke"):
                lab.bind("<ButtonRelease-1>", lambda e, b=w: b.invoke())

    # ---- cache-bande : rectangle par-dessus la bande de cases colorees ---------
    def on_bandrect(self, rect):
        if rect == "fail":
            self._cover_broken = True
            self._band_rect = None
            self._update_cover()
            try:
                self.out_result.config(text=_("Cache-bande d\u00e9sactiv\u00e9 : il emp\u00eachait de lire la bande de cases color\u00e9es."),
                                       fg=self.T["muted"])
            except tk.TclError:
                pass
            return
        self._band_rect = rect
        self._update_cover()

    def _update_cover(self):
        """Pose, deplace ou retire le rectangle. Il est invisible pour la capture d'ecran
        (SetWindowDisplayAffinity, Windows 10 2004+) : le traducteur lit la bande a travers."""
        cov = getattr(self, "_cover", None)
        rect = getattr(self, "_band_rect", None)
        want = (os.name == "nt" and rect and self.cfg.get("cover_band", False)
                and not getattr(self, "_cover_broken", False)
                and not getattr(self, "_menu_hidden", False))     # carte en grand / menu : il part aussi
        if not want:
            if cov is not None:
                try:
                    cov.withdraw()
                except tk.TclError:
                    pass
            self._cover_shown = False
            return
        x, y, w, h = rect
        if cov is None or not cov.winfo_exists():
            T = self.T
            cov = tk.Toplevel(self.root)
            cov.overrideredirect(True)
            cov.configure(bg=T["bar"], highlightthickness=0)
            # dessin : rectangle aux coins arrondis + "ChatFR" (refait quand la taille change)
            cv = tk.Canvas(cov, bg=T["bar"], highlightthickness=0, bd=0)
            cv.pack(fill="both", expand=True)
            cov._cv = cv
            cov.attributes("-topmost", True)
            cov.geometry("%dx%d+%d+%d" % (w + 4, h + 4, x - 2, y - 2))
            cov.update_idletasks()
            ok = False
            try:
                u = ctypes.windll.user32
                u.GetParent.restype, u.GetParent.argtypes = ctypes.c_void_p, [ctypes.c_void_p]
                hwnd = u.GetParent(cov.winfo_id()) or cov.winfo_id()
                get = getattr(u, "GetWindowLongPtrW", None) or u.GetWindowLongW
                put = getattr(u, "SetWindowLongPtrW", None) or u.SetWindowLongW
                get.restype, get.argtypes = ctypes.c_ssize_t, [ctypes.c_void_p, ctypes.c_int]
                put.restype, put.argtypes = ctypes.c_ssize_t, [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
                # jamais le clavier, pas de bouton dans la barre des taches.
                # (2e essai : plus de fenetre "en couches" / clics au travers, qui peuvent empecher Windows
                # de la retirer de la capture)
                put(hwnd, -20, get(hwnd, -20) | 0x08000000 | 0x80)
                u.SetWindowDisplayAffinity.argtypes = [ctypes.c_void_p, ctypes.c_uint]
                ok = bool(u.SetWindowDisplayAffinity(hwnd, 0x11))      # WDA_EXCLUDEFROMCAPTURE
                cov._hwnd = hwnd
            except Exception:  # noqa
                ok = False
            if not ok:                      # Windows trop ancien : on n'insiste pas
                cov.destroy()
                self._cover, self._cover_broken, self._cover_shown = None, True, False
                return
            self._cover = cov
        else:
            cov.geometry("%dx%d+%d+%d" % (w + 4, h + 4, x - 2, y - 2))
        self._draw_cover(cov, w + 4, h + 4)
        if not getattr(self, "_cover_shown", False):
            cov.deiconify()
            cov.lift()
            self._cover_since = time.time()
            self._cover_shown = True

    def _draw_cover(self, cov, W, H):
        """Cache-bande carre avec un fin liseré. (Pas de coins arrondis : la fenetre decoupee en forme
        arrondie, comme la fenetre "en couches", n'est plus cachee a la capture : essaye en 1.9.8.)"""
        if getattr(cov, "_drawn", None) == (W, H):
            return
        cov._drawn = (W, H)
        T = self.T
        cv = cov._cv
        cv.delete("all")
        cv.create_rectangle(0, 0, W - 1, H - 1, fill=T["bar"], outline=T["border"], width=1)
        cv.create_text(W // 2, H // 2, text="ChatFR", fill=T["status"], font=("Segoe UI", 8))

    def _color_titlebar(self, win):
        """Barre de titre Windows aux couleurs du theme (Windows 11 ; ailleurs, rien ne change)."""
        if not sys.platform.startswith("win"):
            return
        try:
            win.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
            dwm = ctypes.windll.dwmapi
            def bgr(h):
                h = h.lstrip("#")
                return int(h[4:6] + h[2:4] + h[0:2], 16)
            light = sum(int(self.T["bar"].lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) > 384
            dark = ctypes.c_int(0 if light else 1)
            dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))   # mode sombre
            for attr, col in ((35, self.T["bar"]), (36, self.T["fg"]), (34, self.T["border"])):
                c = ctypes.c_uint(bgr(col))                  # 35 fond, 36 texte, 34 bordure
                dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(c), ctypes.sizeof(c))
        except Exception:  # noqa  (Windows 10 ou plus ancien : barre normale)
            pass

    def _win_shape(self, e=None):
        """Decoupe la fenetre aux coins arrondis, a chaque changement de taille (Windows seulement)."""
        if e is not None and e.widget is not self.root:
            return
        if not sys.platform.startswith("win"):
            return
        try:
            W, H = self.root.winfo_width(), self.root.winfo_height()
            if (W, H) == getattr(self, "_win_shape_wh", None) or W < 20 or H < 20:
                return
            self._win_shape_wh = (W, H)
            u, g = ctypes.windll.user32, ctypes.windll.gdi32
            u.GetParent.restype, u.GetParent.argtypes = ctypes.c_void_p, [ctypes.c_void_p]
            hwnd = u.GetParent(self.root.winfo_id()) or self.root.winfo_id()
            g.CreateRoundRectRgn.restype = ctypes.c_void_p
            rgn = g.CreateRoundRectRgn(0, 0, W + 1, H + 1, 20, 20)
            u.SetWindowRgn.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
            u.SetWindowRgn(hwnd, rgn, 1)                  # Windows garde la forme (pas a liberer)
        except Exception:  # noqa
            pass

    def _round_window(self):
        """Coins arrondis de la fenetre (cadre compris). Bas : couleur du fond, ou de la barre si repliee."""
        T = self.T
        bw = int(T["border_w"])
        rolled = bool(getattr(self, "_rolled", None))
        for lab in getattr(self, "_win_corners", []):
            try:
                lab.destroy()
            except tk.TclError:
                pass
        self._win_corners = []
        if clear_ui(self.cfg):                         # fond transparent : pas de cadre, donc pas de coins
            return
        for c in ("nw", "ne", "sw", "se"):
            inside = T["bar"] if (c[0] == "n" or rolled) else T["bg"]
            try:
                img = self._corner_img(10, inside, T["border"], c, ring=T["border"], ring_w=bw)
            except tk.TclError:
                return
            lab = tk.Label(self.root, image=img, bd=0, padx=0, pady=0, highlightthickness=0)
            lab.place(relx=1 if c[1] == "e" else 0, rely=1 if c[0] == "s" else 0,
                      x=bw if c[1] == "e" else -bw, y=bw if c[0] == "s" else -bw, anchor=c)
            self._win_corners.append(lab)

    def minimize(self):
        """Bouton "—" : replie la fenetre sur sa seule barre du haut ; un 2e clic la deplie.
        (Avant : reduction dans la barre des taches. Mais une fenetre qui ne prend pas le clavier a WoW
        n'y a pas de bouton : reduite, on ne la retrouvait plus, et elle grandissait a chaque retour.)"""
        if getattr(self, "_rolled", None):
            geo, self._rolled = self._rolled, None
            self.root.minsize(MIN_W, MIN_H)
            self.root.geometry(geo)
            self._minb.config(text="\u2014", font=("Segoe UI", 10))
            try:
                self._grip.place(relx=1.0, rely=1.0, x=-3, y=-2, anchor="se")
            except (AttributeError, tk.TclError):
                pass
            self._round_window()
            self._save_geometry()
            return
        self._save_geometry()
        self.close_tip()
        self._rolled = self.root.geometry()
        self.root.update_idletasks()
        h = self._bar.winfo_height() + 2 * int(self.T["border_w"])
        self.root.minsize(MIN_W, 1)
        self.root.geometry("%dx%d" % (self.root.winfo_width(), max(h, 20)))
        # repliee : la poignee d'agrandissement se retrouvait sur la barre, a cote de la croix
        try:
            self._grip.place_forget()
        except (AttributeError, tk.TclError):
            pass
        self._minb.config(text="\u25a1", font=("Segoe UI", 11))     # carre lisible (l'ancien etait minuscule)
        self._round_window()

    def _on_map(self, e):
        # remettre le cadre Windows fait reapparaitre la fenetre un instant, juste avant la reduction :
        # ce n'est pas un vrai retour (le journal le montrait), on l'ignore
        if e.widget is self.root and self._minimized and (
                time.time() - getattr(self, "_min_at", 0) < 0.7 or self.root.state() != "normal"):
            return
        if e.widget is self.root and self._minimized:
            self._minimized = False
            self.root.overrideredirect(True)
            # le cadre Windows remis pour la reduction agrandissait la fenetre a chaque fois (sa bordure
            # et sa barre de titre s'ajoutaient) : on remet la taille et la place d'avant la reduction,
            # plusieurs fois (Windows termine sa restauration apres l'evenement) sans rien enregistrer entre-temps
            geo = getattr(self, "_pre_min_geo", "") or str(self.cfg.get("geometry", ""))
            self._restoring_until = time.time() + 1.0
            if re.match(r"^\d+x\d+\+-?\d+\+-?\d+$", geo):
                for ms in (0, 60, 250, 600):
                    self.root.after(ms, lambda g=geo: self.root.geometry(g))
                self.root.after(900, lambda g=geo: self._force_save_geometry(g))
            self.apply_window_cfg()
            self.root.after(100, lambda: self.set_noactivate(True))

    def draw_lock(self):
        """Cadenas ferme (couleur d'accent) ou ouvert (gris), dessine a la place de son bouton."""
        btn, locked = self.lock_cv, bool(self.cfg.get("locked"))
        cv = _Offset(btn.canvas, btn.x0, btn.y_mid - 11, btn.tag)
        cv.delete("all")
        col = self.T["label_fg"] if self.T["emblem"] else self.T["icon"]
        col = col if locked else self.T["status"]
        if getattr(btn.bar, "clear", False):                                  # fond transparent : bien visible
            col = "#f2c94c" if locked else "#e6e6e6"
        cv.create_rectangle(6, 10, 17, 19, fill=col, outline=col)            # corps
        if locked:
            cv.create_arc(7, 3, 16, 14, start=0, extent=180, style="arc", outline=col, width=2)
            cv.create_line(8, 8, 8, 11, fill=col, width=2)
            cv.create_line(15, 8, 15, 11, fill=col, width=2)
        else:                                                                 # anse levee et decalee
            cv.create_arc(10, 1, 19, 12, start=0, extent=180, style="arc", outline=col, width=2)
            cv.create_line(18, 6, 18, 9, fill=col, width=2)
        cv.create_rectangle(11, 13, 12, 16, fill=self.T["bar"], outline=self.T["bar"])   # trou de serrure
        # le cadenas (tag "_d") passe AU-DESSUS du fond de survol (tag du bouton) : avant, le fond
        # arrondi etait remonte par-dessus et cachait le cadenas au survol
        btn.canvas.tag_raise(btn.tag)
        btn.canvas.tag_raise(btn.tag + "_d")

    def toggle_lock(self):
        self.cfg["locked"] = not self.cfg.get("locked")
        save_config(self.cfg)
        self.draw_lock()
        self.status.set(_("Fenetre verrouillee") if self.cfg["locked"] else _("Fenetre deverrouillee"))

    def _drag_start(self, e):
        self._dx, self._dy = e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y()

    def _drag_move(self, e):
        if self.cfg.get("locked"):
            return
        self.root.geometry("+%d+%d" % (e.x_root - self._dx, e.y_root - self._dy))

    def _resize_start(self, e):
        self._rx, self._ry = e.x_root, e.y_root
        self._rw, self._rh = self.root.winfo_width(), self.root.winfo_height()

    def _resize_move(self, e):
        if self.cfg.get("locked") or getattr(self, "_rolled", None):
            return
        w = max(MIN_W, self._rw + e.x_root - self._rx)
        h = max(MIN_H, self._rh + e.y_root - self._ry)
        self.root.geometry("%dx%d" % (w, h))

    def on_geo(self, data, ox, oy):
        """Place du tchat de WoW envoyee par ChatFR (pixels de l'image du jeu) -> pixels de l'ecran."""
        try:
            l, t, w, h, ph = [int(v) for v in data.split(",")]
        except ValueError:
            return
        ch = wow_client_height()
        k = ch / ph if ch and ph > 0 else 1.0           # jeu etire a l'ecran (resolution personnalisee)
        self.last_geo = (int(ox + l * k), int(oy + t * k), max(MIN_W, int(w * k)), max(MIN_H, int(h * k)))
        if self.geo_auto:
            self.geo_auto = False
            self.place_on_chat()

    def on_wow_menu(self, open_):
        """Menu du jeu ouvert (menu du tchat, clic droit...) : on s'efface pour ne pas le cacher."""
        if open_:
            self._menu_last = time.time()
            if (self.cfg.get("hide_on_menu", True) and not getattr(self, "_menu_hidden", False)
                    and not self._minimized and not getattr(self, "_auto_hidden", False)):
                self.close_tip()
                self._save_geometry()
                self._menu_hidden = True
                self.root.withdraw()
                self._update_cover()           # le cache-bande cachait la carte : on le retire aussi
        else:
            self.end_menu_hide()

    def end_menu_hide(self):
        if getattr(self, "_menu_hidden", False):
            self._menu_hidden = False
            if not getattr(self, "_auto_hidden", False):
                self.root.deiconify()
                self.apply_window_cfg()
            self._update_cover()

    def place_on_chat(self):
        if not self.last_geo:
            return False
        x, y, w, h = self.last_geo
        self.root.geometry("%dx%d+%d+%d" % (w, h, x, y))
        self._save_geometry()
        return True

    def _save_geometry(self):
        if getattr(self, "_minimized", False) or time.time() < getattr(self, "_restoring_until", 0):
            return                     # pendant une reduction / un retour : taille pas encore la bonne
        if getattr(self, "_rolled", None):
            return                     # repliee sur sa barre : on garde la taille depliee
        try:
            self.cfg["geometry"] = self.root.geometry()
            save_config(self.cfg)
        except tk.TclError:
            pass

    def _force_save_geometry(self, geo):
        self.cfg["geometry"] = geo
        save_config(self.cfg)

    def _add_hint(self, widget, text):
        """Info-bulle au survol d'un bouton (apres un court instant), au-dessus du bouton."""
        state = {"job": None, "win": None}

        def show():
            state["job"] = None
            if not self.cfg.get("hints", True):            # desactivees dans les Reglages
                return
            try:
                if self.root.winfo_containing(*self.root.winfo_pointerxy()) is not widget:
                    return
            except Exception:  # noqa
                return
            state["win"] = make_bubble(self, text, self.T["fg"], widget, wrap=300)

        def on(_e):
            if state["job"] is None and state["win"] is None:
                state["job"] = self.root.after(450, show)

        def off(_e):
            if state["job"]:
                self.root.after_cancel(state["job"])
                state["job"] = None
            if state["win"] is not None:
                try:
                    state["win"].destroy()
                except tk.TclError:
                    pass
                state["win"] = None
        widget.bind("<Enter>", on, add="+")
        widget.bind("<Leave>", off, add="+")
        widget.bind("<ButtonPress-1>", off, add="+")

    def _ph_update(self):
        """Affiche le texte d'aide gris quand la case "Ecrire" est vide et qu'on n'y ecrit pas."""
        try:
            self.out_result.check()
        except Exception:  # noqa
            pass
        try:
            show = not self.out_entry.get() and self.root.focus_get() is not self.out_entry
            if show and not self.out_ph.winfo_ismapped():
                self.out_ph.place(x=2, rely=0.5, anchor="w")
            elif not show and self.out_ph.winfo_ismapped():
                self.out_ph.place_forget()
        except Exception:  # noqa  (fenetre refaite : nouvelle case, on continue)
            pass
        self.root.after(150, self._ph_update)

    def _svc_tick(self):
        threading.Thread(target=svc_save, daemon=True).start()
        self.root.after(30000, self._svc_tick)

    def on_close(self):
        self.stop = True
        self.save_tips()
        svc_save()
        try:
            self.cfg["geometry"] = getattr(self, "_rolled", None) or self.root.geometry()
        except tk.TclError:
            pass
        save_config(self.cfg)
        self.root.destroy()


_INSTANCE_MUTEX = None


def single_instance():
    """Un seul traducteur a la fois (deux lisaient la meme bande et affichaient tout en double).
    Deja ouvert : on ramene sa fenetre devant, on previent, et ce second lancement s'arrete.
    Apres une mise a jour en un clic, l'ancien traducteur se ferme juste apres avoir lance le nouveau :
    celui-ci attend donc quelques secondes que la place se libere."""
    global _INSTANCE_MUTEX
    if os.name != "nt":
        return True
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateMutexW.restype = wintypes.HANDLE
        k32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        k32.CloseHandle.argtypes = [wintypes.HANDLE]
        deadline = time.time() + (15 if os.environ.get("WOWTRAD_UPDATED") else 0)
        while True:
            h = k32.CreateMutexW(None, False, "Local\\WoW-Traducteur-une-seule-fois")
            if h and ctypes.get_last_error() != 183:       # 183 = ERROR_ALREADY_EXISTS
                _INSTANCE_MUTEX = h                         # garde jusqu'a la fermeture du programme
                return True
            if h:
                k32.CloseHandle(h)
            if not h or time.time() >= deadline:
                break
            time.sleep(0.3)
        if not h:
            return True                                     # Windows refuse : on ne bloque personne
        u32 = ctypes.windll.user32
        u32.FindWindowW.restype = wintypes.HWND
        hwnd = u32.FindWindowW(None, "WoW Traducteur")
        if hwnd:
            u32.ShowWindow(hwnd, 9)                         # SW_RESTORE : la ramene si elle est reduite
            u32.SetForegroundWindow(hwnd)
        u32.MessageBoxW(None, "WoW Traducteur est d\u00e9j\u00e0 ouvert.\n\nWoW Traducteur is already running.",
                        "WoW Traducteur", 0x40 | 0x40000)    # information, au premier plan
        return False
    except Exception:  # noqa
        return True


# 2.0.8 : petit lanceur (lanceur.py, lance par le .bat) : mise a jour et reparation AVANT d'ouvrir le
# traducteur. Il est range ici (zlib + base64) pour qu'une mise a jour qui ne telecharge que translator.py
# l'installe quand meme. Refait avec dev-tools/embed_lanceur.py quand lanceur.py change.
LANCEUR_VER = 8
LANCEUR_CODE = (
    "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"
)


def install_lanceur():
    """Cree ou met a jour lanceur.py a cote du traducteur (s'il manque ou s'il est plus ancien)."""
    path = os.path.join(HERE, "lanceur.py")
    try:
        cur = open(path, "rb").read() if os.path.exists(path) else b""
        m = re.search(rb"^LANCEUR_VER = (\d+)", cur, re.M)
        if m and int(m.group(1)) >= LANCEUR_VER:
            return
        data = zlib.decompress(base64.b64decode(LANCEUR_CODE))
        with open(path + ".new", "wb") as f:
            f.write(data)
        os.replace(path + ".new", path)
    except Exception:  # noqa
        log_error("installation du lanceur", tb=False)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":      # 2.0.8 : test avant une mise a jour
        print("SELFTEST OK")
        return
    install_lanceur()
    if not single_instance():
        return
    if os.name == "nt":      # coordonnees en vrais pixels (necessaire pour lire la bande)
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:  # noqa
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:  # noqa
                pass
    if len(sys.argv) > 1:   # chemin du log en argument (optionnel)
        cfg = load_config()
        cfg["log_path"] = sys.argv[1]
        save_config(cfg)
    App().root.mainloop()


if __name__ == "__main__":
    main()
