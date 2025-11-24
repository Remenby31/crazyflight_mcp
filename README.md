# Crazyflie MCP Server

Un serveur MCP (Model Context Protocol) pour contrôler les drones Crazyflie 2.1+ avec support pour Motion Capture et AI Deck.

## 🚀 Démarrage rapide

### Prérequis

- Python 3.8+
- Crazyradio 2.0 (clé USB Bitcraze)
- Crazyflie 2.1+ drone(s)

### Installation

1. Cloner ou télécharger ce projet
2. Installer les dépendances :

```bash
pip install -r requirements.txt
```

3. Installer les drivers USB (plateforme-spécifique):

**Windows:**
```bash
# Les drivers libusb1 sont généralement installés automatiquement
# Si besoin: télécharger depuis https://github.com/libusb/libusb/releases
```

**Linux:**
```bash
sudo apt-get install libusb-1.0-0-dev
```

**macOS:**
```bash
brew install libusb
```

### Utilisation

1. Brancher la **Crazyradio 2.0** sur un port USB
2. Lancer le serveur :

```bash
python mcp_server.py
```

Le serveur va automatiquement :
- Détecter la Crazyradio 2.0
- Scanner les drones disponibles
- Exposer tous les outils MCP à Claude Code

## 📚 Architecture

Le projet est organisé en modules :

```
crazyflight_mcp/
├── core/                      # Modules principaux
│   ├── usb_detector.py       # Détection USB Crazyradio
│   ├── connection_manager.py # Gestion des connexions
│   ├── state_manager.py      # État persistant
│   └── error_handler.py      # Gestion d'erreurs
│
├── controllers/              # Contrôleurs métier
│   ├── flight_controller.py # Contrôle de vol
│   ├── logging_controller.py # Télémétrie
│   ├── param_controller.py  # Paramètres
│   ├── mocap_controller.py  # Motion Capture
│   └── ai_controller.py     # AI Deck
│
├── utils/                   # Utilitaires
│   ├── validators.py       # Validation des paramètres
│   ├── converters.py       # Conversions mathématiques
│   └── safety.py           # Vérifications de sécurité
│
├── tools/                  # Tools MCP (à venir)
├── mcp_server.py          # Serveur principal
└── config.yaml            # Configuration
```

## 🛠️ Tools MCP disponibles

### Connexion (cf_*)

- `cf_scan_drones` - Scanner les drones disponibles
- `cf_connect` - Connecter à un drone
- `cf_disconnect` - Déconnecter d'un drone
- `cf_list_connected` - Lister les drones connectés
- `cf_get_radio_status` - Statut de la Crazyradio 2.0

### Contrôle de vol (flight_*)

- `flight_takeoff` - Décollage automatique
- `flight_land` - Atterrissage automatique
- `flight_goto` - Déplacement vers une position
- `flight_emergency_stop` - Arrêt d'urgence
- `flight_get_position` - Position actuelle

### Télémétrie (log_*)

- `log_get_telemetry` - Snapshot complet de télémétrie
- `log_get_variables` - Variables disponibles pour logging
- `log_start_streaming` - Streaming de variables (à venir)

### Paramètres (param_*)

- `param_list` - Lister les paramètres
- `param_get` - Récupérer un paramètre
- `param_set` - Modifier un paramètre (à venir)

### Motion Capture (mocap_*)

- `mocap_send_position` - Envoyer position Motion Capture
- `mocap_start_stream` - Streaming mocap (à venir)
- `mocap_get_quality` - Qualité du tracking (à venir)

### AI Deck (ai_*)

- `ai_deck_detect` - Détecter AI Deck
- `ai_camera_start_stream` - Streaming caméra (à venir)
- `ai_gap8_upload_model` - Upload modèle (à venir)
- `ai_gap8_start_inference` - Démarrer inférence (à venir)

### Diagnostic (diag_*)

- `diag_get_error_log` - Historique des erreurs
- `diag_run_health_check` - Diagnostic complet (à venir)

## 📋 Exemple d'utilisation avec Claude Code

### Exemple 1 : Décollage et atterrissage simple

```
Claude: "Scanne les drones disponibles"
→ Utilise: cf_scan_drones()

Claude: "Connecte-toi au premier drone et fais-le décoller"
→ Utilise: cf_connect(uri="radio://0/80/2M/E7E7E7E7E7")
→ Utilise: flight_takeoff(uri="...", height_m=0.5)

Claude: "Montre-moi sa position"
→ Utilise: flight_get_position(uri="...")

Claude: "Fais-le atterrir"
→ Utilise: flight_land(uri="...")
```

### Exemple 2 : Vol avec Motion Capture

```
Claude: "Récupère la position du drone depuis mocap et envoie-la"
→ Utilise: mocap_send_position(uri="...", x=1.0, y=0.5, z=0.8)

Claude: "Fais voler le drone jusqu'à (2, 1, 1)"
→ Utilise: flight_goto(uri="...", x=2, y=1, z=1)
```

### Exemple 3 : Télémétrie et diagnostics

```
Claude: "Montre-moi la télémétrie complète"
→ Utilise: log_get_telemetry(uri="...")

Claude: "Y a-t-il des erreurs?"
→ Utilise: diag_get_error_log(max_errors=10)
```

## ⚙️ Configuration

Modifier `config.yaml` pour personnaliser :

```yaml
mcp_crazyflie:
  radio:
    auto_detect: true
    vendor_id: 0x1915  # Bitcraze

  connection:
    auto_scan_on_start: true
    reconnect_attempts: 5

  safety:
    emergency_stop_on_low_battery: true
    battery_warning_threshold_v: 3.2
    max_flight_height_m: 2.5

  mocap:
    enabled: false
    system: "custom"  # optitrack, vicon, qualisys

  ai_deck:
    auto_detect: true
    default_camera_fps: 15
```

## 🔒 Sécurité

Le serveur inclut plusieurs mesures de sécurité :

- Vérification de la batterie avant décollage
- Limite de hauteur de vol configurable
- Vérification de la qualité radio
- Arrêt d'urgence toujours disponible
- Validation des positions envoyées
- Logging complet des erreurs

## 🐛 Dépannage

### La Crazyradio n'est pas détectée

```bash
# Vérifier que le dongle est bien branché
# Windows: Vérifier dans le gestionnaire de périphériques
# Linux: lsusb | grep Bitcraze
# macOS: system_profiler SPUSBDataType | grep Bitcraze
```

### Problèmes de connexion

```bash
# Vérifier que cflib est installé
python -c "import cflib; print(cflib.__version__)"

# Vérifier les logs
tail -f crazyflie_mcp.log
```

### Les drones ne sont pas trouvés

1. Assurez-vous que les drones sont allumés
2. Augmentez le timeout du scan (par défaut 5s)
3. Essayez de spécifier des canaux spécifiques

## 📖 Documentation complète

Voir `doc.md` pour la documentation complète sur Crazyflie, Motion Capture, et AI Deck.

## 🤝 Contribution

Les contributions sont bienvenues! Consultez les issues pour voir les tâches en cours.

## 📄 Licence

MIT License - voir LICENSE file

## 🔗 Ressources

- [Crazyflie Documentation](https://www.bitcraze.io/documentation)
- [cflib Python Library](https://github.com/bitcraze/crazyflie-lib-python)
- [Motion Capture Positioning](https://www.bitcraze.io/documentation/system/positioning/mocap-positioning/)
- [AI Deck Examples](https://github.com/bitcraze/aideck-gap8-examples)
- [MCP Protocol](https://modelcontextprotocol.io/)

## 🎯 Roadmap

- [ ] Implémenter tous les 50+ tools MCP planifiés
- [ ] Streaming vidéo AI Deck
- [ ] Inférence en temps réel
- [ ] Contrôle multi-drones coordonné
- [ ] Interface web de monitoring
- [ ] Support ROS2
- [ ] Enregistrement de sessions
- [ ] Simulation mode
- [ ] Obstacle avoidance
- [ ] Path planning avancé
