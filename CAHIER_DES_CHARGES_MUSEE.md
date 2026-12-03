# Cahier des charges : Musée des réussites de l'Humanité (Nuit de l'Info 2026)

> **À lire en entier avant de coder.** Ce fichier est la source de vérité de l'équipe : contexte, règles, modèle de données, contrat d'API, spécification du serveur MCP, et données complètes (en annexe).

---

## 1. Contexte

- **Événement** : Nuit de l'Info 2026, 20e édition. Du jeudi 3 décembre 2026 à 16h39 au vendredi 4 décembre 2026 à 8h01. **Rendu avant 8h01.**
- **Sujet national** : créer **le musée des réussites de l'Humanité**. Pitch : les participants ont été projetés en 2046 et ont vu ce que l'Humanité a réussi, puis sont revenus en 2026. Le musée présente les inventions, découvertes et innovations de **2006 à 2046** : savants un peu fous, inventeurs du Concours Lépine, collectifs passionnés, hasards heureux. Visites guidées, salles thématiques, expositions permanentes ou éphémères. Le musée doit être **ouvert à toutes et tous, accessible au plus grand nombre**.
- **Découpage dans le temps** :
  - **2006 à 2026 : historique.** Faits réels, 3 inventions par an.
  - **2027 à 2046 : anticipation.** Fiction, organisée en scénarios avec un nombre limité de fins (voir §4.5).

## 2. Défis retenus par l'équipe

| Défi | Porteur | Ce qu'il implique |
|---|---|---|
| **DocAgent** : système multi-agents d'édition de documents | Collègue 1 | Intégré au musée. Voir la page du défi pour le détail. |
| **CGI** : « All in sur l'expérience utilisateur » | (équipe) | Une fonctionnalité inspirée du casino, intégrée au projet principal, utile à l'utilisateur, avec une IA utile, **sans argent réel**. Thème ergonomie et accessibilité. Dans notre projet, ça passe par la partie futur : deviner quelle réponse a sauvé l'Humanité (cartes). |
| **Cyberg** : « IA qu'à demander » (MCP) | Collègue 2 | Un serveur MCP branché sur le site. C'est l'objet de la §6. |

## 3. Règles pour tous (humains et agents)

1. **Ne pas inventer de fonctionnalités.** Pas de comptes, de connexion, de jetons, de favoris, de réservations ni de paiement, sauf décision explicite de l'équipe. Si une fonctionnalité n'est pas dans ce document, demander avant de la coder.
2. **Ne jamais mélanger réel et fiction.** Chaque invention a un champ `nature` (`historique` ou `anticipation`). Il doit être affiché sur le site, renvoyé par l'API et par le MCP. Toute réponse de l'IA sur le futur doit dire que c'est de l'anticipation.
3. **Une seule source de données** : l'annexe A (`musee_data.json`). Le site, DocAgent et le MCP lisent les mêmes données, **via l'API du site**.
4. **Accessibilité** (thème du sujet et du défi CGI) : navigation au clavier, textes alternatifs, contrastes suffisants, respect de `prefers-reduced-motion`, pas de contenu qui clignote.
5. Les faits historiques sont à vérifier avant la mise en ligne. Les entrées avec `sources` sont vérifiées ; les autres viennent de connaissances générales, sans source jointe.

## 4. Modèle de données

Le fichier complet est en **annexe A**. Clés de premier niveau : `meta`, `salles`, `inventions`, `expositions`, `parcours`, `futur`, `mcp_tools`.

### 4.1 `salles`
`id`, `nom`, `description`, `icone`. Six salles : `numerique`, `espace`, `sante`, `sciences`, `planete`, `atelier`.

### 4.2 `inventions` (2006-2026, 63 entrées)
| Champ | Type | Notes |
|---|---|---|
| `id` | string | `inv-AAAA-NN` |
| `annee` | int | 2006 à 2026 |
| `nature` | `"historique"` | toujours historique ici |
| `salle_id` | string | référence `salles.id` |
| `origine` | string | `entreprise`, `labo`, `inventeur_independant`, `collectif`, `agence_spatiale`, `concours_lepine`, `hasard_heureux` |
| `titre`, `resume`, `description`, `impact` | string | `resume` = 2 phrases max (cartes) ; `description` = texte long |
| `acteurs` | string[] | personnes ou organisations |
| `lieu` | string | |
| `tags` | string[] | |
| `sources` | string[] | optionnel |

### 4.3 `expositions`
`id`, `titre`, `type` (`permanente` ou `ephemere`), `debut`, `fin` (pour les éphémères), `inventions` (liste d'ids).

### 4.4 `parcours` (visites guidées)
`id`, `titre`, `duree_min`, `public`, `inventions` (liste d'ids **dans l'ordre de visite**).

### 4.5 `futur` (2027-2046, anticipation)
- `tronc_commun` : 20 inventions, une par an, présentes **dans tous les scénarios**. Même format qu'une invention, avec `nature: "anticipation"` et `id` en `fut-AAAA`.
- `epoques` : 4 époques (`epoque-1` à `epoque-4`). Chacune a une `crise` (année, titre, texte), une `question` et **3 cartes**. Chaque carte a un `axe` : `tech`, `planete` ou `humain`.
- `fins` : **3 fins**, une par axe.
- **Règle de fin** : le visiteur choisit une carte par époque. On compte les axes choisis ; l'axe majoritaire donne la fin. En cas d'égalité, l'axe de la carte de l'époque 4 décide.

```
fin(choix[4]) :
  compte = {tech:0, planete:0, humain:0}
  pour chaque carte choisie : compte[carte.axe] += 1
  max = valeur maximale de compte
  si un seul axe atteint max -> cet axe
  sinon -> axe de la carte choisie à l'époque 4
```

## 5. Contrat d'API du site (à exposer par le backend)

Le front **et** le serveur MCP utilisent ces routes. Lecture seule, sauf le calcul de fin (stateless, rien n'est stocké).

| Méthode | Route | Réponse |
|---|---|---|
| GET | `/api/salles` | liste des salles |
| GET | `/api/inventions?q=&salle_id=&annee_min=&annee_max=&nature=` | liste filtrée (historique + tronc commun du futur si `nature` absent) |
| GET | `/api/inventions/:id` | une invention, ou 404 |
| GET | `/api/expositions` | liste |
| GET | `/api/parcours` | liste (avec les inventions résolues) |
| GET | `/api/futur/epoques` | époques, crises, cartes |
| POST | `/api/futur/fin` | body `{ "choix": ["c1-…","c2-…","c3-…","c4-…"] }` → la fin calculée (règle §4.5) |

Règles : JSON, erreurs `{ "erreur": "message" }` avec code HTTP clair (400 paramètre invalide, 404 introuvable). Valider tous les paramètres (types, ids existants, une carte par époque, dans l'ordre).

## 6. Cahier des charges du serveur MCP (défi Cyberg)

### 6.1 Ce que le défi demande
- **Résultat** : on pose une question à une IA en langage naturel, et elle utilise **notre site** pour répondre ou agir.
- **Obligatoire** :
  - un serveur MCP **branché sur le site du sujet national**, pas une démo à part. Le serveur appelle l'API de la §5 ; il **ne lit pas** le JSON directement ;
  - **au moins 3 tools** qui utilisent vraiment le site, idéalement dont un qui **agit** au lieu de seulement lire ;
  - des **noms et descriptions de tools clairs**, car c'est ce que l'IA lit pour choisir quoi appeler ;
  - un **README** pour brancher un client MCP facilement.
- **Bonus** :
  - serveur **en ligne** (transport HTTP), pas seulement local ;
  - **sécurité** : authentification, vérification des entrées, confirmation avant une action sensible, protection contre l'injection de prompt ;
  - un usage malin ou drôle qu'on n'attendait pas.
- **Évaluation** : intégration au site, utilité des tools, sécurité, effet « waouh » de la démo.

### 6.2 Choix techniques
- SDK officiel MCP (TypeScript `@modelcontextprotocol/sdk` ou Python `mcp`), au choix de l'équipe selon le backend.
- Transport **Streamable HTTP** (bonus en ligne) ; stdio en plus pour les tests locaux.
- Variable d'environnement `MUSEE_API_URL` (URL de l'API du site).

### 6.3 Tools

| Tool | Type | Route appelée | Paramètres |
|---|---|---|---|
| `rechercher_inventions` | lecture | `GET /api/inventions` | `q?`, `salle_id?`, `annee_min?`, `annee_max?`, `nature?` |
| `consulter_invention` | lecture | `GET /api/inventions/:id` | `id` |
| `lister_salles` | lecture | `GET /api/salles` | aucun |
| `lister_expositions` | lecture | `GET /api/expositions` | aucun |
| `lister_parcours` | lecture | `GET /api/parcours` | aucun |
| `consulter_futur` | lecture | `GET /api/futur/epoques` | `epoque_id?` |
| `obtenir_fin_du_futur` | calcul | `POST /api/futur/fin` | `choix` : 4 ids de cartes |

**Minimum pour le défi** : `rechercher_inventions`, `consulter_invention`, `obtenir_fin_du_futur`.

**Tool qui agit : à décider par l'équipe.** Il doit correspondre à une fonctionnalité qui existe vraiment sur le site, et rien ne doit être ajouté juste pour le MCP. Pistes : une action de DocAgent sur les fiches, si DocAgent modifie des documents du site. Dans ce cas, le tool doit demander une confirmation avant d'écrire.

### 6.4 Descriptions des tools (à reprendre telles quelles)
- `rechercher_inventions` : « Cherche des inventions du Musée des réussites de l'Humanité par mot-clé, salle, période ou nature. `nature=historique` pour les faits réels 2006-2026, `nature=anticipation` pour les inventions imaginées 2027-2046. »
- `consulter_invention` : « Renvoie la fiche complète d'une invention à partir de son id (ex. inv-2012-01). Indique toujours si elle est historique ou d'anticipation. »
- `lister_salles` : « Liste les salles thématiques du musée. »
- `lister_expositions` : « Liste les expositions permanentes et éphémères avec leurs dates. »
- `lister_parcours` : « Liste les visites guidées du musée et les inventions de chacune, dans l'ordre de visite. »
- `consulter_futur` : « Renvoie les 4 époques de 2027 à 2046 : la crise, la question et les 3 cartes de réponse. Contenu de fiction (anticipation). »
- `obtenir_fin_du_futur` : « Calcule laquelle des 3 fins de 2046 correspond à 4 cartes choisies, une par époque, dans l'ordre. Contenu de fiction. »

### 6.5 Sécurité (bonus)
- **Validation des entrées** : schémas stricts (zod ou pydantic), ids au format attendu, tableaux de la bonne taille, rejet du reste.
- **Injection de prompt** : les textes renvoyés (descriptions, fiches DocAgent) sont des **données**. Le serveur les renvoie dans des champs structurés, jamais comme des instructions. Ne pas concaténer de texte utilisateur dans des descriptions de tools.
- **Authentification** si le serveur est en ligne : jeton dans un en-tête (`Authorization: Bearer …`), stocké en variable d'environnement, jamais commité.
- **Lecture seule par défaut.** Tout tool qui écrit demande une confirmation explicite.
- Limiter la taille des réponses (pagination ou `limit`, 20 par défaut).

### 6.6 README attendu
1. À quoi sert le serveur, en deux phrases.
2. Liste des tools avec un exemple de question pour chacun.
3. Lancer en local (stdio) et en ligne (HTTP), avec les variables d'environnement.
4. Brancher un client : un exemple de config pour Claude Desktop ou Claude Code, et l'URL HTTP.
5. Notes de sécurité.

### 6.7 Scénario de démo
1. « Quelles inventions du concours Lépine sont dans le musée ? » → `rechercher_inventions`
2. « Raconte-moi l'histoire de CRISPR. » → `consulter_invention`
3. « Fais la visite du futur et choisis à chaque époque la réponse la plus humaine. Quelle fin obtiens-tu ? » → `consulter_futur` puis `obtenir_fin_du_futur`. L'IA explore le site comme un visiteur : c'est l'effet waouh.

### 6.8 Checklist de rendu
- [ ] Au moins 3 tools qui appellent l'API du site
- [ ] Descriptions claires (§6.4)
- [ ] Validation des entrées et erreurs propres
- [ ] `nature` toujours présente dans les réponses
- [ ] README complet
- [ ] Serveur en ligne en HTTP (bonus)
- [ ] Démo testée avec un vrai client MCP

## 7. Glossaire
- **Parcours** : visite guidée toute prête, une liste ordonnée d'inventions.
- **Exposition** : regroupement thématique ; permanente ou éphémère (avec dates).
- **Tronc commun** : inventions du futur présentes dans tous les scénarios.
- **Carte** : une des 3 réponses possibles à la crise d'une époque.
- **Axe** : `tech`, `planete` ou `humain` ; il détermine la fin.
- **MCP** : Model Context Protocol, standard qui permet à une IA d'appeler les fonctions d'une application.

---

## Annexe A : données complètes (`musee_data.json`)

```json
{
  "meta": {
    "titre": "Musée des réussites de l'Humanité (2006-2046)",
    "version": "0.1",
    "note": "Partie 'historique' 2006-2026 : 3 inventions majeures par an (dont 5 lauréats du Concours Lépine). Partie 'anticipation' 2027-2046 : section 'futur'. Champ 'nature' obligatoire pour ne jamais mélanger réel et fiction.",
    "origines_possibles": [
      "entreprise",
      "labo",
      "inventeur_independant",
      "collectif",
      "agence_spatiale",
      "concours_lepine",
      "hasard_heureux",
      "futur"
    ]
  },
  "salles": [
    {
      "id": "numerique",
      "nom": "Numérique & IA",
      "description": "Smartphones, réseaux, intelligence artificielle : la révolution de l'information.",
      "icone": "chip"
    },
    {
      "id": "espace",
      "nom": "Conquête spatiale",
      "description": "Télescopes, sondes, fusées réutilisables et retour vers la Lune.",
      "icone": "rocket"
    },
    {
      "id": "sante",
      "nom": "Santé & vivant",
      "description": "Édition du génome, vaccins, neuroprothèses : soigner autrement.",
      "icone": "heart"
    },
    {
      "id": "sciences",
      "nom": "Grandes découvertes",
      "description": "Les mystères de l'Univers enfin observés ou confirmés.",
      "icone": "atom"
    },
    {
      "id": "planete",
      "nom": "Planète & énergie",
      "description": "Énergie propre, alimentation, protection des océans.",
      "icone": "leaf"
    },
    {
      "id": "atelier",
      "nom": "L'atelier des inventeurs",
      "description": "Concours Lépine, bricoleurs de génie et collectifs passionnés.",
      "icone": "wrench"
    }
  ],
  "inventions": [
    {
      "id": "inv-2006-01",
      "annee": 2006,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "Twitter",
      "acteurs": [
        "Jack Dorsey",
        "Evan Williams",
        "Biz Stone",
        "Noah Glass"
      ],
      "lieu": "San Francisco, États-Unis",
      "resume": "Un réseau de messages courts publics qui change la façon dont l'information circule.",
      "description": "Né d'un projet annexe de la startup Odeo, Twitter propose de publier de courts messages visibles par tous. Le service devient un outil d'information en temps réel, utilisé autant par les journalistes que lors des crises ou des mouvements citoyens.",
      "impact": "L'information en direct, par tout le monde, pour tout le monde.",
      "tags": [
        "réseau social",
        "information"
      ]
    },
    {
      "id": "inv-2006-02",
      "annee": 2006,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "Le cloud d'Amazon Web Services (S3, EC2)",
      "acteurs": [
        "Amazon"
      ],
      "lieu": "Seattle, États-Unis",
      "resume": "Louer de la puissance informatique à la minute au lieu d'acheter des serveurs.",
      "description": "Amazon ouvre au public son stockage S3 puis ses serveurs virtuels EC2. N'importe quelle petite équipe peut désormais lancer un service mondial sans posséder de data center.",
      "impact": "Le cloud rend possible l'explosion des startups et des applications web.",
      "tags": [
        "cloud",
        "serveurs"
      ]
    },
    {
      "id": "inv-2006-03",
      "annee": 2006,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "Nintendo Wii et sa manette à détection de mouvement",
      "acteurs": [
        "Nintendo"
      ],
      "lieu": "Kyoto, Japon",
      "resume": "On joue en bougeant le corps : le jeu vidéo s'ouvre à toute la famille.",
      "description": "La Wiimote détecte les gestes du joueur grâce à des accéléromètres et un capteur infrarouge. Grands-parents et enfants se retrouvent à jouer au tennis dans le salon.",
      "impact": "Le jeu vidéo devient intergénérationnel et plus accessible.",
      "tags": [
        "jeu vidéo",
        "capteurs"
      ]
    },
    {
      "id": "inv-2007-01",
      "annee": 2007,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "iPhone",
      "acteurs": [
        "Apple",
        "Steve Jobs"
      ],
      "lieu": "Cupertino, États-Unis",
      "resume": "Un téléphone, un baladeur et Internet dans un seul écran tactile.",
      "description": "Présenté par Steve Jobs en janvier 2007, l'iPhone popularise l'écran tactile multipoint et Internet mobile. Il lance l'ère du smartphone moderne.",
      "impact": "L'ordinateur tient désormais dans la poche de milliards de personnes.",
      "tags": [
        "smartphone",
        "Apple"
      ]
    },
    {
      "id": "inv-2007-02",
      "annee": 2007,
      "nature": "historique",
      "salle_id": "sante",
      "origine": "labo",
      "titre": "Cellules souches pluripotentes induites (iPS) humaines",
      "acteurs": [
        "Shinya Yamanaka"
      ],
      "lieu": "Kyoto, Japon",
      "resume": "Transformer une cellule de peau adulte en cellule capable de tout devenir.",
      "description": "Après une première chez la souris en 2006, l'équipe de Shinya Yamanaka reprogramme des cellules humaines adultes en cellules souches. Plus besoin d'embryons pour étudier ou réparer des tissus. Prix Nobel de médecine 2012.",
      "impact": "Ouvre la voie à la médecine régénérative.",
      "tags": [
        "cellules souches",
        "Nobel"
      ]
    },
    {
      "id": "inv-2007-03",
      "annee": 2007,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "Liseuse Kindle",
      "acteurs": [
        "Amazon"
      ],
      "lieu": "Seattle, États-Unis",
      "resume": "Une bibliothèque entière dans une liseuse à encre électronique.",
      "description": "Le Kindle utilise l'encre électronique, lisible au soleil et peu gourmande en énergie, et télécharge les livres sans fil. Il popularise le livre numérique.",
      "impact": "La lecture devient dématérialisée et transportable.",
      "tags": [
        "livre",
        "encre électronique"
      ]
    },
    {
      "id": "inv-2008-01",
      "annee": 2008,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "inventeur_independant",
      "titre": "Bitcoin et la blockchain",
      "acteurs": [
        "Satoshi Nakamoto (identité inconnue)"
      ],
      "lieu": "Inconnu",
      "resume": "Une monnaie numérique sans banque, inventée par un mystérieux inconnu.",
      "description": "En octobre 2008, une personne ou un groupe signant Satoshi Nakamoto publie un article décrivant une monnaie électronique pair-à-pair. Son identité n'a jamais été révélée.",
      "impact": "Invente la blockchain, un registre partagé et infalsifiable.",
      "tags": [
        "cryptomonnaie",
        "mystère"
      ]
    },
    {
      "id": "inv-2008-02",
      "annee": 2008,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "Android",
      "acteurs": [
        "Google",
        "Andy Rubin"
      ],
      "lieu": "Mountain View, États-Unis",
      "resume": "Un système mobile ouvert qui équipe aujourd'hui la majorité des smartphones.",
      "description": "Le premier téléphone Android (HTC Dream) sort en 2008. Le système, basé sur Linux et proposé aux fabricants, rend les smartphones accessibles à tous les budgets.",
      "impact": "Le smartphone se démocratise dans le monde entier.",
      "tags": [
        "mobile",
        "open source"
      ]
    },
    {
      "id": "inv-2008-03",
      "annee": 2008,
      "nature": "historique",
      "salle_id": "sciences",
      "origine": "collectif",
      "titre": "Démarrage du Grand collisionneur de hadrons (LHC)",
      "acteurs": [
        "CERN",
        "des milliers de scientifiques"
      ],
      "lieu": "Genève, frontière franco-suisse",
      "resume": "Un anneau de 27 km pour recréer les conditions du début de l'Univers.",
      "description": "Le plus grand accélérateur de particules du monde fait circuler ses premiers faisceaux en 2008. C'est une collaboration de plus de cent pays.",
      "impact": "Permettra la découverte du boson de Higgs en 2012.",
      "tags": [
        "physique",
        "CERN"
      ]
    },
    {
      "id": "inv-2009-01",
      "annee": 2009,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "WhatsApp",
      "acteurs": [
        "Jan Koum",
        "Brian Acton"
      ],
      "lieu": "Californie, États-Unis",
      "resume": "Des messages gratuits partout dans le monde via Internet.",
      "description": "Créée par deux anciens de Yahoo, l'application remplace les SMS payants par des messages Internet. Elle devient l'outil de communication principal de familles séparées par les frontières.",
      "impact": "Communiquer à l'international devient gratuit.",
      "tags": [
        "messagerie"
      ]
    },
    {
      "id": "inv-2009-02",
      "annee": 2009,
      "nature": "historique",
      "salle_id": "espace",
      "origine": "agence_spatiale",
      "titre": "Télescope spatial Kepler",
      "acteurs": [
        "NASA"
      ],
      "lieu": "Orbite autour du Soleil",
      "resume": "Le chasseur de planètes qui a montré qu'elles sont partout.",
      "description": "Lancé en 2009, Kepler observe en continu des milliers d'étoiles pour repérer la baisse de lumière quand une planète passe devant. Il en découvre plusieurs milliers.",
      "impact": "On sait désormais que la plupart des étoiles ont des planètes.",
      "tags": [
        "exoplanètes",
        "télescope"
      ]
    },
    {
      "id": "inv-2009-03",
      "annee": 2009,
      "nature": "historique",
      "salle_id": "planete",
      "origine": "inventeur_independant",
      "titre": "Solar Impulse, l'avion solaire",
      "acteurs": [
        "Bertrand Piccard",
        "André Borschberg"
      ],
      "lieu": "Suisse",
      "resume": "Deux aventuriers rêvent d'un avion qui vole jour et nuit au soleil.",
      "description": "Le premier prototype décolle fin 2009. Son successeur fera le tour du monde sans carburant en 2016. Un pari jugé fou au départ.",
      "impact": "Prouve le potentiel des énergies propres de façon spectaculaire.",
      "tags": [
        "solaire",
        "aviation",
        "aventure"
      ]
    },
    {
      "id": "inv-2010-01",
      "annee": 2010,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "iPad",
      "acteurs": [
        "Apple"
      ],
      "lieu": "Cupertino, États-Unis",
      "resume": "La tablette tactile grand public.",
      "description": "L'iPad installe la tablette comme nouvel objet entre le smartphone et l'ordinateur. Elle trouve vite sa place dans l'éducation, la santé et chez les personnes âgées.",
      "impact": "Un usage numérique plus simple et intuitif.",
      "tags": [
        "tablette",
        "Apple"
      ]
    },
    {
      "id": "inv-2010-02",
      "annee": 2010,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "Instagram",
      "acteurs": [
        "Kevin Systrom",
        "Mike Krieger"
      ],
      "lieu": "San Francisco, États-Unis",
      "resume": "Partager ses photos avec des filtres, depuis son téléphone.",
      "description": "Lancée en octobre 2010 par deux jeunes fondateurs, l'application atteint un million d'utilisateurs en quelques semaines. Elle fait de la photo mobile un langage universel.",
      "impact": "La photo devient un moyen de communication quotidien.",
      "tags": [
        "photo",
        "réseau social"
      ]
    },
    {
      "id": "inv-2010-03",
      "annee": 2010,
      "nature": "historique",
      "salle_id": "sante",
      "origine": "labo",
      "titre": "Première cellule à génome synthétique",
      "acteurs": [
        "Craig Venter",
        "J. Craig Venter Institute"
      ],
      "lieu": "États-Unis",
      "resume": "Un savant fabrique un génome de bactérie entièrement par ordinateur.",
      "description": "L'équipe de Craig Venter synthétise chimiquement le génome complet d'une bactérie et le transplante dans une cellule, qui se met à vivre et se diviser. Le génome contient même des « filigranes » codés, dont des citations.",
      "impact": "Naissance de la biologie de synthèse.",
      "tags": [
        "biologie de synthèse",
        "génome"
      ]
    },
    {
      "id": "inv-2011-01",
      "annee": 2011,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "IBM Watson gagne à Jeopardy!",
      "acteurs": [
        "IBM"
      ],
      "lieu": "États-Unis",
      "resume": "Une IA bat les champions d'un jeu télévisé de culture générale.",
      "description": "Watson comprend des questions en langage naturel, pleines de jeux de mots, et bat les deux meilleurs joueurs de l'histoire du jeu. C'est un tournant médiatique pour l'IA.",
      "impact": "Le grand public découvre une IA qui comprend le langage.",
      "tags": [
        "IA",
        "langage"
      ]
    },
    {
      "id": "inv-2011-02",
      "annee": 2011,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "Siri, l'assistant vocal",
      "acteurs": [
        "Apple",
        "SRI International"
      ],
      "lieu": "Californie, États-Unis",
      "resume": "On parle à son téléphone et il répond.",
      "description": "Issu d'un projet de recherche puis racheté par Apple, Siri arrive avec l'iPhone 4S. Il popularise les assistants vocaux, très utiles aussi pour les personnes malvoyantes.",
      "impact": "La voix devient une interface avec les machines.",
      "tags": [
        "assistant vocal",
        "accessibilité",
        "Apple"
      ]
    },
    {
      "id": "inv-2011-03",
      "annee": 2011,
      "nature": "historique",
      "salle_id": "atelier",
      "origine": "inventeur_independant",
      "titre": "Minecraft",
      "acteurs": [
        "Markus « Notch » Persson",
        "Mojang"
      ],
      "lieu": "Stockholm, Suède",
      "resume": "Un jeu de cubes créé par un développeur seul, devenu un outil éducatif mondial.",
      "description": "Commencé par un seul développeur et vendu en accès anticipé, Minecraft sort en version finale en 2011. Les joueurs y construisent tout, jusqu'à des ordinateurs fonctionnels ; les écoles l'utilisent pour enseigner.",
      "impact": "Montre la puissance de la créativité libre et du jeu pour apprendre.",
      "tags": [
        "jeu vidéo",
        "créativité",
        "éducation"
      ]
    },
    {
      "id": "inv-2012-01",
      "annee": 2012,
      "nature": "historique",
      "salle_id": "sante",
      "origine": "labo",
      "titre": "Les ciseaux génétiques CRISPR-Cas9",
      "acteurs": [
        "Emmanuelle Charpentier",
        "Jennifer Doudna"
      ],
      "lieu": "Suède / États-Unis",
      "resume": "Couper et corriger l'ADN avec précision, simplement et à faible coût.",
      "description": "En étudiant comment les bactéries se défendent contre les virus, les deux chercheuses transforment ce mécanisme en outil d'édition du génome. Prix Nobel de chimie 2020, dont une chercheuse française.",
      "impact": "Révolutionne la biologie et la médecine.",
      "tags": [
        "génétique",
        "Nobel",
        "France"
      ]
    },
    {
      "id": "inv-2012-02",
      "annee": 2012,
      "nature": "historique",
      "salle_id": "sciences",
      "origine": "collectif",
      "titre": "Découverte du boson de Higgs",
      "acteurs": [
        "CERN (expériences ATLAS et CMS)",
        "Peter Higgs",
        "François Englert"
      ],
      "lieu": "Genève",
      "resume": "La particule prédite il y a 50 ans est enfin observée.",
      "description": "Le LHC confirme l'existence de la particule qui explique pourquoi les autres ont une masse. Higgs et Englert, qui l'avaient prédite en 1964, reçoivent le Nobel de physique 2013.",
      "impact": "Complète le modèle standard de la physique.",
      "tags": [
        "physique",
        "CERN",
        "Nobel"
      ]
    },
    {
      "id": "inv-2012-03",
      "annee": 2012,
      "nature": "historique",
      "salle_id": "atelier",
      "origine": "collectif",
      "titre": "Raspberry Pi",
      "acteurs": [
        "Eben Upton",
        "Fondation Raspberry Pi"
      ],
      "lieu": "Cambridge, Royaume-Uni",
      "resume": "Un ordinateur complet de la taille d'une carte de crédit, pour quelques dizaines d'euros.",
      "description": "Conçu par des passionnés pour donner aux jeunes l'envie de programmer, il devient le cerveau de milliers de projets de bricoleurs, robots et stations météo.",
      "impact": "Démocratise l'apprentissage de l'informatique et l'électronique DIY.",
      "tags": [
        "maker",
        "éducation",
        "open hardware"
      ]
    },
    {
      "id": "inv-2013-01",
      "annee": 2013,
      "nature": "historique",
      "salle_id": "atelier",
      "origine": "inventeur_independant",
      "titre": "Oculus Rift, le casque de réalité virtuelle",
      "acteurs": [
        "Palmer Luckey"
      ],
      "lieu": "Californie, États-Unis",
      "resume": "Un adolescent bricole un casque VR dans son garage et relance toute une industrie.",
      "description": "Financé par une campagne participative, le kit de développement est livré en 2013. La réalité virtuelle, oubliée depuis les années 90, redevient crédible.",
      "impact": "Relance la réalité virtuelle grand public.",
      "tags": [
        "réalité virtuelle",
        "financement participatif"
      ]
    },
    {
      "id": "inv-2013-02",
      "annee": 2013,
      "nature": "historique",
      "salle_id": "planete",
      "origine": "labo",
      "titre": "Le premier steak cultivé en laboratoire",
      "acteurs": [
        "Mark Post"
      ],
      "lieu": "Maastricht, Pays-Bas",
      "resume": "Un hamburger fabriqué à partir de cellules, sans abattre d'animal.",
      "description": "Le chercheur Mark Post fait goûter en public un steak produit à partir de cellules souches de vache. Il a coûté une fortune, mais prouve que c'est possible.",
      "impact": "Lance la recherche sur la viande cultivée.",
      "tags": [
        "alimentation",
        "biotechnologie"
      ]
    },
    {
      "id": "inv-2013-03",
      "annee": 2013,
      "nature": "historique",
      "salle_id": "sante",
      "origine": "entreprise",
      "titre": "Cœur artificiel Carmat",
      "acteurs": [
        "Alain Carpentier",
        "Carmat"
      ],
      "lieu": "France",
      "resume": "Un cœur artificiel français implanté pour la première fois chez un patient.",
      "description": "Imaginé par le chirurgien Alain Carpentier, ce cœur bioprothétique est implanté pour la première fois fin 2013. Il cherche à imiter le vrai cœur pour les patients en attente de greffe.",
      "impact": "Une alternative au manque de donneurs.",
      "tags": [
        "cardiologie",
        "France"
      ]
    },
    {
      "id": "inv-2014-01",
      "annee": 2014,
      "nature": "historique",
      "salle_id": "espace",
      "origine": "agence_spatiale",
      "titre": "Rosetta et Philae se posent sur une comète",
      "acteurs": [
        "ESA",
        "CNES"
      ],
      "lieu": "Comète 67P/Tchourioumov-Guérassimenko",
      "resume": "Pour la première fois, un robot se pose sur une comète.",
      "description": "Après dix ans de voyage, la sonde européenne Rosetta largue le petit atterrisseur Philae sur une comète. Malgré des rebonds imprévus, il envoie des données inédites.",
      "impact": "Une première mondiale européenne.",
      "tags": [
        "comète",
        "Europe"
      ]
    },
    {
      "id": "inv-2014-02",
      "annee": 2014,
      "nature": "historique",
      "salle_id": "atelier",
      "origine": "concours_lepine",
      "titre": "Le distributeur de baguettes 24h/24 (Prix du Président, Lépine 2014)",
      "acteurs": [
        "Un inventeur et son frère"
      ],
      "lieu": "France",
      "resume": "Une machine qui cuit et vend des baguettes jour et nuit.",
      "description": "Lauréat du prix du Président de la République au Concours Lépine 2014, cet automate vend à toute heure des baguettes cuites à la demande. L'inventeur l'a breveté avec son frère.",
      "impact": "Le pain frais accessible partout, même la nuit.",
      "tags": [
        "Lépine",
        "alimentation",
        "France"
      ],
      "sources": [
        "https://www.webmanagercenter.com/2014/05/11/149934/le-concours-lepine-2014-recompense-des-entrepreneurs-et-exportateurs-dans-l-ame/"
      ]
    },
    {
      "id": "inv-2014-03",
      "annee": 2014,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "hasard_heureux",
      "titre": "Les réseaux antagonistes génératifs (GAN)",
      "acteurs": [
        "Ian Goodfellow"
      ],
      "lieu": "Montréal, Canada",
      "resume": "Une idée née lors d'une discussion entre amis : deux IA qui s'affrontent.",
      "description": "Selon la légende, Ian Goodfellow a l'idée après une discussion dans un bar et la code la nuit même. Une IA fabrique des images, l'autre essaie de repérer les fausses : elles progressent ensemble.",
      "impact": "Base de la génération d'images par IA.",
      "tags": [
        "IA générative",
        "hasard"
      ]
    },
    {
      "id": "inv-2015-01",
      "annee": 2015,
      "nature": "historique",
      "salle_id": "sciences",
      "origine": "collectif",
      "titre": "Première détection d'ondes gravitationnelles",
      "acteurs": [
        "LIGO",
        "Virgo"
      ],
      "lieu": "États-Unis",
      "resume": "On « entend » pour la première fois deux trous noirs fusionner.",
      "description": "Prédites par Einstein un siècle plus tôt, ces vibrations de l'espace-temps sont détectées en septembre 2015 (annoncé en 2016). Nobel de physique 2017.",
      "impact": "Une nouvelle façon d'observer l'Univers.",
      "tags": [
        "Einstein",
        "trous noirs",
        "Nobel"
      ]
    },
    {
      "id": "inv-2015-02",
      "annee": 2015,
      "nature": "historique",
      "salle_id": "espace",
      "origine": "entreprise",
      "titre": "Atterrissage d'un étage de fusée Falcon 9",
      "acteurs": [
        "SpaceX"
      ],
      "lieu": "Cap Canaveral, États-Unis",
      "resume": "Une fusée revient se poser debout après son lancement.",
      "description": "En décembre 2015, le premier étage d'une Falcon 9 se pose verticalement après avoir envoyé des satellites en orbite. Réutiliser les fusées devient réalité.",
      "impact": "Fait chuter le coût d'accès à l'espace.",
      "tags": [
        "fusée réutilisable"
      ]
    },
    {
      "id": "inv-2015-03",
      "annee": 2015,
      "nature": "historique",
      "salle_id": "sante",
      "origine": "entreprise",
      "titre": "Apple Watch",
      "acteurs": [
        "Apple"
      ],
      "lieu": "Cupertino, États-Unis",
      "resume": "La montre connectée qui surveille aussi la santé.",
      "description": "L'Apple Watch popularise la montre connectée. Ses capteurs (rythme cardiaque, puis électrocardiogramme et détection de chute) en font peu à peu un outil de santé.",
      "impact": "La santé suivie au quotidien, au poignet.",
      "tags": [
        "objet connecté",
        "Apple"
      ]
    },
    {
      "id": "inv-2016-01",
      "annee": 2016,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "AlphaGo bat le champion de go",
      "acteurs": [
        "DeepMind",
        "Demis Hassabis"
      ],
      "lieu": "Séoul, Corée du Sud",
      "resume": "Une IA bat Lee Sedol au jeu de go, réputé trop complexe pour les machines.",
      "description": "AlphaGo combine apprentissage profond et recherche d'arbres. Son fameux « coup 37 » surprend les experts : la machine invente une stratégie qu'aucun humain n'avait envisagée.",
      "impact": "Montre qu'une IA peut être créative dans un domaine complexe.",
      "tags": [
        "IA",
        "jeu"
      ]
    },
    {
      "id": "inv-2016-02",
      "annee": 2016,
      "nature": "historique",
      "salle_id": "atelier",
      "origine": "concours_lepine",
      "titre": "Application de suivi pour diabétiques (Prix du Président, Lépine 2016)",
      "acteurs": [
        "Benoit Mirambeau"
      ],
      "lieu": "France",
      "resume": "Un fils invente une application pour aider sa mère diabétique.",
      "description": "L'application intègre le protocole de traitement établi par le médecin : diététique, activité physique, glycémie. Elle remporte le prix du Président de la République au Concours Lépine 2016.",
      "impact": "Une invention née d'un besoin familial.",
      "tags": [
        "Lépine",
        "santé",
        "France"
      ],
      "sources": [
        "https://www.lequotidiendupharmacien.fr/services/evenements/une-application-pour-diabetiques-remporte-le-concours-lepine"
      ]
    },
    {
      "id": "inv-2016-03",
      "annee": 2016,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "Pokémon GO et la réalité augmentée grand public",
      "acteurs": [
        "Niantic"
      ],
      "lieu": "San Francisco, États-Unis",
      "resume": "Des millions de personnes sortent marcher pour jouer.",
      "description": "Le jeu superpose des créatures virtuelles au monde réel via la caméra et le GPS. Il fait découvrir la réalité augmentée à des millions de personnes.",
      "impact": "La réalité augmentée entre dans le quotidien.",
      "tags": [
        "réalité augmentée",
        "jeu"
      ]
    },
    {
      "id": "inv-2017-01",
      "annee": 2017,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "labo",
      "titre": "L'architecture Transformer (« Attention Is All You Need »)",
      "acteurs": [
        "Équipe de chercheurs de Google"
      ],
      "lieu": "États-Unis",
      "resume": "L'article scientifique qui a rendu possibles ChatGPT, Claude et les autres.",
      "description": "Huit chercheurs proposent une nouvelle architecture de réseau de neurones basée sur le mécanisme d'attention. Elle devient le socle de tous les grands modèles de langage.",
      "impact": "Fondation de l'IA générative moderne.",
      "tags": [
        "IA",
        "recherche"
      ]
    },
    {
      "id": "inv-2017-02",
      "annee": 2017,
      "nature": "historique",
      "salle_id": "sciences",
      "origine": "collectif",
      "titre": "Collision d'étoiles à neutrons observée",
      "acteurs": [
        "LIGO",
        "Virgo",
        "des dizaines d'observatoires"
      ],
      "lieu": "Galaxie NGC 4993",
      "resume": "On voit et on entend en même temps deux étoiles mortes fusionner.",
      "description": "L'événement est capté par les ondes gravitationnelles puis observé par des télescopes du monde entier. Il montre qu'une grande partie de l'or de l'Univers naît dans ces collisions.",
      "impact": "Naissance de l'astronomie « multi-messagers ».",
      "tags": [
        "astronomie",
        "or"
      ]
    },
    {
      "id": "inv-2017-03",
      "annee": 2017,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "Face ID, la reconnaissance faciale en 3D",
      "acteurs": [
        "Apple"
      ],
      "lieu": "Cupertino, États-Unis",
      "resume": "Le téléphone se déverrouille en reconnaissant votre visage en relief.",
      "description": "Avec l'iPhone X, Apple projette des milliers de points infrarouges pour cartographier le visage en 3D. La biométrie devient un geste banal.",
      "impact": "Sécurité biométrique grand public (et débats sur la vie privée).",
      "tags": [
        "biométrie",
        "Apple"
      ]
    },
    {
      "id": "inv-2018-01",
      "annee": 2018,
      "nature": "historique",
      "salle_id": "atelier",
      "origine": "concours_lepine",
      "titre": "MedPack (Prix du Président, Lépine 2018)",
      "acteurs": [
        "Samuel Mercier, infirmier urgentiste, Brigade de sapeurs-pompiers de Paris"
      ],
      "lieu": "Paris, France",
      "resume": "Un pompier urgentiste invente un sac d'intervention médicale.",
      "description": "Conçu par un urgentiste de la BSPP à partir de son expérience du terrain, le MedPack remporte le prix du Président de la République au Concours Lépine 2018. La ministre des Armées a salué une « nécessité », pas un gadget.",
      "impact": "Une invention de terrain, au service des secours.",
      "tags": [
        "Lépine",
        "secours",
        "France"
      ],
      "sources": [
        "https://www.connexionfrance.com/article/French-news/Paris-emergency-medic-pack-wins-2018-Concours-Lepine",
        "https://www.vidal.fr/actualites/22699-concours-lepine-2018-medpack-et-trois-autres-innovations-sante-au-tableau-d-honneur.html"
      ]
    },
    {
      "id": "inv-2018-02",
      "annee": 2018,
      "nature": "historique",
      "salle_id": "espace",
      "origine": "agence_spatiale",
      "titre": "Sonde solaire Parker",
      "acteurs": [
        "NASA"
      ],
      "lieu": "Orbite autour du Soleil",
      "resume": "L'objet humain le plus rapide, qui « touche » le Soleil.",
      "description": "Lancée en 2018, la sonde plonge dans la couronne solaire, protégée par un bouclier thermique. Elle étudie le vent solaire qui perturbe nos satellites.",
      "impact": "Mieux prévoir les tempêtes solaires.",
      "tags": [
        "Soleil",
        "record"
      ]
    },
    {
      "id": "inv-2018-03",
      "annee": 2018,
      "nature": "historique",
      "salle_id": "espace",
      "origine": "entreprise",
      "titre": "Premier vol de Falcon Heavy",
      "acteurs": [
        "SpaceX",
        "Elon Musk"
      ],
      "lieu": "Cap Canaveral, États-Unis",
      "resume": "Une fusée géante envoie… une voiture dans l'espace.",
      "description": "Pour son vol d'essai, la fusée emporte une voiture Tesla avec un mannequin en scaphandre. Les deux propulseurs latéraux reviennent se poser en même temps.",
      "impact": "Un vol spectaculaire qui popularise l'espace auprès du grand public.",
      "tags": [
        "fusée",
        "insolite"
      ]
    },
    {
      "id": "inv-2019-01",
      "annee": 2019,
      "nature": "historique",
      "salle_id": "sciences",
      "origine": "collectif",
      "titre": "Première image d'un trou noir",
      "acteurs": [
        "Event Horizon Telescope",
        "Katie Bouman et plus de 200 chercheurs"
      ],
      "lieu": "Galaxie M87",
      "resume": "Huit radiotélescopes reliés pour former un œil de la taille de la Terre.",
      "description": "En combinant des télescopes répartis sur la planète, la collaboration obtient l'image de l'ombre d'un trou noir. Les algorithmes de reconstruction d'image ont été essentiels.",
      "impact": "On voit enfin ce qu'on croyait invisible.",
      "tags": [
        "trou noir",
        "algorithmes"
      ]
    },
    {
      "id": "inv-2019-02",
      "annee": 2019,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "Processeur quantique Sycamore",
      "acteurs": [
        "Google"
      ],
      "lieu": "États-Unis",
      "resume": "Un ordinateur quantique réalise un calcul hors de portée des machines classiques.",
      "description": "Google annonce que sa puce de 53 qubits a résolu en quelques minutes un calcul spécialisé qui aurait pris des milliers d'années à un superordinateur (chiffre discuté par IBM).",
      "impact": "Première démonstration de l'« avantage quantique ».",
      "tags": [
        "quantique"
      ]
    },
    {
      "id": "inv-2019-03",
      "annee": 2019,
      "nature": "historique",
      "salle_id": "sante",
      "origine": "labo",
      "titre": "Exosquelette piloté par la pensée",
      "acteurs": [
        "Clinatec (CEA)",
        "Alim-Louis Benabid"
      ],
      "lieu": "Grenoble, France",
      "resume": "Un patient tétraplégique marche grâce à un exosquelette contrôlé par son cerveau.",
      "description": "Des implants captent l'activité cérébrale et la traduisent en commandes pour un exosquelette complet. Une avancée française publiée en 2019.",
      "impact": "Ouvre la voie à des interfaces cerveau-machine pour le handicap.",
      "tags": [
        "handicap",
        "interface cerveau-machine",
        "France"
      ]
    },
    {
      "id": "inv-2020-01",
      "annee": 2020,
      "nature": "historique",
      "salle_id": "sante",
      "origine": "labo",
      "titre": "Vaccins à ARN messager",
      "acteurs": [
        "Katalin Karikó",
        "Drew Weissman",
        "BioNTech",
        "Moderna"
      ],
      "lieu": "États-Unis / Allemagne",
      "resume": "Des vaccins contre le Covid-19 développés en moins d'un an.",
      "description": "Fruit de décennies de recherche longtemps ignorée, la technologie ARNm permet de concevoir un vaccin en quelques jours. Karikó et Weissman reçoivent le Nobel de médecine 2023.",
      "impact": "Des millions de vies sauvées et une nouvelle plateforme vaccinale.",
      "tags": [
        "vaccin",
        "pandémie",
        "Nobel"
      ]
    },
    {
      "id": "inv-2020-02",
      "annee": 2020,
      "nature": "historique",
      "salle_id": "sante",
      "origine": "entreprise",
      "titre": "AlphaFold 2",
      "acteurs": [
        "DeepMind",
        "Demis Hassabis",
        "John Jumper"
      ],
      "lieu": "Londres, Royaume-Uni",
      "resume": "Une IA prédit la forme 3D des protéines, un problème vieux de 50 ans.",
      "description": "AlphaFold 2 prédit la structure des protéines avec une précision proche de l'expérience. Les structures de centaines de millions de protéines sont publiées gratuitement. Nobel de chimie 2024.",
      "impact": "Accélère la recherche de médicaments.",
      "tags": [
        "IA",
        "biologie",
        "Nobel"
      ]
    },
    {
      "id": "inv-2020-03",
      "annee": 2020,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "Puce Apple M1",
      "acteurs": [
        "Apple"
      ],
      "lieu": "Cupertino, États-Unis",
      "resume": "Des ordinateurs portables puissants qui tiennent la journée sur batterie.",
      "description": "Apple remplace les processeurs Intel par sa propre puce ARM. Performances et autonomie font un bond.",
      "impact": "Montre que puissance et sobriété énergétique peuvent aller ensemble.",
      "tags": [
        "processeur",
        "Apple",
        "énergie"
      ]
    },
    {
      "id": "inv-2021-01",
      "annee": 2021,
      "nature": "historique",
      "salle_id": "espace",
      "origine": "agence_spatiale",
      "titre": "Télescope spatial James Webb",
      "acteurs": [
        "NASA",
        "ESA",
        "Agence spatiale canadienne"
      ],
      "lieu": "Point de Lagrange L2",
      "resume": "Le plus grand télescope spatial, lancé par une fusée Ariane 5.",
      "description": "Lancé le 25 décembre 2021 depuis Kourou, il observe en infrarouge les premières galaxies de l'Univers. Son miroir se déplie dans l'espace comme un origami.",
      "impact": "Remonte le temps jusqu'aux premières galaxies.",
      "tags": [
        "télescope",
        "Europe",
        "Ariane"
      ]
    },
    {
      "id": "inv-2021-02",
      "annee": 2021,
      "nature": "historique",
      "salle_id": "espace",
      "origine": "agence_spatiale",
      "titre": "Ingenuity, premier vol motorisé sur Mars",
      "acteurs": [
        "NASA JPL"
      ],
      "lieu": "Mars, cratère Jezero",
      "resume": "Un petit hélicoptère vole sur une autre planète.",
      "description": "Prévu pour 5 vols de démonstration, Ingenuity en réalise finalement 72 dans l'air très fin de Mars.",
      "impact": "Ouvre l'exploration aérienne d'autres mondes.",
      "tags": [
        "Mars",
        "drone"
      ]
    },
    {
      "id": "inv-2021-03",
      "annee": 2021,
      "nature": "historique",
      "salle_id": "atelier",
      "origine": "concours_lepine",
      "titre": "Jobstable (Prix du Président, Lépine 2021)",
      "acteurs": [
        "Omar Seck"
      ],
      "lieu": "France",
      "resume": "Une table basse qui devient un bureau de télétravail en 30 secondes.",
      "description": "Inventée en pleine période de télétravail, la Jobstable se transforme en poste de travail ergonomique. Elle remporte le prix du Président de la République au Concours Lépine 2021.",
      "impact": "Une réponse simple à un nouveau mode de vie.",
      "tags": [
        "Lépine",
        "télétravail",
        "ergonomie"
      ],
      "sources": [
        "https://www.connexionfrance.com/news/homeworking-coffee-table-wins-invention-contest-concours-lepine-2021/385562",
        "https://www.euronews.com/2021/11/05/this-foldaway-remote-workstation-just-won-the-top-prize-at-the-paris-concours-lepine"
      ]
    },
    {
      "id": "inv-2022-01",
      "annee": 2022,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "ChatGPT",
      "acteurs": [
        "OpenAI"
      ],
      "lieu": "San Francisco, États-Unis",
      "resume": "L'IA conversationnelle accessible à tous.",
      "description": "Lancé fin novembre 2022, ChatGPT atteint 100 millions d'utilisateurs en quelques semaines. Il fait entrer les grands modèles de langage dans la vie quotidienne.",
      "impact": "Le grand public découvre l'IA générative.",
      "tags": [
        "IA",
        "langage"
      ]
    },
    {
      "id": "inv-2022-02",
      "annee": 2022,
      "nature": "historique",
      "salle_id": "planete",
      "origine": "labo",
      "titre": "Gain net d'énergie par fusion nucléaire (ignition)",
      "acteurs": [
        "Lawrence Livermore National Laboratory (NIF)"
      ],
      "lieu": "Californie, États-Unis",
      "resume": "Pour la première fois, une réaction de fusion produit plus d'énergie que les lasers n'en apportent.",
      "description": "192 lasers compriment une minuscule capsule de combustible. La réaction dégage plus d'énergie que celle déposée sur la cible, une étape attendue depuis des décennies.",
      "impact": "Un pas vers une énergie abondante et bas carbone.",
      "tags": [
        "fusion",
        "énergie"
      ]
    },
    {
      "id": "inv-2022-03",
      "annee": 2022,
      "nature": "historique",
      "salle_id": "espace",
      "origine": "agence_spatiale",
      "titre": "Mission DART : dévier un astéroïde",
      "acteurs": [
        "NASA",
        "Johns Hopkins APL"
      ],
      "lieu": "Astéroïde Dimorphos",
      "resume": "L'humanité réussit à modifier la trajectoire d'un astéroïde.",
      "description": "La sonde DART percute volontairement le petit astéroïde Dimorphos et raccourcit son orbite. Première démonstration de défense planétaire.",
      "impact": "On sait désormais qu'on peut se protéger d'un astéroïde menaçant.",
      "tags": [
        "défense planétaire"
      ]
    },
    {
      "id": "inv-2023-01",
      "annee": 2023,
      "nature": "historique",
      "salle_id": "sante",
      "origine": "entreprise",
      "titre": "Premier traitement CRISPR autorisé (Casgevy)",
      "acteurs": [
        "Vertex",
        "CRISPR Therapeutics"
      ],
      "lieu": "Royaume-Uni puis États-Unis",
      "resume": "Onze ans après la découverte de CRISPR, un premier médicament l'utilise.",
      "description": "Autorisé fin 2023, Casgevy modifie les cellules du patient pour traiter la drépanocytose et la bêta-thalassémie, des maladies du sang héréditaires.",
      "impact": "L'édition génétique devient un vrai soin.",
      "tags": [
        "CRISPR",
        "génétique"
      ]
    },
    {
      "id": "inv-2023-02",
      "annee": 2023,
      "nature": "historique",
      "salle_id": "espace",
      "origine": "agence_spatiale",
      "titre": "Chandrayaan-3 au pôle Sud de la Lune",
      "acteurs": [
        "ISRO (agence spatiale indienne)"
      ],
      "lieu": "Lune",
      "resume": "L'Inde est la première à se poser près du pôle Sud lunaire.",
      "description": "Avec un budget modeste, l'Inde réussit son atterrissage là où d'autres avaient échoué. La région intéresse pour sa glace d'eau.",
      "impact": "L'exploration spatiale n'est plus réservée à quelques puissances.",
      "tags": [
        "Lune",
        "Inde"
      ]
    },
    {
      "id": "inv-2023-03",
      "annee": 2023,
      "nature": "historique",
      "salle_id": "sante",
      "origine": "labo",
      "titre": "Le « pont digital » cerveau – moelle épinière",
      "acteurs": [
        "EPFL",
        "CHUV",
        "Clinatec (CEA)",
        "Gert-Jan Oskam (patient)"
      ],
      "lieu": "Suisse / France",
      "resume": "Un homme paralysé remarche naturellement grâce à un pont numérique.",
      "description": "Des implants relient sans fil le cerveau à la moelle épinière sous la blessure. Le patient retrouve une marche contrôlée par sa pensée.",
      "impact": "Suite directe de l'exosquelette de 2019 : la recherche avance pas à pas.",
      "tags": [
        "handicap",
        "neurotechnologie",
        "France"
      ]
    },
    {
      "id": "inv-2024-01",
      "annee": 2024,
      "nature": "historique",
      "salle_id": "sante",
      "origine": "entreprise",
      "titre": "Premier implant cérébral Neuralink chez un humain",
      "acteurs": [
        "Neuralink",
        "Noland Arbaugh (patient)"
      ],
      "lieu": "États-Unis",
      "resume": "Un patient tétraplégique contrôle un ordinateur par la pensée.",
      "description": "Le premier patient implanté joue aux échecs et navigue sur Internet par la pensée. La technologie soulève aussi des questions éthiques.",
      "impact": "Les interfaces cerveau-machine sortent des laboratoires.",
      "tags": [
        "neurotechnologie",
        "éthique"
      ]
    },
    {
      "id": "inv-2024-02",
      "annee": 2024,
      "nature": "historique",
      "salle_id": "espace",
      "origine": "entreprise",
      "titre": "Une tour rattrape une fusée en vol",
      "acteurs": [
        "SpaceX"
      ],
      "lieu": "Texas, États-Unis",
      "resume": "Le propulseur géant de Starship est attrapé par les « baguettes » de sa tour.",
      "description": "En octobre 2024, le premier étage de la plus grande fusée du monde revient se faire saisir par deux bras mécaniques. Une manœuvre qui semblait de la science-fiction.",
      "impact": "Rapprocher les fusées d'avions réutilisables.",
      "tags": [
        "fusée",
        "insolite"
      ]
    },
    {
      "id": "inv-2024-03",
      "annee": 2024,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "Puce quantique Willow",
      "acteurs": [
        "Google Quantum AI"
      ],
      "lieu": "États-Unis",
      "resume": "Plus on ajoute de qubits, moins il y a d'erreurs : une première.",
      "description": "Willow montre une correction d'erreurs quantiques qui s'améliore avec la taille de la puce, un obstacle majeur vers l'ordinateur quantique utile.",
      "impact": "Une étape clé vers des ordinateurs quantiques fiables.",
      "tags": [
        "quantique"
      ]
    },
    {
      "id": "inv-2025-01",
      "annee": 2025,
      "nature": "historique",
      "salle_id": "numerique",
      "origine": "entreprise",
      "titre": "DeepSeek-R1, une IA de raisonnement ouverte",
      "acteurs": [
        "DeepSeek"
      ],
      "lieu": "Hangzhou, Chine",
      "resume": "Un modèle de raisonnement performant, publié en accès ouvert à moindre coût.",
      "description": "Début 2025, la startup chinoise publie un modèle capable de raisonner étape par étape, avec ses poids ouverts. Il relance le débat sur le coût et l'ouverture de l'IA.",
      "impact": "L'IA de pointe devient plus accessible.",
      "tags": [
        "IA",
        "open source"
      ]
    },
    {
      "id": "inv-2025-02",
      "annee": 2025,
      "nature": "historique",
      "salle_id": "sciences",
      "origine": "collectif",
      "titre": "Premières images de l'observatoire Vera C. Rubin",
      "acteurs": [
        "NSF",
        "Département de l'Énergie des États-Unis",
        "IN2P3 (France)"
      ],
      "lieu": "Cerro Pachón, Chili",
      "resume": "La plus grande caméra numérique du monde filme le ciel austral.",
      "description": "Avec sa caméra de plus de 3 milliards de pixels, l'observatoire va photographier tout le ciel visible tous les quelques jours pendant dix ans, une sorte de film de l'Univers.",
      "impact": "Des millions de nouveaux astéroïdes, galaxies et phénomènes à découvrir.",
      "tags": [
        "astronomie",
        "big data"
      ]
    },
    {
      "id": "inv-2025-03",
      "annee": 2025,
      "nature": "historique",
      "salle_id": "sante",
      "origine": "labo",
      "titre": "Première thérapie génique sur mesure pour un bébé",
      "acteurs": [
        "Children's Hospital of Philadelphia",
        "Penn Medicine",
        "KJ Muldoon (patient)"
      ],
      "lieu": "Philadelphie, États-Unis",
      "resume": "Un traitement d'édition génétique conçu pour un seul enfant, en quelques mois.",
      "description": "Pour soigner une maladie génétique rare, des médecins conçoivent une correction (édition de base) adaptée à la mutation unique d'un bébé. C'est le premier traitement CRISPR personnalisé.",
      "impact": "La médecine génétique sur mesure devient possible.",
      "tags": [
        "CRISPR",
        "maladie rare"
      ]
    },
    {
      "id": "inv-2026-01",
      "annee": 2026,
      "nature": "historique",
      "salle_id": "espace",
      "origine": "agence_spatiale",
      "titre": "Artemis II : des humains retournent autour de la Lune",
      "acteurs": [
        "NASA",
        "Agence spatiale canadienne",
        "Reid Wiseman",
        "Victor Glover",
        "Christina Koch",
        "Jeremy Hansen"
      ],
      "lieu": "Lune",
      "resume": "Quatre astronautes font le tour de la Lune, une première depuis 1972.",
      "description": "La capsule Orion « Integrity » fait le tour de la face cachée de la Lune sur une trajectoire de retour libre. L'équipage bat le record de distance de la Terre et revient le 10 avril 2026 après environ 10 jours.",
      "impact": "Prépare le retour de l'humain sur la Lune.",
      "tags": [
        "Lune",
        "record"
      ],
      "sources": [
        "https://www.boeing.com/features/2026/04/artemis-ii-crew-back-on-earth-after-historic-lunar-flyby",
        "https://www.space.com/space-exploration/artemis/artemis-2-astronauts-return-to-earth-ending-historic-moon-mission/amp/"
      ]
    },
    {
      "id": "inv-2026-02",
      "annee": 2026,
      "nature": "historique",
      "salle_id": "planete",
      "origine": "concours_lepine",
      "titre": "Mr Turbino (Grand Prix du Président, Lépine 2026)",
      "acteurs": [
        "Un ancien rugbyman professionnel originaire d'Argentine"
      ],
      "lieu": "France",
      "resume": "Un aspirateur sous-marin sans moteur qui ramasse les microplastiques.",
      "description": "Ce dispositif breveté utilise un vortex à basse pression, sans aspiration continue ni moteur, pour collecter déchets et microplastiques sans perturber la vie marine. Il remporte le Grand Prix et le prix INPI du 125e Concours Lépine.",
      "impact": "Nettoyer les océans en respectant leurs écosystèmes.",
      "tags": [
        "Lépine",
        "océans",
        "France"
      ],
      "sources": [
        "https://www.inpi.fr/a-la-une/concours-lepine-2026",
        "https://www.europe1.fr/node/933329"
      ]
    },
    {
      "id": "inv-2026-03",
      "annee": 2026,
      "nature": "historique",
      "salle_id": "atelier",
      "origine": "collectif",
      "titre": "La 20e Nuit de l'Info",
      "acteurs": [
        "Les Nuitudiants"
      ],
      "lieu": "Partout en France et ailleurs",
      "resume": "Une nuit, des milliers d'étudiants, et peut-être ce musée.",
      "description": "Le 3 décembre 2026, des équipes d'étudiants codent toute une nuit pour imaginer un musée des réussites de l'Humanité. Clin d'œil : vous êtes en train de le visiter.",
      "impact": "Easter egg : la dernière salle historique, c'est vous.",
      "tags": [
        "easter egg",
        "collectif"
      ]
    }
  ],
  "expositions": [
    {
      "id": "expo-permanente",
      "titre": "20 ans d'inventions (2006-2026)",
      "type": "permanente",
      "inventions": "toutes les inventions historiques"
    },
    {
      "id": "expo-lepine",
      "titre": "Fous d'inventions : le Concours Lépine",
      "type": "ephemere",
      "debut": "2026-12-03",
      "fin": "2026-12-31",
      "inventions": [
        "inv-2014-02",
        "inv-2016-02",
        "inv-2018-01",
        "inv-2021-03",
        "inv-2026-02"
      ]
    },
    {
      "id": "expo-apple",
      "titre": "Une pomme dans la poche",
      "type": "ephemere",
      "debut": "2026-12-03",
      "fin": "2027-01-15",
      "inventions": [
        "inv-2007-01",
        "inv-2010-01",
        "inv-2011-02",
        "inv-2015-03",
        "inv-2017-03",
        "inv-2020-03"
      ]
    }
  ],
  "parcours": [
    {
      "id": "parc-express",
      "titre": "Visite express : 10 inventions incontournables",
      "duree_min": 15,
      "public": "tous",
      "inventions": [
        "inv-2007-01",
        "inv-2008-01",
        "inv-2012-01",
        "inv-2014-01",
        "inv-2016-01",
        "inv-2019-01",
        "inv-2020-01",
        "inv-2021-01",
        "inv-2022-01",
        "inv-2026-01"
      ]
    },
    {
      "id": "parc-savants-fous",
      "titre": "Savants un peu fous et hasards heureux",
      "duree_min": 20,
      "public": "tous",
      "inventions": [
        "inv-2008-01",
        "inv-2009-03",
        "inv-2010-03",
        "inv-2013-01",
        "inv-2013-02",
        "inv-2014-03",
        "inv-2018-03",
        "inv-2024-02"
      ]
    },
    {
      "id": "parc-france",
      "titre": "Les réussites françaises",
      "duree_min": 15,
      "public": "tous",
      "inventions": [
        "inv-2012-01",
        "inv-2013-03",
        "inv-2014-01",
        "inv-2019-03",
        "inv-2023-03",
        "inv-2026-02"
      ]
    }
  ],
  "mcp_tools": [
    {
      "nom": "rechercher_inventions",
      "description": "Cherche des inventions par mot-clé, salle, année ou nature (historique ou anticipation).",
      "parametres": {
        "q": "string?",
        "salle_id": "string?",
        "annee_min": "int?",
        "annee_max": "int?",
        "nature": "historique|anticipation?"
      }
    },
    {
      "nom": "consulter_invention",
      "description": "Renvoie la fiche complète d'une invention.",
      "parametres": {
        "id": "string"
      }
    },
    {
      "nom": "lister_salles",
      "description": "Liste les salles du musée.",
      "parametres": {}
    },
    {
      "nom": "lister_expositions",
      "description": "Liste les expositions permanentes et éphémères.",
      "parametres": {}
    },
    {
      "nom": "lister_parcours",
      "description": "Liste les visites guidées et leurs inventions.",
      "parametres": {}
    },
    {
      "nom": "consulter_futur",
      "description": "Renvoie les époques 2027-2046, leurs crises, les cartes et les fins possibles (fiction).",
      "parametres": {
        "epoque_id": "string?"
      }
    },
    {
      "nom": "obtenir_fin_du_futur",
      "description": "Calcule laquelle des 3 fins de 2046 correspond à 4 cartes choisies, une par époque.",
      "parametres": {
        "choix": "string[4]"
      }
    }
  ],
  "futur": {
    "principe": "Après 2026, le musée passe au futur. À chaque époque, une crise survient et 3 cartes proposent une réponse. Le visiteur choisit la carte qu'il pense être celle qui a sauvé l'Humanité. À la fin, l'axe le plus choisi (tech, planete ou humain) donne l'une des 3 fins.",
    "regle_fin": "Compter les cartes choisies par axe sur les 4 époques. L'axe majoritaire donne la fin. En cas d'égalité, c'est la carte de l'époque 4 qui décide.",
    "nombre_de_fins": 3,
    "tronc_commun": [
      {
        "id": "fut-2027",
        "annee": 2027,
        "nature": "anticipation",
        "salle_id": "sante",
        "origine": "futur",
        "titre": "Les lunettes sous-titres",
        "resume": "Des lunettes qui sous-titrent en direct toutes les conversations.",
        "description": "Pour les personnes sourdes et malentendantes, chaque parole s'affiche dans le verre, traduite dans sa langue si besoin.",
        "tags": [
          "accessibilité",
          "traduction"
        ]
      },
      {
        "id": "fut-2028",
        "annee": 2028,
        "nature": "anticipation",
        "salle_id": "planete",
        "origine": "futur",
        "titre": "La batterie au sel",
        "resume": "Des batteries au sodium, sans lithium ni métaux rares.",
        "description": "Fabriquées à partir de sel abondant, elles équipent voitures et maisons et rendent le stockage d'énergie accessible partout.",
        "tags": [
          "énergie",
          "batterie"
        ]
      },
      {
        "id": "fut-2029",
        "annee": 2029,
        "nature": "anticipation",
        "salle_id": "sante",
        "origine": "futur",
        "titre": "Le vaccin grippe universel",
        "resume": "Un seul vaccin pour toutes les grippes, pour dix ans.",
        "description": "Il cible les parties du virus qui ne changent jamais. Fini le vaccin à refaire chaque hiver.",
        "tags": [
          "vaccin"
        ]
      },
      {
        "id": "fut-2030",
        "annee": 2030,
        "nature": "anticipation",
        "salle_id": "planete",
        "origine": "futur",
        "titre": "Les enzymes mange-plastique",
        "resume": "Des enzymes qui recyclent n'importe quel plastique à l'infini.",
        "description": "Découvertes par hasard dans une décharge puis améliorées par IA, elles redécomposent les plastiques en matière première neuve.",
        "tags": [
          "recyclage",
          "hasard heureux"
        ]
      },
      {
        "id": "fut-2031",
        "annee": 2031,
        "nature": "anticipation",
        "salle_id": "numerique",
        "origine": "futur",
        "titre": "Un tuteur IA pour chaque élève",
        "resume": "Une IA tutrice gratuite, patiente et adaptée à chacun.",
        "description": "Chaque enfant dispose d'un tuteur qui s'adapte à son rythme et à ses besoins (dyslexie, handicap), en appui des enseignants.",
        "tags": [
          "éducation",
          "IA"
        ]
      },
      {
        "id": "fut-2032",
        "annee": 2032,
        "nature": "anticipation",
        "salle_id": "espace",
        "origine": "futur",
        "titre": "La première base lunaire",
        "resume": "Des humains vivent un mois au pôle Sud de la Lune.",
        "description": "Dans la continuité d'Artemis II, des astronautes s'installent près de la glace d'eau du pôle Sud lunaire.",
        "tags": [
          "Lune"
        ]
      },
      {
        "id": "fut-2033",
        "annee": 2033,
        "nature": "anticipation",
        "salle_id": "sante",
        "origine": "futur",
        "titre": "La rétine artificielle",
        "resume": "Une puce qui rend la vue aux personnes aveugles.",
        "description": "Une rétine électronique implantée transmet les images au nerf optique.",
        "tags": [
          "vision",
          "accessibilité"
        ]
      },
      {
        "id": "fut-2034",
        "annee": 2034,
        "nature": "anticipation",
        "salle_id": "planete",
        "origine": "futur",
        "titre": "Le béton qui respire",
        "resume": "Un béton qui capte le CO2 au lieu d'en émettre.",
        "description": "Les nouveaux bâtiments absorbent du carbone pendant toute leur vie.",
        "tags": [
          "climat",
          "construction"
        ]
      },
      {
        "id": "fut-2035",
        "annee": 2035,
        "nature": "anticipation",
        "salle_id": "sciences",
        "origine": "futur",
        "titre": "Le premier médicament découvert par ordinateur quantique",
        "resume": "Un ordinateur quantique trouve une molécule contre une maladie rare.",
        "description": "Après Sycamore et Willow, les ordinateurs quantiques deviennent enfin utiles en simulant des molécules.",
        "tags": [
          "quantique",
          "santé"
        ]
      },
      {
        "id": "fut-2036",
        "annee": 2036,
        "nature": "anticipation",
        "salle_id": "planete",
        "origine": "futur",
        "titre": "Le dessalement solaire de poche",
        "resume": "Transformer l'eau de mer en eau potable avec le soleil, pour presque rien.",
        "description": "Des membranes bon marché permettent à chaque village côtier de produire son eau potable.",
        "tags": [
          "eau"
        ]
      },
      {
        "id": "fut-2037",
        "annee": 2037,
        "nature": "anticipation",
        "salle_id": "sante",
        "origine": "futur",
        "titre": "La moelle épinière réparée",
        "resume": "Une thérapie qui fait repousser les nerfs de la moelle épinière.",
        "description": "Après les exosquelettes et le pont digital, la paralysie devient réversible.",
        "tags": [
          "handicap"
        ]
      },
      {
        "id": "fut-2038",
        "annee": 2038,
        "nature": "anticipation",
        "salle_id": "planete",
        "origine": "futur",
        "titre": "Le long-courrier à hydrogène",
        "resume": "Un avion de ligne traverse l'Atlantique sans carburant fossile.",
        "description": "Solar Impulse avait montré la voie : l'hydrogène vert fait voler les premiers long-courriers propres.",
        "tags": [
          "aviation",
          "hydrogène"
        ]
      },
      {
        "id": "fut-2039",
        "annee": 2039,
        "nature": "anticipation",
        "salle_id": "sante",
        "origine": "futur",
        "titre": "Le cancer détecté par une prise de sang",
        "resume": "Une simple prise de sang détecte cinquante cancers très tôt.",
        "description": "L'IA lit des traces infimes d'ADN tumoral dans le sang, des années avant les symptômes.",
        "tags": [
          "cancer",
          "IA"
        ]
      },
      {
        "id": "fut-2040",
        "annee": 2040,
        "nature": "anticipation",
        "salle_id": "planete",
        "origine": "futur",
        "titre": "La fusion branchée au réseau",
        "resume": "La première centrale à fusion envoie son électricité au réseau.",
        "description": "Après l'ignition de 2022, l'énergie des étoiles devient enfin courant électrique.",
        "tags": [
          "fusion",
          "énergie"
        ]
      },
      {
        "id": "fut-2041",
        "annee": 2041,
        "nature": "anticipation",
        "salle_id": "planete",
        "origine": "futur",
        "titre": "Le retour des coraux",
        "resume": "Des coraux résistants à la chaleur repeuplent les récifs.",
        "description": "Des scientifiques et des plongeurs bénévoles replantent des coraux sélectionnés pour survivre aux mers plus chaudes.",
        "tags": [
          "océans",
          "biodiversité"
        ]
      },
      {
        "id": "fut-2042",
        "annee": 2042,
        "nature": "anticipation",
        "salle_id": "espace",
        "origine": "futur",
        "titre": "Des humains autour de Mars",
        "resume": "Un équipage international fait le tour de Mars.",
        "description": "Comme Artemis II avec la Lune, une mission habitée boucle autour de Mars avant un futur atterrissage.",
        "tags": [
          "Mars"
        ]
      },
      {
        "id": "fut-2043",
        "annee": 2043,
        "nature": "anticipation",
        "salle_id": "numerique",
        "origine": "futur",
        "titre": "Le réseau électrique auto-réparant",
        "resume": "Un réseau qui se reconfigure seul quand une partie tombe en panne.",
        "description": "Né après la tempête solaire de 2043, il isole les pannes en une seconde et rétablit le courant.",
        "tags": [
          "énergie",
          "résilience"
        ]
      },
      {
        "id": "fut-2044",
        "annee": 2044,
        "nature": "anticipation",
        "salle_id": "numerique",
        "origine": "futur",
        "titre": "Internet pour toute la planète",
        "resume": "Chaque être humain a accès à Internet, gratuitement.",
        "description": "Satellites et réseaux locaux connectent enfin les derniers milliards de personnes.",
        "tags": [
          "inclusion"
        ]
      },
      {
        "id": "fut-2045",
        "annee": 2045,
        "nature": "anticipation",
        "salle_id": "sante",
        "origine": "futur",
        "titre": "Bien vieillir",
        "resume": "Une thérapie qui retarde la fragilité liée à l'âge.",
        "description": "On ne vit pas forcément plus vieux, mais en bonne santé plus longtemps.",
        "tags": [
          "santé",
          "longévité"
        ]
      },
      {
        "id": "fut-2046",
        "annee": 2046,
        "nature": "anticipation",
        "salle_id": "atelier",
        "origine": "futur",
        "titre": "Le Musée des réussites de l'Humanité",
        "resume": "Le musée imaginé une nuit de 2026 par des étudiants.",
        "description": "Vingt ans après la 20e Nuit de l'Info, le musée existe vraiment. Easter egg : il vous attendait.",
        "tags": [
          "easter egg"
        ]
      }
    ],
    "epoques": [
      {
        "id": "epoque-1",
        "periode": "2027-2031",
        "crise": {
          "annee": 2029,
          "titre": "La Grande Panne",
          "texte": "Une cyberattaque mondiale coupe Internet pendant trois jours. Hôpitaux, banques et transports sont paralysés."
        },
        "question": "Comment l'Humanité s'est-elle relevée de la Grande Panne ?",
        "cartes": [
          {
            "id": "c1-tech",
            "axe": "tech",
            "titre": "L'Internet maillé auto-réparant",
            "nature": "anticipation",
            "resume": "Un réseau sans centre qui se répare tout seul.",
            "description": "Chaque appareil relaie les données de ses voisins. Plus aucune attaque ne peut tout couper d'un coup."
          },
          {
            "id": "c1-planete",
            "axe": "planete",
            "titre": "Les micro-réseaux de quartier",
            "nature": "anticipation",
            "resume": "Chaque quartier produit et partage sa propre énergie.",
            "description": "Panneaux solaires et batteries au sel rendent les quartiers autonomes même quand tout le reste s'arrête."
          },
          {
            "id": "c1-humain",
            "axe": "humain",
            "titre": "Les bibliothèques du savoir hors-ligne",
            "nature": "anticipation",
            "resume": "Le savoir essentiel copié partout, accessible sans Internet.",
            "description": "Des bénévoles créent des copies locales de Wikipédia, des cours et des guides de survie dans chaque mairie et école."
          }
        ]
      },
      {
        "id": "epoque-2",
        "periode": "2032-2036",
        "crise": {
          "annee": 2033,
          "titre": "L'été sans pluie",
          "texte": "Une sécheresse historique frappe l'Europe : rivières à sec, récoltes perdues."
        },
        "question": "Qu'est-ce qui a sauvé l'eau ?",
        "cartes": [
          {
            "id": "c2-tech",
            "axe": "tech",
            "titre": "L'irrigation pilotée par IA",
            "nature": "anticipation",
            "resume": "Chaque goutte arrive là où la plante en a besoin.",
            "description": "Des capteurs dans les champs et une IA réduisent de moitié l'eau utilisée par l'agriculture."
          },
          {
            "id": "c2-planete",
            "axe": "planete",
            "titre": "Les forêts-éponges",
            "nature": "anticipation",
            "resume": "Des zones humides restaurées qui retiennent l'eau comme une éponge.",
            "description": "On replante haies, forêts et marais. Le sol garde l'eau de l'hiver pour l'été."
          },
          {
            "id": "c2-humain",
            "axe": "humain",
            "titre": "Les communs de l'eau",
            "nature": "anticipation",
            "resume": "Les habitants décident ensemble du partage de l'eau.",
            "description": "Des assemblées locales répartissent l'eau entre agriculteurs, villes et nature, avec des règles décidées en commun."
          }
        ]
      },
      {
        "id": "epoque-3",
        "periode": "2037-2041",
        "crise": {
          "annee": 2038,
          "titre": "Le virus X",
          "texte": "Un nouveau virus apparaît. Le monde se prépare au pire."
        },
        "question": "Comment le virus X a-t-il été arrêté en 100 jours ?",
        "cartes": [
          {
            "id": "c3-tech",
            "axe": "tech",
            "titre": "Le vaccin conçu en 48 heures",
            "nature": "anticipation",
            "resume": "Une IA dessine le vaccin deux jours après la découverte du virus.",
            "description": "Héritière de l'ARN messager et d'AlphaFold, elle conçoit le vaccin et l'usine le produit dans la foulée."
          },
          {
            "id": "c3-planete",
            "axe": "planete",
            "titre": "Une seule santé",
            "nature": "anticipation",
            "resume": "Surveiller la santé des animaux et des forêts pour prévenir les épidémies.",
            "description": "Un réseau mondial surveille les écosystèmes et repère le virus chez l'animal avant qu'il ne se répande."
          },
          {
            "id": "c3-humain",
            "axe": "humain",
            "titre": "Les soignants de quartier",
            "nature": "anticipation",
            "resume": "Un million de citoyens formés aux premiers soins et au dépistage.",
            "description": "Comme les pompiers inventeurs du Concours Lépine, des volontaires formés font tenir les hôpitaux."
          }
        ]
      },
      {
        "id": "epoque-4",
        "periode": "2042-2046",
        "crise": {
          "annee": 2043,
          "titre": "La tempête solaire",
          "texte": "Une éruption solaire géante grille satellites et transformateurs sur un continent entier."
        },
        "question": "Quelle réponse a préparé le monde de 2046 ?",
        "cartes": [
          {
            "id": "c4-tech",
            "axe": "tech",
            "titre": "Le bouclier supraconducteur",
            "nature": "anticipation",
            "resume": "Un réseau électrique blindé contre les colères du Soleil.",
            "description": "Câbles supraconducteurs et alertes de la sonde Parker protègent le réseau mondial."
          },
          {
            "id": "c4-planete",
            "axe": "planete",
            "titre": "Les villes sobres",
            "nature": "anticipation",
            "resume": "Des villes qui consomment peu et fonctionnent même en panne.",
            "description": "Ventilation naturelle, low-tech, jardins : les villes deviennent robustes et agréables."
          },
          {
            "id": "c4-humain",
            "axe": "humain",
            "titre": "Un atelier Lépine dans chaque ville",
            "nature": "anticipation",
            "resume": "Chacun peut inventer, réparer et fabriquer près de chez soi.",
            "description": "Des fab labs ouverts à tous transforment chaque habitant en inventeur, comme au Concours Lépine."
          }
        ]
      }
    ],
    "fins": [
      {
        "id": "fin-tech",
        "axe": "tech",
        "titre": "2046 – L'Alliance Homme-Machine",
        "texte": "Les machines sont devenues des partenaires. Les IA soignent, enseignent et protègent, et les humains travaillent moins pour faire ce qu'ils aiment. Le musée rappelle une leçon : la technologie a réussi parce qu'elle est restée au service de tous.",
        "ambiance": "néons doux, sons électroniques"
      },
      {
        "id": "fin-planete",
        "axe": "planete",
        "titre": "2046 – La Planète réparée",
        "texte": "Les émissions de CO2 baissent enfin, les coraux et les forêts reviennent. L'Humanité vit plus sobrement mais mieux. Le musée rappelle une leçon : on a réparé la Terre en apprenant à vivre avec elle.",
        "ambiance": "vert, sons de nature"
      },
      {
        "id": "fin-humain",
        "axe": "humain",
        "titre": "2046 – Le Siècle des Communs",
        "texte": "Les crises ont rapproché les gens. Savoirs, eau et ateliers sont partagés, et chacun peut inventer. Le musée rappelle une leçon : les plus grandes inventions sont collectives.",
        "ambiance": "chaleureux, sons de foule"
      }
    ]
  }
}
```
