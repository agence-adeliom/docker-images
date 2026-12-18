# Matrice de versions actuellement supportées

⚠️ Ce fichier est un instantané — **toujours revérifier dans les fichiers sources cités** avant de s'y fier, il peut se périmer dès le prochain bump.

## PHP

| Variante | Versions dans `php/versions.json` (CI) | Versions dans le `Makefile` racine |
|---|---|---|
| `cli`, `fpm` (job `base`) | 8.2, 8.3, 8.4, 8.5 | 8.1, 8.2, 8.3, 8.4, 8.5 (8.1 en plus, local seulement) |
| `apache` | 8.2, 8.3, 8.4, 8.5 | 8.2, 8.3, 8.4 (pas de cible `php-apache@8.5` hors mode debug) |
| `nginx` | 8.2, 8.3, 8.4, 8.5 | 8.2, 8.3, 8.4 (pas de cible `php-nginx@8.5` hors mode debug) |
| `caddy` | 8.2, 8.3, 8.4, 8.5 | 8.2, 8.3, 8.4, 8.5 |
| `frankenphp` | 8.2, 8.3, 8.4, 8.5 | 8.2, 8.3 seulement (pas de cible `php-frankenphp@8.4`/`8.5` hors mode debug) |
| `*-wkhtmltopdf` | même matrice que le variant de base, sauf si `skip_wkhtmltopdf: true` | — |
| Toutes variantes, mode debug | — | cibles `php-<variant>@8.5-debug` disponibles pour apache/nginx/caddy/frankenphp même quand la cible normale 8.5 n'existe pas |

⚠️ **Incohérence connue** : le `Makefile` racine n'expose pas de cible directe pour builder `apache`/`nginx`/`frankenphp` en 8.5 (ou `frankenphp` en 8.4) alors que la CI les construit et les publie bien. Pour builder ces combinaisons en local il faut passer par `cd php && make <variant>@<version>` (le `php/Makefile` sous-jacent, lui, n'a pas cette limite) plutôt que par les raccourcis `php-<variant>@<version>` du Makefile racine. À harmoniser lors d'une revue trimestrielle plutôt que de supposer que les deux Makefiles et la CI sont synchronisés.

### Patch exact (`php/versions.json`)

`php/versions.json` associe chaque version mineure à son patch exact, par exemple `"8.4": { "php": "8.4.29", "frankenphp": "8.4.29" }`. État au 2026-12-18 : 8.2.37, 8.3.38, 8.4.29, 8.5.14 (release de sécurité du 2026-12-17).

- `php/Dockerfile.cli`, `php/Dockerfile.fpm` et `php/Dockerfile.frankenphp` tirent `php:${PHP_PATCH}-*-alpine` et `dunglas/frankenphp:php${PHP_PATCH}`. Les autres variantes héritent de ces trois images.
- La clé `frankenphp` est séparée : FrankenPHP peut suivre dans une 2e release si son image sort après `php` alpine.
- Une montée de version PHP se fait en modifiant ce fichier, puis en publiant une release. Relancer le job sans changement ne récupère que les correctifs de l'OS republiés sous le même tag.
- Le test CI de chaque job vérifie que `php -v` affiche exactement ce patch.
- Choix du patch exact plutôt que du digest (décision du 2026-12-18) : un digest imposerait 12 empreintes à maintenir et un commit à chaque correctif Alpine.

Sources de vérité : `php/versions.json` pour les versions publiées par la CI (`build_php.yml` lit ce fichier dans son job `versions`) et pour `php/Makefile` ; `Makefile` racine pour les raccourcis locaux.

## Redis

Versions : 6.2, 7.0, 7.2, 7.4, 8.0, 8.2, 8.4, 8.6, 8.8, 8.10, 8.12. La liste fait foi dans `redis/versions.json`, lu par `build_redis.yml` et par les Makefiles (`make redis@X.Y` à la racine, `make X.Y` dans `redis/`). Le tag `latest` et les tags majeurs (`6`, `7`, `8`) pointent sur la plus haute version de la liste, globale ou du majeur ; seul le job de cette version les pousse. Détection de nouvelles versions mineures automatisée par `.github/scripts/update_redis_versions.py` (cron `check_redis_versions.yml`), qui modifie `redis/versions.json` et ouvre une PR. La liste n'est pas dans le workflow lui-même, car le `GITHUB_TOKEN` n'a pas le droit de pousser dans `.github/workflows/`.

## Composants embarqués dans les images PHP

| Composant | Où | Version au 2026-09-19 |
|---|---|---|
| Caddy | `php/Dockerfile.caddy`, `php/Dockerfile.caddy-wkhtmltopdf` (`ARG CADDY_VERSION`) | 2.11.4 |
| Go (toolchain de build de Caddy) | même fichiers, stage `caddy-builder` (`FROM golang:1.26-alpine`) | 1.26 (tag Alpine, patch géré par Docker Hub) |
| `golang.org/x/crypto` (forcé via `--replace` xcaddy) | idem | v0.56.0 |
| `google.golang.org/grpc` (forcé via `--replace` xcaddy) | idem | v1.83.2 (bumpé le 2026-09-19 pour CVE-2026-84445, remplace v1.83.1 lui-même vulnérable) |
| FrankenPHP | `php/Dockerfile.frankenphp` (`FROM dunglas/frankenphp:php${PHP_VERSION}`) | suit le tag officiel `dunglas/frankenphp`, pas de version pinnée séparément dans ce repo |
| wkhtmltopdf (variante FrankenPHP) | `php/Dockerfile.frankenphp-wkhtmltopdf` (`ARG WKHTMLTOX_VERSION`) | 0.12.6.1-3 |
| wkhtmltopdf (variantes Alpine `*-wkhtmltopdf`) | `php/Dockerfile.fpm-wkhtmltopdf`, `cli-wkhtmltopdf` | voir le `Dockerfile` correspondant, paquet installé via gestionnaire Alpine — vérifier au moment du besoin |

Les `--replace` xcaddy sont une dette volontaire et temporaire (voir `cve-workflow.md` section 5) : dès que Caddy publie une version dont le `go.mod` intègre nativement ces versions de dépendances, les retirer plutôt que de les laisser trainer indéfiniment.
