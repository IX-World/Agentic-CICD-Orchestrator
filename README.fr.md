# Agentic CI/CD Orchestrator · V2

**[Ouvrir la démonstration](https://ix-world.github.io/Agentic-CICD-Orchestrator/)** · [English](README.md) · [Guide du HARNESS](HARNESS.md) · [Grille de revue France / UE](docs-cadre-fr.md)

**Deux agents peuvent citer la même ligne et se tromper ensemble.** Dans l’onglet Droit, ouvrez le point **DPA-F**. Les deux agents proposent la ligne L08 pour justifier l’assistance aux obligations des articles 32 à 36. La ligne traite de la conservation des copies. Le programme demande une vérification. Le point **DPA-G** montre pourquoi ce passage pose une autre question à l’avocat.

La V2 travaille sur deux extraits fictifs déjà transcrits. L’écran rejoue de véritables appels LLM sur processeur. Il ne reçoit aucun fichier. Les dossiers médicaux, pièces de clients et informations internes sont exclus.

## Deux parcours professionnels

| Destinataire | Pièce | Point à vérifier |
| --- | --- | --- |
| Médecin hospitalier | [Lettre de liaison](harness/cases/health.json) | Un résultat est annoncé. Le suivi et son responsable restent à confirmer. |
| Avocat et délégué à la protection des données | [Accord de sous-traitance](harness/cases/law.json) | Une clause impose la conservation de toutes les copies pendant dix ans. Examiner les autres pièces et les obligations applicables. |

L’[inventaire fictif](harness/environment.json) présente les flux, accès et questions d’hébergement à documenter. Le HARNESS vérifie le périmètre et l’empreinte des pièces avant l’inférence. Un agent lecteur propose un classement et des citations. Un agent critique relit le document en connaissant ces propositions. Les deux utilisent le même modèle.

Le moteur de règles confronte ensuite les citations à des marqueurs du texte. Il bloque la lecture assistée en cas d’erreur technique ou de mauvais classement. Un passage repéré reste à examiner. Aucune prescription, décision de soins, signature ou attestation de conformité n’est produite.

## Comparer les essais

| Essai | Pièce | Classement | Citations correctes / proposées | Retrouvées / attendues | Latence cumulée |
| --- | --- | --- | ---: | ---: | ---: |
| [01 · Qwen3 1,7B](https://github.com/IX-World/Agentic-CICD-Orchestrator/actions/runs/49277188674) | Lettre | Reconnu | 6/7 | 6/6 | 37,33 s |
| 01 | Contrat | Bloqué | 6/9 | 6/8 | 45,55 s |
| [02 · Qwen3 4B](https://github.com/IX-World/Agentic-CICD-Orchestrator/actions/runs/49319091303) | Lettre | Reconnu | 6/6 | 6/6 | 61,15 s |
| 02 | Contrat | Reconnu | 8/9 | 8/8 | 64,38 s |

Les deux agents ont confondu le contrat avec une lettre de sortie au premier essai. Le programme a bloqué le dossier. Au second essai, le modèle et les consignes ont tous deux changé. Les résultats décrivent seulement ces deux exemples de développement. Les mesures de citation comptent les propositions communes des deux agents avant application des règles, y compris si le classement est rejeté.

Les huit appels ont généré **0 USD de frais d’API**. Les durées excluent le chargement du modèle. Chaque journal contient la consommation en jetons, les temps de réponse et les erreurs. Le [guide technique](HARNESS.md) détaille les limites et l’estimation facultative du coût de calcul.

## Vérifier la démo hors ligne

Avec Python 3.11 à 3.14 depuis la racine du dépôt.

```sh
python -m harness
python -m unittest discover -s tests -v
python -m harness.replay
```

Ces commandes ne lancent aucun modèle. Les [tests automatisés](.github/workflows/ci.yml) contrôlent également la V1. Pour une nouvelle inférence, le [workflow manuel](.github/workflows/harness.yml) vérifie les empreintes des fichiers puis exécute Qwen sur la machine de calcul sans clé d’API.

[Revoir la V1](https://ix-world.github.io/Agentic-CICD-Orchestrator/v1.html) · [Documentation V1](V1.fr.md) · [Licence MIT du code](LICENSE) · Idriss Saadallah
