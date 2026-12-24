# Écrire les contenus réseaux d'un article du blog

Pour un article, tu écris **un seul fichier** : `blog/_moteur/fabrique/contenus/<slug>.json`.
La fabrique en tire la vidéo verticale, l'image Facebook, le PDF LinkedIn et l'image de la fiche Google.

Tout se prépare **d'avance**, sur demande de K. Stéphane, dès que des articles entrent en file. Le jour de la publication, GitHub envoie des fichiers déjà prêts sur Telegram : aucun agent, aucun quota.

## Marche à suivre

1. `python3 blog/_moteur/fabrique/en_attente.py` : les articles à préparer. « Rien à préparer. » : arrête-toi là.
2. Pour chacun : `python3 blog/_moteur/fabrique/en_attente.py <slug>` donne son texte. Lis-le en entier.
3. Relis deux ou trois fichiers de `contenus/` : ce sont les modèles de ton, de rythme et de longueur. Choisis un univers de départ différent de ceux des trois derniers articles.
4. Écris le fichier, puis contrôle : `node blog/_moteur/fabrique/controler.mjs <slug>`. Corrige jusqu'à « Bon. ».
5. `PLAYWRIGHT=<chemin de playwright/index.mjs> python3 blog/_moteur/fabrique/livrer.py blog/_moteur/fabrique/contenus/<slug>.json` : fabrique tout et pose le paquet dans la file. Regarde la vidéo et les images avant d'aller plus loin.
6. TikTok est compris : `livrer.py` ajoute le carrousel plein écran et les textes du champ `tt`. Sans ce champ, le contenu est refusé.
7. Jours sans article (promos, anciens articles) : `node fabriquer.mjs <date>-<nom> <dossier>`, puis `tiktok.mjs`, puis pose le paquet dans `blog/_contenus-du-jour/<AAAA-MM-JJ>-<nom>/`. Il part tout seul la veille au soir.
8. `python3 blog/_moteur/essais_contenus.py` : tous les paquets en file doivent être complets.
9. Commit et envoi sur `main`. `ESSAI=1` : aucun message Telegram ne part.

## À qui on parle

Un commerçant, un vendeur ou un prestataire d'Afrique francophone qui paie des publicités Facebook et Instagram depuis son téléphone. Il est pressé. Il défile. Tutoiement partout, sauf la fiche Google (vouvoiement).

## Règles de fond

- Tout chiffre, toute règle Meta, tout cas vient de l'article. N'invente rien. Un cas chiffré porte l'étiquette « Exemple ».
- Jamais de témoignage inventé, ni « un client m'a dit », ni promesse de résultat.
- Une seule idée par contenu. La première scène arrête le pouce : une perte, une surprise ou une contradiction, en moins de 10 mots.
- Des mots de tous les jours. Pas de jargon sans l'expliquer.
- La fin demande un geste : enregistrer, envoyer à quelqu'un, répondre à une question facile.
- Interdits : tiret long, emoji, gras Markdown, lien wa.me, adresse de site dans la vidéo, nom d'un prestataire de paiement, les mots « leçon », « quiz », « élève », « école ».

## Forme du fichier

```json
{
 "titre": "…",
 "son": "afro | marche | tension | leger | nuit",
 "video": {"theme": "nuit", "scenes": [6 ou 7 scènes]},
 "image": {"theme": "papier", "f": "duel", "…": "une seule scène, comprise sans rien lire d'autre"},
 "google": {"theme": "or", "f": "mots", "…": "facultatif, si la scène de l'image se lit mal en largeur"},
 "pdf": {"titre": "titre du document, 100 caractères au plus", "theme": "nuit", "scenes": [10 à 12 scènes]},
 "ig": "légende Instagram et réel Facebook : 400 à 700 caractères, une question, 3 à 5 mots-dièse",
 "fb": "texte de l'image Facebook : une histoire courte, une question à la fin, sans lien",
 "li": "texte LinkedIn : 600 à 1 200 caractères, tutoiement, une question, 3 mots-dièse",
 "snap": "80 caractères au plus",
 "wa": "statut WhatsApp : une phrase qui donne envie d'ouvrir le lien, ajouté tout seul",
 "gg": "fiche Google : vouvoiement, 200 à 300 caractères, sans numéro de téléphone",
 "tt": {"v": "texte de la vidéo TikTok : commence par la question que les gens tapent dans la recherche, 4 mots-dièse", "t": "titre du carrousel, 90 caractères au plus", "c": "texte du carrousel, 4 mots-dièse"}
}
```

Univers : `or`, `nuit`, `papier`, `alerte`, `foret`, `wax`, `brut`, `console`, `ciel`. Alterne deux ou trois univers dans une même vidéo avec `"th"` sur une scène.

## Les scènes

Clés communes : `f` la forme, `k` petite étiquette, `t` titre (`*mot*` met en couleur), `n` phrase d'appui, `th` univers de la scène, `dur` durée en secondes.

| `f` | Sert à | Clés |
| --- | --- | --- |
| `mots` | une phrase forte | `t`, `c` : `geant`, `gros` ou `moyen` |
| `nombre` | un chiffre qui claque | `v` nombre, `u` unité, `t`, `n` |
| `part` | un pourcentage en 100 cases | `v`, `t` |
| `barres` | comparer 2 à 4 valeurs | `i` : `[["Avant",5500,"5 500 FCFA","ok"],["Après",9200,"9 200 FCFA","ko"]]` |
| `liste` | 3 à 5 points courts | `i` : `"+ à faire"`, `"- à éviter"`, `"# numéroté"` |
| `duel` | mauvais contre bon | `g` et `d` : `["Avant","3 pays"]` |
| `etapes` | 2 à 4 gestes dans l'ordre | `i` : `[["Geste","précision"],["Geste","précision"]]`, `de` numéro de départ |
| `courbe` | une évolution | `p` valeurs, `x` : `["Début","Fin"]`, `c` : `ok` ou `ko` |
| `jours` | un délai | `q` nombre de jours, `i` : `{"1":["x","Pause"],"4":["v","Ça repart"]}` |
| `tampon` | un refus ou un accord | `h` titre du papier, `s` mot du tampon, `o` : `true` si positif |
| `dialogue` | une conversation | `i` : `[["lui","…"],["toi","…"]]` |
| `feu` | une décision | `c` : `rouge`, `orange` ou `vert`, `t` |
| `ticket` | un calcul | `i` : `[["Prix","25 000"]]`, `r` : `["Reste","6 000","ok"]` |
| `partage` | un budget découpé | `v` parts, `q` colonnes, `l` texte d'une part |
| `portrait` | la photo de Stéphane | `t`, `n` ; une fois au plus par contenu, plutôt en ouverture |
| `fin` | l'appel à agir | `t`, `a` bouton, `ic` : `garder`, `envoyer` ou `lien` |

Rythme de la vidéo : 18 à 26 secondes, trois formes différentes au moins, jamais deux `liste` de suite, `fin` en dernier.
PDF : `portrait` ou `mots` en couverture, une idée par page, une page « à garder » avec les gestes, `fin` en dernier.

## Ordre et heures

`blog/_moteur/horaires.py` fixe l'ordre des envois Telegram et les heures conseillées. Le premier message donne toujours le plan du jour. Pour changer une heure, change ce seul fichier.
