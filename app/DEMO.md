# Live demo script (about 5 minutes of the 9)

Have two windows side by side: the browser at http://localhost:8000 and MySQL Workbench
connected to `GAME_SERVICE`. After each GUI step, run the matching query in Workbench to show the change.

1. **Log in:** pick `pixelpanda` in "Logged in as". Show the Feed: only reviews from people pixelpanda follows.

       SELECT * FROM FOLLOWS WHERE user_id_1 = 1;

2. **Write a review:** Games → search "Portal" → open a game pixelpanda has not reviewed → rating 4, some text → Post review.

       SELECT * FROM REVIEW WHERE user_id = 1 ORDER BY review_id DESC LIMIT 1;

3. **Edit it:** change the rating to 2 and edit the text → Save changes. Rerun the same SELECT.
4. **Constraints:** show `SHOW CREATE TABLE REVIEW;` (AUTO_INCREMENT id, CHECK rating 1-5, UNIQUE user+game).
   In the GUI, creating a New user with an existing username (e.g. pixelpanda) shows the UNIQUE error message.
5. **Delete it:** Delete review. Rerun the SELECT, and the row is gone.
6. **Unlock an achievement:** on the same game page click Unlock, then Re-lock.

       SELECT * FROM UNLOCKS WHERE user_id = 1;

7. **Follow:** open another user's profile → Follow → go back to Feed, and their reviews now appear.

       SELECT * FROM FOLLOWS WHERE user_id_1 = 1;

8. **New user + cascade:** New user → `demo_player` → write a review → My profile → Delete account.

       SELECT * FROM USER WHERE username = 'demo_player';
       SELECT * FROM REVIEW WHERE user_id = <its id>;   -- removed by ON DELETE CASCADE

9. **Stats page:** shows the views and the queries from `query.sql`.

**Backup plan:** record this walkthrough beforehand (the < 5 min video deliverable doubles as the backup) and
keep screenshots of each step in the slides.
