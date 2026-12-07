-- Drop the derived search-prep columns rawText / tagVector from the sci2026
-- talk-body tables. These were precomputed caches of the Lucene highlighter's
-- prep (clean searchable text + per-character HTML-tag mask), but every
-- consumer (sci-ios, sci-android, sci-search, sci-lucene-indexer) recomputes
-- them on the fly from the raw HTML, so nothing reads the stored values.
--
-- One-time migration. Each ALTER rebuilds the table once (both columns dropped
-- in a single statement to avoid two rebuilds).

ALTER TABLE talkBody
    DROP COLUMN rawText,
    DROP COLUMN tagVector;

ALTER TABLE talkBodyTranslation
    DROP COLUMN rawText,
    DROP COLUMN tagVector;
