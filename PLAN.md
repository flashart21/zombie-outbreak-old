# ZombieOutbreak : plan jusqu'au 4 décembre

Date limite : **vendredi 4 décembre 2026, 23h (heure du Maroc)**.

## Comment utiliser la spec avec Kiro

1. Créez un repo GitHub public (par exemple `zombie-outbreak`) et ouvrez-le dans Kiro.
2. Copiez le dossier `.kiro/` de ce dossier à la racine du repo. Ne le mettez **jamais** dans `.gitignore`, sinon vous êtes disqualifiés.
3. Dans Kiro, ouvrez `.kiro/specs/zombie-outbreak/tasks.md` et lancez les tâches **une par une** (bouton « Start task »).
4. Après chaque tâche, lisez le code généré et lancez `pytest`. Si vous ne comprenez pas une ligne, demandez à Kiro de l'expliquer avant de passer à la suite.
5. Ajoutez un hook Kiro qui lance `pytest` à chaque sauvegarde d'un fichier Python : le jury apprécie, et ça vous protège.
6. Notez au fur et à mesure ce que vous avez fait avec Kiro (spec, steering, hooks, prompts utiles). C'est pour le texte à rendre.

## Jour par jour

| Jour | Quoi | Tâches |
|---|---|---|
| **Mer 25** | Présenter l'idée au prof et au binôme. S'inscrire sur Devpost, créer l'équipe, demander les crédits Kiro (vérification d'identité). Créer le repo. | 1 |
| **Jeu 26** | Dessiner le campus sur papier (15 à 20 bâtiments et leurs chemins), puis écrire `campus.json`. | 2 |
| **Ven 27** | Cœur de la simulation et ses tests. C'est la partie la plus importante à comprendre. | 3 |
| **Sam 28** | Événements aléatoires. | 4 |
| **Dim 29** | Conseil (centralité) et comparaison des stratégies. | 5 |
| **Lun 30** | Interface Streamlit qui fonctionne (même moche). | 6.1 à 6.4 |
| **Mar 1** | Conseil et comparaison dans l'interface. **Dernier jour pour demander les crédits Kiro.** | 6.5 |
| **Mer 2** | Design « zombie », mise en ligne sur Streamlit Community Cloud. | 7, 8.2 |
| **Jeu 3** | README en anglais, texte sur l'usage de Kiro, vidéo de moins de 3 min. | 8.1, 8.3 |
| **Ven 4** | Vérifications et soumission sur Devpost **avant 23h**. | 8.4 |

## Partage du travail en binôme

- **Personne A** : simulation et événements (tâches 3 et 4).
- **Personne B** : campus, stratégie et interface (tâches 2, 5 et 6).
- Ensemble : design, README, vidéo.

## Si vous êtes en retard

Supprimez dans cet ordre : les événements aléatoires, puis la comparaison des stratégies. Le minimum présentable, c'est le campus, la propagation tour par tour, la quarantaine et le bouton « Conseil ».
