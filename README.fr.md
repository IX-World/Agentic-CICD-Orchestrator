# Agentic CI/CD Orchestrator

**[Explorer les trois scénarios](https://ix-world.github.io/Agentic-CICD-Orchestrator/)** · [English](README.md) · [Exécutions GitHub Actions](https://github.com/IX-World/Agentic-CICD-Orchestrator/actions/workflows/ci.yml)

Une modification censée nettoyer les espaces transforme **Café noir** en **Cafe noir**. Comment repérer la règle qui a supprimé l’accent et proposer une correction vérifiable ?

Ce démonstrateur Python coordonne trois agents locaux déterministes. Il utilise des exemples synthétiques et la bibliothèque standard, sans appel à un modèle, clé d’API ou dépendance à installer.

| Cas | Premier essai | Dernier essai | Décision |
| --- | ---: | ---: | --- |
| [Correction](examples/repair.json) | 2/4 | 4/4 | Retirer `strip_accents` et soumettre la proposition à une personne |
| [Réussite immédiate](examples/clean.json) | 4/4 | 4/4 | Demander une revue dès le premier essai |
| [Blocage](examples/blocked.json) | 2/3 | 2/3 | Préserver la casse contredit un exemple qui impose des minuscules |

## Essai local

Avec Python 3.11 à 3.14, exécutez les commandes suivantes.

```sh
git clone https://github.com/IX-World/Agentic-CICD-Orchestrator.git
cd Agentic-CICD-Orchestrator
python -m orchestrator examples/repair.json
python -m orchestrator examples/clean.json --json
python -m unittest discover -s tests -v
```

Pour observer l’effet du nombre d’essais, lancez `python -m orchestrator examples/repair.json --budget 1`. Le programme s’arrête avant la correction. Par défaut, il réalise au plus deux essais. Le code de sortie vaut 0 si le résultat peut être relu, 1 si la proposition reste bloquée et 2 si l’entrée est invalide.

## Fonctionnement

L’[orchestrateur](orchestrator/engine.py) soumet la même proposition aux trois [agents](orchestrator/agents.py) en parallèle.

- **Tests** compare les résultats aux sorties attendues.
- **Qualité** vérifie la préservation des accents et de la casse selon les consignes, puis contrôle qu’un second passage laisse les exemples inchangés.
- **Documentation** vérifie que chaque opération figure dans la liste documentée.

Le planificateur évalue une modification à la fois. Il peut retirer une opération, en insérer une documentée ou permuter deux étapes voisines. Il réduit en priorité les problèmes de qualité et de documentation, puis les erreurs sur les exemples. Il conserve les consignes et les résultats attendus. La recherche peut manquer une solution qui demande plusieurs modifications simultanées.

Les résultats portent uniquement sur les exemples fournis. Le programme transmet sa proposition à la personne chargée de la revue. Il ne dispose d’aucune fonction de fusion ou de déploiement.

## Reproduire les résultats

Le [format JSON](README.md#try-a-different-contract) décrit les règles que les agents peuvent évaluer. Les traces contiennent des extraits de texte. Utilisez des données synthétiques.

La commande `python -m orchestrator.demo` compare le rapport interactif aux trois exécutions. Après une modification volontaire des exemples, utilisez `python -m orchestrator.demo --write` et vérifiez les différences. Le fichier [docs/index.html](docs/index.html) fonctionne aussi hors ligne. La CI mesure la durée de chaque scénario et vérifie que le cas contradictoire reste bloqué.

[Licence MIT](LICENSE) · Idriss Saadallah
