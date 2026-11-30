# Refonte + automatisation des candidatures mentor Liora

> Plan d'optimisation du code et de l'automatisation. Rédigé le 2026-11-30, avant implémentation.

## Contexte

[AutoFill.py](../AutoFill.py) est un script plat de 202 lignes qui poste des candidatures mentor sur un Google Form Liora. Trois problèmes bloquent l'objectif final (« candidater régulièrement / dès l'ajout d'une promo ») :

1. **Les valeurs du form sont codées en dur et jamais validées.** Les 9 `entry.*` et tous les libellés d'options (`"FEV27"`, `"Bootcamp & Continu - Full-time & Part-time"`, `"FR or EN"`) sont des littéraux. Le diff non commité ([AutoFill.py:81](../AutoFill.py#L81), `FEB27`→`FEV27`, `APR27`→`AVR27`, `MAY27`→`MAI27`) montre que Liora renomme les options : le script casse silencieusement et il faut le réparer à la main.
2. **Aucun état.** « Déjà envoyé » est encodé en dur dans une list comprehension ([AutoFill.py:96](../AutoFill.py#L96), `[p for p in promos if p not in ["NOV26","DEC26","JAN27"]]`), uniquement pour DE. Impossible de relancer sans tout re-envoyer → non automatisable.
3. **Aucune automatisation**, et 7 blocs `if send_X:` copiés-collés ([AutoFill.py:94-202](../AutoFill.py#L94-L202)) rendent chaque ajout de cursus manuel.

**Résultat visé :** un job planifié tous les 2 mois qui lit le form en direct, détecte les nouveaux mois/cursus, n'envoie que ce qui n'a jamais été envoyé, et prévient en cas de changement de structure.

## Ce que j'ai vérifié sur le form en direct

Le form est public et expose toute sa structure dans `FB_PUBLIC_LOAD_DATA_` (GET sur `/viewform`, HTTP 200, 131 Ko). Les 8 questions réelles :

| entry | question | type | options |
|---|---|---|---|
| `entry.23904865` | Nom - Name | texte | — |
| `entry.1277129807` | Mois - Month | **checkbox (multi)** | NOV26 … JUN27 (8) |
| `entry.1677673843` | Cursus | radio | DS, DA, DE, MLOps, DevOps, PBNC, Prompt, **Mémoire** |
| `entry.615985793` | Repli DS | radio | Oui - Yes / Non - No / Je n'encadre pas de DS |
| `entry.1027757300` | Format | radio | Bootcamp / Continu / Bootcamp & Continu |
| `entry.555479852` | Langue | radio | FR uniquement / EN only / FR or EN |
| `entry.1480848492` | Sujet de projet | texte libre | — |
| `entry.1770104696` | Remarque | texte libre (optionnel) | — |

Deux conséquences directes :
- **Le champ Mois est multi-sélection**, pas un choix unique. On peut cocher plusieurs mois en une soumission (clé répétée dans le POST) → 1 ligne au lieu de N.
- **La découverte de schéma est gratuite et sans auth** → c'est la brique qui rend tout le reste fiable.

Bugs confirmés au passage : `send_memoire = True` ([AutoFill.py:79](../AutoFill.py#L79)) n'est **jamais utilisé** (aucune candidature Mémoire n'a jamais été envoyée) ; typo `"Déembre 2026"` visible par Liora à chaque envoi ([AutoFill.py:35](../AutoFill.py#L35)) ; `os.getenv('mail')` non défini posterait littéralement `"None"` ; pas de `timeout` sur le POST ; `return None` mort après `sys.exit` ([AutoFill.py:65](../AutoFill.py#L65)).

## Décisions retenues

- `group_months` **configurable**, groupé par défaut.
- Hébergement : **GitHub Actions**, cron **tous les 2 mois** + déclenchement manuel.
- Rapport dans le résumé de run + **issue GitHub** auto si le form change.
- Dans le scope : **activer Mémoire**. Hors scope (ton choix) : variante « EN only », compteur de projets encadrés, correction de la réponse de repli DS pour les cursus non-DS. La typo `Déembre`→`Décembre` est corrigée au passage (la date reste une valeur de config, pas un calcul).

## Architecture cible

```
autofill/
  __init__.py
  models.py       # tous les modèles Pydantic (schéma form, config, submission, ledger)
  settings.py     # pydantic-settings: FORM_URL, APPLICANT_NAME, APPLICANT_EMAIL
  config.py       # chargement YAML -> CandidaturesConfig.model_validate
  schema.py       # GET /viewform -> parse FB_PUBLIC_LOAD_DATA_ -> FormSchema
  planner.py      # config × schema × ledger -> liste de Submission
  submitter.py    # POST (timeout, retry/backoff, jitter, dry-run)
  state.py        # ledger sent.json + snapshot schema.json (écriture atomique)
  report.py       # markdown pour $GITHUB_STEP_SUMMARY + diff de schéma
  cli.py          # argparse: validate | plan | run | watch | seed | status
config/candidatures.yml
state/sent.json, state/schema.json
.github/workflows/apply.yml
tests/ (+ tests/fixtures/form.html)
```

`AutoFill.py` est supprimé (l'historique git le conserve).

### 0. Pydantic v2 comme colonne vertébrale (`models.py`)

Quatre familles de modèles, toutes en `model_config = ConfigDict(extra="forbid", frozen=True)` sauf le ledger (mutable) :

| Modèle | Rôle | Ce que ça élimine |
|---|---|---|
| `Settings(BaseSettings)` | `FORM_URL: HttpUrl`, `APPLICANT_NAME: SecretStr`, `APPLICANT_EMAIL: SecretStr` | le bug `os.getenv('mail')` → `"None"` posté dans le form ([AutoFill.py:35](../AutoFill.py#L35)) : variable absente = `ValidationError` au démarrage, pas une candidature pourrie |
| `Question` / `FormSchema` | le form tel qu'il est en ligne | les 9 `entry.*` littéraux |
| `Defaults` / `CourseConfig` / `CandidaturesConfig` | le YAML | les 7 blocs `if send_X:` et les fautes de frappe silencieuses dans la config |
| `Submission` / `SubmissionRecord` / `Ledger` | ce qu'on envoie et ce qu'on a envoyé | le `[p for p in promos if p not in [...]]` à la main ([AutoFill.py:96](../AutoFill.py#L96)) |

Deux choix structurants :

- **`extra="forbid"` partout.** Une clé mal orthographiée dans `candidatures.yml` (`projets:` au lieu de `projects:`) échoue au chargement au lieu d'être ignorée — c'est exactement la classe de bug qui a fait que `send_memoire` ne servait à rien pendant des mois.
- **`SecretStr` pour le nom et l'email.** `repr`, logs, tracebacks et résumés de run affichent `**********`. La valeur réelle ne sort que via `.get_secret_value()`, au seul endroit qui construit le payload — garde-fou direct contre la fuite de PII dans les logs publics d'Actions.

Un `Settings.model_validator` vérifie en plus que `FORM_URL` finit par `/formResponse` et dérive l'URL `/viewform` correspondante.

### 1. `schema.py` + `FormSchema` — source de vérité

```python
class Question(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    entry_id: str                                    # "entry.1277129807"
    title: str
    kind: Literal["short", "para", "radio", "checkbox",
                  "dropdown", "scale", "grid", "date", "time", "file"]
    required: bool
    options: tuple[str, ...] = ()

class FormSchema(BaseModel):
    fetched_at: datetime
    questions: tuple[Question, ...]

    @model_validator(mode="after")
    def _index(self) -> "FormSchema": ...            # dict entry_id -> Question, unicité garantie

    def options_of(self, entry_id: str) -> tuple[str, ...]: ...
```

- Le JSON de Google est **positionnel** (`item[1]`=titre, `item[3]`=type, `item[4][*][0]`=entry id, `[1]`=options, `[2]`=requis) : un `@model_validator(mode="before")` sur `Question` fait la traduction position → champs nommés, et le code de parsing se réduit à `Question.model_validate(raw)`. Un changement de forme du payload Google devient une `ValidationError` explicite au lieu d'un `IndexError` ou d'un champ silencieusement vide.
- Le snapshot `state/schema.json` est simplement `FormSchema.model_dump_json(indent=2)`, et le diff de la veille un `model_validate_json` du snapshot précédent — pas de sérialisation maison.
- Dérive l'URL `/viewform` depuis l'URL `/formResponse`, extrait `var FB_PUBLIC_LOAD_DATA_ = (...);` par regex, `json.loads`, parcourt `data[1][1]`.
- **Binding des rôles** à deux niveaux : la config déclare les `entry_id` attendus ; si un id disparaît, re-bind par préfixe de titre (`"Mois - Month"`, `"Cursus"`, `"Format"`, `"Langue - Language"`) et signale le remap dans le rapport. Si le re-bind échoue → échec net, aucun envoi.

### 2. Pré-validation (le vrai gain de fiabilité)

Chaque valeur d'option du plan doit exister **à l'identique** dans `schema.options_of(entry_id)`. Mécanisme : le **contexte de validation** Pydantic v2 — le planner construit chaque `Submission` avec `Submission.model_validate(data, context={"schema": form_schema})`, et un `model_validator(mode="after")` lit `info.context["schema"]` pour confronter `months`, `format`, `language`, `ds_fallback` aux options réelles du form. Une valeur morte ne peut donc **pas** exister sous forme de `Submission` : l'objet ne se construit pas.

Les `ValidationError` sont agrégées (on ne s'arrête pas à la première) et converties en rapport lisible — `disparu: MAI27 | nouveau: JUI27` — plutôt qu'un 400 au 180ᵉ envoi ou un envoi silencieusement ignoré. Les champs texte (nom, sujet, remarque) sont validés par type (`min_length=1`), pas par options.

### 3. `config/candidatures.yml` — les 7 blocs dupliqués deviennent de la donnée

```yaml
defaults:
  format: "Bootcamp & Continu - Full-time & Part-time"
  language: "FR or EN"
  ds_fallback: "Oui - Yes"
  group_months: true
comments:
  default: "✅ Beaucoup de disponibilités à partir de Décembre 2026"
  other:   "**Ouvert aux projets customs ou à d'autres propositions**"
  append_email: true
project_sets:
  shared_ds_mlops: &shared [...]      # ancres YAML pour les projets communs DS/MLOps/DA
courses:
  DE:      {enabled: true, projects: [...]}
  DS:      {enabled: true, projects: [*shared, ...]}
  Mémoire: {enabled: true, projects: ["Autre"]}   # jamais envoyé jusqu'ici
```

Chargement : `CandidaturesConfig.model_validate(yaml.safe_load(path))`. Le modèle porte les invariants, plus aucun `if` défensif dans le code métier :

```python
class CourseConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    enabled: bool = True
    projects: tuple[str, ...] = Field(min_length=1)
    format: str | None = None          # override de Defaults
    language: str | None = None
    group_months: bool | None = None

class CandidaturesConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    defaults: Defaults
    comments: Comments
    courses: dict[str, CourseConfig] = Field(min_length=1)

    @model_validator(mode="after")
    def _no_dup_projects(self) -> "CandidaturesConfig": ...   # doublons de projets par cursus
```

`Defaults` valide aussi la cohérence des délais (`min_delay <= max_delay`, bornes `>= 1 s`) — les `randint(25,35)` en dur de [AutoFill.py:61](../AutoFill.py#L61) deviennent des champs contraints. Overrides par cursus résolus par `CourseConfig.resolved(defaults)`. `"Autre"` reste le sentinelle qui sélectionne `comments.other`, mais explicitement, via `Comments.for_project(project)`.

### 4. `state.py` — ledger d'idempotence

`state/sent.json`, une entrée **par mois** même en mode groupé (pour que basculer `group_months` reste cohérent) :

```json
{"version": 1, "submissions": [
  {"course":"DE","month":"JAN27","format":"...","project":"Satisfaction client",
   "language":"FR or EN","sent_at":"2026-11-26T10:30:00Z","status":"ok"}
]}
```

Modèles : `SubmissionRecord` (`sent_at: datetime`, `status: Literal["ok", "failed"]`) et `Ledger(version: Literal[1], submissions: list[SubmissionRecord])`. Lecture/écriture = `Ledger.model_validate_json(...)` / `model_dump_json(indent=2)` : pas de sérialisation maison, les dates sont gérées par Pydantic, et un fichier corrompu ou d'une version inconnue échoue proprement au lieu de produire des doublons. Le champ `version` typé en `Literal` donne le point d'accroche pour une migration future.

- Clé d'unicité : `(course, month, format, project, language)`, exposée par une `@computed_field` du record et vérifiée par un `model_validator` du ledger (pas de doublon possible en base). Le planner saute tout ce qui est déjà `status: ok`.
- Écriture **incrémentale** après chaque envoi, fichier temporaire + `os.replace` → reprise après crash sans doublon.
- Aucune donnée personnelle dans le ledger (pas de nom/email).
- `autofill seed` amorce le ledger avec l'historique : tous les cursus actuels × les 8 mois × leurs projets (ce que le dernier run a envoyé, cf. commit `4b38577`). Conséquence voulue : le premier run planifié n'envoie **que Mémoire**, puis plus rien jusqu'à l'apparition d'un nouveau mois.

### 5. `submitter.py`

- `requests.Session`, `timeout=(5, 20)`, 3 tentatives avec backoff exponentiel + jitter sur 5xx / `ConnectionError` / `Timeout` ; **pas** de retry sur 4xx (échec dur, remonté au rapport).
- Mois groupés : `Submission.to_payload()` renvoie une **liste de tuples** `[("entry.1277129807","NOV26"), ("entry.1277129807","DEC26"), ...]` pour répéter la clé (un dict ne le permet pas). C'est le seul endroit qui appelle `.get_secret_value()` sur le nom et l'email.
- Le `sleep` sort de la fonction d'envoi → piloté par l'appelant, bornes en config (`min_delay`/`max_delay`, défaut 25-35 s), pas de sleep après le dernier envoi.
- `--dry-run` : construit et valide le payload, l'affiche, ne poste rien.
- `logging` (console + `logs/autofill.log`), nom et email masqués *par construction* via `SecretStr` (un `logger.info("%s", submission)` ne peut plus les fuiter). Plus aucun `print` ni `sys.exit` dans les helpers : exceptions typées remontées au CLI, qui mappe les codes de sortie `0` ok / `1` erreur d'envoi / `2` dérive de schéma bloquante.

### 6. `cli.py`

`python -m autofill <cmd>` : `validate` (schéma + config, rien d'autre), `plan` (ce qui serait envoyé), `run [--dry-run] [--courses DS,DE] [--months JUN27]`, `watch` (diff de schéma seul), `seed`, `status` (état du ledger).

### 7. Workflow `.github/workflows/apply.yml`

```yaml
on:
  schedule: [{cron: "0 8 1 */2 *"}]   # 1er jan/mars/mai/juil/sep/nov, 08:00 UTC
  workflow_dispatch:
    inputs: {dry_run: {type: boolean, default: true}, courses: {type: string}}
permissions: {contents: write, issues: write}
concurrency: {group: autofill, cancel-in-progress: false}
```

Étapes : checkout → setup-python 3.12 → `pip install -r requirements.txt` → `python -m autofill run` (env : `FORM_URL`, `APPLICANT_NAME`, `APPLICANT_EMAIL` depuis les secrets) → commit de `state/` si modifié (`[skip ci]`) → `$GITHUB_STEP_SUMMARY` → si dérive de schéma, upsert d'une issue labellisée `form-change` via `gh issue` (recherche de l'issue ouverte existante avant création, pour ne pas en empiler une par run). `timeout-minutes: 90`. Une dérive de schéma ne fait **pas** échouer le job (exit 2 traité comme « reporté »), seuls les échecs d'envoi le font.

Un second job `pull_request` lance `pytest` + `autofill validate --offline` (sur la fixture) pour ne pas dépendre des secrets.

### 8. Repo public — à traiter avant d'activer le cron

Le repo `antoinefradin/GoogleForm-AutoFill` est **public**. Les logs de run et le ledger commité seraient publics. Recommandation : `gh repo edit --visibility private` (les 2000 min/mois gratuites couvrent très largement un run de 20 min tous les 2 mois). À défaut : nom et email uniquement en secrets, masqués dans les logs, et aucune PII dans `state/` — ce que le design prévoit déjà.

## Étapes d'implémentation

1. Housekeeping : `.gitignore` (+`__pycache__/`, `logs/`, `state/*.tmp`), `requirements.txt` (`>=` au lieu de `>`, + `pydantic>=2.9`, `pydantic-settings>=2.5`, `PyYAML`), `requirements-dev.txt` (`pytest`, `responses`), `.env.example`.
2. `models.py` + `settings.py` : les modèles Pydantic d'abord, le reste s'y branche.
3. `schema.py` + fixture `tests/fixtures/form.html` (snapshot déjà récupéré) + tests de parsing.
4. `config.py` + `config/candidatures.yml` migrant les 4 listes de projets existantes (dédoublonnées par ancres) et ajoutant `Mémoire`.
5. `state.py` + `seed`.
6. `planner.py` (produit les `Submission` via `model_validate(..., context={"schema": ...})`, applique `group_months`, filtre par ledger).
7. `submitter.py` + `cli.py` + `report.py`.
8. Suppression de `AutoFill.py`, réécriture du README (install, `.env`, commandes, fonctionnement du cron, comment ajouter un cursus/projet).
9. Workflow + secrets (`gh secret set FORM_URL|APPLICANT_NAME|APPLICANT_EMAIL`), repo en privé, premier `workflow_dispatch` en `dry_run: true`.

## Vérification

- `pytest` : parsing du schéma depuis la fixture (8 questions, entry ids et options exactes), `group_months` true/false → forme du payload (clé répétée), ledger round-trip + reprise après crash, `Comments.for_project("Autre")`.
- Tests `ValidationError` (c'est là que Pydantic se paie) : option inconnue dans un `Submission` → refus à la construction ; clé en trop dans `candidatures.yml` → refus au chargement ; `APPLICANT_EMAIL` absent → refus au démarrage ; `min_delay > max_delay` → refus ; `repr(submission)` et les logs ne contiennent ni le nom ni l'email.
- `python -m autofill validate` → doit rapporter les 8 entries du form réel et 0 écart avec la config.
- `python -m autofill seed && python -m autofill plan` → doit afficher **uniquement les candidatures Mémoire** (preuve que l'idempotence marche et que Mémoire était bien le trou).
- `python -m autofill run --dry-run --courses Mémoire` → payload complet affiché, aucun POST (vérifiable : aucune nouvelle ligne côté Liora).
- Test négatif hors ligne : fixture modifiée avec `MAI27` renommé → `run` doit sortir en code 2 avec le diff, sans aucun envoi.
- Puis `workflow_dispatch` avec `dry_run: true` pour valider le job, les secrets et le résumé ; enfin un run réel.
