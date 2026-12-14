# HARNESS · du document à la revue professionnelle

[Relecture interactive des essais](https://ix-world.github.io/Agentic-CICD-Orchestrator/) · [Cadre France / UE](docs-cadre-fr.md) · [Code](harness/)

Le *harness* est le programme qui encadre le travail des agents. Il décide quels textes peuvent entrer, construit leurs consignes, contrôle leurs réponses et garde des éléments vérifiables pour la personne qui reprend le dossier.

## 1. Délimiter les flux avant l’inférence

| Question | Mise en œuvre de l’exercice | Preuve à demander sur le terrain |
| --- | --- | --- |
| Quelle pièce entre dans le système ? | Deux extraits textuels inventés après une étape OCR simulée. Empreinte SHA-256 contrôlée. | Provenance, version de la pièce, qualité de lecture et habilitations. |
| Quels systèmes sont reliés ? | Aucun connecteur métier. Le [manifeste](harness/environment.json) décrit un hôpital et un service d’archivage imaginaires. | Cartographie des flux, comptes techniques, opérateurs, interfaces et accès distants. |
| Où s’effectue le calcul ? | Serveur llama.cpp sur la boucle locale du runner CPU GitHub. Les poids et le moteur sont téléchargés et vérifiés avant le démarrage. | Hébergement, traitements, transferts, sauvegardes et périmètre contractuel. |
| Que conserve-t-on ? | Pièces fictives publiques, identifiants de lignes, votes contraints, compteurs et durées. | Finalités, minimisation, habilitations, conservation et preuves de suppression. |
| Qui décide ? | Aucune action sur un système de soins, un contrat ou un dépôt. La revue est dévolue au professionnel. | Désignation du responsable, remontée des erreurs et procédure d’arrêt. |

L’inventaire est déclaratif. Le précontrôle compare les limites techniques configurées aux valeurs autorisées et vérifie que les fiches sont renseignées. Il ne valide ni le contenu factuel des déclarations, ni l’emplacement réel des machines, ni un certificat HDS. Aucun réseau d’établissement ou de cabinet n’est exploré.

## 2. Reconnaître la pièce et confronter les réponses

1. **Lecture.** Le premier appel reçoit les lignes numérotées et les thèmes à examiner. Il propose un type de pièce et une seule ligne par thème, ou une absence de citation.
2. **Critique.** Un autre appel au même modèle reçoit les lignes et les propositions du lecteur. Il peut les corriger. Les deux avis sont corrélés. Un accord entre eux peut reproduire une erreur.
3. **Contrôles fixes.** Le programme exige des identifiants connus, un type compatible avec la pièce attendue et des marqueurs dans le texte. Les vérifications de remise, de transmission et de périmètre HDS restent humaines. Le refus de laisser au responsable le choix du sort des copies déclenche un signalement propre à ce scénario.
4. **Décision.** Une panne, une réponse invalide ou un mauvais classement bloque la lecture assistée. Les repères fixes restent consultables. Même en cas de classement correct, le résultat demande une relecture. Le logiciel ne produit ni diagnostic, ni prescription, ni certification de conformité.

Les marqueurs sont des expressions littérales adaptées à ces deux extraits. Ils peuvent manquer des synonymes ou des erreurs d’OCR et ne comprennent pas la négation. Le contrôle de présence ne suffit jamais à établir l’exactitude d’une clause ou la pertinence d’une prise en charge.

## 3. Rejouer sans requête réseau

Avec Python 3.11 à 3.14, depuis la racine du dépôt.

```sh
python -m harness
python -m unittest discover -s tests -v
python -m harness.replay
```

Le précontrôle ne lance pas d’inférence. Le [générateur](harness/replay.py) reconstitue la vue à partir des réponses structurées et des mesures. Pour actualiser le rendu après une modification contrôlée, lancer `python -m harness.replay --write`, puis examiner les différences. La page HTML ne permet aucun téléversement et fonctionne hors ligne.

## 4. Exécuter le modèle en local

Le [workflow manuel](.github/workflows/harness.yml) documente les URL et empreintes exactes de [llama.cpp b13171](https://github.com/ggml-org/llama.cpp/releases/tag/b13171) et de [Qwen3 4B Q4_K_M](https://huggingface.co/Qwen/Qwen3-4B-GGUF/tree/bc640142c66e1fdd12af0bd68f40445458f3869b). Respecter les licences propres au moteur et au modèle. Ils ne sont pas redistribués dans ce dépôt.

Sur une machine équipée du même moteur et des mêmes poids vérifiés, démarrer le serveur depuis le répertoire du modèle.

```sh
llama-server -m Qwen3-4B-Q4_K_M.gguf --alias qwen3-4b-q4-k-m --host 127.0.0.1 --port 18089 --parallel 1 -c 4096 -t 4 --reasoning off --no-webui
```

Dans un autre terminal, sélectionner un exemple ou lancer les deux. Chaque commande ci-dessous est une option séparée.

```sh
python -m harness --case health --live
python -m harness --case law --live
python -m harness --live --summary
```

Une exécution complète fait au plus quatre requêtes, sans reprise automatique. Chaque agent dispose de 384 jetons de sortie au maximum, dans une fenêtre de 4 096 jetons. L’adaptateur impose un schéma JSON fermé et écarte les textes libres du journal. Un échec du premier appel interrompt la lecture de la pièce. Le paramètre `--live` suppose que le serveur local correspond bien au modèle configuré. Le workflow vérifie les empreintes des fichiers. Le client seul ne peut pas attester l’identité du processus local.

## 5. Lire le journal et les coûts

- Les coûts d’API sont de **0 USD** avec ce calcul local. Le temps CPU, l’énergie, le stockage et le travail de validation ne se déduisent pas de cette valeur.
- L’option `--hourly-usd` applique un tarif horaire choisi par l’utilisateur à la somme des durées des appels. Le résultat `compute_estimate_usd` est une estimation distincte de toute facture et reste nul au sens JSON (`null`) sans tarif. Le téléchargement et le chargement du modèle sont exclus.
- Les durées et jetons viennent de chaque appel. Une consommation inconnue reste inconnue. Les erreurs techniques, le mauvais classement et les désaccords sont distincts.
- La précision et le rappel portent sur les couples de rubrique et de ligne proposés à l’identique par les deux agents. Les absences de citation sont exclues des propositions positives. La [référence annotée](harness/review.py) comporte six couples en santé et huit en droit. Elle n’est pas donnée aux agents.
- Deux documents ne permettent aucune estimation de performance en production. La seconde consigne a été affinée après observation du premier essai. Il faut un jeu indépendant, une validation métier et un nouvel examen réglementaire avant toute extrapolation.

Le workflow de tests ordinaire ne sollicite aucun modèle. Les données réelles de santé ou couvertes par le secret professionnel sont exclues de ce projet, y compris dans les issues, les journaux et les demandes de contribution.
