-- Run once AFTER create-and-insert.sql (which drops/recreates GAME_SERVICE, so rerun this after it too).
-- Adds the constraints the GUI relies on, plus views, indexes and DCL (users/privileges).
USE GAME_SERVICE;

-- ===================== Constraints (DDL: ALTER) =====================
-- New users/reviews from the GUI get their ids from AUTO_INCREMENT.
-- Deleting a user removes their reviews, follows and unlocks (ON DELETE CASCADE).
SET FOREIGN_KEY_CHECKS = 0;

ALTER TABLE FOLLOWS DROP FOREIGN KEY follows_ibfk_1, DROP FOREIGN KEY follows_ibfk_2;
ALTER TABLE REVIEW  DROP FOREIGN KEY review_ibfk_1;
ALTER TABLE UNLOCKS DROP FOREIGN KEY unlocks_ibfk_1;

ALTER TABLE USER   MODIFY user_id INT NOT NULL AUTO_INCREMENT,
                   MODIFY username VARCHAR(100) NOT NULL,
                   MODIFY email VARCHAR(100) NOT NULL,
                   ADD CONSTRAINT uq_username UNIQUE (username);

ALTER TABLE REVIEW MODIFY review_id INT NOT NULL AUTO_INCREMENT,
                   MODIFY rating INT NOT NULL,
                   ADD CONSTRAINT chk_rating CHECK (rating BETWEEN 1 AND 5),
                   ADD CONSTRAINT uq_one_review_per_game UNIQUE (user_id, game_id),
                   ADD CONSTRAINT fk_review_user FOREIGN KEY (user_id) REFERENCES USER(user_id) ON DELETE CASCADE;

ALTER TABLE FOLLOWS ADD CONSTRAINT chk_no_self_follow CHECK (user_id_1 <> user_id_2),
                    ADD CONSTRAINT fk_follower FOREIGN KEY (user_id_1) REFERENCES USER(user_id) ON DELETE CASCADE,
                    ADD CONSTRAINT fk_followed FOREIGN KEY (user_id_2) REFERENCES USER(user_id) ON DELETE CASCADE;

ALTER TABLE UNLOCKS ADD CONSTRAINT fk_unlock_user FOREIGN KEY (user_id) REFERENCES USER(user_id) ON DELETE CASCADE;

SET FOREIGN_KEY_CHECKS = 1;

-- ===================== Indexes =====================
CREATE INDEX idx_game_title     ON GAME (title);        -- game search by title
CREATE INDEX idx_game_developer ON GAME (developer);    -- lookups by developer
CREATE INDEX idx_review_date    ON REVIEW (review_date); -- feed is sorted newest first

-- ===================== Views =====================
-- Every game with its review count and average rating (games with no reviews included).
CREATE OR REPLACE VIEW game_rating_v AS
SELECT g.game_id, g.title, g.release_date, g.developer,
       COUNT(r.review_id) AS num_reviews,
       ROUND(AVG(r.rating), 2) AS avg_rating
FROM GAME g
LEFT JOIN REVIEW r ON r.game_id = g.game_id
GROUP BY g.game_id, g.title, g.release_date, g.developer;

-- One row per (follower, review by someone they follow): the home feed.
CREATE OR REPLACE VIEW feed_v AS
SELECT f.user_id_1 AS follower_id,
       r.review_id, r.rating, r.review_text, r.review_date,
       u.user_id, u.username, g.game_id, g.title
FROM FOLLOWS f
JOIN REVIEW r ON r.user_id = f.user_id_2
JOIN USER u   ON u.user_id = r.user_id
JOIN GAME g   ON g.game_id = r.game_id;

-- Activity counts per user.
CREATE OR REPLACE VIEW user_stats_v AS
SELECT u.user_id, u.username, u.email, u.join_date,
       (SELECT COUNT(*) FROM REVIEW  r WHERE r.user_id = u.user_id)   AS num_reviews,
       (SELECT COUNT(*) FROM FOLLOWS f WHERE f.user_id_2 = u.user_id) AS num_followers,
       (SELECT COUNT(*) FROM FOLLOWS f WHERE f.user_id_1 = u.user_id) AS num_following,
       (SELECT COUNT(*) FROM UNLOCKS x WHERE x.user_id = u.user_id)   AS num_unlocks
FROM USER u;

-- ===================== DCL =====================
-- The web app logs in as game_app: it can read and change data, but not alter or drop tables.
CREATE USER IF NOT EXISTS 'game_app'@'localhost' IDENTIFIED BY 'game_app_pw';
GRANT SELECT, INSERT, UPDATE, DELETE ON GAME_SERVICE.* TO 'game_app'@'localhost';

-- A read-only analyst: granted INSERT by mistake, then it is revoked.
CREATE USER IF NOT EXISTS 'game_reader'@'localhost' IDENTIFIED BY 'game_reader_pw';
GRANT SELECT, INSERT ON GAME_SERVICE.* TO 'game_reader'@'localhost';
REVOKE INSERT ON GAME_SERVICE.* FROM 'game_reader'@'localhost';

SHOW GRANTS FOR 'game_app'@'localhost';
SHOW GRANTS FOR 'game_reader'@'localhost';
