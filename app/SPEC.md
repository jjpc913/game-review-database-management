# GAME_SERVICE Web GUI — Design Spec

A minimal web interface for the GAME_SERVICE MySQL database (CSC 436 final presentation).
Every action in the GUI runs a real SQL statement against MySQL, so its effect can be shown
live in MySQL Workbench.

Legend: `[x]` built and tested against MySQL, `[ ]` not done yet.

## 1. Technology
- [x] Python 3 + Flask (server-rendered HTML templates, no JavaScript framework)
- [x] `mysql-connector-python` driver, parameterized queries only (no string-built SQL with user input)
- [x] Connection settings read from `app/.env` (not committed); `app/.env.example` committed
- [x] Runs locally: `python3 app/app.py` → http://localhost:8000
- [x] `app/requirements.txt`

## 2. Look and feel
- [x] Black and white only (white background, black text, black buttons with white text, grey borders)
- [x] One centered column, plain boxes, system font
- [x] No icons, images, animations, modals or client-side frameworks
- [x] Each box holds only what it needs

## 3. Database additions (`app/extras.sql`, run after `create-and-insert.sql`)
- [x] AUTO_INCREMENT on `USER.user_id` and `REVIEW.review_id`
- [x] CHECK rating between 1 and 5
- [x] UNIQUE (user_id, game_id) on REVIEW: one review per user per game
- [x] UNIQUE username, NOT NULL username/email
- [x] CHECK no self-follow
- [x] ON DELETE CASCADE from USER to REVIEW, FOLLOWS, UNLOCKS
- [x] Indexes: `GAME(title)`, `GAME(developer)`, `REVIEW(review_date)`
- [x] Views: `game_rating_v`, `feed_v`, `user_stats_v` (all used by the GUI)
- [x] DCL: `game_app` user with SELECT/INSERT/UPDATE/DELETE (the app logs in as it); `game_reader` granted then REVOKEd INSERT

## 4. Pages and operations

### Top bar (every page)
- [x] "Logged in as" dropdown listing all users (no passwords), switch user; switching while on your own profile opens the new user's profile
- [x] Links: Feed, Games, My profile, Stats, New user
- [x] Success/error message box after actions (e.g. duplicate username, bad rating)

### Feed (`/`)
- [x] Reviews written by users the current user follows (`FOLLOWS.user_id_1` = me), newest first, from `feed_v`
- [x] Each item: username (link), game title (link), rating, text, date
- [x] "Post a review" button at the top (collapsed by default, opens the form; button becomes Cancel): type to search games you haven't reviewed (browser datalist), rating, text → INSERT REVIEW
- [x] Empty state: "Follow someone to see their reviews"; not logged in: "Pick a user"

### Games (`/games`)
- [x] Search by title (LIKE), with type-ahead title suggestions
- [x] Filter by genre and by platform (dropdowns)
- [x] Results list: title (link), developer, release date, avg rating, review count (from `game_rating_v`)

### Game detail (`/game/<id>`)
- [x] Title, developer, release date, avg rating, review count, genres, platforms
- [x] Write a review (rating 1–5 + text) → INSERT REVIEW
- [x] If I already reviewed it: edit form → UPDATE REVIEW, and delete button → DELETE REVIEW
- [x] All reviews of the game (username link, rating, text, date)
- [x] Achievements list, each with Unlock (INSERT UNLOCKS) or Re-lock (DELETE UNLOCKS) for the current user

### Profile (`/user/<id>`)
- [x] Username, email, join date, counts (reviews, followers, following, unlocks) from `user_stats_v`
- [x] Follow / Unfollow button when viewing someone else → INSERT / DELETE FOLLOWS
- [x] Their reviews (game link, rating, text, date); on my own profile each has Edit (goes to game page) and Delete
- [x] Followers list and Following list (username links)
- [x] Unlocked achievements (achievement, game link), Re-lock on my own profile
- [x] My own profile: change email → UPDATE USER; delete account → DELETE USER (cascades)

### New user (`/signup`)
- [x] Username + email → INSERT USER, then log in as the new user

### Stats (`/stats`)
- [x] Top rated games (from `game_rating_v`)
- [x] User activity (from `user_stats_v`)
- [x] The 3 queries from `query.sql`: users above average achievements, highest rated genre, games per platform

## 5. Safety rules
- [x] Write actions need a logged-in user; a user can only edit/delete their own reviews, profile, unlocks and follows
- [x] Writes are POST forms; reads are GET
- [x] Database errors shown as a message, never a crash page

## 6. Docs and delivery
- [x] `app/README.md`: setup (load SQL, .env, install, run) and the technology description for the project document
- [x] `app/DEMO.md`: live demo script — GUI action, then the Workbench `SELECT` that shows the change
- [x] Every page tested against a MySQL server loaded with `create-and-insert.sql` + `extras.sql`
- [x] Pushed to `main` of jjpc913/game-review-database-management

## 7. Refinement pass (Playwright check of every page at 1280px desktop and 390px phone)
- [x] No page scrolls sideways on a phone; wide Stats tables scroll inside their own box
- [x] Phone nav: "Logged in as" menu gets its own full-width row
- [x] Ratings shown as stars (★★★★☆ 4/5), dates shown as "Jul 17, 2025"
- [x] Feed header names who you follow and how many reviews are shown
- [x] Games list shows each game's genres, year and star rating; "Clear" link resets filters
- [x] Game page: labeled detail list (developer, released, genres, platforms); "unlocked N of M" achievements with ✓ marks; review form explains it's optional and that edits re-date the review
- [x] Profile: "(you)" marker, "Member since", counts row, ✓ achievements, labeled email field
- [x] Stats: readable column headers, one-line description of each query, numbers right-aligned
- [x] Delete review / delete account ask for confirmation (works with titles containing apostrophes)
- [x] Clear empty-state messages on every list
