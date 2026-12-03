# Atelier 3D — photo → modèle 3D → low poly → rig (gratuit)

Une seule page web, sans abonnement ni clé.

## Lancer
- **Windows** : double-clic sur `lancer-windows.bat` (il faut Python, gratuit sur python.org).
- **Mac** : double-clic sur `lancer-mac.command`.
- Sans Python : double-clic sur `index.html`. Ça marche dans la plupart des navigateurs.

## Ce que fait la page
1. **Photo → 3D** : la photo est envoyée à une IA open source qui tourne gratuitement sur Hugging Face.
   - *Hunyuan3D 2* (Tencent) : détaillé, texturé à partir de la photo.
   - *TRELLIS* (Microsoft) : texturé.
   - *TripoSR* (Stability) : rapide, couleurs simples.
   Gratuit, mais avec une file d'attente et un quota par jour. Avec un jeton Hugging Face gratuit (Réglages avancés), tu as plus de quota.
2. **Low poly** : réduit le nombre de triangles en gardant la texture. Tout se fait sur ton ordinateur, c'est instantané. Tu peux annuler.
3. **Rig** : squelette humanoïde, dino bipède avec queue, quadrupède, ou libre.
   Tu déplaces les os, tu en ajoutes ou en supprimes (avec la symétrie gauche/droite), puis « Calculer le rig » pose les poids tout seul.
   Ensuite tu cliques sur un os et tu le tournes pour tester.
4. **Télécharger** : `.glb` avec texture et rig (Blender, Unreal, Unity, Godot), ou `.obj`.

Tu peux aussi glisser ton propre `.glb` pour le réduire ou le rigger.
