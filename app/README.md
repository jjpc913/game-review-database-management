# GAME_SERVICE Web GUI

A minimal web interface for the GAME_SERVICE MySQL database. Every button runs a real SQL
statement (INSERT / UPDATE / DELETE / SELECT) against MySQL, so each change can be checked in
MySQL Workbench right away.

## Setup (once)

1. Load the database in MySQL Workbench (or the `mysql` command line), as root, in this order:
   1. `create-and-insert.sql` (repo root): creates `GAME_SERVICE` and loads the data
   2. `app/extras.sql`: constraints, indexes, views and the `game_app` / `game_reader` users

   `create-and-insert.sql` drops the database first, so always rerun `extras.sql` after it.
2. Copy `app/.env.example` to `app/.env`. The defaults log in as `game_app` on `localhost:3306`.
3. Install the Python packages: `pip3 install -r app/requirements.txt`

## Run

    python3 app/app.py

Open http://localhost:8000 and pick a user in the "Logged in as" dropdown (there are no passwords).

## Technology (for the project document)

- **Database:** MySQL 9 (`GAME_SERVICE`). The app connects as `game_app`, a MySQL user that
  only has SELECT, INSERT, UPDATE and DELETE on `GAME_SERVICE` (see the DCL in `extras.sql`).
- **Back end:** Python 3 with Flask, a small web framework. `app.py` maps each URL to a SQL query
  and uses `mysql-connector-python`, the official MySQL driver. All user input is sent as query
  parameters, never pasted into SQL text, which prevents SQL injection.
- **Front end:** server-rendered HTML (Jinja templates in `templates/`) with one small
  black-and-white stylesheet. There is no JavaScript framework; every action is a plain HTML form.
- **Database features used by the GUI:** views `game_rating_v` (games list, game page, stats),
  `feed_v` (feed) and `user_stats_v` (profile, stats); AUTO_INCREMENT ids for new users and reviews;
  CHECK and UNIQUE constraints (their error messages show up in the GUI); ON DELETE CASCADE when a
  user deletes their account.

## Pages

| Page | What it does | SQL |
|---|---|---|
| Feed `/` | Reviews by users you follow, newest first | SELECT from `feed_v` |
| Games `/games` | Search by title, filter by genre and platform | SELECT `game_rating_v` + subqueries |
| Game `/game/<id>` | Details, reviews, write/edit/delete your review, unlock/re-lock achievements | INSERT/UPDATE/DELETE `REVIEW`, INSERT/DELETE `UNLOCKS` |
| Profile `/user/<id>` | Reviews, followers, following, achievements; follow/unfollow; change email; delete account | INSERT/DELETE `FOLLOWS`, UPDATE/DELETE `USER` |
| New user `/signup` | Create a user | INSERT `USER` |
| Stats `/stats` | Views and the analysis queries from `query.sql` | SELECT |
