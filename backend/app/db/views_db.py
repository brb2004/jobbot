OPEN_JOBS = """
CREATE VIEW feed_open_jobs AS
SELECT j.board, coalesce(b.name, j.board) AS company, j.title, j.url, j.location,
       j.salary_min, j.salary_max, j.salary_currency, j.first_seen_at, j.skills
FROM jobs j LEFT JOIN boards b ON b.slug = j.board
WHERE j.closed_at IS NULL AND j.board IS NOT NULL
"""
RAISES = """
CREATE VIEW feed_raises AS
SELECT DISTINCT ON (board) board, company AS legal_name, raised, filed_on, cik, accession
FROM fundings WHERE board IS NOT NULL
ORDER BY board, filed_on DESC
"""

AGENCY_SIGNALS = """
CREATE VIEW feed_agency_signals AS
SELECT j.board, coalesce(b.name, j.board) AS company, count(*) AS open_jobs,
       count(*) FILTER (WHERE j.description ~* '(our client|on behalf of (a|our) client|confidential client|client of ours|recruitment agency|recruiting firm|staffing (agency|firm))') AS client_posts,
       (array_agg(j.title ORDER BY j.first_seen_at DESC))[1:25] AS titles
FROM jobs j LEFT JOIN boards b ON b.slug = j.board
WHERE j.closed_at IS NULL AND j.board IS NOT NULL
GROUP BY j.board, b.name
"""
VIEWS = (OPEN_JOBS, RAISES, AGENCY_SIGNALS)
