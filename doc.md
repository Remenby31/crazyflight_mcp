Je t’ai rassemblé **toutes les docs “essentielles”** pour :

* comprendre le Crazyflie 2.1(+)
* utiliser la **lib Python**
* configurer la **radio**
* faire du **positionnement en cage (mocap)**
* jouer avec l’**AI Deck**

Je te les trie par thème, avec ce à quoi elles servent.

---

## 1. Base : Crazyflie 2.1(+) & écosystème

| Thème                            | Docs à lire                                                                                                                                                                                      | À quoi ça sert                                                                                   |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------ |
| Vue d’ensemble & “premiers vols” | Page **“Start here / Getting started”** sur le site Bitcraze, qui pointe vers : “Getting started with Crazyflie 2.0/2.1(+)” et “Getting started with Crazyflie 2.1 Brushless”.([bitcraze.io][1]) | Comment assembler, allumer, calibrer les capteurs et faire les premiers vols de base.            |
| Détails hardware Crazyflie 2.1   | **Datasheet Crazyflie 2.1** (PDF, caractéristiques détaillées, capteurs, limitations de charge, etc.).([bitcraze.io][2])                                                                         | Pour connaître le poids, les capteurs, les limites de batterie/payload, les pins des decks, etc. |
| Manuel utilisateur               | **User manual Crazyflie 2.1 kit** (PDF).([FCC Report][3])                                                                                                                                        | Consignes de sécurité, montage, remarques sur la batterie LiPo.                                  |

---

## 2. Librairie Python (cflib) : contrôle depuis le PC

| Thème                         | Docs à lire                                                                                                                                   | À quoi ça sert                                                                                         |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| Présentation de la lib Python | Page **“Crazyflie Python API”** (cflib) : explication globale, concepts, liens vers doc auto-générée et exemples.([bitcraze.io][4])           | Comprendre comment la lib est structurée (link, commander, log, param, etc.) et ce qu’elle sait faire. |
| Installation de cflib         | Section **“Installation”** de crazyflie-lib-python (Windows/Linux/Mac, drivers Crazyradio, etc.).([bitcraze.io][5])                           | Pour installer proprement la lib Python et les drivers radio sur ta machine.                           |
| Référence API détaillée       | **API reference CFLib** (documentation auto-générée de tous les modules : `cflib.crazyflie`, `high_level_commander`, etc.).([bitcraze.io][6]) | Quand tu codes : savoir exactement quelles fonctions/méthodes existent, leurs arguments, etc.          |
| Exemples de scripts           | Dossier **examples** dans le repo GitHub crazyflie-lib-python.([GitHub][7])                                                                   | Copier / adapter des scripts de vol, de log, de multi-drones pour tes propres expériences.             |

---

## 3. Radio & communication (Crazyradio 2.0)

| Thème                        | Docs à lire                                                                                                       | À quoi ça sert                                                                                                                     |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| Mise en route Crazyradio 2.0 | Tutoriel **“Getting started with Crazyradio 2.0”** (installation, drivers, firmware).([bitcraze.io][8])           | Préparer la clé USB, installer les bons drivers, vérifier qu’elle fonctionne comme une Crazyradio PA compatible avec l’écosystème. |
| Bas niveau radio en Python   | Page **“Python Crazyradio library”** (dans la doc cflib) qui décrit le driver radio bas niveau.([bitcraze.io][9]) | Si tu veux comprendre / modifier les aspects bas niveau de la comm radio (canaux, puissances, etc.).                               |
| Firmware radio               | Repo **crazyradio-firmware** (GitHub).([GitHub][10])                                                              | Si un jour tu veux flasher/modifier le firmware de la clé (cas avancé).                                                            |

---

## 4. Positionnement dans la cage (Motion capture)

C’est le bloc le plus important pour “position dans la cage”.

| Thème                                            | Docs à lire                                                                                                                                        | À quoi ça sert                                                                                                                                              |
| ------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Vue d’ensemble des systèmes de positionnement    | Page **“Positioning Systems Overview”** (Loco, Lighthouse, Mocap, etc.).([bitcraze.io][11])                                                        | Situer le positionnement mocap dans l’écosystème Crazyflie et comprendre comment la pose est renvoyée au drone.                                             |
| Spécifique Motion Capture                        | Page **“Motion Capture positioning”** (Bitcraze).([bitcraze.io][12])                                                                               | Explique comment utiliser un système type OptiTrack/Vicon/Qualisys, comment associer les rigid bodies aux Crazyflie et renvoyer la position via Crazyradio. |
| Deck de marqueurs (ton Motion Capture Deck)      | Page **produit “Motion capture marker deck”** + **datasheet PDF** (dimensions, taille de marqueurs, etc.).([bitcraze.io][13])                      | Comment placer les marqueurs, quels diamètres utiliser, comment construire une configuration de marqueurs stable pour le tracking.                          |
| Config multi-drones avec mocap (référence utile) | Docs **Crazyswarm – configuration** (exemples de config mocap, mapping `cf1`, `cf2`, etc. vers les rigid-bodies).([crazyswarm.readthedocs.io][14]) | Bon exemple pratique de pipeline complet : mocap → PC → swarms de Crazyflie, naming des drones, fichiers YAML, etc.                                         |
| Comparaison systèmes de positionnement           | Repo **positioning_dataset** (Bitcraze).([GitHub][15])                                                                                             | Si tu veux aller plus loin et analyser la précision des différents systèmes de positionnement.                                                              |

Avec ça, tu as tout ce qu’il faut pour :

* calibrer ton système OptiTrack,
* créer un **rigid body par drone** (en utilisant le Motion capture deck),
* récupérer la pose sur le PC,
* renvoyer la position au Crazyflie via cflib (contrôle en boucle fermée dans la cage).

---

## 5. AI Deck 1.1 (GAP8 + caméra)

| Thème                         | Docs à lire                                                                                                                                                                 | À quoi ça sert                                                                                                          |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| Présentation AI Deck 1.1      | Page produit **“AI Deck 1.1”** (Bitcraze).([bitcraze.io][16])                                                                                                               | Vue générale : GAP8, Himax caméra, ESP32 Wi-Fi, quelques specs et différences avec la v1.0.                             |
| Datasheet AI Deck             | **Datasheet AI-deck 1.1** (PDF).([mouser.com][17])                                                                                                                          | Détails hard : dimensions, connexions, limites, conso, etc.                                                             |
| Tutoriel & exemples officiels | Repo **aideck-gap8-examples** (GitHub) + sa doc en ligne (“Getting started with the AI deck”, exemples classification, face detection, WiFi video streamer…).([GitHub][18]) | Point de départ pour coder du GAP8 : comment flasher, comment lancer les exemples (caméra, streaming, classification…). |
| Doc GAP8 pour AI Deck         | Page **“GAP8”** dans la doc AI Deck (architecture, comment le GAP8 est câblé sur la deck).([bitcraze.io][19])                                                               | Comprendre le processeur (9 cœurs, RISC-V, PULP) et comment l’utiliser efficacement sur l’AI Deck.                      |
| Mise à jour doc/exemples      | Article de blog **“AI-deck documentation and examples update”**.([bitcraze.io][20])                                                                                         | Contexte sur les mises à jour récentes de doc et les exemples recommandés.                                              |
| Guides spécifiques caméra     | Pages **“Testing the Himax camera”**, **“Switch/replace AI-deck camera”** dans la doc AI Deck.([bitcraze.io][21])                                                           | Pour tester la caméra, changer la résolution, gérer le monochrome / RGB, etc.                                           |

---

## 6. Firmware & développement avancé

| Thème                   | Docs à lire                                                                                                            | À quoi ça sert                                                                                |
| ----------------------- | ---------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| Dév firmware Crazyflie  | Tutoriel **“Getting started with development”** (compiler le firmware, setup VS Code, dépendances).([bitcraze.io][22]) | Pour modifier le firmware C du Crazyflie (gains de contrôle, ajouts de modules, etc.).        |
| Code firmware Crazyflie | Repo **crazyflie-firmware** (GitHub).([GitHub][23])                                                                    | Le cœur du code C qui tourne sur le drone (contrôle, drivers decks, high level commander…).   |
| Vue globale des repos   | Page **“Repository overview”** Bitcraze.([bitcraze.io][24])                                                            | Savoir quels repos existent : client PC, tests, lib Python, etc., et comment tout s’imbrique. |

---

## 7. Si tu veux un “parcours minimal” à lire

Pour **bosser dans ta cage avec Python + mocap + AI Deck**, dans l’ordre je ferais :

1. **Getting started Crazyflie 2.0/2.1(+)** (montage, premiers vols).([bitcraze.io][25])
2. **Getting started Crazyradio 2.0** + **Installation de crazyflie-lib-python**.([bitcraze.io][8])
3. **Python API cflib** + quelques **exemples**.([bitcraze.io][4])
4. **Motion Capture positioning** + doc **Motion capture marker deck** pour la cage.([bitcraze.io][12])
5. **Getting started with the AI Deck** + **aideck-gap8-examples** pour la partie vision/IA embarquée.([bitcraze.io][26])

Si tu veux, au prochain message je peux te faire un **schéma “pipeline complet”** (qui parle aux docs ci-dessus) du genre :
mocap → PC (Python/cflib) → Crazyflie → AI Deck → correction de trajectoire dans la cage.

[1]: https://www.bitcraze.io/documentation/start/?utm_source=chatgpt.com "Start here"
[2]: https://www.bitcraze.io/documentation/hardware/crazyflie_2_1/crazyflie_2_1-datasheet.pdf?utm_source=chatgpt.com "Datasheet Crazyflie 2.1 - Rev 3"
[3]: https://fcc.report/FCC-ID/2AUV3CF21KIT/4559488.pdf?utm_source=chatgpt.com "Crazyflie 2.1 kit user manual"
[4]: https://www.bitcraze.io/documentation/repository/crazyflie-lib-python/master/user-guides/python_api/?utm_source=chatgpt.com "The Crazyflie Python API explanation"
[5]: https://www.bitcraze.io/documentation/repository/crazyflie-lib-python/master/installation/install/?utm_source=chatgpt.com "Installation"
[6]: https://www.bitcraze.io/documentation/repository/crazyflie-lib-python/master/api/cflib/?utm_source=chatgpt.com "API reference for CFLib"
[7]: https://github.com/bitcraze/crazyflie-lib-python?utm_source=chatgpt.com "bitcraze/crazyflie-lib-python"
[8]: https://www.bitcraze.io/documentation/tutorials/getting-started-with-crazyradio-2-0/?utm_source=chatgpt.com "Getting started with the Crazyradio 2.0"
[9]: https://www.bitcraze.io/documentation/repository/crazyflie-lib-python/master/functional-areas/crazyradio_lib/?utm_source=chatgpt.com "Python Crazyradio Library"
[10]: https://github.com/bitcraze/crazyradio-firmware?utm_source=chatgpt.com "bitcraze/crazyradio-firmware"
[11]: https://www.bitcraze.io/documentation/system/positioning/?utm_source=chatgpt.com "Positioning Systems Overview"
[12]: https://www.bitcraze.io/documentation/system/positioning/mocap-positioning/?utm_source=chatgpt.com "Motion Capture positioning"
[13]: https://www.bitcraze.io/products/motion-capture-marker-deck/?utm_source=chatgpt.com "Motion capture marker deck"
[14]: https://crazyswarm.readthedocs.io/en/latest/configuration.html?utm_source=chatgpt.com "Configuration — Crazyswarm 0.3 documentation"
[15]: https://github.com/bitcraze/positioning_dataset?utm_source=chatgpt.com "bitcraze/positioning_dataset"
[16]: https://www.bitcraze.io/products/ai-deck/?utm_source=chatgpt.com "AI deck 1.1"
[17]: https://www.mouser.com/pdfDocs/ai_deck_1_1-datasheet.pdf?srsltid=AfmBOorG23Ga9N4vFGib4HwN8CbMpcKj31ehRWj9WivLkiYcVrDl5ORo&utm_source=chatgpt.com "Datasheet AI-deck 1.1 - Rev 1"
[18]: https://github.com/bitcraze/aideck-gap8-examples?utm_source=chatgpt.com "Examples on how to use the GAP8 on the AI-deck"
[19]: https://www.bitcraze.io/documentation/repository/aideck-gap8-examples/master/development/gap8/?utm_source=chatgpt.com "GAP8"
[20]: https://www.bitcraze.io/2023/03/ai-deck-documentation-and-examples-update/?utm_source=chatgpt.com "AI-deck Documentation and Examples Update"
[21]: https://www.bitcraze.io/documentation/repository/aideck-gap8-examples/master/examples/test-camera/?utm_source=chatgpt.com "Testing the Himax Camera"
[22]: https://www.bitcraze.io/documentation/tutorials/getting-started-with-development/?utm_source=chatgpt.com "Getting started with development"
[23]: https://github.com/bitcraze/crazyflie-firmware?utm_source=chatgpt.com "bitcraze/crazyflie-firmware"
[24]: https://www.bitcraze.io/documentation/repository/?utm_source=chatgpt.com "Repository overview"
[25]: https://www.bitcraze.io/getting-started-with-the-crazyflie-2-0/?utm_source=chatgpt.com "Getting started with the Crazyflie 2.0 or Crazyflie 2.1(+)"
[26]: https://www.bitcraze.io/documentation/repository/aideck-gap8-examples/master/?utm_source=chatgpt.com "Home"
