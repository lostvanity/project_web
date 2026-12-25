# Ziyue Zhan's Blog — Project 3 (Python Programming)


A personal blog built with **Django 5.2**. Visitors can read every post without signing in;
signed-in users can publish and edit their own posts.

The two published write-ups are my earlier Python Programming projects:
re-implementing OpenCLIP ViT-B/32 in pure NumPy, and making Iris classifiers legible
through decision-region, probability-field and training-replay figures.

> **想直接看效果？** 看 **[HOW-TO-VIEW.md](HOW-TO-VIEW.md)** — 里面有启动步骤、演示账号，


## What the site does

| Page | URL | Who can use it |
| --- | --- | --- |
| Homepage — author intro + all posts by date | `/` | Everyone |
| Post page — full article text | `/post/<id>/` | Everyone |
| New post | `/post/new/` | Signed-in users |
| Edit post | `/post/<id>/edit/` | The author of that post only |
| Delete post | `/post/<id>/delete/` | The author of that post only |
| Log in / Log out | `/login/`, `/logout/` | Everyone |
| Sign up | `/signup/` | Everyone |
| Admin site | `/admin/` | Staff users |

## Requirements

- Python 3.10 or newer (developed on Python 3.13)
- Django 5.2

## Run it locally

```bash
# 1. create and activate a virtual environment
python3.14 -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 2. install the dependencies
pip install -r requirements.txt

# 3. apply the database migrations
python3.14 manage.py migrate

# 4. create the demo accounts and the two project write-ups
python3.14 manage.py shell -c "exec(open('seed_data.py', encoding='utf-8').read())"

# 5. start the development server
python3.14 manage.py runserver
```

Then open <http://127.0.0.1:8000/>.

### Demo accounts

| User | Password | Role |
| --- | --- | --- |
| `ziyue` | `ziyue-pass-123` | superuser — owns both project write-ups |
| `mina` | `mina-pass-123` | regular user — used to show that other accounts cannot edit |
| `kai` | `kai-pass-123` | regular user — used to show that other accounts cannot edit |

The superuser can also sign in at <http://127.0.0.1:8000/admin/> and add or edit posts
there.

> If the accounts already exist in your database, `seed_data.py` will not overwrite them.
> Delete `db.sqlite3` and run `python manage.py migrate` again to start from scratch.

## Run the tests

```bash
python manage.py test
```

The test suite covers every rule on the "Who can change a post?" slide:

- a guest can open the homepage and read a post
- a guest who tries to add or edit a post is sent to the login page
- Mina, signed in, can publish a post and edit its title
- Kai, signed in, is refused when he tries to edit Mina's post, and the post is unchanged
- the post and its owner survive a reload

## If you hit a problem (Windows)

**`can't open file '...manage.py': No such file or directory`**

You are in the wrong folder. `manage.py` must sit in your **current** directory.
Check with `dir manage.py` — if nothing is listed, move into the folder that has it:

```powershell
cd "C:\Users\LOGO\Desktop\新建文件夹 (2)\01-项目源码"
dir manage.py        # should list the file
```

**`No module named django`**

The dependencies are not installed for the interpreter you are using:

```powershell
python -m pip install -r requirements.txt
```

Use `python -m pip` rather than a bare `pip` — that guarantees the package lands in the
same Python that runs `manage.py`.

**`python` and `python3.14` behave differently**

They are two different installations. Always use the same one for everything
(`python -m pip install ...` then `python manage.py ...`). Check the version with
`python --version`; the project needs Python 3.10 or newer.

**`python3.14 -m venv .venv.venv\Scripts\activate`**

Two commands got merged into one. The virtual environment and the activation are separate:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

A virtual environment is optional here — if `pip install -r requirements.txt` already
succeeded, you can skip it entirely.

**Port 8000 already in use**

```powershell
python manage.py runserver 8001
```

then open <http://127.0.0.1:8001/>.

## Project layout

```
.
├── Blog/                 # Django project (settings, root urls, wsgi/asgi)
├── blogs/                # the app
│   ├── models.py         # BlogPost: title, text, date_added, owner
│   ├── views.py          # home, post_detail, new_post, edit_post, delete_post
│   ├── forms.py          # BlogPostForm (new) and EditPostForm (edit)
│   ├── admin.py          # BlogPost and user admin
│   ├── urls.py           # app urls
│   ├── context_processors.py
│   ├── templates/        # base, home, post_detail, new_post, edit_post, login, 403, 404
│   ├── static/blogs/     # style.css
│   └── tests.py          # access-rule tests
├── docs/
│   └── blog-evidence/  # 17 screenshots proving the access rules (see its README)
├── tools/capture.mjs   # screenshot driver used to produce the evidence
├── manage.py
├── requirements.txt
└── seed_data.py
```

## How the access rules are enforced

- `home` and `post_detail` have no login check — reading is public.
- `new_post` and `edit_post` use `@login_required`, so a signed-out visitor is redirected
  to the login page.
- `edit_post` compares `post.owner_id` with `request.user.id` **before** the form is
  processed. If they do not match the view raises `PermissionDenied` (HTTP 403) and the
  post is never saved.
- `delete_post` applies the same owner check.


