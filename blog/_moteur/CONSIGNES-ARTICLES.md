# Consignes pour rédiger un article du blog

> **MISE À JOUR DU 30 DÉCEMBRE 2026 (positionnement ePerformance Ads, obligatoire pour tous les nouveaux articles) :**
> - **Nom du produit :** écris toujours **« ePerformance Ads »**. Ne jamais écrire « ePerformance Academy », « Academy » ni « Meta Ads 360 ».
> - **Positionnement :** ePerformance Ads réunit des modules d’apprentissage et des outils dans un seul espace pour construire des publicités Meta rentables, avec un **accès gratuit à vie**. Ne jamais parler d’« essai gratuit », de « 42 min » / « 42 minutes » ni de « diagnostic gratuit ».
> - **Bouton d’appel à l’action (CTA) :** le libellé obligatoire est **« Créer des publicités rentables gratuitement »**, renvoyant directement vers la page d’atterrissage **`https://ads.eperformance.pro/`** (avec paramètres UTM posés automatiquement par `construire.py` depuis `reglages.json`). Ne jamais utiliser `https://academy.eperformance.pro/essai` ni `https://academy.eperformance.pro/meta-ads-360`.
> - **Garde-fou automatique :** `reglages.json` et `controles.py` bloquent désormais automatiquement toute mention de « ePerformance Academy », « essai gratuit », « 42 min » / « 42 minutes » et `academy.eperformance.pro`.

Mise à jour du 24 décembre 2026, décidée par K. Stéphane. Elle **remplace** les étapes 6, 7 et 8 et tout le §5 du document REF-2 « Blog & Automatisation Éditoriale ». Le reste (charte v5.1, ligne éditoriale, 10 contrôles, file d'attente, publication) ne change pas.

## 1. Ton périmètre : l'article, rien d'autre

- Tu rédiges l'article, sa couverture, ses illustrations et son image de partage. Tu passes les contrôles. Tu le mets en file d'attente. C'est fini.
- **Tu ne fabriques plus aucun contenu pour les réseaux** : ni texte Facebook, Instagram, LinkedIn, Snapchat, WhatsApp ou fiche Google, ni vidéo, ni carrousel, ni PDF. Ne crée pas de dossier `reseaux/` et ne modifie jamais ceux qui existent.
- Tu ne touches pas à `blog/_moteur/fabrique/` : une autre session y prépare les contenus réseaux à partir de tes articles.
- Tu ne modifies pas un article déjà en file ou déjà publié, sauf demande de K. Stéphane.
- À la fin, tu donnes la liste des articles mis en file (date, adresse, titre) et cette phrase : « Demande maintenant leurs contenus réseaux à Claude Code. »
- Mets tes articles en file **au moins quatre jours avant** leur date : c'est le temps de préparer leurs contenus.

## 2. Avant d'écrire

1. **Ouvre les cinq premiers vrais articles** sur la question, pas les pages d'aide de Meta. Note ce qu'ils disent tous, puis ce qu'aucun n'explique. Ton article existe pour ce deuxième point.
2. **Relève les questions exactes** : Search Console, « Autres questions posées », commentaires. Les titres de parties et la FAQ reprennent ces mots, pas les tiens.
3. **Vérifie chaque réglage à la source** : page officielle de Meta ouverte le jour même, ou écran réel. Écris la date : « vérifié le 12 janvier 2027 ».
4. **Écris en une phrase ce que le lecteur saura décider après sa lecture.** Si tu n'y arrives pas, le sujet n'est pas prêt.

## 3. Ce qui rend un article vraiment utile

- **Un seul exemple, du début à la fin.** Même boutique, mêmes montants en FCFA, posés au début et recalculés à la fin. Il porte l'étiquette « Exemple ». Jamais « exemple vécu », « constaté » ou « un client » si ce n'est pas un fait fourni par K. Stéphane.
- **Le calcul est montré**, ligne par ligne, pour que le lecteur le refasse avec ses chiffres.
- **Une règle de décision** en tableau : « si tu vois ceci, fais cela ». C'est ce qu'on enregistre et ce qu'on partage.
- **L'erreur que tout le monde répète**, et pourquoi elle semble logique.
- **Le cas où le conseil ne marche pas.** Une limite dite franchement vaut mieux qu'une promesse.
- **Un geste à faire aujourd'hui**, en dix minutes, sur un téléphone.
- **Longueur : 1 200 à 1 800 mots.** Les articles de décembre en font 600 à 750 : c'est trop court pour être la meilleure réponse. On allonge avec un exemple et une règle de plus, jamais avec du remplissage.
- Les outils interactifs complets et les modules pas à pas restent dans ePerformance Ads (limite D36).

## 4. Une langue que tout le monde comprend

Le lecteur vend en ligne, il est pressé, il lit sur un petit écran. Vouvoiement.

- Phrases de 15 à 19 mots en moyenne, une idée par phrase, trois phrases au plus par paragraphe.
- Le mot de tous les jours d'abord. « Budget » et non « enveloppe », « regrouper » et non « consolider », « faussé » et non « bruité ».
- Un terme technique est expliqué à sa première apparition, en quelques mots, entre parenthèses.
- Pas d'introduction. Le premier paragraphe répond. Le deuxième dit « sauf si… ».
- Chaque titre de partie est une question du lecteur ou une affirmation, jamais une étiquette.
- Varie les formes : l'un raconte, l'autre compare, un autre suit une liste de contrôle. Deux articles de suite n'ont pas le même plan.

## 5. Liens, images, recherche

- Trois liens au moins vers d'autres articles, placés là où le lecteur se pose la question suivante.
- Chaque affirmation sur Meta a son lien officiel juste à côté.
- Chaque image prouve ou montre quelque chose de précis. Le texte de remplacement décrit cette image, il ne répète pas le mot-clé.
- Un titre se juge ainsi : le lecteur sait ce qu'il gagne, et il ressent une tension (un montant, une contradiction, un piège).
- Un sujet déjà traité ne donne pas un nouvel article : on propose d'améliorer l'ancien.

## 6. L'ordre des contrôles

1. `python3 blog/_moteur/lisibilite.py blog/_sources/<slug>.md` : corrige chaque ligne « à revoir ». Une ligne gardée volontairement est expliquée dans ton rapport.
2. Relis l'article à voix haute. Une phrase qui se dit mal se réécrit.
3. `python3 blog/_moteur/a_paraitre.py blog/_sources/<slug>.md` : les 10 contrôles, puis la mise en file.
