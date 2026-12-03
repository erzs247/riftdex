# Photo → 3D (Meshy)

Photo → modèle 3D détaillé ou **low poly**, **texturé avec la photo**, puis bouton **Rig** (et animations).

## Lancer
1. Clé API Meshy (meshy.ai → Settings → API) :
   - Windows : `set MESHY_API_KEY=msy_...`   ·   Mac/Linux : `export MESHY_API_KEY=msy_...`
   - Sans clé : mode test, Meshy renvoie des modèles d'exemple (gratuit, pour essayer).
2. `python meshy_agent.py serve` → la page s'ouvre sur http://localhost:8765

Rien à installer à part Python 3.8+. La clé reste sur ton PC (la page passe par le petit serveur local).

## Dans la page
- **Photo** : glisser-déposer.
- **Modèle** : Détaillé ou Low poly (nombre de polygones), triangles ou quads, pose A/T pour le rig.
- **Texture** : depuis la photo (+ PBR, + précision en texte).
- **Refaire en low poly** : nouveau maillage avec moins de polygones.
- **Rigger le modèle** : squelette auto (personnages bipèdes), taille en mètres, animations de base incluses.
- **Ajouter l'animation** : numéro de la bibliothèque d'animations Meshy.
- Téléchargements GLB / FBX / OBJ / USDZ et historique.

## Agent Claude Code
`.claude/agents/photo-3d.md` : ouvre Claude Code dans ce dossier et dis « fais-moi un modèle low poly riggé de photo.jpg ».
Ligne de commande : `python meshy_agent.py -h`.
