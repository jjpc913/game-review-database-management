# Live demo script (about 5 minutes of the 9)

**Before class:** run `start.sh` (or `python3 app/app.py`) and open http://localhost:8000.
Open MySQL Workbench connected to `GAME_SERVICE` and keep it beside the browser. After each GUI
step, run the matching query in Workbench to show the change in the table.

Ids used below: pixelpanda = 1, speedrun_sam = 4, Portal 2 = game 3.

1. **Log in (no passwords).** Pick `pixelpanda` in "Logged in as". The menu switches users as soon
   as you pick a name. The Feed shows only reviews from the 4 people pixelpanda follows (listed
   at the top).

       SELECT * FROM FOLLOWS WHERE user_id_1 = 1;

2. **Post a review from the Feed.** Click **Post a review**, which opens the form. Type `port` in
   the Game box, pick **Portal 2** from the suggestions, choose 4 stars, add some text, then click
   **Post review**. The message "Review posted." appears.

       SELECT * FROM REVIEW WHERE user_id = 1 ORDER BY review_id DESC LIMIT 1;

   Point out that `review_id` was assigned by AUTO_INCREMENT and `review_date` is today.

3. **Search games.** Go to **Games**, type `port` in the search box (title suggestions appear),
   or pick a genre and platform filter, then click **Search**. Open **Portal 2**. Your review now
   appears under "Your review" and in the Reviews list, and the average rating changed (it is
   read from the view `game_rating_v`).

4. **Edit it.** Change the rating to 2 and the text, then click **Save changes**. Rerun the
   SELECT from step 2: same `review_id`, new rating and text.

5. **Unlock an achievement.** In Achievements on the same page, click **Unlock** on one. A ✓
   appears and the count changes to "unlocked 1 of 10". Then click **Re-lock** to undo it.

       SELECT * FROM UNLOCKS WHERE user_id = 1;

6. **Delete the review.** Click **Delete review** and confirm. Rerun the SELECT from step 2:
   the row is gone.

7. **Follow someone and see the feed change.** Open speedrun_sam's profile (click the name on any
   of their reviews, or go to `/user/4`) and click **Follow**. Go back to **Feed**: speedrun_sam's
   reviews now appear and the count says 5 people.

       SELECT * FROM FOLLOWS WHERE user_id_1 = 1;
       SELECT * FROM feed_v WHERE follower_id = 1 ORDER BY review_date DESC;

   Click **Unfollow** on speedrun_sam's profile to put the data back.

8. **Constraints.** In **New user**, try the username `pixelpanda`. The database refuses it
   (UNIQUE username) and the error is shown in the app.

       SHOW CREATE TABLE REVIEW;   -- AUTO_INCREMENT, CHECK rating 1-5, UNIQUE (user, game), ON DELETE CASCADE

9. **New user and cascade delete.** In **New user**, create `demo_player`. You are logged in as
   the new user. Post a review from the Feed, then open **My profile** and click **Delete account**.

       SELECT * FROM USER WHERE username = 'demo_player';                    -- gone
       SELECT * FROM REVIEW WHERE user_id NOT IN (SELECT user_id FROM USER); -- empty: ON DELETE CASCADE

10. **Stats.** Show the **Stats** page: the views `game_rating_v` and `user_stats_v`, plus the
    three analysis queries from `query.sql`, with live results.

**If something breaks:** every step above leaves the data as it started except step 9's new user
id. To reset completely, rerun `create-and-insert.sql` and then `app/extras.sql`.

**Backup plan:** record this walkthrough beforehand (the < 5 min video deliverable doubles as the
backup) and keep screenshots of each step in the slides.
