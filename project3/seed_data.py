"""Replace the demo posts with the two real project write-ups.

Usage:  python manage.py shell < seed_data.py
"""
from django.contrib.auth.models import User

from blogs.models import BlogPost

# --- account --------------------------------------------------------------
student, created = User.objects.get_or_create(
    username='ziyue',
    defaults={
        'email': '2025681022@szu.edu.cn',
        'first_name': 'Ziyue',
        'last_name': 'Zhan',
    },
)
if created:
    student.set_password('ziyue-pass-123')
    student.is_staff = True
    student.is_superuser = True
    student.save()
    print('created superuser ziyue / ziyue-pass-123')

# keep the demo accounts working too
for name, password in [('mina', 'mina-pass-123'), ('kai', 'kai-pass-123')]:
    user, made = User.objects.get_or_create(username=name)
    if made:
        user.set_password(password)
        user.save()

# --- the two project write-ups -------------------------------------------
PROJECT_1 = """## Overview

This project re-implements the **image tower of OpenCLIP ViT-B/32** in pure NumPy — no PyTorch, no automatic differentiation. The model takes a preprocessed float32 image tensor of shape [B, 3, 224, 224] and produces a normalized image embedding of shape [B, 512]. Only forward inference is implemented, and the output has to match the reference tensors numerically within a given tolerance.

The point of the exercise was to understand what a vision transformer actually computes, rather than to call it.

| Item | Detail |
| --- | --- |
| Course | Python Programming |
| Project | project1 — NumPy |
| School | School of Artificial Intelligence, Shenzhen University |
| Author | Ziyue Zhan (2025681022) |
| Supervisor | Fan Chao |
| Date | November 2026 |
| Repository | github.com/lostvanity/project1_numpy |

## The pipeline

The computation runs in five stages, and everything inside the red box in the original figure is what this project implements.

- Input [B, 3, 224, 224]
- Patchify -> [B, 49, 3072]
- Linear projection + CLS token + position embedding -> [B, 50, 768]
- 12 Transformer blocks -> [B, 50, 768]
- CLS selection + LayerNorm + projection -> [B, 512]
- Unit normalization -> the final embedding

The modules I wrote from scratch are the patch embedding, the multi-head attention, the transformer block, the CLS projection and the final normalization.

## What each stage does

- Patch embedding — split the 224 x 224 image into non-overlapping 32 x 32 patches and flatten each one. Each patch is 3 x 32 x 32 = 3072 pixels.
- Transformer backbone — multi-head scaled dot-product self-attention plus a GELU MLP, inside 12 identical pre-norm residual blocks.
- Projection and normalization — take the CLS token, apply layer normalization, project it to a 512-dimensional embedding, and normalize that to a unit vector.

The code follows the prescribed class structure: `MultiHeadAttention`, `TransformerBlock` and `ImageEncoder`. Every intermediate array is kept as `np.float32` so the precision stays consistent with the reference implementation.

## The one shape change that matters

The most instructive shape change happens right after the patch embedding, from [B, 49, 3072] to [B, 50, 768].

- [B, 49, 3072] holds the flattened patches — 49 of them, because 224 / 32 = 7, and 7 x 7 = 49.
- The linear projection maps each 3072-dimensional patch vector down to a 768-dimensional hidden vector.
- One learnable CLS token is prepended to the sequence, so the token count becomes 49 + 1 = 50.
- The result [B, 50, 768] is the standard ViT sequence, ready for the transformer blocks.

## The bug I had to fix

Intermediate values were being silently promoted to float64 during the NumPy matrix multiplications, which produced numerical drift and failed the tolerance check.

The cause was that NumPy upcasts the dtype when it mixes a float32 array with a Python float literal — for example the LayerNorm epsilon. Once that happened, the whole downstream graph stayed in float64. The checker asserts the dtype before comparing values, so it aborted immediately rather than reporting a vague mismatch.

The fix was to cast every intermediate tensor explicitly back to `np.float32` after each linear projection and attention calculation. After enforcing float32 throughout the forward pass, the error dropped into the acceptable range and all stages passed.

## Results

The check script validates each stage against the reference tensors. The tolerance is atol = 2e-6 with rtol = 0.0002 for the token stages, and atol = 2e-5 for the final embeddings.

| Stage | Output shape | Max abs error | Mean abs error | Verdict |
| --- | --- | --- | --- | --- |
| preprocess | (10, 3, 224, 224) | 0.000 | 0.000 | PASS |
| patches | (2, 49, 3072) | 0.000 | 0.000 | PASS |
| tokens | (2, 50, 768) | 4.005e-5 | 1.289e-6 | PASS |
| block0 | (2, 50, 768) | 6.944e-6 | 3.248e-7 | PASS |
| last_tokens | (2, 50, 768) | 5.245e-5 | 2.679e-6 | PASS |
| output | (10, 512) | 5.737e-7 | 8.385e-8 | PASS |
| batch | (3, 512) | 4.843e-7 | 7.570e-8 | PASS |

The zero error on preprocess and patches is expected, because those stages are pure reshape and transpose operations. The tiny residual error on the token and output stages comes from floating-point accumulation inside the multi-head attention and the feed-forward computation.

## What I contributed, and what I was given

I completed all six tasks independently — TODO-01 patch splitting, TODO-02 linear projection, TODO-03 multi-head attention, TODO-04 residual block, TODO-05 CLS token extraction and TODO-06 final normalization.

I used the provided helper functions (`LayerNorm`, `GELU`, `attention_weights`, `unit_vector`) and the preloaded weights, which the assignment allows. I received guidance on writing the README, on NumPy's broadcasting rules, and on debugging the dtype promotion issue.

The hardest part was not any single formula. It was keeping the tensor axis order straight — splitting and merging the attention heads, and controlling the transpose order when the patches are extracted. Every bug in this project was an axis that was silently in the wrong place, and the numerical check was what finally pinned them down.
"""

PROJECT_2 = """## Overview

This project turns fitted classifiers into pictures a reader can interpret without re-running the code — and then says what each picture encodes. The deliverables are the six core figures of Tasks #1 to #3, the Task #4 extension and the accompanying report.

One rule runs through all of it: compared classifiers share the same split, the same features and the same axis limits, so any visible difference comes from the model and never from the plotting code.

| Item | Detail |
| --- | --- |
| Course | Python Programming |
| Project | Classifier Visualization |
| School | School of Artificial Intelligence, Shenzhen University |
| Author | Ziyue Zhan (2025681022) |
| Supervisor | Fan Chao |
| Date | December 2026 |
| Repository | github.com/lostvanity/project2-visualization |

## The setup

The data is the Iris dataset — 150 flowers, 4 features, split 105 training rows and 45 validation rows with a stratified split. The `StandardScaler` is fitted on the training rows only, and the same scaler is then reused for the validation rows and for every probe.

The figures come from five places in the code:

- Data and evaluation setup in `main.py` — the 105/45 stratified split, and the scaler fitted on the training rows.
- Task #1 — logistic regression and a random forest on the two-dimensional petal plane: decision regions over the measured flowers, then one probability panel per species.
- Task #2 — a binary versicolor/virginica model fitted on all 100 non-setosa flowers in raw units, and its P(virginica) = 0.5 plane in (x2, x3, x4).
- Task #3 — the same model sampled on an 11 x 15 x 11 = 1815 point probe grid, each probe coloured by P(virginica) on a fixed 0-1 scale.
- Task #4 — 301 saved (w, b) pairs replayed, with nothing refitted, to show the standardised boundary at epochs 0, 15 and 30.

## The four plotting pieces

Each piece below solves one way of looking at a fitted classifier. I kept them as separate functions so each figure could be reasoned about — and tested — on its own.

### Task #1 — regions and probabilities

`plot_regions` fills the plane with the predicted label using `contourf` at alpha = 0.35 — pink setosa, lavender versicolor, white virginica — and overlays the measured flowers coloured by their true label. The axes carry the symbol and the unit (cm), and the limits are pinned to the mesh so both classifiers share one frame.

`plot_probabilities` slices the H x W x K array along its class axis, one panel per species, and binds a single shared colourbar to the axes list.

### Task #2 — the boundary plane in 3D

The 100 non-setosa flowers are drawn in (x2, x3, x4). Then w2, w3 and w4 are read from `coef_[0]`, b from `intercept_[0]`, a 32 x 32 mesh is built over the padded ranges (plus or minus 0.4 cm), and the plane is solved from the linear score:

w2*x2 + w3*x3 + w4*x4 + b = 0  ==>  x4 = (-w2*x2 + w3*x3 + b) / w4

This is the level set where the sigmoid equals 0.5, drawn at alpha = 0.32.

### Task #3 — the probability field

An 11 x 15 x 11 grid over the padded ranges is flattened into an N x 3 probe matrix and scored by one `predict_proba` call; each probe is coloured by column 1. The model's `classes_` is [1, 2], so column 1 is P(virginica) and column 0 is P(versicolor) — swapping them would silently invert the meaning of every colour in the figure.

### Task #4 — replaying saved states

`draw_frame` clears the axes, evaluates the logit z = w transpose x + b on a 100 x 100 standardised petal grid, thresholds at zero (again the P = 0.5 line) and puts the epoch and the accuracy in the title.

`task4_run.py` reads `learning_states.npz` (301 states of 2 x 3 weights and 3 biases) and `learning_history.csv`, selects epochs 0, 15 and 30, and saves one 150-dpi frame per epoch. Nothing is retrained — the frames replay states the optimiser actually visited.

## Results

On the 45 held-out flowers the logistic model classifies 41 correctly (0.911) and the random forest classifies 43 (0.956) — four flowers on the wrong side against two.

| | Logistic regression | Random forest |
| --- | --- | --- |
| Validation correct (of 45) | 41 (0.911) | 43 (0.956) |
| Regions | straight band | staircase on thresholds |

## Discussion

The two classifiers differ by only two flowers out of 45, so the informative difference is not accuracy — it is **where each model places its uncertainty**, which is a property of the hypothesis class rather than of the data.

Logistic regression spreads one smooth linear boundary over the whole plane and extrapolates confidence far outside the data cloud. The random forest only reports local majorities, so its regions are staircases on the thresholds its trees chose and its probabilities jump in steps of 1/ntrees.

**Two different evaluation protocols.** Task #1 trains on the 105 rows and scores the 45 held out, so 41 and 43 are generalisation counts. The binary model behind Tasks #2 and #3 is fitted on all 100 non-setosa flowers and then drawn, so its figures show the fitted model in-sample and carry no held-out number. The two tasks are not comparable by accuracy.

**Where the errors are.** No setosa flower falls in a foreign region in either panel, so petal width alone already separates that species. The four logistic errors are virginica flowers around x3 = 4.8-5.2 cm and x4 = 1.5-1.8 cm that land on the versicolor side of the band. The forest's staircase recovers two of them, and that is the whole 41-versus-43 difference.

**Why the shared scale matters.** With a per-panel scale, P = 0.9 would look like P = 0.3. With the fixed 0-1 `Normalize`, the 0.5 band traces the boundary in every panel — the cheapest check that the plotting is right — and the closed high-probability island in the versicolor panel, near x3 = 4.5 and x4 = 1.1, stays visible instead of being rescaled away.

**The two 3-D views.** Figure 4(a) and 4(b) show one fitted object: the P = 0.5 level set and the field around it, both in centimetres because the model was fitted on raw units. The plane is oblique, so the rule is not "petal width > 1.75 cm" but a trade-off between petal length and width. Every mesh point is a synthetic probe — an input we chose, not a flower — so the colours describe empty parts of the space and carry no evidence from the data.

**What the replay adds.** It answers what static figures cannot: how the boundary actually moves during training. At epoch 0 the boundary collapses onto x4 = 0 with an accuracy of 0.267, which is chance for three species. It then rotates into the data, reaching 0.689 at epoch 15 and 0.711 at epoch 30. The replay shows the geometry of the optimisation, not just its endpoint.

## What I contributed

I wrote `plot_regions`, `plot_probabilities`, `plot_boundary_3d`, `plot_probability_3d`, `draw_frame` and `task4_run.py` — the red cards in the pipeline figure. The preprocessing, the splitting and the scaler were supplied.

Every probability panel passes through the same `Normalize(vmin=0, vmax=1)`, so a colour that means 0.6 in one panel means 0.6 everywhere. The code carries line-by-line Chinese comments, so the description above stays conceptual.

The most valuable habit this project built was separating the model from the picture. Once the figures stopped being decorative and started being readable, they turned into evidence — the staircase of the forest and the smooth band of the logistic regression made the difference between the two hypothesis classes visible without a single extra number.
"""

for title, body in [
    ('Project 1 · Re-implementing OpenCLIP ViT-B/32 in pure NumPy', PROJECT_1),
    ('Project 2 · Making classifiers legible: decision regions, probability fields and training replay', PROJECT_2),
]:
    post = BlogPost.objects.filter(title=title).first()
    if post:
        post.text = body
        post.owner = student
        post.save()
        print('updated post:', title)
    else:
        BlogPost.objects.create(title=title, text=body, owner=student)
        print('created post:', title)

# --- drop the old demo posts, keep only the two project write-ups --------
KEEP_TITLES = [
    'Project 1 · Re-implementing OpenCLIP ViT-B/32 in pure NumPy',
    'Project 2 · Making classifiers legible: decision regions, probability fields and training replay',
]
removed = 0
for old in BlogPost.objects.exclude(title__in=KEEP_TITLES):
    old.delete()
    removed += 1
if removed:
    print('removed', removed, 'old demo post(s)')

print('done. total posts =', BlogPost.objects.count())
